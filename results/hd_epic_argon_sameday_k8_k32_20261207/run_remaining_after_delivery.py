"""Resume after reviewed delivery interruption; 20 pilot calls remain untouched."""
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
from datetime import datetime, timezone
from run_pilot import verify_manifest as verify_pilot_manifest
from collection_ledger_after_delivery import call_path, attempt_path, known_billing_records, budget_ok, review, unknown_reserve

from pilot_common import URL, digest, identity, parse_result, sha, usage, verify_wire, write_once

OUT = Path(__file__).resolve().parent
SEED = 20261027
MANIFEST = 'full_manifest_after_delivery_20261209.json'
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


def ordered_requests():
    rows = [json.loads(s) for s in (OUT / 'proposed_requests.jsonl').read_text().splitlines()]
    indexed = {identity(r): r for r in rows}
    order = read('execution_order.json')
    if len(indexed) != 730 or len(order['call_order']) != 730 or set(indexed) != set(order['call_order']):
        raise ValueError('Full cohort or frozen order differs')
    return [indexed[name] for name in order['call_order']]


def check_existing(row, r):
    if (r.get('status') != 'succeeded' or r.get('actual_wire_sha256') != row['proposed_wire_sha256'] or
        r.get('snapshot_sha256') != row['snapshot_sha256'] or
        any(r.get(key) != row[key] for key in ['condition', 'k', 'call_id', 'report_id', 'field_ids'])):
        raise ValueError('Existing failed/changed result requires review')
    answer, predictions = parse_result(r['raw_response'], row['field_ids'])
    if answer != r['answer'] or predictions != r['predictions'] or usage(r['raw_response']['usageMetadata']) != r['usage']:
        raise ValueError('Saved result evidence differs')


def prepare():
    verify_pilot_manifest()
    review()
    rows = ordered_requests()
    if rows[:20] != read('pilot_plan.json'):
        raise ValueError('Pilot reuse cohort differs from frozen order')
    auth = read('full_authorization_20261208.json')
    if auth['phase3_authorized'] is not True or auth['new_calls_max'] != 710 or auth['gross_budget_usd'] != 100:
        raise ValueError('Missing exact remaining-run authorization')
    prices = read('pricing_observation_20261208.json')
    if prices['usd_per_million_tokens'] != {'input': 4.0, 'cache_read': .2, 'output_response_and_reasoning': 20.0}:
        raise ValueError('Prices differ from verified accounting; stop for review')
    for row in rows:
        if row['endpoint'] != URL or digest(row['body']) != row['snapshot_sha256']:
            raise ValueError('Frozen source request differs')
        if row['condition'] == 'no_video':
            verify_wire(row['proposed_wire_sha256'], json.dumps(row['body']).encode())
    names = ['pilot_common.py', 'pilot_video_worker.py', 'run_pilot.py', 'run_remaining.py',
             'run_remaining_after_network_review.py', 'run_remaining_after_sleep_timeout.py', 'video_worker_after_delivery.py', 'collection_ledger.py', 'test_collection_ledger.py', 'sleep_timeout_review_20261208.json', 'full_transport_review_20261208.json', 'test_remaining_guards.py', 'full_authorization_20261208.json', 'pricing_observation_20261208.json',
             'pilot_manifest_runtime_checked.json', 'pilot_plan.json', 'execution_order.json',
             'proposed_requests.jsonl', 'request_hashes.csv', 'remote_readonly_audit_result_attempt3.json', 'run_remaining_after_delivery.py', 'collection_ledger_after_delivery.py', 'test_delivery_ledger.py', 'delivery_interruption_review_20261209.json']
    freeze(MANIFEST, dict(phase='remaining_71_videos', total_calls=730, new_successful_cases_max=710, max_total_model_attempts=745, pilot_retained=20, unknown_billing_reserve_usd=unknown_reserve(),
                         phase3_authorized=True, gross_budget_usd=100, local_python=sys.version,
                         source_hashes={name: sha((OUT / name).read_bytes()) for name in names}))
    return rows


def verify_manifest():
    verify_pilot_manifest()
    m = read(MANIFEST)
    if sys.version != m['local_python'] or m['phase3_authorized'] is not True:
        raise ValueError('Full-run runtime or authorization differs')
    for name, expected in m['source_hashes'].items():
        if sha((OUT / name).read_bytes()) != expected:
            raise ValueError('Full-run manifest mismatch: ' + name)
    if time.time() < datetime(2026, 12, 8, 5, tzinfo=timezone.utc).timestamp():
        raise ValueError('Do not start before 2026-12-08 00:00 America/New_York')


def existing(rows):
    records = []
    permitted = {identity(row) + '.json' for row in rows}
    if any(f.name not in permitted for f in (OUT / 'calls').glob('*.json')):
        raise ValueError('Unplanned result exists; reconcile all billed attempts first')
    for row in rows:
        path = call_path(row)
        if path.exists():
            r = json.loads(path.read_text())
            check_existing(row, r)
            records.append(r)
        elif attempt_path(row).exists():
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
    billed = known_billing_records(records)
    known = sum(r.get('usage', {}).get('gross_usd', 0) for r in billed)
    extra_unknown = sum('usage' not in r for r in records)
    summary = dict(state=state, completed=len(records), succeeded=sum(r['status']=='succeeded' for r in records),
                   successful_api_responses=sum(r['status']=='succeeded' for r in billed),
                   gross_usd=known, unknown_billing=1+extra_unknown, unknown_billing_reserve_usd=unknown_reserve(),
                   budget_envelope_usd=known+unknown_reserve(), retained_superseded_successes=14,
                   primary_blocks_replaced=['hdepic-dense-058','hdepic-dense-004'], phase3_started=True)
    (OUT/'full_status.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(json.dumps(summary),flush=True)


def receive(row, record, records):
    if (record['actual_wire_sha256'] != row['proposed_wire_sha256'] or
        record['snapshot_sha256'] != row['snapshot_sha256'] or record['call_id'] != row['call_id']):
        write_once(OUT / ('unexpected_remote_record_' + str(time.time_ns()) + '.json'), record)
        raise ValueError('Remote record identity mismatch')
    write_once(call_path(row), record)
    records.append(record)
    with (OUT / 'full_events.jsonl').open('a') as f:
        f.write(json.dumps({k: record.get(k) for k in ['condition', 'k', 'call_id', 'started_unix', 'finished_unix', 'status', 'usage', 'api_latency_s', 'actual_wire_sha256', 'collection_attempt']}) + '\n')
    progress(records, 'running' if record['status'] == 'succeeded' else 'stopped_for_review')
    if record['status'] != 'succeeded':
        raise ValueError('Failed/invalid/uncertain call; no automatic retry')


def video_group(selected, key, password, records):
    import pexpect
    rid = selected[0]['report_id']
    transport_review = read('full_transport_review_20261208.json')
    suffix = ''
    if rid == transport_review['report_id']:
        original = OUT / transport_review['original_local_group_marker']
        if sha(original.read_bytes()) != transport_review['original_marker_sha256'] or transport_review['new_api_calls'] != 0:
            raise ValueError('Unstarted SSH-attempt review evidence differs')
        suffix = '_after_network_review'
    if rid == review()['report_id']:
        suffix = '_after_delivery_review'
    marker = OUT / 'remote_groups' / (rid + suffix + '_started.json')
    finished = OUT / 'remote_groups' / (rid + suffix + '_finished.json')
    if marker.exists() and not finished.exists():
        raise ValueError('Uncertain remote group; recover original remote records before resuming')
    verify_manifest()
    if not budget_ok(records):
        raise ValueError('Gross budget reserve reached')
    write_once(marker, dict(report_id=rid, calls=[identity(r) for r in selected], started_unix=time.time()))
    common = base64.b64encode((OUT / 'pilot_common.py').read_bytes()).decode()
    worker = base64.b64encode((OUT / 'video_worker_after_delivery.py').read_bytes()).decode()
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
                   completed=[dict(status=r['status'], usage={'gross_usd': r['usage']['gross_usd']}) for r in known_billing_records(records)],
                   output_namespace=review()['namespace'] if rid == review()['report_id'] else '',
                   unknown_billing_reserve_usd=unknown_reserve(),
                   worker_sha256=sha((OUT / 'video_worker_after_delivery.py').read_bytes()),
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
    record['collection_attempt'] = 2 if row['report_id'] == review()['report_id'] else 1
    write_once(attempt_path(row), record)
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
    parser.add_argument('--execute-remaining', action='store_true')
    args = parser.parse_args()
    rows = prepare()
    verify_manifest()
    records = existing(rows)
    if not args.execute_remaining:
        print(json.dumps(dict(mode='offline', total_calls=730, retained=len(records), pending=730-len(records), checks='passed')))
        return
    with (OUT / 'full.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        records = existing(rows)
        if len(records) == 730:
            progress(records, 'completed')
            return
        key = load_key()
        password = getpass.getpass('Azure SSH password (memory only): ')
        if not (OUT / 'full_started_20261208.json').exists():
            write_once(OUT / 'full_started_20261208.json', dict(started_unix=time.time(), retained_pilot=20,
                       already_completed=len(records), planned_total=730, phase3_authorized=True, gross_budget_usd=100))
        try:
            for rid in read('execution_order.json')['videos']:
                for condition in ['video', 'no_video']:
                    group = [r for r in rows if r['report_id'] == rid and r['condition'] == condition]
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
            if len(records) != 730:
                raise ValueError('Full-run coverage incomplete')
            progress(records, 'completed')
        except Exception as error:
            progress(records, 'stopped_for_review')
            write_once(OUT / ('full_stop_' + str(time.time_ns()) + '.json'), dict(error_type=type(error).__name__,
                       reason=str(error) if isinstance(error, ValueError) else 'Runtime/SSH error; inspect retained evidence; no automatic retry'))
            raise


if __name__ == '__main__':
    main()
