"""CPU-only Q1 supplement: raw score directory, Argon paired_bool.json, output directory.

Usage: python results/cc4d_qwen_matched.py INPUT_DIR ARGON_PAIRED_JSON OUT
INPUT_DIR contains oracle.jsonl, k8.jsonl, kall.jsonl from evaluations in sources.csv.
"""
import csv
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
from cc4d_oracle_order import read_run, parsed_bool, read_ground_truth, EXPECTED_GROUPS

SEED = 20261124
DRAWS = 2000


def write_csv(path, rows):
    with path.open('w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def bootstrap(recordings):
    # Identical sampling and cluster ordering to analyze_argon_oracle.Cluster.
    ids = sorted(set(recordings))
    index = np.searchsorted(ids, recordings)
    samples = np.random.default_rng(SEED).integers(0, len(ids), size=(DRAWS, len(ids)))
    weights = np.array([np.bincount(s, minlength=len(ids)) for s in samples])
    def rate(values, mask):
        num = np.bincount(index, weights=mask * values, minlength=len(ids))
        den = np.bincount(index, weights=mask.astype(float), minlength=len(ids))
        bd = np.sum(weights * den, axis=1)
        assert np.all(bd > 0), 'empty bootstrap class'
        return num.sum() / den.sum(), np.sum(weights * num, axis=1) / bd
    return rate


def main():
    inputs, argon_path, out = map(Path, sys.argv[1:])
    argon = json.loads(argon_path.read_text())
    keys = [(r['recording'], int(r['field'][4:-8]), 'correct') for r in argon]
    assert len(keys) == len(set(keys)) == 951
    keys.sort()
    runs = {name: read_run(inputs / (name + '.jsonl'), name == 'oracle')
            for name in ('oracle', 'k8', 'kall')}
    expected = set(keys)
    actual = {k for k in runs['oracle'] if k[2] == 'correct'}
    if actual != expected:
        raise SystemExit(f'STOP: step IDs differ; Qwen-only={sorted(actual-expected)}, Argon-only={sorted(expected-actual)}')
    for name, rows in runs.items():
        assert expected <= rows.keys(), f'{name}: missing matched Q1 answers'
    gt, counts = read_ground_truth(Path(__file__).resolve().parents[1] / 'data/cc4d_dense_v1/ground_truth.jsonl', {(k[0], k[1]) for k in keys})
    assert counts == EXPECTED_GROUPS
    argon_by_key = {(r['recording'], int(r['field'][4:-8])): r for r in argon}
    for rec, step, _ in keys:
        a, g = argon_by_key[rec, step], gt[rec, step]
        assert a['target'] == g['target'] and a['group'] == g['group']
        for rows in runs.values():
            assert rows[rec, step, 'correct']['target'] == g['target']
    target = np.array([gt[r, s]['target'] for r, s, _ in keys], bool)
    groups = np.array([gt[r, s]['group'] for r, s, _ in keys])
    masks = {'all_951': np.ones(len(keys), bool),
             'exclude_order_753': ~np.isin(groups, ['Order only', 'Order + other'])}
    assert masks['exclude_order_753'].sum() == 753
    assert len({k[0] for k in keys}) == 64
    rate = bootstrap([k[0] for k in keys])
    metrics, scores = [], {}
    def save(name, metric, mask, estimate, boot):
        assert np.isfinite(boot).all() and len(boot) == DRAWS
        low, high = np.percentile(boot, [2.5, 97.5])
        metrics.append(dict(run=name, metric=metric, n=int(mask.sum()), recordings=len({k[0] for k, yes in zip(keys, mask) if yes}), value=100*estimate, ci_low=100*low, ci_high=100*high, valid_bootstraps=DRAWS))
    preds = {}
    for name, rows in runs.items():
        pred = np.array([parsed_bool(rows[k]['predicted']) for k in keys], object)
        preds[name] = pred
        right = np.array([p is bool(t) for p, t in zip(pred, target)])
        for subset, mask in masks.items():
            pos, pb = rate(right, mask & target)
            neg, nb = rate(right, mask & ~target)
            scores[name, subset] = ((pos+neg)/2, (pb+nb)/2)
            save(name, 'balanced_accuracy_'+subset, mask, *scores[name, subset])
        for group in ('done correctly', 'no Order', 'Order + other', 'Order only'):
            mask = groups == group
            save(name, 'accuracy_group_'+group, mask, *rate(right, mask))
        save(name, 'answers_true', masks['all_951'], *rate(pred == True, masks['all_951']))
    for name in ('k8', 'kall'):
        for subset, mask in masks.items():
            e, b = scores['oracle', subset]
            ce, cb = scores[name, subset]
            save('oracle - '+name, 'balanced_accuracy_'+subset, mask, e-ce, b-cb)
    paired = [dict(recording=k[0], field=f'step{k[1]:02d}_correct', target=bool(target[i]), group=str(groups[i]), **{name: runs[name][k]['predicted'] for name in runs}) for i, k in enumerate(keys)]
    provenance = dict(bootstrap=dict(unit='recording', draws=DRAWS, seed=SEED, recordings=64, paired=True), id_check=dict(argon=951, qwen=951, symmetric_difference=0, exclude_order=753), sha256={str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in [argon_path, *(inputs/(n+'.jsonl') for n in runs)]})
    out.mkdir(exist_ok=True)
    write_csv(out/'qwen_matched_metrics.csv', metrics)
    write_csv(out/'qwen_matched_steps.csv', paired)
    (out/'qwen_matched_provenance.json').write_text(json.dumps(provenance, indent=2)+'\n')
    section = ['## Qwen3-VL-32B：與 Argon 同步驟的 Q1 補充分析（2026-11-28）', '',
        '逐一核對 (recording, step_correct) ID：Qwen oracle 與 Argon oracle 均為 951 步，對稱差集為 0；三條件均有全部 951 個 Q1 答案，GT target 與四組分類亦逐筆一致。共 64 部錄影。排除 Order only 104 步與 Order + other 94 步後，保留 411 個做對＋342 個做錯（無 Order）＝753 步。', '',
        '使用原始 done_correctly 標籤，不將 Order only 改標。BA = (做對召回率 + 做錯召回率) / 2。沿用 Argon analyze_argon_oracle.py 的 sorted recording IDs、NumPy default_rng(20261124).integers 抽樣與計數權重；64 部錄影有放回重抽 2,000 次，所有條件、子集與差異共用相同抽樣。子集在抽樣後套用；按步驟加權彙總，95% CI 為第 2.5/97.5 百分位，差異單位為百分點。所有 CI 均有 2,000 次有效抽樣。只讀取既有評分檔，未呼叫模型或使用 GPU。', '',
        '### 平衡準確率與配對差異', '', '| 集合 | 條件／差異 | 步數 | BA %／差異 pp（95% CI） |', '|---|---|---:|---:|']
    for r in metrics:
        if r['metric'].startswith('balanced_accuracy'):
            subset = '全部' if r['metric'].endswith('all_951') else '排除含 Order'
            section.append(f"| {subset} | {r['run']} | {r['n']} | {r['value']:.2f} [{r['ci_low']:.2f}, {r['ci_high']:.2f}] |")
    section += ['', '### 按步驟類型的 Q1 準確率', '', '| 步驟類型 | 步數 | oracle | k8 | kall |', '|---|---:|---:|---:|---:|']
    for group, label in [('done correctly','做對'), ('no Order','做錯（無 Order）'), ('Order + other','做錯（Order + 其他）'), ('Order only','做錯（只有 Order）')]:
        vals = [next(r for r in metrics if r['run']==name and r['metric']=='accuracy_group_'+group) for name in runs]
        section.append(f"| {label} | {vals[0]['n']} | " + ' | '.join(f"{r['value']:.2f}%" for r in vals)+' |')
    section += ['', '### 回答「做對了」的比例（951 步）', '']
    for r in metrics:
        if r['metric']=='answers_true':
            section.append(f"- {r['run']}: {r['value']:.2f}%（{int(sum(preds[r['run']] == True))}/951）")
    section += ['', '所有 BA 配對差異的 95% CI 均包含 0，這批資料未顯示明確的 BA 改善。三條件回答做對的比例差異很大，宜連同各組召回一起解讀。', '',
        'CSV：qwen_matched_metrics.csv（含各組與回答比例 CI）、qwen_matched_steps.csv（951 個核對後 ID、GT、逐步答案）。來源 evaluation IDs 沿用 sources.csv；檔案 SHA256 與核對結果見 qwen_matched_provenance.json。重現入口：results/cc4d_qwen_matched.py。新段落採 Argon 共用抽樣，因此 CI 可與上方舊版逐指標消耗 RNG 的 CI 略有不同；點估計不變。', '']
    report = out/'report.md'
    marker = '\n## Qwen3-VL-32B：'
    original = report.read_text().split(marker)[0].rstrip()
    report.write_text(original+'\n\n'+'\n'.join(section))
    print(json.dumps(provenance['id_check']))
    for r in metrics:
        if r['metric'].startswith('balanced_accuracy'): print(r)

if __name__ == '__main__':
    main()
