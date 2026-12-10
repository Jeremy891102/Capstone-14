"""Rescue rates on CC4D (Section 4.2), same definitions as the HD-EPIC follow-ups.

rescue: of questions wrong without the video at k, share right with the video at k.
rescue_fixed: same, on one fixed set: questions wrong without the video at k=8.
hurts: of questions right without the video at k, share wrong with the video at k.
Ordinary questions, forward and reversed order pooled (as paper_video_gain.py). Ratio estimators,
bootstrap over recordings, 10,000 draws, percentile 95% intervals; p as in paper_holm_k.py.

Usage: python results/paper_rescue_cc4d.py
"""

import gzip
import json
import pathlib

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
DRAWS = 10000
KS = ["8", "16", "32", "all"]
RUNS = {"Argon": ("cc4d_k32_v1_gemini4_argon_20261109", "cc4d_k32_v1_gemini4_argon_novideo_20261111"),
        "Qwen3-VL-32B": ("cc4d_k32_v1_qwen3vl32b_20261110", "cc4d_k32_v1_qwen3vl32b_novideo_20261111")}


def load(run):
    rows = json.load(gzip.open(ROOT / "results" / run / "rows.json.gz", "rt"))
    return {k: {(r[0], r[2], r[3]): bool(r[5]) for r in rows if r[1] == k and r[6] == 0} for k in KS}


def main():
    rng = np.random.default_rng(20261126)
    for m, (vrun, nrun) in RUNS.items():
        v, n = load(vrun), load(nrun)
        keys = sorted(v["8"])
        assert all(set(v[k]) == set(keys) == set(n[k]) for k in KS)
        units, idx = np.unique([q[1] for q in keys], return_inverse=True)
        d = rng.integers(0, len(units), (DRAWS, len(units)))

        def rate(mask, hit):
            num = np.bincount(idx, mask & hit, len(units))
            den = np.bincount(idx, mask, len(units)).astype(float)
            return 100 * num.sum() / den.sum(), 100 * num[d].sum(1) / den[d].sum(1), int(den.sum())

        arr = {k: (np.array([v[k][q] for q in keys]), np.array([n[k][q] for q in keys])) for k in KS}
        fixed = ~arr["8"][1]
        res = {}
        print(f"\n{m}: {len(keys)} questions, {len(units)} recordings")
        for k in KS:
            vk, nk = arr[k]
            res[k] = {"rescue": rate(~nk, vk), "rescue_fixed": rate(fixed, vk), "hurts": rate(nk, ~vk)}
            print(f"  k={k:3} " + "  ".join(f"{name} {p:5.1f} (n={nn})" for name, (p, _, nn) in res[k].items()))
        for name in ("rescue", "rescue_fixed", "hurts"):
            (pa, da, _), (pb, db, _) = res["8"][name], res["all"][name]
            diff = db - da
            lo, hi = np.percentile(diff, [2.5, 97.5])
            p = min(1.0, 2 * min((diff <= 0).mean(), (diff >= 0).mean()))
            print(f"  all-8 {name:13} {pb - pa:+5.1f} [{lo:+5.1f}, {hi:+5.1f}]  p={p:.4f}")


if __name__ == "__main__":
    main()
