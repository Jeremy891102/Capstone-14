# 同時段 Argon 重跑

0. 設定稽核：進行中，任何不同／無紀錄即停止。
1. 官方價格：已讀官方頁，待估算。
2. 試跑：未啟動，0 calls。
3. 全跑：須另等使用者確認。

只准 Vertex gemini-4-argon；未抵扣 US$100 上限。禁止改既有結果／環境；新增檔案限本目錄。

## 本輪檢查結果

0：稽核已產出，閘門未通過；等待使用者確認缺口方案。
1：官方查價與730 calls估算完成。
2：未啟動。
3：未啟動，仍需試跑後另行確認。

補查狀態：已完成可用本機證據／archive檢查，SSH認證阻擋原影片與runtime查核。等待使用者提供登入方式或影片備份路徑，不能用較早setup版本冒充Argon執行版本。

遠端存取阻擋已解除，73原影片全部驗證與730完整body hash重建完成。現在等待具體runtime與歷史證據限制核定；第2步未啟動，第3步仍保留試跑後確認閘門。

## 試跑完成停止點

0：歷史證據限制與具體runtime已由使用者接受；所有可驗證payload/media/source相同。
1：官方價格4/.2/20 USD/M，gross估算已更新。
2：20/20成功且保留，gross$1.4239748，格式與wire hash全通過。
3：尚未啟動，等待另行確認其餘71片710calls，預算須累計pilot。

## 2026-12-08 正式階段授權

使用者「繼續跑吧」已授權第3步；保留20試跑，只新增71片710calls。現在已晚於午夜，按真實起跑時間記錄，不回填。仍保留12/7與12/8跨日期限制，但每影片兩條件連續同日。full_manifest_20261208.json凍結新控制器，原pilot程式／freeze／raw未改。11項付費防護測試通過，離線判定20 retained/710 pending。官方價12/8再次查證4/.2/20 USD/M。下一步：啟動並監看full_status.json，完成後進行10k配對bootstrap與正式report。

目前外部阻擋：原Azure SSH port22拒絕，正式新calls=0。等待VM/SSH恢復或使用者提供新IP；不要重跑pilot、不要換環境。恢復後先只讀驗證原source/runtime/media，再以run_remaining_after_network_review.py --execute-remaining繼續。

## 活躍執行（取代先前SSH阻擋狀態）

SSH已恢復，run_remaining_after_network_review.py --execute-remaining正在原環境串行收集，local exec session_id=79958。最新計數/費用以full_status.json為準；full_events.jsonl含已落盤call journal。不可再啟動另一控制器。若需監看，write_stdin空字串輪詢此session。分析程式analyze_full.py（既有/opt/anaconda3/bin/python3）須待730齊全才跑；--verify-old已通過4項統計測試與舊索引/主結果/rescue重現。完成後build_final_report.py、遠端receipt同步、原資料與hash/費用獨立驗證、更新artifactmanifest、commit/push。

## 休眠逾時覆核與完整區塊重收

舊collector79958已exit1。369成功+1no_video k32 hdepic058逾時（180perf秒、wall3038秒；12:20:04 clamshell sleep證據）。無HTTP/usage，unknown reserve4.849664，known$26.7805812。保留058原9成功+1timeout全部原檔；只重收058完整10call block以恢復同時段配對，不查看效果挑選，試跑035/024仍原樣保留。主分析resolver=collection_ledger.call_path；058轉block_retries/.../attempt_2，其他維持calls/。已知費用須包含舊9成功.8319534，未知reserve另計。新controller run_remaining_after_sleep_timeout.py，worker video_worker_after_timeout.py；原API呼叫AST完全相同，4項ledger測試passed，離線360 primary retained/370 pending。正式unique仍730；總API attempts最終740（739有回應成功+1timeout），後續不得再次自動retry此block。用caffeinate -i限本程序期間防idle sleep，仍須Mac開蓋以保留原本機urllib/Python。

2026-12-09 中斷核對：本機642/730主樣本、651成功回應，known gross US$47.0618050。原1筆usage未知預留$4.849664。004有影片組只收到2/5，另3筆遠端結果未確定，額外保守預留$14.548992，合計費用上界$66.4604610。最後本機回應2026-12-08T16:35:28.611468-05:00；collector程序已不存在／舊host session失效，Azure SSH拒絕連線。原因未證實，不宣稱仍在跑；本次恢復新增API=0。保留所有原檔，先恢復SSH並取回004遠端紀錄，再審核跨日完整配對；不能盲目重送或套用固定71片12/8敏感度計畫。證據interruption_review_20261209.json。

2026-12-09 SSH恢復，只讀回收660個遠端call/start檔（所有既有檔byte完全一致），找回004原另外3個成功回應；無新增API。原004有影片5筆均12/8完成、無影片0，因此在新回應前固定完整10call重收選擇，原5筆成本.4384312保留。主樣本選擇640已完成、90待送（004完整10+其餘8部80），pilot20不重跑；最終預期745attempts=744known+1unknown，14superseded成功成本1.2703846仍計入。8個ledger測試與offline640/90、原model/client AST完全相同檢查passed。使用新controller/worker/ledger與新freeze，舊全部源碼/回應不改。採detached程序避免tool host generation更換結束本機collector，僅程序生命期caffeinate -i。日期限制：主73預期12/7兩片、12/8六十二片、12/9九片；原71片12/8敏感度不可成立，另於看full效果前固定62片1984題作12/8次分析，保留原聲明與修訂。

2026-12-09 完成並驗證：730主樣本、745總attempts（744有usage成功+058原1timeout未知）；format errors0。原751份來源與20pilot hashes全相同，所有730 wire SHA相符；9344逐題raw JSON重評分與直接10k影片bootstrap核對通過，Azure375call+375start檔逐bytes一致。known gross54.3636670，主730成本53.0932824，14superseded成本1.2703846；未知預留4.849664，保守總上界59.2133310<100。主增益k8到32 -7.5771 [-10.7021,-4.4092]pp，舊-10.7021 [-13.7414,-7.7055]pp；新減舊+3.1250 [-0.4709,6.7637]pp，下降主結論仍支持。嚴格12/8固定62片1984題敏感度-9.0726 [-12.3488,-5.6956]pp。主73配對日期12/7兩片、12/8六十二片、12/9九片；每片兩條件同日，最長268.943秒，但整批非同一曆日。最終validator初次錯用分析Python觸發runtime guard、secret scan先匹配自身字串；改為approved /usr/bin執行原guard與避免self-match後全部passed，未影響模型收集或原環境。下一步僅提交推送；無更多模型API。
