"""Offline paired video bootstrap. Never contacts a model or edits raw responses."""
import argparse
import csv
import hashlib
import io
import json
import subprocess
import sys
from collections import defaultdict
from datetime import datetime
from decimal import Decimal
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np
from pilot_common import identity, parse_result, usage
from collection_ledger_after_delivery import call_path, all_attempt_paths, review, unknown_reserve

OUT = Path(__file__).resolve().parent
FOLLOWUPS = OUT.parent / 'hd_epic_video_gain_followups_20261207'
TZ = ZoneInfo('America/New_York')
SEED, DRAWS = 20261027, 10000
CONDITIONS = ['video', 'no_video']
KS = [8, 32]


def ratio(num, den, idx):
    num, den = np.asarray(num), np.asarray(den)
    sampled_den = den[idx].sum(axis=1)
    if den.sum() <= 0 or np.any(sampled_den <= 0):
        raise ValueError('Zero bootstrap denominator; do not silently drop resamples')
    return float(num.sum() / den.sum() * 100), num[idx].sum(axis=1) / sampled_den * 100


def interval(point, draws):
    lo, hi = np.quantile(draws, [.025, .975])
    return float(point), float(lo), float(hi)


def csv_save(name, rows):
    with (OUT / name).open('w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator='\n')
        w.writeheader()
        w.writerows(rows)


def read_csv(path):
    with path.open(newline='') as f:
        return list(csv.DictReader(f))


def read_old():
    answers = {(c, k): {} for c in CONDITIONS for k in KS}
    truth = {}
    for r in read_csv(OUT / 'baseline_per_field.csv'):
        k, key = int(r['k']), (r['report_id'], r['field_id'])
        if key in truth:
            assert truth[key] == r['target']
        truth[key] = r['target']
        for c in CONDITIONS:
            pred = r['old_video_prediction'] if c == 'video' else r['old_no_video_prediction']
            answers[c, k][key] = pred
    videos = sorted({key[0] for key in truth})
    assert len(truth) == 2336 and len(videos) == 73
    frozen = Path('/Users/jeremy/Documents/ChatGPT/Capstone/results/hd_epic_argon_novideo_batching_20261125/inputs')
    gt_bytes = (frozen / 'evaluation_only.jsonl').read_bytes()
    assert hashlib.sha256(gt_bytes).hexdigest() == json.loads((frozen / 'manifest.json').read_text())['files_sha256']['evaluation_only.jsonl']
    assert truth == {(r['report_id'], r['field_id']): r['target'] for r in map(json.loads, gt_bytes.decode().splitlines())}
    for a in answers.values():
        assert set(a) == set(truth)
    return answers, truth, videos


def metrics(answers, truth, videos, idx):
    vi = {v: i for i, v in enumerate(videos)}
    def per_video(values):
        result = np.zeros(len(videos), dtype=np.int64)
        for (rid, fid), value in values:
            result[vi[rid]] += int(value)
        return result
    ones = per_video((key, 1) for key in truth)
    assert np.all(ones == 32)
    result = {}
    for k in KS:
        for c in CONDITIONS:
            a = answers[c, k]
            result[c, k] = ratio(per_video((key, a[key] == target) for key, target in truth.items()), ones, idx)
        v, n = result['video', k], result['no_video', k]
        result['gain', k] = (v[0] - n[0], v[1] - n[1])
        numerator = per_video((key, answers['video', k][key] == target and answers['no_video', k][key] != target) for key, target in truth.items())
        denominator = per_video((key, answers['no_video', k][key] != target) for key, target in truth.items())
        result['rescue', k] = ratio(numerator, denominator, idx)
        result['rescue_counts', k] = (int(numerator.sum()), int(denominator.sum()))
    for c in CONDITIONS + ['gain', 'rescue']:
        a, b = result[c, 8], result[c, 32]
        result[c, 'change'] = (b[0] - a[0], b[1] - a[1])
    return result


def old_analysis():
    answers, truth, videos = read_old()
    idx = np.random.default_rng(SEED).integers(0, len(videos), (DRAWS, len(videos)))
    reference = subprocess.check_output(['git', 'show', '19a3b4a7:experiments/qwen35_122b_hdepic_ksweep_20261130/bootstrap_indices.npy'], cwd=OUT.parents[1])
    assert np.array_equal(idx, np.load(io.BytesIO(reference))), 'Original shared bootstrap indices differ'
    m = metrics(answers, truth, videos, idx)
    primary = interval(*m['gain', 'change'])
    refs = read_csv(FOLLOWUPS / 'k_changes.csv')
    ref = next(r for r in refs if r['model'] == 'Argon' and r['change'] == 'k=8->32')
    assert np.allclose(primary, [float(ref[key]) for key in ['gain_pp', 'gain_ci_low', 'gain_ci_high']], atol=.000051, rtol=0)
    rescue = {}
    for k in KS:
        rescue[k] = interval(*m['rescue', k])
        ref = next(r for r in read_csv(FOLLOWUPS / 'rescue_rates.csv') if r['model'] == 'Argon' and int(r['k']) == k)
        assert np.allclose(rescue[k], [float(ref[key]) for key in ['rescue_pct', 'rescue_ci_low', 'rescue_ci_high']], atol=.000051, rtol=0)
    return dict(primary=primary, rescue=rescue, videos=73, draws=DRAWS, seed=SEED, matched_followups=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--verify-old', action='store_true')
    args = parser.parse_args()
    verified = old_analysis()
    (OUT / 'analysis_baseline_check.json').write_text(json.dumps(verified, indent=2) + '\n')
    if args.verify_old:
        print(json.dumps(verified, indent=2))
        return
    old, truth, videos = read_old()
    idx = np.random.default_rng(SEED).integers(0, 73, (DRAWS, 73))
    idx_path = OUT / 'bootstrap_indices.npy'
    if idx_path.exists():
        assert np.array_equal(np.load(idx_path), idx)
    else:
        np.save(idx_path, idx)
    rows = [json.loads(s) for s in (OUT / 'proposed_requests.jsonl').read_text().splitlines()]
    by_name = {identity(r): r for r in rows}
    order = json.loads((OUT / 'execution_order.json').read_text())['call_order']
    rows = [by_name[name] for name in order]
    missing = [identity(r) for r in rows if not call_path(r).exists()]
    if missing:
        raise ValueError(f'Full analysis requires all 730 calls; {len(missing)} still missing')
    new = {(c, k): {} for c in CONDITIONS for k in KS}
    calls, fields, receipts = [], [], {}
    primary_paths = set()
    calendar = defaultdict(list)
    exact_total = Decimal(0)
    for sequence, row in enumerate(rows, 1):
        path = call_path(row)
        primary_paths.add(str(path.relative_to(OUT)))
        r = json.loads(path.read_text())
        assert r['actual_wire_sha256'] == row['proposed_wire_sha256'] == r['expected_wire_sha256']
        assert r['snapshot_sha256'] == row['snapshot_sha256']
        if r['status'] != 'succeeded':
            raise ValueError('Unreviewed failed/invalid call; preserve and review before formal analysis')
        answer, predictions = parse_result(r['raw_response'], row['field_ids'])
        u = usage(r['raw_response']['usageMetadata'])
        assert answer == r['answer'] and predictions == r['predictions'] and u == r['usage']
        exact_cost = (Decimal(u['input_tokens'] - u['cached_tokens']) * 4 + Decimal(u['cached_tokens']) * Decimal('.2') + Decimal(u['output_including_thinking']) * 20) / 1000000
        exact_total += exact_cost
        start = datetime.fromtimestamp(r['started_unix'], TZ)
        end = datetime.fromtimestamp(r['finished_unix'], TZ)
        call = dict(sequence=sequence, condition=row['condition'], k=row['k'], report_id=row['report_id'], call_id=row['call_id'],
                    valid=True, model=r['raw_response']['modelVersion'], **u, api_latency_s=r['api_latency_s'],
                    implicit_cache_hit=u['cached_tokens'] > 0, started_unix=r['started_unix'], finished_unix=r['finished_unix'],
                    start_eastern=start.isoformat(), end_eastern=end.isoformat(), date_eastern=start.date().isoformat(),
                    actual_wire_sha256=r['actual_wire_sha256'], expected_wire_sha256=row['proposed_wire_sha256'],
                    retained_pilot=sequence <= 20, collection_attempt=r.get('collection_attempt', 1), record_path=str(path.relative_to(OUT)))
        calls.append(call)
        calendar[row['report_id']].append(call)
        for position, fid in enumerate(row['field_ids'], 1):
            key = row['report_id'], fid
            assert key in truth and key not in new[row['condition'], row['k']]
            pred, op = predictions[fid], old[row['condition'], row['k']][key]
            new[row['condition'], row['k']][key] = pred
            fields.append(dict(condition=row['condition'], k=row['k'], report_id=key[0], field_id=fid, call_id=row['call_id'], position=position,
                               target=truth[key], prediction=pred, old_prediction=op, correct=int(pred == truth[key]),
                               old_correct=int(op == truth[key]), answer_agrees=int(pred == op), date_eastern=call['date_eastern']))
        receipts[str(path.relative_to(OUT))] = dict(file_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                                   raw_response_text_sha256=hashlib.sha256(r['raw_response_text'].encode()).hexdigest(),
                                   actual_wire_sha256=r['actual_wire_sha256'])
    for a in new.values():
        assert set(a) == set(truth)
    attempt_rows = []
    known_total, unknown_count = Decimal(0), 0
    for path in all_attempt_paths():
        r = json.loads(path.read_text())
        u = r.get('usage')
        cost = None
        if u is not None:
            assert usage(r['raw_response']['usageMetadata']) == u
            cost = (Decimal(u['input_tokens'] - u['cached_tokens']) * 4 + Decimal(u['cached_tokens']) * Decimal('.2') + Decimal(u['output_including_thinking']) * 20) / 1000000
            known_total += cost
        else:
            unknown_count += 1
        attempt_rows.append(dict(record_path=str(path.relative_to(OUT)), condition=r['condition'], k=r['k'], call_id=r['call_id'],
                                 report_id=r['report_id'], status=r['status'], primary=str(path.relative_to(OUT)) in primary_paths,
                                 **{key:(u or {}).get(key) for key in ['input_tokens','cached_tokens','output_tokens','thinking_tokens']},
                                 gross_usd=float(cost) if cost is not None else None,
                                 unknown_billing_reserve_usd=unknown_reserve() if cost is None else 0,
                                 api_latency_s=r['api_latency_s'], actual_wire_sha256=r['actual_wire_sha256']))
    assert len(attempt_rows) == review()['max_total_model_attempts'] == 745 and unknown_count == 1
    reserve = Decimal(str(unknown_reserve()))
    assert known_total + reserve <= Decimal(100), 'Gross cumulative budget envelope exceeded'
    all_metrics = {'old': metrics(old, truth, videos, idx), 'new': metrics(new, truth, videos, idx)}
    accuracy, changes, rescues, drift, rescue_drift = [], [], [], [], []
    for stage, m in all_metrics.items():
        for k in KS:
            row = dict(stage=stage, k=k, targets=2336)
            for c in CONDITIONS + ['gain']:
                for suffix, val in zip(['pct', 'ci_low', 'ci_high'], interval(*m[c, k])):
                    row[c + '_' + suffix] = val
            accuracy.append(row)
            point, lo, hi = interval(*m['rescue', k])
            num, den = m['rescue_counts', k]
            rescues.append(dict(stage=stage, k=k, rescued=num, no_video_wrong=den, rescue_pct=point, ci_low=lo, ci_high=hi))
        row = dict(stage=stage, change='k8_to_k32')
        for c in CONDITIONS + ['gain', 'rescue']:
            for suffix, val in zip(['pp', 'ci_low', 'ci_high'], interval(*m[c, 'change'])):
                row[c + '_' + suffix] = val
        changes.append(row)
    for c in CONDITIONS:
        for k in KS:
            n, o = all_metrics['new'][c, k], all_metrics['old'][c, k]
            point, lo, hi = interval(n[0] - o[0], n[1] - o[1])
            selected = [f for f in fields if f['condition'] == c and f['k'] == k]
            drift.append(dict(condition=c, k=k, targets=2336, new_minus_old_pp=point, ci_low=lo, ci_high=hi,
                              answer_agreement_pct=sum(f['answer_agrees'] for f in selected) / 2336 * 100))
    for k in KS:
        n, o = all_metrics['new']['rescue', k], all_metrics['old']['rescue', k]
        p, lo, hi = interval(n[0] - o[0], n[1] - o[1])
        rescue_drift.append(dict(k=k, new_minus_old_pp=p, ci_low=lo, ci_high=hi))
    n, o = all_metrics['new']['gain', 'change'], all_metrics['old']['gain', 'change']
    p, lo, hi = interval(n[0] - o[0], n[1] - o[1])
    gain_drift = dict(metric='new_minus_old_k8_to_k32_gain_change', pp=p, ci_low=lo, ci_high=hi)
    per_video = []
    for c in CONDITIONS:
        for k in KS:
            for rid in videos:
                fs = [f for f in fields if f['condition'] == c and f['k'] == k and f['report_id'] == rid]
                assert len(fs) == 32
                per_video.append(dict(condition=c, k=k, report_id=rid, targets=32, new_correct=sum(f['correct'] for f in fs),
                                      old_correct=sum(f['old_correct'] for f in fs), agreeing=sum(f['answer_agrees'] for f in fs)))
    calendar_rows = []
    for rid, cs in calendar.items():
        dates = {c['start_eastern'][:10] for c in cs} | {c['end_eastern'][:10] for c in cs}
        assert len(cs) == 10
        calendar_rows.append(dict(report_id=rid, calls=10, dates_eastern=';'.join(sorted(dates)),
                                  conditions_same_single_day=len(dates) == 1,
                                  collection_window_s=max(c['finished_unix'] for c in cs) - min(c['started_unix'] for c in cs),
                                  retained_pilot=all(c['retained_pilot'] for c in cs)))
    costs = []
    for c in CONDITIONS:
        for k in KS:
            cs = [r for r in attempt_rows if r['condition'] == c and r['k'] == k]
            costs.append(dict(condition=c, k=k, calls=len(cs), primary_calls=sum(r['primary'] for r in cs),
                              unknown_usage_attempts=sum(r['gross_usd'] is None for r in cs),
                              unknown_billing_reserve_usd=sum(r['unknown_billing_reserve_usd'] for r in cs),
                              **{name:sum(r[name] or 0 for r in cs) for name in ['input_tokens','cached_tokens','output_tokens','thinking_tokens','gross_usd','api_latency_s']}))
    primary = interval(*all_metrics['new']['gain', 'change'])
    summary = dict(completed_calls=730, videos=73, targets_per_condition_k=2336, format_errors=0,
                   gross_usd=str(known_total), primary_gross_usd=str(exact_total), superseded_gross_usd=str(known_total-exact_total),
                   unknown_usage_attempts=unknown_count, unknown_billing_reserve_usd=str(reserve), gross_budget_envelope_usd=str(known_total+reserve),
                   model_api_attempts=len(attempt_rows), successful_model_responses=744, blocks_recollected=['hdepic-dense-058','hdepic-dense-004'],
                   budget_limit_usd=100, pilot_reused=20, new_primary_cases_after_pilot=710, new_model_attempts_after_pilot=725,
                   bootstrap=dict(unit='video', draws=DRAWS, seed=SEED, indices_file='bootstrap_indices.npy', all_conditions_share_indices=True),
                   old_primary=verified['primary'], new_primary=primary, primary_change_drift=gain_drift,
                   main_conclusion_supported=primary[2] < 0, whole_cohort_single_day=len({c['date_eastern'] for c in calls}) == 1,
                   collection_dates=sorted({c['date_eastern'] for c in calls}), all_video_pairs_same_day=all(c['conditions_same_single_day'] for c in calendar_rows),
                   historical_runtime_and_backend_limits_accepted=True, analysis_python=sys.version, numpy_version=np.__version__)
    for name, data in [('per_call.csv', calls), ('per_field.csv', fields), ('per_video.csv', per_video),
                       ('accuracy_and_gain.csv', accuracy), ('k_changes.csv', changes), ('drift.csv', drift),
                       ('rescue_rates.csv', rescues), ('rescue_drift.csv', rescue_drift), ('calendar_audit.csv', calendar_rows), ('cost_actual.csv', costs)]:
        csv_save(name, data)
    csv_save('gain_change_drift.csv', [gain_drift])
    csv_save('attempts_per_call.csv', attempt_rows)
    (OUT / 'full_raw_response_hashes.json').write_text(json.dumps(receipts, indent=2) + '\n')
    (OUT / 'summary.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
