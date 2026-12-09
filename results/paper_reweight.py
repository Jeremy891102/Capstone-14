"""Discussion: CC4D "done correctly?" accuracy reweighted from the selection's 57% of steps done wrong to 32%.

Usage: python results/paper_reweight.py   (run from results/)  -> results/paper_reweight_out.txt
acc_w = (1 - w) * accuracy on steps done right + w * accuracy on steps done wrong, w = 0.32 (all usable CC4D
recordings) against 0.567 observed here. Same steps and both orders pooled as in paper_balanced_acc.py. Always
answering "done correctly" scores 1 - w. 95% intervals: bootstrap over recordings, 10,000 draws.
"""
import gzip, json
import numpy as np
from paper_answer_bias import RUNS, gt
from paper_holm_k import ROOT

W, N = 0.32, 10000


def main():
    rng = np.random.default_rng(20261209)
    truth, cells, lines = gt(), {}, []
    for (m, v), run in RUNS.items():
        rows = json.load(gzip.open(ROOT / "results" / run / "rows.json.gz", "rt"))
        for k in ("8", "all"):
            ok = [r for r in rows if r[1] == k and r[3].endswith("_correct") and r[6] == 0]
            cells[m, v, k] = (np.array([r[2] for r in ok]), np.array([truth[r[0], r[2], r[3]] for r in ok], bool),
                              np.array([r[5] for r in ok], float))
    us = np.unique(cells["argon", "video", "8"][0])
    idx = rng.integers(0, len(us), (N, len(us)))
    obs = cells["argon", "video", "8"][1].mean()
    lines.append(f"share of performed steps done wrong in the subset: {100 * (1 - obs):.1f}%; reweighted to {100 * W:.0f}%")
    lines.append(f"always 'done correctly': subset {100 * obs:.1f}%, reweighted {100 * (1 - W):.1f}%")
    lines.append("model video k: accuracy (subset) -> reweighted [95% CI]")
    for key, (unit, t, c) in cells.items():
        def per_unit(mask):
            return np.array([c[(unit == u) & mask].sum() for u in us]), np.array([((unit == u) & mask).sum() for u in us])

        (ct, nt), (cf, nf) = per_unit(t), per_unit(~t)
        right, wrong = ct.sum() / nt.sum(), cf.sum() / nf.sum()
        b = (1 - W) * ct[idx].sum(1) / nt[idx].sum(1) + W * cf[idx].sum(1) / nf[idx].sum(1)
        raw = (ct.sum() + cf.sum()) / (nt.sum() + nf.sum())
        lines.append(f"{key[0]:8} {key[1]:8} k={key[2]:4} {100 * raw:5.1f} -> {100 * ((1 - W) * right + W * wrong):5.1f}"
                     f" [{100 * np.percentile(b, 2.5):5.1f}, {100 * np.percentile(b, 97.5):5.1f}]")
    (ROOT / "results/paper_reweight_out.txt").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


main()
