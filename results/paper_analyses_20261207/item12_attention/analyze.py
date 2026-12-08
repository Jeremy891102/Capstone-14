"""#12 Attention to earlier answers, normalized by the number of tokens it is spread over (Qwen3-VL-32B, CC4D).

Run from the repository root: python results/paper_analyses_20261207/item12_attention/analyze.py
Data: the five raw files of branch probe-predicting-positions (results/cc4d_attention_predicting_positions_20261126/
raw/*.jsonl.gz). Each row holds, for one answer and each of the 64 text layers, the attention share of four disjoint
regions [video, prompt before the video, rest of the prompt, earlier response]; region 4 is "earlier answers".
The raw files do not hold region sizes, so the response region size is recomputed on the CPU (VM2, read-only) by
re-tokenizing the saved responses with the model's own tokenizer (tokenizers library, tokenizer.json of
Qwen3-VL-32B-Instruct) and the span rules of scripts/qwen_attention.py (inputs/vm2/vm2_attn_tokens.json.gz; script in
inputs/vm2_extract_scripts/vm2_attn_tokens.py). Under the causal mask a query at response position p sees response
positions 0..p, so the region holds p + 1 tokens; for an answer with several query tokens the count is averaged over
them (the raw share is already the mean over the same rows). Check: the re-tokenized value/predictor token counts must
equal the raw rows' answer_tokens / predictor_tokens for every row (stop otherwise).
Measures (layer-mean share of region 4, x100, as the README's "Earlier answers"):
  share                    the README quantity (reproduced: k=all mean and slope, both query measures)
  per_response_token       share / tokens in the region (JSON keys, punctuation and answer values)
  per_answer_token         share / tokens of the earlier answer values only (the definition asked for; the region
                           also contains keys and punctuation, so this is an upper bound; first question excluded)
Slope as in README 3.1: question-demeaned measure on question-demeaned log2(index + 1), k=all rows (classes A+B,
forward and reverse), bootstrap over recordings with the shared CC4D index matrix (2,000 draws, seed 20261124).
Not identifiable from the raw data: whether attention concentrates on the previous answer of the same question type
(that needs attention per key position, which the probe summed into the four regions before saving).
"""
import gzip
import json
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common import INP, ROOT, cc4d_boot, ci, run_item, write_csv  # noqa: E402

OUT = Path(__file__).resolve().parent
BRANCH = "origin/probe-predicting-positions"
RAW = "results/cc4d_attention_predicting_positions_20261126/raw"
RUNS = ["k32_fwd_k8", "k32_fwd_kall", "k32_fwd_kall_B", "k32_rev_kall", "k32_rev_kall_B"]
README_31 = {("value", "mean"): 28.47, ("value", "slope"): 1.906, ("pred", "mean"): 25.54, ("pred", "slope"): 1.673}


def load():
    tok = {(t["run"], t["report_id"], t["field_id"]): t for t in json.load(gzip.open(INP / "vm2/vm2_attn_tokens.json.gz"))}
    rows, bad = [], []
    for run in RUNS:
        b = subprocess.run(["git", "show", f"{BRANCH}:{RAW}/{run}.jsonl.gz"], cwd=ROOT, check=True, capture_output=True).stdout
        src = run.removesuffix("_B")
        for line in gzip.decompress(b).decode().splitlines():
            r = json.loads(line)
            t = tok.get((src, r["report_id"], r["field_id"]))
            if t is None or t["index"] != r["index"] or len(t["value_positions"]) != r["answer_tokens"] \
                    or len(t["pred_positions"]) != r["predictor_tokens"]:
                bad.append((run, r["report_id"], r["field_id"]))
                continue
            x = {m: np.asarray(r[k], float)[:, 3].mean() * 100 for m, k in (("value", "attention"), ("pred", "attention_pred"))}
            n_resp = {"value": np.mean([p + 1 for p in t["value_positions"]]),
                      "pred": np.mean([p + 1 for p in t["pred_positions"]])}
            rows.append(dict(run=run, rep=r["report_id"], q=r["report_id"] + r["field_id"], idx=r["index"],
                             kall="kall" in run, share=x, n_resp=n_resp, n_ans=t["earlier_value_tokens"],
                             n_fields=t["earlier_fields"]))
    return rows, bad


def slope_parts(rows, y, units):
    """Per-recording sums of x_d*y_d and x_d^2 after demeaning within question (README 3.1 estimator)."""
    x = np.log2(np.array([r["idx"] + 1 for r in rows], float))
    _, inv = np.unique([r["q"] for r in rows], return_inverse=True)
    cnt = np.bincount(inv)
    xd = x - np.bincount(inv, x)[inv] / cnt[inv]
    yd = y - np.bincount(inv, y)[inv] / cnt[inv]
    ui = np.array([units[r["rep"]] for r in rows])
    return np.bincount(ui, xd * yd, len(units)), np.bincount(ui, xd * xd, len(units))


def main():
    rows, bad = load()
    print(f"{len(rows)} rows matched; {len(bad)} unmatched")
    if bad:
        write_csv(OUT / "unmatched_rows.csv", [dict(run=a, report_id=b, field_id=c) for a, b, c in bad])
        sys.exit(f"#12: {len(bad)} raw rows do not match the re-tokenized responses")
    kall = [r for r in rows if r["kall"]]
    assert len(kall) == 5678 and len({r["rep"] for r in kall}) == 54
    boot = cc4d_boot()
    units = boot.ui
    out, repro = [], []
    for qm in ("value", "pred"):
        measures = {
            "share": np.array([r["share"][qm] for r in kall]),
            "per_response_token": np.array([r["share"][qm] / r["n_resp"][qm] for r in kall]),
        }
        # README 3.1 point estimates
        sxy, sxx = slope_parts(kall, measures["share"], units)
        got = {"mean": measures["share"].mean(), "slope": sxy.sum() / sxx.sum()}
        for stat in ("mean", "slope"):
            want = README_31[qm, stat]
            d = 2 if stat == "mean" else 3
            repro.append(dict(query=qm, stat=stat, reproduced=round(float(got[stat]), 6), readme=want,
                              match=round(float(got[stat]), d) == want))
        subsets = {"all k=all rows": kall, "index >= 1 (has an earlier answer)": [r for r in kall if r["idx"] >= 1]}
        for sub_name, sub in subsets.items():
            ms = {"share": np.array([r["share"][qm] for r in sub]),
                  "per_response_token": np.array([r["share"][qm] / r["n_resp"][qm] for r in sub])}
            if sub_name.startswith("index"):
                ms["per_answer_token"] = np.array([r["share"][qm] / r["n_ans"] for r in sub])
            for mname, y in ms.items():
                sxy, sxx = slope_parts(sub, y, units)
                n = np.bincount([units[r["rep"]] for r in sub], minlength=len(units)).astype(float)
                sy = np.bincount([units[r["rep"]] for r in sub], y, len(units))
                idx = boot.idx
                sl, sl_d = sxy.sum() / sxx.sum(), sxy[idx].sum(1) / sxx[idx].sum(1)
                mn, mn_d = sy.sum() / n.sum(), sy[idx].sum(1) / n[idx].sum(1)
                t_s, t_m = ci(sl, sl_d), ci(mn, mn_d)
                out.append(dict(query_positions=qm, rows=sub_name, n=len(sub), recordings=len({r["rep"] for r in sub}),
                                measure=mname, mean=t_m[0], mean_ci_low=t_m[1], mean_ci_high=t_m[2],
                                slope_per_doubling=t_s[0], slope_ci_low=t_s[1], slope_ci_high=t_s[2],
                                slope_relative_to_mean_pct=100 * t_s[0] / t_m[0]))
    write_csv(OUT / "reproduction_readme31.csv", repro)
    if not all(r["match"] for r in repro):
        sys.exit(f"#12: README 3.1 not reproduced: {repro}")
    write_csv(OUT / "normalized_attention.csv", out)
    # region size along the position (for reading the normalization)
    size = defaultdict(list)
    for r in kall:
        size[int(np.log2(r["idx"] + 1))].append((r["n_resp"]["pred"], r["n_ans"], r["share"]["pred"]))
    write_csv(OUT / "region_size_by_position.csv",
              [dict(log2_index_plus1_bin=b, positions=f"{2 ** b - 1}-{2 ** (b + 1) - 2}", rows=len(v),
                    mean_response_tokens_seen=float(np.mean([a for a, _, _ in v])),
                    mean_earlier_answer_tokens=float(np.mean([c for _, c, _ in v])),
                    mean_share_pred_pct=float(np.mean([s for _, _, s in v]))) for b, v in sorted(size.items())])
    for r in repro:
        print("repro", r)
    for r in out:
        print(r["query_positions"], r["rows"][:9], r["measure"], f"mean {r['mean']:.4f}",
              f"slope {r['slope_per_doubling']:+.5f} [{r['slope_ci_low']:+.5f}, {r['slope_ci_high']:+.5f}]")


if __name__ == "__main__":
    run_item(main)
