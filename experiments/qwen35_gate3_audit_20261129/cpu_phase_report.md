# Open-model gates — CPU phase and pending 122B load test

## Current status

- 122B official Int4 download **completed and verified** on the VM, revision `30cd92cba9707a9aba09d1e490ed4b66b78e9606`; one copy, resumable, SHA-256 verification per shard. No deletions.
- Both CPU non-thinking checks complete. Qwen3.8-27B **has not been downloaded** beyond processor/tokenizer/config/model card.
- Update2026-11-28: the prior queue finished, and 122B **Gate2 passed cleanly** on all three cases. See [Gate2 report](gate2_report_20261128.md). Final profile uses gpu_memory_utilization0.60 and expandable-segment allocation; production video settings are unchanged. GPUs are now free.
- Gate3 remains pending explicit user OK. No Qwen3.8 weights or deletions have been authorized.

## A — download reserve and non-thinking counts

Snapshot free space: **107,404,083,200 bytes**. Full pinned Int4 repository: **78,905,490,088 bytes**, including **78,864,326,320 bytes of weights**.

Remaining queue estimate: 4,043 field rows; longest observed row 11,222 bytes. Remaining compressed clip bytes sum to 2.217 GB even without reuse, or 0.994 GB with actual cache-key reuse. The queue saves JSON matrices, not decoded frames/checkpoints. Conservative allocation independently reviewed:

- **3 GB** temporary clips.
- **132.481 MB** output (32,768 bytes per remaining field).
- **67.519 MB** logs.
- **1.8 GB** incidental runtime/cache growth.
- Total queue reserve **5 GB**, plus **2 GB** separate environment/cache reserve.

Initial forecast: `107.404 − 78.905 − 5 − 2 = 21.499 GB`, exceeding the 15 GB minimum. The downloader rechecks projected free space before every chunk, accounting for actual files already written and preserving the same additional reserves. If insufficient, it stops and retains partial files; it never deletes anything. Completion at 2026-11-25 18:49:54 UTC: **26,597,965,824 bytes (26.598 GB) free**, or **19.598 GB after the additional 5+2 GB reserves**. All39 weight shards passed pinned LFS SHA256; all other files passed pinned SHA256/Git blob checks. Evidence: `download_verification_manifest.json`; live remote log `open_model_gates_20261125/download_parallel.log`. Repeated manual queue retries, changed encoding, or unrelated writers require a new estimate.

| Case | 32B recorded input | 122B Int4, non-thinking | Qwen3.8-27B, non-thinking | Fits input + 4,096 output within 262,144? |
|---|---:|---:|---:|---|
| A: `k32_fwd_kall / cc4d-28_42::batch=1` | 242,872 | **243,069** | **243,069** | Yes |
| B/C: `k32_fwd_kall / cc4d-23_26::batch=1` | 218,109 | **218,382** | **218,382** | Yes |
| D: HD-EPIC `hdepic-dense-076::batch=1`, k32 | 216,063 | **216,204** | **216,204** | Yes |

Each CPU template uses `chat_template_kwargs={enable_thinking:false}`. Both models produce identical input IDs for these cases. Tokenization and IDs run on CPU; full original frame dimensions run through the processor with allocation-free meta pixel tensors. Real CPU pixel processing verifies each of the three geometries for both models. No model weights or GPU inference were needed for token counts.

Production settings are unchanged: CC4D 2 fps, max_height 352, video_token_budget 230000, use_time_range=true, all frames; HF pixel cap override longest_edge=600000000 / shortest_edge=4096 and cap_pixels_per_frame=false. HD-EPIC remains 2 fps, 480×480, all frames, no resize.

Both processors retain patch16 / merge2 / temporal2, so chosen CC4D heights remain **352 for A / 288 for B-C**. Video tokens remain 227,480 / 196,704 / 199,350. The existing duration/16:9 formula works for these calls but is approximate: B-C's actual count is 144 above its estimate. A strict budget should use actual frame count and HF-aligned dimensions; don't silently use the checkpoint's smaller default pixel cap.

## B — Qwen3.8-27B Gate 1

Official checkpoint: [Qwen/Qwen3.8-27B](https://huggingface.co/Qwen/Qwen3.8-27B), revision `37561816e66b5b9153b1b64c10968c18c1e6f4a0`. Config architecture is `Qwen3_5ForConditionalGeneration`, model_type `qwen3_5`; native vision/video support and explicit non-thinking mode are documented in the model card.

Config facts: **64 layers = 48 linear + 16 full-attention**, full attention every fourth layer; **4 KV heads**, head_dim **256**, 24 query heads, hidden_size **5120**, dense FFN intermediate **17408**. Native max_position_embeddings **262144**. Vision: 27 layers, width1152, intermediate4304, 16 heads, patch16/merge2/temporal2; output width5120. One MTP layer is configured; no speculative decoding is planned. `output_gate_type=swish` is handled as SiLU in installed vLLM's GDN code.

The [official vLLM recipe](https://recipes.vllm.ai/Qwen/Qwen3.8-27B) states **vLLM >=0.17.0 and Transformers >=5.8.0**; its demonstrated serving configurations should not be mistaken for a GPU validation of our videos. Our isolated CPU check uses **Transformers5.20.2, Python3.12.4, torch2.15.0, torchvision0.29.2, tokenizers0.23.3, NumPy2.5.4**. Future VM tests are pinned to **vLLM0.33.0 / Transformers5.20.2 / torch2.14.0 / Python3.12.16**, in a separate environment per model. Each owns a private vLLM/Transformers copy and reuses existing dependency files read-only; active environments are untouched. Runtime loading remains Gate 2 work.

BF16 weights: **55,563,006,776 bytes = 55.563 GB (18 shards)**. Whole repository: **55.586 GB**. It cannot coexist with 122B under the current free-space constraint plus 15 GB reserve. After 122B Gate 2 → approved Gate 3, the straightforward plan is to request permission to remove the **78.905 GB 122B copy**, then download Qwen3.8-27B; this restores roughly 50 GB free after the 27B download, depending on intervening output/cache growth. No removal is authorized now.

Other existing large items were listed only: Qwen3-VL-8B ~17 GiB, Qwen3.5-397B Int4 ~220 GiB, old Qwen3.8 Flash-Next caches ~96/182 GiB. The latter are **not Qwen3.8-27B weights**. Any deletion needs explicit approval and a current usage check; 8B alone would not free enough to retain 122B alongside BF16 27B plus the reserve.

## Official Qwen3.8 MoE alternatives — report only

[Qwen3.8-Flash-Next](https://huggingface.co/Qwen/Qwen3.8-Flash-Next) **does have open weights and native vision/video support**. Its card specifies **125B core / 6B activated, plus 51B n-gram embeddings and 4B MTP** (~180B total). Architecture `Qwen4ExpForConditionalGeneration`, 48 hybrid layers: 36 linear and 12 sparse-attention layers, with a vision tower. Native context262144.

- BF16: **360,000,192,888 bytes = **360.000 GB**, 131 shards; revision `812d96e10a0dd82b69d749e68693698cf6c36daa`.
- Official FP8: **185,523,317,458 bytes = **185.523 GB**, 131 shards; revision `7fb48d708ca6cd8eeed8f4db0433be18af96984f`.

The official org query returned these plus 27B/BF16+FP8 and the 2.4T family; the 2.4T is outside the requested ~100–200B range. No Flash-Next weights were downloaded or tested by this task.

## Gate 2 protocol and Gate 3 boundary

Supervisor: `/home/nyu-data/open_model_gates_20261125/gate2_122b.py`. The initial attempt is preserved under `.../qwen35_gate2/`; the final clean pass is `.../qwen35_gate2_attempt6_20261128/` with local evidence in `gate2_results_20261128/attempt6/`.

The guard verifies all five START/END stage pairs for the **latest** attention-queue invocation, no attention process remains, and all four GPUs have <=1% utilization and <=1 GiB used, with **zero GPU compute processes**. It repeats the checks after media preparation immediately before starting its own server. It never stops another job. A/B media is rebuilt with the existing production LocalMedia helper; source video, helper, ffmpeg and output hashes are sealed. D reuses and verifies the canonical clip SHA. No temporary files are deleted.

Server: **TP4, max_model_len262144**, final GPU-memory-utilization0.60, expandable_segments=True/garbage_collection_threshold0.75, max_num_seqs1, max_num_batched_tokens8192, eager, skip multimodal profiling, official moe_wna16 quantization; all-frame and pixel overrides retained. Every request includes `chat_template_kwargs.enable_thinking=false`; D max_tokens2048, A/B-C4096, temperature0, JSON object response, same original system/user prompts.

Pass requires no OOM, finish_reason=stop, raw valid JSON with every required field, no `<think>` or nonempty reasoning content, and recorded input usage equal to CPU count. Report per-case latency and device-memory peaks for all four cards (NVML sampled100ms, including weights/KV/workspaces). Raw responses/failures and launch settings are retained. It stops after Gate 2 and terminates only its own test server.

**Gate 3 is not started.** After the user's OK, run the exact forward k8/kall snapshots (452/64 calls), retain full production video settings and non-thinking mode, then reconstruct performed-step `stepNN_correct` scoring. Report says-correct rate and balanced accuracy with 95% recording-bootstrap CIs, using the established oracle-order scoring convention. Primary scoring freezes the same 951-step intersection: 411 correct / 540 incorrect across 64 recordings; this reproduces 32B k8/kall balanced accuracy53.542%/51.494% and says-correct63.617%/88.223%. The unintersected performed set has952 steps; only cc4d-18_101/step09_correct (targettrue) lies outside the oracle intersection. Also report all952 as a supplement, without changing any model input. Evidence: scoring_comparability_locked.json. The requested 32B/Argon numbers are reference values supplied by the user, not new measurements from these models.
