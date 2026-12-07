# Qwen 單步 oracle 2026-12-07

目標：Argon 同 prompt、同片段 951 步，Qwen32B 及 122B；各 10 步試跑通過後自動跑完；錄影 bootstrap B=2000 seed=20261124；commit/push codex/qwen-oracle-single-20261207。

1. [完成] 空間檢查；原剩 23.50 GB，使用者另行授權刪兩個 Qwen3.8 快取後剩 320.76 GB。
2. [進行中] 核對 Argon 951 IDs、逐字 prompts、實際送出影片 base64 SHA256，檢查 F 重用資格。
3. [待做] CPU 全幀 token 預檢，兩模型各 10 步試跑，報格式、延遲與估時。
4. [待做] 無異常自動完成各 951 步；OOM、格式錯誤率 >2%、tokens 不符立刻停。
5. [待做] 配對分析、CSV/report/raw/pilot logs、測試、commit/push。

保護：新資料夾輸出，禁止新下載、環境變更、既有結果修改或進一步刪檔。只停止本任務啟動的 server。
