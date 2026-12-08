"""#44 Which two k values does Argon's "+9.6 pp on questions without a decoy" compare?

Run from the repository root: python results/paper_analyses_20261207/item44_decoy_range/analyze.py
In results/hd_epic_video_gain_followups_20261207 (elimination_test.csv, report item 3) the no-decoy group is defined
separately at each k: the questions that have no exact decoy option in their call at that k. The +9.6 pp is the k=32
row: no-video accuracy at k=32 on the k=32 no-decoy questions minus the no-video accuracy of the same questions at
k=1. This script reproduces it (stops on mismatch), lists that comparison for every k, and also follows the fixed
k=32 no-decoy set across every k. Bootstrap: the follow-ups' video index matrix (10,000 draws, seed 20261027).
"""
import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common import FOLLOWUPS, ci, followups, hd_boot, run_item, write_csv  # noqa: E402

OUT = Path(__file__).resolve().parent


def decoys(plan, options, truth, ks):
    """Exact decoys, as in the follow-ups: wrong options equal to another question's correct range in the call."""
    out = {}
    for k in ks:
        for _, (rid, fields) in plan[k].items():
            correct = {f: options[k][rid, f][truth[rid, f]] for f in fields}
            for f in fields:
                others = [correct[g] for g in fields if g != f]
                out[k, rid, f] = {L for L, rng in options[k][rid, f].items() if L != truth[rid, f] and rng in others}
    return out


def main():
    fu = followups()
    boot, (plan, options, truth, targets) = hd_boot(fu)
    answers, _, _ = fu.load_argon(targets)
    nv = {k: {key: answers["novideo", k][key][1] for key in targets} for k in fu.KS}
    dec = decoys(plan, options, truth, fu.KS)

    def acc(keys, k):
        return boot.ratio(boot.per_video((key, nv[k][key]) for key in keys), boot.per_video((key, 1) for key in keys))

    per_k, fixed = [], []
    for k in fu.KS:
        keys = [key for key in targets if not dec[k, *key]]
        a_k, a_1 = acc(keys, k), acc(keys, 1)
        row = dict(group_defined_at_k=k, questions=len(keys))
        for lab, t in (("novideo_acc_at_k", ci(*a_k)), ("novideo_acc_same_questions_k1", ci(*a_1)),
                       ("change_vs_k1", ci(a_k[0] - a_1[0], a_k[1] - a_1[1]))):
            row.update({f"{lab}_pct": t[0], f"{lab}_ci_low": t[1], f"{lab}_ci_high": t[2]})
        per_k.append(row)
    ref = {int(r["k"]): r for r in csv.DictReader(open(FOLLOWUPS / "elimination_test.csv")) if r["model"] == "Argon"}
    got = per_k[-1]
    want = float(ref[32]["no_decoy_change_vs_k1_pp"]), float(ref[32]["no_decoy_change_vs_k1_ci_low"]), \
        float(ref[32]["no_decoy_change_vs_k1_ci_high"])
    match = all(abs(a - b) < 1e-3 for a, b in zip((got["change_vs_k1_pct"], got["change_vs_k1_ci_low"],
                                                    got["change_vs_k1_ci_high"]), want))
    write_csv(OUT / "reproduction.csv", [dict(source="elimination_test.csv Argon k=32 no_decoy_change_vs_k1",
                                              followups=want, reproduced=(got["change_vs_k1_pct"], got["change_vs_k1_ci_low"],
                                                                          got["change_vs_k1_ci_high"]), match=match)])
    if not match:
        sys.exit("#44: +9.6 pp not reproduced")
    k32set = [key for key in targets if not dec[32, *key]]
    a1 = acc(k32set, 1)
    for k in fu.KS:
        a = acc(k32set, k)
        row = dict(fixed_set="no decoy at k=32", questions=len(k32set), k=k)
        has_decoy_here = sum(bool(dec[k, *key]) for key in k32set)
        row["of_which_have_a_decoy_at_this_k"] = has_decoy_here
        for lab, t in (("novideo_acc", ci(*a)), ("change_vs_k1", ci(a[0] - a1[0], a[1] - a1[1]))):
            row.update({f"{lab}_pct": t[0], f"{lab}_ci_low": t[1], f"{lab}_ci_high": t[2]})
        fixed.append(row)
    write_csv(OUT / "no_decoy_group_by_k.csv", per_k)
    write_csv(OUT / "fixed_k32_no_decoy_set.csv", fixed)
    for r in per_k + fixed:
        print({k: (round(v, 1) if isinstance(v, float) else v) for k, v in r.items()})


if __name__ == "__main__":
    run_item(main)
