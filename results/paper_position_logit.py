"""Section 4.1 / #9: position effect in CC4D as a conditional logistic regression (one fixed effect per question and k).

Usage: python paper_position_logit.py (from results/) -> results/paper_position_logit_out.txt
Each performed-step question is asked in both orders at the same k, so its two answers differ only in position.
Conditional on the pair, only pairs with one right and one wrong answer carry information:
P(forward right | discordant) = sigmoid(b * (x_fwd - x_rev)), x = log2(distance from the end of the call + 1).
b < 0: questions closer to the end of the call do better. k=8,16,32,all pooled; with video only.
95% intervals: bootstrap over recordings (2,000 draws), refitting b on each resample.
"""
import gzip, json
import numpy as np
from paper_answer_bias import RUNS
from paper_holm_k import ROOT

N = 2000


def fit(d, y, w=None, it=30):
    """1-d Newton for max sum w * [y log s(b d) + (1-y) log(1 - s(b d))], no intercept."""
    w = np.ones(len(d)) if w is None else w
    b = 0.0
    for _ in range(it):
        p = 1 / (1 + np.exp(-b * d))
        g, h = (w * (y - p) * d).sum(), (w * p * (1 - p) * d * d).sum()
        if h < 1e-12:
            break
        b += g / h
    return b


def main():
    rng = np.random.default_rng(20261210)
    lines = ["model: log-odds per doubling of distance from the end [95% CI], odds ratio, discordant pairs"]
    for m in ("argon", "qwen32b"):
        rows = json.load(gzip.open(ROOT / "results" / RUNS[m, "video"] / "rows.json.gz", "rt"))
        d, y, rec = [], [], []
        by = {}
        for r in rows:
            if r[6] == 0:
                by[(r[0], r[1], r[2], r[3])] = r
        for (o, k, rep, f), r in by.items():
            if o != "fwd":
                continue
            q = by.get(("rev", k, rep, f))
            if q is None or bool(r[5]) == bool(q[5]):
                continue
            d.append(np.log2(r[8] + 1) - np.log2(q[8] + 1)); y.append(float(bool(r[5]))); rec.append(rep)
        d, y, rec = np.array(d), np.array(y), np.array(rec)
        us = np.unique(rec)
        cnt = np.array([(rec == u).sum() for u in us])
        ui = np.searchsorted(us, rec)
        b0 = fit(d, y)
        bs = np.array([fit(d, y, np.bincount(rng.integers(0, len(us), len(us)), minlength=len(us))[ui].astype(float))
                       for _ in range(N)])
        lo, hi = np.percentile(bs, [2.5, 97.5])
        lines.append(f"{m:8} {b0:+.3f} [{lo:+.3f}, {hi:+.3f}]  OR {np.exp(b0):.2f} [{np.exp(lo):.2f}, {np.exp(hi):.2f}]  pairs {len(d)}")
    (ROOT / "results/paper_position_logit_out.txt").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


main()
