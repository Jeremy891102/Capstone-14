逐影片同時段配對重跑（整批跨12/7–12/9）的k=8→32影片增益變化為 -7.58 [-10.70, -4.41] pp；原本影片增益隨k增加而下降的主結論仍獲支持。

# HD-EPIC Argon k=8／32 配對同時段重跑

完整730/730主樣本calls，73影片×32題＝2,336個共同localization targets／條件／k；保留20筆試跑，不重跑。實際745次模型嘗試：744筆成功回應（含時間中斷後重收前的14筆），1筆逾時usage未知。僅使用Vertex Global gemini-4-argon一般線上generateContent，thinkingLevel=MEDIUM。

## 設定對齊與已核定的證據限制

全部實際完整request body hashes均與凍結預期值一致；有／無影片每一對body只差唯一inlineData影片part，system/user全文、題目、選項及順序不變。73部原canonical clips的SHA256與bytes完全一致，均480×480、2fps、無音軌；時間窗口逐片沿用。原始資料、環境與舊結果未修改，沒有刪檔或影片重編碼。

原影片採httpx、無影片採urllib.request，新run各自沿用；不為方便統一。使用者已明確接受以下歷史證據限制：原run未凍結完整runtime版本、服務端省略參數的有效預設、不可變模型revision及歷史實際HTTP封包hash。影片完整body hash由相同原bytes與保留的原Azure目前httpx重建；不能誤稱原封包已捕捉。

有影片執行於原Azure .venv：Python3.12.3（build2026-11-25）、httpx0.28.1、httpcore1.0.9；無影片於原本機/usr/bin/python3：Python3.9.6／urllib.request。未安裝或升級依賴。所有回應modelVersion均通過gemini-4-argon檢查。

| 條件 | k | 項目 | 原run | 本次沿用值 | 判定 |
| --- | --- | --- | --- | --- | --- |
| video | 8 | model ID / response modelVersion | gemini-4-argon / gemini-4-argon | 相同 ID；回應版本全數實測一致 | 相同 |
| video | 8 | 不可變模型 revision | 原 run 無紀錄 | 不新增 revision；是否接受無法證明權重固定待確認 | 原 run 無紀錄 |
| video | 8 | endpoint | https://aiplatform.googleapis.com/v1/projects/663601952811/locations/global/publishers/google/models/gemini-4-argon:generateContent | https://aiplatform.googleapis.com/v1/projects/663601952811/locations/global/publishers/google/models/gemini-4-argon:generateContent | 相同 |
| video | 8 | region / API | Global / POST generateContent（非 Batch API） | 原樣沿用 | 相同 |
| video | 8 | SDK / HTTP client | httpx；未使用 Google SDK | httpx；未使用 Google SDK | 相同 |
| video | 8 | HTTP client / Python 版本 | 原 Argon 執行時無凍結紀錄；較早10/16 Azure為Python3.12.3/httpx0.28.1 | 已核定：原 Azure .venv；Python 3.12.3 (main, Nov 25 2026, 18:13:16) [GCC 13.3.0]；httpx 0.28.1 | 原 run 無紀錄 |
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
| no_video | 8 | model ID / response modelVersion | gemini-4-argon / gemini-4-argon | 相同 ID；回應版本全數實測一致 | 相同 |
| no_video | 8 | 不可變模型 revision | 原 run 無紀錄 | 不新增 revision；是否接受無法證明權重固定待確認 | 原 run 無紀錄 |
| no_video | 8 | endpoint | https://aiplatform.googleapis.com/v1/projects/663601952811/locations/global/publishers/google/models/gemini-4-argon:generateContent | https://aiplatform.googleapis.com/v1/projects/663601952811/locations/global/publishers/google/models/gemini-4-argon:generateContent | 相同 |
| no_video | 8 | region / API | Global / POST generateContent（非 Batch API） | 原樣沿用 | 相同 |
| no_video | 8 | SDK / HTTP client | urllib.request（Python 標準函式庫）；未使用 Google SDK | urllib.request（Python 標準函式庫）；未使用 Google SDK | 相同 |
| no_video | 8 | HTTP client / Python 版本 | 原 Argon 執行時無凍結紀錄；較早10/16 Azure為Python3.12.3/httpx0.28.1 | 已核定：原11/25本機 /usr/bin/python3 現為3.9.6；urllib.request；未安裝新套件 | 原 run 無紀錄 |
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
| video | 32 | model ID / response modelVersion | gemini-4-argon / gemini-4-argon | 相同 ID；回應版本全數實測一致 | 相同 |
| video | 32 | 不可變模型 revision | 原 run 無紀錄 | 不新增 revision；是否接受無法證明權重固定待確認 | 原 run 無紀錄 |
| video | 32 | endpoint | https://aiplatform.googleapis.com/v1/projects/663601952811/locations/global/publishers/google/models/gemini-4-argon:generateContent | https://aiplatform.googleapis.com/v1/projects/663601952811/locations/global/publishers/google/models/gemini-4-argon:generateContent | 相同 |
| video | 32 | region / API | Global / POST generateContent（非 Batch API） | 原樣沿用 | 相同 |
| video | 32 | SDK / HTTP client | httpx；未使用 Google SDK | httpx；未使用 Google SDK | 相同 |
| video | 32 | HTTP client / Python 版本 | 原 Argon 執行時無凍結紀錄；較早10/16 Azure為Python3.12.3/httpx0.28.1 | 已核定：原 Azure .venv；Python 3.12.3 (main, Nov 25 2026, 18:13:16) [GCC 13.3.0]；httpx 0.28.1 | 原 run 無紀錄 |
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
| no_video | 32 | model ID / response modelVersion | gemini-4-argon / gemini-4-argon | 相同 ID；回應版本全數實測一致 | 相同 |
| no_video | 32 | 不可變模型 revision | 原 run 無紀錄 | 不新增 revision；是否接受無法證明權重固定待確認 | 原 run 無紀錄 |
| no_video | 32 | endpoint | https://aiplatform.googleapis.com/v1/projects/663601952811/locations/global/publishers/google/models/gemini-4-argon:generateContent | https://aiplatform.googleapis.com/v1/projects/663601952811/locations/global/publishers/google/models/gemini-4-argon:generateContent | 相同 |
| no_video | 32 | region / API | Global / POST generateContent（非 Batch API） | 原樣沿用 | 相同 |
| no_video | 32 | SDK / HTTP client | urllib.request（Python 標準函式庫）；未使用 Google SDK | urllib.request（Python 標準函式庫）；未使用 Google SDK | 相同 |
| no_video | 32 | HTTP client / Python 版本 | 原 Argon 執行時無凍結紀錄；較早10/16 Azure為Python3.12.3/httpx0.28.1 | 已核定：原11/25本機 /usr/bin/python3 現為3.9.6；urllib.request；未安裝新套件 | 原 run 無紀錄 |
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

「原run無紀錄」不因使用者接受而改標相同；可驗證值逐項核對。兩條件的JSON值僅差影片part；原HTTP client／timeout與wire序列化方式不同則各自沿用：影片httpx compact JSON、900秒、trust_env=False、retries=0、無keepalive；無影片urllib使用原json.dumps空白／ASCII escaping、180秒。不把兩條件原本不同的wire格式互相統一。

## 執行時段、日期與故障紀錄

實際收集日期（America/New_York）：2026-12-07, 2026-12-08, 2026-12-09。整批是否單一曆日：False；每部影片的兩條件是否同一曆日完成：True。

試跑兩部在12/7，依原規則保留；62部配對在12/8完成，004與其餘8部在12/9接續後完成。因此不能宣稱全部730calls都在同一曆日，但兩條件在各日期使用相同影片與題目，沒有原先「有影片在10月、無影片在11月」的條件與日期混淆。

完整影片順序以seed20261027打亂並凍結於execution_order.json。每部依序有影片k8×4→有影片k32×1→無影片k8×4→無影片k32×1；不並行。試跑20筆計入正式結果。12/8首次啟動遭SSH在認證前Connection refused，未送模型API；恢復後按覆核紀錄接續，未回填午夜時間。

| 東岸日期 | 條件 | k | calls | 題目數 |
| --- | --- | --- | --- | --- |
| 2026-12-07 | no_video | 8 | 8 | 64 |
| 2026-12-07 | no_video | 32 | 2 | 64 |
| 2026-12-07 | video | 8 | 8 | 64 |
| 2026-12-07 | video | 32 | 2 | 64 |
| 2026-12-08 | no_video | 8 | 248 | 1984 |
| 2026-12-08 | no_video | 32 | 62 | 1984 |
| 2026-12-08 | video | 8 | 248 | 1984 |
| 2026-12-08 | video | 32 | 62 | 1984 |
| 2026-12-09 | no_video | 8 | 36 | 288 |
| 2026-12-09 | no_video | 32 | 9 | 288 |
| 2026-12-09 | video | 8 | 36 | 288 |
| 2026-12-09 | video | 32 | 9 | 288 |

### 058休眠中斷與完整區塊重收

12/8 12:20:04系統發生Clamshell Sleep；12:20:05開始的058無影片k32原180秒呼叫未收到HTTP回應或usage，wall時間跨休眠至13:10:44。15:26開蓋恢復後覆核。為避免該片兩條件相隔數小時，保留原9筆成功與1筆timeout原檔，另將058全部10個完全相同request重收一次；主樣本固定選擇完整連續的attempt_2，並非依答案或準確率挑選，決策與程式均在新回應前保存。另有004因跨日配對中斷而整組重收，詳下；20筆pilot不重跑。

原058回應位於calls/；重收位於block_retries/hdepic-dense-058/attempt_2/。所有紀錄均保留，原9筆成功費用仍計入總額，逾時費用未知而不當作零；保守預留US$4.849664。原HTTP client／180與900秒timeout、模型與generationConfig完全不變，API呼叫AST與wire hash均核對。收集期間只以caffeinate -i暫時防閒置睡眠，未修改永久電源偏好或既有環境。

### 004程序中斷、回應回收與配對重收

12/8本機收集程序消失，原因未確認，不能直接歸因休眠；004原5筆有影片其實已在Azure完成，但最後3筆未傳回本機。12/9 SSH恢復後，先只讀回收660個遠端call/start檔，所有既有檔逐bytes一致，沒有重送這3筆。因004無影片尚未送出，為使同片兩條件連續同日，於看完整效果前固定將004完整10-call區塊重收至block_retries/hdepic-dense-004/attempt_2/，原5筆成功費用US$0.4384312與原檔保留。決策、來源hash與程式在新回應前凍結於delivery_interruption_review_20261209.json及full_manifest_after_delivery_20261209.json。004與058合計14筆未選入主分析的成功回應仍全數計費；未更改模型、request、SDK或180/900秒timeout。續跑採與tool host分離的本機程序、暫時caffeinate -i，不修改既有環境。

### 嚴格12/8單日敏感度（預先聲明的次要分析）

主分析保留全部73部／2,336題不變。此處只看12/8完成的62部／1,984題，old亦限制完全相同62部；使用另一套62影片×10,000共用抽樣索引、seed20261027。原71部12/8計畫因中斷而無法完成，原聲明保留；12/9在新回應與完整效果分析前，按已完成日期固定62部子集，見calendar_sensitivity_amendment_20261209.json。

影片增益k8→32變化：old同子集 -11.90 [-15.17, -8.67] pp；new單日 -9.07 [-12.35, -5.70] pp；new減old同子集 +2.82 [-1.41, +6.91] pp。此結果不取代完整73影片的主結果。

## 準確率與影片增益

單位為百分比／百分點；括號為95% CI。所有條件共用排序73個report_id與同一10,000×73抽樣索引，seed20261027；以影片為群集，np.quantile取2.5%／97.5%。差異由每次共用抽樣的差值計算。

| run | k | 有影片準確率 % | 無影片準確率 % | 影片增益 pp |
| --- | --- | --- | --- | --- |
| old | 8 | 66.44 [62.97, 69.91] | 32.28 [29.71, 34.85] | 34.16 [30.74, 37.59] |
| old | 32 | 61.26 [58.18, 64.38] | 37.80 [34.85, 40.75] | 23.46 [20.51, 26.41] |
| new | 8 | 64.81 [61.34, 68.28] | 33.26 [31.12, 35.49] | 31.55 [27.95, 35.06] |
| new | 32 | 61.34 [57.88, 64.77] | 37.37 [34.76, 40.07] | 23.97 [20.68, 27.27] |

| run | k8→32 有影片變化 pp | 無影片變化 pp | 影片增益變化 pp |
| --- | --- | --- | --- |
| old | -5.18 [-7.45, -2.95] | +5.52 [+3.08, +8.05] | -10.70 [-13.74, -7.71] |
| new | -3.47 [-5.65, -1.33] | +4.11 [+1.71, +6.46] | -7.58 [-10.70, -4.41] |

主對照：舊值 -10.70 [-13.74, -7.71] pp；本次 -7.58 [-10.70, -4.41] pp。本次增益變化減舊值為 +3.12 [-0.47, +6.76] pp（新舊配對CI）。

## 漂移檢查

| 條件 | k | 新−舊準確率 pp（配對95%CI） | 逐題答案一致率 % |
| --- | --- | --- | --- |
| video | 8 | -1.63 [-3.38, +0.13] | 80.09 |
| video | 32 | +0.09 [-1.93, +2.14] | 70.33 |
| no_video | 8 | +0.98 [-1.07, +3.04] | 59.89 |
| no_video | 32 | -0.43 [-2.74, +1.88] | 54.07 |

四個條件的新減舊準確率配對95% CI皆包含0；逐題答案一致率僅54.07%至80.09%，因此不能把未檢出準確率差異解讀為輸出完全穩定。主增益變化的新減舊為+3.125 pp，CI包含0；這不構成兩次效果完全相同的證明。

## 救回比例

定義：該k無影片答錯的題目中，有影片答對的比例。bootstrap每次先加總抽樣影片的分子、分母，再取比值；不平均各影片比例。

| run | k | 無影片答錯題數 | 影片救回題數 | 救回比例 %（95%CI） |
| --- | --- | --- | --- | --- |
| old | 8 | 1582 | 964 | 60.94 [57.39, 64.49] |
| old | 32 | 1453 | 773 | 53.20 [50.14, 56.35] |
| new | 8 | 1559 | 928 | 59.53 [55.86, 63.11] |
| new | 32 | 1463 | 781 | 53.38 [49.60, 57.23] |

| k | 新−舊救回比例 pp（配對95%CI） |
| --- | --- |
| 8 | -1.41 [-3.68, +0.86] |
| 32 | +0.18 [-2.71, +3.08] |

舊救回比例與hd_epic_video_gain_followups逐項重現：k8為60.9355 [57.3902,64.4932]%，k32為53.2003 [50.1362,56.3476]%。舊增益變化及救回CI的重現檢查、與原122B分析抽樣索引完全相同的檢查均已通過，見analysis_baseline_check.json。

## Tokens與費用

12/7、12/8及12/9重讀[Google官方價格頁](https://cloud.google.com/model-garden/pricing)：Standard／Global每百萬tokens input US$4、cached input US$0.20、output含thinking US$20。以下為744個成功回應的已知usage按官方價估算，非帳單；逾時1筆usage不明，不以零填入其tokens／費用。可見output與thinking只加總一次，cached為input子集。

| 條件 | k | 實際嘗試 | 主樣本calls | usage未知 | input已知 | cached已知 | output已知 | thinking已知 | 已知 US$ | 未知預留 US$ |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| video | 8 | 300 | 292 | 0 | 11614735 | 2728097 | 32735 | 93793 | 38.622731 | 0.000000 |
| video | 32 | 75 | 73 | 0 | 3362143 | 1398758 | 31426 | 19700 | 9.155812 | 0.000000 |
| no_video | 8 | 296 | 292 | 0 | 669123 | 0 | 32010 | 10657 | 3.529832 | 0.000000 |
| no_video | 32 | 74 | 73 | 1 | 611218 | 0 | 30521 | 0 | 3.055292 | 4.849664 |

累計已知未抵扣用量估算 **US$54.363667**（包含試跑US$1.4239748及未選入主樣本的14筆成功回應US$1.270385）；另有1筆timeout未知費用，預留US$4.849664，保守總額上界 **US$59.213331**，未超過US$100。格式錯誤0；傳輸逾時1次，沒有把未知計費當成零。

730筆主樣本本身US$53.093282。同範圍的原token估算（沿用原cache命中量）US$44.993701，假設50%抵扣US$22.496851；無cache US$68.690824，假設抵扣US$34.345412。50%抵扣僅為情境，不代表目前帳戶資格。兩片pilot曾外推全730calls約US$51.975；主樣本費用與原cache估算差US$+8.099581。額外重收／未知費用另列，不混入此730筆估算比較。

## 產出與驗證

- per_field.csv：四條件共9,344筆新舊逐題配對、準確性與一致性。
- per_call.csv：730筆主樣本tokens、費用、延遲、日期、implicit cache與實際／預期wire hashes；attempts_per_call.csv保留全部745嘗試與計費範圍。
- accuracy_and_gain.csv、k_changes.csv、drift.csv、gain_change_drift.csv：主結果與新舊配對差。
- rescue_rates.csv、rescue_drift.csv、per_video.csv、bootstrap_indices.npy：救回比例與可重現影片層級統計。
- calls/、attempts/、full_raw_response_hashes.json：原始回應、開始紀錄與hash。
- request_hashes.csv、media_audit.csv、alignment_audit.csv：730筆凍結request hash與逐片媒體／設定對齊證據。
- execution_order.json、pilot_execution_log.csv、calendar_audit.csv、full_events.jsonl：固定順序、試跑與實際日期紀錄。
- pilot_report.md、pilot_summary.json、full_authorization_20261208.json：試跑結果與使用者核定紀錄。
- 各manifest、source_provenance.json、artifacts_sha256.json：程式、原資料與產出的完整性證據。

獨立離線核對通過：730個主樣本wire SHA、9,344筆raw JSON直接評分、745個attempt的Decimal計費、744個成功回應的prompt/output/thinking token總和、原751份source hashes及20個pilot raw hashes、直接逐次計算10,000組bootstrap主結果。Azure375個call與375個start檔全部與本機逐bytes一致；每片10call收集窗口最長268.943秒（約4分29秒），73片均同日完成兩條件。見completion_audit.json及remote_final_receipts_20261209.json。

所有原run結果、原影片、凍結requests與生成環境未改，沒有刪檔。主樣本每個預定case恰使用一次；058與004因時間中斷而整組重收的舊14成功也完整保留並計費，不宣稱沒有重複嘗試。20筆pilot不重跑；未切換模型、provider、SDK、Batch API或生成參數。
