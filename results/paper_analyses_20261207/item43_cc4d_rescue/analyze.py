"""#43 CC4D rescue rates (definitions of #41 / the HD-EPIC follow-ups), Argon and Qwen3-VL-32B, k=8 and k=all.

Run from the repository root: python results/paper_analyses_20261207/item43_cc4d_rescue/analyze.py
Scope = the paper's CC4D accuracy scope (results/paper_video_gain.py): performed-step and recording-level questions
(not-done steps excluded), both orders pooled; a question is paired with itself in the same order at the same k.
- rescue rate (k): of the questions answered wrong without video at k, % answered right with video at k
- fixed-set rescue rate: the set is fixed to the questions wrong without video at k=8 (the smallest CC4D k,
  standing in for HD-EPIC's k=1), % right with video at k
- video-hurts rate (k): of the questions right without video at k, % wrong with video at k
Gain decomposition: gain = (1 - a) * rescue - a * hurts, with a = no-video accuracy. Holding rescue and hurts at their
k=8 values and moving only a to its k=all value gives the part of the gain change due to the no-video rise; the rest
is due to rescue/hurts changing. Shared CC4D recording bootstrap (2,000 draws, seed 20261124).
Reproduction: accuracies with / without video and the gain at every k from results/paper_video_gain_out.txt.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common import CC4D_KS, CC4D_NAMES, cc4d_boot, cc4d_rows, ci, run_item, write_csv  # noqa: E402

OUT = Path(__file__).resolve().parent
DRAFT = {  # results/paper_video_gain_out.txt: with video, without video, gain (point estimates)
    ("argon", "8"): (61.3, 34.1, 27.3), ("argon", "16"): (60.8, 37.1, 23.7), ("argon", "32"): (60.2, 36.6, 23.7),
    ("argon", "all"): (59.7, 36.5, 23.2), ("qwen32b", "8"): (35.4, 29.5, 5.9), ("qwen32b", "16"): (35.0, 30.1, 4.9),
    ("qwen32b", "32"): (34.2, 31.0, 3.2), ("qwen32b", "all"): (33.6, 34.6, -1.0)}


def main():
    boot = cc4d_boot()
    repro, rows, changes, decomp = [], [], [], []
    for m in ("argon", "qwen32b"):
        v = {(r["o"], r["k"], r["rep"], r["f"]): r["ok"] for r in cc4d_rows(m, "video") if r["nd"] == 0}
        n = {(r["o"], r["k"], r["rep"], r["f"]): r["ok"] for r in cc4d_rows(m, "novideo") if r["nd"] == 0}
        assert set(v) == set(n)
        keys = {k: [x for x in v if x[1] == k] for k in CC4D_KS}
        base = {(x[0], x[2], x[3]) for x in keys["8"]}
        assert all({(x[0], x[2], x[3]) for x in keys[k]} == base for k in CC4D_KS)
        wrong8 = {(x[0], x[2], x[3]) for x in keys["8"] if not n[x]}
        R = {}
        for k in CC4D_KS:
            ks = keys[k]
            ones = boot.sums((x[2], 1) for x in ks)
            R[k, "video"] = boot.ratio(boot.sums((x[2], v[x]) for x in ks), ones)
            R[k, "novideo"] = boot.ratio(boot.sums((x[2], n[x]) for x in ks), ones)
            R[k, "gain"] = (R[k, "video"][0] - R[k, "novideo"][0], R[k, "video"][1] - R[k, "novideo"][1])
            got = tuple(round(R[k, c][0], 1) for c in ("video", "novideo", "gain"))
            repro.append(dict(model=CC4D_NAMES[m], k=k, reproduced=got, draft=DRAFT[m, k], match=got == DRAFT[m, k]))
            sets = {"rescue": ([x for x in ks if not n[x]], True),
                    "rescue_fixed_k8_set": ([x for x in ks if (x[0], x[2], x[3]) in wrong8], True),
                    "video_hurts": ([x for x in ks if n[x]], False)}
            row = dict(model=CC4D_NAMES[m], k=k)
            for name, (sub, want) in sets.items():
                R[k, name] = boot.ratio(boot.sums((x[2], v[x] == want) for x in sub), boot.sums((x[2], 1) for x in sub))
                t = ci(*R[k, name])
                row.update({f"{name}_pct": t[0], f"{name}_ci_low": t[1], f"{name}_ci_high": t[2], f"{name}_n": len(sub)})
            for c in ("video", "novideo", "gain"):
                t = ci(*R[k, c])
                row.update({f"{c}_acc_pct" if c != "gain" else "gain_pp": t[0], f"{c}_ci_low": t[1], f"{c}_ci_high": t[2]})
            rows.append(row)
        row = dict(model=CC4D_NAMES[m], change="k=8 -> k=all")
        for name in ("video", "novideo", "gain", "rescue", "rescue_fixed_k8_set", "video_hurts"):
            t = ci(R["all", name][0] - R["8", name][0], R["all", name][1] - R["8", name][1])
            row.update({f"{name}_pp": t[0], f"{name}_ci_low": t[1], f"{name}_ci_high": t[2]})
        changes.append(row)
        # decomposition of the gain change (all in pp)
        a8, aA = R["8", "novideo"], R["all", "novideo"]
        r8, h8 = R["8", "rescue"], R["8", "video_hurts"]
        g8, gA = R["8", "gain"], R["all", "gain"]
        cf = tuple((100 - a) * r / 100 - a * h / 100 for a, r, h in zip((aA[0], aA[1]), (r8[0], r8[1]), (h8[0], h8[1])))
        due_nv = ci(cf[0] - g8[0], cf[1] - g8[1])
        due_rates = ci(gA[0] - cf[0], gA[1] - cf[1])
        total = ci(gA[0] - g8[0], gA[1] - g8[1])
        decomp.append(dict(model=CC4D_NAMES[m], gain_change_pp=total[0], gain_change_ci_low=total[1],
                           gain_change_ci_high=total[2], due_to_novideo_rise_pp=due_nv[0],
                           due_to_novideo_rise_ci_low=due_nv[1], due_to_novideo_rise_ci_high=due_nv[2],
                           due_to_rescue_hurts_change_pp=due_rates[0], due_to_rescue_hurts_ci_low=due_rates[1],
                           due_to_rescue_hurts_ci_high=due_rates[2], share_due_to_novideo_rise=due_nv[0] / total[0]))
    write_csv(OUT / "reproduction.csv", repro)
    if not all(r["match"] for r in repro):
        sys.exit(f"#43: paper accuracies not reproduced: {[r for r in repro if not r['match']]}")
    write_csv(OUT / "rescue_rates.csv", rows)
    write_csv(OUT / "rescue_rate_changes.csv", changes)
    write_csv(OUT / "gain_decomposition.csv", decomp)
    for r in changes + decomp:
        print({k: (round(x, 2) if isinstance(x, float) else x) for k, x in r.items()})


if __name__ == "__main__":
    run_item(main)
