"""#10 Balanced accuracy of the CC4D "done correctly?" question (performed steps only).

Run from the repository root: python results/paper_analyses_20261207/item10_balanced/analyze.py
Balanced accuracy = mean of the accuracy on steps done right and on steps done wrong (not_visible counts as wrong).
Argon and Qwen3-VL-32B, with and without video, every k; orders pooled (each step counted once per order) and
forward only; paired k=all - k=8 differences on the shared CC4D recording bootstrap (2,000 draws, seed 20261124).
Reproduction: the forward-only, 951-step balanced accuracy of the 11/25-11/28 reports (Argon 69.39 / 68.01 at
k=8 / k=all; Qwen3-VL-32B 53.54 / 51.49). The 951-step set drops cc4d-18_101 step09_correct (annotated -1/-1),
as those reports did; the pooled main table uses all 952 performed steps of the paper scripts.
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common import CC4D_KS, CC4D_NAMES, cc4d_boot, cc4d_rows, cc4d_truth, ci, run_item, write_csv  # noqa: E402

OUT = Path(__file__).resolve().parent
REFERENCE = {("argon", "8"): 69.39, ("argon", "all"): 68.01, ("qwen32b", "8"): 53.54, ("qwen32b", "all"): 51.49}
DROP = ("cc4d-18_101", "step09_correct")


def parts(boot, rows, truth):
    """Per-recording sums: right on truth-True, n truth-True, right on truth-False, n truth-False, right, n."""
    t = [truth[r["rep"], r["f"]] for r in rows]
    s = lambda f: boot.sums((r["rep"], f(r, tt)) for r, tt in zip(rows, t))  # noqa: E731
    return (s(lambda r, tt: r["ok"] * tt), s(lambda r, tt: tt), s(lambda r, tt: r["ok"] * (not tt)),
            s(lambda r, tt: not tt), s(lambda r, tt: r["ok"]), s(lambda r, tt: 1))


def balanced(boot, P):
    a, na, b, nb, c, n = P
    idx = boot.idx
    point = 50 * (a.sum() / na.sum() + b.sum() / nb.sum())
    draws = 50 * (a[idx].sum(1) / na[idx].sum(1) + b[idx].sum(1) / nb[idx].sum(1))
    return point, draws


def main():
    boot, truth = cc4d_boot(), cc4d_truth()
    table, diffs, repro = [], [], []
    store = {}
    for m in ("argon", "qwen32b"):
        for cond in ("video", "novideo"):
            R = [r for r in cc4d_rows(m, cond) if r["f"].endswith("_correct") and r["nd"] == 0]
            assert all(isinstance(truth[r["rep"], r["f"]], bool) for r in R)
            for orders, label in ((("fwd", "rev"), "pooled"), (("fwd",), "forward")):
                for k in CC4D_KS:
                    rows = [r for r in R if r["k"] == k and r["o"] in orders]
                    P = parts(boot, rows, truth)
                    store[m, cond, label, k] = balanced(boot, P)
                    a, na, b, nb, c, n = P
                    acc = ci(*boot.ratio(c, n))
                    bal = ci(*store[m, cond, label, k])
                    table.append(dict(model=CC4D_NAMES[m], condition=cond, orders=label, k=k,
                                      steps=int(n.sum() / len(orders)), truth_done_right_pct=100 * na.sum() / n.sum(),
                                      balanced_pct=bal[0], balanced_ci_low=bal[1], balanced_ci_high=bal[2],
                                      acc_on_done_right_pct=100 * a.sum() / na.sum(),
                                      acc_on_done_wrong_pct=100 * b.sum() / nb.sum(),
                                      accuracy_pct=acc[0], accuracy_ci_low=acc[1], accuracy_ci_high=acc[2]))
                pa, da = store[m, cond, label, "8"]
                pb, db = store[m, cond, label, "all"]
                t = ci(pb - pa, db - da)
                diffs.append(dict(model=CC4D_NAMES[m], condition=cond, orders=label, change="k=all - k=8",
                                  balanced_pp=t[0], ci_low=t[1], ci_high=t[2],
                                  p_two_sided=float(min(1, 2 * min(((db - da) <= 0).mean(), ((db - da) >= 0).mean())))))
            if cond == "video":  # reproduce the 951-step forward references
                for k in ("8", "all"):
                    rows = [r for r in R if r["k"] == k and r["o"] == "fwd" and (r["rep"], r["f"]) != DROP]
                    assert len(rows) == 951
                    got = balanced(boot, parts(boot, rows, truth))[0]
                    repro.append(dict(model=CC4D_NAMES[m], k=k, steps=951, reproduced_pct=round(got, 4),
                                      reference_pct=REFERENCE[m, k], match=round(got, 2) == REFERENCE[m, k]))
    write_csv(OUT / "reproduction.csv", repro)
    if not all(r["match"] for r in repro):
        sys.exit(f"#10: reference balanced accuracy not reproduced: {repro}")
    write_csv(OUT / "balanced_accuracy.csv", table)
    write_csv(OUT / "balanced_accuracy_change.csv", diffs)
    for r in repro:
        print("repro", r)
    for r in diffs:
        print(r["model"], r["condition"], r["orders"], f"{r['balanced_pp']:+.2f} [{r['ci_low']:+.2f}, {r['ci_high']:+.2f}]")


if __name__ == "__main__":
    run_item(main)
