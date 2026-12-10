"""Collect immutable attempt evidence; publish full metrics only with951 unique clean IDs."""
import csv
import hashlib
import json
import subprocess
import tarfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
OLD = HERE.parent / 'qwen_oracle_single_20261207'
DONE122 = HERE.parent / 'qwen122_oracle_formal_20261207'
SSH = ['ssh', '-i', '/Users/jeremy/.ssh/nyu_data_key', '-o', 'BatchMode=yes',
       '-o', 'ConnectTimeout=10', 'nyu-data@132.196.14.114', 'python3 -']
SCRIPT = r'''from pathlib import Path
import json,tarfile,sys
r=Path('/home/nyu-data/qwen32_skipretry_20261210');s=json.loads((r/'summary.json').read_text())
with tarfile.open(fileobj=sys.stdout.buffer,mode='w|gz') as t:
 for name in ['summary.json','controller_events.jsonl','launch_audit.json','job.json','supervisor.log','plan.json']:
  t.add(r/name,arcname='controller/'+name)
 for b in sorted(r.glob('attempt_*')):
  if not b.is_dir():continue
  name=b.name
  t.add(r/'selections'/(name+'.json'),arcname='selections/'+name+'.json')
  for name in ['summary.json','launch.json','events.jsonl','server.log']:
   if (b/name).exists():t.add(b/name,arcname='attempts/'+b.name+'/'+name)
  for p in sorted((b/'responses').rglob('*')):
   if p.is_file():t.add(p,arcname='attempts/'+b.name+'/'+str(p.relative_to(b)))
'''


def partial_report(summary):
    adopted = summary['adopted']
    rows = []
    for folder in sorted((HERE / 'attempts').glob('*/responses/*')):
        rid, attempt = folder.name, folder.parents[1].name
        p = folder / 'result.json'
        d = json.loads(p.read_text()) if p.exists() else {}
        rows.append({'attempt': attempt, 'report_id': rid,
                     'adopted': adopted.get(rid, {}).get('attempt') == attempt,
                     'input_tokens': d.get('usage', {}).get('prompt_tokens', ''),
                     'expected_input_tokens': d.get('expected_input_tokens', ''),
                     'format_errors': json.dumps(d.get('format_errors')),
                     'request_failed': (folder / 'request_error.json').exists()})
    (HERE / 'results').mkdir(exist_ok=True)
    fields = ['attempt', 'report_id', 'adopted', 'input_tokens',
              'expected_input_tokens', 'format_errors', 'request_failed']
    with (HERE / 'results/call_validity.csv').open('x') as f:
        w = csv.DictWriter(f, fieldnames=fields, lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
    plan = json.loads((HERE / 'plan.json').read_text())
    missing = sorted((set(plan['unrun_ids']) | set(plan['known_oom_ids'])) - set(adopted),
                     key=lambda rid: (plan['input_tokens'][rid], rid))
    with (HERE / 'results/pending.csv').open('x') as f:
        w = csv.DictWriter(f, fieldnames=['report_id', 'input_tokens', 'isolated_retry_attempted'], lineterminator='\n')
        w.writeheader()
        for rid in missing:
            w.writerow({'report_id': rid, 'input_tokens': plan['input_tokens'][rid],
                        'isolated_retry_attempted': any(a['stage'] == 'isolated_retry' and rid in a['report_ids'] for a in summary['attempts'])})
    lines = [f"32B 本輪結束後共有 {summary['clean_total']}/951 步乾淨結果；完整樣本仍缺 {len(missing)} 步，未發布全951步指標。", '',
             f"- 執行狀態：{summary['status']}；原650步保留，本次新增{summary['new_clean']}步。",
             '- OOM／單筆請求錯誤隔離後繼續，所有隔離步驟於最後用全新server各補跑一次；仍失敗者不無限重試。',
             '- 缺漏及是否補跑見 results/pending.csv；所有新嘗試採用與排除狀態見 results/call_validity.csv。',
             '- 原始回應、警告及啟動紀錄保存在 attempts/；來源及保留650步SHA見 retention_audit.json；回存SHA見transfer_manifest.json。',
             '- 不因OOM回應是有效JSON而直接採用，不縮短影片、不降解析度、不改prompt／生成／模型啟動設定。',
             '- 122B完整951步結果見 ../qwen122_oracle_formal_20261207/report.md。']
    if summary.get('error'):
        lines += ['', '- 停止原因：' + summary['error']]
    with (HERE / 'report.md').open('x') as f:
        f.write('\n'.join(lines) + '\n')


def main():
    for attempt in range(1, 321):
        archive = HERE / f'evidence_attempt{attempt}.tar.gz'
        with archive.open('xb') as f:
            p = subprocess.run(SSH, input=SCRIPT.encode(), stdout=f, stderr=subprocess.PIPE)
        if p.returncode == 0:
            break
        if p.returncode != 255 or any(x in p.stderr for x in [b'Permission denied', b'HOST IDENTIFICATION']):
            raise RuntimeError(p.stderr.decode(errors='replace'))
        print('Read-only collection awaiting SSH', attempt, flush=True)
        time.sleep(45)
    else:
        raise RuntimeError('Evidence collection connection attempts exhausted')
    transfer = []
    with tarfile.open(archive) as t:
        for member in t:
            assert member.isfile() and not Path(member.name).is_absolute() and '..' not in Path(member.name).parts
            data = t.extractfile(member).read()
            target = HERE / member.name
            target.parent.mkdir(parents=True, exist_ok=True)
            with target.open('xb') as f:
                f.write(data)
            transfer.append({'path': member.name, 'sha256': hashlib.sha256(data).hexdigest(), 'bytes': len(data)})
    with (HERE / 'transfer_manifest.json').open('x') as f:
        json.dump(transfer, f, indent=2)
    summary = json.loads((HERE / 'controller/summary.json').read_text())
    if summary['status'] != 'completed':
        partial_report(summary)
        return False
    assert summary['clean_total'] == 951 and summary['new_clean'] == 301 and not summary['unresolved']
    manifest = []

    def copy(source, target):
        data = source.read_bytes()
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open('xb') as f:
            f.write(data)
        manifest.append({'source': str(source), 'target': str(target.relative_to(HERE)),
                         'sha256': hashlib.sha256(data).hexdigest()})

    def folder(source, target):
        for p in sorted(source.rglob('*')):
            if p.is_file():
                copy(p, target / p.relative_to(source))

    kept = set()
    for record in json.loads((HERE / 'retention_audit.json').read_text())['retained']:
        rid = record['report_id']
        assert rid not in kept
        kept.add(rid)
        target = HERE / 'raw' / ('32B_pilot' if record['source_phase'] == 'pilot' else '32B_full') / 'responses' / rid
        for name, digest in record['sha256'].items():
            source = Path(record['local_dir']) / name
            assert hashlib.sha256(source.read_bytes()).hexdigest() == digest
            copy(source, target / name)
    assert len(kept) == 650
    for rid, record in summary['adopted'].items():
        assert rid not in kept
        kept.add(rid)
        folder(HERE / 'attempts' / record['attempt'] / 'responses' / rid, HERE / 'raw/32B_full/responses' / rid)
    expected = {x['request']['report_id'] for x in json.loads((HERE / 'workload.json').read_text())}
    assert kept == expected and len(kept) == 951
    for name in ['summary.json', 'pilot.json', 'launch.json', 'events.jsonl', 'server.log']:
        copy(OLD / 'raw/32B_pilot' / name, HERE / 'raw/32B_pilot' / name)
    copy(HERE / 'attempts' / summary['attempts'][0]['name'] / 'launch.json', HERE / 'raw/32B_full/launch.json')
    with (HERE / 'raw/32B_full/summary.json').open('x') as f:
        json.dump({'status': 'completed', 'assembly_only': True, 'nonpilot_calls': 941,
                   'retained_nonpilot': 640, 'new_clean_calls': 301,
                   'attempt_ledger': '../../controller/summary.json'}, f, indent=2)
    folder(DONE122 / 'raw/full', HERE / 'raw/122B_full')
    folder(DONE122 / 'raw/pilot', HERE / 'raw/122B_pilot')
    for p in (DONE122 / 'raw/reused_F/responses').iterdir():
        if p.is_dir():
            folder(p, HERE / 'raw/reused_122B' / p.name)
    assert len(list((HERE / 'raw/32B_full/responses').glob('*/response.json'))) == 941
    with (HERE / 'assembly_manifest.json').open('x') as f:
        json.dump(manifest, f, indent=2)
    return True


if __name__ == '__main__':
    print('assembled_complete_union', main())
