# Qwen3.5-122B-A10B GPTQ-Int4 — Gate3

Completed452 forwardk8 calls and64 forwardkall calls with unchanged production video settings and enable_thinking=false. Primary scoring:951 performed steps (411true/540false),64 recordings.

| Model | k | Says-correct % (95% CI) | Balanced accuracy % (95% CI) |
|---|---|---:|---:|
| 32B | 8 | 63.62 [58.96, 68.15] | 53.54 [50.44, 56.64] |
| 32B | all | 88.22 [81.72, 93.51] | 51.49 [49.21, 53.66] |
| 122B | 8 | 87.28 [84.04, 90.25] | 49.96 [47.55, 52.35] |
| 122B | all | 88.75 [81.88, 94.12] | 50.69 [48.74, 52.74] |

Truth says-correct43.22%. Argon user-provided references: balanced accuracy69.3% (k8)/67.9% (kall), says-correct~44% at kall; these are references, not new measurements.

CIs:2000 recording resamples with replacement, seed20261124; each draw includes every performed step in each sampled recording. Non-boolean/abstention answers (including allowed not_visible) count as wrong, with counts in scoring.json. Extra response keys are preserved and reported separately; only requested fields are scored. Supplementary all952-performed-step results are also in scoring.json. CIs are recomputed with the same paired recording draws for these metrics; legacy mean estimates are reproduced exactly.

The comparison tests whether full-report responses collapse toward default answers. Capacity/JSON success alone does not establish answer quality.

Runtime: TP4, max_model_len262144, gpu_memory_utilization0.60, max_num_seqs1, max_num_batched_tokens8192, BF16 KV, eager, expandable_segments:True and garbage_collection_threshold0.75. Official pinned GPTQ-Int4 weights; separate environment. No production sampling/resolution/budget reductions.

Evidence: raw responses and request audits in each run/responses, frozen requests/config/reports in snapshot, reconstructed performed_step_scores.jsonl, full server.log/launch.json/summary.json, and scoring.json.

No deletions or Qwen3.8 weights were authorized. Next step requires explicit disk-cleanup approval before the27B download.
