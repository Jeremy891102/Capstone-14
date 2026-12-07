32B 正式批次出現四張GPU的allocator OOM警告，已依使用者規則停止整個序列；尚無可取代論文數字的完整951步結果。

| 模型 | 試跑新回應 | 正式新回應 | 可重用F回應 | 無OOM且格式通過的累計步數 | 狀態 |
|---|---:|---:|---:|---:|---|
| Qwen3-VL-32B-Instruct | 10 | 84 | 0 | 93 / 951 | 第84個正式call有OOM，該回應保留但不列為乾淨完成 |
| Qwen3.5-122B-A10B GPTQ-Int4 | 10 | 0 | 100 | 110 / 951 | 試跑通過；正式批次未啟動 |

## 試跑（相同10步：4做對、3做錯無Order、3含Order）

| 模型 | 格式錯誤 | input tokens範圍 | 平均延遲s | 延遲min–max s | 試跑時剩餘推論估計min |
|---|---:|---:|---:|---:|---:|
| 32B | 0 / 10 | 6237–29841 | 5.29 | 2.40–9.12 | 82.9 |
| 122B | 0 / 10 | 6261–29865 | 8.69 | 5.02–11.60 | 121.8 |

試跑全部實際input tokens與CPU預期一致、合法JSON、無OOM。估時為10步按calls線性外推，不含重載；正式批次平均input約23k，試跑約17k，不能視為完整實測總時間。這10步均來自10_46錄影。

## OOM與停止位置

- 步驟：`cc4d-15_29__step11`，正式批次第84個call（加試跑為第94個新回應）。
- 首次警告：2026-12-07 16:56:38 EST（21:56:38 UTC）；停止：16:57:02 EST。
- 四張GPU各嘗試配置2,820,669,440 bytes（約2.82 GB），僅剩2,247,229,440 bytes（約2.25 GB）；記錄為allocator可回復配置失敗警告。
- 該call仍返回HTTP200、有效JSON，input70894恰等於預期70894；但出現OOM即不算乾淨通過，未繼續下一步。
- 僅停止本任務啟動的server；停止後四GPU均0MiB／0%，無compute PID。122B正式批次未啟動；未自行調低顯存使用率、改allocator、降影像設定或重跑。
- 證據：`oom_evidence.json`、`raw/32B_full/server.log`、該步驟request_audit/response/result與events。

## 已通過的輸入與重用核對

- 951個performed step IDs與Argon分支逐一一致；本機與VM的原始reports、ground truth、builder、system/user模板SHA256完全一致，來源Argon commit `0c182d16`。
- 全951步system/user與Argon實際HTTP request逐字一致；影片以原HTTP request保存的base64 SHA256及長度逐一核對通過，另記錄MP4 bytes SHA256。標註±5秒、480px、2fps。
- temperature0、max_tokens8192、JSON object；32B沿既有env與TP4/F啟動設定；122B沿Gate2 attempt6（utilization0.60、雙allocator設定、enable_thinking=false）。
- 122B F的100步prompt、片段SHA256、影像、生成、模型/launch/allocator設定全部一致，可全數重用；清單在`reuse_audit.json`。其400個原始證據檔已與VM逐一SHA256核對，見`reused_raw_sha256.json`。32B F未重用。
- CPU全幀token預檢已完成兩模型各951步：最大input32B207449、122B207473，加8192輸出仍在262144 context內。
- 新取得104個回應（32B94、122B10）格式錯誤0、input token不符0；連同重用100個回應共204筆raw/CSV。204筆可用資料中Q1 not_visible：32B0、122B1（來自重用F）；Q2 not_visible均0，其他棄答0。未取得完整951資料，故不發布全批棄答率或Q1/Q2分數。

## 分析與交付狀態

- 尚未執行完整951/753步Q1、Q2、配對bootstrap與三模型比較；不能用此按錄影排序的部分樣本取代論文數字。
- 已凍結Argon與Qwen k8/kall同951步比較答案（`frozen_comparators.json`）；分析程式沿Argon Cluster方法，64錄影bootstrap2000次、seed20261124、共用抽樣及配對差異。Q2分母950，因原始一個performed step沒有Q2標註。
- 舊A–G prompt32B原始Q1評分同951步、target一致：139/951=14.62%（報告14.6%）。已保存`legacy_prompt_q1.json`及設定，以備完整新跑後配對比較。舊設定352px/max_tokens4096，新設定480px/8192；差異不能全部歸因prompt。
- `results/per_call_partial.csv`保存204筆回應、input/output tokens、延遲、格式、重用標記及OOM標記；所有原始回應在`raw/`，輸入與轉移SHA256清單另存。
- 新validation/bootstrap5個測試及獨立synthetic perfect-answer分析整合檢查通過；synthetic資料在獨立/tmp，不在正式raw。既有全suite254 passed、3 skipped、1 deselected、1 failed；該Conda啟動預載google namespace造成的既有測試失敗已在未修改Argon原分支重現，未改環境或既有測試。
- 空間門檻：最初剩23.50GB而停止；使用者明確授權刪除兩個Qwen3.8快取後，釋放297.25GB、剩320.76GB。未刪其他檔案、未下載權重、未改既有環境或已完成結果。
- 本次狀態為「依OOM規則停止」，不是完成。後續須另行決定32B記憶體啟動設定；不會自行續跑。
