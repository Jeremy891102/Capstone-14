"""Select a complete reviewed block without erasing old records or their costs."""
import hashlib
import json
from pathlib import Path
from pilot_common import identity, RESERVE_USD, budget_ok as original_budget_ok

OUT = Path(__file__).resolve().parent
REVIEW = OUT / 'sleep_timeout_review_20261208.json'


def review():
    r = json.loads(REVIEW.read_text())
    assert r['report_id'] == 'hdepic-dense-058'
    assert r['namespace'] == 'block_retries/hdepic-dense-058/attempt_2'
    assert r['unknown_billing_reserve_usd'] == RESERVE_USD
    assert r['known_superseded_successes'] == 9 and r['unknown_timeout_attempts'] == 1
    for entry in r['original_records']:
        if hashlib.sha256((OUT / entry['path']).read_bytes()).hexdigest() != entry['sha256']:
            raise ValueError('Original interrupted-block record changed; do not send')
    return r


def base_path(row):
    r = review()
    return OUT / r['namespace'] if row['report_id'] == r['report_id'] else OUT


def call_path(row):
    return base_path(row) / 'calls' / (identity(row) + '.json')


def attempt_path(row):
    return base_path(row) / 'attempts' / (identity(row) + '.json')


def known_billing_records(primary_records):
    r = review()
    if any(p.get('report_id') == r['report_id'] and p.get('collection_attempt', 1) != 2 for p in primary_records):
        raise ValueError('Interrupted original block must not be counted twice')
    old = [json.loads((OUT / e['path']).read_text()) for e in r['original_records'] if e['status'] == 'succeeded']
    return list(primary_records) + old


def unknown_reserve():
    return review()['unknown_billing_reserve_usd']


def budget_ok(primary_records):
    return original_budget_ok(known_billing_records(primary_records), budget=100 - unknown_reserve())


def all_attempt_paths():
    r = review()
    return sorted((OUT / 'calls').glob('*.json')) + sorted((OUT / r['namespace'] / 'calls').glob('*.json'))
