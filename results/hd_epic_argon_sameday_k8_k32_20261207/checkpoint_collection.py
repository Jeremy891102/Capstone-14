"""Back up only closed, journaled call files while the collector keeps running."""
import hashlib
import json
import subprocess
import time
from decimal import Decimal
from pathlib import Path

from pilot_common import identity, parse_result, usage
from run_pilot import load_key, verify_manifest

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
    ids = [identity(r) for r in pilot] + [identity(r) for r in events]
    assert len(ids) == len(set(ids))
    key, spend, hashes, paths = load_key(), Decimal(0), {}, []
    for name in ids:
        path = OUT / 'calls' / (name + '.json')
        data = path.read_bytes()
        assert key.encode() not in data
        r = json.loads(data)
        row = lookup[name]
        assert r['status'] == 'succeeded' and r['actual_wire_sha256'] == row['proposed_wire_sha256']
        assert parse_result(r['raw_response'], row['field_ids'])[1] == r['predictions']
        u = usage(r['raw_response']['usageMetadata'])
        assert u == r['usage']
        spend += (Decimal(u['input_tokens'] - u['cached_tokens']) * 4 + Decimal(u['cached_tokens']) * Decimal('.2') + Decimal(u['output_including_thinking']) * 20) / 1000000
        hashes[str(path.relative_to(OUT))] = hashlib.sha256(data).hexdigest()
        paths.append(str(path.relative_to(ROOT)))
        attempt = OUT / 'attempts' / (name + '.json')
        if attempt.exists():
            json.loads(attempt.read_text())
            paths.append(str(attempt.relative_to(ROOT)))
    assert spend < 100
    snapshot = dict(state='running', completed=len(ids), succeeded=len(ids), gross_usd=float(spend),
                    gross_usd_exact_decimal=str(spend), unknown_billing=0, phase3_started=True, snapshot_unix=time.time())
    name = f'collection_checkpoint_{len(ids):03d}_{time.time_ns()}.json'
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
    report = report.replace(report.splitlines()[0], f'正式收集進行中：此檢查點{len(ids)}/730成功，未抵扣用量估算US${spend:.6f}，格式錯誤／未知成本0；正式統計待收集完整後計算。', 1)
    (OUT / 'report.md').write_text(report)
    with (OUT / 'progress.md').open('a') as f:
        f.write(f'\n收集檢查點：{len(ids)}/730成功，gross${spend}，closed raw檔由完整journal逐筆驗證、獨立Decimal計價與key掃描通過；收集仍在session79958執行。\n')
    paths += [str((OUT / n).relative_to(ROOT)) for n in ['report.md', 'progress.md', 'task_plan.md', 'checkpoint_collection.py']]
    subprocess.run(['git', 'add', '--', *paths], cwd=ROOT, check=True)
    stage_snapshot('full_status.json', (json.dumps(snapshot, indent=2) + '\n').encode())
    stage_snapshot('full_events.jsonl', b''.join(lines))
    subprocess.run(['git', 'diff', '--cached', '--check'], cwd=ROOT, check=True)
    subprocess.run(['git', 'commit', '-m', f'results: checkpoint {len(ids)} verified Argon calls at gross USD {spend:.6f}'], cwd=ROOT, check=True)
    print(json.dumps(snapshot), flush=True)


if __name__ == '__main__':
    main()
