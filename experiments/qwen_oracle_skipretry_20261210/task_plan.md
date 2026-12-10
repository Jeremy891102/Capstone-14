# 32B 失敗隔離後繼續，最後補跑

使用者2026-12-10指示：「先把能跑的都跑一跑，不能就先跳過，然後最後補跑」。此指示將原本「遇OOM整輪停止」改成「單筆OOM隔離、關閉該server、確認空卡後繼續」；磁碟<30GB、實際input tokens不符、格式錯誤率>2%、啟動失敗或無法歸因的錯誤仍停止。

1. 已完成650步與2600份證據逐項SHA核對，原結果不改。新資料夾輸出；301個待補ID分成298未跑＋3已知OOM，與保留ID互斥且覆蓋原951步。
2. 第一輪只跑298個未跑步驟，按32B CPU預計input tokens遞增。≤97,485 tokens每批最多50；更大輸入逐筆冷啟動。
3. 任一call觸發OOM（含allocator警告）或單筆HTTP／timeout錯誤，排除該筆、保存raw／錯誤紀錄，保留該筆以前通過的結果；關閉我們自己的server，確認四卡0MiB／0%、無compute PID兩次，再跑批內尚未跑的後綴，不重跑成功步驟。
4. 第一輪結束後，原3筆及新增隔離ID合併去重、按tokens排序，最後各用全新server補跑一次。仍失敗者保留unresolved清單，繼續其他補跑，不無限重試。
5. 32B沿既有環境、TP4、0.85、原allocator／CUDA graphs；prompt、影片SHA、480px／2fps、temperature0、max_tokens8192、JSON object全部不改，逐筆檢查actual tokens。啟動前另外核對完整argv等於凍結的reference_launch.json。
6. 連線恢復後先查VM磁碟／四卡／來源SHA；lock、launch_started與job receipt防止重複啟動。連線恢復有有限次數，不等於重啟既有GPU工作。
7. 終態回存每次嘗試與採用來源、CSV、SHA、report.md；僅當兩模型951完整時，沿Argon bootstrap2000、seed20261124共用抽樣產生完整比較。若仍有未解決樣本，列缺漏與是否補跑，不以部分樣本冒充完整951指標。commit並push原授權分支。
