32B分批推論觸發停止條件，已停止；完整32B951步仍未齊備，未發布完整指標。

- 本次收到448個新回應；原203個乾淨步驟保留。
- 終止位置：small_09
- 原因：CalledProcessError(1, ['/home/nyu-data/envs/vllm-cc4d/bin/python', '/home/nyu-data/qwen32_smallfirst_20261209/batch_driver.py', '32B', 'full', 'small_09'])
- 已知最後OOM call是否完成補跑：False。只有前746步全部成功才會跑該call。
- 不調參、不自動重試；原始資料保存在batches/與controller/，transfer_manifest.json記錄SHA256。
- 122B951步已完成；完整結果保留於../qwen122_oracle_formal_20261207/report.md。
