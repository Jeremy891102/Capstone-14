"""Read-only extract of CC4D Qwen3-VL-32B k32 runs on VM2. Writes gzipped JSON to stdout only."""
import glob, gzip, json, os, sys
base = os.path.expanduser("~/cc4d_run")
out = {"runs": {}}
for d, pre, video in (("runs_qwen32", "k32", True), ("runs_qwen32_novideo", "k32nv", False)):
    for o in ("fwd", "rev"):
        for k in ("8", "16", "32", "all"):
            r = f"{base}/{d}/{pre}_{o}_k{k}"
            ev = sorted(glob.glob(f"{r}/evaluations/2*/field_scores.jsonl"))
            fs = [json.loads(x) for x in open(ev[-1])]
            calls = []
            for p in sorted(glob.glob(f"{r}/calls/*.json")):
                c = json.load(open(p))
                atts = []
                for a in c.get("attempts", []):
                    resp = {}
                    if a.get("response_file") and os.path.exists(f"{r}/{a['response_file']}"):
                        rr = json.load(open(f"{r}/{a['response_file']}")).get("response", {})
                        resp = {"finish_reason": rr.get("finish_reason"), "usage": rr.get("usage")}
                    atts.append({k2: a.get(k2) for k2 in ("attempt", "outcome", "latency_s", "started_at", "ended_at", "usage")} | resp)
                calls.append({"call_id": c["call_id"], "report_id": c["report_id"], "field_ids": c["field_ids"],
                              "status": c.get("status"), "final_attempt": c.get("final_attempt"), "attempts": atts})
            run = json.load(open(f"{r}/run.json"))
            out["runs"][f"{'video' if video else 'novideo'}|{o}|{k}"] = {
                "path": r, "evaluation": ev[-1], "generation": run.get("generation"), "model": run.get("model"),
                "provider_info": run.get("provider_info"),
                "fields": [{x: s.get(x) for x in ("call_id", "report_id", "field_id", "predicted", "target", "correct", "outcome", "detail")} | {"extra": s.get("extra")} for s in fs],
                "calls": calls}
sys.stdout.buffer.write(gzip.compress(json.dumps(out).encode()))
