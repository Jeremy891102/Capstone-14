"""Table 7 rows for Qwen3.5-122B on CC4D (k=8 and all, with and without the video, both orders pooled).

Usage: python results/paper_bias_qwen122b.py EVIDENCE_DIR FILL_DIR
  EVIDENCE_DIR: experiments/qwen35_gate3_audit_20261129/evidence/qwen35_gate3_resume_20261129
    on branch codex/qwen35-122b-gate3 (forward order, with the video; extract with git archive).
  FILL_DIR: the VM's ~/qwen122_cc4d_fill_20261210 (reverse order with the video; both orders without it),
    same server, prompts and settings as gate3.
Scored from the raw answers like results/paper_answer_bias.py: "done correctly?" fields of performed steps
(Yes = answered true; Wrong = accuracy on steps done wrong; Bal. = mean of accuracy on steps done right and
done wrong), and hallucination over all fields with target not_visible (unperformed steps).
"""

import glob
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
RUNS = {("with", "8"): ["k32_fwd_k8", "k32_rev_k8"], ("with", "all"): ["k32_fwd_kall", "k32_rev_kall"],
        ("no", "8"): ["k32nv_fwd_k8", "k32nv_rev_k8"], ("no", "all"): ["k32nv_fwd_kall", "k32nv_rev_kall"]}


def answers(run_dir):
    ans = {}
    for d in map(pathlib.Path, glob.glob(str(run_dir / "responses/*/"))):
        res = json.load(open(d / "result.json"))
        assert res["passed"], d
        content = json.load(open(d / "response.json"))["choices"][0]["message"]["content"]
        ans.update({(res["report_id"], f): v for f, v in json.loads(content).items()})
    return ans


def score(gt, ans):
    perf = [(key, t) for key, t in gt.items() if key[1].endswith("_correct") and t != "not_visible"]
    nd = [key for key, t in gt.items() if t == "not_visible"]
    assert all(key in ans for key, _ in perf) and all(key in ans for key in nd)
    said = {key: str(ans[key]).lower() for key, _ in perf}  # a few answers are the strings "true"/"false"
    yes = [said[key] == "true" for key, _ in perf]
    right = [said[key] == "true" for key, t in perf if t is True]
    wrong = [said[key] == "false" for key, t in perf if t is False]
    hall = [ans[key] != "not_visible" for key in nd]
    return yes, right, wrong, hall


def pct(x):
    return 100 * sum(x) / len(x)


def main(ev, fill):
    for (video, k), runs in RUNS.items():
        tot = [[], [], [], []]
        for run in runs:
            order = "fwd" if "_fwd_" in run else "rev"
            gt = {(g["report_id"], g["field_id"]): g["target"]
                  for g in map(json.loads, open(ROOT / f"data/cc4d_k32_v1/{order}/ground_truth.jsonl"))}
            base = pathlib.Path(ev if run.startswith("k32_fwd") else fill)
            parts = score(gt, answers(base / run))
            print(f"  {run:15} yes {pct(parts[0]):5.1f}  wrong {pct(parts[2]):5.1f}"
                  f"  bal {(pct(parts[1]) + pct(parts[2])) / 2:5.1f}  halluc {pct(parts[3]):5.1f}"
                  f"  (n={len(parts[0])}, {len(parts[2])} wrong, {len(parts[3])} not_visible)")
            for t, p in zip(tot, parts):
                t += p
        yes, right, wrong, hall = tot
        print(f"{video:4} video k={k:3} pooled  yes {pct(yes):.1f}  wrong {pct(wrong):.1f}"
              f"  bal {(pct(right) + pct(wrong)) / 2:.1f}  halluc {pct(hall):.1f}")


if __name__ == "__main__":
    main(*sys.argv[1:3])
