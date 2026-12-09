"""Independent offline checks of preserved responses, scoring, costs and bootstrap."""
import csv
import hashlib
import json
import subprocess
from collections import Counter, defaultdict
from decimal import Decimal
from pathlib import Path
import numpy as np
from collection_ledger_after_delivery import call_path, all_attempt_paths, review
from run_remaining_after_delivery import load_key

OUT = Path(__file__).resolve().parent


def read_csv(name):
    with (OUT/name).open(newline='') as f:
        return list(csv.DictReader(f))


def main():
    # The generation guard must execute in the approved generation interpreter.
    subprocess.run(['/usr/bin/python3','-B','-c',
                    'from run_remaining_after_delivery import verify_manifest; verify_manifest()'],
                   cwd=OUT,check=True)
    review()
    summary = json.loads((OUT/'summary.json').read_text())
    assert summary['completed_calls'] == 730
    rows = [json.loads(s) for s in (OUT/'proposed_requests.jsonl').read_text().splitlines()]
    fields = read_csv('per_field.csv')
    assert len(fields) == 9344
    field_lookup = {(f['condition'],int(f['k']),f['report_id'],f['field_id']):f for f in fields}
    truth = {(r['report_id'],r['field_id']):r['target'] for r in read_csv('baseline_per_field.csv')}
    assert len(truth) == 2336
    totals, counts, hashes = Counter(), Counter(), {}
    for row in rows:
        p = call_path(row)
        r = json.loads(p.read_text())
        assert r['status'] == 'succeeded'
        assert r['actual_wire_sha256'] == r['expected_wire_sha256'] == row['proposed_wire_sha256']
        assert r['request_snapshot']['generationConfig'] == dict(maxOutputTokens=32768,thinkingConfig=dict(thinkingLevel='MEDIUM'),responseMimeType='application/json')
        raw = json.loads(r['raw_response_text'])
        assert raw == r['raw_response'] and raw['modelVersion'] == 'gemini-4-argon'
        candidate = raw['candidates'][0]
        assert len(raw['candidates']) == 1 and candidate['finishReason'] == 'STOP'
        answer = json.loads(''.join(p.get('text','') for p in candidate['content']['parts'] if not p.get('thought')))
        assert answer == r['predictions'] and set(answer) == set(row['field_ids'])
        for fid, pred in answer.items():
            assert pred in list('ABCDE') and len(pred) == 1
            f = field_lookup[row['condition'],row['k'],row['report_id'],fid]
            assert f['target'] == truth[row['report_id'],fid] and f['prediction'] == pred
            correct = int(pred == truth[row['report_id'],fid])
            assert correct == int(f['correct'])
            totals[row['condition'],row['k']] += correct
            counts[row['condition'],row['k']] += 1
        hashes[str(p.relative_to(OUT))] = hashlib.sha256(p.read_bytes()).hexdigest()
    assert set(counts.values()) == {2336}
    known, successes, unknown = Decimal(0), 0, 0
    paths = all_attempt_paths()
    assert len(paths) == 745 and len(set(paths)) == 745
    for p in paths:
        r = json.loads(p.read_text())
        if r.get('usage') is None:
            unknown += 1
            assert r['status'] == 'failed' and r['report_id'] == 'hdepic-dense-058'
            continue
        successes += 1
        assert r['status'] == 'succeeded' and r['raw_response']['modelVersion'] == 'gemini-4-argon'
        u = r['raw_response']['usageMetadata']
        i,c,o,t = [u.get(k,0) for k in ['promptTokenCount','cachedContentTokenCount','candidatesTokenCount','thoughtsTokenCount']]
        assert i+o+t == u['totalTokenCount'] and 0 <= c <= i
        known += (Decimal(i-c)*4+Decimal(c)*Decimal('.2')+Decimal(o+t)*20)/1000000
    assert successes == 744 and unknown == 1
    assert known == Decimal(summary['gross_usd'])
    assert Decimal(summary['superseded_gross_usd']) == Decimal('1.2703846')
    assert known+Decimal('4.849664') == Decimal(summary['gross_budget_envelope_usd']) <= 100
    sources = json.loads((OUT/'source_provenance.json').read_text())
    for e in sources:
        assert hashlib.sha256(Path(e['path']).read_bytes()).hexdigest() == e['sha256'], e['path']
    pilot = json.loads((OUT/'raw_response_hashes.json').read_text())
    assert len(pilot) == 20
    for name, e in pilot.items():
        assert hashlib.sha256((OUT/'calls'/name).read_bytes()).hexdigest() == e['file_sha256']
    videos = sorted({f['report_id'] for f in fields})
    by_video = defaultdict(Counter)
    for f in fields:
        by_video[f['report_id']][f['condition'],int(f['k'])] += int(f['correct'])
    difference = np.array([by_video[v]['video',32]-by_video[v]['no_video',32]-by_video[v]['video',8]+by_video[v]['no_video',8] for v in videos])
    idx = np.load(OUT/'bootstrap_indices.npy')
    assert idx.shape == (10000,73)
    assert np.array_equal(idx,np.random.default_rng(20261027).integers(0,73,(10000,73)))
    draws = np.array([sum(int(difference[j]) for j in sample)/(73*32)*100 for sample in idx])
    primary = [float(difference.sum()/(73*32)*100),*np.quantile(draws,[.025,.975]).tolist()]
    assert np.allclose(primary,summary['new_primary'],atol=1e-10,rtol=0)
    calendar = read_csv('calendar_audit.csv')
    assert len(calendar) == 73 and all(r['conditions_same_single_day']=='True' for r in calendar)
    day_counts = Counter(r['dates_eastern'] for r in calendar)
    assert day_counts == {'2026-12-07':2,'2026-12-08':62,'2026-12-09':9}
    secondary = json.loads((OUT/'same_calendar_day_sensitivity.json').read_text())
    assert secondary['videos'] == 62 and secondary['targets'] == 1984
    key = load_key().encode()
    for p in OUT.rglob('*'):
        if p.is_file():
            b = p.read_bytes()
            assert key not in b and (b'NYU'+b'datascience') not in b,str(p)
    result = dict(status='passed',primary_calls=730,all_body_hashes_matched=True,scored_fields=9344,
                  model_attempts=745,successful_responses=744,unknown_usage_attempts=1,known_gross_usd=str(known),
                  budget_envelope_usd=summary['gross_budget_envelope_usd'],unchanged_original_source_files=len(sources),
                  unchanged_pilot_calls=20,correct_counts={f'{c}/k{k}':v for (c,k),v in totals.items()},
                  independently_reproduced_primary=primary,calendar_videos=dict(day_counts),
                  max_video_collection_window_s=max(float(r['collection_window_s']) for r in calendar),
                  historical_runtime_backend_limits='Accepted evidence limits remain; do not claim identical immutable weights or recorded historical wire bytes')
    (OUT/'completion_audit.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result,indent=2))


if __name__ == '__main__':
    main()
