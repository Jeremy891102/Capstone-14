# 32B分批續跑與最後單步補跑

使用者要求：檢查是否完成，完成其餘步驟後補最後一個OOM call。原始951步任務持續。

1. 已查122B951完成；32B185乾淨，765未跑+1已知OOM待補；disk318.47GB、4GPU空閒。
2. 原32B環境/TP4/0.85/無allocator override，先將765步分成15批50+1批15，每批結束停我們自己的server並驗證四GPU0MiB，再重啟下一批。
3. 上述765全部成功後，才新server單獨跑last_retry。任何新OOM、格式率>2%、tokens不符仍立即停，不自動重試GPU call。
4. 全951齊備後聯合122B與Argon配對分析、回存raw/CSV/report、commit/push原分支。新資料夾輸出；不修改既有結果、環境、權重、影像或生成條件，不刪檔。
