"""Section 4.1 / #9: do CC4D answers change between forward and reversed order, not only accuracy?

Usage: python paper_order_agreement.py (from results/) -> results/paper_order_agreement_out.txt
rows.json.gz hold correctness, not the answer, so for all performed-step questions we compare correctness
(right in both / wrong in both) and for the yes/no "done correctly?" question the answer itself (reconstructed
as in paper_answer_bias.py). kappa = (agree - chance) / (1 - chance), chance from the two orders' marginal rates.
95% intervals: bootstrap over recordings, 10,000 draws. Position slope: see cc4d_k32_reg_out.txt (7.7).
"""
import gzip, json
import numpy as np
from paper_answer_bias import RUNS, gt
from paper_holm_k import ROOT

N = 10000


def stat(a, b, idx_units, unit):
    """agreement and kappa of two binary vectors, bootstrap over units."""
    us = np.unique(unit)
    ag = np.array([(a[unit == u] == b[unit == u]).sum() for u in us], float)
    s1 = np.array([a[unit == u].sum() for u in us], float); s2 = np.array([b[unit == u].sum() for u in us], float)
    n = np.array([(unit == u).sum() for u in us], float)
    def f(ix):
        N_, A = n[ix].sum(1), ag[ix].sum(1) / n[ix].sum(1)
        p1, p2 = s1[ix].sum(1) / N_, s2[ix].sum(1) / N_
        chance = p1 * p2 + (1 - p1) * (1 - p2)
        return A, (A - chance) / (1 - chance)
    return f(np.arange(len(us))[None, :]), f(idx_units)


def main():
    rng = np.random.default_rng(20261210)
    truth, lines = gt(), []
    for (m, v), run in RUNS.items():
        rows = json.load(gzip.open(ROOT / "results" / run / "rows.json.gz", "rt"))
        for k in ("8", "16", "32", "all"):
            d = {}
            for r in rows:
                if r[1] == k and r[6] == 0:
                    d[r[0], r[2], r[3]] = r
            qs = sorted({(x[1], x[2]) for x in d if x[0] == "fwd"} & {(x[1], x[2]) for x in d if x[0] == "rev"})
            unit = np.array([q[0] for q in qs])
            us = np.unique(unit)
            idx = rng.integers(0, len(us), (N, len(us)))
            ok_f = np.array([d[("fwd",) + q][5] for q in qs], bool); ok_r = np.array([d[("rev",) + q][5] for q in qs], bool)
            yn = [q for q in qs if q[1].endswith("_correct")]
            def yes(o, q):
                r = d[(o,) + q]; t = truth[(o,) + q]
                return bool(r[5] and t) or bool((not r[5]) and (not t) and not r[7])
            yu = np.array([q[0] for q in yn])
            yf = np.array([yes("fwd", q) for q in yn]); yr = np.array([yes("rev", q) for q in yn])
            out = []
            for name, a, b, u in (("correct (all)", ok_f, ok_r, unit), ("yes/no answer", yf, yr, yu)):
                uu = np.unique(u)
                ix = rng.integers(0, len(uu), (N, len(uu)))
                (A, K), (Ab, Kb) = stat(a, b, ix, u)
                out.append(f"{name}: agree {100 * A[0]:4.1f} [{100 * np.percentile(Ab, 2.5):4.1f},{100 * np.percentile(Ab, 97.5):4.1f}] "
                           f"kappa {K[0]:.2f} [{np.percentile(Kb, 2.5):.2f},{np.percentile(Kb, 97.5):.2f}] (n={len(a)})")
            lines.append(f"{m:8} {v:8} k={k:4} " + " | ".join(out))
    (ROOT / "results/paper_order_agreement_out.txt").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


main()
