# Qwen3.5-122B Gate 3 reliability audit

Final deliverable: [report.md](report.md) (Traditional Chinese, A–F conclusions and severity assessment). See [methods.md](methods.md) for denominators, provenance and limitations.

- B: final side-by-side [k8](B_k32_fwd_k8_comparison_final.csv) / [kall](B_k32_fwd_kall_comparison_final.csv). Original paired-duration statistics are retained; all-answer duration distributions are separately supplied.
- C/D: full template and processor renders/diffs in cpu_audit; per-setting comparison C_request_settings.json, checkpoint header audit cpu_audit/cpu_checkpoint_audit.json.
- E: E_selection.json, E_answer_pairs.json, E_agreement_by_field.csv, E_scoring.json.
- F: frozen F_selection.json/F_workload.json, F_summary.csv, F_step_type_accuracy.csv, F_scoring.json, per-model scored steps and matched-long-step comparisons.
- Validation: validation.json; each model completed100/100, zero format errors, all CPU/server input-token counts match. Maximum output length122B32tokens/32B22tokens; both servers stopped, all4GPUs free afterward.
- E driver: gpu_audit_E.py; F driver: gpu_audit_F.py. The F call cap8192 follows Argon single-step rather than Gate2 long-report4096; server/allocator follows Gate2, all outputs end naturally below4096. No model weights/videos/environments/runtime caches are committed.

Canonical original VM sources, preserved unchanged:
- /home/nyu-data/open_model_gates_20261125/qwen35_gate2_attempt6_20261128
- /home/nyu-data/open_model_gates_20261125/qwen35_gate3_20261128
- /home/nyu-data/open_model_gates_20261125/qwen35_gate3_resume_20261129
- /home/nyu-data/cc4d_run/runs_qwen32/k32_fwd_k8 and k32_fwd_kall

New VM experiment root:
- /home/nyu-data/open_model_gates_20261125/reliability_audit_20261129
- E_122B, F_122B, F_32B retain full requests/response audits, raw responses, launch/server logs and summaries.
- F_clips retains every oracle clip; no media deletion. Exact paths, source boundaries, ffmpeg argv and SHA256 are in F_workload.json.

The evidence folder contains expanded Gate2/Gate3/E/F response artifacts. gates_original.tgz preserves original Gate2/Gate3 evidence excluding runtime caches; 32B_baseline_snapshots_responses_scores.tgz preserves baseline snapshots, raw responses and field scoring. All raw response groups are below50MB and included in full. Historical reports retain historical statuses/next-step text for provenance; they are not current execution instructions.

No files deleted, weights downloaded, existing environments or completed source results modified. Source code SHA256 matches the four actual VM Gate2/Gate3/scoring scripts (evidence/configuration/remote_code_sha256.json).
