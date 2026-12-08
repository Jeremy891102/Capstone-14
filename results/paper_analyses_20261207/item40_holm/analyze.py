"""#40 Holm correction for the comparisons added to Sections 4.1 and 4.2.

Run from the repository root (needs matplotlib, imported by the original scripts):
    python results/paper_analyses_20261207/item40_holm/analyze.py
1. Re-run the draft's two pre-specified families exactly (same code, seed 20261126, 10,000 draws, same call order):
   Section 4.1 = results/paper_holm_k.py (6 tests), Section 4.2 = results/paper_video_gain.py (7 tests); stop if any
   p or Holm p differs from results/paper_holm_k_out.txt / paper_video_gain_out.txt (4 decimals).
   paper_video_gain.py maps CC4D reference targets to recordings through data/cc4d_ref_v1/targets.json, which is not in
   this checkout; the recording is the report_id prefix before "__" (cc4d-1_32__step01_correct -> cc4d-1_32), and
   the exact reproduction below confirms the grouping.
2. New tests (HD-EPIC, video bootstrap of this batch: 10,000 draws, seed 20261027, the follow-ups' index matrix):
   Section 4.1: Qwen3.5-122B accuracy with video, k=32 - k=8;
   Section 4.2: change in video gain, k=32 - k=8, for Qwen3.5-122B, Flash-Lite, Qwen3-VL-32B, Qwen3-VL-8B.
   p = 2 * min(P(d <= 0), P(d >= 0)) over the bootstrap draws (the draft's definition).
3. Holm two ways, both reported, neither chosen: (a) the 5 new tests as their own family; (b) each new test merged
   into its section's original family (4.1: 6 + 1 = 7; 4.2: 7 + 4 = 11), listing every member before and after.
"""
import contextlib
import csv
import io
import json
import re
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common import ROOT, boot_p, followups, hd_boot, holm, run_item, write_csv  # noqa: E402

OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "results"))


def git_tmp(rev, path, name):
    import subprocess
    dest = OUT / ".tmp" / name
    dest.parent.mkdir(exist_ok=True)
    dest.write_bytes(subprocess.run(["git", "show", f"{rev}:{path}"], cwd=ROOT, check=True, capture_output=True).stdout)
    return dest


def parse_out(path):
    rows = {}
    for line in open(path):
        m = re.match(r"^(.+?)\s+([+-]\d+\.\d)\s+\[\s*([+-]?\d+\.\d),\s*([+-]?\d+\.\d)\]\s+(\d\.\d{4})\s+(\d\.\d{4})$", line.rstrip())
        if m:
            rows[m.group(1).strip()] = (float(m.group(5)), float(m.group(6)))
    return rows


def family_41(per_field):
    import paper_holm_k as H
    rng = np.random.default_rng(20261126)
    tests = []
    rows = list(csv.DictReader(open(per_field)))
    for m in ("argon", "lite", "qwen32b", "qwen8b"):
        c = {k: {(r["report_id"], r["field_id"]): r["correct"] == "True"
                 for r in rows if r["model"] == m and r["batch_size"] == k} for k in ("8", "32")}
        keys = sorted(c["32"])
        diff = np.array([c["32"][q] - c["8"][q] for q in keys], float)
        tests.append((f"HD-EPIC {m} k32-k8", *H.paired(np.array([q[0] for q in keys]), diff, rng)))
    import gzip
    for m, run in H.CC4D_RUNS.items():
        data = json.load(gzip.open(ROOT / "results" / run / "rows.json.gz", "rt"))
        c = {k: {(r[0], r[2], r[3]): r[5] for r in data if r[1] == k and r[6] == 0} for k in ("8", "all")}
        keys = sorted(c["all"])
        diff = np.array([c["all"][q] - c["8"][q] for q in keys], float)
        tests.append((f"CC4D {m} kall-k8", *H.paired(np.array([q[1] for q in keys]), diff, rng)))
    return tests


def family_42(hd_nv, hd_ref):
    import gzip
    import paper_video_gain as V
    from paper_holm_k import paired
    rng = np.random.default_rng(20261126)
    with contextlib.redirect_stdout(io.StringIO()):
        _, t1 = V.hd_novideo(hd_nv, rng)
        _, t2 = V.cc4d_novideo(rng)
    # V.reference() with the recording taken from the report_id (targets.json is not in this checkout)
    out = []
    rows = list(csv.DictReader(open(hd_ref)))
    cells = {c: np.array([float(r[f"{c}_correct"]) for r in rows])
             for c in ("video_single", "video_context7", "novideo_single", "novideo_context7")}
    out.append(("HD-EPIC argon", np.array([r["report_id"] for r in rows]), cells["video_single"],
                cells["video_context7"], cells["novideo_single"], cells["novideo_context7"]))
    for name, prefix, model in (("CC4D argon", "fs", "argon"), ("CC4D qwen32b (no not_visible)", "fsnv", "qwen")):
        c = {}
        for v in ("video", "novideo"):
            for x in ("single", "ctx7"):
                path = ROOT / "results/cc4d_reference_v1" / f"{prefix}_{model}_{v}_{x}.jsonl.gz"
                c[v, x] = {r["report_id"]: float(r["correct"]) for r in map(json.loads, gzip.open(path, "rt"))}
        keys = sorted(c["video", "single"])
        arr = {k: np.array([c[k][i] for i in keys]) for k in c}
        out.append((name, np.array([i.split("__")[0] for i in keys]), arr["video", "single"], arr["video", "ctx7"],
                    arr["novideo", "single"], arr["novideo", "ctx7"]))
    t3 = []
    for name, unit, vs, vc, ns, nc in out:
        paired(unit, vc - vs, rng)  # the original consumes these two draws for the table
        paired(unit, nc - ns, rng)
        t3.append((f"{name} D", *paired(unit, (vc - vs) - (nc - ns), rng)))
    return t1 + t2 + t3


def new_tests():
    fu = followups()
    boot, (plan, options, truth, targets) = hd_boot(fu)
    ones = boot.per_video((key, 1) for key in targets)
    res = {}
    for m, k_list in (("q122", (8, 32)), ("flash_lite", (8, 32)), ("q32", (8, 32)), ("q8", (8, 32))):
        answers, _, _ = fu.LOADERS[m](targets)
        for k in k_list:
            for cond in ("video", "novideo"):
                res[m, cond, k] = boot.ratio(boot.per_video((key, answers[cond, k][key][1]) for key in targets), ones)
    tests = []
    p8, d8 = res["q122", "video", 8]
    p32, d32 = res["q122", "video", 32]
    tests.append(("4.1", "HD-EPIC q122 k32-k8 (accuracy with video)", p32 - p8, d32 - d8))
    names = {"q122": "q122", "flash_lite": "lite", "q32": "qwen32b", "q8": "qwen8b"}
    for m in ("q122", "flash_lite", "q32", "q8"):
        g8 = res[m, "video", 8][0] - res[m, "novideo", 8][0], res[m, "video", 8][1] - res[m, "novideo", 8][1]
        g32 = res[m, "video", 32][0] - res[m, "novideo", 32][0], res[m, "video", 32][1] - res[m, "novideo", 32][1]
        tests.append(("4.2", f"HD-EPIC {names[m]} gain k32-k8", g32[0] - g8[0], g32[1] - g8[1]))
    return [(sec, name, float(d), float(np.quantile(dr, .025)), float(np.quantile(dr, .975)), boot_p(dr), dr)
            for sec, name, d, dr in tests]


def main():
    per_field = git_tmp("origin/docs/hd-epic-four-model-baseline-20261110",
                        "results/hd_epic_q40_v1_four_model_baseline_20261110/per_field.csv", "per_field.csv")
    hd_nv = git_tmp("bcba0e8b", "results/hd_epic_argon_novideo_batching_20261125/paired_per_field.csv", "nv.csv")
    hd_ref = git_tmp("bcba0e8b", "results/hd_epic_argon_reference_video_control_20261112/full73/paired_predictions.csv",
                     "ref.csv")
    fams = {"4.1": family_41(per_field), "4.2": family_42(hd_nv, hd_ref)}
    drafts = {"4.1": parse_out(ROOT / "results/paper_holm_k_out.txt"),
              "4.2": parse_out(ROOT / "results/paper_video_gain_out.txt")}
    repro, bad = [], []
    for sec, tests in fams.items():
        adj = holm([t[4] for t in tests])
        for t, a in zip(tests, adj):
            want = drafts[sec][t[0]]
            ok = (round(t[4], 4), round(a, 4)) == want
            repro.append(dict(section=sec, comparison=t[0], diff_pp=t[1], ci_low=t[2], ci_high=t[3], p=t[4],
                              p_holm=a, draft_p=want[0], draft_p_holm=want[1], match=ok))
            bad += [] if ok else [t[0]]
    write_csv(OUT / "reproduction_original_families.csv", repro)
    for p in (OUT / ".tmp").glob("*"):
        p.unlink()
    (OUT / ".tmp").rmdir()
    if bad:
        sys.exit(f"#40: original families not reproduced: {bad}")
    new = new_tests()
    # (a) the new tests as one family
    a_adj = holm([t[5] for t in new])
    rows_a = [dict(family="(a) new tests only (5)", section=t[0], comparison=t[1], diff_pp=t[2], ci_low=t[3],
                   ci_high=t[4], p=t[5], p_holm=a) for t, a in zip(new, a_adj)]
    # (b) merged into each section's original family
    rows_b = []
    for sec in ("4.1", "4.2"):
        orig = [r for r in repro if r["section"] == sec]
        add = [t for t in new if t[0] == sec]
        ps = [r["p"] for r in orig] + [t[5] for t in add]
        adj = holm(ps)
        for r, a in zip(orig, adj):
            rows_b.append(dict(family=f"(b) Section {sec} merged ({len(ps)})", section=sec, comparison=r["comparison"],
                               member="original", diff_pp=r["diff_pp"], ci_low=r["ci_low"], ci_high=r["ci_high"],
                               p=r["p"], p_holm_draft=r["p_holm"], p_holm_merged=a,
                               p_holm_changed=round(a, 4) != round(r["p_holm"], 4),
                               significant_draft=r["p_holm"] < 0.05, significant_merged=a < 0.05))
        for t, a in zip(add, adj[len(orig):]):
            rows_b.append(dict(family=f"(b) Section {sec} merged ({len(ps)})", section=sec, comparison=t[1],
                               member="new", diff_pp=t[2], ci_low=t[3], ci_high=t[4], p=t[5], p_holm_draft="",
                               p_holm_merged=a, p_holm_changed="", significant_draft="", significant_merged=a < 0.05))
    write_csv(OUT / "holm_a_new_family.csv", rows_a)
    write_csv(OUT / "holm_b_merged_families.csv", rows_b)
    for r in rows_a + rows_b:
        print({k: (round(v, 4) if isinstance(v, float) else v) for k, v in r.items()})


if __name__ == "__main__":
    run_item(main)
