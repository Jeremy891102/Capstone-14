# Inputs

Everything here was read from existing records on 2026-12-07/08. Nothing on VM2 or in any existing result folder was changed.

## Copied or extracted into this folder

| file | origin | sha256 |
|---|---|---|
| `vm2/vm2_cc4d_qwen32.json.gz` | VM2 `~/cc4d_run/runs_qwen32/k32_{fwd,rev}_k{8,16,32,all}` and `runs_qwen32_novideo/k32nv_*`: latest `evaluations/*/field_scores.jsonl`, `calls/*.json`, the response files' `finish_reason`/`usage`, `run.json` generation/provider. Script: `vm2_extract_scripts/vm2_extract_cc4d.py` | `17e8a82bc843271752e1ab522679f7dea3a07dae18a6cd1f41534a510e005662` |
| `vm2/vm2_attn_tokens.json.gz` | VM2 `~/cc4d_run/runs_qwen32/k32_{fwd_k8,fwd_kall,rev_kall}`: final-attempt response texts re-tokenized on the CPU with `~/models/Qwen3-VL-32B-Instruct/tokenizer.json` (`tokenizers`, env `~/envs/vllm-cc4d`). Only token positions are kept. Script: `vm2_extract_scripts/vm2_attn_tokens.py` | `e45704243632ced772aeb9165231addb7fb623ad8bc3f8ee9628feab495ea96a` |
| `vm2/vm2_hd32.json.gz` | VM2 `~/Capstone-14/outputs/qwen32b_baseline_20261107/k*/calls/*.json` (HF) and `qwen32b_accelerated_baseline_20261109/k*/calls/*.json` (vLLM): GPUs, placement, timing, finish reason, output-limit flag. Script: `vm2_extract_scripts/vm2_hd32.py` | `d0212a8e81bdfb0c854f512f773884800bed15755726a48932c139480c466439` |
| `vm2/vm2_cc4d_ref_calls.json.gz` | VM2 `~/cc4d_run/runs_ref/ref_qwen_*` and `runs_nonv/ref_qwen_nonv_*`: per-call finish reason, usage, latency. Script: `vm2_extract_scripts/vm2_ref_calls.py` | `3f3f629901ff11cb4c9f84aac75c0f46d4d6c8bc2172d30bd3d38d47b0c28ad9` |
| `local/cc4d_k32_v1_fwd/ground_truth.jsonl` | `/Users/jeremy/Documents/ChatGPT/Capstone/argon_oracle/data/cc4d_k32_v1/fwd/ground_truth.jsonl` (gitignored data). Equal to the VM2 targets of both orders for all 3,417 fields. | `6da01eaf2b92da8ba786ac6041d9e8caa5909f180921752ee98ddcd5589305f7` |
| `local/vertex_argon_full_size{1,4,8,16,32}_*/per_call.csv`, `summary.json` | `/Users/jeremy/Documents/Codex/2026-10-06/git/outputs/<same folder>/` (the five Vertex runs behind the Argon HD-EPIC with-video baseline). The size8 and size32 copies are byte-identical to the follow-ups' copies. | see below |

The extraction scripts were piped over SSH (`ssh ... 'python3 -' < script > file`). They only read files and write to stdout. VM2 was unreachable for a while on 2026-12-08 (connection refused). It came back later, and no extraction was partial.

Hashes of the Argon per-call copies: size1 `494a31f5…`, size4 `019bbefb…`, size8 `eefa42f7…`, size16 `78f97462…`, size32 `e086fd2c…` (per_call.csv). The full digests are printed by `shasum -a 256 inputs/local/*/*`.

## Read in place (not copied)

- **Git, pushed commits:**
  - Argon no-video, `bcba0e8b`: calls, historical k=1 calls, paired CSVs, inputs, and the reference control CSV.
  - Qwen3.5-122B, `19a3b4a7`: per_call.csv and per_field.csv.
  - Flash-Lite no-video, `330e29e6`: responses.
  - The four-model per_field.csv on `origin/docs/hd-epic-four-model-baseline-20261110`.
  - The attention raw files on `origin/probe-predicting-positions` (`1285aca5`).
- **This branch:**
  - `results/cc4d_k32_v1_*/rows.json.gz`, `results/cc4d_reference_v1/*`, `data/cc4d_dense_v1/`.
  - `results/hd_epic_q40_v1_gemini35_flash_lite_20261020/`, `results/hd_epic_video_gain_followups_20261207/` (loaders imported, inputs reused), `results/model_settings_audit_20261207/settings.csv`.
  - The original paper scripts `results/paper_*.py`.
- **Local only:**
  - `/Users/jeremy/Documents/ChatGPT/Radcat/qwen35-122b-hdepic-ksweep-20261130/repository/experiments/qwen35_122b_hdepic_ksweep_20261130/full/calls/`. These are the 122B raw responses; hdepic-dense-038 with video is missing.
  - `/Users/jeremy/Documents/Codex/2026-10-06/git/outputs/argon_reference_novideo_full73_20261112/execution_20261112/calls/`, used for S3.
- **Prices (#14):** read on 2026-12-08 from the Gemini API pricing page, https://ai.google.dev/gemini-api/docs/pricing, which redirects to https://aistudio.google.com/docs/pricing. Standard tier, paid.
  - Argon: input $4.00, cached input $0.20, output incl. thinking $20.00 per 1M tokens.
  - Flash-Lite: $0.30 / $0.03 / $2.50.
  - The Vertex AI and Model Garden pricing pages returned no prices to the fetch (client-side rendered).

## Not readable in this session

- **VM1** (`azureuser@172.191.169.231`): SSH was not permitted. It holds the raw Argon CC4D calls (k32 with and without video, and the reference runs). For CC4D Argon, this batch therefore has no tokens and no raw answers. The missing pieces are:
  - #9: answer agreement only for yes/no questions;
  - #14: no dollar cost;
  - S3: not checked.
