"""Figures for docs/hd_epic_video_gain{,.zh}.md (zh: no suffix, en: _en).

Numbers come from the analyses listed in those docs.
"""

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

K = [1, 4, 8, 16, 32]
# model: (color, gain, gain_lo, gain_hi, acc_video, acc_novideo)
M = {
    "Argon": (
        "#257de0",
        [33.5, 34.0, 34.2, 29.9, 23.5],
        [30.2, 30.9, 30.7, 27.0, 20.5],
        [36.7, 37.2, 37.6, 32.9, 26.4],
        [60.0, 65.0, 66.4, 65.3, 61.3],
        [26.5, 31.0, 32.3, 35.4, 37.8],
    ),
    "Qwen3.5-122B": (
        "#f47230",
        [18.0, 18.8, 18.3, 16.6, 14.2],
        [15.2, 16.1, 15.8, 14.3, 11.8],
        [20.7, 21.3, 21.0, 19.0, 16.8],
        [40.1, 41.9, 41.8, 39.9, 38.5],
        [22.1, 23.1, 23.5, 23.3, 24.4],
    ),
    "Qwen3-VL-32B": (
        "#00b894",
        [11.3, 9.8, 8.1, 6.1, 5.5],
        [9.1, 7.6, 5.5, 3.7, 3.3],
        [13.6, 12.1, 10.7, 8.7, 7.7],
        [32.9, 33.5, 32.6, 30.0, 29.6],
        [21.6, 23.7, 24.4, 23.9, 24.1],
    ),
    "Qwen3-VL-8B": (
        "#f2a600",
        [6.0, 4.6, 4.2, 2.1, 1.5],
        [3.4, 2.6, 1.7, -0.1, -1.0],
        [8.6, 6.9, 6.9, 4.2, 3.9],
        [27.0, 27.6, 27.1, 25.3, 23.7],
        [21.0, 22.9, 22.9, 23.2, 22.1],
    ),
}
TEXT, MUTED, GRID = "#191919", "#666666", "#e6e6e6"
plt.rcParams.update(
    {
        "font.size": 10,
        "text.color": TEXT,
        "axes.labelcolor": MUTED,
        "xtick.color": MUTED,
        "ytick.color": MUTED,
        "axes.edgecolor": GRID,
        "font.family": ["Arial Unicode MS", "sans-serif"],
    }
)
x = range(len(K))


def style(ax, ylabel):
    ax.set_xticks(list(x), [f"k={k}" for k in K])
    ax.set_ylabel(ylabel)
    ax.grid(axis="y", color=GRID, lw=1)
    ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)


TEXTS = {
    "": dict(
        gain_y="影片增益(pp)",
        gain_t="影片增益 = 有影片 − 無影片,陰影為 95% CI",
        v="有影片",
        n="無影片",
        acc_y="準確率(%)",
        note="實線有影片、虛線無影片,兩線之間即影片增益;點線為 chance(20%)",
    ),
    "_en": dict(
        gain_y="Video gain (pp)",
        gain_t="Video gain = with video − without video; shaded: 95% CI",
        v="with video",
        n="no video",
        acc_y="Accuracy (%)",
        note=(
            "Solid: with video; dashed: no video; the gap is the video gain. Dotted: chance (20%)."
        ),
    ),
}

for sfx, t in TEXTS.items():
    # Figure 1: video gain, all models on one axis
    fig, a = plt.subplots(figsize=(6.5, 4.2), dpi=160)
    for name, (c, g, lo, hi, _v, _n) in M.items():
        a.fill_between(x, lo, hi, color=c, alpha=0.15, lw=0)
        a.plot(x, g, color=c, lw=2, marker="o", ms=5, mec="white", mew=1.5, label=name)
        a.annotate(
            name,
            (4, g[-1]),
            xytext=(8, 0),
            textcoords="offset points",
            va="center",
            color=TEXT,
            fontsize=9,
        )
    a.axhline(0, color=MUTED, lw=1)
    style(a, t["gain_y"])
    a.set_xlim(-0.3, 5.3)
    a.set_title(t["gain_t"], loc="left", fontsize=10)
    fig.tight_layout(rect=(0, 0.08, 1, 1))
    fig.legend(*a.get_legend_handles_labels(), frameon=False, loc="lower center", ncol=4)
    fig.savefig(f"docs/figs/hd_epic_video_gain{sfx}.png", bbox_inches="tight")

    # Figure 2: accuracy with / without video, one model per panel,
    # shared y so gaps compare across panels
    fig, axes = plt.subplots(2, 2, figsize=(9, 6.2), dpi=160, sharex=True, sharey=True)
    for ax, (name, (c, _g, _lo, _hi, v, n)) in zip(axes.flat, M.items(), strict=False):
        ax.fill_between(x, n, v, color=c, alpha=0.12, lw=0)
        ax.plot(x, v, color=c, lw=2, marker="o", ms=5, mec="white", mew=1.5)
        ax.plot(x, n, color=c, lw=2, ls=(0, (4, 3)))
        ax.axhline(20, color=MUTED, lw=1, ls=":")
        dy = 6 if v[-1] - n[-1] < 4 else 0  # pt; separate labels when the lines nearly touch
        ax.annotate(
            t["v"],
            (4, v[-1]),
            xytext=(8, dy),
            textcoords="offset points",
            va="center",
            color=TEXT,
            fontsize=9,
        )
        ax.annotate(
            t["n"],
            (4, n[-1]),
            xytext=(8, -dy),
            textcoords="offset points",
            va="center",
            color=TEXT,
            fontsize=9,
        )
        style(ax, t["acc_y"])
        ax.set_xlim(-0.3, 5.0)
        ax.set_ylim(15, 70)
        ax.set_title(name, loc="left", fontsize=10)
    for ax in axes[0]:
        ax.set_xlabel("")
    for ax in axes[:, 1]:
        ax.set_ylabel("")
    fig.text(0.01, 0.005, t["note"], color=MUTED, fontsize=9)
    fig.tight_layout(rect=(0, 0.03, 1, 1), h_pad=2)
    fig.savefig(f"docs/figs/hd_epic_accuracy_by_model{sfx}.png", bbox_inches="tight")
