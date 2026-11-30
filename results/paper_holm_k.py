"""Holm-adjusted p-values for the primary comparisons of Section 4.1.

Family (6 tests): HD-EPIC k=32 minus k=8 for each of four models; CC4D k=all minus k=8 for
Argon and Qwen3-VL-32B. Each p-value is two-sided from a paired bootstrap over videos
(HD-EPIC) or recordings (CC4D): p = 2 * min(P(d <= 0), P(d >= 0)), with 10,000 draws.

Usage: python results/paper_holm_k.py PER_FIELD_CSV   (the four-model per_field.csv)
"""

import csv
import gzip
import json
import pathlib
import sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
DRAWS = 10000
CC4D_RUNS = {"argon": "cc4d_k32_v1_gemini4_argon_20261109",
             "qwen32b": "cc4d_k32_v1_qwen3vl32b_20261110"}


def paired(unit, diff, rng):
    """Mean paired difference (pt), 95% interval and two-sided bootstrap p over units."""
    units, idx = np.unique(unit, return_inverse=True)
    s = np.bincount(idx, diff, len(units))
    n = np.bincount(idx, minlength=len(units))
    d = rng.integers(0, len(units), (DRAWS, len(units)))
    b = s[d].sum(1) / n[d].sum(1)
    p = min(1.0, 2 * min((b <= 0).mean(), (b >= 0).mean()))
    return 100 * s.sum() / n.sum(), *(100 * np.percentile(b, [2.5, 97.5])), p


def holm(ps):
    order = sorted(range(len(ps)), key=lambda i: ps[i])
    adj, running = [0.0] * len(ps), 0.0
    for rank, i in enumerate(order):
        running = max(running, min(1.0, (len(ps) - rank) * ps[i]))
        adj[i] = running
    return adj


def main(path):
    rng = np.random.default_rng(20261126)
    tests = []
    rows = list(csv.DictReader(open(path)))
    for m in ("argon", "lite", "qwen32b", "qwen8b"):
        c = {k: {(r["report_id"], r["field_id"]): r["correct"] == "True"
                 for r in rows if r["model"] == m and r["batch_size"] == k} for k in ("8", "32")}
        keys = sorted(c["32"])
        assert len(keys) == 2336 and set(keys) == set(c["8"])
        diff = np.array([c["32"][q] - c["8"][q] for q in keys], float)
        tests.append((f"HD-EPIC {m} k32-k8", *paired(np.array([q[0] for q in keys]), diff, rng)))
    for m, run in CC4D_RUNS.items():
        data = json.load(gzip.open(ROOT / "results" / run / "rows.json.gz", "rt"))
        c = {k: {(r[0], r[2], r[3]): r[5] for r in data if r[1] == k and r[6] == 0}
             for k in ("8", "all")}
        keys = sorted(c["all"])
        assert set(keys) == set(c["8"])
        diff = np.array([c["all"][q] - c["8"][q] for q in keys], float)
        tests.append((f"CC4D {m} kall-k8", *paired(np.array([q[1] for q in keys]), diff, rng)))
    adj = holm([t[4] for t in tests])
    print(f"{'comparison':24} {'diff':>6} {'95% CI':>16} {'p':>7} {'p_holm':>7}")
    for (name, d, lo, hi, p), a in zip(tests, adj):
        print(f"{name:24} {d:+6.1f} [{lo:+5.1f}, {hi:+5.1f}] {p:7.4f} {a:7.4f}")
    print(f"\n(p = 0 means no bootstrap draw crossed zero: p < {2 / DRAWS:.4f})")


if __name__ == "__main__":
    main(sys.argv[1])
