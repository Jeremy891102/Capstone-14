# 2026-11-30 checkpoint — incomplete

任務尚未完成；SSH 中斷，不能判定122B影片增益是否隨k下降。

已完成：3431 call_id、逐call題目順序、system/user與Video head_cam標籤核對；73影片2336共同題、所有k匹配。遠端影片全部480×480/2fps，沿用原始canonical clips。試跑選長度中位數hdepic-dense-038，997幀，全體mean1029.986/max1772。32B相同五個k有影片結果已核對且匯入qwen32b_video_per_field.csv；目前未找到相符HD-EPIC無影片k-sweep，已找到的遠端無影片runs屬CC4D。

遠端新目錄：`/home/nyu-data/qwen35_122b_hdepic_ksweep_20261130/`。試跑supervisor PID2205017、server PID2205027，2026-11-30T15:14:51Z啟動。最後可讀狀態為載入39個權重shards的28/39；尚未觀察到call完成。之後SSH pre-auth connection reset，連續重試仍失敗；bigpurple現有憑證亦無法驗證。沒有啟動正式掃描；不能宣稱GPU已釋放或試跑已成功。遠端pilot自帶OOM/ERROR/Traceback watchdog、每call300s timeout、格式錯誤率>2%停機，最多37call完成後關閉自己的server，沒有自動正式續跑。

恢復後第一步只讀：pilot_supervisor.log、pilot/summary.json、pilot/server.log、nvidia-smi。不要重跑run_pilot.py；它拒絕覆寫既有pilot資料夾。先下載全部試跑證據，確認無OOM/格式錯誤、37call完整。run_pilot.py/protocol.py/preflight.py及凍結輸入已上傳；analyze_pilot.py上傳時SSH中斷，run_full.py/analyze.py尚未上傳或啟動。

analyze_pilot.py會輸出每call延遲、metrics快取counter差、cold/warm比例，外推5輪×73次cold及其餘warm，依全體平均影片幀數校正；同時報4卡wall-hours與4倍A100 GPU-hours。超過48小時必須依使用者要求停下，提出cache修復與分層24影片方案，等確認。若通過，正式run_full.py先跑3431次novideo，再video k32→16→8→4→1，跳過37個成功pilot call，絕不重跑成功結果。所有condition文字及generation設定相同，只移除影片content item。run_full.py使用新full資料夾、每condition格式錯誤率>2%停、OOM即停、novideo60s及video依pilot冷啟動/幀數放大的延遲timeout。超時、格式錯誤或OOM後不能自行重試。

分析：完整6862個call才可執行analyze.py；按sorted73影片、np.random.default_rng(20261027)、10000抽樣共用索引，percentile CI。完整Argon五個k×三個outcome點估計與CI已離線精確重現（1e-9容差）。2個protocol測試通過；全部script compile通過。端到端122B與full runner尚未驗證，不能把準備完成當成實驗完成。

既有環境均未更動、未下載權重、未刪檔、未改既有完成結果。模型沿用官方GPTQ-Int4，BF16 compute/KV；Gate2 attempt6 argv全相同，CaseD do_resize=False。max_tokens2048，enable_thinking=false、temperature0、JSON object。新branch基於Argon bcba0e8b。
