# 122B Gate3 — partial status2026-11-29

**Forward k8 completed452/452.** Primary951 performed steps,64 recordings, truth411correct/540wrong.

- Says-correct87.28% (95% recording-bootstrap CI84.04–90.25), versus truth43.22% and32B63.62%.
- Balanced accuracy49.96% (CI47.55–52.35), versus32B53.54% and user-provided Argon69.3%.
- Nineteen primary performed-step answers were allowed `not_visible`; counted as incorrect, consistent with the original scorer. Supplementary952 set has20 such answers.

The122B k8 result remains strongly biased toward saying correct; it does not demonstrate the desired quality improvement. No complete kall result yet.

Original run stopped at overallcall483, kall31/64, because cc4d-18_101 returned one extra key step09_duration. It had finish_reason=stop, validJSON, all required fields, no thinking, and exact input usage. All original483 responses, failedsummary and rawlogs are preserved unchanged. No OOM/traceback was recorded; GPUs were free afterward.

The no-extra-key fail-stop was stricter than the user’s stated criterion and baseline scoring. A separate continuation retains first responses, flags extras explicitly, and scores only requested fields. It does not regenerate the failed-format response or any completed call. Original validation status is retained in original_strict_passed in the continuation copy. Only33 remaining kallcalls run. New OUT /home/nyu-data/open_model_gates_20261125/qwen35_gate3_resume_20261129; driverPID2153157, CPUevaluationPID2153158. Production video/262144/TP4/nonthinking/allocator settings unchanged; no deletions or27Bdownloads.

Evidence: gate3_results_20261128/k8_completed_scoring.json. Final combined scoring/report pending continuation completion.
