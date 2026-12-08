"""#13/#14 Correct answers per call and cost per correct answer (HD-EPIC five models; CC4D Argon and Qwen3-VL-32B).

Run from the repository root (after collect_calls.py):
    python results/paper_analyses_20261207/item13_14_per_call/analyze.py
#13 HD-EPIC: correct per call = k x accuracy with video; due to video = k x (accuracy with - without video), on the
    2,336 localization targets (every call holds exactly k targets). CC4D: calls differ in length, so per call =
    correct answers / calls, over the paper's CC4D scope (performed-step and recording-level questions), orders
    pooled; due to video = (correct with - correct without video) / calls.
    Reproduction: the HD-EPIC accuracies equal results/hd_epic_video_gain_followups_20261207/accuracy_and_gain.csv
    and the CC4D accuracies results/paper_video_gain_out.txt (stop on mismatch).
#14 Gemini: dollars from per-call tokens at Google's official list prices, read on 2026-12-08 from the Gemini API
    pricing page (https://ai.google.dev/gemini-api/docs/pricing, which redirects to https://aistudio.google.com/docs/pricing;
    Standard tier, paid). The Google Cloud Vertex AI and Model Garden pricing pages returned no prices to the fetch
    (client-side rendered), so the Vertex price could not be read; these are the Gemini API list prices.
    Two caching cases: none (every prompt token at the input price) and video cache (the first call of each video pays
    its video tokens in full, every later call of that video pays them at the cached-input price; text tokens always
    full price; implicit caching, no storage fee). Video tokens per call = prompt tokens with video - prompt tokens of
    the same call without video. The observed cache hits of the original runs are shown as a third column.
    Qwen: GPU-seconds = latency x GPUs of the call (timing boundaries differ by backend; see calls_inventory.csv.gz).
CIs: HD-EPIC video bootstrap (10,000 draws, seed 20261027); CC4D recording bootstrap (2,000 draws, seed 20261124).
"""
import csv
import gzip
import sys
import warnings
from collections import defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common import (CC4D_KS, CC4D_NAMES, FOLLOWUPS, ROOT, cc4d_boot, cc4d_rows, ci, followups, hd_boot,  # noqa: E402
                    run_item, write_csv)

OUT = Path(__file__).resolve().parent
PRICE_DATE = "2026-12-08"
PRICE_URL = "https://ai.google.dev/gemini-api/docs/pricing (-> https://aistudio.google.com/docs/pricing), Standard, paid tier"
PRICES = {  # USD per 1M tokens: input, cached input, output incl. thinking
    "Argon": (4.00, 0.20, 20.00),
    "Gemini 3.5 Flash-Lite": (0.30, 0.03, 2.50),
}
NAMES = {"argon": "Argon", "q122": "Qwen3.5-122B", "q32": "Qwen3-VL-32B", "q8": "Qwen3-VL-8B",
         "flash_lite": "Gemini 3.5 Flash-Lite"}
STYLE = {"argon": ("#2a78d6", "o"), "flash_lite": ("#eb6834", "s"), "q32": ("#1baf7a", "^"), "q8": ("#eda100", "D"),
         "q122": ("#e87ba4", "v")}  # paper colors (results/paper_fig_accuracy_k.py) + the follow-ups' fifth hue


def num(x):
    return float(x) if x not in ("", None) else np.nan


def r1(boot, numer, denom):
    """Unscaled ratio estimator on the HD-EPIC video bootstrap (follow-ups Boot.ratio scales by 100)."""
    return numer.sum() / denom.sum(), numer[boot.idx].sum(1) / denom[boot.idx].sum(1)


def load_calls():
    rows = list(csv.DictReader(gzip.open(OUT / "calls_inventory.csv.gz", "rt")))
    out = defaultdict(list)
    for r in rows:
        out[r["dataset"], r["model"], r["condition"], r["k"]].append(r)
    return out


def main():
    warnings.filterwarnings("ignore", "divide by zero", RuntimeWarning)  # blanked below where it applies
    fu = followups()
    boot, (plan, options, truth, targets) = hd_boot(fu)
    calls = load_calls()
    ones = boot.per_video((key, 1) for key in targets)
    ref = {(r["model"], int(r["k"])): r for r in csv.DictReader(open(FOLLOWUPS / "accuracy_and_gain.csv"))}

    yield_rows, cost_rows, gpu_rows, repro, fig = [], [], [], [], {}
    for m in fu.MODELS:
        answers, _, _ = fu.LOADERS[m](targets)
        ks = list(fu.FL_KS) if m == "flash_lite" else fu.KS
        name = NAMES[m]
        fig[m] = []
        for k in ks:
            cv = boot.per_video((key, answers["video", k][key][1]) for key in targets)
            cn = boot.per_video((key, answers["novideo", k][key][1]) for key in targets)
            av, dv = boot.ratio(cv, ones)
            an, dn = boot.ratio(cn, ones)
            want = ref[name, k]
            ok = abs(av - float(want["video_pct"])) < 1e-3 and abs(an - float(want["novideo_pct"])) < 1e-3
            repro.append(dict(dataset="HD-EPIC", model=name, k=k, video_pct=av, novideo_pct=an, match=ok))
            per_v, per_g, per_n = ci(k * av / 100, k * dv / 100), ci(k * (av - an) / 100, k * (dv - dn) / 100), \
                ci(k * an / 100, k * dn / 100)
            fig[m].append((k, per_g))
            yield_rows.append(dict(dataset="HD-EPIC", model=name, k=k, calls=len(plan[k]),
                                   correct_per_call=per_v[0], correct_per_call_ci_low=per_v[1], correct_per_call_ci_high=per_v[2],
                                   novideo_correct_per_call=per_n[0],
                                   due_to_video_per_call=per_g[0], due_to_video_ci_low=per_g[1], due_to_video_ci_high=per_g[2]))
            # ---- cost
            V = {r["call_id"]: r for r in calls["HD-EPIC", name, "video", str(k)]}
            N = {r["call_id"]: r for r in calls["HD-EPIC", name, "novideo", str(k)]}
            assert set(V) == set(plan[k]), (name, k, "video calls differ from the plan")
            corr_v, corr_n = cv.sum(), cn.sum()
            row = dict(dataset="HD-EPIC", model=name, k=k, calls=len(V), correct_with_video=int(corr_v),
                       correct_without_video=int(corr_n), due_to_video=int(corr_v - corr_n))
            if name in PRICES:
                pin, pc, pout = PRICES[name]
                vid_tok = {}  # video tokens per call (paired with the no-video call), and per video
                for cid, r in V.items():
                    if cid in N:
                        vid_tok[cid] = num(r["prompt_tokens"]) - num(N[cid]["prompt_tokens"])
                per_video_tok = defaultdict(list)
                for cid, t in vid_tok.items():
                    per_video_tok[V[cid]["report_id"]].append(t)
                cost = {"none": np.zeros(len(boot.videos)), "video_cache": np.zeros(len(boot.videos)),
                        "observed": np.zeros(len(boot.videos))}
                first = set()
                for cid in plan[k]:  # plan order = send order of each video's calls
                    r = V[cid]
                    vi = boot.vi[r["report_id"]]
                    P, O, C = num(r["prompt_tokens"]), num(r["output_tokens"]), num(r["cached_tokens"]) or 0.0
                    vt = vid_tok.get(cid, np.median(per_video_tok.get(r["report_id"], [np.nan])))
                    cost["none"][vi] += (P * pin + O * pout) / 1e6
                    cost["observed"][vi] += ((P - C) * pin + C * pc + O * pout) / 1e6
                    rate = pin if r["report_id"] not in first else pc
                    first.add(r["report_id"])
                    cost["video_cache"][vi] += ((P - vt) * pin + vt * rate + O * pout) / 1e6
                ncost = np.zeros(len(boot.videos))
                for cid, r in N.items():
                    ncost[boot.vi[r["report_id"]]] += (num(r["prompt_tokens"]) * pin + num(r["output_tokens"]) * pout) / 1e6
                row.update(video_tokens_per_call=float(np.nanmean(list(vid_tok.values()))) if vid_tok else np.nan,
                           video_tokens_source="paired with/without-video calls" if len(vid_tok) == len(V) else
                           "median per video from the paired k values (same clip)",
                           price_in=pin, price_cached=pc, price_out=pout, price_source=PRICE_URL, price_read=PRICE_DATE,
                           novideo_cost_usd=float(ncost.sum()) if N else np.nan)
                for case in ("none", "video_cache", "observed"):
                    c = cost[case]
                    t = ci(*r1(boot, c, cv))
                    row.update({f"{case}_cost_usd": float(c.sum()), f"{case}_usd_per_correct": t[0],
                                f"{case}_usd_per_correct_ci_low": t[1], f"{case}_usd_per_correct_ci_high": t[2]})
                    if N:
                        inc = ci(*r1(boot, c - ncost, cv - cn))
                        row.update({f"{case}_incremental_usd_per_video_correct": inc[0],
                                    f"{case}_incremental_ci_low": inc[1], f"{case}_incremental_ci_high": inc[2]})
                cost_rows.append(row)
            else:
                gv = np.zeros(len(boot.videos))
                for r in V.values():
                    gv[boot.vi[r["report_id"]]] += num(r["gpu_seconds"])
                gn = np.array([num(r["gpu_seconds"]) for r in N.values()])
                t = ci(*r1(boot, gv, cv))
                row.update(gpu_seconds_video=float(gv.sum()), gpu_hours_video=float(gv.sum() / 3600),
                           gpu_s_per_correct=t[0], gpu_s_per_correct_ci_low=t[1], gpu_s_per_correct_ci_high=t[2],
                           gpu_seconds_per_call=float(gv.sum() / len(V)),
                           backends="; ".join(sorted({f"{r['backend']} x{r['gpus']}GPU" for r in V.values()})),
                           gpu_seconds_novideo=float(gn.sum()) if np.isfinite(gn).all() and len(gn) else np.nan)
                if np.isfinite(gn).all() and len(gn):
                    gnv = np.zeros(len(boot.videos))
                    for r in N.values():
                        gnv[boot.vi[r["report_id"]]] += num(r["gpu_seconds"])
                    inc = ci(*r1(boot, gv - gnv, cv - cn))
                    row.update(incremental_gpu_s_per_video_correct=inc[0], incremental_ci_low=inc[1],
                               incremental_ci_high=inc[2])
                gpu_rows.append(row)

    # ---- CC4D
    cboot = cc4d_boot()
    draft = {("argon", "8"): (61.3, 34.1), ("argon", "16"): (60.8, 37.1), ("argon", "32"): (60.2, 36.6),
             ("argon", "all"): (59.7, 36.5), ("qwen32b", "8"): (35.4, 29.5), ("qwen32b", "16"): (35.0, 30.1),
             ("qwen32b", "32"): (34.2, 31.0), ("qwen32b", "all"): (33.6, 34.6)}
    for m in ("argon", "qwen32b"):
        Rv, Rn = cc4d_rows(m, "video"), cc4d_rows(m, "novideo")
        for k in CC4D_KS:
            v = [r for r in Rv if r["k"] == k]
            n = [r for r in Rn if r["k"] == k]
            ncalls = cboot.sums((r["rep"], r["end"] == r["n"] - 1) for r in v)  # first question of each call
            assert ncalls.sum() == cboot.sums((r["rep"], r["end"] == r["n"] - 1) for r in n).sum()
            sv = cboot.sums((r["rep"], r["ok"]) for r in v if r["nd"] == 0)
            sn = cboot.sums((r["rep"], r["ok"]) for r in n if r["nd"] == 0)
            den = cboot.sums((r["rep"], 1) for r in v if r["nd"] == 0)
            av, an = cboot.ratio(sv, den)[0], cboot.ratio(sn, den)[0]
            repro.append(dict(dataset="CC4D", model=CC4D_NAMES[m], k=k, video_pct=av, novideo_pct=an,
                              match=(round(av, 1), round(an, 1)) == draft[m, k]))
            pv, pg = ci(*cboot.ratio(sv, ncalls, 1.0)), ci(*cboot.ratio(sv - sn, ncalls, 1.0))
            yield_rows.append(dict(dataset="CC4D", model=CC4D_NAMES[m], k=k, calls=int(ncalls.sum()),
                                   questions_per_call=len(v) / ncalls.sum(),
                                   scored_questions_per_call=den.sum() / ncalls.sum(),
                                   correct_per_call=pv[0], correct_per_call_ci_low=pv[1], correct_per_call_ci_high=pv[2],
                                   novideo_correct_per_call=sn.sum() / ncalls.sum(),
                                   due_to_video_per_call=pg[0], due_to_video_ci_low=pg[1], due_to_video_ci_high=pg[2]))
            if m == "qwen32b":
                g = {}
                for cond in ("video", "novideo"):
                    arr = cboot.sums((r["report_id"], num(r["gpu_seconds"])) for r in calls["CC4D", "Qwen3-VL-32B", cond, k])
                    g[cond] = arr
                t = ci(*cboot.ratio(g["video"], sv, 1.0))
                inc = ci(*cboot.ratio(g["video"] - g["novideo"], sv - sn, 1.0))
                gpu_rows.append(dict(dataset="CC4D", model="Qwen3-VL-32B", k=k, calls=int(ncalls.sum()),
                                     correct_with_video=int(sv.sum()), correct_without_video=int(sn.sum()),
                                     due_to_video=int(sv.sum() - sn.sum()), gpu_seconds_video=float(g["video"].sum()),
                                     gpu_hours_video=float(g["video"].sum() / 3600), gpu_s_per_correct=t[0],
                                     gpu_s_per_correct_ci_low=t[1], gpu_s_per_correct_ci_high=t[2],
                                     gpu_seconds_per_call=float(g["video"].sum() / ncalls.sum()),
                                     backends="vLLM server TP4 x4GPU", gpu_seconds_novideo=float(g["novideo"].sum()),
                                     incremental_gpu_s_per_video_correct=inc[0], incremental_ci_low=inc[1],
                                     incremental_ci_high=inc[2]))
            else:
                cost_rows.append(dict(dataset="CC4D", model="Argon", k=k, calls=int(ncalls.sum()),
                                      correct_with_video=int(sv.sum()), correct_without_video=int(sn.sum()),
                                      due_to_video=int(sv.sum() - sn.sum()),
                                      note="not computed: per-call tokens of the CC4D Argon runs are only on VM1, which this "
                                           "batch could not read"))
    write_csv(OUT / "reproduction.csv", repro)
    if not all(r["match"] for r in repro):
        sys.exit(f"#13: accuracies not reproduced: {[r for r in repro if not r['match']]}")
    # incremental cost per video-attributable answer is only read when the due-to-video count is clearly > 0
    lows = {(r["dataset"], r["model"], str(r["k"])): r["due_to_video_ci_low"] for r in yield_rows}
    for r in cost_rows + gpu_rows:
        if lows.get((r["dataset"], r["model"], str(r["k"])), 1) <= 0:
            for key in [x for x in r if "incremental" in x]:
                r[key] = ""
            r["incremental_note"] = "blank: the 95% CI of the correct answers due to video includes 0 or is negative"
    write_csv(OUT / "correct_per_call.csv", yield_rows)
    write_csv(OUT / "cost_gemini.csv", cost_rows)
    write_csv(OUT / "cost_qwen_gpu.csv", gpu_rows)
    plot(fig)
    for r in yield_rows:
        print(r["dataset"], r["model"], r["k"], f"{r['correct_per_call']:.2f}", f"video {r['due_to_video_per_call']:+.2f} "
              f"[{r['due_to_video_ci_low']:+.2f}, {r['due_to_video_ci_high']:+.2f}]")
    for r in cost_rows:
        if "none_usd_per_correct" in r:
            print(r["model"], r["k"], f"none ${r['none_usd_per_correct']:.4f}", f"cache ${r['video_cache_usd_per_correct']:.4f}",
                  f"inc none ${r.get('none_incremental_usd_per_video_correct', float('nan')):.4f}")
    for r in gpu_rows:
        print(r["dataset"], r["model"], r["k"], f"GPU-s/correct {r['gpu_s_per_correct']:.1f}", r["backends"])


def plot(fig):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    ink, muted, grid = "#0b0b0b", "#898781", "#e6e5e1"
    f, ax = plt.subplots(figsize=(4.6, 3.2))
    ax.axhline(0, color=muted, linewidth=0.8)
    order = ["argon", "q122", "flash_lite", "q32", "q8"]
    offs = dict(zip(order, np.linspace(-0.08, 0.08, 5)))
    for m in order:
        color, marker = STYLE[m]
        ks = np.array([k for k, _ in fig[m]], float)
        y = np.array([t for _, t in fig[m]])
        x = np.log2(ks) + offs[m]
        ax.errorbar(x, y[:, 0], yerr=[y[:, 0] - y[:, 1], y[:, 2] - y[:, 0]], color=color, marker=marker,
                    markersize=5, linewidth=1.5, capsize=2, elinewidth=1, markeredgecolor="white",
                    markeredgewidth=0.8, label=NAMES[m])
    ax.set_xticks(np.log2([1, 4, 8, 16, 32]), ["1", "4", "8", "16", "32"])
    ax.set_xlabel("Questions per call ($k$)", fontsize=8, color=ink)
    ax.set_ylabel("Correct answers per call due to video", fontsize=8, color=ink)
    ax.grid(axis="y", color=grid, linewidth=0.6)
    ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color(muted)
    ax.tick_params(colors=muted, labelcolor=ink, labelsize=7)
    ax.set_title("HD-EPIC: $k$ × (accuracy with − without video)", fontsize=9, color=ink, loc="left")
    f.legend(*ax.get_legend_handles_labels(), loc="lower center", ncol=3, frameon=False, fontsize=7)
    f.subplots_adjust(left=0.12, right=0.98, top=0.9, bottom=0.3)
    f.savefig(OUT / "due_to_video_per_call.png", dpi=200)
    f.savefig(OUT / "due_to_video_per_call.pdf")
    f.savefig(OUT / "due_to_video_per_call.svg")


if __name__ == "__main__":
    run_item(main)
