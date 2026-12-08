"""#11 CC4D "done correctly?" accuracy re-weighted to the error rate of the full CC4D data.

Run from the repository root: python results/paper_analyses_20261207/item11_reweight/analyze.py
1. Error rate from data/cc4d_dense_v1/ground_truth.jsonl (all 350 usable recordings of the CaptainCook4D
   annotations; see that README): share of step_correct targets that are false.
   (a) draft definition: all step entries, incl. steps without footage (start_time = -1, almost all "wrong");
   (b) performed steps only (start_time >= 0), the population the k32 benchmark scores (not-done steps excluded).
   The draft's 32% is reproduced by (a); the run stops if it is not.
2. Re-weighted accuracy = (1 - p) * acc(steps done right) + p * acc(steps done wrong), both accuracies from the
   k32 runs (orders pooled, performed steps), for each model, condition and k; CIs from the shared recording
   bootstrap with p held fixed. Constant baseline "always answer done correctly" = 1 - p (the better constant when
   p < 0.5); normalized accuracy = (acc - base) / (1 - base). Balanced accuracy does not depend on p.
Also reproduces the per-class accuracies printed by results/paper_answer_bias.py (1 decimal).
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common import CC4D_KS, CC4D_NAMES, ROOT, cc4d_boot, cc4d_rows, cc4d_truth, ci, run_item, write_csv  # noqa: E402

OUT = Path(__file__).resolve().parent
DRAFT_RIGHT_WRONG = {  # results/paper_answer_bias_out.txt: accuracy on steps done right / wrong
    ("argon", "video"): {"8": (66.1, 71.0), "16": (63.8, 71.3), "32": (65.0, 72.5), "all": (64.7, 69.7)},
    ("argon", "novideo"): {"8": (44.7, 56.5), "16": (56.4, 51.9), "32": (59.7, 43.7), "all": (57.3, 50.2)},
    ("qwen32b", "video"): {"8": (71.0, 35.0), "16": (83.9, 18.8), "32": (88.0, 13.5), "all": (94.5, 7.3)},
    ("qwen32b", "novideo"): {"8": (65.9, 23.5), "16": (75.8, 13.5), "32": (84.6, 7.3), "all": (98.1, 3.7)},
}


def error_rate():
    gt = [json.loads(s) for s in open(ROOT / "data/cc4d_dense_v1/ground_truth.jsonl")]
    steps = [g for g in gt if g["field_id"].endswith("_correct")]
    done = [g for g in steps if g["evidence"]["start_time"] >= 0]
    recs = {g["report_id"] for g in gt}
    out = []
    for name, s in (("all step entries (draft definition)", steps), ("performed steps only", done)):
        wrong = sum(g["target"] is False for g in s)
        out.append(dict(definition=name, recordings=len(recs), steps=len(s), done_wrong=wrong,
                        error_rate_pct=100 * wrong / len(s)))
    return out


def main():
    rates = error_rate()
    write_csv(OUT / "error_rate.csv", rates)
    if round(rates[0]["error_rate_pct"]) != 32:
        sys.exit(f"#11: draft error rate 32% not reproduced: {rates}")
    print("error rates:", [(r["definition"], round(r["error_rate_pct"], 2)) for r in rates])
    boot, truth = cc4d_boot(), cc4d_truth()
    rows, repro = [], []
    for m in ("argon", "qwen32b"):
        for cond in ("video", "novideo"):
            R = [r for r in cc4d_rows(m, cond) if r["f"].endswith("_correct") and r["nd"] == 0]
            for k in CC4D_KS:
                rk = [r for r in R if r["k"] == k]
                tr = [truth[r["rep"], r["f"]] for r in rk]
                a = boot.ratio(boot.sums((r["rep"], r["ok"]) for r, t in zip(rk, tr) if t),
                               boot.sums((r["rep"], 1) for r, t in zip(rk, tr) if t))
                b = boot.ratio(boot.sums((r["rep"], r["ok"]) for r, t in zip(rk, tr) if not t),
                               boot.sums((r["rep"], 1) for r, t in zip(rk, tr) if not t))
                want = DRAFT_RIGHT_WRONG[m, cond][k]
                repro.append(dict(model=CC4D_NAMES[m], condition=cond, k=k, acc_done_right=round(a[0], 2),
                                  acc_done_wrong=round(b[0], 2), draft=want,
                                  match=(round(a[0], 1), round(b[0], 1)) == want))
                in_sample_p = 1 - sum(tr) / len(tr)
                raw = boot.ratio(boot.sums((r["rep"], r["ok"]) for r in rk), boot.sums((r["rep"], 1) for r in rk))
                row = dict(model=CC4D_NAMES[m], condition=cond, k=k, steps_scored=len(rk),
                           in_sample_error_rate_pct=100 * in_sample_p,
                           acc_done_right_pct=a[0], acc_done_wrong_pct=b[0])
                t = ci(*raw)
                row.update(in_sample_accuracy_pct=t[0], in_sample_accuracy_ci_low=t[1], in_sample_accuracy_ci_high=t[2],
                           in_sample_always_yes_pct=100 * (1 - in_sample_p))
                bal = ci((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
                row.update(balanced_pct=bal[0], balanced_ci_low=bal[1], balanced_ci_high=bal[2])
                for tag, rate in (("p32", rates[0]["error_rate_pct"] / 100), ("p29", rates[1]["error_rate_pct"] / 100)):
                    acc = ci((1 - rate) * a[0] + rate * b[0], (1 - rate) * a[1] + rate * b[1])
                    base = 100 * max(rate, 1 - rate)
                    norm = ci(*((x - base) / (100 - base) for x in ((1 - rate) * a[0] + rate * b[0],
                                                                    (1 - rate) * a[1] + rate * b[1])))
                    row.update({f"{tag}_error_rate_pct": 100 * rate, f"{tag}_reweighted_pct": acc[0],
                                f"{tag}_reweighted_ci_low": acc[1], f"{tag}_reweighted_ci_high": acc[2],
                                f"{tag}_always_yes_pct": base, f"{tag}_normalized": norm[0],
                                f"{tag}_normalized_ci_low": norm[1], f"{tag}_normalized_ci_high": norm[2]})
                rows.append(row)
    write_csv(OUT / "reproduction.csv", repro)
    if not all(r["match"] for r in repro):
        sys.exit(f"#11: per-class accuracies of paper_answer_bias.py not reproduced: {[r for r in repro if not r['match']]}")
    write_csv(OUT / "reweighted_accuracy.csv", rows)
    for r in rows:
        print(r["model"], r["condition"], r["k"], f"raw {r['in_sample_accuracy_pct']:.1f}",
              f"rw32 {r['p32_reweighted_pct']:.1f} [{r['p32_reweighted_ci_low']:.1f}, {r['p32_reweighted_ci_high']:.1f}]",
              f"norm32 {r['p32_normalized']:+.3f}", f"rw29 {r['p29_reweighted_pct']:.1f}", f"bal {r['balanced_pct']:.1f}")


if __name__ == "__main__":
    run_item(main)
