"""Section 4.3: what changes in the answers as k grows (CC4D answer bias and hallucination, HD-EPIC option letters).

Usage: python results/paper_answer_bias.py PER_FIELD_CSV   (the four-model HD-EPIC per_field.csv)
CC4D rows.json.gz hold correctness, not the answer; for the yes/no "done correctly?" question the answer
follows from correctness and the ground truth (data/cc4d_k32_v1/{fwd,rev}/ground_truth.jsonl).
Performed steps only, except hallucination (steps not done: anything but not_visible). Both orders pooled.
Holm family (4 tests): k=all minus k=8, with video, of the "yes" rate and of the hallucination rate, per model.
"""

import collections
import csv
import gzip
import json
import sys

import numpy as np

from paper_holm_k import ROOT, holm, paired

RUNS = {("argon", "video"): "cc4d_k32_v1_gemini4_argon_20261109",
        ("argon", "no video"): "cc4d_k32_v1_gemini4_argon_novideo_20261111",
        ("qwen32b", "video"): "cc4d_k32_v1_qwen3vl32b_20261110",
        ("qwen32b", "no video"): "cc4d_k32_v1_qwen3vl32b_novideo_20261111"}
KS = ["8", "16", "32", "all"]


def gt():
    return {(o, g["report_id"], g["field_id"]): g["target"] for o in ("fwd", "rev")
            for g in map(json.loads, open(ROOT / f"data/cc4d_k32_v1/{o}/ground_truth.jsonl"))}


def cc4d(rng):
    truth, out, tests = gt(), {}, []
    for (m, v), run in RUNS.items():
        rows = json.load(gzip.open(ROOT / "results" / run / "rows.json.gz", "rt"))
        per = {}
        for k in KS:
            ok = [r for r in rows if r[1] == k and r[3].endswith("_correct") and r[6] == 0]
            t = np.array([truth[r[0], r[2], r[3]] for r in ok], bool)
            c = np.array([r[5] for r in ok], bool)
            yes = (c & t) | (~c & ~t & ~np.array([r[7] for r in ok], bool))
            unit = np.array([r[2] for r in ok])
            err = [r for r in rows if r[1] == k and r[10] >= 0]  # "what mistakes?", performed steps
            nd = [r for r in rows if r[1] == k and r[6] == 1]
            per[k] = dict(unit=unit, yes=yes.astype(float), truth=100 * t.mean(),
                          right=100 * c[t].mean(), wrong=100 * c[~t].mean(),
                          none=100 * np.mean([r[5] for r in err if r[10] == 1]),
                          some=100 * np.mean([r[5] for r in err if r[10] == 0]),
                          hall_unit=np.array([r[2] for r in nd]),
                          hall=np.array([1 - r[7] for r in nd], float))
        out[m, v] = per
        if v == "video":
            a, b = per["8"], per["all"]
            assert (a["unit"] == b["unit"]).all() and (a["hall_unit"] == b["hall_unit"]).all()
            tests.append((f"CC4D {m} yes-rate all-8", *paired(a["unit"], b["yes"] - a["yes"], rng)))
            tests.append((f"CC4D {m} hallucination all-8",
                          *paired(a["hall_unit"], b["hall"] - a["hall"], rng)))
    return out, tests


def hd_letters(path):
    rows = list(csv.DictReader(open(path)))
    cohort = {(r["report_id"], r["field_id"]) for r in rows if r["batch_size"] == "4"}
    for m in ("argon", "lite", "qwen32b", "qwen8b"):
        cells = []
        for k in ("1", "4", "8", "16", "32"):
            c = collections.Counter(r["prediction"] for r in rows if r["model"] == m and r["batch_size"] == k
                                    and (r["report_id"], r["field_id"]) in cohort)
            top = max("ABCDE", key=c.__getitem__)
            cells.append(f"k={k}: {top} {100 * c[top] / sum(c.values()):4.1f}%")
        print(f"HD-EPIC {m:8} most common letter  " + "   ".join(cells))


def main(path):
    rng = np.random.default_rng(20261126)
    out, tests = cc4d(rng)
    print("CC4D 'done correctly?' on performed steps: % answered yes (truth: % actually done right);"
          " accuracy on steps done right / wrong; 'what mistakes?' accuracy on steps with no / some mistake;"
          " hallucination on steps not done")
    for (m, v), per in out.items():
        for k, d in per.items():
            y = paired(d["unit"], d["yes"], rng)
            h = paired(d["hall_unit"], d["hall"], rng)
            print(f"{m:8} {v:8} k={k:4} yes {y[0]:5.1f} [{y[1]:5.1f},{y[2]:5.1f}] (truth {d['truth']:.1f})"
                  f"  right {d['right']:5.1f} wrong {d['wrong']:5.1f}  none {d['none']:5.1f} some {d['some']:5.1f}"
                  f"  halluc {h[0]:5.1f} [{h[1]:5.1f},{h[2]:5.1f}]")
    print()
    hd_letters(path)
    adj = holm([t[4] for t in tests])
    print(f"\n{'comparison':34} {'diff':>6} {'95% CI':>16} {'p':>7} {'p_holm':>7}")
    for (name, d, lo, hi, p), a in zip(tests, adj):
        print(f"{name:34} {d:+6.1f} [{lo:+5.1f}, {hi:+5.1f}] {p:7.4f} {a:7.4f}")


if __name__ == "__main__":
    main(sys.argv[1])
