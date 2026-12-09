"""Prepare a new run without altering any prior evidence or launch flags."""
import ast
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
PREV = HERE.parent / 'qwen_oracle_batched_20261209'
OLD = HERE.parent / 'qwen_oracle_single_20261207'
REMOTE = '/home/nyu-data/qwen32_smallfirst_20261209'
BAD = {'cc4d-18_101__step12', 'cc4d-18_45__step05'}
LIMIT = 97485


def save(name, value):
    with (HERE / name).open('x') as f:
        json.dump(value, f, indent=2)
        f.write('\n')


def replace(text, before, after):
    assert before in text, before
    return text.replace(before, after)


def main():
    retention = json.loads((PREV / 'retention_audit.json').read_text())['retained']
    for p in sorted((PREV / 'batches/batch_01/responses').glob('*/result.json')):
        d = json.loads(p.read_text())
        if d['report_id'] in BAD:
            continue
        assert not d['format_errors'] and d['usage']['prompt_tokens'] == d['expected_input_tokens']
        retention.append({
            'report_id': d['report_id'], 'source_phase': 'batch_01_clean_prefix',
            'local_dir': str(p.parent),
            'remote_dir': '/home/nyu-data/qwen32_batched_20261209/batch_01/responses/' + d['report_id'],
            'sha256': {n: hashlib.sha256((p.parent / n).read_bytes()).hexdigest()
                       for n in ['response.json', 'response.raw.txt', 'request_audit.json', 'result.json']},
        })
    kept = {x['report_id'] for x in retention}
    assert len(kept) == len(retention) == 203 and not kept & BAD
    for record in retention:
        for name, digest in record['sha256'].items():
            assert hashlib.sha256((Path(record['local_dir']) / name).read_bytes()).hexdigest() == digest
    work = json.loads((OLD / 'workload.json').read_text())
    counts = {r['call_id']: r['input_tokens'] for r in json.loads((OLD / '32B_cpu_counts.json').read_text())}
    tokens = {x['request']['report_id']: counts[x['request']['call_id']] for x in work}
    pending = sorted(set(tokens) - kept, key=lambda rid: (tokens[rid], rid))
    small = [rid for rid in pending if tokens[rid] <= LIMIT and rid not in BAD]
    large = [rid for rid in pending if tokens[rid] > LIMIT and rid not in BAD]
    batches = {f'small_{i // 50 + 1:02d}': small[i:i + 50] for i in range(0, len(small), 50)}
    batches.update({f'large_{i + 1:02d}': [rid] for i, rid in enumerate(large)})
    batches.update({f'retry_{i + 1:02d}': [rid] for i, rid in enumerate(sorted(BAD, key=lambda rid: tokens[rid]))})
    flat = [rid for ids in batches.values() for rid in ids]
    assert len(small) == 739 and len(large) == 7 and len(flat) == len(set(flat)) == 748
    assert set(flat) | kept == set(tokens) and not set(flat) & kept
    assert all(tokens[a] <= tokens[b] for a, b in zip(small, small[1:]))
    plan = dict(order=list(batches), batches=batches, retained_count=203, remaining_total=748,
                small_count=739, large_count=7, known_oom_count=2, small_token_limit=LIMIT,
                batch_limit=50, input_tokens={rid: tokens[rid] for rid in flat},
                final_retry_batches=['retry_01', 'retry_02'],
                stop_on_any_new_oom=True, inference_settings_changed=False,
                policy='small ascending first; large singletons next; known OOM singletons last; cold restart between batches')
    save('plan.json', plan)
    save('retention_audit.json', dict(retained_count=203, retained=retention))
    for name in ['analyze.py', 'selfcheck_analysis.py', 'test_bootstrap.py', 'test_validation.py',
                 'run_model.py', 'frozen_comparators.json', 'legacy_prompt_q1.json', 'legacy_prompt_settings.json',
                 'reuse_audit.json', 'pilot_ids.json', '32B_cpu_counts.json', '122B_cpu_counts.json',
                 'workload.json', 'input_identity.json', 'source_branch_identity.json', 'reused_raw_sha256.json']:
        with (HERE / name).open('xb') as f:
            f.write((PREV / name).read_bytes())
    driver = replace((PREV / 'batch_driver.py').read_text(), '/home/nyu-data/qwen32_batched_20261209', REMOTE)
    helper = '''def scheduled_work(work, order):
 by_id={x['request']['report_id']:x for x in work}
 assert len(order)==len(set(order)) and set(order)<=set(by_id)
 return [by_id[rid] for rid in order]

'''
    driver = replace(driver, 'def main(model,stage):', helper + 'def main(model,stage):')
    driver = replace(driver, "work=[x for x in work if x['request']['report_id'] in allowed]", "work=scheduled_work(work,plan['batches'][batch])")
    controller = replace((PREV / 'controller.py').read_text(), '/home/nyu-data/qwen32_batched_20261209', REMOTE)
    controller = replace(controller, "'new_calls':766,'retained_calls':185", "'new_calls':748,'retained_calls':203")
    controller = replace(controller, "'known_oom_retry_was_last':done[-1]=='last_retry'", "'known_oom_retry_was_last':done[-2:]==plan['final_retry_batches']")
    controller = replace(controller, "'known_oom_retry_executed':'last_retry' in done", "'known_oom_retry_executed':all(n in done for n in plan['final_retry_batches'])")
    launcher = replace((PREV / 'launch_once.py').read_text(), '/home/nyu-data/qwen32_batched_20261209', REMOTE)
    launcher = replace(launcher, '==185', '==203')
    launcher = replace(launcher, '==766', '==748')
    launcher = replace(launcher, "c['plan']['order'][-1]=='last_retry'", "c['plan']['order'][-2:]==c['plan']['final_retry_batches']")
    launcher = replace(launcher, "'retained_count':185,'remaining_count':766,'main_unrun':765", "'retained_count':203,'remaining_count':748,'main_unrun':746")
    launcher = replace(launcher, "'main_calls':765,'final_single_call':c['plan']['known_oom_to_retry_last'],'batches':17", "'small_calls':739,'large_calls':7,'final_single_calls':c['plan']['final_retry_batches'],'batches':24")
    # Connection recovery is finite and never retries GPU work after an OOM.
    launcher = replace(launcher, ' while True:\n', ' for connection_attempt in range(80):\n')
    launcher = replace(launcher, "except BaseException as e:\n", " else:raise RuntimeError('SSH unavailable after80 checks; no GPU retry')\nexcept BaseException as e:\n")
    for name, source in [('batch_driver.py', driver), ('controller.py', controller), ('launch_once.py', launcher)]:
        ast.parse(source)
        with (HERE / name).open('x') as f:
            f.write(source)
    save('settings_comparison.json', {name: json.loads((OLD / f'raw/{name}_pilot/launch.json').read_text())
                                      for name in ['32B', '122B']})
    save('execution.json', dict(state='prepared_not_launched', remote=REMOTE,
                               inference_flags_changed=False, retained=203, pending=748))
    print(json.dumps({k: v for k, v in plan.items() if k not in ['batches', 'input_tokens']}, indent=2))


if __name__ == '__main__':
    main()
