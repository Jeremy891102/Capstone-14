"""Back up only closed, journaled call files while the collector keeps running."""
import hashlib
import json
import subprocess
import time
from decimal import Decimal
from pathlib import Path

from pilot_common import identity, parse_result, usage
from run_pilot import load_key, verify_manifest
from collection_ledger import call_path, review, unknown_reserve

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]


def stage_snapshot(name, data):
    relative = str((OUT / name).relative_to(ROOT))
    blob = subprocess.check_output(['git', 'hash-object', '-w', '--stdin'], input=data, cwd=ROOT).decode().strip()
    subprocess.run(['git', 'update-index', '--add', '--cacheinfo', f'100644,{blob},{relative}'], cwd=ROOT, check=True)


def main():
    verify_manifest()
    plan = [json.loads(line) for line in (OUT / 'proposed_requests.jsonl').read_text().splitlines()]
    lookup = {identity(r): r for r in plan}
    pilot = json.loads((OUT / 'pilot_plan.json').read_text())
    journal = (OUT / 'full_events.jsonl').read_bytes()
    lines = journal.splitlines(keepends=True)
    if lines and not lines[-1].endswith(b'\n'):
        lines.pop()
    events = [json.loads(line) for line in lines]
    closed = {OUT / 'calls' / (identity(r) + '.json') for r in pilot}
    decision = review()
    for event in events:
        name = identity(event) + '.json'
        base = OUT / decision['namespace'] if event.get('collection_attempt') == 2 and event['call_id'].startswith(decision['report_id'] + '::') else OUT
        closed.add(base / 'calls' / name)
    key, spend, hashes, paths = load_key(), Decimal(0), {}, []
    successes, unknown = 0, 0
    for path in sorted(closed):
        data = path.read_bytes()
        assert key.encode() not in data
        r = json.loads(data)
        row = lookup[identity(r)]
        assert r['actual_wire_sha256'] == row['proposed_wire_sha256']
        if r['status'] == 'succeeded':
            assert parse_result(r['raw_response'], row['field_ids'])[1] == r['predictions']
            u = usage(r['raw_response']['usageMetadata'])
            assert u == r['usage']
            spend += (Decimal(u['input_tokens'] - u['cached_tokens']) * 4 + Decimal(u['cached_tokens']) * Decimal('.2') + Decimal(u['output_including_thinking']) * 20) / 1000000
            successes += 1
        else:
            assert str(path.relative_to(OUT)) in [e['path'] for e in decision['original_records'] if e['status'] == 'failed']
            unknown += 1
        hashes[str(path.relative_to(OUT))] = hashlib.sha256(data).hexdigest()
        paths.append(str(path.relative_to(ROOT)))
        attempt = path.parent.parent / 'attempts' / path.name
        if attempt.exists():
            json.loads(attempt.read_text())
            paths.append(str(attempt.relative_to(ROOT)))
    primary = [r for r in plan if call_path(r) in closed and json.loads(call_path(r).read_text())['status'] == 'succeeded']
    reserve = Decimal(str(unknown_reserve()))
    assert unknown == 1 and spend + reserve < 100
    snapshot = dict(state='running', completed=len(primary), succeeded=len(primary), successful_api_responses=successes,
                    gross_usd=float(spend), gross_usd_exact_decimal=str(spend), unknown_billing=1,
                    unknown_billing_reserve_usd=float(reserve), budget_envelope_usd=float(spend+reserve),
                    retained_superseded_successes=9, primary_block_replaced=decision['report_id'],
                    phase3_started=True, snapshot_unix=time.time())
    name = f'collection_checkpoint_{len(primary):03d}_{time.time_ns()}.json'
    with (OUT / name).open('x') as f:
        f.write(json.dumps(dict(**snapshot, raw_file_hashes=hashes), indent=2) + '\n')
    paths.append(str((OUT / name).relative_to(ROOT)))
    for path in (OUT / 'remote_groups').glob('*.json'):
        try:
            json.loads(path.read_text())
        except ValueError:
            continue
        paths.append(str(path.relative_to(ROOT)))
    report = (OUT / 'report.md').read_text()
    report = report.replace(report.splitlines()[0], f'正式收集進行中：此檢查點{len(primary)}/730主樣本成功，已知未抵扣US${spend:.6f}，另有1筆逾時usage未知並預留US${reserve:.6f}；原始與重收紀錄全部保留。', 1)
    (OUT / 'report.md').write_text(report)
    with (OUT / 'progress.md').open('a') as f:
        f.write(f'\n收集檢查點：{len(primary)}/730主樣本成功，known gross${spend}+unknown reserve${reserve}；所有{len(closed)}原始attempt檔由journal驗證、Decimal與key掃描通過；收集session2480。\n')
    paths += [str((OUT / n).relative_to(ROOT)) for n in ['report.md', 'progress.md', 'task_plan.md', 'checkpoint_collection.py']]
    subprocess.run(['git', 'add', '--', *paths], cwd=ROOT, check=True)
    stage_snapshot('full_status.json', (json.dumps(snapshot, indent=2) + '\n').encode())
    stage_snapshot('full_events.jsonl', b''.join(lines))
    subprocess.run(['git', 'diff', '--cached', '--check'], cwd=ROOT, check=True)
    subprocess.run(['git', 'commit', '-m', f'results: checkpoint {len(primary)} primary Argon calls with preserved retry costs'], cwd=ROOT, check=True)
    print(json.dumps(snapshot), flush=True)


if __name__ == '__main__':
    main()
