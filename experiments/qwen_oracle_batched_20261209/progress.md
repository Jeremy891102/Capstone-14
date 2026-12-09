2026-12-09：核對122B951已完成，32B仍停185乾淨+765未跑+1OOM待補；依原始全951任務與本次最後補跑指示接續。765拆成15批50+1批15，最後一個OOM call單獨新server跑；批次間停止自己的server，兩次確認4GPU0MiB/0%、無compute PID後才啟動下一批。TP4/0.85/原allocator不變，OOM/格式>2%/tokens不符仍停，無自動GPU重試。
17:44:00 UTC啟動controller3009870；17:44:05 batch_01/server3009885啟動。啟動前740個保留證據SHA、來源hash、185+766=951互斥完整、disk/GPU guard均通過。聯合分析5測試與獨立synthetic perfect-answer整合自檢通過；synthetic不混入正式輸出。

本次分批controller終態：stopped；raw/CSV/report已生成並SHA256驗證。原始已完成結果未修改，GPU錯誤沒有自動重試。

2026-12-09 17:58:16 UTC: 第一批第19步再次allocator OOM; cc4d-18_45__step05 input207449=dataset max, output18, format/token mismatch0. 已停止並保存raw; 185+18=203 clean, 746 unrun+2 OOM pending=748 remaining. 最後單步未執行. GPU post-check0MiB/0%. 未調參或自動重試. New validity ledger: stopped_verification.json and results/call_validity.csv.

2026-12-09 21:08:42 UTC: GPU0-3 all A10080GB; used0MiB/util0%, free81182MiB each, no compute/vLLM processes. Already fully released; no kill/reset/delete needed. All prior32B launches TP4 withCUDA_VISIBLE_DEVICES0,1,2,3. Failed batch also began all4 at0MiB. Historical F100 max97485 vsfull951 max207449; largest207449 call returned finish=stop andvalidJSON/output18 despite allocator OOM warnings. Strict any-OOM-warning guard caused sequence stop; do not describe as fatal engineOOM. FollowupSSH Connection refused; no new GPUlaunch.
