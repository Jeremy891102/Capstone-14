"""Select reviewed contiguous blocks; preserve all raw attempts and their costs."""
import hashlib
import json
import collection_ledger as previous
from pilot_common import identity, budget_ok as original_budget_ok

OUT = previous.OUT


def review():
    previous.review()
    r = json.loads((OUT/'delivery_interruption_review_20261209.json').read_text())
    assert r['report_id'] == 'hdepic-dense-004'
    assert r['namespace'] == 'block_retries/hdepic-dense-004/attempt_2'
    assert r['known_superseded_successes'] == 14
    assert r['unknown_billing_reserve_usd'] == previous.unknown_reserve()
    for e in r['original_records']:
        if hashlib.sha256((OUT/e['path']).read_bytes()).hexdigest() != e['sha256']:
            raise ValueError('Original interrupted004 record changed')
    return r


def call_path(row):
    r = review()
    if row['report_id'] == r['report_id']:
        return OUT/r['namespace']/'calls'/(identity(row)+'.json')
    return previous.call_path(row)


def attempt_path(row):
    p = call_path(row)
    return p.parent.parent/'attempts'/p.name


def known_billing_records(primary_records):
    r = review()
    if any(p.get('report_id') == r['report_id'] and p.get('collection_attempt',1) != 2 for p in primary_records):
        raise ValueError('Original004 success must not be counted twice')
    return previous.known_billing_records(primary_records) + [json.loads((OUT/e['path']).read_text()) for e in r['original_records']]


def unknown_reserve():
    return previous.unknown_reserve()


def budget_ok(primary_records):
    return original_budget_ok(known_billing_records(primary_records), budget=100-unknown_reserve())


def all_attempt_paths():
    return previous.all_attempt_paths() + sorted((OUT/review()['namespace']/'calls').glob('*.json'))
