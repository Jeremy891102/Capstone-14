# 進度

2026-12-07：建立隔離 worktree 與指定分支，基底 3eee8ad7。模型 API 0 calls，US$0。只讀 runner，未執行 main。
初次 python3 heredoc 遇到 UTF-8 宣告錯誤，改用明確 /usr/bin/python3 並加編碼宣告；不改環境。

2026-12-07：離線 audit.py assertions 通過；第0步依使用者停止規則暫停，第1步獨立完成官方查價／估算，第2、3步未啟動。0模型calls，$0。下一步：使用者確認缺口處理方案後，才可讀回原環境／原影片證據與重建完整 body；不得直接啟動第3步。

交付檢查通過：100列設定、730列hash、來源檔hash仍與稽核時完全相同；全部JSON/CSV可讀；git diff --check 通過。僅本新資料夾有新增檔案。

更正檢查紀錄：首次 staged diff --check 發現新 CSV 的 CRLF 被視為 trailing whitespace；已僅將本次輸出 CSV writer 固定 LF，重跑離線稽核。沒有改任何原始 CSV 或數值。

2026-12-07 使用者回覆「可以繼續」，已只讀補查環境與備份；原Azure SSH認證遭拒，遠端命令未執行。已詢問金鑰本機路徑／主機別名或canonical-clips備份路徑，等待必要輸入。未改環境，0模型calls/$0；第2、3步仍未啟動。

2026-12-07：使用者提供SSH登入方式，連線成功（憑證未保存）。遠端只讀驗證通過73影片與365wire hash，重跑完整離線稽核通過730calls。診斷兩次失敗已保存：ffprobe缺少改用既有FFmpeg；fourcc尺寸regex誤認已修正與自檢。沒有安裝、環境更動或模型API。具體runtime值已提問核定；試跑仍0calls/$0。

使用者明確接受具體runtime與證據限制，授權20-call試跑。seed20261027固定完整影片順序，前兩部hdepic-dense-035/024，各video k8×4→video k32×1→novideo k8×4→novideo k32×1。7項付費防護測試由RED（module缺少）到GREEN；完整body/source/runtime/成本閘門離線通過。pilot_manifest_runtime_checked.json為正式freeze；先前pilot_manifest.json保留為未執行草稿。第3步仍未授權。

第2步完成並依要求停止：20/20成功，0失敗/重試/格式錯誤/未知成本。使用者核定runtime已逐call檢查，所有實際wire hashes一致；7項防護測試通過。原始回應與20開始紀錄保存，Azure10筆影片收據逐bytes hash匹配本機。獨立GT評分及Decimal用量估算$1.4239748通過。未啟動第3步，剩71片710calls；成功20calls沿用。報告report.md / pilot_report.md，下一步等使用者確認第3步。

2026-12-08：第3步獲使用者授權，新增run_remaining.py，重用原pilot_video_worker與原HTTP傳輸，不改原檔。4項新增防護測試RED→GREEN，連原7項共11 passed；完整cohort/order/實際runtime/730預定body hashes freeze離線通過。12/8官方價不變。預算含pilot$1.4239748，cap100gross。尚未發出本階段API，將於此checkpoint後啟動。

2026-12-08：run_remaining.py --execute-remaining已嘗試，但SSH在認證前Connection refused，新增API0／未知計費0，原20成功完整。已詢問使用者確認原VM/SSH或新IP。full_transport_review_20261208.json記錄0API證據與舊marker hashes；run_remaining_after_network_review.py及新freeze離線通過20 retained/710 pending，可於SSH恢復後直接繼續，不需再授權。未刪改原marker或任何pilot原始檔。

2026-12-08 使用者再次「繼續」，TCP/SSH已恢復。reviewed resume controller離線檢查20 retained/710 pending通過；將沿用既有授權接續，逐call核對原media、source、runtime與wire SHA，預算含pilot。

正式收集已成功接續，最新狀態見full_status.json與full_events.jsonl。離線分析程式與final report產生器已準備；4項統計測試RED→GREEN，舊主結果−10.70205479 [−13.74143836,−7.70547945]、舊rescue k8/32與followups完全重現，bootstrap索引亦與原19a3b4a7矩陣逐元素相同。分析使用既有Anaconda numpy，未修改任何生成環境。

收集檢查點：105/730成功，gross$8.2370082，closed raw檔由完整journal逐筆驗證、獨立Decimal計價與key掃描通過；收集仍在session79958執行。

收集檢查點：208/730成功，gross$15.7680920，closed raw檔由完整journal逐筆驗證、獨立Decimal計價與key掃描通過；收集仍在session79958執行。

收集檢查點：309/730成功，gross$22.8668798，closed raw檔由完整journal逐筆驗證、獨立Decimal計價與key掃描通過；收集仍在session79958執行。

預先聲明同日敏感度：主分析73片2336題完全不變；另將12/8固定71片2272題作次要檢查，old也限同71片，10k影片bootstrap seed20261027且新舊全條件共索引。目的處理保留12/7兩片pilot導致整批跨日，不額外呼叫、不重跑、不根據效果挑樣本。尚未查看full-run效果，聲明在收集中。

修正工具輸入失誤：誤在另一新目錄建立內容unused的placeholder；已原內容保留移至本次diagnostics，沒有刪檔、覆蓋任何使用者資料或影響實驗設定。多餘空目錄未刪除。

收集中Mac關蓋休眠導致第370筆urllib180秒timeout，原9個058成功結果/timeout完整保留，不視未知計費為零。按既有人工覆核後單次重試規則，為保持同片連續性改成058整組10call重收（不是挑答案；尚未查看058準確率），其他成功/20pilot不重跑。ledger新schema將superseded9筆cost .8319534仍計費，unknown保守reserve4.849664加至cap100上界。所有原API構造/transport AST與原版一致；原timeout180/900、MEDIUM、max32768及body hashes不變。新4項ledger測試RED→GREEN，離線360保留主樣本/370待收通過。

收集檢查點：385/730主樣本成功，known gross$28.5473170+unknown reserve$4.849664；所有395原始attempt檔由journal驗證、Decimal與key掃描通過；收集session2480。

收集檢查點：413/730主樣本成功，known gross$30.5825370+unknown reserve$4.849664；所有423原始attempt檔由journal驗證、Decimal與key掃描通過；收集session2480。

收集檢查點：500/730主樣本成功，known gross$36.9850914+unknown reserve$4.849664；所有510原始attempt檔由journal驗證、Decimal與key掃描通過；收集session2480。

收集檢查點：602/730主樣本成功，known gross$43.9866222+unknown reserve$4.849664；所有612原始attempt檔由journal驗證、Decimal與key掃描通過；收集session2480。

2026-12-09 中斷核對：本機642/730主樣本、651成功回應，known gross US$47.0618050。原1筆usage未知預留$4.849664。004有影片組只收到2/5，另3筆遠端結果未確定，額外保守預留$14.548992，合計費用上界$66.4604610。最後本機回應2026-12-08T16:35:28.611468-05:00；collector程序已不存在／舊host session失效，Azure SSH拒絕連線。原因未證實，不宣稱仍在跑；本次恢復新增API=0。保留所有原檔，先恢復SSH並取回004遠端紀錄，再審核跨日完整配對；不能盲目重送或套用固定71片12/8敏感度計畫。證據interruption_review_20261209.json。

2026-12-09 SSH恢復，只讀回收660個遠端call/start檔（所有既有檔byte完全一致），找回004原另外3個成功回應；無新增API。原004有影片5筆均12/8完成、無影片0，因此在新回應前固定完整10call重收選擇，原5筆成本.4384312保留。主樣本選擇640已完成、90待送（004完整10+其餘8部80），pilot20不重跑；最終預期745attempts=744known+1unknown，14superseded成功成本1.2703846仍計入。8個ledger測試與offline640/90、原model/client AST完全相同檢查passed。使用新controller/worker/ledger與新freeze，舊全部源碼/回應不改。採detached程序避免tool host generation更換結束本機collector，僅程序生命期caffeinate -i。日期限制：主73預期12/7兩片、12/8六十二片、12/9九片；原71片12/8敏感度不可成立，另於看full效果前固定62片1984題作12/8次分析，保留原聲明與修訂。

2026-12-09 完成並驗證：730主樣本、745總attempts（744有usage成功+058原1timeout未知）；format errors0。原751份來源與20pilot hashes全相同，所有730 wire SHA相符；9344逐題raw JSON重評分與直接10k影片bootstrap核對通過，Azure375call+375start檔逐bytes一致。known gross54.3636670，主730成本53.0932824，14superseded成本1.2703846；未知預留4.849664，保守總上界59.2133310<100。主增益k8到32 -7.5771 [-10.7021,-4.4092]pp，舊-10.7021 [-13.7414,-7.7055]pp；新減舊+3.1250 [-0.4709,6.7637]pp，下降主結論仍支持。嚴格12/8固定62片1984題敏感度-9.0726 [-12.3488,-5.6956]pp。主73配對日期12/7兩片、12/8六十二片、12/9九片；每片兩條件同日，最長268.943秒，但整批非同一曆日。最終validator初次錯用分析Python觸發runtime guard、secret scan先匹配自身字串；改為approved /usr/bin執行原guard與避免self-match後全部passed，未影響模型收集或原環境。下一步僅提交推送；無更多模型API。
