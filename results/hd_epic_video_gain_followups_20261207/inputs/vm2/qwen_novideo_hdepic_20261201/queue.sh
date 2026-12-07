#!/bin/bash
export CUDA_VISIBLE_DEVICES=0,1,2,3 HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 VLLM_NO_USAGE_STATS=1 VLLM_WORKER_MULTIPROC_METHOD=spawn VLLM_USE_FLASHINFER_SAMPLER=0
cd ~/qwen_novideo_hdepic_20261201
for m in 32b 8b; do ~/envs/vllm-cc4d/bin/python run.py $m out_$m > log_$m.txt 2>&1 || { echo "FAILED $m" >> queue.log; exit 1; }; echo "OK $m $(date -u +%FT%TZ)" >> queue.log; done
