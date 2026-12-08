"""Collect one row per model call for every run used here (HD-EPIC five models; CC4D Qwen3-VL-32B), from existing
records only. Writes calls_inventory.csv.gz (used by #13/#14 and by the truncation check S3).

Run from the repository root: python results/paper_analyses_20261207/item13_14_per_call/collect_calls.py
Columns: dataset, model, condition, k, order, call_id, report_id, questions (all questions in the call),
targets (HD-EPIC localization targets in the call), prompt_tokens, output_tokens (incl. thinking), thinking_tokens,
cached_tokens, finish_reason, output_limit, latency_s, gpus, gpu_seconds, backend, source.
gpu_seconds = latency x GPUs used (Qwen only); the timing boundary differs by run (see `backend`).
Sources: see ../inputs/SOURCES.md. CC4D Argon is absent: its raw calls are only on VM1, not readable from here.
"""
import ast
import csv
import gzip
import io
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common import CC4D_KS, INP, ROOT, cc4d_qwen_raw, followups, jsonl_gz  # noqa: E402

OUT = Path(__file__).resolve().parent
HIST = Path("/Users/jeremy/Documents/Codex/2026-10-06/git/outputs")
Q122_LOCAL = Path("/Users/jeremy/Documents/ChatGPT/Radcat/qwen35-122b-hdepic-ksweep-20261130/repository/"
                  "experiments/qwen35_122b_hdepic_ksweep_20261130/full/calls")
ARGON_NV, FL_NV, Q122 = "bcba0e8b", "330e29e6", "19a3b4a7"
FL_DATA = ROOT / "results/hd_epic_q40_v1_gemini35_flash_lite_20261020/data/all_model_inputs_outputs.jsonl.gz"
FL_EXP = {"E1": 1, "E2": 4, "E3": 8, "E4": 16, "E5": 32}


def git_blobs(rev, prefix):
    """{path: bytes} for every file under prefix at rev, read in one `git cat-file --batch`."""
    tree = subprocess.run(["git", "ls-tree", "-r", rev, prefix], cwd=ROOT, check=True, capture_output=True, text=True)
    entries = [(ln.split()[2], ln.split("\t", 1)[1]) for ln in tree.stdout.splitlines()]
    p = subprocess.run(["git", "cat-file", "--batch"], cwd=ROOT, check=True, capture_output=True,
                       input="".join(f"{sha}\n" for sha, _ in entries).encode())
    out, buf, pos = {}, p.stdout, 0
    for sha, path in entries:
        nl = buf.index(b"\n", pos)
        size = int(buf[pos:nl].split()[2])
        out[path] = buf[nl + 1: nl + 1 + size]
        pos = nl + 1 + size + 1
    return out


def row(**kw):
    base = dict(dataset="", model="", condition="", k="", order="", call_id="", report_id="", questions="", targets="",
                prompt_tokens="", output_tokens="", thinking_tokens="", cached_tokens="", finish_reason="",
                output_limit="", latency_s="", gpus="", gpu_seconds="", backend="", source="")
    base.update(kw)
    return base


def main():
    fu = followups()
    plan, _, _, targets = fu.load_reference()
    rows = []
    tgt_count = lambda rid, fields: sum((rid, f) in targets for f in fields)  # noqa: E731

    # ---- HD-EPIC Argon with video: the five Vertex runs of the baseline (per_call.csv)
    for k in fu.KS:
        d = next((INP / "local").glob(f"vertex_argon_full_size{k}_2026*"))  # copies of HIST/<same name>
        for r in csv.DictReader(open(d / "per_call.csv")):
            if r["call_id"] not in plan[k]:
                continue
            rows.append(row(dataset="HD-EPIC", model="Argon", condition="video", k=k, call_id=r["call_id"],
                            report_id=r["report_id"], questions=int(r["questions"]),
                            targets=len(plan[k][r["call_id"]][1]), prompt_tokens=int(r["prompt_tokens"]),
                            output_tokens=int(r["completion_tokens_including_reasoning"]),
                            thinking_tokens=int(r["reasoning_tokens"] or 0), cached_tokens=int(r["cached_prompt_tokens"] or 0),
                            finish_reason=r["finish_reason"], output_limit=32768, latency_s=float(r["api_wall_s"]),
                            backend="Vertex global", source=f"{d.name}/per_call.csv"))
    # ---- HD-EPIC Argon without video (k=4..32 new calls, k=1 historical single calls)
    blobs = git_blobs(ARGON_NV, "results/hd_epic_argon_novideo_batching_20261125/calls")
    blobs.update(git_blobs(ARGON_NV, "results/hd_epic_argon_novideo_batching_20261125/historical_k1_calls"))
    for path, b in blobs.items():
        c = json.loads(b)
        if "historical_k1_calls" in path:
            req = c.get("request") or {}
            cid = req.get("source_call_id") or req.get("call_id")
            k, usage = 1, ast.literal_eval(c["usage"]) if isinstance(c["usage"], str) else c["usage"]
            raw = json.loads(c["raw_response_text"])
            rid = req.get("report_id")
        else:
            k, cid, usage, raw, rid = c["request"]["batch_size"], c["request"]["call_id"], c["usage"], c["raw_response"], \
                c["request"]["report_id"]
        if cid not in plan[k]:
            continue
        cand = raw["candidates"][0]
        rows.append(row(dataset="HD-EPIC", model="Argon", condition="novideo", k=k, call_id=cid, report_id=rid,
                        questions=len(plan[k][cid][1]), targets=len(plan[k][cid][1]),
                        prompt_tokens=usage["prompt_tokens"], output_tokens=usage["completion_including_reasoning"],
                        thinking_tokens=usage.get("reasoning_tokens") or 0, cached_tokens=usage.get("cached_prompt_tokens") or 0,
                        finish_reason=cand.get("finishReason"), output_limit=32768, latency_s=c.get("api_latency_s"),
                        backend="Vertex global", source=f"git {ARGON_NV}:{path}"))
    # ---- HD-EPIC Flash-Lite with video (all_model_inputs_outputs), without video (no-video-control responses)
    for d in jsonl_gz(FL_DATA):
        if d["experiment"] not in FL_EXP:
            continue
        k, u, req = FL_EXP[d["experiment"]], d["usage_and_timing"], d["request"]
        n_t = tgt_count(req["report_id"], req["field_ids"])
        if not n_t:
            continue
        rows.append(row(dataset="HD-EPIC", model="Gemini 3.5 Flash-Lite", condition="video", k=k, call_id=req["call_id"],
                        report_id=req["report_id"], questions=len(req["field_ids"]), targets=n_t,
                        prompt_tokens=u["input_tokens"], output_tokens=u["output_tokens"] + (u["reasoning_tokens"] or 0),
                        thinking_tokens=u["reasoning_tokens"] or 0, cached_tokens=u["cached_input_tokens"] or 0,
                        finish_reason=u["finish_reason"], output_limit=req["generation"]["max_output_tokens"],
                        latency_s=u["api_round_trip_s"], backend="Vertex express", source=f"{FL_DATA.name}:{d['experiment']}"))
    for e, k in (("E1", 1), ("E3", 8), ("E5", 32)):
        b = subprocess.run(["git", "show", f"{FL_NV}:results/hd_epic_q40_v1_no_video_20261022/responses/{e}.jsonl.gz"],
                           cwd=ROOT, check=True, capture_output=True).stdout
        for line in gzip.decompress(b).decode().splitlines():
            r = json.loads(line)
            rid = r["call_id"].split("::")[0]
            n_t = tgt_count(rid, r["field_ids"])
            if not n_t:
                continue
            u = r.get("usage") or {}
            rows.append(row(dataset="HD-EPIC", model="Gemini 3.5 Flash-Lite", condition="novideo", k=k, call_id=r["call_id"],
                            report_id=rid, questions=len(r["field_ids"]), targets=n_t, prompt_tokens=u.get("input_tokens"),
                            output_tokens=(u.get("output_tokens") or 0) + (u.get("reasoning_tokens") or 0),
                            thinking_tokens=u.get("reasoning_tokens") or 0, cached_tokens=u.get("cached_input_tokens") or 0,
                            finish_reason=r.get("finish_reason"), output_limit=2048,
                            backend="Vertex express", source=f"git {FL_NV}:responses/{e}.jsonl.gz"))
    # ---- HD-EPIC Qwen3.5-122B: per_call.csv of the pushed run (all calls; TP4 vLLM server, latency = round trip),
    # finish reason and tokens from the local copy of the call folders where present (hdepic-dense-038 with video
    # is not in the local copy)
    raw122 = {}
    for rec in Q122_LOCAL.glob("*/k*/*/record.json"):
        r = json.loads(rec.read_text())
        raw = json.loads((rec.parent / "response.raw.json").read_text())
        audit = json.loads((rec.parent / "request_audit.json").read_text())
        raw122[r["condition"], int(r["k"]), r["call_id"]] = (r, raw["choices"][0].get("finish_reason"), audit)
    pc = subprocess.run(["git", "show", f"{Q122}:experiments/qwen35_122b_hdepic_ksweep_20261130/per_call.csv"],
                        cwd=ROOT, check=True, capture_output=True, text=True).stdout
    for r in csv.DictReader(io.StringIO(pc)):
        k = int(r["k"])
        rec, fin, audit = raw122.get((r["condition"], k, r["call_id"]), (None, "", None))
        lat = float(r["latency_s"])
        rows.append(row(dataset="HD-EPIC", model="Qwen3.5-122B", condition=r["condition"], k=k, call_id=r["call_id"],
                        report_id=r["report_id"], questions=len(plan[k][r["call_id"]][1]),
                        targets=len(plan[k][r["call_id"]][1]),
                        prompt_tokens=rec["usage"]["prompt_tokens"] if rec else "",
                        output_tokens=rec["usage"]["completion_tokens"] if rec else "",
                        finish_reason=fin if rec else "(raw not in local copy; format_error=%s)" % r["format_error"],
                        output_limit=audit["max_tokens"] if audit else 2048, latency_s=lat, gpus=4, gpu_seconds=4 * lat,
                        backend="vLLM 0.33.0 TP4 server (round trip)",
                        source=f"git {Q122}:per_call.csv" + ("; local call folder" if rec else "")))
    # ---- HD-EPIC Qwen3-VL-32B with video (combined HF + vLLM per_call.csv; GPUs per call from the VM2 extract)
    hd32 = INP / "vm2/vm2_hd32.json.gz"
    gpu_of = {}
    if hd32.exists():
        for c in json.load(gzip.open(hd32)):
            if c["status"] == "succeeded":
                gpu_of[c["backend"], c["call_id"]] = c
    for r in csv.DictReader(open(INP.parents[1] / "hd_epic_video_gain_followups_20261207/inputs/vm2/"
                                 "qwen32b_accelerated_baseline_20261109/per_call.csv")):
        k = int(r["batch_size"])
        n_t = tgt_count(r["report_id"], plan[k][r["call_id"]][1]) if r["call_id"] in plan[k] else 0
        if not n_t:
            continue
        x = gpu_of.get((r["backend"], r["call_id"]))
        g = 4 if r["backend"].startswith("vllm") else (len(str(x["gpu"]).split(",")) if x else "")
        rows.append(row(dataset="HD-EPIC", model="Qwen3-VL-32B", condition="video", k=k, call_id=r["call_id"],
                        report_id=r["report_id"], questions=len(plan[k][r["call_id"]][1]), targets=n_t,
                        prompt_tokens=int(r["prompt_tokens"]), output_tokens=int(r["completion_tokens"]),
                        cached_tokens=r["num_cached_tokens"], finish_reason=("(no VM2 record)" if not x else x.get("finish_reason") or
                                       ("length" if x["output_limit_reached"] else "stop(output_limit_reached=False)")),
                        output_limit=2048,
                        latency_s=float(r["inference_s"]), gpus=g,
                        gpu_seconds=(g * float(r["inference_s"])) if g != "" else "",
                        backend=r["backend"], source="qwen32b_accelerated_baseline_20261109/per_call.csv"))
    # ---- HD-EPIC Qwen3-VL-8B with video (HF, one GPU per call)
    for c in jsonl_gz(INP.parents[1] / "hd_epic_video_gain_followups_20261207/inputs/vm2/qwen8b_baseline_verified_20261105/calls.jsonl.gz"):
        sr = c["source_request"] if isinstance(c["source_request"], dict) else json.loads(c["source_request"])
        cfg = c["config"] if isinstance(c["config"], dict) else json.loads(c["config"])
        n_t = tgt_count(sr["report_id"], sr["field_ids"])
        if not n_t:
            continue
        g = len(str(c["gpu"]).split(","))
        rows.append(row(dataset="HD-EPIC", model="Qwen3-VL-8B", condition="video", k=int(c["batch_size"]),
                        call_id=sr["call_id"], report_id=sr["report_id"], questions=len(sr["field_ids"]), targets=n_t,
                        prompt_tokens=c["prompt_tokens"], output_tokens=c["completion_tokens"],
                        finish_reason="length" if c["output_limit_reached"] else "stop(output_limit_reached=False)",
                        output_limit=cfg["max_new_tokens"], latency_s=c["inference_s"], gpus=g,
                        gpu_seconds=g * c["inference_s"], backend=f"HF generate ({cfg.get('placement')})",
                        source="qwen8b_baseline_verified_20261105/calls.jsonl.gz"))
    # ---- HD-EPIC Qwen3-VL-8B / 32B without video (one vLLM batch per model; no per-call time)
    for m, tag in (("Qwen3-VL-32B", "32b"), ("Qwen3-VL-8B", "8b")):
        base = INP.parents[1] / f"hd_epic_video_gain_followups_20261207/inputs/vm2/qwen_novideo_hdepic_20261201/out_{tag}"
        for c in jsonl_gz(base / "calls.jsonl.gz"):
            rows.append(row(dataset="HD-EPIC", model=m, condition="novideo", k=c["batch_size"], call_id=c["call_id"],
                            report_id=c["report_id"], questions=len(c["field_ids"]),
                            targets=tgt_count(c["report_id"], c["field_ids"]), prompt_tokens=c["prompt_tokens"],
                            output_tokens=c["completion_tokens"], finish_reason=c["finish_reason"], output_limit=2048,
                            gpus=4, backend="vLLM offline batch TP4 (all calls in one generate)",
                            source=f"qwen_novideo_hdepic_20261201/out_{tag}/calls.jsonl.gz"))
    # ---- CC4D Qwen3-VL-32B (VM2 extract), final attempt of each call
    for key, run in cc4d_qwen_raw().items():
        cond, o, k = key.split("|")
        gen = run["generation"]
        for c in run["calls"]:
            a = [x for x in c["attempts"] if x["attempt"] == c["final_attempt"]][0]
            u = a.get("usage") or {}
            rows.append(row(dataset="CC4D", model="Qwen3-VL-32B", condition=cond, k=k, order=o, call_id=c["call_id"],
                            report_id=c["report_id"], questions=len(c["field_ids"]), prompt_tokens=u.get("input_tokens"),
                            output_tokens=u.get("output_tokens"), finish_reason=a.get("finish_reason"),
                            output_limit=gen["max_output_tokens"], latency_s=a.get("latency_s"), gpus=4,
                            gpu_seconds=4 * a["latency_s"] if a.get("latency_s") is not None else "",
                            backend="vLLM server TP4 (round trip)", source=f"VM2 {run['path']}"))
    with gzip.open(OUT / "calls_inventory.csv.gz", "wt", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    import collections
    cnt = collections.Counter((r["dataset"], r["model"], r["condition"], str(r["k"])) for r in rows)
    for key in sorted(cnt):
        print(key, cnt[key])


if __name__ == "__main__":
    main()
