"""Shared helpers for the paper TODO batch (offline; no model calls, no GPU).

Bootstrap: HD-EPIC resamples the 73 videos (10,000 draws, seed 20261027; the index matrix of
results/hd_epic_video_gain_followups_20261207); CC4D resamples the 64 recordings (2,000 draws, seed 20261124).
One index matrix per dataset, shared by every model, condition, k and paired difference.
Rates are ratio estimators over the resampled units; CIs are percentile 95% (np.quantile).
"""
import csv
import gzip
import importlib.util
import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
INP = OUT / "inputs"
FOLLOWUPS = ROOT / "results/hd_epic_video_gain_followups_20261207"
CC4D_SEED, CC4D_DRAWS = 20261124, 2_000
CC4D_KS = ["8", "16", "32", "all"]
CC4D_RUNS = {("argon", "video"): "cc4d_k32_v1_gemini4_argon_20261109",
             ("argon", "novideo"): "cc4d_k32_v1_gemini4_argon_novideo_20261111",
             ("qwen32b", "video"): "cc4d_k32_v1_qwen3vl32b_20261110",
             ("qwen32b", "novideo"): "cc4d_k32_v1_qwen3vl32b_novideo_20261111"}
CC4D_NAMES = {"argon": "Argon", "qwen32b": "Qwen3-VL-32B"}
# rows.json.gz columns (results/cc4d_k32_rows.py): order, k, recording, field, answer type, correct, not-done step,
# answered not_visible, questions after it in the call, call length, error_types has no mistake (1/0, -1 = n/a)
ROW_COLS = ["o", "k", "rep", "f", "a", "ok", "nd", "nv", "end", "n", "nm"]


def followups():
    """The HD-EPIC follow-ups module (loaders, Boot, reference plan); imported, not copied."""
    spec = importlib.util.spec_from_file_location("followups", FOLLOWUPS / "analyze.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def ci(point, draws):
    lo, hi = np.quantile(draws, [0.025, 0.975])
    return float(point), float(lo), float(hi)


def fmt(t, signed=False, d=1):
    p, lo, hi = t
    s = "+" if signed else ""
    return f"{p:{s}.{d}f} [{lo:{s}.{d}f}, {hi:{s}.{d}f}]"


def boot_p(draws):
    """Two-sided bootstrap p, as in results/paper_holm_k.py: 2 * min(P(d <= 0), P(d >= 0)), capped at 1."""
    return float(min(1.0, 2 * min((draws <= 0).mean(), (draws >= 0).mean())))


def holm(ps):
    order = sorted(range(len(ps)), key=lambda i: ps[i])
    adj, running = [0.0] * len(ps), 0.0
    for rank, i in enumerate(order):
        running = max(running, min(1.0, (len(ps) - rank) * ps[i]))
        adj[i] = running
    return adj


def write_csv(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    fields = list(dict.fromkeys(k for r in rows for k in r))
    with open(path, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fields, lineterminator="\n")
        w.writeheader()
        for r in rows:
            w.writerow({k: (round(v, 4) if isinstance(v, float) else v) for k, v in r.items()})


# ----------------------------------------------------------------------------- CC4D
def cc4d_rows(model, cond):
    rows = json.load(gzip.open(ROOT / "results" / CC4D_RUNS[model, cond] / "rows.json.gz", "rt"))
    return [dict(zip(ROW_COLS, r)) for r in rows]


def cc4d_truth():
    """Ground truth per (recording, field); identical in the forward and reversed benchmarks (checked on VM2 targets)."""
    out = {}
    for line in open(INP / "local/cc4d_k32_v1_fwd/ground_truth.jsonl"):
        g = json.loads(line)
        out[g["report_id"], g["field_id"]] = g["target"]
    return out


def cc4d_qwen_raw():
    """Raw Qwen3-VL-32B CC4D field scores and call records, extracted read-only from VM2."""
    return json.load(gzip.open(INP / "vm2/vm2_cc4d_qwen32.json.gz"))["runs"]


class CC4DBoot:
    def __init__(self, recordings):
        self.units = sorted(recordings)
        self.ui = {u: i for i, u in enumerate(self.units)}
        self.idx = np.random.default_rng(CC4D_SEED).integers(0, len(self.units), (CC4D_DRAWS, len(self.units)))

    def sums(self, pairs):
        """pairs: iterable of (recording, value) -> per-recording sums."""
        out = np.zeros(len(self.units))
        for u, v in pairs:
            out[self.ui[u]] += v
        return out

    def ratio(self, num, den, scale=100.0):
        return num.sum() / den.sum() * scale, num[self.idx].sum(1) / den[self.idx].sum(1) * scale


def cc4d_boot():
    recs = {r["rep"] for r in cc4d_rows("argon", "video")}
    assert len(recs) == 64
    return CC4DBoot(recs)


def hd_boot(fu):
    plan, options, truth, targets = fu.load_reference()
    videos = sorted({rid for rid, _ in targets})
    return fu.Boot(videos), (plan, options, truth, targets)


def hd_data(fu, targets):
    data = {}
    for m in fu.MODELS:
        answers, calls, _ = fu.LOADERS[m](targets)
        data[m] = (answers, calls, list(fu.FL_KS) if m == "flash_lite" else fu.KS)
    return data


def jsonl_gz(path):
    with gzip.open(path, "rt") as fh:
        return [json.loads(s) for s in fh if s.strip()]


def run_item(main):
    """Each item runs on its own; a failure (or a reproduction mismatch) stops only that item."""
    try:
        main()
    except SystemExit as e:
        print(f"STOPPED: {e}", file=sys.stderr)
        raise
