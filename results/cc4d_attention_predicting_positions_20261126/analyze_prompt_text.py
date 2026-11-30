"""CPU-only supplement; reads only raw/*.jsonl.gz and existing CSV schemas.
Run from any directory: python /path/to/analyze_prompt_text.py
Does not rewrite any existing result CSV. Region order follows scripts/qwen_attention.py.
"""
import csv
import gzip
import json
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent))
from cc4d_attention_predicting_compare import bootstrap_pair, summarize, MEASURES


def slope(sample, key, stat):
    x = np.log2(np.array([r['idx'] + 1 for r in sample], dtype=float))
    y = np.array([r[key][stat] for r in sample], dtype=float)
    _, inv = np.unique([r['q'] for r in sample], return_inverse=True)
    counts = np.bincount(inv)
    xd = x - np.bincount(inv, weights=x)[inv] / counts[inv]
    yd = y - np.bincount(inv, weights=y)[inv] / counts[inv]
    return float(xd @ yd / (xd @ xd))


def paired(sample, stat, kind):
    vals = [float(np.mean([r[k][stat] for r in sample])) if kind == 'mean'
            else slope(sample, k, stat) for k in ('value', 'pred')]
    return *vals, vals[1] - vals[0]


def save(name, rows, schema):
    with (ROOT / schema).open() as f:
        fields = next(csv.reader(f))
    with (ROOT / name).open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fields, lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def main():
    runs = {}
    audit = []
    # Masks: video; before first video; prompt & ~video & ~before; ~prompt.
    # Video tokens occur inside the prompt, so these form a disjoint partition.
    for path in sorted((ROOT / 'raw').glob('*.jsonl.gz')):
        records = []
        residuals = {'value': [], 'pred': []}
        seen = set()
        for line in gzip.open(path, 'rt'):
            r = json.loads(line)
            q = r['report_id'] + r['field_id']  # same question ID as original analysis
            assert q not in seen, (path, q)
            seen.add(q)
            row = dict(rep=r['report_id'], q=q, idx=int(r['index']))
            for key, raw in [('value', 'attention'), ('pred', 'attention_pred')]:
                x = np.asarray(r[raw], dtype=float)
                assert x.shape == (64, 4) and np.isfinite(x).all()
                error = float(abs(x.sum(axis=1) - 1).max())
                # Absolute tolerance in attention fractions, no relative tolerance.
                assert x.min() >= 0 and x.max() <= 1 and error <= 1e-5, (path, q, raw, error)
                residuals[key].append(error)
                row[key] = summarize(x)
                row[key]['prompt_text'] = float(x[:, 2].mean() * 100)
            records.append(row)
        runs[path.name.removesuffix('.jsonl.gz')] = records
        audit.append(f"{path.name}: {len(records)} rows; max layer sum error (pp): "
                     + ', '.join(f'{k}={max(v)*100:.10g}' for k, v in residuals.items()))
    rows = [r for suffix in ('', '_B') for order in ('fwd', 'rev')
            for r in runs[f'k32_{order}_kall{suffix}']]
    assert len(rows) == 5678
    rng = np.random.default_rng(0)
    # Replay original order, both verifying old CSV and preserving its RNG stream.
    with (ROOT / 'section31_old_new.csv').open() as f:
        original = list(csv.DictReader(f))
    for expected, (stat, kind) in zip(original, ((s, k) for s in MEASURES for k in ('mean', 'slope per doubling')), strict=True):
        point, ci = bootstrap_pair(rows, lambda sample: paired(sample, stat, kind), rng)
        actual = [*point, *ci[0], *ci[1]]
        wanted = [float(expected[k]) for k in ('old_value', 'new_value', 'new_minus_old', 'old_ci_low', 'new_ci_low', 'difference_ci_low', 'old_ci_high', 'new_ci_high', 'difference_ci_high')]
        np.testing.assert_allclose(actual, wanted, rtol=0, atol=1e-10)
    # Supplement uses a fresh seeded stream, paired old/new within every draw.
    rng = np.random.default_rng(0)
    table = []
    for kind in ('mean', 'slope per doubling'):
        p, ci = bootstrap_pair(rows, lambda sample: paired(sample, 'prompt_text', kind), rng)
        table.append(dict(stat='prompt_text', summary=kind, old_value=p[0], old_ci_low=ci[0,0], old_ci_high=ci[1,0], new_value=p[1], new_ci_low=ci[0,1], new_ci_high=ci[1,1], new_minus_old=p[2], difference_ci_low=ci[0,2], difference_ci_high=ci[1,2], n_answers=len(rows), recordings=len({r['rep'] for r in rows})))
    checks = []
    for key in ('value', 'pred'):
        for kind, target in [('mean', 100), ('slope per doubling', 0)]:
            total = sum(paired(rows, s, kind)[0 if key == 'value' else 1] for s in ('raw', 'sink', 'prompt_text', 'ans'))
            assert abs(total-target) < 1e-4
            checks.append(f'{key} {kind} region sum = {total:.12g}; residual = {total-target:+.12g} pp')
    # Same-position class A forward pairing requires no answer/ground-truth files for All.
    kall = {r['q']: r for r in runs['k32_fwd_kall']}
    pairs = [dict(rep=r['rep'], k8=r, kall=kall[r['q']]) for r in runs['k32_fwd_k8']
             if r['q'] in kall and r['idx'] == kall[r['q']]['idx'] < 8]
    assert len(pairs) == 184
    def gap(sample):
        vals = []
        for key in ('value', 'pred'):
            a, b = [float(np.mean([r[k][key]['prompt_text'] for r in sample])) for k in ('k8', 'kall')]
            vals.extend((a, b, a-b))
        return *vals, vals[5]-vals[2]
    p, ci = bootstrap_pair(pairs, gap, np.random.default_rng(0))
    row32 = dict(group='all', stat='prompt_text', n=len(pairs), recordings=len({r['rep'] for r in pairs}))
    for i, name in enumerate(('old_k8', 'old_kall', 'old_gap', 'new_k8', 'new_kall', 'new_gap', 'new_minus_old_gap')):
        row32[name] = p[i]
        stem = 'gap_difference' if i == 6 else name
        row32[stem+'_ci_low'], row32[stem+'_ci_high'] = ci[:, i]
    # Write only after all integrity and reproduction checks pass.
    save('section31_prompt_text.csv', table, 'section31_old_new.csv')
    save('section32_prompt_text.csv', [row32], 'section32_old_new.csv')
    report = '\n'.join(['Partition tolerance: 1e-5 fraction (0.001 pp); no renormalization.', *audit,
                        'Reproduced every section31_old_new.csv estimate and CI to 1e-10 pp.',
                        f'Section 3.1: {len(rows)} rows, {len({r["rep"] for r in rows})} recordings; recording bootstrap 500, seed 0, percentile 95% CI.',
                        'Supplement restarts RNG at seed 0; old/new use paired recording draws.', *checks]) + '\n'
    (ROOT / 'prompt_text_checks.txt').write_text(report)
    print(report)
    print(json.dumps(table, indent=2))
    print(json.dumps(row32, indent=2))


if __name__ == '__main__':
    main()
