第 0 步已補齊原影片證據並重建全部 730 個 request body hashes；因原執行時完整 runtime、後端預設／revision 與歷史 wire 封包未保存，等待核定具體沿用版本後才能試跑，目前 0 calls／US$0。

# HD-EPIC Argon 同時段重跑：離線稽核停止報告

日期：2026-12-07（America/New_York）。分支：`codex/hd-epic-argon-sameday-rerun`。基底：`3eee8ad74d72fa2f775444de9ff572b258c45f38`。本報告是準備階段證據，不是新的模型結果。

## 0. 設定對齊稽核

核對有影片 Vertex k=8（292 calls）與 k=32（73 calls）的凍結 manifest、原 runner、全部成功 call 紀錄及逐題結果；無影片輸入逐位元組核對指定 11/25 分支，並與全部成功 call 紀錄核對。四組各覆蓋同一批 73 部影片、2,336 targets。共 730 個預定 calls。

已驗證：每一筆無影片 body 恰等於相對應有影片快照刪去唯一 inlineData part 後的 body，其餘所有 JSON 欄位與文字都相同。題目、選項、題目順序、system/user 全文、call_id 與原紀錄一致。原文 `Video head_cam; this clip starts at 0 seconds.` 在無影片條件中仍保留，不能自行刪改。

重要：原 `source_request.model` 與 `source_request.generation` 是先前 Flash-Lite 實驗的來源中介資料；原 Argon 實際送出設定應取自 native `wire_input`、runner 和 response modelVersion。本稽核沒有把來源 metadata 中的 temperature=0、max_output_tokens=2048 套到新 run。

### 首輪停止原因與待確認方案（歷史紀錄；最新狀態見下方遠端補查）

1. **執行環境版本無紀錄**：影片原用 httpx，無影片原用 urllib.request，均非 Google SDK。在本次檢視的原 run 凍結資料中，未找到原 httpx／Python runtime 版本。方案：先只讀查回原 Azure／11/25 執行環境的版本證據，沿用原環境；不安裝、不升級，也不以目前 lockfile 或本機版本冒充當時實際版本。若無法恢復，需你明確決定能否接受這個無法驗證的項目。
2. **省略參數的有效預設值無紀錄**：temperature、top_p、top_k、seed、candidate count、stop sequences、response schema、safety settings、media resolution 都在完整原 body 中省略。request 的省略是可證事實；服務端當時的有效值及現在是否相同不能由這些證據確定。方案：保持省略，不補任何新預設值；這只能證明 request 相同，不能證明後端有效設定未變，待你確認是否接受。
3. **不可變模型 revision 無紀錄**：730 個原回應的 modelVersion 均為 `gemini-4-argon`；沒有更細的權重 revision。方案：沿用相同 endpoint/model ID 並逐 call 驗證回應 modelVersion，但不能據此宣稱權重從未變更。
4. **原實際 HTTP bytes hash 未保存**：影片的 input_sha256 是將 base64 替換為 sha256/bytes/path 後的快照 hash，不能視為完整 wire body SHA256。無影片可依原 `json.dumps(body).encode()` 重建 body bytes/hash，但不是當時擷取的封包。方案：取得原影片 bytes 並確認原 serializer 版本後，再重建完整 body、凍結新送出 bytes hash；報告中仍標示原 hash 為「重建」，不能偽稱「原已記錄」。
5. **原影片尚未在本機驗證**：73 部 canonical clip 的 SHA256、byte count、2 fps、height=480、時間窗口與無音訊有原紀錄，但凍結 `/home/azureuser/...` 路徑本機全不存在。此為檔案可用性差異，尚未發現影片 bytes 不同。原完整 width×height 的 width 在本次檢視 manifest 無紀錄。方案：只讀取回或在原主機讀取原檔，逐片驗 SHA256／bytes 並 ffprobe；絕不重新編碼或以別的影片替代。依停止規則，本輪尚未查遠端。

以下「相同」指預定 request／快照值與原紀錄相同，並非已送出或已驗證服務端行為；「原 run 無紀錄」範圍限定本次檢視的凍結資料。

### 原 run 與新 run 預定值並排表（已納入遠端補查）

| 條件 | k | 項目 | 原 run | 新 run 預定值 | 判定 |
| --- | --- | --- | --- | --- | --- |
| video | 8 | model ID / response modelVersion | gemini-4-argon / gemini-4-argon | 相同 ID；回應版本待實測 | 相同 |
| video | 8 | 不可變模型 revision | 原 run 無紀錄 | 不新增 revision；是否接受無法證明權重固定待確認 | 原 run 無紀錄 |
| video | 8 | endpoint | https://aiplatform.googleapis.com/v1/projects/663601952811/locations/global/publishers/google/models/gemini-4-argon:generateContent | https://aiplatform.googleapis.com/v1/projects/663601952811/locations/global/publishers/google/models/gemini-4-argon:generateContent | 相同 |
| video | 8 | region / API | Global / POST generateContent（非 Batch API） | 原樣沿用 | 相同 |
| video | 8 | SDK / HTTP client | httpx；未使用 Google SDK | httpx；未使用 Google SDK | 相同 |
| video | 8 | HTTP client / Python 版本 | 原 Argon 執行時無凍結紀錄；較早10/16 Azure為Python3.12.3/httpx0.28.1 | 待確認：原 Azure .venv；Python 3.12.3 (main, Nov 25 2026, 18:13:16) [GCC 13.3.0]；httpx 0.28.1 | 原 run 無紀錄 |
| video | 8 | thinking level | MEDIUM | MEDIUM | 相同 |
| video | 8 | max output tokens | 32768 | 32768 | 相同 |
| video | 8 | response MIME type | application/json | application/json | 相同 |
| video | 8 | temperature（request） | 省略，原完整 body 可證 | 省略；不補值 | 相同 |
| video | 8 | top_p（request） | 省略，原完整 body 可證 | 省略；不補值 | 相同 |
| video | 8 | top_k（request） | 省略，原完整 body 可證 | 省略；不補值 | 相同 |
| video | 8 | seed（request） | 省略，原完整 body 可證 | 省略；不補值 | 相同 |
| video | 8 | candidate count（request） | 省略，原完整 body 可證 | 省略；不補值 | 相同 |
| video | 8 | stop sequences（request） | 省略，原完整 body 可證 | 省略；不補值 | 相同 |
| video | 8 | response schema（request） | 省略，原完整 body 可證 | 省略；不補值 | 相同 |
| video | 8 | safety settings（request） | 省略，原完整 body 可證 | 省略；不補值 | 相同 |
| video | 8 | media resolution 參數（request） | 省略，原完整 body 可證 | 省略；不補值 | 相同 |
| video | 8 | 省略參數的服務端有效預設值 | 原 run 無紀錄 | 繼續省略僅能保證 request 相同，不能證明服務端預設未變；待確認 | 原 run 無紀錄 |
| video | 8 | system / user SHA256、call_id、題目／選項／順序 | 292 calls 已逐筆核對 | 逐筆原樣複製；見 request_hashes.csv / proposed_requests.jsonl | 相同 |
| video | 8 | 完整 request 快照 SHA256 | 292 筆對上原 input_sha256 與 manifest | 292 筆相同（影片為脫敏快照） | 相同 |
| video | 8 | 原實際 HTTP body bytes SHA256 | 原 run 未保存實際 HTTP bytes hash | 730筆完整body hash已重建；原捕捉封包仍無紀錄 | 原 run 無紀錄 |
| video | 8 | 影片 SHA256／bytes（凍結 manifest） | 73 個 SHA256／byte count | 完全沿用；見 media_audit.csv | 相同 |
| video | 8 | 影片檔案可用性（非已知內容差異） | 原執行主機可讀且已驗 SHA256 | 原Azure主機73部原檔全部SHA256/bytes通過，不需複製或重編碼 | 相同 |
| video | 8 | 影片 fps／height／window／audio | 2 fps / height 480 / 每片 start_s,end_s / 無音訊 | 原樣沿用；原檔73部SHA/bytes/2fps/480×480/無音軌全部通過 | 相同 |
| video | 8 | 影片完整解析度（width×height） | 480×480（SHA相同的原檔已恢復並只讀檢查） | 480×480；原 bundled FFmpeg 7.0.2只讀檢查；2fps；無音軌 | 相同 |
| video | 8 | 影片位置／傳送方式 | contents[0].parts[1] / inlineData video/mp4 base64 | 原樣沿用 | 相同 |
| no_video | 8 | model ID / response modelVersion | gemini-4-argon / gemini-4-argon | 相同 ID；回應版本待實測 | 相同 |
| no_video | 8 | 不可變模型 revision | 原 run 無紀錄 | 不新增 revision；是否接受無法證明權重固定待確認 | 原 run 無紀錄 |
| no_video | 8 | endpoint | https://aiplatform.googleapis.com/v1/projects/663601952811/locations/global/publishers/google/models/gemini-4-argon:generateContent | https://aiplatform.googleapis.com/v1/projects/663601952811/locations/global/publishers/google/models/gemini-4-argon:generateContent | 相同 |
| no_video | 8 | region / API | Global / POST generateContent（非 Batch API） | 原樣沿用 | 相同 |
| no_video | 8 | SDK / HTTP client | urllib.request（Python 標準函式庫）；未使用 Google SDK | urllib.request（Python 標準函式庫）；未使用 Google SDK | 相同 |
| no_video | 8 | HTTP client / Python 版本 | 原 Argon 執行時無凍結紀錄；較早10/16 Azure為Python3.12.3/httpx0.28.1 | 待確認：原11/25本機 /usr/bin/python3 現為3.9.6；urllib.request；未安裝新套件 | 原 run 無紀錄 |
| no_video | 8 | thinking level | MEDIUM | MEDIUM | 相同 |
| no_video | 8 | max output tokens | 32768 | 32768 | 相同 |
| no_video | 8 | response MIME type | application/json | application/json | 相同 |
| no_video | 8 | temperature（request） | 省略，原完整 body 可證 | 省略；不補值 | 相同 |
| no_video | 8 | top_p（request） | 省略，原完整 body 可證 | 省略；不補值 | 相同 |
| no_video | 8 | top_k（request） | 省略，原完整 body 可證 | 省略；不補值 | 相同 |
| no_video | 8 | seed（request） | 省略，原完整 body 可證 | 省略；不補值 | 相同 |
| no_video | 8 | candidate count（request） | 省略，原完整 body 可證 | 省略；不補值 | 相同 |
| no_video | 8 | stop sequences（request） | 省略，原完整 body 可證 | 省略；不補值 | 相同 |
| no_video | 8 | response schema（request） | 省略，原完整 body 可證 | 省略；不補值 | 相同 |
| no_video | 8 | safety settings（request） | 省略，原完整 body 可證 | 省略；不補值 | 相同 |
| no_video | 8 | media resolution 參數（request） | 省略，原完整 body 可證 | 省略；不補值 | 相同 |
| no_video | 8 | 省略參數的服務端有效預設值 | 原 run 無紀錄 | 繼續省略僅能保證 request 相同，不能證明服務端預設未變；待確認 | 原 run 無紀錄 |
| no_video | 8 | system / user SHA256、call_id、題目／選項／順序 | 292 calls 已逐筆核對 | 逐筆原樣複製；見 request_hashes.csv / proposed_requests.jsonl | 相同 |
| no_video | 8 | 完整 request 快照 SHA256 | 292 筆對上原 input_sha256 與 manifest | 292 筆相同（影片為脫敏快照） | 相同 |
| no_video | 8 | 原實際 HTTP body bytes SHA256 | 原 run 未保存實際 HTTP bytes hash | 730筆完整body hash已重建；原捕捉封包仍無紀錄 | 原 run 無紀錄 |
| no_video | 8 | 影片全部項目 | 無影片；仍保留兩段原文 text（含 Video head_cam 前綴） | 原樣沿用；不刪改前綴 | 相同 |
| video | 32 | model ID / response modelVersion | gemini-4-argon / gemini-4-argon | 相同 ID；回應版本待實測 | 相同 |
| video | 32 | 不可變模型 revision | 原 run 無紀錄 | 不新增 revision；是否接受無法證明權重固定待確認 | 原 run 無紀錄 |
| video | 32 | endpoint | https://aiplatform.googleapis.com/v1/projects/663601952811/locations/global/publishers/google/models/gemini-4-argon:generateContent | https://aiplatform.googleapis.com/v1/projects/663601952811/locations/global/publishers/google/models/gemini-4-argon:generateContent | 相同 |
| video | 32 | region / API | Global / POST generateContent（非 Batch API） | 原樣沿用 | 相同 |
| video | 32 | SDK / HTTP client | httpx；未使用 Google SDK | httpx；未使用 Google SDK | 相同 |
| video | 32 | HTTP client / Python 版本 | 原 Argon 執行時無凍結紀錄；較早10/16 Azure為Python3.12.3/httpx0.28.1 | 待確認：原 Azure .venv；Python 3.12.3 (main, Nov 25 2026, 18:13:16) [GCC 13.3.0]；httpx 0.28.1 | 原 run 無紀錄 |
| video | 32 | thinking level | MEDIUM | MEDIUM | 相同 |
| video | 32 | max output tokens | 32768 | 32768 | 相同 |
| video | 32 | response MIME type | application/json | application/json | 相同 |
| video | 32 | temperature（request） | 省略，原完整 body 可證 | 省略；不補值 | 相同 |
| video | 32 | top_p（request） | 省略，原完整 body 可證 | 省略；不補值 | 相同 |
| video | 32 | top_k（request） | 省略，原完整 body 可證 | 省略；不補值 | 相同 |
| video | 32 | seed（request） | 省略，原完整 body 可證 | 省略；不補值 | 相同 |
| video | 32 | candidate count（request） | 省略，原完整 body 可證 | 省略；不補值 | 相同 |
| video | 32 | stop sequences（request） | 省略，原完整 body 可證 | 省略；不補值 | 相同 |
| video | 32 | response schema（request） | 省略，原完整 body 可證 | 省略；不補值 | 相同 |
| video | 32 | safety settings（request） | 省略，原完整 body 可證 | 省略；不補值 | 相同 |
| video | 32 | media resolution 參數（request） | 省略，原完整 body 可證 | 省略；不補值 | 相同 |
| video | 32 | 省略參數的服務端有效預設值 | 原 run 無紀錄 | 繼續省略僅能保證 request 相同，不能證明服務端預設未變；待確認 | 原 run 無紀錄 |
| video | 32 | system / user SHA256、call_id、題目／選項／順序 | 73 calls 已逐筆核對 | 逐筆原樣複製；見 request_hashes.csv / proposed_requests.jsonl | 相同 |
| video | 32 | 完整 request 快照 SHA256 | 73 筆對上原 input_sha256 與 manifest | 73 筆相同（影片為脫敏快照） | 相同 |
| video | 32 | 原實際 HTTP body bytes SHA256 | 原 run 未保存實際 HTTP bytes hash | 730筆完整body hash已重建；原捕捉封包仍無紀錄 | 原 run 無紀錄 |
| video | 32 | 影片 SHA256／bytes（凍結 manifest） | 73 個 SHA256／byte count | 完全沿用；見 media_audit.csv | 相同 |
| video | 32 | 影片檔案可用性（非已知內容差異） | 原執行主機可讀且已驗 SHA256 | 原Azure主機73部原檔全部SHA256/bytes通過，不需複製或重編碼 | 相同 |
| video | 32 | 影片 fps／height／window／audio | 2 fps / height 480 / 每片 start_s,end_s / 無音訊 | 原樣沿用；原檔73部SHA/bytes/2fps/480×480/無音軌全部通過 | 相同 |
| video | 32 | 影片完整解析度（width×height） | 480×480（SHA相同的原檔已恢復並只讀檢查） | 480×480；原 bundled FFmpeg 7.0.2只讀檢查；2fps；無音軌 | 相同 |
| video | 32 | 影片位置／傳送方式 | contents[0].parts[1] / inlineData video/mp4 base64 | 原樣沿用 | 相同 |
| no_video | 32 | model ID / response modelVersion | gemini-4-argon / gemini-4-argon | 相同 ID；回應版本待實測 | 相同 |
| no_video | 32 | 不可變模型 revision | 原 run 無紀錄 | 不新增 revision；是否接受無法證明權重固定待確認 | 原 run 無紀錄 |
| no_video | 32 | endpoint | https://aiplatform.googleapis.com/v1/projects/663601952811/locations/global/publishers/google/models/gemini-4-argon:generateContent | https://aiplatform.googleapis.com/v1/projects/663601952811/locations/global/publishers/google/models/gemini-4-argon:generateContent | 相同 |
| no_video | 32 | region / API | Global / POST generateContent（非 Batch API） | 原樣沿用 | 相同 |
| no_video | 32 | SDK / HTTP client | urllib.request（Python 標準函式庫）；未使用 Google SDK | urllib.request（Python 標準函式庫）；未使用 Google SDK | 相同 |
| no_video | 32 | HTTP client / Python 版本 | 原 Argon 執行時無凍結紀錄；較早10/16 Azure為Python3.12.3/httpx0.28.1 | 待確認：原11/25本機 /usr/bin/python3 現為3.9.6；urllib.request；未安裝新套件 | 原 run 無紀錄 |
| no_video | 32 | thinking level | MEDIUM | MEDIUM | 相同 |
| no_video | 32 | max output tokens | 32768 | 32768 | 相同 |
| no_video | 32 | response MIME type | application/json | application/json | 相同 |
| no_video | 32 | temperature（request） | 省略，原完整 body 可證 | 省略；不補值 | 相同 |
| no_video | 32 | top_p（request） | 省略，原完整 body 可證 | 省略；不補值 | 相同 |
| no_video | 32 | top_k（request） | 省略，原完整 body 可證 | 省略；不補值 | 相同 |
| no_video | 32 | seed（request） | 省略，原完整 body 可證 | 省略；不補值 | 相同 |
| no_video | 32 | candidate count（request） | 省略，原完整 body 可證 | 省略；不補值 | 相同 |
| no_video | 32 | stop sequences（request） | 省略，原完整 body 可證 | 省略；不補值 | 相同 |
| no_video | 32 | response schema（request） | 省略，原完整 body 可證 | 省略；不補值 | 相同 |
| no_video | 32 | safety settings（request） | 省略，原完整 body 可證 | 省略；不補值 | 相同 |
| no_video | 32 | media resolution 參數（request） | 省略，原完整 body 可證 | 省略；不補值 | 相同 |
| no_video | 32 | 省略參數的服務端有效預設值 | 原 run 無紀錄 | 繼續省略僅能保證 request 相同，不能證明服務端預設未變；待確認 | 原 run 無紀錄 |
| no_video | 32 | system / user SHA256、call_id、題目／選項／順序 | 73 calls 已逐筆核對 | 逐筆原樣複製；見 request_hashes.csv / proposed_requests.jsonl | 相同 |
| no_video | 32 | 完整 request 快照 SHA256 | 73 筆對上原 input_sha256 與 manifest | 73 筆相同（影片為脫敏快照） | 相同 |
| no_video | 32 | 原實際 HTTP body bytes SHA256 | 原 run 未保存實際 HTTP bytes hash | 730筆完整body hash已重建；原捕捉封包仍無紀錄 | 原 run 無紀錄 |
| no_video | 32 | 影片全部項目 | 無影片；仍保留兩段原文 text（含 Video head_cam 前綴） | 原樣沿用；不刪改前綴 | 相同 |

### 原有影片與原無影片的差異（各自沿用，不統一）

| 項目 | 原有影片 | 原無影片 | 新 run 方案 |
| --- | --- | --- | --- |
| 唯一 body 差異 | contents[0].parts[1] inlineData video/mp4 | 移除該 part；兩段文字保留 | 各自原樣沿用，365 對已驗證 |
| HTTP client | httpx | urllib.request | 各自沿用；版本缺口待確認 |
| Timeout／連線 | timeout=900、trust_env=False、retries=0、無 keepalive | timeout=180；urllib 標準行為 | 各自沿用，不互相統一 |
| 原失敗處理 | 失敗／不確定即停；無自動重試 | 無自動重試；11/25 有獨立人工覆核 HTTP500 | 尚未準備付費 runner；不新增重試規則 |
| 原 SDK | 無 Google SDK | 無 Google SDK | 不改用 google-genai SDK |
| 收集時間 | 所選 k=8、32 Vertex 紀錄為 10/28 | 11/25（含原 pilot 保留） | 新收集時間依本次實際執行紀錄，未執行 |

以上 HTTP client 差異原本就存在；兩條件的模型 ID、endpoint、region、generationConfig 與文字一致。不得為方便而把兩個 HTTP client 換成同一套。原 client 行為與版本必須在試跑前核定。

## 1. 官方價格重新查核與 730 calls 估算

2026-12-07 已讀 Google 官方 [Vertex AI 價格入口](https://cloud.google.com/vertex-ai/generative-ai/pricing)，導向 [Google Cloud 價格頁](https://cloud.google.com/model-garden/pricing)。Gemini 4 Argon 自 2026-12-01 起 Standard／Global 費率（每百萬 tokens）：input US$4、cache read US$0.20、output（response 與 reasoning）US$20。本次不使用 Priority、Batch 或 Deferred 價格。

50% 抵扣僅列你要求的假設情境；未查證本帳戶目前有此優惠，不能當作實際應付金額。US$100 閘門一律使用未抵扣估算。舊優惠價格不沿用。費率觀察與來源見 pricing_observation.json。

下表以全部原成功 calls 的 raw usageMetadata 重新加總。output 為可見答案，不含 thinking；計價 output = output + thinking，不重複加總。cached 是 input 的子集合。費用公式：((input−cached)×4 + cached×0.2 + (output+thinking)×20) / 1e6。

| 條件 | k | calls | input | cached | output | thinking | 沿用原命中量／未抵扣 US$ | 同量／50% 抵扣 US$ | 無 cache／未抵扣 US$ | 無 cache／50% 抵扣 US$ |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| video | 8 | 292 | 11,341,863 | 6,236,085 | 31,915 | 114,899 | 24.606609 | 12.303304 | 48.303732 | 24.151866 |
| no_video | 8 | 292 | 660,055 | 0 | 31,893 | 6,487 | 3.407820 | 1.703910 | 3.407820 | 1.703910 |
| video | 32 | 73 | 3,281,670 | 0 | 30,588 | 9,210 | 13.922640 | 6.961320 | 13.922640 | 6.961320 |
| no_video | 32 | 73 | 611,218 | 0 | 30,588 | 0 | 3.056632 | 1.528316 | 3.056632 | 1.528316 |
| 合計 | — | 730 | 15,894,806 | 6,236,085 | 124,984 | 130,596 | 44.993701 | 22.496851 | 68.690824 | 34.345412 |

「有 caching」採原 run 實測 cache 命中量（僅原影片 k=8 命中 6,236,085 tokens），不是假設全部 input 可 cache，也不是本次命中保證。新交錯順序可能改變 implicit cache 命中。無 cache 估算 US$68.690824，低於 US$100，但 token 漂移、失敗成本等仍須由正式 runner 逐筆追蹤，估算不等於上限保證。未呼叫 countTokens 或任何模型 API。

## 2. 試跑狀態

未啟動。第 0 步的停止條件已觸發，故本次沒有新增原始回應、延遲、tokens、cache 命中或新舊答案比較。尚未選定兩部影片、未凍結執行順序；不將預期或舊數據填成試跑結果。當停止項目核定後，試跑須每部依序 video k=8 → video k=32 → no-video k=8 → no-video k=32，共 20 calls，且成功結果保留為正式結果。

## 3. 正式全跑與分析狀態

未啟動、未授權跨越試跑閘門。即使後續第 0、1、2 步通過，也必須另回報並等你確認後才能開始剩餘 71 部。未產生新 run 的 bootstrap CI、漂移、rescue rate 或主結論比較。舊結果 −10.7 [−13.7, −7.7] pp 僅是對照值，本次無新證據可判定是否改變。

後續分析仍須使用影片層級 bootstrap 10,000 次、seed 20261027、全部條件共用抽樣索引及配對差異；精確重現既有 docs/hd_epic_video_gain.md 與 followups 的 cohort、評分與 rescue 定義。

## 交付檔案與驗證

- alignment_audit.csv：完整並排設定表。
- request_hashes.csv：730 筆原／新快照、prompt hashes，以及可重建的無影片 wire hash；原捕捉 wire hash 欄保持空白；另列全部 730 筆重建／預定完整 wire hash。
- proposed_requests.jsonl：730 筆原樣複製的預定 JSON；影片列為脫敏快照，明標 NOT_SENDABLE，不可拿來送 API。
- media_audit.csv：73 部原影片 SHA256、bytes、時間窗口、480×480 解析度與遠端原檔驗證通過狀態。
- baseline_per_field.csv：4,672 列配對舊答案（2 個 k × 2,336 targets），供未來漂移分析；不含任何新預測。
- cost_estimate.csv、pricing_observation.json：原 usage 估算與本次官方查價。
- source_provenance.json：使用的原檔與逐 call 原紀錄 SHA256；絕對路徑保留供追溯，無憑證。
- audit.py、audit_stdout.json、audit_status.json：可重跑的離線稽核及其結果。
- task_plan.md、findings.md、progress.md：本任務停止點與下一步。

驗證：離線稽核內建 assertions 已通過：原 manifest／runner／adapter hashes、指定無影片分支輸入位元組、730 個 call request／snapshot hashes、四組 cohort、73 個媒體對應、兩條件只差唯一媒體 part、全部原 response modelVersion 與 usage 非負。未改動原結果或既有環境。


## 2026-12-07 補查：使用者同意繼續後

繼續範圍為只讀補查原環境與影片，未修改任何舊環境、舊結果或影片，未新增模型 API 呼叫。

- 找到 10/16 Azure setup_receipt：Python 3.12.3；同批 requirements-frozen.txt：httpx 0.28.1、httpcore 1.0.9。較早 E5 baseline snapshot 也記錄 Python 3.12.3。但以上並非 10/28 Argon 實際執行時的完整環境快照，不能把缺口改標為已通過。
- 本機 /usr/bin/python3 為 3.9.6，沒有 httpx。僅讀取版本，未安裝或修改任何依賴；不能直接把本機環境當成原影片環境。
- 原主機 azureuser@172.191.169.231 可達；以 BatchMode、StrictHostKeyChecking=yes、UpdateHostKeys=no 嘗試只讀 SSH，回傳 Permission denied (publickey,password)，遠端命令未執行。沒有變更 SSH 設定或 known_hosts。
- 已檢查 e5_all_v2_20261020、e5_repair_20261019、vertex_argon_full_size8_20261028 的既有 evidence.tar.gz 目錄清單，均沒有 MP4／MOV／MKV，不能從這三份備份取回 canonical clips。
- 重新搜尋原影片 process.log 與 11/25 無影片 log／call 紀錄，仍未找到實際 runner 的 Python／httpx 版本資訊。

下一個必要輸入：可登入原 Azure 主機的 SSH 金鑰本機路徑／已設定別名，或完整 canonical clips 備份路徑。已向使用者詢問；不要貼私鑰內容。有此資訊後才能繼續只讀驗證 SHA256、byte count、ffprobe 與原 runtime，再重新判定設定閘門。

補查原始證據、檔案 SHA256 與 archive inventory 見 followup_evidence_20261207.json。第 2、3 步仍未啟動，累計費用 US$0。


## 2026-12-07 遠端補查完成：SSH 已恢復

使用者提供登入方式後，成功以密碼認證連上原主機；憑證僅用於互動式 SSH，沒有寫入任何產出或 Git。16 vCPU、約125 GiB RAM、根磁碟可用約310 GB，足夠本工作；不需要 GPU。

### 原影片與 request

73/73 個 canonical clips 的實際 SHA256 與位元組數完全符合凍結 manifest。原專案 bundled FFmpeg 7.0.2 只讀檢查：全部480×480、2fps、無音軌。沒有下載替代影片或重新編碼；可直接從原路徑讀取。

365/365 個有影片 request 的媒體脫敏快照與原 snapshot hash 完全相同，且已從相同原影片位元組、原 snapshot_for 與原 Azure 目前 httpx 0.28.1 重建完整 HTTP JSON bytes SHA256。加上365個無影片 body，共730個重建／預定完整 body hashes 皆已列入 request_hashes.csv。這仍是重建，不能改稱歷史原封包 hash。兩條件只差媒體 part 的 JSON 結構檢查仍通過。

遠端原 runner、adapter、requests、plan、per_call.csv、per_field.csv 全部 SHA256 與本機凍結副本吻合，未改動。遠端程式從 stdin 的 base64 載入，使用 -B 禁止寫入 pycache；沒有安裝依賴、寫入原目錄或呼叫 API。

### 具體待核定執行環境

- 有影片預定沿用原 Azure `/home/azureuser/Capstone-14/.venv/bin/python`：目前完整版本 `3.12.3 (main, Nov 25 2026, 18:13:16) [GCC 13.3.0]`，httpx0.28.1、httpcore1.0.9。套件metadata修改時間在10/16，與當時setup版本相符，但Python build是11/25，沒有10/28完整runtime快照可證完全相同。
- 無影片預定沿用原本機 `/usr/bin/python3` 與原urllib.request程式：目前Python3.9.6（build2024-10-04），但11/25原run沒有保存完整runtime版本，不能把目前值當作當時已證實的值。
- 不改為同一SDK或同一HTTP client，不安裝／升級任何套件；generationConfig、文字、媒體、endpoint與序列化各自沿用，送出前驗完整body hash。

以上是現在可實際使用的具體值，與初輪「待恢復原環境後決定」不同，已依使用者第0步規則提交核定問題。尚未選擇上述runtime執行付費試跑；後端預設、不可變模型revision與歷史原封包證據限制亦須一併保留。第3步仍須在試跑報告後另行確認。

### 稽核程式診斷紀錄

第一次只讀程式因沒有獨立ffprobe停止，沒有安裝；改用既有專案metadata檢查方式。第二次尺寸regex誤認codec fourcc為解析度，保存失敗原因並修正為逗點後的尺寸欄，針對實際FFmpeg輸出加入assert自檢。第三次完整驗證通過。兩次失敗均屬稽核程式診斷，沒有發出模型請求或改動影片。

原始只讀程式與結果：remote_readonly_audit.py、remote_readonly_audit_result_attempt3.json。前兩次失敗亦保留結構化紀錄。模型API仍為0 calls，US$0。價格查核與估算不變：未抵扣$44.993701（原cache命中量）／$68.690824（無cache）。
