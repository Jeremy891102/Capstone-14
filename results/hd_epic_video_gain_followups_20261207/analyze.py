"""HD-EPIC video-gain follow-ups (offline; no model calls). Run from the repository root:

    <python with numpy+matplotlib> results/hd_epic_video_gain_followups_20261207/analyze.py

Sources are read from pushed commits with `git show` (Argon, Qwen3.5-122B, Flash-Lite no-video), from this branch
(Flash-Lite with video, docs/hd_epic_video_gain.md), and from inputs/ (copies of VM2 and local-only files, see
inputs/SOURCES.md). Steps:
  0. reproduce docs/hd_epic_video_gain.md (accuracy and video gain per model and k); stop on any mismatch
  1. Flash-Lite video gain at the k values that align with the Argon call plan
  2. rescue rate / fixed-set rescue rate / video-hurts rate
  3. text clues from the other questions in a call (decoy options, elimination test, decoy picks)
  4. rerun cost estimate for Argon k=8 and k=32 (estimate only)
Statistics: 73 videos, 10,000 bootstrap draws, seed 20261027, percentile 95% CIs; one index matrix for every model,
condition and k; rates are ratio estimators over the resampled videos; differences use the same draws.
"""
import csv
import gzip
import io
import json
import re
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
INP = OUT / "inputs"
ARGON, Q122, FL_NV = "bcba0e8b", "19a3b4a7", "330e29e6"  # pushed source commits
A_DIR = "results/hd_epic_argon_novideo_batching_20261125"
Q_DIR = "experiments/qwen35_122b_hdepic_ksweep_20261130"
FL_DIR = ROOT / "results/hd_epic_q40_v1_gemini35_flash_lite_20261020/data"
KS = [1, 4, 8, 16, 32]
FL_KS = {1: "E1", 8: "E3", 32: "E5"}  # Flash-Lite experiments that exist without video
MODELS = ["argon", "q122", "q32", "q8", "flash_lite"]
NAMES = {"argon": "Argon", "q122": "Qwen3.5-122B", "q32": "Qwen3-VL-32B", "q8": "Qwen3-VL-8B",
         "flash_lite": "Gemini 3.5 Flash-Lite"}
SEED, DRAWS = 20261027, 10_000
LETTERS = "ABCDE"


def git_bytes(commit, path):
    return subprocess.run(["git", "show", f"{commit}:{path}"], cwd=ROOT, capture_output=True, check=True).stdout


def git_csv(commit, path):
    data = git_bytes(commit, path)
    if path.endswith(".gz"):
        data = gzip.decompress(data)
    return list(csv.DictReader(io.StringIO(data.decode())))


def git_jsonl(commit, path):
    data = git_bytes(commit, path)
    if path.endswith(".gz"):
        data = gzip.decompress(data)
    return [json.loads(s) for s in data.decode().splitlines() if s.strip()]


def jsonl_gz(path):
    with gzip.open(path, "rt") as fh:
        return [json.loads(s) for s in fh if s.strip()]


def boolean(v):
    assert v in ("True", "False", True, False), v
    return v in ("True", True)


# ----------------------------------------------------------------------------- reference call plan and options
QBLOCK = re.compile(r"Q\d+\. \[field_id: (\S+)\]\nQuestion: [^\n]*\n(?:[^\n]*\n)*?Options:\n((?:[A-E]\. [^\n]*\n?)+)")
OPTION = re.compile(r"([A-E])\. this clip from (\d+):(\d\d):(\d\d)\.(\d{3}) to (\d+):(\d\d):(\d\d)\.(\d{3})$")


def parse_options(text):
    """field_id -> {letter: (start_ms, end_ms)}; raises if any option is not a clip time range."""
    out = {}
    for fid, block in QBLOCK.findall(text):
        opts = {}
        for line in block.strip().split("\n"):
            m = OPTION.fullmatch(line.strip())
            if not m:
                raise ValueError(f"unparsed option for {fid}: {line!r}")
            g = [int(x) for x in m.groups()[1:]]
            opts[m[1]] = ((g[0] * 3600 + g[1] * 60 + g[2]) * 1000 + g[3], (g[4] * 3600 + g[5] * 60 + g[6]) * 1000 + g[7])
        assert sorted(opts) == list(LETTERS), fid
        out[fid] = opts
    return out


def load_reference():
    plan, options = {}, {}
    for k in KS:
        plan[k], options[k] = {}, {}
        for r in git_jsonl(ARGON, f"{A_DIR}/inputs/k{k}.jsonl"):
            text = "".join(p.get("text", "") for p in r["body"]["contents"][0]["parts"])
            opts = parse_options(text)
            assert list(opts) == r["field_ids"], r["call_id"]
            plan[k][r["call_id"]] = (r["report_id"], tuple(r["field_ids"]))
            for fid, o in opts.items():
                options[k][r["report_id"], fid] = o
    targets = {(rid, f) for rid, fs in plan[8].values() for f in fs}
    assert len(targets) == 2336
    for k in KS:
        assert {(rid, f) for rid, fs in plan[k].values() for f in fs} == targets and len(options[k]) == 2336
    truth = {(r["report_id"], r["field_id"]): r["target"] for r in git_jsonl(ARGON, f"{A_DIR}/inputs/evaluation_only.jsonl")}
    truth = {key: truth[key] for key in targets}
    return plan, options, truth, targets


# ----------------------------------------------------------------------------- per-model loaders
# Each returns answers[(cond, k)][(rid, fid)] = (prediction or None, correct) and
# calls[(cond, k)][call_id] = (rid, ordered field_ids restricted to the targets), plus provenance notes.
def load_argon(targets):
    answers, calls = defaultdict(dict), defaultdict(dict)
    for r in git_csv(ARGON, f"{A_DIR}/paired_per_field.csv"):
        k, key = int(r["batch_size"]), (r["report_id"], r["field_id"])
        answers["novideo", k][key] = (r["prediction"] or None, boolean(r["correct"]))
        answers["video", k][key] = (r["video_prediction"] or None, boolean(r["video_correct"]))
    for k in KS:
        for r in git_jsonl(ARGON, f"{A_DIR}/inputs/k{k}.jsonl"):
            for cond in ("video", "novideo"):  # both conditions use this frozen plan (checked in the source README)
                calls[cond, k][r["call_id"]] = (r["report_id"], tuple(r["field_ids"]))
    return answers, calls, "per-call order: Argon frozen inputs (both conditions use the baseline plan)"


def load_q122(targets):
    answers, by_call = defaultdict(dict), defaultdict(lambda: defaultdict(list))
    for r in git_csv(Q122, f"{Q_DIR}/per_field.csv"):
        cond = {"video": "video", "novideo": "novideo"}[r["condition"]]
        k, key = int(r["batch_size"]), (r["report_id"], r["field_id"])
        answers[cond, k][key] = (r["prediction"] or None, boolean(r["correct"]))
        by_call[cond, k][r["call_id"]].append((int(r["position"]), r["report_id"], r["field_id"]))
    calls = {ck: {cid: (rows[0][1], tuple(f for _, _, f in sorted(rows))) for cid, rows in d.items()}
             for ck, d in by_call.items()}
    return answers, calls, "per-call order: position column of the 122B per_field.csv"


def qwen_calls_and_answers(records, get_rid, get_fields, get_k, targets):
    answers, calls = defaultdict(dict), defaultdict(dict)
    for c in records:
        k, rid = get_k(c), get_rid(c)
        fields = get_fields(c)
        sc = c["scoring"] if isinstance(c["scoring"], dict) else json.loads(c["scoring"])
        scored = {f["field_id"]: f for f in sc["fields"]}
        kept = tuple(f for f in fields if (rid, f) in targets)
        if not kept:
            continue
        calls[k][c["call_id"] if "call_id" in c else c["source_request"]["call_id"]] = (rid, kept)
        for f in kept:
            s = scored.get(f)
            answers[k][rid, f] = ((s or {}).get("prediction"), bool(s and s["correct"]))
    return answers, calls


def load_q32(targets):
    answers, calls = defaultdict(dict), defaultdict(dict)
    nv = jsonl_gz(INP / "vm2/qwen_novideo_hdepic_20261201/out_32b/calls.jsonl.gz")
    a, c = qwen_calls_and_answers(nv, lambda c: c["report_id"], lambda c: c["field_ids"], lambda c: c["batch_size"], targets)
    for k in a:
        answers["novideo", k], calls["novideo", k] = a[k], c[k]
    by_call = defaultdict(lambda: defaultdict(list))
    with open(INP / "vm2/qwen32b_accelerated_baseline_20261109/per_field.csv", newline="") as fh:
        for r in csv.DictReader(fh):
            k, key = int(r["batch_size"]), (r["report_id"], r["field_id"])
            if key not in targets:
                continue
            answers["video", k][key] = (r["prediction"] or None, boolean(r["correct"]))
            by_call[k][r["call_id"]].append((r["report_id"], r["field_id"]))
    for k, d in by_call.items():  # row order within a call is the export order; set equality is also checked
        calls["video", k] = {cid: (rows[0][0], tuple(f for _, f in rows)) for cid, rows in d.items()}
    return answers, calls, ("per-call order: no video = frozen prompts in calls.jsonl.gz; with video = row order of "
                            "per_field.csv (the no-video run reused these same frozen requests)")


def load_q8(targets):
    answers, calls = defaultdict(dict), defaultdict(dict)
    nv = jsonl_gz(INP / "vm2/qwen_novideo_hdepic_20261201/out_8b/calls.jsonl.gz")
    a, c = qwen_calls_and_answers(nv, lambda c: c["report_id"], lambda c: c["field_ids"], lambda c: c["batch_size"], targets)
    for k in a:
        answers["novideo", k], calls["novideo", k] = a[k], c[k]
    wv = jsonl_gz(INP / "vm2/qwen8b_baseline_verified_20261105/calls.jsonl.gz")
    for c in wv:
        if isinstance(c["source_request"], str):
            c["source_request"] = json.loads(c["source_request"])
    a, c = qwen_calls_and_answers(wv, lambda c: c["source_request"]["report_id"],
                                  lambda c: c["source_request"]["field_ids"], lambda c: c["batch_size"], targets)
    for k in a:
        answers["video", k], calls["video", k] = a[k], c[k]
    return answers, calls, "per-call order: frozen source_request.field_ids (with video) and prompts (no video)"


def load_flash_lite(targets):
    answers, calls = defaultdict(dict), defaultdict(dict)
    exp_k = {e: k for k, e in FL_KS.items()}
    with open(FL_DIR / "per_field.csv", newline="") as fh:
        for r in csv.DictReader(fh):
            key = (r["report_id"], r["field_id"])
            if r["experiment"] in exp_k and key in targets:
                answers["video", exp_k[r["experiment"]]][key] = (r["predicted"] or None, boolean(r["correct"]))
    for e, k in exp_k.items():
        for r in jsonl_gz(FL_DIR / f"frozen_requests/{e}.jsonl.gz"):
            fields = r["field_ids"] if isinstance(r["field_ids"], list) else json.loads(r["field_ids"].replace("'", '"'))
            kept = tuple(f for f in fields if (r["report_id"], f) in targets)
            if kept:
                calls["video", k][r["call_id"]] = (r["report_id"], kept)
        for r in git_jsonl(FL_NV, f"results/hd_epic_q40_v1_no_video_20261022/responses/{e}.jsonl.gz"):
            rid = r["call_id"].split("::")[0]
            kept = tuple(f for f in r["field_ids"] if (rid, f) in targets)
            if kept:
                calls["novideo", k][r["call_id"]] = (rid, kept)
    for r in git_csv(FL_NV, "results/hd_epic_q40_v1_no_video_20261022/per_field_no_video.csv.gz"):
        key = (r["report_id"], r["field_id"])
        if r["experiment"] in exp_k and key in targets:
            answers["novideo", exp_k[r["experiment"]]][key] = (r["predicted_no_video"] or None, boolean(r["correct_no_video"]))
    return answers, calls, "per-call order: frozen_requests (with video) and no-video response records"


def check_options(options, targets):
    """Localization options (letter -> time range) in the 32B/8B prompts and Flash-Lite requests equal Argon's."""
    def parse(text, rid):
        return {fid: parse_options(f"Q1. [field_id: {fid}]\nQuestion: x\nOptions:\n{block}")[fid]
                for fid, block in QBLOCK.findall(text) if (rid, fid) in targets}
    rows = []
    for m in ("32b", "8b"):
        n = diff = 0
        for c in jsonl_gz(INP / f"vm2/qwen_novideo_hdepic_20261201/out_{m}/calls.jsonl.gz"):
            for f, v in parse(c["prompt"], c["report_id"]).items():
                n += 1
                diff += v != options[c["batch_size"]][c["report_id"], f]
        rows.append(dict(source=f"Qwen3-VL-{m.upper()} prompts (all k)", options_compared=n, differences=diff))
    for k, e in FL_KS.items():
        n = diff = 0
        for r in jsonl_gz(FL_DIR / f"frozen_requests/{e}.jsonl.gz"):
            for f, v in parse(r["user"], r["report_id"]).items():
                n += 1
                diff += v != options[k][r["report_id"], f]
        rows.append(dict(source=f"Flash-Lite frozen requests {e} (k={k})", options_compared=n, differences=diff))
    assert all(r["differences"] == 0 for r in rows), rows
    return rows


LOADERS = {"argon": load_argon, "q122": load_q122, "q32": load_q32, "q8": load_q8, "flash_lite": load_flash_lite}


# ----------------------------------------------------------------------------- alignment checks
def alignment(model, answers, calls, plan, truth, targets, ks):
    rows = []
    for cond in ("video", "novideo"):
        for k in ks:
            got, ref = calls.get((cond, k), {}), plan[k]
            same_ids = set(got) == set(ref)
            same_sets = same_ids and all(sorted(got[c][1]) == sorted(ref[c][1]) and got[c][0] == ref[c][0] for c in ref)
            same_order = same_sets and all(got[c][1] == ref[c][1] for c in ref)
            a = answers.get((cond, k), {})
            wrong_truth = sum(1 for key, (p, ok) in a.items() if (p == truth[key]) != ok)
            rows.append(dict(model=model, condition=cond, k=k, calls=len(got), ref_calls=len(ref),
                             answered_targets=len(set(a) & targets), same_call_ids=same_ids,
                             same_question_sets=same_sets, same_question_order=same_order,
                             correct_flag_vs_prediction_disagreements=wrong_truth))
    return rows


# ----------------------------------------------------------------------------- bootstrap
class Boot:
    def __init__(self, videos):
        self.videos = videos
        self.vi = {v: i for i, v in enumerate(videos)}
        self.idx = np.random.default_rng(SEED).integers(0, len(videos), (DRAWS, len(videos)))

    def per_video(self, keys_values):
        """Sum values per video. keys_values: iterable of ((rid, fid), value)."""
        out = np.zeros(len(self.videos))
        for (rid, _), v in keys_values:
            out[self.vi[rid]] += v
        return out

    def ratio(self, num, den):
        point = num.sum() / den.sum() * 100
        draws = num[self.idx].sum(1) / den[self.idx].sum(1) * 100
        return point, draws

    @staticmethod
    def ci(point, draws):
        lo, hi = np.quantile(draws, [0.025, 0.975])
        return float(point), float(lo), float(hi)


def pval(draws):
    """Two-sided bootstrap p, as in results/paper_holm_k.py: 2 * min(P(d <= 0), P(d >= 0))."""
    return float(min(1.0, 2 * min((draws <= 0).mean(), (draws >= 0).mean())))


def fmt(t, signed=False, d=1):
    p, lo, hi = t
    s = "+" if signed else ""
    return f"{p:{s}.{d}f} [{lo:{s}.{d}f}, {hi:{s}.{d}f}]"


# ----------------------------------------------------------------------------- main analysis
def main():
    plan, options, truth, targets = load_reference()
    videos = sorted({rid for rid, _ in targets})
    assert len(videos) == 73 and Counter(r for r, _ in targets) == Counter({v: 32 for v in videos})
    boot = Boot(videos)
    q122_idx = np.load(io.BytesIO(git_bytes(Q122, f"{Q_DIR}/bootstrap_indices.npy")))
    assert np.array_equal(boot.idx, q122_idx), "bootstrap indices differ from the 122B analysis"

    data, provenance, align_rows = {}, {}, []
    for m in MODELS:
        answers, calls, note = LOADERS[m](targets)
        ks = list(FL_KS) if m == "flash_lite" else KS
        align_rows += alignment(m, answers, calls, plan, truth, targets, ks)
        data[m], provenance[m] = (answers, ks), note
    write_csv("alignment.csv", align_rows)
    write_csv("options_check.csv", check_options(options, targets))
    bad = [r for r in align_rows if not (r["same_call_ids"] and r["same_question_sets"] and r["answered_targets"] == 2336)]
    assert not bad, f"alignment failures: {bad}"
    order_issues = [r for r in align_rows if not r["same_question_order"]]

    def correct_vec(m, cond, k, keys=None):
        a = data[m][0][cond, k]
        return {key: a[key][1] for key in (keys or targets)}

    ones = boot.per_video((key, 1) for key in targets)

    # ---- step 0 and item 1: accuracy, gain, k changes
    acc, draws = {}, {}
    for m in MODELS:
        for k in data[m][1]:
            for cond in ("video", "novideo"):
                p, d = boot.ratio(boot.per_video(correct_vec(m, cond, k).items()), ones)
                acc[m, cond, k], draws[m, cond, k] = p, d
            draws[m, "gain", k] = draws[m, "video", k] - draws[m, "novideo", k]
            acc[m, "gain", k] = acc[m, "video", k] - acc[m, "novideo", k]
    acc_rows = []
    for m in MODELS:
        for k in data[m][1]:
            acc_rows.append(dict(model=NAMES[m], k=k, **{f"{c}_{s}": v for c in ("video", "novideo", "gain")
                                                          for s, v in zip(("pct", "ci_low", "ci_high"),
                                                                          Boot.ci(acc[m, c, k], draws[m, c, k]))}))
    write_csv("accuracy_and_gain.csv", acc_rows)
    change_rows = []
    for m in MODELS:
        for a, b in ((1, 8), (8, 32)):
            if a in data[m][1] and b in data[m][1]:
                row = dict(model=NAMES[m], change=f"k={a}->{b}")
                for c in ("video", "novideo", "gain"):
                    t = Boot.ci(acc[m, c, b] - acc[m, c, a], draws[m, c, b] - draws[m, c, a])
                    row.update({f"{c}_pp": t[0], f"{c}_ci_low": t[1], f"{c}_ci_high": t[2],
                                f"{c}_p": pval(draws[m, c, b] - draws[m, c, a])})
                change_rows.append(row)
    write_csv("k_changes.csv", change_rows)
    check = reproduce_doc(acc, draws)
    write_csv("doc_reproduction.csv", check)
    mismatches = [r for r in check if r["kind"] in ("accuracy", "gain") and not r["match"]]
    if mismatches:
        print(json.dumps(mismatches, indent=1))
        sys.exit("STOP: docs/hd_epic_video_gain.md not reproduced")

    # ---- item 2: rescue, fixed-set rescue, hurts
    rescue_rows, rescue_draws = [], {}
    for m in MODELS:
        ks = data[m][1]
        nv1 = correct_vec(m, "novideo", 1)
        for k in ks:
            v, nv = correct_vec(m, "video", k), correct_vec(m, "novideo", k)
            metrics = {
                "rescue": ([key for key in targets if not nv[key]], v, True),
                "rescue_fixed_k1_set": ([key for key in targets if not nv1[key]], v, True),
                "video_hurts": ([key for key in targets if nv[key]], v, False),
            }
            row = dict(model=NAMES[m], k=k)
            for name, (keys, vec, want) in metrics.items():
                num = boot.per_video((key, vec[key] == want) for key in keys)
                den = boot.per_video((key, 1) for key in keys)
                p, d = boot.ratio(num, den)
                rescue_draws[m, name, k] = (p, d)
                t = Boot.ci(p, d)
                row.update({f"{name}_pct": t[0], f"{name}_ci_low": t[1], f"{name}_ci_high": t[2],
                            f"{name}_n": int(den.sum())})
            rescue_rows.append(row)
    write_csv("rescue_rates.csv", rescue_rows)
    rescue_change = []
    for m in MODELS:
        for a, b in ((1, 8), (8, 32)):
            if a in data[m][1] and b in data[m][1]:
                row = dict(model=NAMES[m], change=f"k={a}->{b}")
                for name in ("rescue", "rescue_fixed_k1_set", "video_hurts"):
                    (pa, da), (pb, db) = rescue_draws[m, name, a], rescue_draws[m, name, b]
                    t = Boot.ci(pb - pa, db - da)
                    row.update({f"{name}_pp": t[0], f"{name}_ci_low": t[1], f"{name}_ci_high": t[2],
                                f"{name}_p": pval(db - da)})
                rescue_change.append(row)
    write_csv("rescue_rate_changes.csv", rescue_change)

    # ---- item 3: decoys = wrong options equal to (or IoU >= 0.5 with) another question's correct range in the call
    def iou(x, y):
        inter = max(0, min(x[1], y[1]) - max(x[0], y[0]))
        union = max(x[1], y[1]) - min(x[0], y[0])
        return inter / union if union > 0 else float(x == y)

    decoy = {}  # (k, rid, fid) -> (exact decoy letters, loose decoy letters)
    for k in KS:
        for cid, (rid, fields) in plan[k].items():
            correct_ranges = {f: options[k][rid, f][truth[rid, f]] for f in fields}
            for f in fields:
                others = [correct_ranges[g] for g in fields if g != f]
                wrong = {L: rng for L, rng in options[k][rid, f].items() if L != truth[rid, f]}
                exact = {L for L, rng in wrong.items() if rng in others}
                loose = {L for L, rng in wrong.items() if any(iou(rng, o) >= 0.5 for o in others)}
                decoy[k, rid, f] = (exact, loose)
    decoy_rows = []
    for k in KS:
        row = dict(k=k)
        for name, j in (("exact", 0), ("iou50", 1)):
            share = boot.per_video(((rid, f), len(decoy[k, rid, f][j]) / 4) for rid, f in targets)
            has = boot.per_video(((rid, f), bool(decoy[k, rid, f][j])) for rid, f in targets)
            for lab, num in ((f"{name}_share_of_wrong_options", share), (f"{name}_questions_with_decoy", has)):
                t = Boot.ci(*boot.ratio(num, ones))
                row.update({f"{lab}_pct": t[0], f"{lab}_ci_low": t[1], f"{lab}_ci_high": t[2]})
        decoy_rows.append(row)
    write_csv("decoy_options_by_k.csv", decoy_rows)

    elim_rows = []
    for m in MODELS:
        ks = data[m][1]
        nv1 = correct_vec(m, "novideo", 1)
        for k in ks:
            nv, v = correct_vec(m, "novideo", k), correct_vec(m, "video", k)
            pred_nv, pred_v = data[m][0]["novideo", k], data[m][0]["video", k]
            row = dict(model=NAMES[m], k=k)
            res = {}
            for grp, keep in (("with_decoy", True), ("no_decoy", False)):
                keys = [key for key in targets if bool(decoy[k, *key][0]) == keep]
                den = boot.per_video((key, 1) for key in keys)
                row[f"{grp}_n"] = int(den.sum())
                if not keys:
                    continue
                for lab, vec in (("novideo_acc", nv), ("novideo_acc_k1_same_questions", nv1)):
                    res[grp, lab] = boot.ratio(boot.per_video((key, vec[key]) for key in keys), den)
                    t = Boot.ci(*res[grp, lab])
                    row.update({f"{grp}_{lab}_pct": t[0], f"{grp}_{lab}_ci_low": t[1], f"{grp}_{lab}_ci_high": t[2]})
                p, d = res[grp, "novideo_acc"][0] - res[grp, "novideo_acc_k1_same_questions"][0], \
                    res[grp, "novideo_acc"][1] - res[grp, "novideo_acc_k1_same_questions"][1]
                res[grp, "change_vs_k1"] = (p, d)
                t = Boot.ci(p, d)
                row.update({f"{grp}_change_vs_k1_pp": t[0], f"{grp}_change_vs_k1_ci_low": t[1],
                            f"{grp}_change_vs_k1_ci_high": t[2]})
            if ("with_decoy", "change_vs_k1") in res and ("no_decoy", "change_vs_k1") in res:
                (pa, da), (pb, db) = res["with_decoy", "change_vs_k1"], res["no_decoy", "change_vs_k1"]
                t = Boot.ci(pa - pb, da - db)
                row.update({"did_with_minus_no_decoy_pp": t[0], "did_ci_low": t[1], "did_ci_high": t[2]})
            # decoy picks among questions that have >= 1 exact decoy
            keys = [key for key in targets if decoy[k, *key][0]]
            if keys:
                den = boot.per_video((key, 1) for key in keys)
                chance = boot.per_video((key, len(decoy[k, *key][0]) / 5) for key in keys)
                for cond, preds in (("novideo", pred_nv), ("video", pred_v)):
                    num = boot.per_video((key, preds[key][0] in decoy[k, *key][0]) for key in keys)
                    t = Boot.ci(*boot.ratio(num, den))
                    row.update({f"{cond}_decoy_pick_pct": t[0], f"{cond}_decoy_pick_ci_low": t[1],
                                f"{cond}_decoy_pick_ci_high": t[2]})
                    wrong_den = boot.per_video((key, 1) for key in keys if not preds[key][1])
                    wrong_num = boot.per_video((key, preds[key][0] in decoy[k, *key][0]) for key in keys
                                               if not preds[key][1])
                    t = Boot.ci(*boot.ratio(wrong_num, wrong_den))
                    row.update({f"{cond}_decoy_share_of_wrong_answers_pct": t[0],
                                f"{cond}_decoy_share_of_wrong_answers_ci_low": t[1],
                                f"{cond}_decoy_share_of_wrong_answers_ci_high": t[2]})
                row["uniform_guess_decoy_pick_pct"] = float(chance.sum() / den.sum() * 100)
            elim_rows.append(row)
    write_csv("elimination_test.csv", elim_rows)

    summary = dict(sources=sources(), provenance=provenance, order_issues=order_issues,
                   bootstrap=dict(unit="video", videos=73, draws=DRAWS, seed=SEED, ci="percentile 95% (np.quantile)",
                                  indices="np.random.default_rng(20261027).integers(0, 73, (10000, 73)) over sorted "
                                          "report_ids; identical to the 122B analysis's bootstrap_indices.npy"))
    (OUT / "summary.json").write_text(json.dumps(summary, indent=2, default=str) + "\n")
    cost_estimate()
    plot(rescue_rows)
    print("done; order issues:", [(r["model"], r["condition"], r["k"]) for r in order_issues])


def reproduce_doc(acc, draws):
    """Compare with the tables in docs/hd_epic_video_gain.md (one decimal place)."""
    text = (ROOT / "docs/hd_epic_video_gain.md").read_text().replace("−", "-")
    names = {"Argon": "argon", "Qwen3.5-122B": "q122", "Qwen3-VL-32B": "q32", "Qwen3-VL-8B": "q8"}
    sections = text.split("\n\n")
    gain_tab = next(s for s in sections if s.startswith("| Model | k=1 | k=4") and "[" in s)
    acc_tab = next(s for s in sections if s.startswith("| Model | k=1 | k=4") and " / " in s)
    chg_tab = next(s for s in sections if s.startswith("| Model | k=1→8"))
    rows = []

    def add(kind, m, k, doc, mine, ci=False):
        ok = abs(round(mine, 1) - doc) < 1e-9 or abs(mine - doc) <= 0.05 + 1e-9
        rows.append(dict(kind=kind, model=NAMES[m], k=k, doc=doc, reproduced=round(mine, 3), match=ok))

    for line in acc_tab.splitlines()[2:]:
        cells = [c.strip() for c in line.strip("|").split("|")]
        m = names[cells[0]]
        for k, cell in zip(KS, cells[1:]):
            v, n = (float(x) for x in cell.split(" / "))
            add("accuracy", m, f"{k} video", v, acc[m, "video", k])
            add("accuracy", m, f"{k} novideo", n, acc[m, "novideo", k])
    for line in gain_tab.splitlines()[2:]:
        cells = [c.strip() for c in line.strip("|").split("|")]
        m = names[cells[0]]
        for k, cell in zip(KS, cells[1:]):
            nums = [float(x) for x in re.findall(r"-?\d+\.\d", cell)]
            add("gain", m, k, nums[0], acc[m, "gain", k])
            if len(nums) == 3:
                _, lo, hi = Boot.ci(acc[m, "gain", k], draws[m, "gain", k])
                add("gain_ci", m, f"{k} low", nums[1], lo)
                add("gain_ci", m, f"{k} high", nums[2], hi)
    for line in chg_tab.splitlines()[2:]:
        cells = [c.strip().strip("*") for c in line.strip("|").split("|")]
        m = names[cells[0]]
        for (a, b), part in (((1, 8), cells[1:4]), ((8, 32), cells[4:7])):
            for c, cell in zip(("video", "novideo", "gain"), part):
                nums = [float(x) for x in re.findall(r"[-+]?\d+\.\d", cell)]
                d = draws[m, c, b] - draws[m, c, a]
                add("change", m, f"{a}->{b} {c}", nums[0], acc[m, c, b] - acc[m, c, a])
                if len(nums) == 3:
                    _, lo, hi = Boot.ci(0, d)
                    add("change_ci", m, f"{a}->{b} {c} low", nums[1], lo)
                    add("change_ci", m, f"{a}->{b} {c} high", nums[2], hi)
    return rows


# ----------------------------------------------------------------------------- item 4: cost estimate
PRICE = dict(input=4.0, cached_input=0.20, output=20.0)  # USD per 1M tokens, Global standard, list (gross)
PRICE_SOURCE = ("Google Cloud official pricing page https://cloud.google.com/model-garden/pricing, as checked on "
                "2026-11-25 and recorded in results/cc4d_oracle_argon_20261125/README.md (branch "
                "codex/argon-oracle-single-20261125); a re-check on 2026-12-07 could not read the page (client-side "
                "rendered), so confirm before approving a run")


def cost_estimate():
    """Argon reruns: with video k=8 (292 calls) and k=32 (73); no video k=8 and k=32. Estimate only."""
    wv = {}
    for k in (8, 32):
        with open(INP / f"local/vertex_argon_full_size{k}_20261028/per_call.csv", newline="") as fh:
            wv[k] = [r for r in csv.DictReader(fh) if r["status"] == "succeeded"]
        assert len(wv[k]) == {8: 292, 32: 73}[k]
    nv = defaultdict(dict)
    for r in git_csv(ARGON, f"{A_DIR}/per_call.csv"):
        if int(r["batch_size"]) in (8, 32):
            nv[int(r["batch_size"])][r["call_id"]] = r
    assert {k: len(v) for k, v in nv.items()} == {8: 292, 32: 73}

    def usd(inp, cached, out):
        return ((inp - cached) * PRICE["input"] + cached * PRICE["cached_input"] + out * PRICE["output"]) / 1e6

    rows, detail = [], []
    # Per-call video tokens = with-video prompt tokens - no-video prompt tokens of the same frozen call.
    video_tokens = {}
    for k in (8, 32):
        for r in wv[k]:
            video_tokens[k, r["call_id"]] = int(r["prompt_tokens"]) - int(nv[k][r["call_id"]]["prompt_tokens"])
    # Observed implicit-cache hits in the original k=8 run: calls 2..4 of a video vs their video tokens.
    later = [r for r in wv[8] if not r["call_id"].endswith("::batch=1")]
    hit = sum(int(r["cached_prompt_tokens"]) for r in later) / sum(video_tokens[8, r["call_id"]] for r in later)
    first = [r for r in wv[8] if r["call_id"].endswith("::batch=1")]
    first_cached = sum(int(r["cached_prompt_tokens"]) for r in first)

    def block(name, recs, cond, k):
        inp = sum(int(r["prompt_tokens"]) for r in recs)
        if cond == "video":
            out = sum(int(r["completion_tokens_including_reasoning"]) for r in recs)
            think = sum(int(r["reasoning_tokens"] or 0) for r in recs)
            observed_cached = sum(int(r["cached_prompt_tokens"] or 0) for r in recs)
        else:
            out = sum(int(r["completion_including_reasoning"]) for r in recs)
            think = sum(int(r["reasoning_tokens"] or 0) for r in recs)
            observed_cached = sum(int(r["cached_prompt_tokens"] or 0) for r in recs)
        return dict(block=name, condition=cond, k=k, calls=len(recs), input_tokens=inp,
                    output_tokens_incl_thinking=out, thinking_tokens=think, observed_cached_tokens=observed_cached,
                    max_prompt_tokens=max(int(r["prompt_tokens"]) for r in recs))

    blocks = [block("video k=8", wv[8], "video", 8), block("video k=32", wv[32], "video", 32),
              block("no video k=8", list(nv[8].values()), "novideo", 8),
              block("no video k=32", list(nv[32].values()), "novideo", 32)]
    # Caching scenario: per video, the first video call pays full price; every later video call of the same video
    # reads its video tokens from cache (implicit caching needs identical prefix: system + video label + video).
    by_video = defaultdict(list)
    for k in (8, 32):
        for r in wv[k]:
            by_video[r["report_id"]].append((k, r["call_id"]))
    cacheable = {8: 0, 32: 0}
    cacheable_k8_only = 0
    for rid, cs in by_video.items():
        cs = sorted(cs, key=lambda x: (x[0], x[1]))  # k=8 batches first, then k=32
        for i, (k, cid) in enumerate(cs):
            if i > 0:
                cacheable[k] += video_tokens[k, cid]
        k8 = sorted(c for c in cs if c[0] == 8)
        cacheable_k8_only += sum(video_tokens[8, cid] for _, cid in k8[1:])
    for b in blocks:
        b["video_tokens"] = sum(v for (k, _), v in video_tokens.items() if k == b["k"]) if b["condition"] == "video" else 0
    scen = []
    for label, sel in (("(a) with video k=8 + k=32", blocks[:2]), ("(b) with and without video, k=8 + k=32", blocks)):
        inp = sum(b["input_tokens"] for b in sel)
        out = sum(b["output_tokens_incl_thinking"] for b in sel)
        think = sum(b["thinking_tokens"] for b in sel)
        calls = sum(b["calls"] for b in sel)
        for cache_label, cached in (
                ("no caching", 0),
                ("as observed in the original runs (k=8 calls 2-4 of a video hit the cache; k=32 none)",
                 sum(b["observed_cached_tokens"] for b in sel)),
                ("k=8 and k=32 of a video run back to back; later calls hit at the observed k=8 rate",
                 round(sum(cacheable.values()) * hit)),
                ("best case: every later call of a video reads its whole video from cache", sum(cacheable.values()))):
            g = usd(inp, cached, out)
            scen.append(dict(scenario=label, caching=cache_label, calls=calls, input_tokens=inp,
                             cached_input_tokens=cached, output_tokens_incl_thinking=out, thinking_tokens=think,
                             gross_usd=round(g, 2), after_50pct_credit_usd=round(g / 2, 2)))
    write_csv("cost_blocks.csv", blocks)
    write_csv("cost_estimate.csv", scen)
    (OUT / "cost_notes.json").write_text(json.dumps(dict(
        price_usd_per_million=PRICE, price_source=PRICE_SOURCE,
        observed_k8_cache_hit_rate_calls_2_to_4=hit, k8_first_call_cached_tokens=first_cached,
        cacheable_video_tokens_full_reuse=cacheable, cacheable_video_tokens_k8_only=cacheable_k8_only,
        notes=["Token counts are the measured values of the original runs (video k=8/k=32: 2026-10-28 runs; "
               "no video: 2026-11-25 runs); a rerun can differ, especially thinking tokens.",
               "Implicit caching has no storage fee; explicit caching would add a storage charge per token-hour "
               "that was not verified here.",
               "No call reached 200K prompt tokens, so the long-context price tier does not apply."]), indent=2) + "\n")


# ----------------------------------------------------------------------------- outputs
def write_csv(name, rows):
    cols = list(dict.fromkeys(c for r in rows for c in r))
    with (OUT / name).open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=cols, lineterminator="\n")
        w.writeheader()
        for r in rows:
            w.writerow({c: (round(v, 4) if isinstance(v, float) else v) for c, v in r.items()})


def sources():
    return {
        "argon": f"git {ARGON} ({A_DIR}/paired_per_field.csv, inputs/k*.jsonl, evaluation_only.jsonl, per_call.csv)",
        "q122": f"git {Q122} ({Q_DIR}/per_field.csv, bootstrap_indices.npy)",
        "q32": "inputs/vm2/qwen32b_accelerated_baseline_20261109/per_field.csv; inputs/vm2/qwen_novideo_hdepic_20261201/out_32b",
        "q8": "inputs/vm2/qwen8b_baseline_verified_20261105/calls.jsonl.gz; inputs/vm2/qwen_novideo_hdepic_20261201/out_8b",
        "flash_lite": f"{FL_DIR.relative_to(ROOT)} (with video); git {FL_NV} results/hd_epic_q40_v1_no_video_20261022 (no video)",
        "argon_video_tokens": "inputs/local/vertex_argon_full_size{8,32}_20261028/per_call.csv",
    }


def plot(rescue_rows):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    # validated categorical slots 1-5 (dataviz reference palette, light surface); values are in rescue_rates.csv
    colors = {"Argon": "#2a78d6", "Qwen3.5-122B": "#eb6834", "Qwen3-VL-32B": "#1baf7a",
              "Qwen3-VL-8B": "#eda100", "Gemini 3.5 Flash-Lite": "#e87ba4"}
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.4), dpi=160, sharey=True)
    for ax, (metric, title) in zip(axes, (("rescue", "Rescue rate (set = wrong without video at that k)"),
                                          ("rescue_fixed_k1_set", "Fixed set (wrong without video at k=1)"))):
        for name, c in colors.items():
            rs = [r for r in rescue_rows if r["model"] == name]
            x = [r["k"] for r in rs]
            y = [r[f"{metric}_pct"] for r in rs]
            ax.fill_between(x, [r[f"{metric}_ci_low"] for r in rs], [r[f"{metric}_ci_high"] for r in rs],
                            color=c, alpha=0.12, lw=0)
            ax.plot(x, y, marker="o", ms=5, lw=2, color=c, label=name)
        ax.set_xscale("log", base=2)
        ax.set_xticks(KS, [str(k) for k in KS])
        ax.set_xlabel("questions per call (k)")
        ax.set_title(title, fontsize=10)
        ax.grid(axis="y", color="#e6e6e6")
        for s in ("top", "right"):
            ax.spines[s].set_visible(False)
    axes[0].set_ylabel("% answered correctly with video")
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, frameon=False, fontsize=8, ncol=5, loc="lower center", bbox_to_anchor=(0.5, 0.04))
    fig.text(0.01, 0.01, "73 videos x 32 targets; shaded: 95% video-bootstrap CI (10,000 draws, seed 20261027). "
             "Flash-Lite has k=1, 8, 32 only.", fontsize=7, color="#666666")
    fig.tight_layout(rect=(0, 0.1, 1, 1))
    fig.savefig(OUT / "rescue_rate_vs_k.png")
    fig.savefig(OUT / "rescue_rate_vs_k.svg")


if __name__ == "__main__":
    main()
