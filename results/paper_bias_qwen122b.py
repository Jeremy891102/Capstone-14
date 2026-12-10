"""Table 7 rows for Qwen3.5-122B on CC4D (forward order, with the video, k=8 and all).

Usage: python results/paper_bias_qwen122b.py EVIDENCE_DIR
  EVIDENCE_DIR: experiments/qwen35_gate3_audit_20261129/evidence/qwen35_gate3_resume_20261129
  on branch codex/qwen35-122b-gate3 (extract with git archive).
Yes and Bal. are the gate3 primary 951-step numbers in scoring.json (the set the text quotes).
Wrong: accuracy on the 540 performed steps done wrong. Hallucination: share of the fields of unperformed steps
(target not_visible in data/cc4d_k32_v1/fwd/ground_truth.jsonl) answered with anything but not_visible.
"""

import glob
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent


def main(ev):
    ev = pathlib.Path(ev)
    gt = {(g["report_id"], g["field_id"]): g["target"]
          for g in map(json.loads, open(ROOT / "data/cc4d_k32_v1/fwd/ground_truth.jsonl"))}
    scoring = json.load(open(ev / "scoring.json"))["results"]
    for k, run in (("8", "k32_fwd_k8"), ("all", "k32_fwd_kall")):
        p = scoring[f"122B_{run}"]["primary951"]
        scored = [json.loads(line) for line in open(ev / run / "performed_step_scores.jsonl")]
        wrong = [str(r["predicted"]).lower() == "false" for r in scored if r["target"] is False]
        ans = {}
        for d in glob.glob(str(ev / run / "responses/*/")):
            d = pathlib.Path(d)
            rid = json.load(open(d / "result.json"))["report_id"]
            content = json.load(open(d / "response.json"))["choices"][0]["message"]["content"]
            ans.update({(rid, f): v for f, v in json.loads(content).items()})
        nd = [key for key, t in gt.items() if t == "not_visible"]
        assert len(wrong) == 540 and all(key in ans for key in nd)
        hall = [ans[key] != "not_visible" for key in nd]
        print(f"k={k:3}  yes {p['says_correct_percent']:.1f}  wrong {100 * sum(wrong) / len(wrong):.1f}"
              f"  bal {p['balanced_accuracy_percent']:.1f}  halluc {100 * sum(hall) / len(hall):.1f} (n={len(nd)})")


if __name__ == "__main__":
    main(sys.argv[1])
