# Qwen3.5-122B-A10B GPTQ-Int4 — Gate 2

**PASS — final profile completed D → A → B/C on 2026-11-28. Gate 3 has not started.**

| Case / call_id | Input tokens | Output tokens | Latency (s) | Peak GiB, GPU0 / GPU1 / GPU2 / GPU3 | Result |
|---|---:|---:|---:|---|---|
| D / hdepic-dense-076::batch=1 |216204|413|126.87|63.82 /63.82 /63.82 /63.82|PASS|
| A / cc4d-28_42::batch=1 |243069|590|154.83|65.97 /65.97 /65.97 /65.97|PASS|
| B/C / cc4d-23_26::batch=1 |218382|844|168.63|65.97 /65.97 /65.97 /65.97|PASS|

Every response: finish_reason=stop, raw valid JSON, all expected field IDs and no extras, no `<think>` or reasoning content. Recorded input tokens exactly match the CPU non-thinking counts. Full server log audit: **zero OOM, traceback, or ERROR lines**. Sampling errors: none. Server startup185.03s, separate from per-call latency.

Final launch uses **gpu_memory_utilization0.60** and **PYTORCH_ALLOC_CONF=expandable_segments:True,garbage_collection_threshold:0.75** (same value in legacy PYTORCH_CUDA_ALLOC_CONF). The earlier OOMs were resolved without reducing production video settings. After shutdown, GPUs0–3 each0MiB/0%, no compute PIDs; disk free26,067,701,760bytes. Evidence: `gate2_results_20261128/attempt6/{summary.json,strict_audit.json,launch.json,server.log,case_*}`; full driver `gate2_122b_attempt6_20261128.py`.

The previous attention queue finished successfully at 2026-11-26 04:31:52 UTC. Before each test, the guard verified all four A100 80GB GPUs idle with no compute processes. Only this task’s test servers were started and stopped. No old environment, queue, video settings, or files were changed/deleted.

## Preserved attempts

- Initial attempt: D rejected before inference because vLLM requires `--trust-request-mm-kwargs` for per-request production pixel overrides. Added that flag to the private localhost server.
- Attempt 2, utilization 0.85: D failed with a vision-encoder CUDA OOM (GPU 2 requested 1.71 GiB with 1.70 GiB free); A/B-C not run.
- Attempt 3, utilization 0.70: D/A/B-C all completed with exact CPU token counts, stop, valid JSON, every field ID, and no thinking. Latencies 128.184 / 155.560 / 168.868 seconds; peaks 74.884 / 79.440 / 78.802 GiB on each card. A logged four recoverable CUDA allocator OOM warnings, so this is **not a clean no-OOM pass** despite successful HTTP responses.
- Attempt 4, utilization 0.60: all three requests completed, but A again logged four recoverable allocator OOM warnings. D/A/B-C latency126.889/157.543/169.991s; peaks66.956/79.196/64.909GiB per card. Not a clean pass.
- Attempt 5: utilization0.60 plus `PYTORCH_ALLOC_CONF=garbage_collection_threshold:0.75`, proactively reclaiming unused allocator blocks. Same media, context and BF16 KV. All requests completed, but A retained four allocator OOM warnings; not a clean pass. D125.534s/66.956GiB, A154.278s/79.196GiB. This allocator setting follows [PyTorch documentation](https://docs.pytorch.org/docs/stable/notes/cuda.html).

- Attempt 6: same0.60 plus `expandable_segments:True,garbage_collection_threshold:0.75` (both allocator environment-variable names), full D → A → B/C sequence passed cleanly; see final results above. A peak fell from79.196 to65.972GiB. All earlier failures and responses remain preserved.

## Fixed settings

Official checkpoint revision `30cd92cba9707a9aba09d1e490ed4b66b78e9606`. Separate environment: vLLM 0.33.0, Transformers 5.20.2, Torch 2.14.0+cu130, Python 3.12.16. TP4, max_model_len 262144, BF16 KV (`auto`), max_num_seqs 1, max_num_batched_tokens 8192, eager, skip-mm-profiling, moe_wna16, limit-mm-per-prompt image=0/video=1. Request enable_thinking=false, temperature=0, JSON object; D max_tokens=2048, A/B-C=4096.

CC4D remains fps2, max_height352, video_token_budget230000, explicit time range, all frames; sealed production clips A2068 frames at626×352, B/C2731 at512×288. Processor pixel overrides longest_edge600000000/shortest_edge4096, cap_pixels_per_frame=false, do_sample_frames=false, max_frames100000. HD-EPIC D remains1772 frames at480×480, fps2, no resize.

Input counts: D216204, A243069, B/C218382. All match the offline non-thinking processor counts. Smaller gpu_memory_utilization changes the preallocated KV pool, not video sampling, resolution, token budget, context limit, weights, or KV dtype.

Device peaks are NVML used memory sampled every100ms, including weights, KV allocation and workspaces. Latency is one complete client request, excluding server startup and video preparation. Gate 2 validates capacity and output structure; answer-collapse evaluation remains Gate 3.

## Next authorization boundary

After a clean Gate 2 report, request user OK for Gate 3: CC4D forward k8 (452 calls) and kall (64 calls), same frozen data; says-correct rate and balanced accuracy with recording-bootstrap95% CIs, primary951-step comparable set and supplemental952-step set. No Gate3 or Qwen3.8 weight download is authorized yet.
