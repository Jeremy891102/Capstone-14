"""Offline preparation by default; --execute-pilot permits only the frozen 20 calls."""
import argparse
import base64
import fcntl
import getpass
import json
import os
import random
import shlex
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

from pilot_common import URL, budget_ok, digest, identity, parse_result, sha, usage, verify_wire, write_once

OUT = Path(__file__).resolve().parent
SEED = 20261027
MANIFEST = 'pilot_manifest_runtime_checked.json'
ENV_FILE = Path('/Users/jeremy/Desktop/NYU/Capstone/Capstone-14/.env')


def read(name):
    return json.loads((OUT / name).read_text())


def freeze(name, obj):
    path = OUT / name
    if path.exists():
        if json.loads(path.read_text()) != obj:
            raise ValueError('Frozen pilot artifact changed: ' + name)
    else:
        write_once(path, obj)


def prepare():
    rows = [json.loads(s) for s in (OUT / 'proposed_requests.jsonl').read_text().splitlines()]
    videos = [r['report_id'] for r in rows if r['condition'] == 'video' and r['k'] == 32]
    assert len(videos) == len(set(videos)) == 73
    random.Random(SEED).shuffle(videos)
    ordered = [r for rid in videos for condition in ['video', 'no_video'] for k in [8, 32]
               for r in rows if r['report_id'] == rid and r['condition'] == condition and r['k'] == k]
    assert len(ordered) == len({identity(r) for r in ordered}) == 730
    pilot = ordered[:20]
    assert {r['report_id'] for r in pilot} == set(videos[:2])
    for rid in videos[:2]:
        group = [r for r in pilot if r['report_id'] == rid]
        assert [(r['condition'], r['k']) for r in group] == [('video', 8)] * 4 + [('video', 32)] + [('no_video', 8)] * 4 + [('no_video', 32)]
    for r in rows:
        assert r['endpoint'] == URL and digest(r['body']) == r['snapshot_sha256']
        assert len(r['proposed_wire_sha256']) == 64
        if r['condition'] == 'no_video':
            verify_wire(r['proposed_wire_sha256'], json.dumps(r['body']).encode())
    freeze('execution_order.json', dict(seed=SEED, videos=videos, pilot_videos=videos[:2],
                                       call_order=[identity(r) for r in ordered], phase3_authorized=False))
    freeze('pilot_plan.json', pilot)
    source_names = ['pilot_common.py', 'pilot_video_worker.py', 'run_pilot.py', 'test_pilot_guards.py',
                    'pilot_plan.json', 'execution_order.json', 'proposed_requests.jsonl', 'request_hashes.csv',
                    'pricing_observation.json', 'remote_readonly_audit_result_attempt3.json']
    freeze(MANIFEST, dict(phase='pilot_only', authorized_calls=20, gross_budget_usd=100,
                                      preserve_successes_for_full_run=True, phase3_authorized=False,
                                      source_hashes={name: sha((OUT / name).read_bytes()) for name in source_names},
                                      runtime_limits_accepted=True, local_python=sys.version,
                                      video_runtime=read('remote_readonly_audit_result_attempt3.json')['python'],
                                      price_usd_per_million=dict(input=4, cached=.2, output_including_thinking=20)))
    return pilot


def verify_manifest():
    m = read(MANIFEST)
    if sys.version != m['local_python']:
        raise ValueError('Approved local runtime changed; do not send')
    if m['authorized_calls'] != 20 or m['phase3_authorized'] is not False:
        raise ValueError('Only 20-call pilot is authorized')
    for name, expected in m['source_hashes'].items():
        if sha((OUT / name).read_bytes()) != expected:
            raise ValueError('Pilot manifest mismatch: ' + name)


def existing(pilot):
    records = []
    for row in pilot:
        path = OUT / 'calls' / (identity(row) + '.json')
        if path.exists():
            r = json.loads(path.read_text())
            if r.get('status') != 'succeeded' or r.get('actual_wire_sha256') != row['proposed_wire_sha256']:
                raise ValueError('Existing failed/changed result requires review')
            answer, predictions = parse_result(r['raw_response'], row['field_ids'])
            if answer != r['answer'] or predictions != r['predictions'] or usage(r['raw_response']['usageMetadata']) != r['usage']:
                raise ValueError('Saved result evidence differs')
            records.append(r)
        elif (OUT / 'attempts' / (identity(row) + '.json')).exists():
            raise ValueError('Uncertain local attempt; do not resend')
    budget_ok(records)
    return records


def load_key():
    key = os.environ.get('GEMINI_API_KEY')
    if key:
        return key
    for line in ENV_FILE.read_text().splitlines():
        line = line.strip().removeprefix('export ').strip()
        if '=' in line and line.split('=', 1)[0].strip() == 'GEMINI_API_KEY':
            parts = shlex.split(line.split('=', 1)[1], comments=True)
            if len(parts) == 1 and parts[0]:
                return parts[0]
    raise ValueError('Original GEMINI_API_KEY unavailable; no request sent')


def progress(records, state):
    summary = dict(state=state, completed=len(records), succeeded=sum(r['status'] == 'succeeded' for r in records),
                   gross_usd=sum(r.get('usage', {}).get('gross_usd', 0) for r in records),
                   unknown_billing=sum('usage' not in r for r in records), phase3_started=False)
    (OUT / 'pilot_status.json').write_text(json.dumps(summary, indent=2) + '\n')
    print(json.dumps(summary), flush=True)


def receive(row, record, records):
    if (record['actual_wire_sha256'] != row['proposed_wire_sha256'] or
        record['snapshot_sha256'] != row['snapshot_sha256'] or record['call_id'] != row['call_id']):
        write_once(OUT / ('unexpected_remote_record_' + str(time.time_ns()) + '.json'), record)
        raise ValueError('Remote record identity mismatch')
    write_once(OUT / 'calls' / (identity(row) + '.json'), record)
    records.append(record)
    with (OUT / 'pilot_events.jsonl').open('a') as f:
        f.write(json.dumps({k: record.get(k) for k in ['condition', 'k', 'call_id', 'started_unix', 'finished_unix', 'status', 'usage', 'api_latency_s', 'actual_wire_sha256']}) + '\n')
    progress(records, 'running' if record['status'] == 'succeeded' else 'stopped_for_review')
    if record['status'] != 'succeeded':
        raise ValueError('Failed/invalid/uncertain call; no automatic retry')


def video_group(selected, key, password, records):
    import pexpect
    rid = selected[0]['report_id']
    marker = OUT / 'remote_groups' / (rid + '_started.json')
    finished = OUT / 'remote_groups' / (rid + '_finished.json')
    if marker.exists() and not finished.exists():
        raise ValueError('Uncertain remote group; recover original remote records before resuming')
    verify_manifest()
    if not budget_ok(records):
        raise ValueError('Gross budget reserve reached')
    write_once(marker, dict(report_id=rid, calls=[identity(r) for r in selected], started_unix=time.time()))
    common = base64.b64encode((OUT / 'pilot_common.py').read_bytes()).decode()
    worker = base64.b64encode((OUT / 'pilot_video_worker.py').read_bytes()).decode()
    boot = ('import base64,types,sys; m=types.ModuleType("pilot_common"); sys.modules["pilot_common"]=m; '
            f'exec(compile(base64.b64decode({common!r}),"pilot_common","exec"),m.__dict__); '
            f'exec(compile(base64.b64decode({worker!r}),"pilot_video_worker","exec"),{{"__name__":"__main__"}})')
    remote_cmd = 'PYTHONDONTWRITEBYTECODE=1 /home/azureuser/Capstone-14/.venv/bin/python -B -u -c ' + shlex.quote(boot)
    child = pexpect.spawn('/usr/bin/ssh', ['-T', '-o', 'ConnectTimeout=15', '-o', 'StrictHostKeyChecking=yes',
                          '-o', 'UpdateHostKeys=no', '-o', 'PubkeyAuthentication=no', '-o', 'PreferredAuthentications=password',
                          '-o', 'NumberOfPasswordPrompts=1', 'azureuser@172.191.169.231', remote_cmd],
                          encoding='utf-8', echo=False, timeout=30, maxread=65536)
    child.delaybeforesend = 0
    child.expect('password:')
    child.sendline(password)
    child.expect('@@READY@@')
    evidence = read('remote_readonly_audit_result_attempt3.json')
    payload = dict(rows=selected, api_key=key, source_files=evidence['files'],
                   completed=[dict(status=r['status'], usage={'gross_usd': r['usage']['gross_usd']}) for r in records],
                   worker_sha256=sha((OUT / 'pilot_video_worker.py').read_bytes()),
                   video_runtime=dict(python=evidence['python'], httpx=evidence['packages']['httpx']['version']))
    encoded = base64.b64encode(json.dumps(payload).encode()).decode()
    for offset in range(0, len(encoded), 512):
        child.sendline(encoded[offset:offset + 512])
    child.sendline('@@END_INPUT@@')
    received = 0
    while True:
        event = child.expect([r'@@RESULT@@([^\r\n]+)\r?\n', r'@@WORKER_ERROR@@([^\r\n]+)\r?\n', pexpect.EOF, pexpect.TIMEOUT], timeout=30)
        if event == 0:
            record = json.loads(child.match.group(1))
            receive(selected[received], record, records)
            received += 1
        elif event == 1:
            info = json.loads(child.match.group(1))
            write_once(OUT / 'remote_groups' / (rid + '_error.json'), info)
            raise ValueError('Remote worker stopped: ' + info['error_type'] + '; inspect retained error evidence')
        elif event == 2:
            child.close()
            if received != 5 or child.exitstatus != 0:
                raise ValueError('Remote result delivery incomplete; no automatic retry')
            break
        # TIMEOUT only polls; the original client's timeout remains 900s.
    write_once(finished, dict(report_id=rid, completed=received, finished_unix=time.time()))


def no_video(row, key, records):
    verify_manifest()
    if not budget_ok(records):
        raise ValueError('Gross budget reserve reached')
    data = json.dumps(row['body']).encode()
    verify_wire(row['proposed_wire_sha256'], data)
    record = dict(condition='no_video', k=row['k'], call_id=row['call_id'], report_id=row['report_id'],
                  field_ids=row['field_ids'], status='in_flight', started_unix=time.time(),
                  snapshot_sha256=row['snapshot_sha256'], expected_wire_sha256=row['proposed_wire_sha256'],
                  actual_wire_sha256=sha(data), wire_bytes=len(data), request_snapshot=row['body'], endpoint=URL,
                  runner_sha256=sha(Path(__file__).read_bytes()), runtime=dict(python=sys.version, client='urllib.request'))
    write_once(OUT / 'attempts' / (identity(row) + '.json'), record)
    before = time.perf_counter()
    try:
        req = urllib.request.Request(URL, data=data, headers={'x-goog-api-key': key, 'Content-Type': 'application/json'}, method='POST')
        verify_wire(row['proposed_wire_sha256'], req.data)
        try:
            with urllib.request.urlopen(req, timeout=180) as response:
                status, text = response.status, response.read().decode()
        except urllib.error.HTTPError as error:
            status, text = error.code, error.read().decode(errors='replace')
        record.update(http_status=status, raw_response_text=text, api_latency_s=time.perf_counter() - before)
        raw = json.loads(text)
        record['raw_response'] = raw
        if status != 200:
            raise ValueError('HTTP failure; no automatic retry')
        record['usage'] = usage(raw.get('usageMetadata'))
        record['answer'], record['predictions'] = parse_result(raw, row['field_ids'])
        record.update(status='succeeded', valid=True)
    except Exception as error:
        record.update(status='failed', valid=False, error_type=type(error).__name__,
                      error_message=str(error) if isinstance(error, ValueError) else 'Transport/runtime failure; remote outcome may be uncertain')
    record.update(finished_unix=time.time())
    record.setdefault('api_latency_s', time.perf_counter() - before)
    receive(row, record, records)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--execute-pilot', action='store_true')
    args = parser.parse_args()
    pilot = prepare()
    verify_manifest()
    if not args.execute_pilot:
        print(json.dumps(dict(mode='offline', calls=20, pilot_videos=read('execution_order.json')['pilot_videos'], source_checks='passed')))
        return
    with (OUT / 'pilot.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        records = existing(pilot)
        if len(records) == 20:
            progress(records, 'pilot_complete_waiting_for_phase3_confirmation')
            return
        key = load_key()
        password = getpass.getpass('Azure SSH password (memory only): ')
        try:
            for rid in read('execution_order.json')['pilot_videos']:
                for condition in ['video', 'no_video']:
                    group = [r for r in pilot if r['report_id'] == rid and r['condition'] == condition]
                    done = {identity(r) for r in records}
                    pending = [r for r in group if identity(r) not in done]
                    if not pending:
                        continue
                    if condition == 'video':
                        if len(pending) != 5:
                            raise ValueError('Partial remote group requires manual recovery')
                        video_group(pending, key, password, records)
                    else:
                        for row in pending:
                            no_video(row, key, records)
            assert len(records) == 20
            progress(records, 'pilot_complete_waiting_for_phase3_confirmation')
        except Exception as error:
            progress(records, 'stopped_for_review')
            write_once(OUT / ('pilot_stop_' + str(time.time_ns()) + '.json'), dict(error_type=type(error).__name__,
                       reason=str(error) if isinstance(error, ValueError) else 'Runtime/SSH error; inspect retained evidence; no automatic retry'))
            raise


if __name__ == '__main__':
    main()
