"""HD-EPIC k curve with and without duplicate questions.

A duplicate pair is two of a video's 32 localization questions that ask about the same action
(label normalized as in hd_epic_q40_v2: lowercase, "put down"/"leave" -> "put") with the same
correct interval. They can only hint at each other when they share a call, which happens more
as k grows, so the k curve may be biased. This recomputes it without them.

Usage: python results/hd_epic_dup_check.py PER_FIELD_CSV
PER_FIELD_CSV is results/hd_epic_q40_v1_four_model_baseline_20261110/per_field.csv on branch
docs/hd-epic-four-model-baseline-20261110.
"""

import collections
import csv
import hashlib
import json
import random
import re
import sys

SEED = 20261017  # scripts/prepare_hd_epic_baseline.py
DATA = "data/hd_epic_q40_v1"
MODELS = ["argon", "lite", "qwen32b", "qwen8b"]
KS = ["1", "4", "8", "16", "32"]
DRAWS = 10000


def ordered(fields, rid, role):
    out = sorted(fields, key=lambda f: f["id"])
    digest = hashlib.sha256(f"{SEED}:{rid}:{role}".encode()).digest()
    random.Random(int.from_bytes(digest, "big")).shuffle(out)
    return out


def action(question):
    a = re.search(r"<([^>]*)>", question).group(1).lower()
    return re.sub(r"^(put down|leave)\b", "put", a)


def duplicates():
    """Return ({(report, field)} of the 2,336 cohort, {(report, field)} that are duplicates)."""
    answer = {}
    for line in open(f"{DATA}/ground_truth.jsonl"):
        g = json.loads(line)
        answer[(g["report_id"], g["field_id"])] = g["target_text"]
    cohort, dup = set(), set()
    for line in open(f"{DATA}/reports.jsonl"):
        r = json.loads(line)
        loc = [f for f in r["fields"] if f["id"].startswith("loc_")]
        if len(loc) < 32:
            continue
        groups = collections.defaultdict(list)
        for f in ordered(loc, r["id"], "localization")[:32]:
            key = (r["id"], f["id"])
            cohort.add(key)
            groups[(action(f["question"]), answer[key])].append(key)
        dup.update(k for g in groups.values() if len(g) > 1 for k in g)
    return cohort, dup


def main(path):
    cohort, dup = duplicates()
    correct = {}  # (model, k) -> {(report, field): 0/1}
    for row in csv.DictReader(open(path)):
        key = (row["report_id"], row["field_id"])
        if key in cohort:
            correct.setdefault((row["model"], row["batch_size"]), {})[key] = row["correct"] == "True"
    for cell in correct.values():
        assert set(cell) == cohort, "cohort does not match the per-field file"
    videos = sorted({rid for rid, _ in cohort})
    by_video = {v: [k for k in cohort if k[0] == v] for v in videos}
    subsets = {"all": cohort, "no_dup": cohort - dup, "dup": dup}
    print(f"{len(cohort)} questions, {len(videos)} videos; duplicates: {len(dup)} questions in "
          f"{len({k[0] for k in dup})} videos\n")

    def acc(model, k, keys):
        c = correct[(model, k)]
        return 100 * sum(c[q] for q in keys) / len(keys)

    rng = random.Random(SEED)
    draws = [[rng.choice(videos) for _ in videos] for _ in range(DRAWS)]

    def diff_ci(model, k1, k2, subset):
        """k2 minus k1 accuracy, paired, 95% bootstrap over videos."""
        s = subsets[subset]
        a, b = correct[(model, k1)], correct[(model, k2)]
        per = {v: [b[q] - a[q] for q in by_video[v] if q in s] for v in videos}
        est = []
        for d in draws:
            vals = [x for v in d for x in per[v]]
            est.append(100 * sum(vals) / len(vals))
        est.sort()
        point = 100 * sum(x for v in videos for x in per[v]) / len(s)
        return point, est[int(0.025 * DRAWS)], est[int(0.975 * DRAWS)]

    print("Accuracy (%) by k")
    print(f"{'model':8} {'subset':7} " + " ".join(f"{'k=' + k:>6}" for k in KS))
    for m in MODELS:
        for name, keys in subsets.items():
            print(f"{m:8} {name:7} " + " ".join(f"{acc(m, k, keys):6.1f}" for k in KS))
    print("\nPaired differences (pt) [95% CI], bootstrap over videos")
    for k1, k2 in [("8", "32"), ("1", "8"), ("1", "32")]:
        print(f"\nk={k2} minus k={k1}")
        for m in MODELS:
            cells = []
            for name in subsets:
                p, lo, hi = diff_ci(m, k1, k2, name)
                cells.append(f"{name} {p:+5.1f} [{lo:+5.1f}, {hi:+5.1f}]")
            print(f"  {m:8} " + "   ".join(cells))


if __name__ == "__main__":
    main(sys.argv[1])
