"""Section 4.3 / Table 4: balanced accuracy of the CC4D "done correctly?" question, forward and reversed pooled.

Usage: python results/paper_balanced_acc.py   -> results/paper_balanced_acc_out.txt
Balanced accuracy = mean of accuracy on performed steps done right and done wrong (same steps as
paper_answer_bias.py: yes/no question, performed steps, both orders pooled). Intervals: 95% bootstrap over
recordings, 10,000 draws; the change from k=8 to k=all uses the same resampled recordings in both runs (paired).
"""
import gzip, json
import numpy as np
from paper_answer_bias import RUNS, gt
from paper_holm_k import ROOT

KS = ["8", "16", "32", "all"]
N = 10000


def main():
    rng = np.random.default_rng(20261209)
    truth, out, lines = gt(), {}, []
    for (m, v), run in RUNS.items():
        rows = json.load(gzip.open(ROOT / "results" / run / "rows.json.gz", "rt"))
        for k in KS:
            ok = [r for r in rows if r[1] == k and r[3].endswith("_correct") and r[6] == 0]
            t = np.array([truth[r[0], r[2], r[3]] for r in ok], bool)
            c = np.array([r[5] for r in ok], float)
            unit = np.array([r[2] for r in ok])
            out[m, v, k] = (unit, t, c, [(r[0], r[2], r[3]) for r in ok])
    us = np.unique(out["argon", "video", "8"][0])
    idx = rng.integers(0, len(us), (N, len(us)))  # one set of resampled recordings for every cell

    def stats(key):
        unit, t, c, _ = out[key]
        ct = np.array([c[(unit == u) & t].sum() for u in us]); nt = np.array([((unit == u) & t).sum() for u in us])
        cf = np.array([c[(unit == u) & ~t].sum() for u in us]); nf = np.array([((unit == u) & ~t).sum() for u in us])
        point = 50 * (ct.sum() / nt.sum() + cf.sum() / nf.sum())
        boot = 50 * (ct[idx].sum(1) / nt[idx].sum(1) + cf[idx].sum(1) / nf[idx].sum(1))
        return point, boot

    lines.append("balanced accuracy (%), 95% CI over recordings")
    res = {}
    for key in out:
        res[key] = stats(key)
        p, b = res[key]
        lines.append(f"{key[0]:8} {key[1]:8} k={key[2]:4} {p:5.1f} [{np.percentile(b, 2.5):5.1f}, {np.percentile(b, 97.5):5.1f}]")
    lines.append("\nchange from k=8 to k=all (paired)")
    for m, v in RUNS:
        p0, b0 = res[m, v, "8"]; p1, b1 = res[m, v, "all"]
        d = b1 - b0
        lines.append(f"{m:8} {v:8} {p1 - p0:+5.1f} [{np.percentile(d, 2.5):+5.1f}, {np.percentile(d, 97.5):+5.1f}]")
    (ROOT / "results/paper_balanced_acc_out.txt").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


main()
