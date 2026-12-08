"""Settings-audit follow-ups S1-S4 (continues results/model_settings_audit_20261207). Offline; reads records only.

Run from the repository root (after item13_14_per_call/collect_calls.py):
    python results/paper_analyses_20261207/settings_followups/analyze.py
S1 every temperature value of settings.csv, classified by what the evidence is: a value sent on the wire, a value
   passed to the adapter/engine through the run config (the adapter forwards it; checked in the adapter code), an engine
   sampling parameter, a not-recorded value, or metadata copied from another model's request.
S2 Qwen3-VL-8B/32B and Flash-Lite HD-EPIC runs without video: temperature, max output tokens and framework, from the
   runner code and records, compared with the with-video runs.
S3 truncation: for every run used in the paper that this checkout can read, calls whose finish reason is not a normal
   stop, and calls whose output (incl. thinking) tokens reach the output limit; questions in those calls.
S4 Flash-Lite CC4D runs: path, condition, k, order, dates, purpose; whether the paper uses them.
"""
import ast
import csv
import gzip
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common import INP, ROOT, run_item, write_csv  # noqa: E402

OUT = Path(__file__).resolve().parent
HIST = Path("/Users/jeremy/Documents/Codex/2026-10-06/git/outputs")
NORMAL = {"stop", "STOP", "stop(output_limit_reached=False)"}


# ----------------------------------------------------------------------------- S1
def classify(ev):
    if "source_request" in ev:
        return "metadata: generation of the Flash-Lite source request copied into the record; not sent to this model"
    if "wire_input.body" in ev or "wire" in ev and "body" in ev:
        return "wire body (what was sent)"
    if "request_audit" in ev:
        return "request sent to the vLLM server (request_audit)"
    if "sampling.temperature" in ev:
        return "vLLM SamplingParams of the call"
    if "do_sample=false" in ev:
        return "HF generate(do_sample=False): greedy; temperature not set and not recorded"
    if "欄位不存在" in ev:
        return "field absent in the saved response records"
    if "config.yaml" in ev or "run.json" in ev or "generation.temperature" in ev:
        return "run config / frozen request generation (forwarded by the adapter to the request body)"
    return "other"


def s1():
    csv.field_size_limit(sys.maxsize)
    rows = list(csv.DictReader(open(ROOT / "results/model_settings_audit_20261207/settings.csv", encoding="utf-8-sig")))
    out = []
    for r in rows:
        for e in json.loads(r["temperature"]):
            kinds = Counter(classify(ev) for ev in e["evidence_examples"])
            gemini = r["model"] in ("Argon", "Flash-Lite")
            out.append(dict(model=r["model"], dataset=r["dataset"], value=e["value"], conditions=len(e["conditions"]),
                            source_occurrences=e.get("source_occurrences"),
                            evidence_kind="; ".join(kinds), evidence_example=e["evidence_examples"][0],
                            effective_value_note=("Google documents that custom temperature is ignored for this model "
                                                  "(audit, official model pages read 2026-12-07); the value is what was "
                                                  "sent, not a verified effective temperature") if gemini and e["value"] == "0"
                            else ""))
    # the trap behind a "0" for the HF Qwen runs: their call records embed the Flash-Lite source request
    from common import jsonl_gz
    calls8 = jsonl_gz(ROOT / "results/hd_epic_video_gain_followups_20261207/inputs/vm2/"
                             "qwen8b_baseline_verified_20261105/calls.jsonl.gz")
    src_t = Counter()
    for c in calls8:
        sr = c["source_request"] if isinstance(c["source_request"], dict) else json.loads(c["source_request"])
        cfg = c["config"] if isinstance(c["config"], dict) else json.loads(c["config"])
        src_t[(sr["model"], sr["generation"].get("temperature"), cfg.get("do_sample"), "temperature" in cfg)] += 1
    for (model, t, ds, has_t), n in src_t.items():
        out.append(dict(model="Qwen3-VL-8B", dataset="HD-EPIC", value=f"source_request.generation.temperature={t}",
                        conditions="", source_occurrences=n,
                        evidence_kind=classify("source_request") + f"; engine config do_sample={ds}, temperature key "
                                                                   f"in engine config: {has_t}",
                        evidence_example="qwen8b_baseline_verified_20261105/calls.jsonl.gz#source_request.generation "
                                         f"(source model {model})",
                        effective_value_note="greedy decoding (do_sample=False); the 0 belongs to the Flash-Lite request "
                                             "the prompt was copied from and was never passed to Qwen"))
    return out


# ----------------------------------------------------------------------------- S3
def s3():
    inv = list(csv.DictReader(gzip.open(OUT.parent / "item13_14_per_call/calls_inventory.csv.gz", "rt")))
    # CC4D Qwen3-VL-32B reference runs (VM2 extract)
    for c in json.load(gzip.open(INP / "vm2/vm2_cc4d_ref_calls.json.gz")):
        u = c.get("usage") or {}
        inv.append(dict(dataset="CC4D reference", model="Qwen3-VL-32B", condition=c["run"], k="ref", order="",
                        call_id=c["call_id"], questions=c["questions"], output_tokens=u.get("output_tokens"),
                        thinking_tokens="", finish_reason=c.get("finish_reason"),
                        output_limit=c["generation"]["max_output_tokens"], source="VM2 ~/cc4d_run/" + c["run"]))
    # HD-EPIC Argon reference control without video (single / context 7), local execution records
    for p in sorted((HIST / "argon_reference_novideo_full73_20261112/execution_20261112/calls").glob("*.json")):
        c = json.loads(p.read_text())
        u = ast.literal_eval(c["usage"]) if isinstance(c["usage"], str) else c["usage"]
        fin = json.loads(c["raw_response_text"])["candidates"][0].get("finishReason")
        cond = re.search(r"novideo-(context_\d|single)", p.name).group(1)
        inv.append(dict(dataset="HD-EPIC reference", model="Argon", condition=f"novideo {cond}", k="ref", order="",
                        call_id=p.stem, questions=1, output_tokens=u["completion_including_reasoning"],
                        thinking_tokens=u.get("reasoning_tokens"), finish_reason=fin, output_limit=32768,
                        source="argon_reference_novideo_full73_20261112/execution_20261112/calls"))
    groups = defaultdict(list)
    for r in inv:
        groups[r["dataset"], r["model"], r["condition"], str(r["k"]), r.get("order", "")].append(r)
    table, flagged = [], []
    for key in sorted(groups):
        g = groups[key]
        bad = [r for r in g if r["finish_reason"] not in NORMAL]
        lim = [r for r in g if r["output_tokens"] not in ("", None) and r["output_limit"] not in ("", None)
               and float(r["output_tokens"]) >= float(r["output_limit"])]
        unknown = [r for r in bad if str(r["finish_reason"]).startswith("(")]
        bad = [r for r in bad if r not in unknown]
        outs = [float(r["output_tokens"]) for r in g if r["output_tokens"] not in ("", None)]
        table.append(dict(dataset=key[0], model=key[1], condition=key[2], k=key[3], order=key[4], calls=len(g),
                          questions=sum(int(r["questions"]) for r in g),
                          finish_reasons="; ".join(f"{k}={v}" for k, v in Counter(r["finish_reason"] for r in g).items()),
                          abnormal_finish_calls=len(bad), abnormal_finish_questions=sum(int(r["questions"]) for r in bad),
                          output_at_limit_calls=len(lim), output_limit=g[0]["output_limit"],
                          max_output_tokens_seen=max(outs) if outs else "",
                          calls_without_raw_finish_reason=len(unknown), source=g[0]["source"]))
        flagged += [dict(dataset=key[0], model=key[1], condition=key[2], k=key[3], order=key[4], call_id=r["call_id"],
                         finish_reason=r["finish_reason"], output_tokens=r["output_tokens"]) for r in bad + lim]
    not_checked = [
        dict(run="CC4D Argon k32 with / without video (8 conditions each)", reason="raw calls only on VM1; SSH to VM1 was "
             "not permitted in this session", secondary_evidence="docs/cc4d/new_experiment/q7.md: 'none truncated'"),
        dict(run="CC4D Argon reference (fs_argon_*: single / context 7, with / without video)",
             reason="raw calls only on VM1", secondary_evidence="results/cc4d_reference_v1 holds field scores only"),
        dict(run="HD-EPIC Argon reference control with video (single / context 3 / context 7)",
             reason="argon_context_full_20261029 keeps call hashes only, not the responses", secondary_evidence=""),
        dict(run="HD-EPIC Qwen3.5-122B with video, hdepic-dense-038 (37 calls)",
             reason="raw responses not in the local copy of the run", secondary_evidence="per_call.csv format_error=False"),
    ]
    return table, flagged, not_checked


# ----------------------------------------------------------------------------- S4
def s4():
    base = ROOT / "results/cc4d_answer_types_v1_gemini35_flash_lite_20261103"
    out = []
    for sub in ("runs", "runs_rerun"):
        for rj in sorted((base / sub).glob("*/run.json")):
            r = json.loads(rj.read_text())
            name = rj.parent.name
            k = re.search(r"_k(\d+)$", name)
            sess = r.get("sessions") or []
            starts = [s.get("started_at") for s in sess if s.get("started_at")]
            ends = [s.get("ended_at") or s.get("finished_at") for s in sess if s.get("ended_at") or s.get("finished_at")]
            out.append(dict(path=str(rj.parent.relative_to(ROOT)), run=name, experiment=r.get("experiment"),
                            k=int(k.group(1)) if k else "", order="reversed" if "_rev_" in name else "forward",
                            created_at=r.get("created_at"), first_session_start=min(starts) if starts else "",
                            last_session_end=max(ends) if ends else "", calls=r.get("num_calls"),
                            fields=r.get("num_fields"), model=r.get("model"),
                            generation=json.dumps(r.get("generation")), video=json.dumps(r.get("video"))[:200]))
    used = []
    for p in sorted((ROOT / "results").glob("paper_*.py")):
        t = p.read_text()
        used.append(dict(script=p.name, mentions_flash_lite_cc4d=("answer_types" in t or "cc4d_at" in t or
                                                                  ("lite" in t and "CC4D" in t and "cc4d_answer" in t))))
    return out, used


def main():
    write_csv(OUT / "s1_temperature.csv", s1())
    t, f, nc = s3()
    write_csv(OUT / "s3_truncation_by_run.csv", t)
    write_csv(OUT / "s3_truncated_calls.csv", f or [dict(note="no call with an abnormal finish reason or output at the limit")])
    write_csv(OUT / "s3_not_checked.csv", nc)
    runs, used = s4()
    write_csv(OUT / "s4_flash_lite_cc4d_runs.csv", runs)
    write_csv(OUT / "s4_paper_script_usage.csv", used)
    print("S3 runs:", len(t), "abnormal calls:", sum(r["abnormal_finish_calls"] for r in t),
          "at limit:", sum(r["output_at_limit_calls"] for r in t), "unknown:", sum(r["calls_without_raw_finish_reason"] for r in t))
    print("S4 runs:", len(runs), Counter(r["experiment"] for r in runs).most_common(5))
    print(used)


if __name__ == "__main__":
    run_item(main)
