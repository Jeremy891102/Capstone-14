"""Five contiguous video calls for ONE pilot video. Executed in original Azure .venv."""
import ast
import base64
import copy
import json
import sys
import time
from pathlib import Path

import httpx
from pilot_common import URL, budget_ok, digest, identity, parse_result, sha, usage, verify_wire, write_once, RESERVE_USD

REPO = Path('/home/azureuser/Capstone-14')
OUT = REPO / 'results/hd_epic_argon_sameday_k8_k32_20261207'


def emit(label, obj):
    print(label + json.dumps(obj, ensure_ascii=False), flush=True)


def main():
    global OUT
    print('@@READY@@', flush=True)
    encoded = []
    while True:
        line = input()
        if line == '@@END_INPUT@@':
            break
        encoded.append(line)
    payload = json.loads(base64.b64decode(''.join(encoded)))
    if sys.version != payload['video_runtime']['python'] or httpx.__version__ != payload['video_runtime']['httpx']:
        raise ValueError('Approved original Azure runtime changed; do not send')
    selected = payload['rows']
    if len(selected) != 5 or len({r['report_id'] for r in selected}) != 1 or [r['k'] for r in selected] != [8, 8, 8, 8, 32]:
        raise ValueError('Only one pilot video, four k8 and one k32 calls permitted')
    if any(r['condition'] != 'video' or r['endpoint'] != URL for r in selected):
        raise ValueError('Wrong condition or endpoint')
    for f in payload['source_files']:
        if sha(Path(f['path']).read_bytes()) != f['sha256']:
            raise ValueError('Original remote source changed; do not send')
    namespace = payload.get('output_namespace', '')
    if namespace not in ['', 'block_retries/hdepic-dense-058/attempt_2', 'block_retries/hdepic-dense-004/attempt_2']:
        raise ValueError('Unapproved output namespace')
    if namespace and {r['report_id'] for r in selected} != {namespace.split('/')[1]}:
        raise ValueError('Only the reviewed interrupted video may use replacement records')
    if payload['unknown_billing_reserve_usd'] != RESERVE_USD:
        raise ValueError('Unknown billing reserve differs')
    if namespace:
        OUT = OUT / namespace
    completed = payload['completed']
    key = payload.pop('api_key')
    # Exact historical client policy: no retries, proxy environment, or keepalive reuse.
    with httpx.Client(timeout=900, follow_redirects=False, trust_env=False,
                      transport=httpx.HTTPTransport(retries=0),
                      limits=httpx.Limits(max_keepalive_connections=0)) as client:
        for row in selected:
            if not budget_ok(completed, budget=100 - RESERVE_USD):
                raise ValueError('Gross USD100 budget reserve reached')
            name = identity(row)
            final = OUT / 'calls' / (name + '.json')
            startfile = OUT / 'attempts' / (name + '.json')
            if final.exists() or startfile.exists():
                raise ValueError('Existing remote attempt; recover and review, never automatically resend')
            root = REPO / f"outputs/vertex_argon_full_size{row['k']}_20261028"
            source_rows = [json.loads(s) for s in (root / 'inputs/requests.jsonl').read_text().splitlines()]
            original = next(r for r in source_rows if r['request']['call_id'] == row['call_id'])
            tree = ast.parse((root / 'full.py').read_text())
            fn = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'snapshot_for')
            ns = {}
            exec(compile(ast.Module(body=[fn], type_ignores=[]), str(root / 'full.py'), 'exec'), ns)
            snapshot = ns['snapshot_for'](original)
            if snapshot != row['body'] or digest(snapshot) != row['snapshot_sha256']:
                raise ValueError('Original snapshot changed')
            clip = original['canonical_clip']
            data = Path(clip['clip_path']).read_bytes()
            if len(data) != clip['clip_bytes'] or sha(data) != clip['clip_sha256']:
                raise ValueError('Original video bytes changed')
            body = copy.deepcopy(snapshot)
            body['contents'][0]['parts'][1]['inlineData'] = {'mimeType': 'video/mp4', 'data': base64.b64encode(data).decode()}
            request = client.build_request('POST', URL, headers={'x-goog-api-key': key}, json=body)
            verify_wire(row['proposed_wire_sha256'], request.content)
            record = dict(condition='video', k=row['k'], call_id=row['call_id'], report_id=row['report_id'],
                          field_ids=row['field_ids'], status='in_flight', started_unix=time.time(),
                          snapshot_sha256=row['snapshot_sha256'], expected_wire_sha256=row['proposed_wire_sha256'],
                          actual_wire_sha256=sha(request.content), wire_bytes=len(request.content),
                          request_snapshot=snapshot, canonical_clip=clip, endpoint=URL,
                          runner_sha256=payload['worker_sha256'], runtime=payload['video_runtime'], collection_attempt=2 if namespace else 1)
            write_once(startfile, record)
            before = time.monotonic()
            try:
                response = client.send(request)
                record.update(api_latency_s=time.monotonic() - before, http_status=response.status_code,
                              raw_response_text=response.text)
                try:
                    raw = response.json()
                except ValueError:
                    raw = None
                record['raw_response'] = raw
                if response.status_code != 200 or not isinstance(raw, dict):
                    raise ValueError('HTTP failure or invalid outer JSON; no automatic retry')
                record['usage'] = usage(raw.get('usageMetadata'))
                record['answer'], record['predictions'] = parse_result(raw, row['field_ids'])
                record.update(status='succeeded', valid=True)
            except Exception as error:
                record.update(status='failed', valid=False, error_type=type(error).__name__,
                              error_message=str(error) if isinstance(error, ValueError) else 'Transport/runtime error; outcome may be uncertain')
            record.update(finished_unix=time.time())
            record.setdefault('api_latency_s', time.monotonic() - before)
            write_once(final, record)
            emit('@@RESULT@@', record)
            if record['status'] != 'succeeded':
                return 2
            completed.append(record)
    return 0


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except Exception as error:
        emit('@@WORKER_ERROR@@', {'error_type': type(error).__name__, 'reason': str(error) if isinstance(error, ValueError) else 'Preflight/runtime failure; inspect retained remote records'})
        raise SystemExit(2)
