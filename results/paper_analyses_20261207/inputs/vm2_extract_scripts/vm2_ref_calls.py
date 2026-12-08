"""Read-only: per-call finish reason, tokens and latency of the CC4D reference runs of Qwen3-VL-32B on VM2.
gz JSON to stdout."""
import glob, gzip, json, os, sys
out = []
for d in ("runs_ref", "runs_nonv"):
    for r in sorted(glob.glob(os.path.expanduser(f"~/cc4d_run/{d}/ref_qwen_*"))):
        run = json.load(open(f"{r}/run.json"))
        for p in sorted(glob.glob(f"{r}/calls/*.json")):
            c = json.load(open(p))
            a = [x for x in c.get("attempts", []) if x.get("attempt") == c.get("final_attempt")]
            a = a[0] if a else {}
            resp = {}
            if a.get("response_file") and os.path.exists(f"{r}/{a['response_file']}"):
                rr = json.load(open(f"{r}/{a['response_file']}")).get("response", {})
                resp = {"finish_reason": rr.get("finish_reason"), "usage": rr.get("usage")}
            out.append(dict(run=os.path.relpath(r, os.path.expanduser("~/cc4d_run")), call_id=c["call_id"],
                            report_id=c["report_id"], questions=len(c["field_ids"]), status=c.get("status"),
                            latency_s=a.get("latency_s"), generation=run.get("generation"), **resp))
sys.stdout.buffer.write(gzip.compress(json.dumps(out).encode()))
