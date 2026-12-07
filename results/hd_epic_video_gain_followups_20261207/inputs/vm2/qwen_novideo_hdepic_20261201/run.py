"""HD-EPIC no-video control for Qwen3-VL-8B/32B: the frozen baseline prompts with the video removed.

Same system/user text, chat template, greedy sampling (max 2048, seed 20261103) and frozen
score_answer as the with-video baselines. Deviations: vLLM for both models (8B baseline was HF),
and all calls batched in one generate (inputs are short text). Usage: run.py {8b,32b} OUT_DIR
"""
import os, sys, json, gzip, time, importlib.util
from pathlib import Path
os.environ.setdefault("QWEN_GPU_COUNT", "4")
B = Path("/home/nyu-data/Capstone-14/outputs/qwen32b_baseline_20261107")
MODELS = {"8b": "/home/nyu-data/models/Qwen3-VL-8B-Instruct", "32b": "/home/nyu-data/models/Qwen3-VL-32B-Instruct"}

def main():
    name, out = sys.argv[1], Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=False)

    sys.path.insert(0, str(B)); sys.path.insert(0, str(B.parent.parent / "src"))
    spec = importlib.util.spec_from_file_location("frozen_worker", B / "worker.py")
    worker = importlib.util.module_from_spec(spec); spec.loader.exec_module(worker)

    rows, gts = [], {}
    for k in (1, 4, 8, 16, 32):
        for l in open(B / f"k{k}/ground_truth.jsonl"):
            g = json.loads(l); gts[(g["report_id"], g["field_id"])] = g["target"]
        for l in open(B / f"k{k}/source_requests.jsonl"):
            rows.append((k, json.loads(l)["request"]))
    targets = {(q["report_id"], f) for k, q in rows if k == 8 for f in q["field_ids"]}
    rows = [(k, q) for k, q in rows if k > 1 or (q["report_id"], q["field_ids"][0]) in targets]
    assert len(targets) == 2336 and len(rows) == 2336 + 584 + 292 + 146 + 73, len(rows)
    for k in (4, 8, 16, 32):
        assert {(q["report_id"], f) for kk, q in rows if kk == k for f in q["field_ids"]} == targets

    from transformers import AutoProcessor
    from vllm import LLM, SamplingParams
    proc = AutoProcessor.from_pretrained(MODELS[name])
    prompts = [proc.apply_chat_template([{"role": "system", "content": q["system"]},
                                         {"role": "user", "content": [{"type": "text", "text": q["user"]}]}],
                                        tokenize=False, add_generation_prompt=True) for _, q in rows]
    assert not any("<|vision_start|>" in p for p in prompts)
    params = SamplingParams(temperature=0, top_p=1, top_k=-1, repetition_penalty=1, max_tokens=2048, seed=20261103)
    llm = LLM(model=MODELS[name], tensor_parallel_size=4, dtype="bfloat16", max_model_len=16384,
              gpu_memory_utilization=0.8, seed=20261103, limit_mm_per_prompt={"image": 0, "video": 0})
    t = time.time(); res = llm.generate(prompts, params); wall = time.time() - t

    with gzip.open(out / "calls.jsonl.gz", "wt") as f:
        for (k, q), p, r in zip(rows, prompts, res):
            o = r.outputs[0]
            sc = worker.score_answer(o.text, q["field_ids"], {fid: gts[(q["report_id"], fid)] for fid in q["field_ids"]})
            f.write(json.dumps(dict(batch_size=k, call_id=q["call_id"], report_id=q["report_id"], field_ids=q["field_ids"],
                                    prompt=p, answer=o.text, finish_reason=o.finish_reason,
                                    prompt_tokens=len(r.prompt_token_ids), completion_tokens=len(o.token_ids), scoring=sc)) + "\n")
    (out / "run.json").write_text(json.dumps(dict(model=MODELS[name], calls=len(rows), generate_wall_s=wall,
                                                  finished_unix=time.time()), indent=2))
    print("done", name, len(rows), f"{wall:.0f}s", flush=True)


if __name__ == "__main__":
    main()
