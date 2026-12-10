"""Paper Figure 1: accuracy against questions per call (k), HD-EPIC (left) and CC4D (right).

Usage: python results/paper_fig_accuracy_k.py BASELINE_CSV QWEN122B_CSV
BASELINE_CSV is results/hd_epic_q40_v1_four_model_baseline_20261110/per_field.csv on branch
docs/hd-epic-four-model-baseline-20261110; QWEN122B_CSV is
experiments/qwen35_122b_hdepic_ksweep_20261130/per_field.csv on branch
codex/qwen35-122b-hdepic-ksweep (with-video rows only are used). Writes paper/figs/accuracy_k.pdf.
95% intervals: bootstrap over videos (HD-EPIC) or recordings (CC4D), 10,000 draws, percentile.
"""

import csv
import gzip
import json
import pathlib
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "paper/figs/accuracy_k.pdf"
DRAWS = 10000
# Fixed per model across panels; validated with the dataviz palette checker (light surface).
STYLE = {
    "argon": ("Argon", "#2a78d6", "o"),
    "qwen35_122b": ("Qwen3.5-122B", "#8a4fd0", "v"),
    "lite": ("Flash-Lite", "#eb6834", "s"),
    "qwen32b": ("Qwen3-VL-32B", "#1baf7a", "^"),
    "qwen8b": ("Qwen3-VL-8B", "#eda100", "D"),
}
CC4D_RUNS = {
    "argon": "cc4d_k32_v1_gemini4_argon_20261109",
    "qwen32b": "cc4d_k32_v1_qwen3vl32b_20261110",
}
INK, MUTED, GRID = "#0b0b0b", "#898781", "#e6e5e1"
# Shared by both paper figures so their panels line up.
FIGSIZE, MARGINS = (3.25, 2.05), dict(left=0.13, right=0.98, bottom=0.2, top=0.72)
# Best constant answer: HD-EPIC correct options are spread evenly over A-E (chance 20%);
# CC4D is the mean per-question baseline over ordinary questions (results/cc4d_k32_reg_out.txt).
BASELINE = {"HD-EPIC": 20.0, "CC4D": 41.0}


def boot(unit, correct, rng):
    """Accuracy (%) and 95% interval, resampling units (videos or recordings)."""
    units, idx = np.unique(unit, return_inverse=True)
    s = np.bincount(idx, correct, len(units))
    n = np.bincount(idx, minlength=len(units))
    d = rng.integers(0, len(units), (DRAWS, len(units)))
    b = s[d].sum(1) / n[d].sum(1)
    return 100 * s.sum() / n.sum(), *(100 * np.percentile(b, [2.5, 97.5]))


def hd_epic(paths, rng):
    rows = [r for p in paths for r in csv.DictReader(open(p))
            if r.get("condition", "video") == "video"]
    cohort = {(r["report_id"], r["field_id"]) for r in rows if r["batch_size"] == "4"}
    out = {}
    for m in STYLE:
        for k in ("1", "4", "8", "16", "32"):
            sel = [r for r in rows if r["model"] == m and r["batch_size"] == k
                   and (r["report_id"], r["field_id"]) in cohort]
            assert len(sel) == 2336, (m, k, len(sel))
            out[m, k] = boot(np.array([r["report_id"] for r in sel]),
                             np.array([r["correct"] == "True" for r in sel], float), rng)
    return out


def cc4d(rng):
    out = {}
    for m, run in CC4D_RUNS.items():
        rows = json.load(gzip.open(ROOT / "results" / run / "rows.json.gz", "rt"))
        for k in ("8", "16", "32", "all"):
            sel = [r for r in rows if r[1] == k and r[6] == 0]  # both orders, ordinary questions
            out[m, k] = boot(np.array([r[2] for r in sel]), np.array([r[5] for r in sel], float), rng)
    return out


def panel(ax, data, models, ks, xs, title):
    ax.axhline(BASELINE[title], color=MUTED, linewidth=0.8, linestyle="--")
    if title == "CC4D":  # empty space above the line; Qwen3-VL-32B sits just below it
        ax.text(xs[-1], BASELINE[title] + 0.8, "best constant answer", fontsize=6, color=MUTED,
                ha="right", va="bottom")
    else:
        ax.text(xs[0], BASELINE[title] - 0.8, "chance", fontsize=6, color=MUTED, ha="left", va="top")
    for m in models:
        name, color, marker = STYLE[m]
        y = np.array([data[m, k] for k in ks])
        ax.fill_between(xs, y[:, 1], y[:, 2], color=color, alpha=0.15, linewidth=0)
        ax.plot(xs, y[:, 0], color=color, marker=marker, markersize=5, linewidth=1.5,
                markeredgecolor="white", markeredgewidth=0.8, label=name)
    ax.set_xticks(xs, [k if k != "all" else "all" for k in ks])
    ax.set_xlabel("Questions per call ($k$)", fontsize=8, color=INK)
    ax.set_title(title, fontsize=9, color=INK, loc="left")
    ax.grid(axis="y", color=GRID, linewidth=0.6)
    ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color(MUTED)
    ax.tick_params(colors=MUTED, labelcolor=INK, labelsize=7)


def main(paths):
    rng = np.random.default_rng(20261126)
    hd, cc = hd_epic(paths, rng), cc4d(rng)
    fig, (a, b) = plt.subplots(1, 2, figsize=FIGSIZE, sharey=True,
                               gridspec_kw={"wspace": 0.12})
    a.set_ylim(15, 72)  # shared scale so levels compare across datasets
    panel(a, hd, ["argon", "qwen35_122b", "lite", "qwen32b", "qwen8b"], ["1", "4", "8", "16", "32"],
          [0, 2, 3, 4, 5], "HD-EPIC")
    panel(b, cc, ["argon", "qwen32b"], ["8", "16", "32", "all"], [0, 1, 2, 3],
          "CC4D")
    a.set_ylabel("Accuracy (%)", fontsize=8, color=INK)
    fig.legend(*a.get_legend_handles_labels(), loc="upper center", ncol=3, frameon=False,
               fontsize=7, handlelength=1.6, columnspacing=1.0, bbox_to_anchor=(0.55, 1.0))
    fig.subplots_adjust(**MARGINS)
    OUT.parent.mkdir(exist_ok=True)
    fig.savefig(OUT)
    fig.savefig(OUT.with_suffix(".png"), dpi=200)
    for name, d in (("HD-EPIC", hd), ("CC4D", cc)):
        for (m, k), (p, lo, hi) in d.items():
            print(f"{name:8} {m:8} k={k:4} {p:5.1f} [{lo:5.1f}, {hi:5.1f}]")


if __name__ == "__main__":
    main(sys.argv[1:])
