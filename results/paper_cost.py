"""Section 4.6: cost per correct answer, HD-EPIC Argon, k=1,4,8,16,32.

Usage: python results/paper_cost.py    (reads results/paper_cost_inputs/, writes results/paper_cost_out.txt)
Inputs: video per_call.csv from the Azure VM ~/Capstone-14/outputs/vertex_argon_full_size{1,4,8,16,32}_*/
  (k=8, 32 also on branch analysis/hd-epic-video-gain-followups); no-video per_call.csv and paired_per_field.csv
  from branch codex/hd-epic-argon-novideo-20261125. The k=1 video run covers all 3,212 questions; we keep
  the 2,336 that every other run has (call_id = report::field=FIELD, matched to paired_per_field.csv).
Price: Argon, USD per million tokens: input 4, cached input 0.2, output (incl. reasoning) 20, undiscounted
(results/hd_epic_video_gain_followups_20261207/cost_notes.json; not re-checked on 2026-12-07).
The cost_usd column of the video runs is exactly half of this: it includes the 50% credit.
Marginal cost = (cost with video - cost without) / (extra correct answers).
"""
import csv, pathlib

D = pathlib.Path(__file__).resolve().parent / "paper_cost_inputs"
P_IN, P_CACHED, P_OUT = 4e-6, 0.2e-6, 20e-6
rd = lambda p: list(csv.DictReader(open(p)))


def cost(rows, out):
    return sum((float(r["prompt_tokens"]) - float(r["cached_prompt_tokens"])) * P_IN
               + float(r["cached_prompt_tokens"]) * P_CACHED + float(r[out]) * P_OUT for r in rows)


nv, pf = rd(D / "argon_novideo_per_call.csv"), rd(D / "argon_paired_per_field.csv")
keep = {(r["report_id"], r["field_id"]) for r in pf if r["batch_size"] == "1"}
assert len(keep) == 2336
lines = ["k  calls  cost_video  cost_novideo  correct_v  correct_nv  $/correct_v  $/correct_nv  $/extra correct"]
for k in (1, 4, 8, 16, 32):
    v = rd(D / f"argon_video_k{k}" / "per_call.csv")
    if k == 1:
        v = [r for r in v if (r["report_id"], r["call_id"].split("field=")[1]) in keep]
    n = [r for r in nv if r["batch_size"] == str(k)]
    p = [r for r in pf if r["batch_size"] == str(k)]
    assert len(p) == 2336 and len(v) == len(n)
    cv, cn = cost(v, "completion_tokens_including_reasoning"), cost(n, "completion_including_reasoning")
    av = sum(r["video_correct"] == "True" for r in p)
    assert av == sum(int(r["correct"]) for r in v), k  # call log agrees with the per-question scores
    an = sum(r["correct"] == "True" for r in p)
    lines.append(f"{k:<2d} {len(v):5d}  {cv:9.2f}  {cn:11.2f}  {av:9d}  {an:10d}  {cv / av:10.4f}  {cn / an:11.4f}  {(cv - cn) / (av - an):14.4f}")
(D.parent / "paper_cost_out.txt").write_text("\n".join(lines) + "\n")
print("\n".join(lines))
