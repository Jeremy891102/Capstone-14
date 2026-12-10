"""Section 4.6 / #14: tokens and time per question against k, HD-EPIC (the 2,336 questions of every other table).

Usage: python results/paper_cost_tokens.py -> results/paper_cost_tokens_out.txt
Argon (API): input tokens per question, latency (sum of API call times, NOT elapsed time: calls ran in parallel),
  $ per correct answer as paper_cost.py, and $ per correct answer if the video of a report were read from the cache
  in every call after its first (cached price 0.2 vs 4 USD per million input tokens). Video tokens of a report =
  prompt tokens of its k=32 call with the video minus the same call without it.
Qwen3-VL-32B and -8B (self-hosted, HF generate): input tokens and total_call_s per question; no price.
"""
import csv, collections, pathlib

D = pathlib.Path(__file__).resolve().parent / "paper_cost_inputs"
rd = lambda p: list(csv.DictReader(open(D / p)))
P_IN, P_C, P_OUT = 4e-6, 0.2e-6, 20e-6
pf, nv = rd("argon_paired_per_field.csv"), rd("argon_novideo_per_call.csv")
keep = {(r["report_id"], r["field_id"]) for r in pf if r["batch_size"] == "1"}
lines = []

# video tokens per report
v32 = {r["report_id"]: float(r["prompt_tokens"]) for r in rd("argon_video_k32/per_call.csv")}
n32 = {r["report_id"]: float(r["prompt_tokens"]) for r in nv if r["batch_size"] == "32"}
vt = {rep: v32[rep] - n32[rep] for rep in v32}

lines.append("Argon, with video: k, input tok/question, cached %, latency s/question, $/correct actual, $/correct if video cached after first call")
for k in (1, 4, 8, 16, 32):
    v = rd(f"argon_video_k{k}/per_call.csv")
    if k == 1:
        v = [r for r in v if (r["report_id"], r["call_id"].split("field=")[1]) in keep]
    av = sum(r["video_correct"] == "True" for r in pf if r["batch_size"] == str(k))
    seen, actual, ideal = set(), 0.0, 0.0
    for r in v:  # file order = call order within a report
        p, c, o = float(r["prompt_tokens"]), float(r["cached_prompt_tokens"]), float(r["completion_tokens_including_reasoning"])
        actual += (p - c) * P_IN + c * P_C + o * P_OUT
        cc = c if r["report_id"] not in seen else max(c, min(p, vt[r["report_id"]]))
        seen.add(r["report_id"])
        ideal += (p - cc) * P_IN + cc * P_C + o * P_OUT
    inp = sum(float(r["prompt_tokens"]) for r in v); ca = sum(float(r["cached_prompt_tokens"]) for r in v)
    lat = sum(float(r["api_wall_s"]) for r in v)
    lines.append(f"{k:2d}  {inp / 2336:7.0f}  {100 * ca / inp:5.1f}  {lat / 2336:6.2f}  {actual / av:7.4f}  {ideal / av:7.4f}")

for name, f in (("Qwen3-VL-32B", "qwen32b_per_call.csv"), ("Qwen3-VL-8B", "qwen8b_per_call.csv")):
    rows = rd(f)
    lines.append(f"\n{name}, with video: k, input tok/question, total_call_s per question")
    for k in (1, 4, 8, 16, 32):
        r = [x for x in rows if x["batch_size"] == str(k)]
        if k == 1:
            r = [x for x in r if (x["report_id"], x["call_id"].split("field=")[1]) in keep]
        lines.append(f"{k:2d}  {sum(float(x['prompt_tokens']) for x in r) / 2336:7.0f}  {sum(float(x['total_call_s']) for x in r) / 2336:6.2f}   (calls {len(r)})")
(D.parent / "paper_cost_tokens_out.txt").write_text("\n".join(lines) + "\n")
print("\n".join(lines))
