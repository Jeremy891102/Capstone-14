# Predicting-position attention rerun

Completed 26 November 2026 on the four-A100 VM. This is a teacher-forced re-score of saved Qwen3-VL-32B prompts, clips, and responses; it made no new model-generation calls. It adds attention measured at the token positions that predict each answer, while retaining the original answer-value-token measure.

## Completion and validation

- Five runs completed: forward `k=8`, forward `k=all` classes A and B, and reversed `k=all` classes A and B.
- All **6,779 expected fields** are present: 1,101 + 1,101 + 1,738 + 1,101 + 1,738. The initial eight-field `k=8` smoke output was resumed and skipped, not duplicated.
- Every row contains both `attention` (original measure) and `attention_pred` (predicting-position measure). Saved prompt-token counts match the recorded input-token counts in all rows.
- Offline audit against the frozen field types and real tokenizer: **2,230/2,230 bool fields (100%)** have a predicting position whose decoded token ends in `:`. No bool fields were uncheckable. See `logs/full_bool_position_audit.txt`.
- Accuracy results were not regenerated; existing Section 3.3 accuracy values remain unchanged.

## Main findings

Bootstrap intervals below are percentile 95% CIs, resampling recordings (500 resamples, seed 0). Attention values and slopes are in percentage points. “Slope” means change per doubling of question position.

### Section 3.1: position trends

| Measure | Statistic | Original value-token measure | Predicting-position measure | New − original |
|---|---|---:|---:|---:|
| Raw video | Mean | 11.26 [10.74, 11.63] | 11.45 [10.95, 11.81] | +0.19 [+0.17, +0.22] |
| Raw video | Slope / doubling | −0.033 [−0.044, −0.023] | −0.008 [−0.017, +0.001] | +0.025 [+0.020, +0.031] |
| Prompt | Mean | 29.63 [28.85, 30.35] | 28.91 [28.20, 29.55] | −0.72 [−0.80, −0.64] |
| Prompt | Slope / doubling | +0.828 [+0.777, +0.876] | +0.805 [+0.757, +0.853] | −0.022 [−0.038, −0.007] |
| Prompt text (region share) | Mean | 21.78 [21.48, 22.08] | 23.43 [23.15, 23.72] | +1.65 [+1.59, +1.71] |
| Prompt text (region share) | Slope / doubling | −1.329 [−1.374, −1.287] | −1.353 [−1.396, −1.313] | −0.024 [−0.040, −0.008] |
| Late layers | Mean | 51.78 [49.65, 53.85] | 49.35 [47.32, 51.22] | −2.43 [−2.64, −2.23] |
| Late layers | Slope / doubling | +0.297 [+0.220, +0.384] | +0.647 [+0.579, +0.723] | +0.350 [+0.320, +0.377] |
| Sink | Mean | 38.49 [38.09, 38.90] | 39.58 [39.21, 39.99] | +1.09 [+1.04, +1.14] |
| Sink | Slope / doubling | −0.543 [−0.572, −0.519] | −0.312 [−0.332, −0.293] | +0.231 [+0.213, +0.250] |
| Earlier answers | Mean | 28.47 [28.32, 28.61] | 25.54 [25.41, 25.67] | −2.93 [−3.04, −2.84] |
| Earlier answers | Slope / doubling | +1.906 [+1.848, +1.959] | +1.673 [+1.628, +1.720] | −0.232 [−0.265, −0.192] |

“Prompt text (region share)” is the attention share of the remaining prompt tokens (including timestamps and questions), whereas “Prompt” is video ÷ (video + prompt text), averaged over layers. The four regions follow the disjoint masks in `scripts/qwen_attention.py`: video, prompt before the first video token (sink), remaining prompt, and response tokens (earlier answers under causal attention).

The supplement uses all 5,678 `k=all` rows across 54 recordings (classes A+B, forward and reverse). Slopes regress question-demeaned attention on question-demeaned log2(index + 1), exactly as in the original analysis. Each supplement starts its recording-bootstrap stream at seed 0 (500 draws); original/new/difference share each draw, with percentile 95% CIs. The script also reproduces every existing Section 3.1 estimate and CI within 1e-10 pp before writing new files.

Partition checks cover all 6,779 raw rows, both measures, every layer: nonnegative finite shares sum to 100% within 0.000209 pp (tolerance 0.001 pp), without renormalization. Across the four regions, original/new Mean sums are 100.000008273 / 100.000008792%; Slope sums are −0.000000255 / −0.000000080 pp per doubling, respectively. Full residuals are in `prompt_text_checks.txt`.

The main measurement correction strengthens the positive late-layer position slope (about +0.65 rather than +0.30 pp per position doubling). The raw video-attention slope is near zero under predicting positions, and its interval includes zero. The prompt-relative attention trend remains positive.

### Section 3.2: same first eight questions, `k=8` vs `k=all`

The 184 questions are matched by report and position (23 reports). Entries are `k=8 − k=all`, percentage points, with 95% CIs.

| Group | Measure | Original measure | Predicting-position measure | Change in gap |
|---|---|---:|---:|---:|
| All | Raw video | +1.21 [+0.96, +1.47] | +1.35 [+1.11, +1.61] | +0.15 [+0.10, +0.20] |
| All | Prompt | +3.07 [+2.43, +3.72] | +3.54 [+2.92, +4.12] | +0.47 [+0.36, +0.59] |
| All | Prompt text (region share) | −1.18 [−1.58, −0.79] | −1.60 [−2.00, −1.19] | −0.43 [−0.51, −0.34] |
| All | Late layers | +13.13 [+10.65, +15.52] | +13.12 [+10.87, +15.33] | −0.01 [−0.39, +0.35] |
| Bool | Late layers | +13.03 [+10.31, +15.41] | +11.91 [+9.69, +13.87] | −1.12 [−1.83, −0.32] |
| Multi-choice | Late layers | +11.00 [+7.85, +13.38] | +11.84 [+8.73, +14.56] | +0.84 [−0.27, +1.80] |
| Seconds | Late layers | +13.88 [+11.47, +16.18] | +14.92 [+12.43, +17.20] | +1.03 [+0.72, +1.47] |
| Identical answers, all | Late layers | +12.43 [+9.25, +15.15] | +11.91 [+9.23, +14.29] | −0.52 [−1.03, +0.04] |
| Identical answers, bool | Late layers | +12.37 [+9.47, +15.41] | +11.46 [+9.29, +13.74] | −0.91 [−1.78, +0.03] |

The prompt-text supplement uses the same 184 matched positions and 23 recording clusters, with paired recording bootstrap (500 draws, seed 0). It is saved separately in `section32_prompt_text.csv`; answer-type and identical-answer subsets require metadata outside the raw attention files and are not supplemented here.

The overall late-layer `k=8` versus `k=all` gap is essentially unchanged by moving to predicting positions. The bool-only gap is about 1.1 pp smaller; the CI for that change excludes zero. Full answer-type and identical-answer tables are in `section32_old_new.csv` and `logs/paired_old_new.txt`.

## Figures and files

- `figs_value/`: figures using the original measure.
- `figs_pred/`: corresponding figures using predicting positions.
- `raw/*.jsonl.gz`: five completed rerun outputs; each field row contains both measures.
- `section31_old_new.csv`, `section32_old_new.csv`: detailed numerical comparisons.
- `logs/`: per-run logs, queue log, analyses, and bool-position audit.
- `verify_bool_positions.py`: offline verifier for bool decision-token alignment.

## Reproduction

The rerun used the original saved Qwen requests/responses and clip inputs on `nyu-data@132.196.14.114`, with the same model/tokenizer and settings as the original probe. No generation was performed. The local result directory mirrors VM output directory `~/cc4d_run/attn_pred_results/`.

The paired comparison was computed on the VM, where the original run responses are available. From the repository root on that VM:

```bash
python results/cc4d_attention_predicting_compare.py \
  ~/cc4d_run/attn_pred \
  ~/cc4d_run/rows_qwen32.json.gz \
  ~/cc4d_run/runs_qwen32 \
  --out ~/cc4d_run/attn_pred_results
```

On the VM, the analysis script was staged at `/tmp/cc4d_attention_predicting_compare.py` and the equivalent command used that path. Its five input attention files are in `~/cc4d_run/attn_pred/`; the response runs needed for Section 3.2 are `~/cc4d_run/runs_qwen32/k32_fwd_k8` and `~/cc4d_run/runs_qwen32/k32_fwd_kall`.

The VM queue log is archived as `logs/attn_pred_queue_20261125.log`; individual logs identify each run. Output names are `k32_fwd_k8.jsonl.gz`, `k32_fwd_kall.jsonl.gz`, `k32_fwd_kall_B.jsonl.gz`, `k32_rev_kall.jsonl.gz`, and `k32_rev_kall_B.jsonl.gz`.

### CPU-only prompt-text supplement

```bash
OPENBLAS_NUM_THREADS=1 python results/cc4d_attention_predicting_positions_20261126/analyze_prompt_text.py
```

Reads attention data only from the five existing `raw/*.jsonl.gz` files; uses existing CSVs for schema and numerical verification. Writes `section31_prompt_text.csv`, `section32_prompt_text.csv`, and `prompt_text_checks.txt`, preserving existing result CSVs. Requires Python 3.10+ and NumPy; no model, tokenizer, GPU, or saved response files are needed.
