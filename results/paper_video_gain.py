"""Section 4.2: video gain against k, reference-question D, Holm p-values, and Figure 2.

Usage: python results/paper_video_gain.py HD_NOVIDEO_CSV HD_REFERENCE_CSV
  HD_NOVIDEO_CSV:   results/hd_epic_argon_novideo_batching_20261125/paired_per_field.csv
  HD_REFERENCE_CSV: results/hd_epic_argon_reference_video_control_20261112/full73/paired_predictions.csv
  (both on branch codex/hd-epic-argon-novideo-20261125)
Writes paper/figs/video_gain.pdf (HD-EPIC curves for all five models from
results/paper_yield/hd_accuracy_and_gain.csv). Question-weighted, paired, bootstrap over videos or recordings
(10,000 draws). Holm family (7 tests): change in video gain (HD-EPIC 8-1, 32-8; CC4D all-8 for
Argon and Qwen3-VL-32B) and D for the three reference experiments.
"""

import csv
import gzip
import json
import pathlib
import sys

import numpy as np

from paper_fig_accuracy_k import FIGSIZE, GRID, INK, MARGINS, MUTED, STYLE
from paper_holm_k import holm, paired

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "paper/figs/video_gain.pdf"
CC4D = {"argon": ("cc4d_k32_v1_gemini4_argon_20261109", "cc4d_k32_v1_gemini4_argon_novideo_20261111"),
        "qwen32b": ("cc4d_k32_v1_qwen3vl32b_20261110", "cc4d_k32_v1_qwen3vl32b_novideo_20261111")}


def acc(unit, correct, rng):
    """Accuracy (%) with a 95% interval: a paired() call on (correct - 0)."""
    return paired(unit, correct, rng)[:3]


def hd_novideo(path, rng):
    rows = list(csv.DictReader(open(path)))
    ks = ["1", "4", "8", "16", "32"]
    by_k = {k: {(r["report_id"], r["field_id"]): (r["video_correct"] == "True", r["correct"] == "True")
                for r in rows if r["batch_size"] == k} for k in ks}
    keys = sorted(by_k["1"])
    assert all(len(by_k[k]) == 2336 and set(by_k[k]) == set(keys) for k in ks)
    unit = np.array([q[0] for q in keys])
    curves = {}
    for k in ks:
        v = np.array([by_k[k][q][0] for q in keys], float)
        n = np.array([by_k[k][q][1] for q in keys], float)
        curves[k] = (acc(unit, v, rng), acc(unit, n, rng), paired(unit, v - n, rng)[:3])
    gain = {k: np.array([by_k[k][q][0] - by_k[k][q][1] for q in keys], float) for k in ks}
    tests = [("HD-EPIC argon gain k8-k1", *paired(unit, gain["8"] - gain["1"], rng)),
             ("HD-EPIC argon gain k32-k8", *paired(unit, gain["32"] - gain["8"], rng))]
    return curves, tests


def cc4d_novideo(rng):
    ks = ["8", "16", "32", "all"]
    curves, tests = {}, []
    for m, (vrun, nrun) in CC4D.items():
        def load(run):
            rows = json.load(gzip.open(ROOT / "results" / run / "rows.json.gz", "rt"))
            return {k: {(r[0], r[2], r[3]): r[5] for r in rows if r[1] == k and r[6] == 0} for k in ks}
        v, n = load(vrun), load(nrun)
        keys = sorted(v["8"])
        assert all(set(v[k]) == set(keys) == set(n[k]) for k in ks)
        unit = np.array([q[1] for q in keys])
        gain = {}
        for k in ks:
            a = np.array([v[k][q] for q in keys], float)
            b = np.array([n[k][q] for q in keys], float)
            gain[k] = a - b
            curves[m, k] = (acc(unit, a, rng), acc(unit, b, rng), paired(unit, a - b, rng)[:3])
        tests.append((f"CC4D {m} gain kall-k8", *paired(unit, gain["all"] - gain["8"], rng)))
    return curves, tests


def reference(hd_path, rng):
    """D per target = (video ctx7 - video single) - (novideo ctx7 - novideo single)."""
    out = []
    rows = list(csv.DictReader(open(hd_path)))
    assert len(rows) == 2336
    cells = {c: np.array([float(r[f"{c}_correct"]) for r in rows])
             for c in ("video_single", "video_context7", "novideo_single", "novideo_context7")}
    unit = np.array([r["report_id"] for r in rows])
    out.append(("HD-EPIC argon", unit, cells["video_single"], cells["video_context7"],
                cells["novideo_single"], cells["novideo_context7"]))
    info = {t["report_id"]: t["recording"]
            for t in json.load(open(ROOT / "data/cc4d_ref_v1/targets.json"))["targets"]}
    for name, prefix, model in (("CC4D argon", "fs", "argon"), ("CC4D qwen32b (no not_visible)", "fsnv", "qwen")):
        c = {}
        for v in ("video", "novideo"):
            for x in ("single", "ctx7"):
                path = ROOT / "results/cc4d_reference_v1" / f"{prefix}_{model}_{v}_{x}.jsonl.gz"
                c[v, x] = {r["report_id"]: float(r["correct"]) for r in map(json.loads, gzip.open(path, "rt"))}
        keys = sorted(c["video", "single"])
        assert all(set(c[k]) == set(keys) for k in c)
        arr = {k: np.array([c[k][i] for i in keys]) for k in c}
        out.append((name, np.array([info[i] for i in keys]), arr["video", "single"], arr["video", "ctx7"],
                    arr["novideo", "single"], arr["novideo", "ctx7"]))
    tests, table = [], []
    for name, unit, vs, vc, ns, nc in out:
        table.append((name, len(unit), 100 * vs.mean(), 100 * vc.mean(), 100 * ns.mean(), 100 * nc.mean(),
                      paired(unit, vc - vs, rng)[:3], paired(unit, nc - ns, rng)[:3]))
        tests.append((f"{name} D", *paired(unit, (vc - vs) - (nc - ns), rng)))
    return table, tests


HD_CSV = ROOT / "results/paper_yield/hd_accuracy_and_gain.csv"
HD_NAMES = {"Argon": "argon", "Qwen3.5-122B": "qwen35_122b", "Gemini 3.5 Flash-Lite": "lite",
            "Qwen3-VL-32B": "qwen32b", "Qwen3-VL-8B": "qwen8b"}
HD_X = {"1": 0, "4": 2, "8": 3, "16": 4, "32": 5}


def hd_all_models():
    """HD-EPIC, five models: {model: {k: ((video), (no video), (gain))}}, each (value, lo, hi)."""
    out = {}
    for r in csv.DictReader(open(HD_CSV)):
        t = lambda c: tuple(float(r[f"{c}_{s}"]) for s in ("pct", "ci_low", "ci_high"))  # noqa: E731
        out.setdefault(HD_NAMES[r["model"]], {})[r["k"]] = (t("video"), t("novideo"), t("gain"))
    return out


def _style(ax, ks, xs, title):
    ax.set_xticks(xs, ks)
    ax.set_xlabel("Questions per call ($k$)", fontsize=8, color=INK)
    ax.set_title(title, fontsize=9, color=INK, loc="left")
    ax.grid(axis="y", color=GRID, linewidth=0.6)
    ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color(MUTED)
    ax.tick_params(colors=MUTED, labelcolor=INK, labelsize=7)


def _series(cc):
    """(panel, model, ks, xs, rows) with rows[i] = (video, no video, gain) at ks[i]."""
    hd = hd_all_models()
    for m in ("argon", "qwen35_122b", "lite", "qwen32b", "qwen8b"):
        ks = sorted(hd[m], key=int)
        yield 0, m, ks, [HD_X[k] for k in ks], [hd[m][k] for k in ks]
    ks = ["8", "16", "32", "all"]
    for m in ("argon", "qwen32b"):
        yield 1, m, ks, [0, 1, 2, 3], [cc[m, k] for k in ks]


def figure(cc):
    """Figure 2: video gain against k."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    titles = ("HD-EPIC", "CC4D")
    ticks = ((["1", "4", "8", "16", "32"], [0, 2, 3, 4, 5]), (["8", "16", "32", "all"], [0, 1, 2, 3]))
    legend = dict(loc="upper center", ncol=3, frameon=False, fontsize=7, handlelength=1.4,
                  columnspacing=0.8, bbox_to_anchor=(0.53, 1.0))

    fig, axes = plt.subplots(1, 2, figsize=FIGSIZE, sharey=True, gridspec_kw={"wspace": 0.12})
    axes[0].set_ylim(-5, 40)
    for ax in axes:
        ax.axhline(0, color=MUTED, linewidth=0.8)
    for i, m, ks, xs, rows in _series(cc):
        name, color, marker = STYLE[m]
        y = np.array([r[2] for r in rows])
        axes[i].fill_between(xs, y[:, 1], y[:, 2], color=color, alpha=0.12, linewidth=0)
        axes[i].plot(xs, y[:, 0], color=color, marker=marker, markersize=4, linewidth=1.3,
                     markeredgecolor="white", markeredgewidth=0.6, label=name)
    for ax, title, (ks, xs) in zip(axes, titles, ticks):
        _style(ax, ks, xs, title)
    axes[0].set_ylabel("Video gain (points)", fontsize=8, color=INK)
    fig.legend(*axes[0].get_legend_handles_labels(), **legend)
    fig.subplots_adjust(**MARGINS)
    fig.savefig(OUT)
    fig.savefig(OUT.with_suffix(".png"), dpi=200)



def main(hd_nv, hd_ref):
    rng = np.random.default_rng(20261126)
    hd, t1 = hd_novideo(hd_nv, rng)
    cc, t2 = cc4d_novideo(rng)
    table, t3 = reference(hd_ref, rng)
    f = lambda x: f"{x[0]:5.1f} [{x[1]:5.1f}, {x[2]:5.1f}]"  # noqa: E731
    print("Accuracy with video | without video | video gain (pt)")
    for k, (v, n, g) in hd.items():
        print(f"HD-EPIC argon k={k:4} {f(v)} | {f(n)} | {f(g)}")
    for (m, k), (v, n, g) in cc.items():
        print(f"CC4D {m:8} k={k:4} {f(v)} | {f(n)} | {f(g)}")
    print("\nReference questions: accuracy (%) video single -> ctx7 | no video single -> ctx7; context gains")
    for name, n, vs, vc, ns, nc, gv, gn in table:
        print(f"{name:30} n={n}  {vs:.1f} -> {vc:.1f} | {ns:.1f} -> {nc:.1f}   gain video {f(gv)}  no video {f(gn)}")
    tests = t1 + t2 + t3
    adj = holm([t[4] for t in tests])
    print(f"\n{'comparison':38} {'diff':>6} {'95% CI':>16} {'p':>7} {'p_holm':>7}")
    for (name, d, lo, hi, p), a in zip(tests, adj):
        print(f"{name:38} {d:+6.1f} [{lo:+5.1f}, {hi:+5.1f}] {p:7.4f} {a:7.4f}")
    figure(cc)


if __name__ == "__main__":
    main(*sys.argv[1:3])
