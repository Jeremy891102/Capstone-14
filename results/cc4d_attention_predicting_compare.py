"""Paired summaries of value-token and predicting-position attention.

python results/cc4d_attention_predicting_compare.py ATTN_DIR ROWS.json.gz RUNS_DIR [--out DIR]

The new rerun files must contain both `attention` and `attention_pred`. Bootstrap unit is a
recording; old/new deltas are paired within the same saved field and recording.
"""

from __future__ import annotations

import argparse
import collections
import csv
import gzip
import json
from pathlib import Path

import numpy as np

SEED = 0
BOOTSTRAPS = 500
MEASURES = ("raw", "prompt", "late", "sink", "ans")


def summarize(x: np.ndarray) -> dict[str, float]:
    late = x[len(x) * 3 // 4 :]
    prompt_share = x[:, 0] / (x[:, 0] + x[:, 2])
    late_share = late[:, 0] / (late[:, 0] + late[:, 2])
    return {
        "raw": float(x[:, 0].mean() * 100),
        "prompt": float(prompt_share.mean() * 100),
        "late": float(late_share.mean() * 100),
        "sink": float(x[:, 1].mean() * 100),
        "ans": float(x[:, 3].mean() * 100),
    }


def bootstrap_pair(records, fn, rng, draws=BOOTSTRAPS):
    by_record = collections.defaultdict(list)
    for row in records:
        by_record[row["rep"]].append(row)
    ids = sorted(by_record)

    def calc(sampled):
        sample = [row for r in sampled for row in by_record[r]]
        return fn(sample)

    point = fn(records)
    samples = [calc(rng.choice(ids, size=len(ids), replace=True)) for _ in range(draws)]
    values = np.asarray(samples, dtype=float)
    return tuple(float(v) for v in point), np.percentile(values, [2.5, 97.5], axis=0)


def fmt(est, ci):
    return f"{est:+.2f} [{ci[0]:+.2f}, {ci[1]:+.2f}]"


def read_attention(path: Path, order: str, suffix: str):
    out = {}
    for line in path.open():
        row = json.loads(line)
        if "attention_pred" not in row:
            raise ValueError(f"{path} is missing attention_pred; expected predicting-position rerun output")
        key = (row["report_id"], row["field_id"])
        out[key] = {
            "rep": row["report_id"],
            "q": row["report_id"] + row["field_id"],
            "order": order,
            "suffix": suffix,
            "idx": int(row["index"]),
            "n": int(row["call_len"]),
            "value": summarize(np.asarray(row["attention"], dtype=float)),
            "pred": summarize(np.asarray(row["attention_pred"], dtype=float)),
            "value_layer": np.asarray(row["attention"], dtype=float),
            "pred_layer": np.asarray(row["attention_pred"], dtype=float),
        }
    return out


def read_answers(run_dir: Path):
    from video_report.run_store import call_key

    answers = {}
    for line in (run_dir / "snapshot/requests.jsonl").read_text().splitlines():
        req = json.loads(line)
        state_path = run_dir / "calls" / f"{call_key(req['call_id'])}.json"
        state = json.loads(state_path.read_text())
        if state["status"] != "succeeded":
            continue
        attempt = state["final_attempt"]
        response = json.loads(
            (run_dir / f"responses/{call_key(req['call_id'])}/attempt-{attempt:04d}.json").read_text()
        )
        try:
            values = json.loads(response["response"]["text"])
        except (TypeError, ValueError):
            continue
        for field in req["field_ids"]:
            if field in values:
                value = values[field]
                answers[req["report_id"], field] = sorted(value) if isinstance(value, list) else value
    return answers


def _save_csv(path: Path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        return
    with path.open("w", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("attn_dir", type=Path)
    ap.add_argument("rows", type=Path)
    ap.add_argument("runs_dir", type=Path)
    ap.add_argument("--out", type=Path)
    args = ap.parse_args()
    rng = np.random.default_rng(SEED)

    # 3.1: all k=all answers, class A+B, forward and reverse.
    rows = []
    for suffix in ("", "_B"):
        for order in ("fwd", "rev"):
            run = read_attention(args.attn_dir / f"k32_{order}_kall{suffix}.jsonl", order, suffix)
            rows.extend(run.values())
    qid = {q: i for i, q in enumerate(sorted({r["q"] for r in rows}))}
    for r in rows:
        r["qid"] = qid[r["q"]]

    def section31(sample, key, stat):
        values = np.array([r[key][stat] for r in sample], dtype=float)
        return float(values.mean())

    def slope(sample, key, stat):
        x = np.log2(np.array([r["idx"] + 1 for r in sample], dtype=float))
        y = np.array([r[key][stat] for r in sample], dtype=float)
        qs = np.array([r["qid"] for r in sample], dtype=int)
        _, inv = np.unique(qs, return_inverse=True)
        counts = np.bincount(inv)
        xd = x - np.bincount(inv, weights=x)[inv] / counts[inv]
        yd = y - np.bincount(inv, weights=y)[inv] / counts[inv]
        return float(xd @ yd / (xd @ xd))

    table31 = []
    for stat in MEASURES:
        for kind in ("mean", "slope per doubling"):
            def paired(sample, stat=stat, kind=kind):
                if kind == "mean":
                    old = section31(sample, "value", stat)
                    new = section31(sample, "pred", stat)
                else:
                    old = slope(sample, "value", stat)
                    new = slope(sample, "pred", stat)
                return old, new, new - old

            point, ci = bootstrap_pair(rows, paired, rng)
            table31.append({"stat": stat, "summary": kind, "old_value": point[0], "old_ci_low": ci[0, 0], "old_ci_high": ci[1, 0], "new_value": point[1], "new_ci_low": ci[0, 1], "new_ci_high": ci[1, 1], "new_minus_old": point[2], "difference_ci_low": ci[0, 2], "difference_ci_high": ci[1, 2], "n_answers": len(rows), "recordings": len({r['rep'] for r in rows})})

    # 3.2: first eight questions, forward-only class A, with k=8 and k=all at the same positions.
    k8 = read_attention(args.attn_dir / "k32_fwd_k8.jsonl", "fwd", "")
    kall = read_attention(args.attn_dir / "k32_fwd_kall.jsonl", "fwd", "")
    common = [q for q in k8 if q in kall and k8[q]["idx"] == kall[q]["idx"] < 8]
    truth = {
        (row[2], row[3]): row[4]
        for row in json.load(gzip.open(args.rows, "rt"))
        if row[0] == "fwd" and row[1] == "all"
    }
    answer8 = read_answers(args.runs_dir / "k32_fwd_k8")
    answer_all = read_answers(args.runs_dir / "k32_fwd_kall")
    records32 = []
    for q in common:
        rep, field = q
        records32.append({
            "rep": rep,
            "q": q,
            "type": truth[rep, field],
            "same_answer": q in answer8 and q in answer_all and answer8[q] == answer_all[q],
            "k8": k8[q],
            "kall": kall[q],
        })
    groups = [("all", lambda r: True)]
    groups.extend((t, lambda r, t=t: r["type"] == t) for t in ("bool", "multi_choice", "seconds"))
    groups.extend((f"identical answer: {t}", lambda r, t=t: r["same_answer"] and (t == "all" or r["type"] == t)) for t in ("all", "bool", "multi_choice", "seconds"))
    table32 = []
    for group, choose in groups:
        selected = [r for r in records32 if choose(r)]
        if not selected:
            continue
        for stat in ("raw", "prompt", "late"):
            def paired(sample, stat=stat):
                vals = []
                for measure_key in ("value", "pred"):
                    x8 = np.mean([r["k8"][measure_key][stat] for r in sample])
                    xa = np.mean([r["kall"][measure_key][stat] for r in sample])
                    vals.extend((x8, xa, x8 - xa))
                return (*vals, vals[5] - vals[2])

            point, ci = bootstrap_pair(selected, paired, rng)
            table32.append({"group": group, "stat": stat, "n": len(selected), "recordings": len({r['rep'] for r in selected}), "old_k8": point[0], "old_k8_ci_low": ci[0, 0], "old_k8_ci_high": ci[1, 0], "old_kall": point[1], "old_kall_ci_low": ci[0, 1], "old_kall_ci_high": ci[1, 1], "old_gap": point[2], "old_gap_ci_low": ci[0, 2], "old_gap_ci_high": ci[1, 2], "new_k8": point[3], "new_k8_ci_low": ci[0, 3], "new_k8_ci_high": ci[1, 3], "new_kall": point[4], "new_kall_ci_low": ci[0, 4], "new_kall_ci_high": ci[1, 4], "new_gap": point[5], "new_gap_ci_low": ci[0, 5], "new_gap_ci_high": ci[1, 5], "new_minus_old_gap": point[6], "gap_difference_ci_low": ci[0, 6], "gap_difference_ci_high": ci[1, 6]})

    print(f"3.1: {len(rows)} answers / {len({r['rep'] for r in rows})} reports; {BOOTSTRAPS} recording resamples, seed {SEED}")
    print("| Statistic | Summary | Old value tokens [95% CI] | New predicting positions [95% CI] | New − old [95% CI] |")
    print("|---|---|---:|---:|---:|")
    for r in table31:
        print(f"| {r['stat']} | {r['summary']} | {fmt(r['old_value'], (r['old_ci_low'],r['old_ci_high']))} | {fmt(r['new_value'], (r['new_ci_low'],r['new_ci_high']))} | {fmt(r['new_minus_old'], (r['difference_ci_low'],r['difference_ci_high']))} |")
    print(f"\n3.2: {len(records32)} same-position questions / {len({r['rep'] for r in records32})} reports")
    print("| Group | n | Measure | Old k=8 − k=all [95% CI] | New k=8 − k=all [95% CI] | Change in gap [95% CI] |")
    print("|---|---:|---|---:|---:|---:|")
    for r in table32:
        print(f"| {r['group']} | {r['n']} | {r['stat']} | {fmt(r['old_gap'], (r['old_gap_ci_low'],r['old_gap_ci_high']))} | {fmt(r['new_gap'], (r['new_gap_ci_low'],r['new_gap_ci_high']))} | {fmt(r['new_minus_old_gap'], (r['gap_difference_ci_low'],r['gap_difference_ci_high']))} |")
    if args.out:
        args.out.mkdir(parents=True, exist_ok=True)
        _save_csv(args.out / "section31_old_new.csv", table31)
        _save_csv(args.out / "section32_old_new.csv", table32)


if __name__ == "__main__":
    main()
