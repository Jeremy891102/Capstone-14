"""Section 4.6: correct answers per call that the video adds, k x (acc_video - acc_novideo).

HD-EPIC: gain and 95% CI per k from hd_accuracy_and_gain.csv (branch analysis/hd-epic-video-gain-followups);
k is constant, so the interval scales by k. Nominal k (the last chunk of a report can be smaller).
CC4D: a call holds a variable number of questions, so yield = sum(gain) / number of calls, bootstrap over
recordings (10,000 draws). Calls are counted as sum(1 / call size) over questions.
Usage: python results/paper_yield.py   -> results/paper_yield_out.txt
"""
import csv, gzip, json, pathlib
import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
CC4D = {"Argon": ("cc4d_k32_v1_gemini4_argon_20261109", "cc4d_k32_v1_gemini4_argon_novideo_20261111"),
        "Qwen3-VL-32B": ("cc4d_k32_v1_qwen3vl32b_20261110", "cc4d_k32_v1_qwen3vl32b_novideo_20261111")}


def load(run):
    rows = json.load(gzip.open(ROOT / "results" / run / "rows.json.gz", "rt"))
    return {r[1]: {} for r in rows} and {k: {(r[0], r[2], r[3]): (r[5], r[9]) for r in rows if r[1] == k and r[6] == 0}
                                         for k in ["8", "16", "32", "all"]}


def main():
    rng = np.random.default_rng(0)
    out = ["HD-EPIC: model, k, gain pt, yield [95% CI]"]
    for r in csv.DictReader(open(ROOT / "results/paper_yield/hd_accuracy_and_gain.csv")):
        k = int(r["k"])
        g, lo, hi = (float(r[c]) * k / 100 for c in ("gain_pct", "gain_ci_low", "gain_ci_high"))
        out.append(f"{r['model']:24s} k={k:<3d} {float(r['gain_pct']):5.1f}  {g:5.2f} [{lo:5.2f}, {hi:5.2f}]")
    out.append("\nCC4D: model, k, mean questions per call, yield [95% CI]")
    for m, (vr, nr) in CC4D.items():
        v, n = load(vr), load(nr)
        for k in ["8", "16", "32", "all"]:
            keys = sorted(v[k])
            assert set(keys) == set(n[k])
            gain = np.array([v[k][q][0] - n[k][q][0] for q in keys], float)
            calls = np.array([1 / v[k][q][1] for q in keys])
            unit = np.array([q[1] for q in keys])
            us = np.unique(unit)
            sg = np.array([gain[unit == u].sum() for u in us]); sc = np.array([calls[unit == u].sum() for u in us])
            est = sg.sum() / sc.sum()
            idx = rng.integers(0, len(us), (10000, len(us)))
            b = sg[idx].sum(1) / sc[idx].sum(1)
            out.append(f"{m:14s} k={k:<4s} {len(keys) / sc.sum():5.1f}  {est:5.2f} [{np.percentile(b, 2.5):5.2f}, {np.percentile(b, 97.5):5.2f}]")
    (ROOT / "results/paper_yield_out.txt").write_text("\n".join(out) + "\n")
    print("\n".join(out))


main()
