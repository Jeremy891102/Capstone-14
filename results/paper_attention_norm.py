"""Section 4.5 / #12: do later answers lean on earlier answers beyond what having more of them explains?

Usage: python results/paper_attention_norm.py ATTN_DIR  (k32_{fwd,rev}_kall{,_B}.jsonl from scripts/qwen_attention.py,
  on vm2 ~/cc4d_run/attn/)  -> results/paper_attention_norm_out.txt
Qwen3-VL-32B, k=all, 54 reports. Per answer: a = share of its attention on earlier response tokens (mean over layers and
heads); E = tokens of the earlier answers in the same call (lower bound: JSON between answers not counted); under
uniform attention a would be E / (prompt tokens + E). Enrichment = a / that value.
1. Enrichment by position. 2. Elasticity: slope of log a on log E with one fixed effect per question (the same
question is asked forward and reversed, so at two values of E); 1 = share grows exactly with the number of tokens,
above 1 = leans more than the count explains. Bootstrap over reports, 1,000 draws. Answers 0 have E=0 and are dropped.
"""
import collections, glob, json, sys
import numpy as np

recs = []
for f in sorted(glob.glob(f"{sys.argv[1]}/k32_*_kall*.jsonl")):
    order = "fwd" if "_fwd_" in f else "rev"
    calls = collections.defaultdict(list)
    for l in open(f):
        a = json.loads(l)
        calls[a["call_id"]].append(a)
    for rows in calls.values():
        rows.sort(key=lambda a: a["index"])
        e = 0
        for a in rows:
            if a["index"] > 0 and e > 0:
                x = np.array(a["attention"])
                recs.append(dict(rep=a["report_id"], q=a["report_id"] + a["field_id"], idx=a["index"], E=e,
                                 share=x[:, 3].mean(), exp=e / (a["prompt_tokens"] + e)))
            e += a["answer_tokens"]
rep = np.array([r["rep"] for r in recs]); q = np.array([r["q"] for r in recs])
idx = np.array([r["idx"] for r in recs]); E = np.array([r["E"] for r in recs], float)
share = np.array([r["share"] for r in recs]); exp = np.array([r["exp"] for r in recs])
R = share / exp
lines = [f"{len(recs)} answers (positions >= 1), {len(set(rep))} reports",
         "enrichment = share on earlier answers / share under uniform attention, by position:"]
for lo, hi in ((1, 3), (4, 7), (8, 15), (16, 31), (32, 79)):
    m = (idx >= lo) & (idx <= hi)
    lines.append(f"  positions {lo:2d}-{hi:2d}: n={m.sum():4d}  share {100 * share[m].mean():5.1f}%  expected {100 * exp[m].mean():5.2f}%"
                 f"  enrichment {np.median(R[m]):6.1f}x (median)")
qi = np.unique(q, return_inverse=True)[1]
def elasticity(I):
    x, y = np.log(E[I]), np.log(share[I]); qq = qi[I]
    cnt = np.bincount(qq); keep = cnt[qq] >= 2
    x, y, qq = x[keep], y[keep], qq[keep]
    dm = lambda v: v - (np.bincount(qq, v) / np.maximum(np.bincount(qq), 1))[qq]
    xd, yd = dm(x), dm(y)
    return (xd @ yd) / (xd @ xd)
rng = np.random.default_rng(20261210)
reps = np.unique(rep); by = {r: np.where(rep == r)[0] for r in reps}
b0 = elasticity(np.arange(len(recs)))
bs = [elasticity(np.concatenate([by[r] for r in rng.choice(reps, len(reps))])) for _ in range(1000)]
lines.append(f"elasticity of the share on earlier answers w.r.t. their token count (question fixed effects): "
             f"{b0:.2f} [{np.percentile(bs, 2.5):.2f}, {np.percentile(bs, 97.5):.2f}]  (1 = in proportion to the tokens)")
open("results/paper_attention_norm_out.txt", "w").write("\n".join(lines) + "\n")
print("\n".join(lines))
