三組中 2 組同時期、1 組不同時期：CC4D Argon 與 Qwen nonv 各在約 5 小時內完成四格；HD-EPIC Argon 沿用較早的有影片結果，D 有收集時期混雜風險。

# Table 3 reference questions 日期稽核（2026-12-08）

範圍：只讀既有檔案、Git 與 Google 官方公開價格頁；模型 API 0 calls、GPU 0、付費執行 0。未修改既有結果。兩個原 VM 的唯讀 SSH 本次均回覆 Connection refused；CC4D 原始 call 日期與版本採用 commit `0dfd467a` 所含 2026-12-07 唯讀 VM 查核，Qwen 另以既有 `capacity_audit/log_inventory.json` 的 6,112 筆 call attempts 交叉驗證。以下 UTC 是明確指定的報告時區，不以資料夾時間或檔案 mtime 冒充 call 時間。

## 12 個 run 與來源辨識

依本任務提供的 Table 3 設計與題數，對照 `docs/cc4d/new_experiment/reference_context.md`、`results/cc4d_reference.py` 及 HD-EPIC full73 的固定 paired predictions。CC4D 使用 `fs_argon_*` 和 **`fsnv_qwen_*`**；排除含 `not_visible` 的 `fs_qwen_*`、未執行的 nonv Argon config。HD-EPIC 使用 full73，排除 subset10 與 context3；subset10 成功 call 保留於 full73，並非另外加總。未發現符合這組結果且無法區分的候選版本。工作區未附獨立論文原稿，本次來源對應依上述既有分析與本任務給定 Table 3 規格。

HD-EPIC 正確數依序核對為 **1402 / 1572 / 620 / 817**，對應 60.02 / 67.29 / 26.54 / 34.97%。有影片 single 的來源整體有 3,212 calls，本次只取歷史固定 2,336 題 localization 子集；以 `(report_id, field_id)` 全數核對，沒有重選題。CC4D 各格 1,528 題；正確數 Argon 為 936 / 901 / 525 / 475，Qwen nonv 為 486 / 508 / 556 / 559（順序：video single / video refs / novideo single / novideo refs）。

`ctx7` 表示附同一 k=8 區塊其他 7 題，只作答目標題。下表第一、最後 call 均為 **call 開始**；完成時間另列。失敗指未成功 attempt；最終失敗 target 均為 0。

| ID | 資料集／模型／條件 | 第一 call UTC | 最後 call UTC | 最後完成 UTC | 邏輯calls／成功 | 失敗attempts／額外重試attempts |
| --- | --- | --- | --- | --- | --- | --- |
| H1 | HD-EPIC / Argon / video_single | 2026-10-27T00:57:59.055565Z | 2026-10-27T11:51:05.684679Z | 2026-10-27T11:51:13.293746Z | 2336 / 2336 | 無紀錄 / 無紀錄 |
| H2 | HD-EPIC / Argon / video_ctx7 | 無紀錄 | 無紀錄 | 無紀錄 | 2336 / 2336 | 至少6（full expansion已列；retained歷史2次未分條件） / 至少6；完整數無紀錄 |
| H3 | HD-EPIC / Argon / novideo_single | 2026-11-12T14:54:59.020306Z | 2026-11-13T01:54:05.293939Z | 2026-11-13T01:54:44.329251Z | 2336 / 2336 | 10 / 10 |
| H4 | HD-EPIC / Argon / novideo_ctx7 | 2026-11-12T14:55:23.839334Z | 2026-11-13T01:54:05.564803Z | 2026-11-13T01:54:15.555085Z | 2336 / 2336 | 8 / 8 |
| A1 | CC4D / Argon / novideo_ctx7 | 2026-11-13T06:40:58.046Z | 2026-11-13T07:42:28.468Z | 2026-11-13T07:42:31.542Z | 1528 / 1528 | 4 / 4 |
| A2 | CC4D / Argon / novideo_single | 2026-11-13T06:00:09.059Z | 2026-11-13T06:40:41.856Z | 2026-11-13T06:40:46.226Z | 1528 / 1528 | 1 / 1 |
| A3 | CC4D / Argon / video_ctx7 | 2026-11-13T03:59:40.047Z | 2026-11-13T05:59:44.261Z | 2026-11-13T05:59:56.309Z | 1528 / 1528 | 0 / 0 |
| A4 | CC4D / Argon / video_single | 2026-11-13T02:07:37.614Z | 2026-11-13T03:59:18.041Z | 2026-11-13T03:59:28.294Z | 1528 / 1528 | 2 / 2 |
| Q1 | CC4D / Qwen3-VL-32B / novideo_ctx7 | 2026-11-17T07:08:02.133Z | 2026-11-17T07:13:00.966Z | 2026-11-17T07:13:01.288Z | 1528 / 1528 | 0 / 0 |
| Q2 | CC4D / Qwen3-VL-32B / novideo_single | 2026-11-17T07:03:39.470Z | 2026-11-17T07:07:49.771Z | 2026-11-17T07:07:50.107Z | 1528 / 1528 | 0 / 0 |
| Q3 | CC4D / Qwen3-VL-32B / video_ctx7 | 2026-11-17T04:52:43.080Z | 2026-11-17T07:03:25.801Z | 2026-11-17T07:03:27.660Z | 1528 / 1528 | 0 / 0 |
| Q4 | CC4D / Qwen3-VL-32B / video_single | 2026-11-17T02:45:07.751Z | 2026-11-17T04:52:29.631Z | 2026-11-17T04:52:31.344Z | 1528 / 1528 | 0 / 0 |

H1 的成功檔案全數可讀，但此子集完整失敗／重試歷史未保留於本次來源，故不能填 0。H2 至少 6 次來自 full expansion 的 `retry_history.json`，另有 retained 歷史失敗總數 2 次未能按 context3/7 分開，不能加成 H2 精確次數。H3/H4 的 18 次 archived transport failures 均對應已完成的 calls；最終 4,672 成功，總 attempts 4,690，無影片不是零失敗重試。CC4D Argon 依原始查核 raw_attempts−num_calls 計算：4、1、0、2 次；不能將報告中的「all succeeded」誤讀為從未重試。

| ID | 原始 run 路徑與條件過濾 | 本次讀取／評分來源 |
| --- | --- | --- |
| H1 | `/Users/jeremy/Documents/Codex/2026-10-06/git/outputs/vertex_argon_full_size1_20261026/evidence/calls [historical_single_predictions.csv 所列2336 calls]` | `/Users/jeremy/Documents/Codex/2026-10-06/git/outputs/argon_reference_novideo_full73_20261112/historical_single_predictions.csv` |
| H2 | `/home/azureuser/Capstone-14/outputs/argon_context_full_20261029/calls [condition=context_7；包含retained子集]` | `/Users/jeremy/Documents/Codex/2026-10-06/git/outputs/argon_reference_novideo_full73_20261112/historical_full_paired_comparison.csv#condition=context_7` |
| H3 | `/Users/jeremy/Documents/Codex/2026-10-06/git/outputs/argon_reference_novideo_full73_20261112/execution_20261112/calls [request.condition=single]` | `/Users/jeremy/Documents/Codex/2026-10-06/git/work/argon-reference-novideo-20261112/results/hd_epic_argon_reference_video_control_20261112/full73/experiment_log.jsonl.gz` |
| H4 | `/Users/jeremy/Documents/Codex/2026-10-06/git/outputs/argon_reference_novideo_full73_20261112/execution_20261112/calls [request.condition=context_7]` | `/Users/jeremy/Documents/Codex/2026-10-06/git/work/argon-reference-novideo-20261112/results/hd_epic_argon_reference_video_control_20261112/full73/experiment_log.jsonl.gz` |
| A1 | `/home/azureuser/cc4d_argon/runs_ref/ref_argon_novideo_ctx7` | `results/cc4d_reference_v1/fs_argon_novideo_ctx7.jsonl.gz` |
| A2 | `/home/azureuser/cc4d_argon/runs_ref/ref_argon_novideo_single` | `results/cc4d_reference_v1/fs_argon_novideo_single.jsonl.gz` |
| A3 | `/home/azureuser/cc4d_argon/runs_ref/ref_argon_video_ctx7` | `results/cc4d_reference_v1/fs_argon_video_ctx7.jsonl.gz` |
| A4 | `/home/azureuser/cc4d_argon/runs_ref/ref_argon_video_single` | `results/cc4d_reference_v1/fs_argon_video_single.jsonl.gz` |
| Q1 | `/home/nyu-data/cc4d_run/runs_nonv/ref_qwen_nonv_novideo_ctx7` | `results/cc4d_reference_v1/fsnv_qwen_novideo_ctx7.jsonl.gz` |
| Q2 | `/home/nyu-data/cc4d_run/runs_nonv/ref_qwen_nonv_novideo_single` | `results/cc4d_reference_v1/fsnv_qwen_novideo_single.jsonl.gz` |
| Q3 | `/home/nyu-data/cc4d_run/runs_nonv/ref_qwen_nonv_video_ctx7` | `results/cc4d_reference_v1/fsnv_qwen_video_ctx7.jsonl.gz` |
| Q4 | `/home/nyu-data/cc4d_run/runs_nonv/ref_qwen_nonv_video_single` | `results/cc4d_reference_v1/fsnv_qwen_video_single.jsonl.gz` |

## 收集時期判定

- **HD-EPIC Argon：不同時期。** H1 是 2026-10-27 UTC；H3/H4 是 2026-11-12 至 11-13 UTC，兩個無影片條件重疊交錯執行。H1 最後完成到 H3 第一 call 間隔 **16.127613 天**；到 H4 為 **16.127900 天**（第一開始到第一開始分別 16.581250、16.581537 天）。H1↔H3、H1↔H4 均不同時。
- H2 明確是 `/argon_context_full_20261029` 的 `context_7`，含較早 context10 retained calls；本機逐題匯出有完整 usage/predictions，但不含 `started_unix` / `finished_unix`。資料夾、README、retry_history 的 20261028/20261029/20261030/20261103 都是**僅有間接日期**，不能給 H2 第一／最後 call 或 H1↔H2、H2↔H3/H4 的精確相隔天數。full73 原報告亦明記 historical video vs new no-video 不同時期；尚無證據可把 H2 判為同時。
- **CC4D Argon：同時期，UTC 同一天順序執行。** 2026-11-13 02:07:37 至 07:42:31，約 5 小時 35 分。順序 video single → video ctx7 → novideo single → novideo ctx7，並非隨機交錯；兩種有／無影片增益可受到短時間內服務變動影響，但沒有 HD-EPIC 那樣跨數週的已知差異。
- **CC4D Qwen nonv：同時期，UTC 同一天順序執行。** 2026-11-17 02:45:07 至 07:13:01，約 4 小時 28 分，順序同上。所有有／無影片 pair 的首 call 日期差皆為 0 個 UTC 日。
- 兩組 CC4D 的 America/New_York 日期都跨當地午夜（Argon 11/12 21:07 至 11/13 02:42；Qwen 11/16 21:45 至 11/17 02:13）。因此結論用「同時期」，不宣稱在所有時區均同一曆日。HD 無影片為紐約 11/12 09:54 至 20:54。
- `condition_pairs.csv` 列出每組全部 6 對條件；`interval_gap_days` 定義為前一區間最後完成到後一區間第一開始的非負天數，重疊填 0。這與第一 call 日期差不同；H2 缺失留明確文字，不補數字。

## 模型、版本、endpoint 與生成設定

### HD-EPIC Argon（H1–H4）

實際模型 ID：`gemini-4-argon`；endpoint 為 `https://aiplatform.googleapis.com/v1/projects/663601952811/locations/global/publishers/google/models/gemini-4-argon:generateContent`；region=`global`；線上單次 POST，非 Vertex Batch API。H1 及 H3/H4 每筆原始 `raw_response.modelVersion` 均為 `gemini-4-argon`（各 2,336 筆），**未觀察到字串差異**。H2 原始回應本次無法重讀；既有 `analyze_full.py` 只記錄 startswith 驗證通過，不能聲稱已逐筆比對 H2 精確版本。相同 alias 並非不可變 revision，不能排除 H1、H3/H4 或 CC4D 各時期背後模型更新。

H1 的實際 `wire_input.body.generationConfig` 與 H3/H4 實際 `request.body.generationConfig` 全數為 `maxOutputTokens=32768`、`thinkingConfig.thinkingLevel=MEDIUM`、`responseMimeType=application/json`；**temperature 未送出**。H2 的 design/README 記錄相同值與未指定 temperature，但缺完整原始 wire，屬來源中介資料。可見欄位未發現四格設定差異，惟 H2 實際 wire 一致性及省略參數的服務端預設未能核實。

特別注意 H1 `source_request.model` 保留 `gemini-3.5-flash-lite`、來源 generation 為 temperature=0、max_output_tokens=2048；它們是沿用的來源中介資料。H1 真正送出的 wire 與回應是 Argon / MEDIUM / 32768 / temperature 省略，不能用來源欄位覆寫實際設定。

### CC4D Argon（A1–A4）

模型 ID 與所有 6,112 筆成功 `response.model_version` 都是 `gemini-4-argon`，endpoint / region 與上述相同；線上 generateContent，非 Batch。四格凍結 `snapshot/requests.jsonl#generation` 全數 temperature=0.0、max_output_tokens=8192、response_format=json、top_p=null、seed=null，沒有 thinking level 欄位。這是實際送入 provider adapter 的凍結 request，不是本次完整 HTTP wire；不據此補稱 thinking 關閉、top_p/seed 的有效值為 null。已記錄生成欄位四格相同。

### CC4D Qwen3-VL-32B nonv（Q1–Q4）

模型 served ID 與每筆成功 `response.model_version`=`qwen3-vl-32b`；`run.provider=vllm`，base_url=`http://localhost:8000/v1`，走本機 OpenAI 相容線上服務，非 Batch；雲端 region 無紀錄。四格凍結 generation 均 temperature=0.0、max_output_tokens=4096、response_format=json、top_p=null、seed=null；thinking 開關無紀錄。這些是送入 adapter 的 request 設定；json 的 HTTP enforcement、服務端有效預設與完整 wire 未保留於本次來源，不能把 response_format=json 當已驗證 constrained decoding。

**權重來源、Hub revision、當次本機權重路徑、vLLM 版本、Torch/Transformers 版本與 server 啟動 argv 均無歷史凍結紀錄。** 四格皆同 host=`dennis-juicy`、同 served alias 與 base_url；可證為本地服務，但不足以證明同一份權重與相同環境，所以本次不能無條件寫「本地固定權重，無 API 版本漂移風險」。沒有查得已記錄的 revision/環境差異，也沒有足夠證據排除差異。20261207 oracle 的 vLLM 0.33.0／權重目錄不適用於 11/17 reference，未回填。

四格 provider 設定相同：adapter_version=2、httpx=0.28.1、imageio_ffmpeg=0.8.1、frame_fps=2、max_height=352、min_height=64、video_token_budget=230000、max_payload_bytes=400000000、media_timeout_s=300；call runner policy 的 concurrency=2、timeout_s=900、max_attempts=3 等實際值逐 run 保留在 `runs.json#launch_settings`（這是 client policy，不是 server 啟動設定）。有影片輸入會依原片 geometry 降至不同 height，並非每次固定 352。

## 時間戳與證據層級

H1 及 H3/H4：逐 call 原始檔的 Unix epoch seconds 轉 UTC，第一與最後 **開始**、最大 **完成**分開計算；不是檔名日期。H3/H4 包含 retained subset 的原始時間，未以 expansion 或報告日期取代。H2：完整run仍缺首末call；後續補查已恢復8筆retained原call的provider createTime，詳文末更正。A/Q：使用既有原始 `calls/*.json#attempts[].started_at/ended_at` 查核摘要；每個首末 call 來源檔、run SHA256、原回應版本計數及 request generation 計數在 `prior_call_evidence.json` 和 `runs.json`，來源 commit 為 `0dfd467a`。Qwen 的原有 inventory 另驗證全部四格 attempts 與首 call。

本次沒有把 VM 存檔位置當執行時區，也沒有用目前套件版本回填歷史。`source_hashes.csv` 對本次所讀檔案記錄 SHA256；來源位於其他工作樹或歷史 outputs，保留絕對路徑便於原工作區覆核，並非把這些既有結果複製修改。

## HD-EPIC 四格重跑估價：只估算，未執行

查價日期：**2026-12-08 America/New_York**。[Google 官方 Vertex／Agent Platform 價格頁](https://cloud.google.com/model-garden/pricing)（由 `https://cloud.google.com/vertex-ai/generative-ai/pricing` 重新導向）當日 Standard Global Argon，自 2026-12-01 起：輸入 US$4/M、cache read US$0.20/M、輸出含 reasoning US$20/M。未採 11/30 截止的舊價。50% 抵扣是本任務要求的假設情境；沒有確認目前帳戶資格，不能當保證折扣，也不能再疊上 Batch 50% 價。

固定重跑 4×2,336 = **9,344 calls**；成功 run 實測 input=182,942,900、cached input=100,165,295、output（含 thinking，只計一次）=1,447,853。H1/H3/H4 取原始 usage，H2 取完整 2,336 筆 historical paired export 的 prompt_tokens/cached_tokens/completion_tokens，未用10影片子集外推。

| 快取情境 | 未抵扣 USD | 假設50%抵扣 USD |
| --- | ---: | ---: |
| 無 caching：cached=0 | 760.728660 | 380.364330 |
| 有 caching：重播原實測命中量 | 380.100539 | 190.050269 |

公式：無快取 `(4×I + 20×O)/1e6`；有快取 `(4×(I−C) + 0.2×C + 20×O)/1e6`；抵扣欄再乘 0.5。`cost_estimate.csv` 逐條件列用量與四種金額。快取情境是歷史命中量重播，非保證未來 hit rate，亦非全部輸入均享 cached rate。僅成功 calls 的 token 重播，未加未來重試、稅、網路、額外 cache storage/建立費或任何帳戶專案抵扣；未建立 explicit cache，未承諾精確帳單。

## 能否與 HD-EPIC k=8／k=32 同日重跑合併共用快取

**可作為未來同一批次的排程合併候選，但目前不能算已合併或保證命中。** 已將 H1 的全部 2,336 個 `canonical_clip.clip_sha256` 與 `codex/hd-epic-argon-sameday-rerun` 的 `media_audit.csv` 核對：73 部影片 bytes SHA 全部相同；參考 run 同樣沿用這批媒體。模型 ID / global endpoint 相同，因此可考慮按影片相鄰執行 k8、k32、single、ctx7 以利用共享影片前綴；題文及 system/user framing 不全相同，文字部分不能直接視為共用快取。

[Google 官方快取文件](https://docs.cloud.google.com/gemini/platform/models/capabilities/context-caching) 記載 implicit caching 與重複 context、同專案隔離。可重用的 bytes 只是必要證據之一；相同專案／model、prompt prefix、時效與實際 cached token 回應仍須在獲准的未來執行核對。兩個無影片條件不會共用影片 token。

既有同日重跑分支的 `pilot_summary.json` 只記錄 20-call pilot、phase3_started=false；這份日期稽核未恢復／擴大任何執行。12/07 pilot 也不能與另一日新收的 reference 四格宣稱「同日」。若要完整同日比較，需把正式 k8/k32 與本次規格的四格納入同一天的新排程；此處費用只含 reference 9,344 calls，不扣掉 pilot，不含 k8/k32，也沒有重算跨實驗共享命中的額外省款。

## 驗證與可重現

執行 `python3 results/reference_questions_date_audit_20261208/audit.py` 僅離線讀取既有檔案；程式不 import runner、不具模型或 GPU 呼叫。來源根目錄可用 CAPSTONE_HIST_OUTPUTS、CAPSTONE_WORKSPACE、CAPSTONE_REFERENCE_REPO 指定。再執行同目錄 `write_report.py` 排版。內建 assertions 驗證12格、題目集合、HD原始預測/正確數、Qwen6,112成功attempts、媒體SHA與token範圍；輸出 `verification.json`。完整來源缺口留白／明標，不以假設補值。

## H2 collection-time follow-up — 2026-12-08

**Direct response timing was recovered for 8 of the 2,336 retained with-video + references calls.** The evidence supports collection beginning in the October 28 pilot and completion around November 3, but the exact first and last call across all 2,336 are still unverified.

- Earliest recovered call start: **2026-10-28 19:54:46.783223 UTC** (15:54:46 EDT).
- Its provider JSON `raw_response.createTime`: **2026-10-28T19:54:47.005195Z**.
- Latest recovered provider `createTime` among these eight: **2026-10-28T19:59:20.047846Z**; last recovered completion: **19:59:34.018075 UTC**. These are subset extrema, not the full run's last call.
- Full-run `summary.json`, `analysis.json`, and `completion_audit.json` have local creation/mtime around **2026-11-03 18:43:25.912 UTC** (13:43 EST). They report the completed 4,672-call context3/context7 experiment. This is indirect completion evidence, not a response timestamp or independently guaranteed end bound. Filesystem dates can be copied or changed.

### Why the eight responses belong to Table 3

The original pilot JSON files remain in `argon_context_20261028/evidence/calls/`. Direct file hashes initially differ from the full-run manifest because the historical subset runner added one metadata field: `reused_from=/home/azureuser/Capstone-14/outputs/argon_context_20261028/calls/<filename>`.

`trace_h2_times.py` reproduces exactly that documented metadata addition and original JSON formatting **in memory**. All eight resulting SHA-256 hashes match `argon_context_full_20261029/retained_call_hashes.json`; that entire 640-entry manifest equals `argon_context10_20261028/verified_results/verified_call_hashes.json`. Each recovered prediction and prompt/completion/cached token count also matches the full73 historical `context_7` export. This verifies exact retained-call identity; it does not assume that matching target IDs alone imply reuse. No source response was changed.

Thus the initial audit's “only indirect dates” description for H2 was too broad: there is direct timing for eight retained calls. The exact full-run minimum/maximum remains missing.

### Checks that did not recover the full interval

- **Response headers:** not retained in the eight recovered call files. Provider `createTime` is in the JSON body, not an HTTP Date header.
- **Git:** no tracked `argon_context*` raw-call objects found across available refs. The full73 publication commit `461593df` is dated 2026-11-13 03:36:42 UTC; earlier publication `612f07f1` is 2026-11-12 23:31:44 UTC. These establish publication, not video collection time.
- **Azure original files:** the VM is now reachable, but the read-only SSH attempt failed authentication (`Permission denied (publickey,password)`). The historical scripts use an interactive password; no credential was retrieved or stored.
- **Vertex usage/billing:** no relevant saved export found in the scoped Capstone directories; no installed/configured local `gcloud`. A read-only browser attempt reached the project's Logs Explorer, but the active account required accepting Google Cloud Terms of Service. No terms were accepted; no logging or billing records were read. The temporary tab was closed.

### Effect on the interpretation

The with-video + references condition includes confirmed **October 28** responses, while no-video responses were collected **November 12–13 UTC**. The conditions therefore remain non-contemporaneous. The best supported approximate collection period is **October 28 to around November 3**, with the November 3 end based only on completion-file metadata. It should not be presented as an exact per-call interval.

Evidence: `h2_time_evidence.json`, `h2_confirmed_call_times.csv`; reproducible with `python3 results/reference_questions_date_audit_20261208/trace_h2_times.py` (offline only). No inference, GPU work, paid queries, or change to existing experiment results; cost estimates remain unchanged.
