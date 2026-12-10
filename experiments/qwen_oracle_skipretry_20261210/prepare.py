"""Freeze650 verified successes and prepare the authorized skip-and-retry run."""
import ast
import csv
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
PREV = HERE.parent / 'qwen_oracle_smallfirst_20261209'
OLD = HERE.parent / 'qwen_oracle_single_20261207'
REMOTE = '/home/nyu-data/qwen32_skipretry_20261210'


def save(name, value):
    with (HERE / name).open('x') as f:
        json.dump(value, f, indent=2)
        f.write('\n')


def change(text, before, after):
    assert before in text, before
    return text.replace(before, after)


def main():
    retained = json.loads((PREV / 'retention_audit.json').read_text())['retained']
    with (PREV / 'results/call_validity.csv').open() as f:
        for row in csv.DictReader(f):
            if row['clean'] != 'True':
                continue
            folder = PREV / 'batches' / row['batch'] / 'responses' / row['report_id']
            retained.append({'report_id': row['report_id'], 'source_phase': 'smallfirst_clean',
                             'local_dir': str(folder),
                             'remote_dir': '/home/nyu-data/qwen32_smallfirst_20261209/' + row['batch'] + '/responses/' + row['report_id'],
                             'sha256': {n: hashlib.sha256((folder / n).read_bytes()).hexdigest()
                                        for n in ['response.json', 'response.raw.txt', 'request_audit.json', 'result.json']}})
    kept = {r['report_id'] for r in retained}
    assert len(kept) == len(retained) == 650
    for r in retained:
        for name, digest in r['sha256'].items():
            assert hashlib.sha256((Path(r['local_dir']) / name).read_bytes()).hexdigest() == digest
    work = json.loads((OLD / 'workload.json').read_text())
    counts = {r['call_id']: r['input_tokens'] for r in json.loads((OLD / '32B_cpu_counts.json').read_text())}
    tokens = {r['request']['report_id']: counts[r['request']['call_id']] for r in work}
    bad = json.loads((PREV / 'stopped_verification.json').read_text())['known_oom_pending']
    unrun = sorted(set(tokens) - kept - set(bad), key=lambda rid: (tokens[rid], rid))
    assert len(unrun) == 298 and len(bad) == 3 and not (set(unrun) | set(bad)) & kept
    assert set(unrun) | set(bad) | kept == set(tokens)
    save('retention_audit.json', {'retained_count': 650, 'retained': retained})
    save('plan.json', {'retained_count': 650, 'unrun_ids': unrun, 'known_oom_ids': bad,
                       'input_tokens': {rid: tokens[rid] for rid in unrun + bad},
                       'batch_limit': 50, 'remaining_total': 301,
                       'policy': 'first pass unrun ascending; quarantine per-call OOM/request errors; cold restart and continue suffix; then one cold singleton retry per quarantined ID',
                       'inference_settings_changed': False,
                       'global_stop_guards': ['input_token_mismatch', 'format_error_rate_above2percent', 'disk_below30GB', 'startup_failure', 'unattributable_error']})
    save('reference_launch.json', json.loads((OLD / 'raw/32B_pilot/launch.json').read_text()))
    for name in ['analyze.py', 'selfcheck_analysis.py', 'test_bootstrap.py', 'test_validation.py',
                 'run_model.py', 'frozen_comparators.json', 'legacy_prompt_q1.json', 'legacy_prompt_settings.json',
                 'reuse_audit.json', 'pilot_ids.json', '32B_cpu_counts.json', '122B_cpu_counts.json',
                 'workload.json', 'input_identity.json', 'source_branch_identity.json', 'reused_raw_sha256.json']:
        with (HERE / name).open('xb') as f:
            f.write((PREV / name).read_bytes())
    driver = (PREV / 'batch_driver.py').read_text().replace('/home/nyu-data/qwen32_smallfirst_20261209', REMOTE)
    driver = change(driver, f"Path('{REMOTE}/plan.json').read_text()", f"(Path('{REMOTE}/selections')/(batch+'.json')).read_text()")
    driver = change(driver, "def badlog():return re.search", "def oomlog():return re.search(r'\\bOOM\\b|OutOfMemoryError|CUDA out of memory',(out/'server.log').read_text(errors='replace'))\n def badlog():return re.search")
    driver = change(driver, "env=dict(os.environ,CUDA_VISIBLE_DEVICES=", f"assert cmd==json.loads(Path('{REMOTE}/reference_launch.json').read_text())['argv'],'Launch flags changed'\n env=dict(os.environ,CUDA_VISIBLE_DEVICES=")
    driver = change(driver, "records=[];summary={};", "records=[];summary={};clean=[];active_report=None;failure_kind='startup';")
    driver = change(driver, "  for index,item in enumerate(work):", "  failure_kind='unexpected'\n  for index,item in enumerate(work):")
    driver = change(driver, "   if badlog():raise RuntimeError('server OOM/error before call')", "   if badlog():\n    failure_kind='oom' if oomlog() else 'unexpected';active_report=clean.pop() if clean else None;raise RuntimeError('server OOM/error before call')")
    driver = change(driver, "   if shutil.disk_usage(ROOT).free<30_000_000_000:raise RuntimeError('disk below30GB')", "   if shutil.disk_usage(ROOT).free<30_000_000_000:\n    failure_kind='disk';raise RuntimeError('disk below30GB')")
    driver = change(driver, "t=time.monotonic()\n   req=", "t=time.monotonic();active_report=q['report_id']\n   req=")
    driver = change(driver, "   except urllib.error.HTTPError as e:(folder/'http_error.txt').write_bytes(e.read());raise", "   except (urllib.error.URLError,TimeoutError,OSError) as e:\n    if isinstance(e,urllib.error.HTTPError):(folder/'http_error.txt').write_bytes(e.read())\n    save(folder/'request_error.json',{'error':repr(e)});failure_kind='oom' if oomlog() else 'request_error';raise")
    before = """   if badlog():raise RuntimeError('server OOM/error after call')
   if actual!=counts[q['call_id']]:raise RuntimeError('actual input tokens differ from CPU expected')
   if sum(bool(r['format_errors']) for r in records)/len(records)>.02:raise RuntimeError('format error rate >2% of completed calls')"""
    after = """   if actual!=counts[q['call_id']]:
    failure_kind='token_mismatch';raise RuntimeError('actual input tokens differ from CPU expected')
   if sum(bool(r['format_errors']) for r in records)/len(records)>.02:
    failure_kind='format_rate';raise RuntimeError('format error rate >2% of completed calls')
   if badlog():
    failure_kind='oom' if oomlog() else 'unexpected';raise RuntimeError('server OOM/error after call')
   clean.append(q['report_id']);active_report=None"""
    driver = change(driver, before, after)
    driver = change(driver, "summary=dict(status='completed',model=model", "summary=dict(clean_report_ids=clean,status='completed',model=model")
    driver = change(driver, "summary=dict(status='stopped',model=model", "summary=dict(clean_report_ids=clean,failed_report_id=active_report,failure_kind=failure_kind,status='stopped',model=model")
    ast.parse(driver)
    with (HERE / 'batch_driver.py').open('x') as f:
        f.write(driver)
    save('execution.json', {'state': 'prepared_not_launched', 'retained': 650, 'pending': 301,
                            'inference_flags_changed': False, 'remote': REMOTE})
    print('SHA-verified2600 retained evidence files;650 retained +298 unrun +3 knownOOM =951.')


if __name__ == '__main__':
    main()
