"""Read-only: compact per-call records of the Qwen3-VL-32B HD-EPIC with-video calls (HF + vLLM). gz JSON to stdout."""
import glob, gzip, json, os, sys
out = []
for d in ("qwen32b_baseline_20261107", "qwen32b_accelerated_baseline_20261109"):
    for p in glob.glob(os.path.expanduser(f"~/Capstone-14/outputs/{d}/k*/calls/*.json")):
        c = json.load(open(p))
        cfg = c.get("config") if isinstance(c.get("config"), dict) else {}
        out.append(dict(dir=d, file=os.path.relpath(p, os.path.expanduser("~/Capstone-14/outputs")),
                        call_id=(c.get("source_request") or {}).get("call_id") or c.get("call_id"),
                        status=c.get("status"), backend=c.get("backend", "hf"), gpu=c.get("gpu"),
                        placement=cfg.get("placement"), max_new_tokens=cfg.get("max_new_tokens"),
                        sampling=c.get("sampling"), prompt_tokens=c.get("prompt_tokens"),
                        completion_tokens=c.get("completion_tokens"), num_cached_tokens=c.get("num_cached_tokens"),
                        inference_s=c.get("inference_s"), total_call_s=c.get("total_call_s"),
                        finish_reason=c.get("finish_reason"), output_limit_reached=c.get("output_limit_reached"),
                        identity=c.get("identity")))
sys.stdout.buffer.write(gzip.compress(json.dumps(out).encode()))
