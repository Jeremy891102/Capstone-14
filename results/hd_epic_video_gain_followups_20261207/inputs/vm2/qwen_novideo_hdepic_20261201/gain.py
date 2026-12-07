"""Video gain by k for Qwen3-VL-8B/32B on HD-EPIC (2,336 targets), per-video bootstrap CIs."""
import csv, gzip, json, random, collections, sys
from pathlib import Path
O = Path("/home/nyu-data/Capstone-14/outputs"); N = Path("/home/nyu-data/qwen_novideo_hdepic_20261201")
KS = (1, 4, 8, 16, 32)

def with_video(name):
    out = {}
    if name == "32b":
        for r in csv.DictReader(open(O / "qwen32b_accelerated_baseline_20261109/per_field.csv")):
            out[(int(r["batch_size"]), r["report_id"], r["field_id"])] = r["correct"] == "True"
    else:
        for l in gzip.open(O / "qwen8b_baseline_verified_20261105/calls.jsonl.gz", "rt"):
            c = json.loads(l)
            for f in c["scoring"]["fields"]:
                out[(c["batch_size"], c["source_request"]["report_id"], f["field_id"])] = bool(f["correct"])
    return out

def no_video(name):
    out = {}
    for l in gzip.open(N / f"out_{name}/calls.jsonl.gz", "rt"):
        c = json.loads(l)
        for f in c["scoring"]["fields"]:
            out[(c["batch_size"], c["report_id"], f["field_id"])] = bool(f["correct"])
    return out

def table(name):
    nv = no_video(name); targets = {(r, f) for (k, r, f) in nv if k == 8}
    wv = {key: v for key, v in with_video(name).items() if (key[1], key[2]) in targets}
    acc = collections.defaultdict(lambda: [0, 0])
    for cond, d in (("v", wv), ("n", nv)):
        assert all(sum(1 for (k, _, _) in d if k == kk) == 2336 for kk in KS), (name, cond)
        for (k, r, f), ok in d.items():
            acc[(cond, k, r)][0] += ok; acc[(cond, k, r)][1] += 1
    vids = sorted({r for (_, _, r) in acc})
    pooled = lambda c, k, vs: 100 * sum(acc[(c, k, v)][0] for v in vs) / sum(acc[(c, k, v)][1] for v in vs)
    gain = lambda k, vs: pooled("v", k, vs) - pooled("n", k, vs)
    def ci(fn):
        rng = random.Random(0); xs = sorted(fn([rng.choice(vids) for _ in vids]) for _ in range(2000)); return xs[50], xs[1949]
    print(f"== Qwen3-VL-{name.upper()} ({len(vids)} videos)\nk   video  novideo  gain [95% CI]")
    for k in KS:
        lo, hi = ci(lambda s: gain(k, s))
        print(f"{k:<3} {pooled('v',k,vids):5.1f}  {pooled('n',k,vids):5.1f}   {gain(k,vids):+5.1f} [{lo:+.1f}, {hi:+.1f}]")
    for a, b in ((1, 8), (8, 32)):
        for lab, fn in (("video", lambda s: pooled("v", b, s) - pooled("v", a, s)),
                        ("novideo", lambda s: pooled("n", b, s) - pooled("n", a, s)),
                        ("gain change", lambda s: gain(b, s) - gain(a, s))):
            lo, hi = ci(fn); print(f"k={b}-k={a} {lab:<11} {fn(vids):+5.1f} [{lo:+.1f}, {hi:+.1f}]")

for m in sys.argv[1:]:
    table(m)
