"""Prespecified secondary 12/8-only analysis; never replaces the 73-video result."""
import csv
import json
from pathlib import Path
import numpy as np
from analyze_full import read_old, metrics, interval, csv_save, SEED, DRAWS, CONDITIONS, KS

OUT = Path(__file__).resolve().parent


def main():
    assert json.loads((OUT / 'summary.json').read_text())['completed_calls'] == 730
    plan = json.loads((OUT / 'calendar_sensitivity_plan.json').read_text())['secondary_calendar_day_sensitivity']
    with (OUT / 'calendar_audit.csv').open(newline='') as f:
        video_rows = list(csv.DictReader(f))
    videos = sorted(r['report_id'] for r in video_rows if r['dates_eastern'] == plan['date'] and r['conditions_same_single_day'] == 'True')
    assert len(videos) == plan['expected_videos'] == 71
    with (OUT / 'per_field.csv').open(newline='') as f:
        fields = [r for r in csv.DictReader(f) if r['report_id'] in videos]
    old, full_truth, full_videos = read_old()
    assert set(videos) == set(full_videos) - set(plan['exclude_only_two_retained_pilot_videos'])
    truth = {key: val for key, val in full_truth.items() if key[0] in videos}
    assert len(truth) == plan['expected_targets_per_condition_k'] == 2272
    old = {ck: {key: pred for key, pred in a.items() if key in truth} for ck, a in old.items()}
    new = {(c, k): {} for c in CONDITIONS for k in KS}
    for r in fields:
        new[r['condition'], int(r['k'])][r['report_id'], r['field_id']] = r['prediction']
    assert all(set(a) == set(truth) for a in new.values())
    idx = np.random.default_rng(SEED).integers(0, 71, (DRAWS, 71))
    path = OUT / 'bootstrap_indices_day_20261208.npy'
    if path.exists():
        assert np.array_equal(np.load(path), idx)
    else:
        np.save(path, idx)
    results = {stage: metrics(a, truth, videos, idx) for stage, a in [('old_same_subset', old), ('new_same_day', new)]}
    output = []
    for stage, m in results.items():
        r = dict(stage=stage, collection_date=plan['date'] if stage == 'new_same_day' else 'original_runs', videos=71, targets=2272, primary=False)
        for c in CONDITIONS + ['gain']:
            for suffix, value in zip(['pp', 'ci_low', 'ci_high'], interval(*m[c, 'change'])):
                r[c + '_change_' + suffix] = value
        output.append(r)
    csv_save('same_calendar_day_sensitivity.csv', output)
    n, o = results['new_same_day']['gain', 'change'], results['old_same_subset']['gain', 'change']
    comparison = interval(n[0] - o[0], n[1] - o[1])
    summary = dict(primary=False, date=plan['date'], videos=71, targets=2272, old_same_subset=interval(*o),
                   new_same_day=interval(*n), new_minus_old_same_subset=comparison,
                   all_conditions_share_secondary_draws=True, draws=DRAWS, seed=SEED,
                   main_conclusion_supported=interval(*n)[2] < 0)
    (OUT / 'same_calendar_day_sensitivity.json').write_text(json.dumps(summary, indent=2) + '\n')
    print(json.dumps(summary, indent=2))


if __name__ == '__main__':
    main()
