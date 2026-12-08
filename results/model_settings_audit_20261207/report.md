# 模型設定稽核（2026-12-07）

稽核用途：論文 §2.3 與附錄 A。僅讀既有設定、凍結 request、log、API 回應與其離線封存；未呼叫模型 API、未使用 GPU、未修改來源檔。只新增本目錄的 settings.csv 與 report.md。

## 範圍與讀法

- 一列一個「模型 × 資料集」，共 8 列。未找到 Qwen3.5-122B × HD-EPIC、Qwen3-VL-8B × CC4D 的已執行研究條件證據，因此不列；這不是宣稱它們從未執行。
- 核心批次、oracle、reference、保留的 E6/Q2 延伸與 gate 診斷分別保留條件名稱。採樣的單純 access check、未執行設定，以及非指定模型不納入。不能把 supplementary/gate 設定當作主結果設定。
- CAPSTONE = `/Users/jeremy/Documents/ChatGPT/Capstone`；HIST = `/Users/jeremy/Documents/Codex/2026-10-06/git/outputs`。歷史路徑由凍結 manifest 引用，且已確認本機存在。所有證據以這兩個根目錄解析；`#` 後為 JSON 欄位、陣列索引或 log 事件，`:L` 為 JSONL 行號。
- settings.csv 每個設定欄為 JSON 陣列：value、conditions（Cxxx）、evidence_examples（最多三個逐值證據）、source_occurrences。每個條件完整列在 collection_dates_by_condition；provenance_metadata 記錄下載來源與版本限制。每個不同值均有來源，不以模型名稱推定缺值。
- 時間使用 UTC（Z），Unix 秒以 UTC 轉換。first/last_call_started_at 是已記錄的最早/最晚發起；另列最後完成時間。只有 run/session 邊界或檔名日期時，逐 call 時間寫「無紀錄」，不以建立時間、mtime、run結束時間代替。
- observed_records 是本次讀到的證據筆數，不是獨立呼叫數：包含 final export、resume/重用副本、歷史重試和失敗記錄。同一回應可能出現在多個封存；不據此估計樣本數或成本。resume 沒有重新發起的副本不補造新時間。
- `null`、缺欄位、無法連結到指定批次的值一律「無紀錄」。`temperature=0`、`do_sample=false`、reasoning_tokens=0/null 是不同證據；不互相代換。模型 config 的 transformers_version 是模型序列化版本，不能當 runtime 版本。
- video_token_budget 與 max_model_len 是不同欄位；未將實際 prompt token 數當作預算。無影片條件仍可能保存 fps、processor 等未使用選項，不能據此宣稱送入影片或音訊。

## 1. Flash-Lite 有沒有開 thinking？

**無紀錄，無法確認有開或關。** HD-EPIC 與 CC4D 保留的 generation 沒有 thinkingConfig／enable_thinking；response.reasoning_tokens 為 null 或統計時填入 0，不能證明 thinking 關閉。HD-EPIC 主資料為 temperature 0、max_output_tokens 2048；CC4D 為 temperature 0、4096。

證據：`CAPSTONE/argon_oracle/results/hd_epic_q40_v1_gemini35_flash_lite_20261020/data/all_model_inputs_outputs.jsonl.gz` 的 request.generation、response.usage.reasoning_tokens；`CAPSTONE/argon_oracle/results/cc4d_answer_types_v1_gemini35_flash_lite_20261103/**/run.json` 的 generation。

## 2. Argon 在 CC4D 與 HD-EPIC 的 thinking、temperature、max tokens

- **HD-EPIC：thinkingLevel=MEDIUM；temperature 無紀錄（實際 wire body 沒有指定）；maxOutputTokens=32768。** OpenRouter 歷史批次使用 `reasoning={effort:medium,exclude:true}`、`max_tokens=32768`，是另一種傳輸表示。不能把 source_request 中來源模型的 temperature 0 回填到實際 Argon wire body。
- **CC4D：thinking 無紀錄；temperature=0；max_output_tokens=8192。** oracle 凍結 run／requests 可確認這兩個生成值；k32 主批次同值來自現存 YAML，保留評分 rows 證明對應條件跑過，但不等於逐次 wire body 的證明。
- 因此輸出上限確實不同；HD-EPIC 明寫 MEDIUM，CC4D 無開關紀錄，不能斷言 CC4D 關閉 thinking；temperature 的記錄方式不同，不能宣稱已知兩邊實際 temperature 都為 0。

證據：`HIST/vertex_argon_full_size8_20261028/evidence/calls/*.json#wire_input.body.generationConfig`、`HIST/vertex_argon_full_size16_20261028/experiment.log#wire_input.body.generationConfig`、`CAPSTONE/argon_oracle/runs/argon_oracle_remaining931/run.json#generation`、同 run 的 `snapshot/requests.jsonl#generation`；`CAPSTONE/argon_oracle/experiments/cc4d_k32*/**/config.yaml#generation`。

## 3. Qwen3-VL-8B／32B 是否用 temperature 0？max tokens 多少？

- **8B × HD-EPIC 有影片：temperature 無紀錄；do_sample=false；max_new_tokens=2048。** 這是 greedy 設定的直接紀錄，不能改寫成明確指定 temperature 0。無影片封存只有 prompt/answer 與 run 摘要，temperature、max tokens 都是無紀錄。
- **32B × HD-EPIC：HF 有影片批次 do_sample=false、max_new_tokens=2048，temperature 無紀錄；vLLM 加速批次明寫 temperature=0、top_p=1、max_tokens=2048。** 無影片批次的 decoding 設定無紀錄。
- **32B × CC4D：現有 request 的 temperature=0；max tokens 有 2048、4096、8192。** `q32_base*` 等早期批次有 2048；k32/reference 等批次有 4096；oracle/F_32B/20261207 retry 有 8192。不能用單一 token 上限描述所有批次。

證據：`CAPSTONE/capacity_audit/hd_inventory.json#[].record.config`／`sampling`；`CAPSTONE/capacity_audit/log_inventory.json#rows[].request.generation`；`CAPSTONE/qwen_oracle_single/experiments/qwen_oracle_single_20261207/raw/**/request_audit.json#temperature,max_tokens`。各值與對應條件見 CSV。

## 4. 不同 k、有影片／無影片之間是否完全一致？

**不能宣稱完全一致。** 輸出上限、推論框架、影片解析度與 token 預算確有差異；另外缺少的欄位不代表相同。下面區分可直接確認的設定差異與證據缺口。

- Argon × HD-EPIC：已讀 wire 生成設定在主批次各 k 與有／無影片間一致為 MEDIUM、32768，temperature/top_p 皆無紀錄；歷史 OpenRouter 與 Vertex 的 model ID、endpoint、JSON/reasoning 表示不同。時間窗口與影片內容本來就不同，不能當作參數漂移；不能因缺值稱全部設定一致。
- Argon × CC4D：現有主批次 YAML／oracle 凍結 generation 均 temperature 0、8192、JSON；thinking 與主批次逐次 wire／日期缺失，完全一致仍無法驗證。oracle 使用 step 視窗（k=2個欄位），主批次使用 full-report 視窗。
- Flash-Lite：HD-EPIC 各已記錄 k 生成值為 0／2048，CC4D 各已記錄 k 為 0／4096；thinking、top_p 無紀錄。沒有足夠無影片資料可做完整對照。
- Qwen3-VL-32B × CC4D：2048／4096／8192 已構成生成設定差異；歷史 k32 的 video_token_budget=230000、解析度自適應，oracle 的 step clips 記錄480高。20261207 server 預設 top_p=0.8（request未指定），歷史 top_p 無紀錄；temperature 仍以request的0為準。
- Qwen3-VL-32B × HD-EPIC：同一結果集合混有 HF 與 vLLM；vLLM 有 temperature=0/top_p=1，HF 不記 temperature；無影片 decoding 設定缺失。不能把差異全部歸因於 k 或是否有影片。
- Qwen3-VL-8B × HD-EPIC：有影片 max_new_tokens=2048、do_sample=false；placement 等執行條件不同（見逐call config），無影片生成設定缺失，無法證實成對條件一致。
- Qwen3.5-122B × CC4D：enable_thinking=false、temperature=0；主 gate3 k8/kall 與 E_122B 無影片 max_tokens=4096；F_122B／oracle step clips=8192；診斷 gate 有2048。step clip 與 full-report 的 media geometry 不同。

## 各模型 × 資料集：完整值、來源與條件日期

### Argon × HD-EPIC

- 完整模型ID／served alias：gemini-4-argon；條件 C019,C020,C021,C022,C023,C024,C025,C026,C027,C028,C029,C030,C031,C032,C033,C035,C036,C039,C040,C041,C042,C043,C044,C045。證據：`CAPSTONE/.worktrees/hd-epic-argon-sameday-rerun/results/hd_epic_argon_sameday_k8_k32_20261207/calls/no_video__k32__hdepic-dense-024__batch-1.json#wire_input.body.model / wire_input.url / request.model`。
- 完整模型ID／served alias：google/gemini-4-argon；條件 C034,C037,C038。證據：`HIST/argon_full_size8_20261022/evidence/calls/hdepic-dense-001__batch-1.json#wire_input.body.model / wire_input.url / request.model`。
- API回應版本字串：gemini-4-argon；條件 C019,C020,C021,C022,C023,C024,C025,C026,C027,C028,C029,C030,C031,C032,C035,C036,C039,C040,C041,C042,C043,C044,C045。證據：`CAPSTONE/.worktrees/hd-epic-argon-sameday-rerun/results/hd_epic_argon_sameday_k8_k32_20261207/calls/no_video__k32__hdepic-dense-024__batch-1.json#raw_response.modelVersion / response_model`。
- API回應版本字串：google/gemini-4-argon；條件 C034,C037,C038。證據：`HIST/argon_full_size8_20261022/evidence/calls/hdepic-dense-001__batch-1.json#raw_response.modelVersion / response_model`。
- API回應版本字串：無紀錄；條件 C033。證據：`CAPSTONE/results/hd_epic_argon_novideo_batching_20261125/attempt_history/reviewed_http500_001/k4__hdepic-dense-045__batch-8.json#raw_response.modelVersion / response_model`。
- Endpoint／server綁定：https://aiplatform.googleapis.com/v1/projects/663601952811/locations/global/publishers/google/models/gemini-4-argon:generateContent；條件 C019,C020,C021,C022,C023,C024,C025,C026,C027,C028,C033,C035,C036,C039,C040,C041,C042,C043,C044,C045。證據：`CAPSTONE/argon_novideo/cost_pilot_results/calls/k16__hdepic-dense-001__batch-1.json#wire_input.url / wire_url`。
- Endpoint／server綁定：https://openrouter.ai/api/v1/chat/completions；條件 C034,C037,C038。證據：`HIST/argon_full_size8_20261022/evidence/calls/hdepic-dense-001__batch-1.json#wire_input.url / wire_url`。
- Endpoint／server綁定：無紀錄；條件 C029,C030,C031,C032。證據：`CAPSTONE/.worktrees/hd-epic-argon-sameday-rerun/results/hd_epic_argon_sameday_k8_k32_20261207/calls/no_video__k32__hdepic-dense-024__batch-1.json#wire_input.url / wire_url`。
- Region：global；條件 C019,C020,C021,C022,C023,C024,C025,C026,C027,C028,C033,C034,C035,C036,C037,C038,C039,C040,C041,C042,C043,C044,C045。證據：`CAPSTONE/argon_novideo/cost_pilot_results/calls/k16__hdepic-dense-001__batch-1.json#wire_input.url / wire_url / wire_input.body.provider.only`。
- Region：無紀錄；條件 C029,C030,C031,C032。證據：`CAPSTONE/.worktrees/hd-epic-argon-sameday-rerun/results/hd_epic_argon_sameday_k8_k32_20261207/calls/no_video__k32__hdepic-dense-024__batch-1.json#wire_input.url / wire_url / wire_input.body.provider.only`。
- 權重來源／本機路徑：無紀錄；條件 C019,C020,C021,C022,C023,C024,C025,C026,C027,C028,C029,C030,C031,C032,C033,C034,C035,C036,C037,C038,C039,C040,C041,C042,C043,C044,C045。證據：`CAPSTONE/.worktrees/hd-epic-argon-sameday-rerun/results/hd_epic_argon_sameday_k8_k32_20261207/calls/no_video__k32__hdepic-dense-024__batch-1.json#欄位不存在／無可用證據`。
- 權重revision：無紀錄；條件 C019,C020,C021,C022,C023,C024,C025,C026,C027,C028,C029,C030,C031,C032,C033,C034,C035,C036,C037,C038,C039,C040,C041,C042,C043,C044,C045。證據：`CAPSTONE/.worktrees/hd-epic-argon-sameday-rerun/results/hd_epic_argon_sameday_k8_k32_20261207/calls/no_video__k32__hdepic-dense-024__batch-1.json#欄位不存在／無可用證據`。
- 量化：無紀錄；條件 C019,C020,C021,C022,C023,C024,C025,C026,C027,C028,C029,C030,C031,C032,C033,C034,C035,C036,C037,C038,C039,C040,C041,C042,C043,C044,C045。證據：`CAPSTONE/.worktrees/hd-epic-argon-sameday-rerun/results/hd_epic_argon_sameday_k8_k32_20261207/calls/no_video__k32__hdepic-dense-024__batch-1.json#欄位不存在／無可用證據`。
- 推論框架與版本：無紀錄；條件 C019,C020,C021,C022,C023,C024,C025,C026,C027,C028,C029,C030,C031,C032,C033,C034,C035,C036,C037,C038,C039,C040,C041,C042,C043,C044,C045。證據：`CAPSTONE/.worktrees/hd-epic-argon-sameday-rerun/results/hd_epic_argon_sameday_k8_k32_20261207/calls/no_video__k32__hdepic-dense-024__batch-1.json#欄位不存在／無可用證據`。
- Thinking：{"effort":"medium","exclude":true}；條件 C034,C037,C038。證據：`HIST/argon_full_size8_20261022/evidence/calls/hdepic-dense-001__batch-1.json#wire_input.body.reasoning`。
- Thinking：{"thinkingLevel":"MEDIUM"}；條件 C019,C020,C021,C022,C023,C024,C025,C026,C027,C028,C029,C030,C031,C032,C033,C035,C036,C039,C040,C041,C042,C043,C044,C045。證據：`CAPSTONE/.worktrees/hd-epic-argon-sameday-rerun/results/hd_epic_argon_sameday_k8_k32_20261207/calls/no_video__k32__hdepic-dense-024__batch-1.json#wire_input.body.generationConfig.thinkingConfig`。
- Temperature：無紀錄；條件 C019,C020,C021,C022,C023,C024,C025,C026,C027,C028,C029,C030,C031,C032,C033,C034,C035,C036,C037,C038,C039,C040,C041,C042,C043,C044,C045。證據：`CAPSTONE/.worktrees/hd-epic-argon-sameday-rerun/results/hd_epic_argon_sameday_k8_k32_20261207/calls/no_video__k32__hdepic-dense-024__batch-1.json#wire_input.body.generationConfig.temperature`。
- Top-p：無紀錄；條件 C019,C020,C021,C022,C023,C024,C025,C026,C027,C028,C029,C030,C031,C032,C033,C034,C035,C036,C037,C038,C039,C040,C041,C042,C043,C044,C045。證據：`CAPSTONE/.worktrees/hd-epic-argon-sameday-rerun/results/hd_epic_argon_sameday_k8_k32_20261207/calls/no_video__k32__hdepic-dense-024__batch-1.json#wire_input.body.generationConfig.topP`。
- Max output tokens：32768；條件 C019,C020,C021,C022,C023,C024,C025,C026,C027,C028,C029,C030,C031,C032,C033,C034,C035,C036,C037,C038,C039,C040,C041,C042,C043,C044,C045。證據：`CAPSTONE/.worktrees/hd-epic-argon-sameday-rerun/results/hd_epic_argon_sameday_k8_k32_20261207/calls/no_video__k32__hdepic-dense-024__batch-1.json#wire_input.body.generationConfig.maxOutputTokens`。
- JSON模式：application/json；條件 C019,C020,C021,C022,C023,C024,C025,C026,C027,C028,C029,C030,C031,C032,C033,C035,C036,C039,C040,C041,C042,C043,C044,C045。證據：`CAPSTONE/.worktrees/hd-epic-argon-sameday-rerun/results/hd_epic_argon_sameday_k8_k32_20261207/calls/no_video__k32__hdepic-dense-024__batch-1.json#wire_input.body.generationConfig.responseMimeType`。
- JSON模式：{"type":"json_object"}；條件 C034,C037,C038。證據：`HIST/argon_full_size8_20261022/evidence/calls/hdepic-dense-001__batch-1.json#wire_input.body.response_format`。
- Response schema：無紀錄；條件 C019,C020,C021,C022,C023,C024,C025,C026,C027,C028,C029,C030,C031,C032,C033,C034,C035,C036,C037,C038,C039,C040,C041,C042,C043,C044,C045。證據：`CAPSTONE/.worktrees/hd-epic-argon-sameday-rerun/results/hd_epic_argon_sameday_k8_k32_20261207/calls/no_video__k32__hdepic-dense-024__batch-1.json#wire_input.body.generationConfig.responseSchema`。
- 影片fps：無紀錄；條件 C019,C020,C021,C022,C023,C024,C025,C026,C027,C028,C029,C030,C031,C032,C033,C035,C036。證據：`CAPSTONE/.worktrees/hd-epic-argon-sameday-rerun/results/hd_epic_argon_sameday_k8_k32_20261207/calls/no_video__k32__hdepic-dense-024__batch-1.json#source_request.fps`。
- 影片fps：2.0；條件 C034,C037,C038,C039,C040,C041,C042,C043,C044,C045。證據：`HIST/argon_full_size8_20261022/evidence/calls/hdepic-dense-001__batch-1.json#source_request.fps`。
- 解析度／像素上限：無紀錄；條件 C019,C020,C021,C022,C023,C024,C025,C026,C027,C028,C029,C030,C031,C032,C033,C034,C035,C036,C037,C038,C039,C040,C041,C042,C043,C044,C045。證據：`CAPSTONE/.worktrees/hd-epic-argon-sameday-rerun/results/hd_epic_argon_sameday_k8_k32_20261207/calls/no_video__k32__hdepic-dense-024__batch-1.json#欄位不存在／無可用證據`。
- 影片token預算：無紀錄；條件 C019,C020,C021,C022,C023,C024,C025,C026,C027,C028,C029,C030,C031,C032,C033,C034,C035,C036,C037,C038,C039,C040,C041,C042,C043,C044,C045。證據：`CAPSTONE/.worktrees/hd-epic-argon-sameday-rerun/results/hd_epic_argon_sameday_k8_k32_20261207/calls/no_video__k32__hdepic-dense-024__batch-1.json#欄位不存在／無可用證據`。
- 音訊：無紀錄；條件 C019,C020,C021,C022,C023,C024,C025,C026,C027,C028,C029,C030,C031,C032,C033,C034,C035,C036,C037,C038,C039,C040,C041,C042,C043,C044,C045。證據：`CAPSTONE/.worktrees/hd-epic-argon-sameday-rerun/results/hd_epic_argon_sameday_k8_k32_20261207/calls/no_video__k32__hdepic-dense-024__batch-1.json#欄位不存在／無可用證據`。
- 時間窗口：284 種已記錄值（含缺值狀態）；完整值與逐值來源在 CSV `time_window`。例：無紀錄。來源：`CAPSTONE/.worktrees/hd-epic-argon-sameday-rerun/results/hd_epic_argon_sameday_k8_k32_20261207/calls/no_video__k32__hdepic-dense-024__batch-1.json#欄位不存在／無可用證據`。

一致性：有已記錄差異；部分欄位無紀錄，無法確認完全一致。已記錄不同值的欄位：model_id, response_model_version, endpoint, thinking, json_mode。

收集日期（UTC；數量為證據筆數；完整邊界 call ID、來源與缺失數在 CSV）：

- **C019** `argon_novideo/cost_pilot_results/calls;video=False;k=16`：first=2026-11-25T18:11:06.204882Z；last_start=2026-11-25T18:11:28.466550Z；last_finish=2026-11-25T18:11:34.753924Z；records=5；缺開始時間=0。
- **C020** `argon_novideo/cost_pilot_results/calls;video=False;k=32`：first=2026-11-25T18:11:34.756383Z；last_start=2026-11-25T18:12:07.260379Z；last_finish=2026-11-25T18:12:16.699292Z；records=5；缺開始時間=0。
- **C021** `argon_novideo/cost_pilot_results/calls;video=False;k=4`：first=2026-11-25T18:10:21.975673Z；last_start=2026-11-25T18:10:38.908979Z；last_finish=2026-11-25T18:10:42.501400Z；records=5；缺開始時間=0。
- **C022** `argon_novideo/cost_pilot_results/calls;video=False;k=8`：first=2026-11-25T18:10:42.504463Z；last_start=2026-11-25T18:11:02.005573Z；last_finish=2026-11-25T18:11:06.201693Z；records=5；缺開始時間=0。
- **C023** `argon_novideo/trial_results/calls/single;video=False;k=1`：first=2026-11-25T16:33:01.943169Z；last_start=2026-11-25T16:56:57.662243Z；last_finish=2026-11-25T16:57:01.712707Z；records=320；缺開始時間=0。
- **C024** `hd_epic_argon_novideo_batching_20261125/single;video=False;k=1`：first=2026-11-12T14:54:59.020306Z；last_start=2026-11-13T01:54:05.293939Z；last_finish=2026-11-13T01:54:44.329251Z；records=2336；缺開始時間=0。
- **C025** `hd_epic_argon_novideo_batching_20261125;video=False;k=16`：first=2026-11-25T18:11:06.204882Z；last_start=2026-11-25T18:52:02.197269Z；last_finish=2026-11-25T18:52:38.108248Z；records=146；缺開始時間=0。
- **C026** `hd_epic_argon_novideo_batching_20261125;video=False;k=32`：first=2026-11-25T18:11:34.756383Z；last_start=2026-11-25T18:54:40.199192Z；last_finish=2026-11-25T18:54:48.538769Z；records=73；缺開始時間=0。
- **C027** `hd_epic_argon_novideo_batching_20261125;video=False;k=4`：first=2026-11-25T18:10:21.975673Z；last_start=2026-11-25T18:42:17.110072Z；last_finish=2026-11-25T18:42:21.131876Z；records=584；缺開始時間=0。
- **C028** `hd_epic_argon_novideo_batching_20261125;video=False;k=8`：first=2026-11-25T18:10:42.504463Z；last_start=2026-11-25T18:47:59.991638Z；last_finish=2026-11-25T18:48:33.302655Z；records=292；缺開始時間=0。
- **C029** `hd_epic_argon_sameday_k8_k32_20261207;video=False;k=32`：first=2026-12-07T21:34:14.555241Z；last_start=2026-12-07T21:35:42.575884Z；last_finish=2026-12-07T21:35:49.935032Z；records=2；缺開始時間=0。
- **C030** `hd_epic_argon_sameday_k8_k32_20261207;video=False;k=8`：first=2026-12-07T21:33:53.236513Z；last_start=2026-12-07T21:35:36.357989Z；last_finish=2026-12-07T21:35:42.566894Z；records=8；缺開始時間=0。
- **C031** `hd_epic_argon_sameday_k8_k32_20261207;video=True;k=32`：first=2026-12-07T21:33:42.264502Z；last_start=2026-12-07T21:35:09.756230Z；last_finish=2026-12-07T21:35:24.794307Z；records=2；缺開始時間=0。
- **C032** `hd_epic_argon_sameday_k8_k32_20261207;video=True;k=8`：first=2026-12-07T21:32:25.203866Z；last_start=2026-12-07T21:34:52.255936Z；last_finish=2026-12-07T21:35:09.674937Z；records=8；缺開始時間=0。
- **C033** `results/hd_epic_argon_novideo_batching_20261125/attempt_history;video=False;k=4`：first=2026-11-25T18:37:20.060296Z；last_start=2026-11-25T18:37:20.060296Z；last_finish=2026-11-25T18:37:20.150153Z；records=1；缺開始時間=0。
- **C034** `supplement/argon_full_size8_20261022;video=True;k=8`：first=2026-10-22T13:12:00.993946Z；last_start=2026-10-22T15:32:56.216054Z；last_finish=2026-10-22T15:33:28.065484Z；records=292；缺開始時間=0。
- **C035** `supplement/argon_reference_novideo_full73_20261112/context_7;video=False;k=1`：first=2026-11-12T14:55:23.839334Z；last_start=2026-11-13T01:54:05.564803Z；last_finish=2026-11-13T01:54:15.555085Z；records=2336；缺開始時間=0。
- **C036** `supplement/argon_reference_novideo_full73_20261112/single;video=False;k=1`：first=2026-11-12T14:54:59.020306Z；last_start=2026-11-13T01:54:05.293939Z；last_finish=2026-11-13T01:54:44.329251Z；records=2336；缺開始時間=0。
- **C037** `supplement/argon_size16_size32_20261026;video=True;k=16`：first=2026-10-26T16:17:41.130190Z；last_start=2026-10-26T17:03:08.539673Z；last_finish=2026-10-26T17:03:24.062142Z；records=146；缺開始時間=0。
- **C038** `supplement/argon_size16_size32_20261026;video=True;k=32`：first=2026-10-26T15:50:39.298917Z；last_start=2026-10-26T16:16:47.488429Z；last_finish=2026-10-26T16:17:14.893308Z；records=73；缺開始時間=0。
- **C039** `supplement/vertex_argon_E6_20261027;video=True;k=8`：first=2026-10-27T15:32:20.002325Z；last_start=2026-10-27T18:50:47.744836Z；last_finish=2026-10-27T18:51:08.811663Z；records=48；缺開始時間=0。
- **C040** `supplement/vertex_argon_q2_extension_20261027;video=True;k=1`：first=2026-10-27T20:40:29.818590Z；last_start=2026-10-27T22:13:43.469252Z；last_finish=2026-10-27T22:13:58.588078Z；records=514；缺開始時間=0。
- **C041** `vertex_argon_full_size16_20261028;video=True;k=16`：first=2026-10-28T20:05:40.656460Z；last_start=2026-10-28T20:52:48.259343Z；last_finish=2026-10-28T20:53:06.401273Z；records=146；缺開始時間=0。
- **C042** `vertex_argon_full_size1_20261026;video=True;k=1`：first=2026-10-27T00:57:46.858329Z；last_start=2026-10-27T11:52:20.670325Z；last_finish=2026-10-27T11:52:30.353268Z；records=3212；缺開始時間=0。
- **C043** `vertex_argon_full_size32_20261028;video=True;k=32`：first=2026-10-28T20:53:06.948602Z；last_start=2026-10-28T21:16:48.019692Z；last_finish=2026-10-28T21:17:08.520996Z；records=73；缺開始時間=0。
- **C044** `vertex_argon_full_size4_20261026;video=True;k=4`：first=2026-10-26T19:56:49.715275Z；last_start=2026-10-26T22:22:01.515654Z；last_finish=2026-10-26T22:22:20.689823Z；records=584；缺開始時間=0。
- **C045** `vertex_argon_full_size8_20261028;video=True;k=8`：first=2026-10-28T17:05:00.044122Z；last_start=2026-10-28T18:36:54.766410Z；last_finish=2026-10-28T18:37:06.115525Z；records=292；缺開始時間=0。

### Argon × CC4D

- 完整模型ID／served alias：gemini-4-argon；條件 C001,C002,C003,C004,C005,C006,C007,C008,C009,C010,C011,C012,C013,C014,C015,C016,C017,C018。證據：`CAPSTONE/argon_oracle/experiments/cc4d_k32/fwd_k16/config.yaml#provider.model`。
- API回應版本字串：gemini-4-argon；條件 C001,C002。證據：`CAPSTONE/argon_oracle/runs/argon_oracle_pilot20/calls/cc4d-10_46__step01__batch_1-7b0da4c412.json#response.model_version @ CAPSTONE/argon_oracle/runs/argon_oracle_pilot20/responses/cc4d-10_46__step01__batch_1-7b0da4c412/attempt-0001.json`。
- API回應版本字串：無紀錄；條件 C003,C004,C005,C006,C007,C008,C009,C010,C011,C012,C013,C014,C015,C016,C017,C018。證據：`CAPSTONE/argon_oracle/experiments/cc4d_k32/fwd_k16/config.yaml#欄位不存在／無可用證據`。
- Endpoint／server綁定：https://aiplatform.googleapis.com/v1/projects/663601952811/locations/global/publishers/google/models/；條件 C003,C004,C005,C006,C007,C008,C009,C010,C011,C012,C013,C014,C015,C016,C017,C018。證據：`CAPSTONE/argon_oracle/experiments/cc4d_k32/fwd_k16/config.yaml#provider.gemini.base_url`。
- Endpoint／server綁定：https://aiplatform.googleapis.com/v1/projects/663601952811/locations/global/publishers/google/models/gemini-4-argon:generateContent；條件 C001,C002。證據：`CAPSTONE/argon_oracle/runs/argon_oracle_pilot20/calls/cc4d-10_46__step01__batch_1-7b0da4c412.json#provider_info.endpoint/base_url`。
- Region：global；條件 C001,C002,C003,C004,C005,C006,C007,C008,C009,C010,C011,C012,C013,C014,C015,C016,C017,C018。證據：`CAPSTONE/argon_oracle/experiments/cc4d_k32/fwd_k16/config.yaml#provider.gemini.base_url`。
- 權重來源／本機路徑：無紀錄；條件 C001,C002,C003,C004,C005,C006,C007,C008,C009,C010,C011,C012,C013,C014,C015,C016,C017,C018。證據：`CAPSTONE/argon_oracle/experiments/cc4d_k32/fwd_k16/config.yaml#欄位不存在／無可用證據`。
- 權重revision：無紀錄；條件 C001,C002,C003,C004,C005,C006,C007,C008,C009,C010,C011,C012,C013,C014,C015,C016,C017,C018。證據：`CAPSTONE/argon_oracle/experiments/cc4d_k32/fwd_k16/config.yaml#欄位不存在／無可用證據`。
- 量化：無紀錄；條件 C001,C002,C003,C004,C005,C006,C007,C008,C009,C010,C011,C012,C013,C014,C015,C016,C017,C018。證據：`CAPSTONE/argon_oracle/experiments/cc4d_k32/fwd_k16/config.yaml#欄位不存在／無可用證據`。
- 推論框架與版本：無紀錄；條件 C001,C002,C003,C004,C005,C006,C007,C008,C009,C010,C011,C012,C013,C014,C015,C016,C017,C018。證據：`CAPSTONE/argon_oracle/experiments/cc4d_k32/fwd_k16/config.yaml#欄位不存在／無可用證據`。
- Thinking：無紀錄；條件 C001,C002,C003,C004,C005,C006,C007,C008,C009,C010,C011,C012,C013,C014,C015,C016,C017,C018。證據：`CAPSTONE/argon_oracle/experiments/cc4d_k32/fwd_k16/config.yaml#欄位不存在／無可用證據`。
- Temperature：0；條件 C001,C002,C003,C004,C005,C006,C007,C008,C009,C010,C011,C012,C013,C014,C015,C016,C017,C018。證據：`CAPSTONE/argon_oracle/experiments/cc4d_k32/fwd_k16/config.yaml#generation.temperature`。
- Top-p：無紀錄；條件 C001,C002,C003,C004,C005,C006,C007,C008,C009,C010,C011,C012,C013,C014,C015,C016,C017,C018。證據：`CAPSTONE/argon_oracle/experiments/cc4d_k32/fwd_k16/config.yaml#欄位不存在／無可用證據`。
- Max output tokens：8192；條件 C001,C002,C003,C004,C005,C006,C007,C008,C009,C010,C011,C012,C013,C014,C015,C016,C017,C018。證據：`CAPSTONE/argon_oracle/experiments/cc4d_k32/fwd_k16/config.yaml#generation.max_output_tokens`。
- JSON模式：json；條件 C001,C002,C003,C004,C005,C006,C007,C008,C009,C010,C011,C012,C013,C014,C015,C016,C017,C018。證據：`CAPSTONE/argon_oracle/experiments/cc4d_k32/fwd_k16/config.yaml#generation.response_format`。
- Response schema：無紀錄；條件 C001,C002,C003,C004,C005,C006,C007,C008,C009,C010,C011,C012,C013,C014,C015,C016,C017,C018。證據：`CAPSTONE/argon_oracle/experiments/cc4d_k32/fwd_k16/config.yaml#欄位不存在／無可用證據`。
- 影片fps：2.0；條件 C001,C002,C003,C004,C005,C006,C007,C008,C009,C010,C011,C012,C013,C014,C015,C016,C017,C018。證據：`CAPSTONE/argon_oracle/experiments/cc4d_k32/fwd_k16/config.yaml#video.fps`。
- 解析度／像素上限：480；條件 C001,C002,C003,C004,C005,C006,C007,C008,C009,C010,C011,C012,C013,C014,C015,C016,C017,C018。證據：`CAPSTONE/argon_oracle/experiments/cc4d_k32/fwd_k16/config.yaml#provider.gemini.clip_height`。
- 影片token預算：無紀錄；條件 C001,C002,C003,C004,C005,C006,C007,C008,C009,C010,C011,C012,C013,C014,C015,C016,C017,C018。證據：`CAPSTONE/argon_oracle/experiments/cc4d_k32/fwd_k16/config.yaml#欄位不存在／無可用證據`。
- 音訊：無紀錄；條件 C003,C004,C005,C006,C007,C008,C009,C010,C011,C012,C013,C014,C015,C016,C017,C018。證據：`CAPSTONE/argon_oracle/experiments/cc4d_k32/fwd_k16/config.yaml#欄位不存在／無可用證據`。
- 音訊：false；條件 C001,C002。證據：`CAPSTONE/argon_oracle/runs/argon_oracle_pilot20/calls/cc4d-10_46__step01__batch_1-7b0da4c412.json#provider_info.input_mode`。
- 時間窗口：952 種已記錄值（含缺值狀態）；完整值與逐值來源在 CSV `time_window`。例：無紀錄。來源：`CAPSTONE/argon_oracle/experiments/cc4d_k32/fwd_k16/config.yaml#欄位不存在／無可用證據`。

一致性：有已記錄差異；部分欄位無紀錄，無法確認完全一致。已記錄不同值的欄位：endpoint。

收集日期（UTC；數量為證據筆數；完整邊界 call ID、來源與缺失數在 CSV）：

- **C001** `argon_oracle_pilot20;video=True;k=2`：first=2026-11-25T16:43:11.854Z；last_start=2026-11-25T16:45:44.702Z；last_finish=2026-11-25T16:45:54.613Z；records=20；缺開始時間=0。
- **C002** `argon_oracle_remaining931;video=True;k=2`：first=2026-11-25T16:52:01.733Z；last_start=2026-11-25T17:34:36.357Z；last_finish=2026-11-25T17:34:45.196Z；records=931；缺開始時間=0。
- **C003** `cc4d_k32/fwd_k16;video=True;k=16`：first=無紀錄；last_start=無紀錄；last_finish=無紀錄；records=1；缺開始時間=1。
- **C004** `cc4d_k32/fwd_k32;video=True;k=32`：first=無紀錄；last_start=無紀錄；last_finish=無紀錄；records=1；缺開始時間=1。
- **C005** `cc4d_k32/fwd_k8;video=True;k=8`：first=無紀錄；last_start=無紀錄；last_finish=無紀錄；records=1；缺開始時間=1。
- **C006** `cc4d_k32/fwd_kall;video=True;k=all`：first=無紀錄；last_start=無紀錄；last_finish=無紀錄；records=1；缺開始時間=1。
- **C007** `cc4d_k32/rev_k16;video=True;k=16`：first=無紀錄；last_start=無紀錄；last_finish=無紀錄；records=1；缺開始時間=1。
- **C008** `cc4d_k32/rev_k32;video=True;k=32`：first=無紀錄；last_start=無紀錄；last_finish=無紀錄；records=1；缺開始時間=1。
- **C009** `cc4d_k32/rev_k8;video=True;k=8`：first=無紀錄；last_start=無紀錄；last_finish=無紀錄；records=1；缺開始時間=1。
- **C010** `cc4d_k32/rev_kall;video=True;k=all`：first=無紀錄；last_start=無紀錄；last_finish=無紀錄；records=1；缺開始時間=1。
- **C011** `cc4d_k32_novideo/fwd_k16;video=False;k=16`：first=無紀錄；last_start=無紀錄；last_finish=無紀錄；records=1；缺開始時間=1。
- **C012** `cc4d_k32_novideo/fwd_k32;video=False;k=32`：first=無紀錄；last_start=無紀錄；last_finish=無紀錄；records=1；缺開始時間=1。
- **C013** `cc4d_k32_novideo/fwd_k8;video=False;k=8`：first=無紀錄；last_start=無紀錄；last_finish=無紀錄；records=1；缺開始時間=1。
- **C014** `cc4d_k32_novideo/fwd_kall;video=False;k=all`：first=無紀錄；last_start=無紀錄；last_finish=無紀錄；records=1；缺開始時間=1。
- **C015** `cc4d_k32_novideo/rev_k16;video=False;k=16`：first=無紀錄；last_start=無紀錄；last_finish=無紀錄；records=1；缺開始時間=1。
- **C016** `cc4d_k32_novideo/rev_k32;video=False;k=32`：first=無紀錄；last_start=無紀錄；last_finish=無紀錄；records=1；缺開始時間=1。
- **C017** `cc4d_k32_novideo/rev_k8;video=False;k=8`：first=無紀錄；last_start=無紀錄；last_finish=無紀錄；records=1；缺開始時間=1。
- **C018** `cc4d_k32_novideo/rev_kall;video=False;k=all`：first=無紀錄；last_start=無紀錄；last_finish=無紀錄；records=1；缺開始時間=1。

### Flash-Lite × HD-EPIC

- 完整模型ID／served alias：gemini-3.5-flash-lite；條件 C128,C129,C130,C131,C132,C133,C134,C135,C136,C137,C138,C139,C140,C141,C142,C143,C144,C145,C146,C147。證據：`CAPSTONE/argon_oracle/results/hd_epic_q40_v1_gemini35_flash_lite_20261020/data/all_model_inputs_outputs.jsonl.gz:L1#request.model`。
- API回應版本字串：gemini-3.5-flash-lite；條件 C128,C129,C130,C131,C132,C133,C134,C135,C136,C137,C138,C139,C140,C141,C142,C143,C144,C145,C146,C147。證據：`CAPSTONE/argon_oracle/results/hd_epic_q40_v1_gemini35_flash_lite_20261020/data/all_model_inputs_outputs.jsonl.gz:L1#response.model_version`。
- Endpoint／server綁定：https://aiplatform.googleapis.com/v1/publishers/google/models/gemini-3.5-flash-lite:generateContent；條件 C128,C129,C130,C131,C132,C133,C141,C142,C143,C144,C145,C146,C147。證據：`HIST/baseline_remaining_v2_20261020/evidence/remaining-v2/runs/E1/calls/hdepic-dense-001__field_how_279-fc99cb56c7.json#provider_info.endpoint/base_url`。
- Endpoint／server綁定：無紀錄；條件 C134,C135,C136,C137,C138,C139,C140。證據：`CAPSTONE/argon_oracle/results/hd_epic_q40_v1_gemini35_flash_lite_20261020/data/all_model_inputs_outputs.jsonl.gz:L1#欄位不存在／無可用證據`。
- Region：無紀錄；條件 C128,C129,C130,C131,C132,C133,C134,C135,C136,C137,C138,C139,C140,C141,C142,C143,C144,C145,C146,C147。證據：`CAPSTONE/argon_oracle/results/hd_epic_q40_v1_gemini35_flash_lite_20261020/data/all_model_inputs_outputs.jsonl.gz:L1#欄位不存在／無可用證據`。
- 權重來源／本機路徑：無紀錄；條件 C128,C129,C130,C131,C132,C133,C134,C135,C136,C137,C138,C139,C140,C141,C142,C143,C144,C145,C146,C147。證據：`CAPSTONE/argon_oracle/results/hd_epic_q40_v1_gemini35_flash_lite_20261020/data/all_model_inputs_outputs.jsonl.gz:L1#欄位不存在／無可用證據`。
- 權重revision：無紀錄；條件 C128,C129,C130,C131,C132,C133,C134,C135,C136,C137,C138,C139,C140,C141,C142,C143,C144,C145,C146,C147。證據：`CAPSTONE/argon_oracle/results/hd_epic_q40_v1_gemini35_flash_lite_20261020/data/all_model_inputs_outputs.jsonl.gz:L1#欄位不存在／無可用證據`。
- 量化：無紀錄；條件 C128,C129,C130,C131,C132,C133,C134,C135,C136,C137,C138,C139,C140,C141,C142,C143,C144,C145,C146,C147。證據：`CAPSTONE/argon_oracle/results/hd_epic_q40_v1_gemini35_flash_lite_20261020/data/all_model_inputs_outputs.jsonl.gz:L1#欄位不存在／無可用證據`。
- 推論框架與版本：無紀錄；條件 C128,C129,C130,C131,C132,C133,C134,C135,C136,C137,C138,C139,C140,C141,C142,C143,C144,C145,C146,C147。證據：`CAPSTONE/argon_oracle/results/hd_epic_q40_v1_gemini35_flash_lite_20261020/data/all_model_inputs_outputs.jsonl.gz:L1#欄位不存在／無可用證據`。
- Thinking：無紀錄；條件 C128,C129,C130,C131,C132,C133,C134,C135,C136,C137,C138,C139,C140,C141,C142,C143,C144,C145,C146,C147。證據：`CAPSTONE/argon_oracle/results/hd_epic_q40_v1_gemini35_flash_lite_20261020/data/all_model_inputs_outputs.jsonl.gz:L1#欄位不存在／無可用證據`。
- Temperature：0；條件 C128,C129,C130,C131,C132,C133,C134,C135,C136,C137,C138,C139,C140,C141,C142,C143,C144,C145,C146,C147。證據：`CAPSTONE/argon_oracle/results/hd_epic_q40_v1_gemini35_flash_lite_20261020/data/all_model_inputs_outputs.jsonl.gz:L1#request.generation.temperature`。
- Top-p：無紀錄；條件 C128,C129,C130,C131,C132,C133,C134,C135,C136,C137,C138,C139,C140,C141,C142,C143,C144,C145,C146,C147。證據：`CAPSTONE/argon_oracle/results/hd_epic_q40_v1_gemini35_flash_lite_20261020/data/all_model_inputs_outputs.jsonl.gz:L1#request.generation.top_p`。
- Max output tokens：2048；條件 C128,C129,C130,C131,C132,C133,C134,C135,C136,C137,C138,C139,C140,C141,C142,C143,C144,C145,C146,C147。證據：`CAPSTONE/argon_oracle/results/hd_epic_q40_v1_gemini35_flash_lite_20261020/data/all_model_inputs_outputs.jsonl.gz:L1#request.generation.max_output_tokens`。
- JSON模式：json；條件 C128,C129,C130,C131,C132,C133,C134,C135,C136,C137,C138,C139,C140,C141,C142,C143,C144,C145,C146,C147。證據：`CAPSTONE/argon_oracle/results/hd_epic_q40_v1_gemini35_flash_lite_20261020/data/all_model_inputs_outputs.jsonl.gz:L1#request.generation.response_format`。
- Response schema：無紀錄；條件 C128,C129,C130,C131,C132,C133,C134,C135,C136,C137,C138,C139,C140,C141,C142,C143,C144,C145,C146,C147。證據：`CAPSTONE/argon_oracle/results/hd_epic_q40_v1_gemini35_flash_lite_20261020/data/all_model_inputs_outputs.jsonl.gz:L1#request.generation.response_schema`。
- 影片fps：2.0；條件 C128,C129,C130,C131,C132,C133,C134,C135,C136,C137,C138,C139,C140,C141,C142,C143,C144,C145,C146,C147。證據：`CAPSTONE/argon_oracle/results/hd_epic_q40_v1_gemini35_flash_lite_20261020/data/all_model_inputs_outputs.jsonl.gz:L1#request.fps`。
- 解析度／像素上限：無紀錄；條件 C134,C135,C136,C137,C138,C139,C140。證據：`CAPSTONE/argon_oracle/results/hd_epic_q40_v1_gemini35_flash_lite_20261020/data/all_model_inputs_outputs.jsonl.gz:L1#欄位不存在／無可用證據`。
- 解析度／像素上限：480；條件 C128,C129,C130,C131,C132,C133,C141,C142,C143,C144,C145,C146,C147。證據：`HIST/baseline_remaining_v2_20261020/evidence/remaining-v2/runs/E1/calls/hdepic-dense-001__field_how_279-fc99cb56c7.json#provider_info.options.clip_height/max_height`。
- 影片token預算：無紀錄；條件 C128,C129,C130,C131,C132,C133,C134,C135,C136,C137,C138,C139,C140,C141,C142,C143,C144,C145,C146,C147。證據：`CAPSTONE/argon_oracle/results/hd_epic_q40_v1_gemini35_flash_lite_20261020/data/all_model_inputs_outputs.jsonl.gz:L1#欄位不存在／無可用證據`。
- 音訊：false；條件 C128,C129,C130,C131,C132,C133,C134,C135,C136,C137,C138,C139,C140,C141,C142,C143,C144,C145,C146,C147。證據：`CAPSTONE/argon_oracle/results/hd_epic_q40_v1_gemini35_flash_lite_20261020/data/all_model_inputs_outputs.jsonl.gz:L1#response.metadata.input_mode`。
- 時間窗口：76 種已記錄值（含缺值狀態）；完整值與逐值來源在 CSV `time_window`。例：[{"end_s":1003.299,"start_s":270.93}]。來源：`CAPSTONE/argon_oracle/results/hd_epic_q40_v1_gemini35_flash_lite_20261020/data/all_model_inputs_outputs.jsonl.gz:L2666#request.videos[].start_s/end_s`。

一致性：已記錄欄位未見差異；部分欄位無紀錄，無法確認完全一致。已記錄不同值的欄位：無。

收集日期（UTC；數量為證據筆數；完整邊界 call ID、來源與缺失數在 CSV）：

- **C128** `baseline_remaining_v2_20261020/evidence/remaining-v2/runs/E1;video=True;k=1`：first=2026-10-20T15:13:36.121Z；last_start=2026-10-20T19:15:15.517Z；last_finish=2026-10-20T19:15:22.101Z；records=3212；缺開始時間=0。
- **C129** `baseline_remaining_v2_20261020/evidence/remaining-v2/runs/E2;video=True;k=4`：first=2026-10-20T19:15:24.511Z；last_start=2026-10-20T20:08:59.494Z；last_finish=2026-10-20T20:09:05.425Z；records=584；缺開始時間=0。
- **C130** `baseline_remaining_v2_20261020/evidence/remaining-v2/runs/E3;video=True;k=8`：first=2026-10-20T20:09:06.211Z；last_start=2026-10-20T20:41:11.476Z；last_finish=2026-10-20T20:41:18.240Z；records=292；缺開始時間=0。
- **C131** `baseline_remaining_v2_20261020/evidence/remaining-v2/runs/E4;video=True;k=16`：first=2026-10-20T20:41:18.793Z；last_start=2026-10-20T21:07:22.292Z；last_finish=2026-10-20T21:07:37.896Z；records=146；缺開始時間=0。
- **C132** `baseline_remaining_v2_20261020/evidence/remaining-v2/runs/E6_homogeneous;video=True;k=無紀錄`：first=2026-10-20T21:07:38.352Z；last_start=2026-10-20T21:13:10.780Z；last_finish=2026-10-20T21:13:33.463Z；records=24；缺開始時間=0。
- **C133** `baseline_remaining_v2_20261020/evidence/remaining-v2/runs/E6_mixed;video=True;k=無紀錄`：first=2026-10-20T21:13:33.696Z；last_start=2026-10-20T21:16:57.718Z；last_finish=2026-10-20T21:17:04.193Z；records=24；缺開始時間=0。
- **C134** `final_export/E1;video=True;k=1`：first=無紀錄；last_start=無紀錄；last_finish=無紀錄；records=3212；缺開始時間=3212。
- **C135** `final_export/E2;video=True;k=4`：first=無紀錄；last_start=無紀錄；last_finish=無紀錄；records=584；缺開始時間=584。
- **C136** `final_export/E3;video=True;k=8`：first=無紀錄；last_start=無紀錄；last_finish=無紀錄；records=292；缺開始時間=292。
- **C137** `final_export/E4;video=True;k=16`：first=無紀錄；last_start=無紀錄；last_finish=無紀錄；records=146；缺開始時間=146。
- **C138** `final_export/E5;video=True;k=32`：first=無紀錄；last_start=無紀錄；last_finish=無紀錄；records=73；缺開始時間=73。
- **C139** `final_export/E6_homogeneous;video=True;k=8`：first=無紀錄；last_start=無紀錄；last_finish=無紀錄；records=24；缺開始時間=24。
- **C140** `final_export/E6_mixed;video=True;k=8`：first=無紀錄；last_start=無紀錄；last_finish=無紀錄；records=24；缺開始時間=24。
- **C141** `hd_epic_baseline_20261017/pilot/runs/E1;video=True;k=1`：first=2026-10-18T01:21:17.614Z；last_start=2026-10-18T01:25:25.825Z；last_finish=2026-10-18T01:25:28.655Z；records=90；缺開始時間=0。
- **C142** `hd_epic_baseline_20261017/pilot/runs/E2;video=True;k=4`：first=2026-10-18T01:25:28.843Z；last_start=2026-10-18T01:26:23.409Z；last_finish=2026-10-18T01:26:27.251Z；records=16；缺開始時間=0。
- **C143** `hd_epic_baseline_20261017/pilot/runs/E3;video=True;k=8`：first=2026-10-18T01:26:27.389Z；last_start=2026-10-18T01:26:51.308Z；last_finish=2026-10-18T01:26:54.729Z；records=8；缺開始時間=0。
- **C144** `hd_epic_baseline_20261017/pilot/runs/E4;video=True;k=16`：first=2026-10-18T01:26:54.880Z；last_start=2026-10-18T01:27:03.862Z；last_finish=2026-10-18T01:27:07.235Z；records=4；缺開始時間=0。
- **C145** `hd_epic_baseline_20261017/pilot/runs/E5;video=True;k=32`：first=2026-10-18T01:20:43.356Z；last_start=2026-10-18T01:20:59.826Z；last_finish=2026-10-18T01:21:17.476Z；records=2；缺開始時間=0。
- **C146** `hd_epic_baseline_20261017/pilot/runs/E6_homogeneous;video=True;k=無紀錄`：first=2026-10-18T01:27:07.386Z；last_start=2026-10-18T01:27:10.360Z；last_finish=2026-10-18T01:27:14.218Z；records=2；缺開始時間=0。
- **C147** `hd_epic_baseline_20261017/pilot/runs/E6_mixed;video=True;k=無紀錄`：first=2026-10-18T01:27:14.340Z；last_start=2026-10-18T01:27:16.988Z；last_finish=2026-10-18T01:27:20.429Z；records=2；缺開始時間=0。

### Flash-Lite × CC4D

- 完整模型ID／served alias：gemini-3.5-flash-lite；條件 C046,C047,C048,C049,C050,C051,C052,C053,C054,C055,C056,C057,C058,C059,C060,C061,C062,C063,C064,C065,C066,C067,C068,C069,C070,C071,C072,C073,C074,C075,C076,C077,C078,C079,C080,…（完整對應見CSV）。證據：`CAPSTONE/argon_oracle/results/cc4d_answer_types_v1_gemini35_flash_lite_20261103/runs/fl_base_k1/run.json#model`。
- API回應版本字串：無紀錄；條件 C046,C047,C048,C049,C050,C051,C052,C053,C054,C055,C056,C057,C058,C059,C060,C061,C062,C063,C064,C065,C066,C067,C068,C069,C070,C071,C072,C073,C074,C075,C076,C077,C078,C079,C080,…（完整對應見CSV）。證據：`CAPSTONE/argon_oracle/results/cc4d_answer_types_v1_gemini35_flash_lite_20261103/runs/fl_base_k1/run.json#欄位不存在／無可用證據`。
- Endpoint／server綁定：https://aiplatform.googleapis.com/v1/publishers/google/models/gemini-3.5-flash-lite:generateContent；條件 C046,C047,C048,C049,C050,C051,C052,C053,C054,C055,C056,C057,C058,C059,C060,C061,C062,C063,C064,C065,C066,C067,C068,C069,C070,C071,C072,C073,C074,C075,C076,C077,C078,C079,C080,…（完整對應見CSV）。證據：`CAPSTONE/argon_oracle/results/cc4d_answer_types_v1_gemini35_flash_lite_20261103/runs/fl_base_k1/run.json#provider_info.endpoint/base_url`。
- Region：無紀錄；條件 C046,C047,C048,C049,C050,C051,C052,C053,C054,C055,C056,C057,C058,C059,C060,C061,C062,C063,C064,C065,C066,C067,C068,C069,C070,C071,C072,C073,C074,C075,C076,C077,C078,C079,C080,…（完整對應見CSV）。證據：`CAPSTONE/argon_oracle/results/cc4d_answer_types_v1_gemini35_flash_lite_20261103/runs/fl_base_k1/run.json#provider_info.endpoint`。
- 權重來源／本機路徑：無紀錄；條件 C046,C047,C048,C049,C050,C051,C052,C053,C054,C055,C056,C057,C058,C059,C060,C061,C062,C063,C064,C065,C066,C067,C068,C069,C070,C071,C072,C073,C074,C075,C076,C077,C078,C079,C080,…（完整對應見CSV）。證據：`CAPSTONE/argon_oracle/results/cc4d_answer_types_v1_gemini35_flash_lite_20261103/runs/fl_base_k1/run.json#欄位不存在／無可用證據`。
- 權重revision：無紀錄；條件 C046,C047,C048,C049,C050,C051,C052,C053,C054,C055,C056,C057,C058,C059,C060,C061,C062,C063,C064,C065,C066,C067,C068,C069,C070,C071,C072,C073,C074,C075,C076,C077,C078,C079,C080,…（完整對應見CSV）。證據：`CAPSTONE/argon_oracle/results/cc4d_answer_types_v1_gemini35_flash_lite_20261103/runs/fl_base_k1/run.json#欄位不存在／無可用證據`。
- 量化：無紀錄；條件 C046,C047,C048,C049,C050,C051,C052,C053,C054,C055,C056,C057,C058,C059,C060,C061,C062,C063,C064,C065,C066,C067,C068,C069,C070,C071,C072,C073,C074,C075,C076,C077,C078,C079,C080,…（完整對應見CSV）。證據：`CAPSTONE/argon_oracle/results/cc4d_answer_types_v1_gemini35_flash_lite_20261103/runs/fl_base_k1/run.json#欄位不存在／無可用證據`。
- 推論框架與版本：無紀錄；條件 C046,C047,C048,C049,C050,C051,C052,C053,C054,C055,C056,C057,C058,C059,C060,C061,C062,C063,C064,C065,C066,C067,C068,C069,C070,C071,C072,C073,C074,C075,C076,C077,C078,C079,C080,…（完整對應見CSV）。證據：`CAPSTONE/argon_oracle/results/cc4d_answer_types_v1_gemini35_flash_lite_20261103/runs/fl_base_k1/run.json#欄位不存在／無可用證據`。
- Thinking：無紀錄；條件 C046,C047,C048,C049,C050,C051,C052,C053,C054,C055,C056,C057,C058,C059,C060,C061,C062,C063,C064,C065,C066,C067,C068,C069,C070,C071,C072,C073,C074,C075,C076,C077,C078,C079,C080,…（完整對應見CSV）。證據：`CAPSTONE/argon_oracle/results/cc4d_answer_types_v1_gemini35_flash_lite_20261103/runs/fl_base_k1/run.json#欄位不存在／無可用證據`。
- Temperature：0；條件 C046,C047,C048,C049,C050,C051,C052,C053,C054,C055,C056,C057,C058,C059,C060,C061,C062,C063,C064,C065,C066,C067,C068,C069,C070,C071,C072,C073,C074,C075,C076,C077,C078,C079,C080,…（完整對應見CSV）。證據：`CAPSTONE/argon_oracle/results/cc4d_answer_types_v1_gemini35_flash_lite_20261103/runs/fl_base_k1/run.json#generation.temperature`。
- Top-p：無紀錄；條件 C046,C047,C048,C049,C050,C051,C052,C053,C054,C055,C056,C057,C058,C059,C060,C061,C062,C063,C064,C065,C066,C067,C068,C069,C070,C071,C072,C073,C074,C075,C076,C077,C078,C079,C080,…（完整對應見CSV）。證據：`CAPSTONE/argon_oracle/results/cc4d_answer_types_v1_gemini35_flash_lite_20261103/runs/fl_base_k1/run.json#generation.top_p`。
- Max output tokens：4096；條件 C046,C047,C048,C049,C050,C051,C052,C053,C054,C055,C056,C057,C058,C059,C060,C061,C062,C063,C064,C065,C066,C067,C068,C069,C070,C071,C072,C073,C074,C075,C076,C077,C078,C079,C080,…（完整對應見CSV）。證據：`CAPSTONE/argon_oracle/results/cc4d_answer_types_v1_gemini35_flash_lite_20261103/runs/fl_base_k1/run.json#generation.max_output_tokens`。
- JSON模式：json；條件 C046,C047,C048,C049,C050,C051,C052,C053,C054,C055,C056,C057,C058,C059,C060,C061,C062,C063,C064,C065,C066,C067,C068,C069,C070,C071,C072,C073,C074,C075,C076,C077,C078,C079,C080,…（完整對應見CSV）。證據：`CAPSTONE/argon_oracle/results/cc4d_answer_types_v1_gemini35_flash_lite_20261103/runs/fl_base_k1/run.json#generation.response_format`。
- Response schema：無紀錄；條件 C046,C047,C048,C049,C050,C051,C052,C053,C054,C055,C056,C057,C058,C059,C060,C061,C062,C063,C064,C065,C066,C067,C068,C069,C070,C071,C072,C073,C074,C075,C076,C077,C078,C079,C080,…（完整對應見CSV）。證據：`CAPSTONE/argon_oracle/results/cc4d_answer_types_v1_gemini35_flash_lite_20261103/runs/fl_base_k1/run.json#generation.response_schema`。
- 影片fps：2.0；條件 C046,C047,C048,C049,C050,C051,C052,C053,C054,C055,C056,C057,C058,C059,C060,C061,C062,C063,C064,C065,C066,C067,C068,C069,C070,C071,C072,C073,C074,C075,C076,C077,C078,C079,C080,…（完整對應見CSV）。證據：`CAPSTONE/argon_oracle/results/cc4d_answer_types_v1_gemini35_flash_lite_20261103/runs/fl_base_k1/run.json#video.fps`。
- 解析度／像素上限：480；條件 C046,C047,C048,C049,C050,C051,C052,C053,C054,C055,C056,C057,C058,C059,C060,C061,C062,C063,C064,C065,C066,C067,C068,C069,C070,C071,C072,C073,C074,C075,C076,C077,C078,C079,C080,…（完整對應見CSV）。證據：`CAPSTONE/argon_oracle/results/cc4d_answer_types_v1_gemini35_flash_lite_20261103/runs/fl_base_k1/run.json#provider_info.options.clip_height/max_height`。
- 影片token預算：無紀錄；條件 C046,C047,C048,C049,C050,C051,C052,C053,C054,C055,C056,C057,C058,C059,C060,C061,C062,C063,C064,C065,C066,C067,C068,C069,C070,C071,C072,C073,C074,C075,C076,C077,C078,C079,C080,…（完整對應見CSV）。證據：`CAPSTONE/argon_oracle/results/cc4d_answer_types_v1_gemini35_flash_lite_20261103/runs/fl_base_k1/run.json#provider_info.options.video_token_budget`。
- 音訊：false；條件 C046,C047,C048,C049,C050,C051,C052,C053,C054,C055,C056,C057,C058,C059,C060,C061,C062,C063,C064,C065,C066,C067,C068,C069,C070,C071,C072,C073,C074,C075,C076,C077,C078,C079,C080,…（完整對應見CSV）。證據：`CAPSTONE/argon_oracle/results/cc4d_answer_types_v1_gemini35_flash_lite_20261103/runs/fl_base_k1/run.json#provider_info.input_mode`。
- 時間窗口：無紀錄；條件 C046,C047,C048,C049,C050,C051,C052,C053,C054,C055,C056,C057,C058,C059,C060,C061,C062,C063,C064,C065,C066,C067,C068,C069,C070,C071,C072,C073,C074,C075,C076,C077,C078,C079,C080,…（完整對應見CSV）。證據：`CAPSTONE/argon_oracle/results/cc4d_answer_types_v1_gemini35_flash_lite_20261103/runs/fl_base_k1/run.json#欄位不存在／無可用證據`。

一致性：已記錄欄位未見差異；部分欄位無紀錄，無法確認完全一致。已記錄不同值的欄位：無。

收集日期（UTC；數量為證據筆數；完整邊界 call ID、來源與缺失數在 CSV）：

- **C046** `fl_base_k1;video=True;k=1`：first=無紀錄；last_start=無紀錄；last_finish=無紀錄；records=1；缺開始時間=1。
- **C047** `fl_base_k4;video=True;k=4`：first=無紀錄；last_start=無紀錄；last_finish=無紀錄；records=1；缺開始時間=1。
- **C048** `fl_base_k8;video=True;k=8`：first=無紀錄；last_start=無紀錄；last_finish=無紀錄；records=1；缺開始時間=1。
- **C049** `fl_base_rev_k4;video=True;k=4`：first=無紀錄；last_start=無紀錄；last_finish=無紀錄；records=1；缺開始時間=1。
- **C050** `fl_base_rev_k8;video=True;k=8`：first=無紀錄；last_start=無紀錄；last_finish=無紀錄；records=1；缺開始時間=1。
- **C051** `fl_e4_k8;video=True;k=8`：first=無紀錄；last_start=無紀錄；last_finish=無紀錄；records=1；缺開始時間=1。
- **C052** `fl_e4_rev_k8;video=True;k=8`：first=無紀錄；last_start=無紀錄；last_finish=無紀錄；records=1；缺開始時間=1。
- **C053** `fl_e5_dur_base_k16;video=True;k=16`：first=無紀錄；last_start=無紀錄；last_finish=無紀錄；records=1；缺開始時間=1。
- **C054** `fl_e5_dur_base_k1;video=True;k=1`：first=無紀錄；last_start=無紀錄；last_finish=無紀錄；records=1；缺開始時間=1。
- **C055** `fl_e5_dur_base_k4;video=True;k=4`：first=無紀錄；last_start=無紀錄；last_finish=無紀錄；records=1；缺開始時間=1。
- **C056** `fl_e5_dur_base_k8;video=True;k=8`：first=無紀錄；last_start=無紀錄；last_finish=無紀錄；records=1；缺開始時間=1。
- **C057** `fl_e5_dur_base_rev_k16;video=True;k=16`：first=無紀錄；last_start=無紀錄；last_finish=無紀錄；records=1；缺開始時間=1。
- **C058** `fl_e5_dur_base_rev_k4;video=True;k=4`：first=無紀錄；last_start=無紀錄；last_finish=無紀錄；records=1；缺開始時間=1。
- **C059** `fl_e5_dur_base_rev_k8;video=True;k=8`：first=無紀錄；last_start=無紀錄；last_finish=無紀錄；records=1；缺開始時間=1。
- **C060** `fl_e5_dur_h16_k16;video=True;k=16`：first=無紀錄；last_start=無紀錄；last_finish=無紀錄；records=1；缺開始時間=1。
- **C061** `fl_e5_dur_h16_rev_k16;video=True;k=16`：first=無紀錄；last_start=無紀錄；last_finish=無紀錄；records=1；缺開始時間=1。
- **C062** `fl_e5_dur_h4_k4;video=True;k=4`：first=無紀錄；last_start=無紀錄；last_finish=無紀錄；records=1；缺開始時間=1。
- **C063** `fl_e5_dur_h4_rev_k4;video=True;k=4`：first=無紀錄；last_start=無紀錄；last_finish=無紀錄；records=1；缺開始時間=1。
- **C064** `fl_e5_dur_h8_k8;video=True;k=8`：first=無紀錄；last_start=無紀錄；last_finish=無紀錄；records=1；缺開始時間=1。
- **C065** `fl_e5_dur_h8_rev_k8;video=True;k=8`：first=無紀錄；last_start=無紀錄；last_finish=無紀錄；records=1；缺開始時間=1。
- **C066** `fl_e5_dur_not_done_k1;video=True;k=1`：first=無紀錄；last_start=無紀錄；last_finish=無紀錄；records=1；缺開始時間=1。
- **C067** `fl_e5_loc_base_k16;video=True;k=16`：first=無紀錄；last_start=無紀錄；last_finish=無紀錄；records=1；缺開始時間=1。
- **C068** `fl_e5_loc_base_k1;video=True;k=1`：first=無紀錄；last_start=無紀錄；last_finish=無紀錄；records=1；缺開始時間=1。
- **C069** `fl_e5_loc_base_k4;video=True;k=4`：first=無紀錄；last_start=無紀錄；last_finish=無紀錄；records=1；缺開始時間=1。
- **C070** `fl_e5_loc_base_k8;video=True;k=8`：first=無紀錄；last_start=無紀錄；last_finish=無紀錄；records=1；缺開始時間=1。
- **C071** `fl_e5_loc_base_rev_k16;video=True;k=16`：first=無紀錄；last_start=無紀錄；last_finish=無紀錄；records=1；缺開始時間=1。
- **C072** `fl_e5_loc_base_rev_k4;video=True;k=4`：first=無紀錄；last_start=無紀錄；last_finish=無紀錄；records=1；缺開始時間=1。
- **C073** `fl_e5_loc_base_rev_k8;video=True;k=8`：first=無紀錄；last_start=無紀錄；last_finish=無紀錄；records=1；缺開始時間=1。
- **C074** `fl_e5_loc_h16_k16;video=True;k=16`：first=無紀錄；last_start=無紀錄；last_finish=無紀錄；records=1；缺開始時間=1。
- **C075** `fl_e5_loc_h16_rev_k16;video=True;k=16`：first=無紀錄；last_start=無紀錄；last_finish=無紀錄；records=1；缺開始時間=1。
- **C076** `fl_e5_loc_h4_k4;video=True;k=4`：first=無紀錄；last_start=無紀錄；last_finish=無紀錄；records=1；缺開始時間=1。
- **C077** `fl_e5_loc_h4_rev_k4;video=True;k=4`：first=無紀錄；last_start=無紀錄；last_finish=無紀錄；records=1；缺開始時間=1。
- **C078** `fl_e5_loc_h8_k8;video=True;k=8`：first=無紀錄；last_start=無紀錄；last_finish=無紀錄；records=1；缺開始時間=1。
- **C079** `fl_e5_loc_h8_rev_k8;video=True;k=8`：first=無紀錄；last_start=無紀錄；last_finish=無紀錄；records=1；缺開始時間=1。
- **C080** `fl_e5_loc_not_done_k1;video=True;k=1`：first=無紀錄；last_start=無紀錄；last_finish=無紀錄；records=1；缺開始時間=1。
- **C081** `fl_eight_step_k1;video=True;k=1`：first=無紀錄；last_start=無紀錄；last_finish=無紀錄；records=1；缺開始時間=1。
- **C082** `fl_h4_k4;video=True;k=4`：first=無紀錄；last_start=無紀錄；last_finish=無紀錄；records=1；缺開始時間=1。
- **C083** `fl_h4_rev_k4;video=True;k=4`：first=無紀錄；last_start=無紀錄；last_finish=無紀錄；records=1；缺開始時間=1。
- **C084** `fl_h8_k8;video=True;k=8`：first=無紀錄；last_start=無紀錄；last_finish=無紀錄；records=1；缺開始時間=1。
- **C085** `fl_h8_rev_k8;video=True;k=8`：first=無紀錄；last_start=無紀錄；last_finish=無紀錄；records=1；缺開始時間=1。
- **C086** `fl_not_done_k1;video=True;k=1`：first=無紀錄；last_start=無紀錄；last_finish=無紀錄；records=1；缺開始時間=1。
- **C087** `rr_base_k1;video=True;k=1`：first=無紀錄；last_start=無紀錄；last_finish=無紀錄；records=1；缺開始時間=1。
- **C088** `rr_base_k4;video=True;k=4`：first=無紀錄；last_start=無紀錄；last_finish=無紀錄；records=1；缺開始時間=1。
- **C089** `rr_base_k8;video=True;k=8`：first=無紀錄；last_start=無紀錄；last_finish=無紀錄；records=1；缺開始時間=1。
- **C090** `rr_base_rev_k4;video=True;k=4`：first=無紀錄；last_start=無紀錄；last_finish=無紀錄；records=1；缺開始時間=1。
- **C091** `rr_base_rev_k8;video=True;k=8`：first=無紀錄；last_start=無紀錄；last_finish=無紀錄；records=1；缺開始時間=1。
- **C092** `rr_e4_k8;video=True;k=8`：first=無紀錄；last_start=無紀錄；last_finish=無紀錄；records=1；缺開始時間=1。
- **C093** `rr_e4_rev_k8;video=True;k=8`：first=無紀錄；last_start=無紀錄；last_finish=無紀錄；records=1；缺開始時間=1。
- **C094** `rr_e5_dur_base_k16;video=True;k=16`：first=無紀錄；last_start=無紀錄；last_finish=無紀錄；records=1；缺開始時間=1。
- **C095** `rr_e5_dur_base_k1;video=True;k=1`：first=無紀錄；last_start=無紀錄；last_finish=無紀錄；records=1；缺開始時間=1。
- **C096** `rr_e5_dur_base_k4;video=True;k=4`：first=無紀錄；last_start=無紀錄；last_finish=無紀錄；records=1；缺開始時間=1。
- **C097** `rr_e5_dur_base_k8;video=True;k=8`：first=無紀錄；last_start=無紀錄；last_finish=無紀錄；records=1；缺開始時間=1。
- **C098** `rr_e5_dur_base_rev_k16;video=True;k=16`：first=無紀錄；last_start=無紀錄；last_finish=無紀錄；records=1；缺開始時間=1。
- **C099** `rr_e5_dur_base_rev_k4;video=True;k=4`：first=無紀錄；last_start=無紀錄；last_finish=無紀錄；records=1；缺開始時間=1。
- **C100** `rr_e5_dur_base_rev_k8;video=True;k=8`：first=無紀錄；last_start=無紀錄；last_finish=無紀錄；records=1；缺開始時間=1。
- **C101** `rr_e5_dur_h16_k16;video=True;k=16`：first=無紀錄；last_start=無紀錄；last_finish=無紀錄；records=1；缺開始時間=1。
- **C102** `rr_e5_dur_h16_rev_k16;video=True;k=16`：first=無紀錄；last_start=無紀錄；last_finish=無紀錄；records=1；缺開始時間=1。
- **C103** `rr_e5_dur_h4_k4;video=True;k=4`：first=無紀錄；last_start=無紀錄；last_finish=無紀錄；records=1；缺開始時間=1。
- **C104** `rr_e5_dur_h4_rev_k4;video=True;k=4`：first=無紀錄；last_start=無紀錄；last_finish=無紀錄；records=1；缺開始時間=1。
- **C105** `rr_e5_dur_h8_k8;video=True;k=8`：first=無紀錄；last_start=無紀錄；last_finish=無紀錄；records=1；缺開始時間=1。
- **C106** `rr_e5_dur_h8_rev_k8;video=True;k=8`：first=無紀錄；last_start=無紀錄；last_finish=無紀錄；records=1；缺開始時間=1。
- **C107** `rr_e5_dur_not_done_k1;video=True;k=1`：first=無紀錄；last_start=無紀錄；last_finish=無紀錄；records=1；缺開始時間=1。
- **C108** `rr_e5_loc_base_k16;video=True;k=16`：first=無紀錄；last_start=無紀錄；last_finish=無紀錄；records=1；缺開始時間=1。
- **C109** `rr_e5_loc_base_k1;video=True;k=1`：first=無紀錄；last_start=無紀錄；last_finish=無紀錄；records=1；缺開始時間=1。
- **C110** `rr_e5_loc_base_k4;video=True;k=4`：first=無紀錄；last_start=無紀錄；last_finish=無紀錄；records=1；缺開始時間=1。
- **C111** `rr_e5_loc_base_k8;video=True;k=8`：first=無紀錄；last_start=無紀錄；last_finish=無紀錄；records=1；缺開始時間=1。
- **C112** `rr_e5_loc_base_rev_k16;video=True;k=16`：first=無紀錄；last_start=無紀錄；last_finish=無紀錄；records=1；缺開始時間=1。
- **C113** `rr_e5_loc_base_rev_k4;video=True;k=4`：first=無紀錄；last_start=無紀錄；last_finish=無紀錄；records=1；缺開始時間=1。
- **C114** `rr_e5_loc_base_rev_k8;video=True;k=8`：first=無紀錄；last_start=無紀錄；last_finish=無紀錄；records=1；缺開始時間=1。
- **C115** `rr_e5_loc_h16_k16;video=True;k=16`：first=無紀錄；last_start=無紀錄；last_finish=無紀錄；records=1；缺開始時間=1。
- **C116** `rr_e5_loc_h16_rev_k16;video=True;k=16`：first=無紀錄；last_start=無紀錄；last_finish=無紀錄；records=1；缺開始時間=1。
- **C117** `rr_e5_loc_h4_k4;video=True;k=4`：first=無紀錄；last_start=無紀錄；last_finish=無紀錄；records=1；缺開始時間=1。
- **C118** `rr_e5_loc_h4_rev_k4;video=True;k=4`：first=無紀錄；last_start=無紀錄；last_finish=無紀錄；records=1；缺開始時間=1。
- **C119** `rr_e5_loc_h8_k8;video=True;k=8`：first=無紀錄；last_start=無紀錄；last_finish=無紀錄；records=1；缺開始時間=1。
- **C120** `rr_e5_loc_h8_rev_k8;video=True;k=8`：first=無紀錄；last_start=無紀錄；last_finish=無紀錄；records=1；缺開始時間=1。
- **C121** `rr_e5_loc_not_done_k1;video=True;k=1`：first=無紀錄；last_start=無紀錄；last_finish=無紀錄；records=1；缺開始時間=1。
- **C122** `rr_eight_step_k1;video=True;k=1`：first=無紀錄；last_start=無紀錄；last_finish=無紀錄；records=1；缺開始時間=1。
- **C123** `rr_h4_k4;video=True;k=4`：first=無紀錄；last_start=無紀錄；last_finish=無紀錄；records=1；缺開始時間=1。
- **C124** `rr_h4_rev_k4;video=True;k=4`：first=無紀錄；last_start=無紀錄；last_finish=無紀錄；records=1；缺開始時間=1。
- **C125** `rr_h8_k8;video=True;k=8`：first=無紀錄；last_start=無紀錄；last_finish=無紀錄；records=1；缺開始時間=1。
- **C126** `rr_h8_rev_k8;video=True;k=8`：first=無紀錄；last_start=無紀錄；last_finish=無紀錄；records=1；缺開始時間=1。
- **C127** `rr_not_done_k1;video=True;k=1`：first=無紀錄；last_start=無紀錄；last_finish=無紀錄；records=1；缺開始時間=1。

### Qwen3.5-122B × CC4D

- 完整模型ID／served alias：qwen35-122b-int4-gate；條件 C305,C306,C307,C308,C309,C310,C311,C312,C313,C314,C315,C316,C317,C318,C319,C320,C321,C322,C323,C324,C325,C326,C327,C328,C329,C330。證據：`CAPSTONE/open_model_gates/gate2_results_20261128/attempt3/case_A/request_audit.json#model`。
- API回應版本字串：qwen35-122b-int4-gate；條件 C305,C306,C307,C308,C309,C310,C311,C312,C313,C314,C315,C316,C317,C318,C319,C320,C321,C322,C323,C324,C325,C326,C327,C328,C329,C330。證據：`CAPSTONE/open_model_gates/gate2_results_20261128/attempt3/case_A/request_audit.json#response.json.model`。
- Endpoint／server綁定：無紀錄；條件 C305,C306,C307,C308,C309,C310,C311,C312,C313,C314,C315,C316,C330。證據：`CAPSTONE/open_model_gates/gate2_results_20261128/attempt3/case_A/request_audit.json#欄位不存在／無可用證據`。
- Endpoint／server綁定：{"host":"127.0.0.1","port":"8012"}；條件 C317,C318,C319,C320,C321,C322,C323,C324,C325,C326,C327,C328。證據：`CAPSTONE/open_model_gates/reliability_audit_20261129/repository/experiments/qwen35_gate3_audit_20261129/evidence/E_122B/responses/0552e3cc574bb24bfe8a/request_audit.json;timestamps=CAPSTONE/open_model_gates/reliability_audit_20261129/repository/experiments/qwen35_gate3_audit_20261129/evidence/E_122B/events.jsonl#CAPSTONE/open_model_gates/reliability_audit_20261129/repository/experiments/qwen35_gate3_audit_20261129/evidence/E_122B/launch.json#argv --host/--port`。
- Endpoint／server綁定：{"host":"127.0.0.1","port":"8022"}；條件 C329。證據：`CAPSTONE/qwen_oracle_single/experiments/qwen_oracle_single_20261207/raw/122B_pilot/responses/cc4d-10_46__step01/request_audit.json;timestamps=CAPSTONE/qwen_oracle_single/experiments/qwen_oracle_single_20261207/raw/122B_pilot/events.jsonl#CAPSTONE/qwen_oracle_single/experiments/qwen_oracle_single_20261207/raw/122B_pilot/launch.json#argv --host/--port`。
- Region：無紀錄；條件 C305,C306,C307,C308,C309,C310,C311,C312,C313,C314,C315,C316,C317,C318,C319,C320,C321,C322,C323,C324,C325,C326,C327,C328,C329,C330。證據：`CAPSTONE/open_model_gates/gate2_results_20261128/attempt3/case_A/request_audit.json#欄位不存在／無可用證據`。
- 權重來源／本機路徑：/home/nyu-data/models/Qwen3.5-122B-A10B-GPTQ-Int4；條件 C317,C318,C319,C320,C321,C322,C323,C324,C325,C326,C327,C328,C329。證據：`CAPSTONE/open_model_gates/reliability_audit_20261129/repository/experiments/qwen35_gate3_audit_20261129/evidence/E_122B/responses/0552e3cc574bb24bfe8a/request_audit.json;timestamps=CAPSTONE/open_model_gates/reliability_audit_20261129/repository/experiments/qwen35_gate3_audit_20261129/evidence/E_122B/events.jsonl#CAPSTONE/open_model_gates/reliability_audit_20261129/repository/experiments/qwen35_gate3_audit_20261129/evidence/E_122B/launch.json#argv model path`。
- 權重來源／本機路徑：無紀錄；條件 C305,C306,C307,C308,C309,C310,C311,C312,C313,C314,C315,C316,C330。證據：`CAPSTONE/open_model_gates/gate2_results_20261128/attempt3/case_A/request_audit.json#欄位不存在／無可用證據`。
- 權重revision：無紀錄；條件 C305,C306,C307,C308,C309,C310,C311,C312,C313,C314,C315,C316,C317,C318,C319,C320,C321,C322,C323,C324,C325,C326,C327,C328,C329,C330。證據：`CAPSTONE/open_model_gates/gate2_results_20261128/attempt3/case_A/request_audit.json#欄位不存在／無可用證據`。
- 量化：moe_wna16；條件 C317,C318,C319,C320,C321,C322,C323,C324,C325,C326,C327,C328,C329。證據：`CAPSTONE/open_model_gates/reliability_audit_20261129/repository/experiments/qwen35_gate3_audit_20261129/evidence/E_122B/responses/0552e3cc574bb24bfe8a/request_audit.json;timestamps=CAPSTONE/open_model_gates/reliability_audit_20261129/repository/experiments/qwen35_gate3_audit_20261129/evidence/E_122B/events.jsonl#CAPSTONE/open_model_gates/reliability_audit_20261129/repository/experiments/qwen35_gate3_audit_20261129/evidence/E_122B/launch.json#argv --quantization`。
- 量化：無紀錄；條件 C305,C306,C307,C308,C309,C310,C311,C312,C313,C314,C315,C316,C330。證據：`CAPSTONE/open_model_gates/gate2_results_20261128/attempt3/case_A/request_audit.json#欄位不存在／無可用證據`。
- 推論框架與版本：vLLM 0.33.0；條件 C317,C318,C319,C320,C321,C322,C323,C324,C325,C326,C327,C328,C329。證據：`CAPSTONE/open_model_gates/reliability_audit_20261129/repository/experiments/qwen35_gate3_audit_20261129/evidence/E_122B/responses/0552e3cc574bb24bfe8a/request_audit.json;timestamps=CAPSTONE/open_model_gates/reliability_audit_20261129/repository/experiments/qwen35_gate3_audit_20261129/evidence/E_122B/events.jsonl#CAPSTONE/open_model_gates/reliability_audit_20261129/repository/experiments/qwen35_gate3_audit_20261129/evidence/E_122B/server.log#Initializing a V1 LLM engine`。
- 推論框架與版本：vLLM 0.33.0（有server.log的批次；其他批次版本另核）；條件 C330。證據：`CAPSTONE/qwen_oracle_single/experiments/qwen_oracle_single_20261207/raw/reused_122B/cc4d-10_46__step11/request_audit.json;timestamps=CAPSTONE/qwen_oracle_single/experiments/qwen_oracle_single_20261207/raw/events.jsonl#server.log Initializing a V1 LLM engine/version`。
- 推論框架與版本：無紀錄；條件 C305,C306,C307,C308,C309,C310,C311,C312,C313,C314,C315,C316。證據：`CAPSTONE/open_model_gates/gate2_results_20261128/attempt3/case_A/request_audit.json#欄位不存在／無可用證據`。
- Thinking：false；條件 C305,C306,C307,C308,C309,C310,C311,C312,C313,C314,C315,C316,C317,C318,C319,C320,C321,C322,C323,C324,C325,C326,C327,C328,C329,C330。證據：`CAPSTONE/open_model_gates/gate2_results_20261128/attempt3/case_A/request_audit.json#chat_template_kwargs.enable_thinking`。
- Temperature：0；條件 C305,C306,C307,C308,C309,C310,C311,C312,C313,C314,C315,C316,C317,C318,C319,C320,C321,C322,C323,C324,C325,C326,C327,C328,C329,C330。證據：`CAPSTONE/open_model_gates/gate2_results_20261128/attempt3/case_A/request_audit.json#request_audit.temperature`。
- Top-p：無紀錄；條件 C305,C306,C307,C308,C309,C310,C311,C312,C313,C314,C315,C316,C330。證據：`CAPSTONE/open_model_gates/gate2_results_20261128/attempt3/case_A/request_audit.json#request_audit.top_p`。
- Top-p：0.95；條件 C317,C318,C319,C320,C321,C322,C323,C324,C325,C326,C327,C328,C329。證據：`CAPSTONE/open_model_gates/reliability_audit_20261129/repository/experiments/qwen35_gate3_audit_20261129/evidence/E_122B/responses/0552e3cc574bb24bfe8a/request_audit.json;timestamps=CAPSTONE/open_model_gates/reliability_audit_20261129/repository/experiments/qwen35_gate3_audit_20261129/evidence/E_122B/events.jsonl#CAPSTONE/open_model_gates/reliability_audit_20261129/repository/experiments/qwen35_gate3_audit_20261129/evidence/E_122B/server.log#Default vLLM sampling parameters overridden; top_p（server預設，request未指定）`。
- Max output tokens：2048；條件 C307,C310,C313,C316,C322。證據：`CAPSTONE/open_model_gates/gate2_results_20261128/attempt3/case_D/request_audit.json#max_tokens`。
- Max output tokens：4096；條件 C305,C306,C308,C309,C311,C312,C314,C315,C317,C318,C319,C320,C323,C324,C325,C326,C327,C328。證據：`CAPSTONE/open_model_gates/gate2_results_20261128/attempt3/case_A/request_audit.json#max_tokens`。
- Max output tokens：8192；條件 C321,C329,C330。證據：`CAPSTONE/open_model_gates/reliability_audit_20261129/repository/experiments/qwen35_gate3_audit_20261129/evidence/F_122B/responses/00abb48f1029c8dc4a94/request_audit.json;timestamps=CAPSTONE/open_model_gates/reliability_audit_20261129/repository/experiments/qwen35_gate3_audit_20261129/evidence/F_122B/events.jsonl#max_tokens / source_request.generation.max_output_tokens`。
- JSON模式：json；條件 C325,C326,C327,C328。證據：`CAPSTONE/open_model_gates/reliability_audit_20261129/repository/experiments/qwen35_gate3_audit_20261129/evidence/qwen35_gate3_20261128/k32_fwd_k8/responses/0060b1b53e5f9a83da37/request_audit.json;timestamps=CAPSTONE/open_model_gates/reliability_audit_20261129/repository/experiments/qwen35_gate3_audit_20261129/evidence/qwen35_gate3_20261128/events.jsonl#response_format / source_request.generation.response_format`。
- JSON模式：{"type":"json_object"}；條件 C305,C306,C307,C308,C309,C310,C311,C312,C313,C314,C315,C316,C317,C318,C319,C320,C321,C322,C323,C324,C329,C330。證據：`CAPSTONE/open_model_gates/gate2_results_20261128/attempt3/case_A/request_audit.json#response_format`。
- Response schema：無紀錄；條件 C305,C306,C307,C308,C309,C310,C311,C312,C313,C314,C315,C316,C317,C318,C319,C320,C321,C322,C323,C324,C325,C326,C327,C328,C329,C330。證據：`CAPSTONE/open_model_gates/gate2_results_20261128/attempt3/case_A/request_audit.json#request_audit.response_schema`。
- 影片fps：無紀錄；條件 C321,C330。證據：`CAPSTONE/open_model_gates/reliability_audit_20261129/repository/experiments/qwen35_gate3_audit_20261129/evidence/F_122B/responses/00abb48f1029c8dc4a94/request_audit.json;timestamps=CAPSTONE/open_model_gates/reliability_audit_20261129/repository/experiments/qwen35_gate3_audit_20261129/evidence/F_122B/events.jsonl#source_request.fps`。
- 影片fps：2.0；條件 C305,C306,C307,C308,C309,C310,C311,C312,C313,C314,C315,C316,C317,C318,C319,C320,C322,C323,C324,C325,C326,C327,C328,C329。證據：`CAPSTONE/open_model_gates/gate2_results_20261128/attempt3/case_A/request_audit.json#source_request.fps`。
- 解析度／像素上限：無紀錄；條件 C305,C306,C307,C308,C309,C310,C311,C312,C313,C314,C315,C316。證據：`CAPSTONE/open_model_gates/gate2_results_20261128/attempt3/case_A/request_audit.json#欄位不存在／無可用證據`。
- 解析度／像素上限：{"height":288,"mm_processor_kwargs":{"cap_pixels_per_frame":false,"do_resize":true,"do_sample_frames":false,"max_frames":100000,"size":{"longest_edge":600000000,"shortest_edge":4096}},"width":512}；條件 C325,C326,C327,C328。證據：`CAPSTONE/open_model_gates/reliability_audit_20261129/repository/experiments/qwen35_gate3_audit_20261129/evidence/qwen35_gate3_20261128/k32_fwd_k8/responses/0d3461a3d5913f21efa2/request_audit.json;timestamps=CAPSTONE/open_model_gates/reliability_audit_20261129/repository/experiments/qwen35_gate3_audit_20261129/evidence/qwen35_gate3_20261128/events.jsonl#media.height/width;mm_processor_kwargs`。
- 解析度／像素上限：{"height":320,"mm_processor_kwargs":{"cap_pixels_per_frame":false,"do_resize":true,"do_sample_frames":false,"max_frames":100000,"size":{"longest_edge":600000000,"shortest_edge":4096}},"width":568}；條件 C325,C326,C327,C328。證據：`CAPSTONE/open_model_gates/reliability_audit_20261129/repository/experiments/qwen35_gate3_audit_20261129/evidence/qwen35_gate3_20261128/k32_fwd_k8/responses/12a4e06ffca2c12b6ff6/request_audit.json;timestamps=CAPSTONE/open_model_gates/reliability_audit_20261129/repository/experiments/qwen35_gate3_audit_20261129/evidence/qwen35_gate3_20261128/events.jsonl#media.height/width;mm_processor_kwargs`。
- 解析度／像素上限：{"height":352,"mm_processor_kwargs":{"cap_pixels_per_frame":false,"do_resize":true,"do_sample_frames":false,"max_frames":100000,"size":{"longest_edge":600000000,"shortest_edge":4096}},"width":626}；條件 C325,C326,C327,C328。證據：`CAPSTONE/open_model_gates/reliability_audit_20261129/repository/experiments/qwen35_gate3_audit_20261129/evidence/qwen35_gate3_20261128/k32_fwd_k8/responses/0060b1b53e5f9a83da37/request_audit.json;timestamps=CAPSTONE/open_model_gates/reliability_audit_20261129/repository/experiments/qwen35_gate3_audit_20261129/evidence/qwen35_gate3_20261128/events.jsonl#media.height/width;mm_processor_kwargs`。
- 解析度／像素上限：{"height":480,"mm_processor_kwargs":{"cap_pixels_per_frame":false,"do_resize":true,"do_sample_frames":false,"max_frames":100000,"size":{"longest_edge":600000000,"shortest_edge":4096}},"width":854}；條件 C321,C329,C330。證據：`CAPSTONE/open_model_gates/reliability_audit_20261129/repository/experiments/qwen35_gate3_audit_20261129/evidence/F_122B/responses/00abb48f1029c8dc4a94/request_audit.json;timestamps=CAPSTONE/open_model_gates/reliability_audit_20261129/repository/experiments/qwen35_gate3_audit_20261129/evidence/F_122B/events.jsonl#media.height/width;mm_processor_kwargs`。
- 解析度／像素上限：{"height":null,"mm_processor_kwargs":{"cap_pixels_per_frame":false,"do_resize":false,"do_sample_frames":false,"max_frames":100000,"size":{"longest_edge":600000000,"shortest_edge":4096}},"width":null}；條件 C322。證據：`CAPSTONE/open_model_gates/reliability_audit_20261129/repository/experiments/qwen35_gate3_audit_20261129/evidence/qwen35_gate2_attempt6_20261128/case_D/request_audit.json;timestamps=CAPSTONE/open_model_gates/reliability_audit_20261129/repository/experiments/qwen35_gate3_audit_20261129/evidence/qwen35_gate2_attempt6_20261128/events.jsonl#media.height/width;mm_processor_kwargs`。
- 解析度／像素上限：{"height":null,"mm_processor_kwargs":{"cap_pixels_per_frame":false,"do_resize":true,"do_sample_frames":false,"max_frames":100000,"size":{"longest_edge":600000000,"shortest_edge":4096}},"width":null}；條件 C317,C318,C319,C320,C323,C324。證據：`CAPSTONE/open_model_gates/reliability_audit_20261129/repository/experiments/qwen35_gate3_audit_20261129/evidence/E_122B/responses/0552e3cc574bb24bfe8a/request_audit.json;timestamps=CAPSTONE/open_model_gates/reliability_audit_20261129/repository/experiments/qwen35_gate3_audit_20261129/evidence/E_122B/events.jsonl#media.height/width;mm_processor_kwargs`。
- 影片token預算：無紀錄；條件 C305,C306,C307,C308,C309,C310,C311,C312,C313,C314,C315,C316,C317,C318,C319,C320,C321,C322,C323,C324,C325,C326,C327,C328,C329,C330。證據：`CAPSTONE/open_model_gates/gate2_results_20261128/attempt3/case_A/request_audit.json#欄位不存在／無可用證據`。
- 音訊：無紀錄；條件 C305,C306,C307,C308,C309,C310,C311,C312,C313,C314,C315,C316,C317,C318,C319,C320,C321,C322,C323,C324,C325,C326,C327,C328,C329,C330。證據：`CAPSTONE/open_model_gates/gate2_results_20261128/attempt3/case_A/request_audit.json#欄位不存在／無可用證據`。
- 時間窗口：175 種已記錄值（含缺值狀態）；完整值與逐值來源在 CSV `time_window`。例：無紀錄。來源：`CAPSTONE/open_model_gates/gate2_results_20261128/attempt3/case_A/request_audit.json#欄位不存在／無可用證據`。

權重／環境補充（保留適用範圍，不回填缺失的逐call值）：

{"alias_warning":"qwen35-122b-int4-gate 為served alias；API response.model不是權重revision。response.system_fingerprint有vllm-0.33.0字串，不能當模型版本。","downloaded_weights":{"caveat":"下載manifest記錄revision；server.log revision=None，runtime --revision無紀錄","source":"CAPSTONE/open_model_gates/download_verification_manifest.json#complete.repository/revision","value":{"repository":"Qwen/Qwen3.5-122B-A10B-GPTQ-Int4","revision":"30cd92cba9707a9aba09d1e490ed4b66b78e9606"}},"quantization":{"source":"CAPSTONE/capacity_step1b/Qwen3.5-122B-A10B-GPTQ-Int4/config.json#quantization_config; CAPSTONE/open_model_gates/reliability_audit_20261129/repository/experiments/qwen35_gate3_audit_20261129/evidence/qwen35_gate3_20261128/server.log#quantization=moe_wna16","value":"GPTQ Int4 weights; vLLM moe_wna16"}}


一致性：有已記錄差異；部分欄位無紀錄，無法確認完全一致。已記錄不同值的欄位：endpoint, inference_framework, max_output_tokens, json_mode, resolution_or_pixel_limit。

收集日期（UTC；數量為證據筆數；完整邊界 call ID、來源與缺失數在 CSV）：

- **C305** `diagnostic_gate2/attempt3/case_A;video=True;k=55`：first=無紀錄；last_start=無紀錄；last_finish=無紀錄；records=1；缺開始時間=1。
- **C306** `diagnostic_gate2/attempt3/case_B_C;video=True;k=79`：first=無紀錄；last_start=無紀錄；last_finish=無紀錄；records=1；缺開始時間=1。
- **C307** `diagnostic_gate2/attempt3/case_D;video=True;k=32`：first=無紀錄；last_start=無紀錄；last_finish=無紀錄；records=1；缺開始時間=1。
- **C308** `diagnostic_gate2/attempt4/case_A;video=True;k=55`：first=無紀錄；last_start=無紀錄；last_finish=無紀錄；records=1；缺開始時間=1。
- **C309** `diagnostic_gate2/attempt4/case_B_C;video=True;k=79`：first=無紀錄；last_start=無紀錄；last_finish=無紀錄；records=1；缺開始時間=1。
- **C310** `diagnostic_gate2/attempt4/case_D;video=True;k=32`：first=無紀錄；last_start=無紀錄；last_finish=無紀錄；records=1；缺開始時間=1。
- **C311** `diagnostic_gate2/attempt5/case_A;video=True;k=55`：first=無紀錄；last_start=無紀錄；last_finish=無紀錄；records=1；缺開始時間=1。
- **C312** `diagnostic_gate2/attempt5/case_B_C;video=True;k=79`：first=無紀錄；last_start=無紀錄；last_finish=無紀錄；records=1；缺開始時間=1。
- **C313** `diagnostic_gate2/attempt5/case_D;video=True;k=32`：first=無紀錄；last_start=無紀錄；last_finish=無紀錄；records=1；缺開始時間=1。
- **C314** `diagnostic_gate2/attempt6/case_A;video=True;k=55`：first=無紀錄；last_start=無紀錄；last_finish=無紀錄；records=1；缺開始時間=1。
- **C315** `diagnostic_gate2/attempt6/case_B_C;video=True;k=79`：first=無紀錄；last_start=無紀錄；last_finish=無紀錄；records=1；缺開始時間=1。
- **C316** `diagnostic_gate2/attempt6/case_D;video=True;k=32`：first=無紀錄；last_start=無紀錄；last_finish=無紀錄；records=1；缺開始時間=1。
- **C317** `qwen35_gate3_audit_20261129/E_122B/responses;video=False;k=4`：first=2026-11-30T03:24:38Z；last_start=2026-11-30T03:24:38Z；last_finish=2026-11-30T03:24:44Z；records=1；缺開始時間=0。
- **C318** `qwen35_gate3_audit_20261129/E_122B/responses;video=False;k=5`：first=2026-11-30T03:26:36Z；last_start=2026-11-30T03:26:36Z；last_finish=2026-11-30T03:26:43Z；records=1；缺開始時間=0。
- **C319** `qwen35_gate3_audit_20261129/E_122B/responses;video=False;k=7`：first=2026-11-30T03:25:14Z；last_start=2026-11-30T03:28:14Z；last_finish=2026-11-30T03:28:23Z；records=2；缺開始時間=0。
- **C320** `qwen35_gate3_audit_20261129/E_122B/responses;video=False;k=8`：first=2026-11-30T03:23:31Z；last_start=2026-11-30T03:29:32Z；last_finish=2026-11-30T03:29:42Z；records=33；缺開始時間=0。
- **C321** `qwen35_gate3_audit_20261129/F_122B/responses;video=True;k=2`：first=2026-11-30T03:33:24Z；last_start=2026-11-30T03:49:10Z；last_finish=2026-11-30T03:49:17Z；records=100；缺開始時間=0。
- **C322** `qwen35_gate3_audit_20261129/qwen35_gate2_attempt6_20261128;video=True;k=32`：first=無紀錄；last_start=無紀錄；last_finish=無紀錄；records=1；缺開始時間=1。
- **C323** `qwen35_gate3_audit_20261129/qwen35_gate2_attempt6_20261128;video=True;k=55`：first=無紀錄；last_start=無紀錄；last_finish=無紀錄；records=1；缺開始時間=1。
- **C324** `qwen35_gate3_audit_20261129/qwen35_gate2_attempt6_20261128;video=True;k=79`：first=無紀錄；last_start=無紀錄；last_finish=無紀錄；records=1；缺開始時間=1。
- **C325** `qwen35_gate3_audit_20261129/qwen35_gate3_20261128/k32_fwd_k8/responses;video=True;k=8`：first=2026-11-28T22:43:01Z；last_start=2026-11-29T01:39:12Z；last_finish=2026-11-29T02:33:16Z；records=452；缺開始時間=0。
- **C326** `qwen35_gate3_audit_20261129/qwen35_gate3_20261128/k32_fwd_kall/responses;video=True;k=all`：first=2026-11-28T22:43:01Z；last_start=2026-11-28T23:58:23Z；last_finish=2026-11-29T02:33:16Z；records=31；缺開始時間=0。
- **C327** `qwen35_gate3_audit_20261129/qwen35_gate3_resume_20261129/k32_fwd_k8/responses;video=True;k=8`：first=2026-11-29T21:46:41Z；last_start=2026-11-29T22:56:48Z；last_finish=2026-11-29T22:58:14Z；records=452；缺開始時間=419。
- **C328** `qwen35_gate3_audit_20261129/qwen35_gate3_resume_20261129/k32_fwd_kall/responses;video=True;k=all`：first=2026-11-29T21:46:41Z；last_start=2026-11-29T22:56:48Z；last_finish=2026-11-29T22:58:14Z；records=64；缺開始時間=31。
- **C329** `qwen_oracle_single_20261207/122B_pilot/responses;video=True;k=2`：first=2026-12-07T21:38:59Z；last_start=2026-12-07T21:40:15Z；last_finish=2026-12-07T21:40:26Z；records=10；缺開始時間=0。
- **C330** `qwen_oracle_single_20261207/reused_122B;video=True;k=2`：first=無紀錄；last_start=無紀錄；last_finish=無紀錄；records=100；缺開始時間=100。

### Qwen3-VL-32B × HD-EPIC

- 完整模型ID／served alias：/home/nyu-data/models/Qwen3-VL-32B-Instruct；條件 C266,C267,C268,C269,C270,C271,C272,C273,C274,C275,C276,C277,C278,C279,C280,C281,C282,C283,C284,C285,C286,C287。證據：`CAPSTONE/capacity_audit/hd_inventory.json#[224](/home/nyu-data/Capstone-14/outputs/qwen32b_capacity_20261103/hdepic-dense-022/calls/hdepic-dense-022__batch-2.json)#record.model / record.config.model`。
- API回應版本字串：無紀錄；條件 C266,C267,C268,C269,C270,C271,C272,C273,C274,C275,C276,C277,C278,C279,C280,C281,C282,C283,C284,C285,C286,C287。證據：`CAPSTONE/capacity_audit/hd_inventory.json#[224](/home/nyu-data/Capstone-14/outputs/qwen32b_capacity_20261103/hdepic-dense-022/calls/hdepic-dense-022__batch-2.json)#欄位不存在／無可用證據`。
- Endpoint／server綁定：無紀錄；條件 C266,C267,C268,C269,C270,C271,C272,C273,C274,C275,C276,C277,C278,C279,C280,C281,C282,C283,C284,C285,C286,C287。證據：`CAPSTONE/capacity_audit/hd_inventory.json#[224](/home/nyu-data/Capstone-14/outputs/qwen32b_capacity_20261103/hdepic-dense-022/calls/hdepic-dense-022__batch-2.json)#欄位不存在／無可用證據`。
- Region：無紀錄；條件 C266,C267,C268,C269,C270,C271,C272,C273,C274,C275,C276,C277,C278,C279,C280,C281,C282,C283,C284,C285,C286,C287。證據：`CAPSTONE/capacity_audit/hd_inventory.json#[224](/home/nyu-data/Capstone-14/outputs/qwen32b_capacity_20261103/hdepic-dense-022/calls/hdepic-dense-022__batch-2.json)#欄位不存在／無可用證據`。
- 權重來源／本機路徑：/home/nyu-data/models/Qwen3-VL-32B-Instruct；條件 C266,C267,C268,C269,C270,C271,C272,C273,C274,C275,C276,C277,C278,C279,C280,C281,C282,C283,C284,C285,C286,C287。證據：`CAPSTONE/capacity_audit/hd_inventory.json#[224](/home/nyu-data/Capstone-14/outputs/qwen32b_capacity_20261103/hdepic-dense-022/calls/hdepic-dense-022__batch-2.json)#record.model / record.config.model（本機權重路徑）`。
- 權重revision：0cfaf48183f594c314753d30a4c4974bc75f3ccb；條件 C271,C272,C273,C274,C275,C276,C277,C278,C279,C280,C281,C282,C283,C284,C285,C286,C287。證據：`CAPSTONE/capacity_audit/hd_inventory.json#[224](/home/nyu-data/Capstone-14/outputs/qwen32b_capacity_20261103/hdepic-dense-022/calls/hdepic-dense-022__batch-2.json)#record.model_revision`。
- 權重revision：無紀錄；條件 C266,C267,C268,C269,C270。證據：`CAPSTONE/hd_epic_video_gain_followups/results/hd_epic_video_gain_followups_20261207/inputs/vm2/qwen_novideo_hdepic_20261201/out_32b/calls.jsonl.gz:L1#欄位不存在／無可用證據`。
- 量化：none;dtype=bfloat16；條件 C271,C272,C273,C274,C275。證據：`CAPSTONE/capacity_audit/hd_inventory.json#[4311](/home/nyu-data/Capstone-14/outputs/qwen32b_accelerated_baseline_20261109/k4/calls/hdepic-dense-065__batch-1.json)#record.config.quantization/dtype`。
- 量化：無紀錄；條件 C266,C267,C268,C269,C270,C276,C277,C278,C279,C280,C281,C282,C283,C284,C285,C286,C287。證據：`CAPSTONE/capacity_audit/hd_inventory.json#[224](/home/nyu-data/Capstone-14/outputs/qwen32b_capacity_20261103/hdepic-dense-022/calls/hdepic-dense-022__batch-2.json)#欄位不存在／無可用證據`。
- 推論框架與版本：HF Transformers（版本另列；僅記錄HF/config）；條件 C276,C277,C278,C279,C280,C281,C282,C283,C284,C285,C286,C287。證據：`CAPSTONE/capacity_audit/hd_inventory.json#[224](/home/nyu-data/Capstone-14/outputs/qwen32b_capacity_20261103/hdepic-dense-022/calls/hdepic-dense-022__batch-2.json)#record.backend / record.config`。
- 推論框架與版本：vllm_tp4_apc；條件 C271,C272,C273,C274,C275。證據：`CAPSTONE/capacity_audit/hd_inventory.json#[4311](/home/nyu-data/Capstone-14/outputs/qwen32b_accelerated_baseline_20261109/k4/calls/hdepic-dense-065__batch-1.json)#record.backend / record.config`。
- 推論框架與版本：無紀錄；條件 C266,C267,C268,C269,C270。證據：`CAPSTONE/hd_epic_video_gain_followups/results/hd_epic_video_gain_followups_20261207/inputs/vm2/qwen_novideo_hdepic_20261201/out_32b/calls.jsonl.gz:L1#欄位不存在／無可用證據`。
- Thinking：無紀錄；條件 C266,C267,C268,C269,C270,C271,C272,C273,C274,C275,C276,C277,C278,C279,C280,C281,C282,C283,C284,C285,C286,C287。證據：`CAPSTONE/capacity_audit/hd_inventory.json#[224](/home/nyu-data/Capstone-14/outputs/qwen32b_capacity_20261103/hdepic-dense-022/calls/hdepic-dense-022__batch-2.json)#欄位不存在／無可用證據`。
- Temperature：無紀錄；條件 C266,C267,C268,C269,C270,C276,C277,C278,C279,C280,C281,C282,C283,C284,C285,C286,C287。證據：`CAPSTONE/capacity_audit/hd_inventory.json#[224](/home/nyu-data/Capstone-14/outputs/qwen32b_capacity_20261103/hdepic-dense-022/calls/hdepic-dense-022__batch-2.json)#record.config.do_sample=false；temperature未記錄，不等同0`。
- Temperature：0；條件 C271,C272,C273,C274,C275。證據：`CAPSTONE/capacity_audit/hd_inventory.json#[4311](/home/nyu-data/Capstone-14/outputs/qwen32b_accelerated_baseline_20261109/k4/calls/hdepic-dense-065__batch-1.json)#record.sampling.temperature`。
- Top-p：無紀錄；條件 C266,C267,C268,C269,C270,C276,C277,C278,C279,C280,C281,C282,C283,C284,C285,C286,C287。證據：`CAPSTONE/capacity_audit/hd_inventory.json#[224](/home/nyu-data/Capstone-14/outputs/qwen32b_capacity_20261103/hdepic-dense-022/calls/hdepic-dense-022__batch-2.json)#欄位不存在／無可用證據`。
- Top-p：1；條件 C271,C272,C273,C274,C275。證據：`CAPSTONE/capacity_audit/hd_inventory.json#[4311](/home/nyu-data/Capstone-14/outputs/qwen32b_accelerated_baseline_20261109/k4/calls/hdepic-dense-065__batch-1.json)#record.sampling.top_p`。
- Max output tokens：無紀錄；條件 C266,C267,C268,C269,C270。證據：`CAPSTONE/hd_epic_video_gain_followups/results/hd_epic_video_gain_followups_20261207/inputs/vm2/qwen_novideo_hdepic_20261201/out_32b/calls.jsonl.gz:L1#欄位不存在／無可用證據`。
- Max output tokens：2048；條件 C271,C272,C273,C274,C275,C276,C277,C278,C279,C280,C281,C282,C283,C284,C285,C286,C287。證據：`CAPSTONE/capacity_audit/hd_inventory.json#[224](/home/nyu-data/Capstone-14/outputs/qwen32b_capacity_20261103/hdepic-dense-022/calls/hdepic-dense-022__batch-2.json)#record.config.max_new_tokens`。
- JSON模式：prompt要求JSON；API強制模式無紀錄；條件 C266,C267,C268,C269,C270,C271,C272,C273,C274,C275,C276,C277,C278,C279,C280,C281,C282,C283,C284,C285,C286,C287。證據：`CAPSTONE/capacity_audit/hd_inventory.json#[224](/home/nyu-data/Capstone-14/outputs/qwen32b_capacity_20261103/hdepic-dense-022/calls/hdepic-dense-022__batch-2.json)#record.source_request.system/user`。
- Response schema：無紀錄；條件 C266,C267,C268,C269,C270,C271,C272,C273,C274,C275,C276,C277,C278,C279,C280,C281,C282,C283,C284,C285,C286,C287。證據：`CAPSTONE/capacity_audit/hd_inventory.json#[224](/home/nyu-data/Capstone-14/outputs/qwen32b_capacity_20261103/hdepic-dense-022/calls/hdepic-dense-022__batch-2.json)#欄位不存在／無可用證據`。
- 影片fps：無紀錄；條件 C266,C267,C268,C269,C270。證據：`CAPSTONE/hd_epic_video_gain_followups/results/hd_epic_video_gain_followups_20261207/inputs/vm2/qwen_novideo_hdepic_20261201/out_32b/calls.jsonl.gz:L1#欄位不存在／無可用證據`。
- 影片fps：2.0；條件 C271,C272,C273,C274,C275,C276,C277,C278,C279,C280,C281,C282,C283,C284,C285,C286,C287。證據：`CAPSTONE/capacity_audit/hd_inventory.json#[224](/home/nyu-data/Capstone-14/outputs/qwen32b_capacity_20261103/hdepic-dense-022/calls/hdepic-dense-022__batch-2.json)#record.source_request.fps`。
- 解析度／像素上限：無紀錄；條件 C266,C267,C268,C269,C270。證據：`CAPSTONE/hd_epic_video_gain_followups/results/hd_epic_video_gain_followups_20261207/inputs/vm2/qwen_novideo_hdepic_20261201/out_32b/calls.jsonl.gz:L1#欄位不存在／無可用證據`。
- 解析度／像素上限：[480,480]；條件 C271,C272,C273,C274,C275,C276,C277,C278,C279,C280,C281,C282,C283,C284,C285,C286,C287。證據：`CAPSTONE/capacity_audit/hd_inventory.json#[224](/home/nyu-data/Capstone-14/outputs/qwen32b_capacity_20261103/hdepic-dense-022/calls/hdepic-dense-022__batch-2.json)#record.video_shape[1:3]=height,width`。
- 影片token預算：無紀錄；條件 C266,C267,C268,C269,C270,C271,C272,C273,C274,C275,C276,C277,C278,C279,C280,C281,C282,C283,C284,C285,C286,C287。證據：`CAPSTONE/capacity_audit/hd_inventory.json#[224](/home/nyu-data/Capstone-14/outputs/qwen32b_capacity_20261103/hdepic-dense-022/calls/hdepic-dense-022__batch-2.json)#欄位不存在／無可用證據`。
- 音訊：無紀錄；條件 C266,C267,C268,C269,C270,C271,C272,C273,C274,C275,C276,C277,C278,C279,C280,C281,C282,C283,C284,C285,C286,C287。證據：`CAPSTONE/capacity_audit/hd_inventory.json#[224](/home/nyu-data/Capstone-14/outputs/qwen32b_capacity_20261103/hdepic-dense-022/calls/hdepic-dense-022__batch-2.json)#欄位不存在／無可用證據`。
- 時間窗口：77 種已記錄值（含缺值狀態）；完整值與逐值來源在 CSV `time_window`。例：無紀錄。來源：`CAPSTONE/hd_epic_video_gain_followups/results/hd_epic_video_gain_followups_20261207/inputs/vm2/qwen_novideo_hdepic_20261201/out_32b/calls.jsonl.gz:L1#欄位不存在／無可用證據`。

權重／環境補充（保留適用範圍，不回填缺失的逐call值）：

{"decoding":{"caveat":"混合HF與vLLM；歷史vLLM版本無紀錄；HF逐call版本無紀錄","source":"CAPSTONE/capacity_audit/hd_inventory.json#[].record.config/sampling/backend","value":"HF config.do_sample=false; max_new_tokens=2048; vLLM加速 sampling.temperature=0,top_p=1,max_tokens=2048"},"engine":{"caveat":"max_model_len=230000是上下文長度，不當作video_token_budget","source":"HIST/qwen32b_accelerated_baseline_20261109/engine_config.json","value":{"disable_log_stats":false,"dtype":"bfloat16","enable_chunked_prefill":true,"enable_prefix_caching":true,"enforce_eager":true,"generation_config":"vllm","gpu_memory_utilization":0.8,"limit_mm_per_prompt":{"image":0,"video":{"count":1,"height":480,"num_frames":1800,"width":480}},"max_model_len":230000,"max_num_batched_tokens":212992,"max_num_seqs":1,"mm_processor_kwargs":{"do_resize":false,"do_sample_frames":false},"model":"/home/nyu-data/models/Qwen3-VL-32B-Instruct","quantization":null,"seed":20261103,"skip_mm_profiling":true,"tensor_parallel_size":4}},"weights":{"caveat":"Hub repository來源無紀錄；無影片call未記錄revision，不能宣稱沿用","source":"CAPSTONE/capacity_audit/hd_inventory.json#[].record.model/model_revision/config.model","value":"/home/nyu-data/models/Qwen3-VL-32B-Instruct; revision=0cfaf48183f594c314753d30a4c4974bc75f3ccb"}}


一致性：有已記錄差異；部分欄位無紀錄，無法確認完全一致。已記錄不同值的欄位：inference_framework。

收集日期（UTC；數量為證據筆數；完整邊界 call ID、來源與缺失數在 CSV）：

- **C266** `novideo_20261201/out_32b;video=False;k=1`：first=無紀錄；last_start=無紀錄；last_finish=無紀錄；records=2336；缺開始時間=2336。
- **C267** `novideo_20261201/out_32b;video=False;k=16`：first=無紀錄；last_start=無紀錄；last_finish=無紀錄；records=146；缺開始時間=146。
- **C268** `novideo_20261201/out_32b;video=False;k=32`：first=無紀錄；last_start=無紀錄；last_finish=無紀錄；records=73；缺開始時間=73。
- **C269** `novideo_20261201/out_32b;video=False;k=4`：first=無紀錄；last_start=無紀錄；last_finish=無紀錄；records=584；缺開始時間=584。
- **C270** `novideo_20261201/out_32b;video=False;k=8`：first=無紀錄；last_start=無紀錄；last_finish=無紀錄；records=292；缺開始時間=292。
- **C271** `qwen32b_accelerated_baseline_20261109/k16;video=True;k=16`：first=2026-11-09T19:20:06.309900Z；last_start=2026-11-10T02:13:39.098330Z；last_finish=2026-11-10T02:13:57.224000Z；records=44；缺開始時間=0。
- **C272** `qwen32b_accelerated_baseline_20261109/k1;video=True;k=1`：first=2026-11-09T18:19:52.223178Z；last_start=2026-11-10T02:17:26.375103Z；last_finish=2026-11-10T02:17:29.173631Z；records=2015；缺開始時間=0。
- **C273** `qwen32b_accelerated_baseline_20261109/k32;video=True;k=32`：first=2026-11-09T19:18:31.174830Z；last_start=2026-11-10T02:10:38.059088Z；last_finish=2026-11-10T02:13:21.333061Z；records=22；缺開始時間=0。
- **C274** `qwen32b_accelerated_baseline_20261109/k4;video=True;k=4`：first=2026-11-09T19:21:17.265517Z；last_start=2026-11-10T02:15:19.612886Z；last_finish=2026-11-10T02:15:25.614300Z；records=176；缺開始時間=0。
- **C275** `qwen32b_accelerated_baseline_20261109/k8;video=True;k=8`：first=2026-11-09T19:20:40.354318Z；last_start=2026-11-10T02:14:27.399325Z；last_finish=2026-11-10T02:14:37.426231Z；records=88；缺開始時間=0。
- **C276** `qwen32b_baseline_20261107/capacity/gpu1;video=True;k=1`：first=2026-11-08T02:25:50.368585Z；last_start=2026-11-08T02:30:55.615481Z；last_finish=2026-11-08T02:31:01.290057Z；records=3；缺開始時間=0。
- **C277** `qwen32b_baseline_20261107/capacity/gpu1;video=True;k=32`：first=2026-11-08T02:24:34.600832Z；last_start=2026-11-08T02:31:19.177639Z；last_finish=2026-11-08T02:31:24.421094Z；records=73；缺開始時間=0。
- **C278** `qwen32b_baseline_20261107/capacity/gpu2;video=True;k=1`：first=2026-11-08T02:42:04.185956Z；last_start=2026-11-08T03:32:48.855744Z；last_finish=2026-11-08T03:33:06.931434Z；records=3；缺開始時間=0。
- **C279** `qwen32b_baseline_20261107/capacity/gpu2;video=True;k=32`：first=2026-11-08T02:31:50.807323Z；last_start=2026-11-08T03:33:23.585836Z；last_finish=2026-11-08T03:33:42.911211Z；records=73；缺開始時間=0。
- **C280** `qwen32b_baseline_20261107/capacity/gpu3;video=True;k=1`：first=2026-11-08T20:22:35.014521Z；last_start=2026-11-08T20:26:52.451706Z；last_finish=2026-11-08T20:27:15.366233Z；records=2；缺開始時間=0。
- **C281** `qwen32b_baseline_20261107/capacity/gpu3;video=True;k=32`：first=2026-11-08T17:56:11.695061Z；last_start=2026-11-08T20:28:48.530911Z；last_finish=2026-11-08T20:29:08.176559Z；records=50；缺開始時間=0。
- **C282** `qwen32b_baseline_20261107/k16;video=True;k=16`：first=2026-11-08T03:34:01.528242Z；last_start=2026-11-08T23:02:53.923064Z；last_finish=2026-11-08T23:06:20.847433Z；records=102；缺開始時間=0。
- **C283** `qwen32b_baseline_20261107/k1;video=True;k=1`：first=2026-11-08T02:42:04.185956Z；last_start=2026-11-09T18:16:30.716301Z；last_finish=2026-11-09T18:18:26.813416Z；records=1197；缺開始時間=0。
- **C284** `qwen32b_baseline_20261107/k32;video=True;k=32`：first=2026-11-08T02:31:50.807323Z；last_start=2026-11-08T19:32:55.393066Z；last_finish=2026-11-08T19:36:57.735317Z；records=51；缺開始時間=0。
- **C285** `qwen32b_baseline_20261107/k4;video=True;k=4`：first=2026-11-08T05:17:40.733910Z；last_start=2026-11-09T12:50:26.420927Z；last_finish=2026-11-09T12:53:28.401419Z；records=408；缺開始時間=0。
- **C286** `qwen32b_baseline_20261107/k8;video=True;k=8`：first=2026-11-08T04:11:53.647202Z；last_start=2026-11-09T03:48:23.682529Z；last_finish=2026-11-09T03:51:34.121491Z；records=204；缺開始時間=0。
- **C287** `qwen32b_capacity_20261103;video=True;k=8`：first=2026-11-04T03:24:52.516529Z；last_start=2026-11-04T03:27:55.083292Z；last_finish=2026-11-04T03:28:14.997201Z；records=3；缺開始時間=0。

### Qwen3-VL-32B × CC4D

- 完整模型ID／served alias：qwen3-vl-32b；條件 C148,C149,C150,C151,C152,C153,C154,C155,C156,C157,C158,C159,C160,C161,C162,C163,C164,C165,C166,C167,C168,C169,C170,C171,C172,C173,C174,C175,C176,C177,C178,C179,C180,C181,C182,…（完整對應見CSV）。證據：`CAPSTONE/capacity_audit/log_inventory.json#rows[0]#runs[].run.model`。
- API回應版本字串：qwen3-vl-32b；條件 C262,C263,C264,C265。證據：`CAPSTONE/open_model_gates/reliability_audit_20261129/repository/experiments/qwen35_gate3_audit_20261129/evidence/F_32B/responses/00abb48f1029c8dc4a94/request_audit.json;timestamps=CAPSTONE/open_model_gates/reliability_audit_20261129/repository/experiments/qwen35_gate3_audit_20261129/evidence/F_32B/events.jsonl#response.json model（served alias，非權重revision）`。
- API回應版本字串：無紀錄；條件 C148,C149,C150,C151,C152,C153,C154,C155,C156,C157,C158,C159,C160,C161,C162,C163,C164,C165,C166,C167,C168,C169,C170,C171,C172,C173,C174,C175,C176,C177,C178,C179,C180,C181,C182,…（完整對應見CSV）。證據：`CAPSTONE/capacity_audit/log_inventory.json#rows[0]#欄位不存在／無可用證據`。
- Endpoint／server綁定：http://localhost:8000/v1；條件 C148,C149,C150,C151,C152,C153,C154,C155,C156,C157,C158,C159,C160,C161,C162,C163,C164,C165,C166,C167,C168,C169,C170,C171,C172,C173,C174,C175,C176,C177,C178,C179,C180,C181,C182,…（完整對應見CSV）。證據：`CAPSTONE/capacity_audit/log_inventory.json#rows[0]#runs[].run.provider_info.base_url`。
- Endpoint／server綁定：{"host":"127.0.0.1","port":"8013"}；條件 C262。證據：`CAPSTONE/open_model_gates/reliability_audit_20261129/repository/experiments/qwen35_gate3_audit_20261129/evidence/F_32B/responses/00abb48f1029c8dc4a94/request_audit.json;timestamps=CAPSTONE/open_model_gates/reliability_audit_20261129/repository/experiments/qwen35_gate3_audit_20261129/evidence/F_32B/events.jsonl#CAPSTONE/open_model_gates/reliability_audit_20261129/repository/experiments/qwen35_gate3_audit_20261129/evidence/F_32B/launch.json#argv --host/--port`。
- Endpoint／server綁定：{"host":"127.0.0.1","port":"8023"}；條件 C263,C264,C265。證據：`CAPSTONE/qwen_oracle_single/experiments/qwen_oracle_retry_20261207/raw/request_audit.json;timestamps=CAPSTONE/qwen_oracle_single/experiments/qwen_oracle_retry_20261207/raw/events.jsonl#CAPSTONE/qwen_oracle_single/experiments/qwen_oracle_retry_20261207/raw/launch.json#argv --host/--port`。
- Region：無紀錄；條件 C148,C149,C150,C151,C152,C153,C154,C155,C156,C157,C158,C159,C160,C161,C162,C163,C164,C165,C166,C167,C168,C169,C170,C171,C172,C173,C174,C175,C176,C177,C178,C179,C180,C181,C182,…（完整對應見CSV）。證據：`CAPSTONE/capacity_audit/log_inventory.json#rows[0]#欄位不存在／無可用證據`。
- 權重來源／本機路徑：/home/nyu-data/models/Qwen3-VL-32B-Instruct；條件 C262,C263,C264,C265。證據：`CAPSTONE/open_model_gates/reliability_audit_20261129/repository/experiments/qwen35_gate3_audit_20261129/evidence/F_32B/responses/00abb48f1029c8dc4a94/request_audit.json;timestamps=CAPSTONE/open_model_gates/reliability_audit_20261129/repository/experiments/qwen35_gate3_audit_20261129/evidence/F_32B/events.jsonl#CAPSTONE/open_model_gates/reliability_audit_20261129/repository/experiments/qwen35_gate3_audit_20261129/evidence/F_32B/launch.json#argv model path`。
- 權重來源／本機路徑：無紀錄；條件 C148,C149,C150,C151,C152,C153,C154,C155,C156,C157,C158,C159,C160,C161,C162,C163,C164,C165,C166,C167,C168,C169,C170,C171,C172,C173,C174,C175,C176,C177,C178,C179,C180,C181,C182,…（完整對應見CSV）。證據：`CAPSTONE/capacity_audit/log_inventory.json#rows[0]#欄位不存在／無可用證據`。
- 權重revision：無紀錄；條件 C148,C149,C150,C151,C152,C153,C154,C155,C156,C157,C158,C159,C160,C161,C162,C163,C164,C165,C166,C167,C168,C169,C170,C171,C172,C173,C174,C175,C176,C177,C178,C179,C180,C181,C182,…（完整對應見CSV）。證據：`CAPSTONE/capacity_audit/log_inventory.json#rows[0]#欄位不存在／無可用證據`。
- 量化：無紀錄；條件 C148,C149,C150,C151,C152,C153,C154,C155,C156,C157,C158,C159,C160,C161,C162,C163,C164,C165,C166,C167,C168,C169,C170,C171,C172,C173,C174,C175,C176,C177,C178,C179,C180,C181,C182,…（完整對應見CSV）。證據：`CAPSTONE/capacity_audit/log_inventory.json#rows[0]#欄位不存在／無可用證據`。
- 推論框架與版本：vLLM 0.33.0；條件 C262,C263,C264,C265。證據：`CAPSTONE/open_model_gates/reliability_audit_20261129/repository/experiments/qwen35_gate3_audit_20261129/evidence/F_32B/responses/00abb48f1029c8dc4a94/request_audit.json;timestamps=CAPSTONE/open_model_gates/reliability_audit_20261129/repository/experiments/qwen35_gate3_audit_20261129/evidence/F_32B/events.jsonl#CAPSTONE/open_model_gates/reliability_audit_20261129/repository/experiments/qwen35_gate3_audit_20261129/evidence/F_32B/server.log#Initializing a V1 LLM engine`。
- 推論框架與版本：vLLM；版本無紀錄（歷史run）；條件 C148,C149,C150,C151,C152,C153,C154,C155,C156,C157,C158,C159,C160,C161,C162,C163,C164,C165,C166,C167,C168,C169,C170,C171,C172,C173,C174,C175,C176,C177,C178,C179,C180,C181,C182,…（完整對應見CSV）。證據：`CAPSTONE/capacity_audit/log_inventory.json#rows[0]#runs[].run.provider=vllm`。
- Thinking：無紀錄；條件 C148,C149,C150,C151,C152,C153,C154,C155,C156,C157,C158,C159,C160,C161,C162,C163,C164,C165,C166,C167,C168,C169,C170,C171,C172,C173,C174,C175,C176,C177,C178,C179,C180,C181,C182,…（完整對應見CSV）。證據：`CAPSTONE/capacity_audit/log_inventory.json#rows[0]#欄位不存在／無可用證據`。
- Temperature：0；條件 C148,C149,C150,C151,C152,C153,C154,C155,C156,C157,C158,C159,C160,C161,C162,C163,C164,C165,C166,C167,C168,C169,C170,C171,C172,C173,C174,C175,C176,C177,C178,C179,C180,C181,C182,…（完整對應見CSV）。證據：`CAPSTONE/capacity_audit/log_inventory.json#rows[0]#rows[].request.generation.temperature`。
- Top-p：無紀錄；條件 C148,C149,C150,C151,C152,C153,C154,C155,C156,C157,C158,C159,C160,C161,C162,C163,C164,C165,C166,C167,C168,C169,C170,C171,C172,C173,C174,C175,C176,C177,C178,C179,C180,C181,C182,…（完整對應見CSV）。證據：`CAPSTONE/capacity_audit/log_inventory.json#rows[0]#rows[].request.generation.top_p`。
- Top-p：0.8；條件 C262,C263,C264,C265。證據：`CAPSTONE/open_model_gates/reliability_audit_20261129/repository/experiments/qwen35_gate3_audit_20261129/evidence/F_32B/responses/00abb48f1029c8dc4a94/request_audit.json;timestamps=CAPSTONE/open_model_gates/reliability_audit_20261129/repository/experiments/qwen35_gate3_audit_20261129/evidence/F_32B/events.jsonl#CAPSTONE/open_model_gates/reliability_audit_20261129/repository/experiments/qwen35_gate3_audit_20261129/evidence/F_32B/server.log#Default vLLM sampling parameters overridden; top_p（server預設，request未指定）`。
- Max output tokens：2048；條件 C167,C168,C169,C170,C171,C172,C173,C174,C175,C176,C177,C178,C179,C180,C181,C182,C183,C184,C185,C186,C187,C188,C189,C190,C191,C192,C193,C194,C195,C196,C197,C198,C199,C200,C201,…（完整對應見CSV）。證據：`CAPSTONE/capacity_audit/log_inventory.json#rows[10000]#rows[].request.generation.max_output_tokens`。
- Max output tokens：4096；條件 C148,C149,C150,C151,C152,C153,C154,C155,C156,C157,C158,C159,C160,C161,C162,C163,C164,C165,C166,C245,C246,C247,C248,C249,C250,C251,C252,C253,C254,C255,C256,C257,C258,C259,C260,C261。證據：`CAPSTONE/capacity_audit/log_inventory.json#rows[0]#rows[].request.generation.max_output_tokens`。
- Max output tokens：8192；條件 C262,C263,C264,C265。證據：`CAPSTONE/open_model_gates/reliability_audit_20261129/repository/experiments/qwen35_gate3_audit_20261129/evidence/F_32B/responses/00abb48f1029c8dc4a94/request_audit.json;timestamps=CAPSTONE/open_model_gates/reliability_audit_20261129/repository/experiments/qwen35_gate3_audit_20261129/evidence/F_32B/events.jsonl#max_tokens / source_request.generation.max_output_tokens`。
- JSON模式：json；條件 C148,C149,C150,C151,C152,C153,C154,C155,C156,C157,C158,C159,C160,C161,C162,C163,C164,C165,C166,C167,C168,C169,C170,C171,C172,C173,C174,C175,C176,C177,C178,C179,C180,C181,C182,…（完整對應見CSV）。證據：`CAPSTONE/capacity_audit/log_inventory.json#rows[0]#rows[].request.generation.response_format`。
- JSON模式：{"type":"json_object"}；條件 C262,C263,C264,C265。證據：`CAPSTONE/open_model_gates/reliability_audit_20261129/repository/experiments/qwen35_gate3_audit_20261129/evidence/F_32B/responses/00abb48f1029c8dc4a94/request_audit.json;timestamps=CAPSTONE/open_model_gates/reliability_audit_20261129/repository/experiments/qwen35_gate3_audit_20261129/evidence/F_32B/events.jsonl#response_format / source_request.generation.response_format`。
- Response schema：無紀錄；條件 C148,C149,C150,C151,C152,C153,C154,C155,C156,C157,C158,C159,C160,C161,C162,C163,C164,C165,C166,C167,C168,C169,C170,C171,C172,C173,C174,C175,C176,C177,C178,C179,C180,C181,C182,…（完整對應見CSV）。證據：`CAPSTONE/capacity_audit/log_inventory.json#rows[0]#rows[].request.generation.response_schema`。
- 影片fps：無紀錄；條件 C262。證據：`CAPSTONE/open_model_gates/reliability_audit_20261129/repository/experiments/qwen35_gate3_audit_20261129/evidence/F_32B/responses/00abb48f1029c8dc4a94/request_audit.json;timestamps=CAPSTONE/open_model_gates/reliability_audit_20261129/repository/experiments/qwen35_gate3_audit_20261129/evidence/F_32B/events.jsonl#source_request.fps`。
- 影片fps：2.0；條件 C148,C149,C150,C151,C152,C153,C154,C155,C156,C157,C158,C159,C160,C161,C162,C163,C164,C165,C166,C167,C168,C169,C170,C171,C172,C173,C174,C175,C176,C177,C178,C179,C180,C181,C182,…（完整對應見CSV）。證據：`CAPSTONE/capacity_audit/log_inventory.json#rows[0]#rows[].request.fps`。
- 解析度／像素上限：224；條件 C167,C168,C169,C170,C171,C172,C182,C183,C184,C185,C186,C187,C188,C196,C197,C198,C199,C200,C201,C202。證據：`CAPSTONE/capacity_audit/log_inventory.json#rows[10000]#rows[].metadata.height / runs[].run.provider_info.options.max_height`。
- 解析度／像素上限：256；條件 C167,C168,C169,C170,C171,C172,C182,C183,C184,C185,C186,C187,C188,C189,C190,C191,C192,C193,C194,C195,C196,C197,C198,C199,C200,C201,C202,C203,C204,C205,C206,C207,C208,C209。證據：`CAPSTONE/capacity_audit/log_inventory.json#rows[10005]#rows[].metadata.height / runs[].run.provider_info.options.max_height`。
- 解析度／像素上限：288；條件 C150,C151,C156,C157,C158,C159,C161,C162,C163,C164,C165,C167,C168,C169,C170,C171,C172,C175,C176,C177,C178,C179,C180,C181,C182,C183,C184,C185,C186,C187,C188,C189,C190,C191,C192,…（完整對應見CSV）。證據：`CAPSTONE/capacity_audit/log_inventory.json#rows[10018]#rows[].metadata.height / runs[].run.provider_info.options.max_height`。
- 解析度／像素上限：320；條件 C150,C151,C156,C157,C158,C159,C162,C163,C164,C165,C167,C168,C169,C170,C171,C172,C175,C176,C177,C178,C179,C180,C181,C182,C183,C184,C185,C186,C187,C188,C189,C190,C191,C192,C193,…（完整對應見CSV）。證據：`CAPSTONE/capacity_audit/log_inventory.json#rows[10003]#rows[].metadata.height / runs[].run.provider_info.options.max_height`。
- 解析度／像素上限：352；條件 C148,C149,C150,C151,C152,C153,C154,C155,C156,C157,C158,C159,C160,C161,C162,C163,C164,C165,C166,C167,C168,C169,C170,C171,C172,C173,C174,C175,C176,C177,C178,C179,C180,C181,C182,…（完整對應見CSV）。證據：`CAPSTONE/capacity_audit/log_inventory.json#rows[0]#rows[].metadata.height / runs[].run.provider_info.options.max_height`。
- 解析度／像素上限：{"height":480,"mm_processor_kwargs":null,"width":854}；條件 C262,C263,C264,C265。證據：`CAPSTONE/open_model_gates/reliability_audit_20261129/repository/experiments/qwen35_gate3_audit_20261129/evidence/F_32B/responses/00abb48f1029c8dc4a94/request_audit.json;timestamps=CAPSTONE/open_model_gates/reliability_audit_20261129/repository/experiments/qwen35_gate3_audit_20261129/evidence/F_32B/events.jsonl#media.height/width;mm_processor_kwargs`。
- 影片token預算：無紀錄；條件 C262,C263,C264,C265。證據：`CAPSTONE/open_model_gates/reliability_audit_20261129/repository/experiments/qwen35_gate3_audit_20261129/evidence/F_32B/responses/00abb48f1029c8dc4a94/request_audit.json;timestamps=CAPSTONE/open_model_gates/reliability_audit_20261129/repository/experiments/qwen35_gate3_audit_20261129/evidence/F_32B/events.jsonl#欄位不存在／無可用證據`。
- 影片token預算：145000；條件 C167,C168,C169,C170,C171,C172,C173,C174,C216,C217,C218,C219,C220,C221,C222,C223,C224,C225,C226,C227,C228,C229,C230,C231,C232,C233,C234,C235,C236,C237,C238,C239,C240,C241,C242,…（完整對應見CSV）。證據：`CAPSTONE/capacity_audit/log_inventory.json#rows[11294]#runs[].run.provider_info.options.video_token_budget`。
- 影片token預算：230000；條件 C148,C149,C150,C151,C152,C153,C154,C155,C156,C157,C158,C159,C160,C161,C162,C163,C164,C165,C166,C175,C176,C177,C178,C179,C180,C181,C182,C183,C184,C185,C186,C187,C188,C189,C190,…（完整對應見CSV）。證據：`CAPSTONE/capacity_audit/log_inventory.json#rows[0]#runs[].run.provider_info.options.video_token_budget`。
- 音訊：無紀錄；條件 C262,C263,C264,C265。證據：`CAPSTONE/open_model_gates/reliability_audit_20261129/repository/experiments/qwen35_gate3_audit_20261129/evidence/F_32B/responses/00abb48f1029c8dc4a94/request_audit.json;timestamps=CAPSTONE/open_model_gates/reliability_audit_20261129/repository/experiments/qwen35_gate3_audit_20261129/evidence/F_32B/events.jsonl#欄位不存在／無可用證據`。
- 音訊：false；條件 C148,C149,C150,C151,C152,C153,C154,C155,C156,C157,C158,C159,C160,C161,C162,C163,C164,C165,C166,C167,C168,C169,C170,C171,C172,C173,C174,C175,C176,C177,C178,C179,C180,C181,C182,…（完整對應見CSV）。證據：`CAPSTONE/capacity_audit/log_inventory.json#rows[0]#runs[].run.provider_info.input_mode`。
- 時間窗口：1259 種已記錄值（含缺值狀態）；完整值與逐值來源在 CSV `time_window`。例：無紀錄。來源：`CAPSTONE/capacity_audit/log_inventory.json#rows[0]#欄位不存在／無可用證據`。

權重／環境補充（保留適用範圍，不回填缺失的逐call值）：

{"defaults":"20261207 oracle request temperature=0；server.log預設temperature=0.7遭request覆寫，top_p=0.8未被request覆寫。","framework":"歷史run為vLLM（版本無紀錄）；20261207 oracle server.log明錄vLLM 0.33.0；不得把新版本回填到歷史run。","weights":{"source":"CAPSTONE/qwen_oracle_single/experiments/qwen_oracle_single_20261207/raw/32B_full/launch.json#argv; server.log#revision=None,quantization=None,dtype=torch.bfloat16","value":"/home/nyu-data/models/Qwen3-VL-32B-Instruct; runtime revision無紀錄；Hub來源無紀錄"}}


一致性：有已記錄差異；部分欄位無紀錄，無法確認完全一致。已記錄不同值的欄位：endpoint, inference_framework, max_output_tokens, json_mode, resolution_or_pixel_limit, video_token_budget。

收集日期（UTC；數量為證據筆數；完整邊界 call ID、來源與缺失數在 CSV）：

- **C148** `/home/nyu-data/cc4d_run/runs_nonv/ref_qwen_nonv_novideo_ctx7;video=False;k=1`：first=2026-11-17T07:08:02.133Z；last_start=2026-11-17T07:13:00.966Z；last_finish=2026-11-17T07:13:01.288Z；records=1528；缺開始時間=0。
- **C149** `/home/nyu-data/cc4d_run/runs_nonv/ref_qwen_nonv_novideo_single;video=False;k=1`：first=2026-11-17T07:03:39.470Z；last_start=2026-11-17T07:07:49.771Z；last_finish=2026-11-17T07:07:50.107Z；records=1528；缺開始時間=0。
- **C150** `/home/nyu-data/cc4d_run/runs_nonv/ref_qwen_nonv_video_ctx7;video=True;k=1`：first=2026-11-17T04:52:43.080Z；last_start=2026-11-17T07:03:25.801Z；last_finish=2026-11-17T07:03:27.660Z；records=1528；缺開始時間=0。
- **C151** `/home/nyu-data/cc4d_run/runs_nonv/ref_qwen_nonv_video_single;video=True;k=1`：first=2026-11-17T02:45:07.751Z；last_start=2026-11-17T04:52:29.631Z；last_finish=2026-11-17T04:52:31.344Z；records=1528；缺開始時間=0。
- **C152** `/home/nyu-data/cc4d_run/runs_nonv_smoke/smoke_novideo_ctx7;video=False;k=1`：first=2026-11-17T02:44:55.626Z；last_start=2026-11-17T02:44:56.483Z；last_finish=2026-11-17T02:44:56.869Z；records=6；缺開始時間=0。
- **C153** `/home/nyu-data/cc4d_run/runs_nonv_smoke/smoke_novideo_single;video=False;k=1`：first=2026-11-17T02:44:54.008Z；last_start=2026-11-17T02:44:54.750Z；last_finish=2026-11-17T02:44:55.067Z；records=6；缺開始時間=0。
- **C154** `/home/nyu-data/cc4d_run/runs_nonv_smoke/smoke_video_ctx7;video=True;k=1`：first=2026-11-17T02:44:46.502Z；last_start=2026-11-17T02:44:52.052Z；last_finish=2026-11-17T02:44:53.462Z；records=6；缺開始時間=0。
- **C155** `/home/nyu-data/cc4d_run/runs_nonv_smoke/smoke_video_single;video=True;k=1`：first=2026-11-17T02:44:07.862Z；last_start=2026-11-17T02:44:44.555Z；last_finish=2026-11-17T02:44:45.947Z；records=6；缺開始時間=0。
- **C156** `/home/nyu-data/cc4d_run/runs_qwen32/k32_fwd_k16;video=True;k=16`：first=2026-11-10T11:03:22.930Z；last_start=2026-11-10T12:55:56.866Z；last_finish=2026-11-10T12:55:59.560Z；records=240；缺開始時間=0。
- **C157** `/home/nyu-data/cc4d_run/runs_qwen32/k32_fwd_k32;video=True;k=32`：first=2026-11-10T07:21:07.198Z；last_start=2026-11-10T09:11:05.350Z；last_finish=2026-11-10T09:12:12.804Z；records=129；缺開始時間=0。
- **C158** `/home/nyu-data/cc4d_run/runs_qwen32/k32_fwd_k8;video=True;k=8`：first=2026-11-10T14:48:44.807Z；last_start=2026-11-10T16:45:08.115Z；last_finish=2026-11-10T16:45:10.773Z；records=452；缺開始時間=0。
- **C159** `/home/nyu-data/cc4d_run/runs_qwen32/k32_fwd_kall;video=True;k=all`：first=2026-11-10T03:37:21.097Z；last_start=2026-11-10T05:26:09.377Z；last_finish=2026-11-10T05:29:15.164Z；records=64；缺開始時間=0。
- **C160** `/home/nyu-data/cc4d_run/runs_qwen32/k32_gate;video=True;k=39`：first=2026-11-10T03:24:38.048Z；last_start=2026-11-10T03:24:38.048Z；last_finish=2026-11-10T03:27:38.996Z；records=1；缺開始時間=0。
- **C161** `/home/nyu-data/cc4d_run/runs_qwen32/k32_gate;video=True;k=79`：first=2026-11-10T03:24:38.048Z；last_start=2026-11-10T03:27:39.016Z；last_finish=2026-11-10T03:30:04.593Z；records=2；缺開始時間=0。
- **C162** `/home/nyu-data/cc4d_run/runs_qwen32/k32_rev_k16;video=True;k=16`：first=2026-11-10T12:56:02.667Z；last_start=2026-11-10T14:48:38.106Z；last_finish=2026-11-10T14:48:40.558Z；records=241；缺開始時間=0。
- **C163** `/home/nyu-data/cc4d_run/runs_qwen32/k32_rev_k32;video=True;k=32`：first=2026-11-10T09:12:14.501Z；last_start=2026-11-10T11:02:13.377Z；last_finish=2026-11-10T11:03:20.403Z；records=129；缺開始時間=0。
- **C164** `/home/nyu-data/cc4d_run/runs_qwen32/k32_rev_k8;video=True;k=8`：first=2026-11-10T16:45:14.887Z；last_start=2026-11-10T18:41:27.348Z；last_finish=2026-11-10T18:41:29.831Z；records=452；缺開始時間=0。
- **C165** `/home/nyu-data/cc4d_run/runs_qwen32/k32_rev_kall;video=True;k=all`：first=2026-11-10T05:29:16.415Z；last_start=2026-11-10T07:17:59.574Z；last_finish=2026-11-10T07:21:05.540Z；records=64；缺開始時間=0。
- **C166** `/home/nyu-data/cc4d_run/runs_qwen32/oracle_pad5_k2;video=True;k=2`：first=2026-11-20T15:02:55.119Z；last_start=2026-11-20T16:00:13.809Z；last_finish=2026-11-20T16:00:16.735Z；records=951；缺開始時間=0。
- **C167** `/home/nyu-data/cc4d_run/runs_qwen32/q32_base_k4;video=True;k=4`：first=2026-11-04T09:07:41.668Z；last_start=2026-11-04T11:27:37.221Z；last_finish=2026-11-04T11:27:41.547Z；records=1408；缺開始時間=0。
- **C168** `/home/nyu-data/cc4d_run/runs_qwen32/q32_base_k8;video=True;k=8`：first=2026-11-04T06:34:48.789Z；last_start=2026-11-04T09:07:26.116Z；last_finish=2026-11-04T09:07:31.589Z；records=1240；缺開始時間=0。
- **C169** `/home/nyu-data/cc4d_run/runs_qwen32/q32_base_rev_k4;video=True;k=4`：first=2026-11-04T13:34:43.566Z；last_start=2026-11-04T15:54:25.673Z；last_finish=2026-11-04T15:54:29.243Z；records=1408；缺開始時間=0。
- **C170** `/home/nyu-data/cc4d_run/runs_qwen32/q32_base_rev_k8;video=True;k=8`：first=2026-11-04T11:27:48.177Z；last_start=2026-11-04T13:34:27.050Z；last_finish=2026-11-04T13:34:32.496Z；records=704；缺開始時間=0。
- **C171** `/home/nyu-data/cc4d_run/runs_qwen32/q32_h4_k4;video=True;k=4`：first=2026-11-04T17:30:39.415Z；last_start=2026-11-04T18:56:55.567Z；last_finish=2026-11-04T18:58:26.286Z；records=860；缺開始時間=0。
- **C172** `/home/nyu-data/cc4d_run/runs_qwen32/q32_h8_k8;video=True;k=8`：first=2026-11-04T15:54:34.936Z；last_start=2026-11-04T17:30:25.960Z；last_finish=2026-11-04T17:30:31.383Z；records=517；缺開始時間=0。
- **C173** `/home/nyu-data/cc4d_run/runs_qwen32/q32_pilot_base_k1;video=True;k=1`：first=2026-11-04T06:32:32.004Z；last_start=2026-11-04T06:33:42.916Z；last_finish=2026-11-04T06:33:44.478Z；records=88；缺開始時間=0。
- **C174** `/home/nyu-data/cc4d_run/runs_qwen32/q32_pilot_base_k8;video=True;k=8`：first=2026-11-04T06:31:19.179Z；last_start=2026-11-04T06:32:26.321Z；last_finish=2026-11-04T06:32:30.888Z；records=11；缺開始時間=0。
- **C175** `/home/nyu-data/cc4d_run/runs_qwen32/q32l_base_k1;video=True;k=1`：first=2026-11-07T20:26:05.448Z；last_start=2026-11-07T23:04:30.223Z；last_finish=2026-11-07T23:04:32.841Z；records=3608；缺開始時間=0。
- **C176** `/home/nyu-data/cc4d_run/runs_qwen32/q32l_base_k4;video=True;k=4`：first=2026-11-05T20:39:27.385Z；last_start=2026-11-05T22:27:24.636Z；last_finish=2026-11-05T22:27:28.714Z；records=902；缺開始時間=0。
- **C177** `/home/nyu-data/cc4d_run/runs_qwen32/q32l_base_k8;video=True;k=8`：first=2026-11-05T19:00:46.664Z；last_start=2026-11-05T20:39:14.938Z；last_finish=2026-11-05T20:39:19.993Z；records=451；缺開始時間=0。
- **C178** `/home/nyu-data/cc4d_run/runs_qwen32/q32l_base_rev_k4;video=True;k=4`：first=2026-11-06T00:05:52.582Z；last_start=2026-11-06T01:53:58.454Z；last_finish=2026-11-06T01:54:02.530Z；records=903；缺開始時間=0。
- **C179** `/home/nyu-data/cc4d_run/runs_qwen32/q32l_base_rev_k8;video=True;k=8`：first=2026-11-05T22:27:33.052Z；last_start=2026-11-06T00:05:40.818Z；last_finish=2026-11-06T00:05:45.687Z；records=452；缺開始時間=0。
- **C180** `/home/nyu-data/cc4d_run/runs_qwen32/q32l_e4_k8;video=True;k=8`：first=2026-11-06T07:15:51.753Z；last_start=2026-11-06T09:19:04.040Z；last_finish=2026-11-06T09:19:10.196Z；records=902；缺開始時間=0。
- **C181** `/home/nyu-data/cc4d_run/runs_qwen32/q32l_e4_rev_k8;video=True;k=8`：first=2026-11-06T09:19:17.929Z；last_start=2026-11-06T11:21:57.160Z；last_finish=2026-11-06T11:22:02.877Z；records=902；缺開始時間=0。
- **C182** `/home/nyu-data/cc4d_run/runs_qwen32/q32l_e5_dur_base_k16;video=True;k=16`：first=2026-11-06T14:00:25.246Z；last_start=2026-11-06T15:41:45.565Z；last_finish=2026-11-06T15:41:53.327Z；records=126；缺開始時間=0。
- **C183** `/home/nyu-data/cc4d_run/runs_qwen32/q32l_e5_dur_base_k1;video=True;k=1`：first=2026-11-07T17:59:33.346Z；last_start=2026-11-07T20:25:36.684Z；last_finish=2026-11-07T20:25:39.691Z；records=2017；缺開始時間=0。
- **C184** `/home/nyu-data/cc4d_run/runs_qwen32/q32l_e5_dur_base_k4;video=True;k=4`：first=2026-11-07T06:18:33.574Z；last_start=2026-11-07T08:11:41.983Z；last_finish=2026-11-07T08:11:46.693Z；records=504；缺開始時間=0。
- **C185** `/home/nyu-data/cc4d_run/runs_qwen32/q32l_e5_dur_base_k8;video=True;k=8`：first=2026-11-06T21:55:03.127Z；last_start=2026-11-06T23:42:20.391Z；last_finish=2026-11-06T23:42:26.383Z；records=252；缺開始時間=0。
- **C186** `/home/nyu-data/cc4d_run/runs_qwen32/q32l_e5_dur_base_rev_k16;video=True;k=16`：first=2026-11-06T15:41:54.911Z；last_start=2026-11-06T17:23:11.533Z；last_finish=2026-11-06T17:23:19.391Z；records=126；缺開始時間=0。
- **C187** `/home/nyu-data/cc4d_run/runs_qwen32/q32l_e5_dur_base_rev_k4;video=True;k=4`：first=2026-11-07T08:11:50.983Z；last_start=2026-11-07T10:04:43.842Z；last_finish=2026-11-07T10:04:48.175Z；records=505；缺開始時間=0。
- **C188** `/home/nyu-data/cc4d_run/runs_qwen32/q32l_e5_dur_base_rev_k8;video=True;k=8`：first=2026-11-06T23:42:28.879Z；last_start=2026-11-07T01:29:55.249Z；last_finish=2026-11-07T01:30:01.685Z；records=252；缺開始時間=0。
- **C189** `/home/nyu-data/cc4d_run/runs_qwen32/q32l_e5_dur_h16_k16;video=True;k=16`：first=2026-11-06T20:23:40.515Z；last_start=2026-11-06T20:52:48.529Z；last_finish=2026-11-06T20:52:55.538Z；records=36；缺開始時間=0。
- **C190** `/home/nyu-data/cc4d_run/runs_qwen32/q32l_e5_dur_h16_rev_k16;video=True;k=16`：first=2026-11-06T20:52:56.372Z；last_start=2026-11-06T21:22:02.738Z；last_finish=2026-11-06T21:22:09.715Z；records=36；缺開始時間=0。
- **C191** `/home/nyu-data/cc4d_run/runs_qwen32/q32l_e5_dur_h4_k4;video=True;k=4`：first=2026-11-07T13:25:18.211Z；last_start=2026-11-07T13:57:47.809Z；last_finish=2026-11-07T13:57:51.595Z；records=144；缺開始時間=0。
- **C192** `/home/nyu-data/cc4d_run/runs_qwen32/q32l_e5_dur_h4_rev_k4;video=True;k=4`：first=2026-11-07T13:57:53.127Z；last_start=2026-11-07T14:30:13.408Z；last_finish=2026-11-07T14:30:17.234Z；records=144；缺開始時間=0。
- **C193** `/home/nyu-data/cc4d_run/runs_qwen32/q32l_e5_dur_h8_k8;video=True;k=8`：first=2026-11-07T04:41:39.957Z；last_start=2026-11-07T05:12:31.362Z；last_finish=2026-11-07T05:12:36.879Z；records=72；缺開始時間=0。
- **C194** `/home/nyu-data/cc4d_run/runs_qwen32/q32l_e5_dur_h8_rev_k8;video=True;k=8`：first=2026-11-07T05:12:37.968Z；last_start=2026-11-07T05:43:31.412Z；last_finish=2026-11-07T05:43:37.026Z；records=72；缺開始時間=0。
- **C195** `/home/nyu-data/cc4d_run/runs_qwen32/q32l_e5_dur_not_done_k1;video=True;k=1`：first=2026-11-07T15:06:44.734Z；last_start=2026-11-07T15:35:00.595Z；last_finish=2026-11-07T15:35:02.403Z；records=57；缺開始時間=0。
- **C196** `/home/nyu-data/cc4d_run/runs_qwen32/q32l_e5_loc_base_k16;video=True;k=16`：first=2026-11-06T17:23:20.934Z；last_start=2026-11-06T18:53:22.772Z；last_finish=2026-11-06T18:53:31.204Z；records=111；缺開始時間=0。
- **C197** `/home/nyu-data/cc4d_run/runs_qwen32/q32l_e5_loc_base_k1;video=True;k=1`：first=2026-11-07T15:50:58.722Z；last_start=2026-11-07T17:59:16.577Z；last_finish=2026-11-07T17:59:18.945Z；records=1776；缺開始時間=0。
- **C198** `/home/nyu-data/cc4d_run/runs_qwen32/q32l_e5_loc_base_k4;video=True;k=4`：first=2026-11-07T10:04:52.012Z；last_start=2026-11-07T11:45:06.809Z；last_finish=2026-11-07T11:45:11.473Z；records=444；缺開始時間=0。
- **C199** `/home/nyu-data/cc4d_run/runs_qwen32/q32l_e5_loc_base_k8;video=True;k=8`：first=2026-11-07T01:30:04.152Z；last_start=2026-11-07T03:05:42.234Z；last_finish=2026-11-07T03:05:49.473Z；records=222；缺開始時間=0。
- **C200** `/home/nyu-data/cc4d_run/runs_qwen32/q32l_e5_loc_base_rev_k16;video=True;k=16`：first=2026-11-06T18:53:32.855Z；last_start=2026-11-06T20:23:31.193Z；last_finish=2026-11-06T20:23:39.576Z；records=111；缺開始時間=0。
- **C201** `/home/nyu-data/cc4d_run/runs_qwen32/q32l_e5_loc_base_rev_k4;video=True;k=4`：first=2026-11-07T11:45:15.417Z；last_start=2026-11-07T13:25:11.618Z；last_finish=2026-11-07T13:25:16.355Z；records=444；缺開始時間=0。
- **C202** `/home/nyu-data/cc4d_run/runs_qwen32/q32l_e5_loc_base_rev_k8;video=True;k=8`：first=2026-11-07T03:05:51.668Z；last_start=2026-11-07T04:41:31.668Z；last_finish=2026-11-07T04:41:38.646Z；records=222；缺開始時間=0。
- **C203** `/home/nyu-data/cc4d_run/runs_qwen32/q32l_e5_loc_h16_k16;video=True;k=16`：first=2026-11-06T21:22:10.406Z；last_start=2026-11-06T21:38:26.886Z；last_finish=2026-11-06T21:38:35.334Z；records=21；缺開始時間=0。
- **C204** `/home/nyu-data/cc4d_run/runs_qwen32/q32l_e5_loc_h16_rev_k16;video=True;k=16`：first=2026-11-06T21:38:36.001Z；last_start=2026-11-06T21:54:52.690Z；last_finish=2026-11-06T21:55:00.936Z；records=21；缺開始時間=0。
- **C205** `/home/nyu-data/cc4d_run/runs_qwen32/q32l_e5_loc_h4_k4;video=True;k=4`：first=2026-11-07T14:30:18.415Z；last_start=2026-11-07T14:48:28.387Z；last_finish=2026-11-07T14:48:32.513Z；records=84；缺開始時間=0。
- **C206** `/home/nyu-data/cc4d_run/runs_qwen32/q32l_e5_loc_h4_rev_k4;video=True;k=4`：first=2026-11-07T14:48:33.714Z；last_start=2026-11-07T15:06:39.642Z；last_finish=2026-11-07T15:06:43.778Z；records=84；缺開始時間=0。
- **C207** `/home/nyu-data/cc4d_run/runs_qwen32/q32l_e5_loc_h8_k8;video=True;k=8`：first=2026-11-07T05:43:37.913Z；last_start=2026-11-07T06:00:55.162Z；last_finish=2026-11-07T06:01:01.731Z；records=43；缺開始時間=0。
- **C208** `/home/nyu-data/cc4d_run/runs_qwen32/q32l_e5_loc_h8_rev_k8;video=True;k=8`：first=2026-11-07T06:01:02.557Z；last_start=2026-11-07T06:18:22.675Z；last_finish=2026-11-07T06:18:29.348Z；records=43；缺開始時間=0。
- **C209** `/home/nyu-data/cc4d_run/runs_qwen32/q32l_e5_loc_not_done_k1;video=True;k=1`：first=2026-11-07T15:35:03.182Z；last_start=2026-11-07T15:50:44.166Z；last_finish=2026-11-07T15:50:46.935Z；records=33；缺開始時間=0。
- **C210** `/home/nyu-data/cc4d_run/runs_qwen32/q32l_eight_step_k1;video=True;k=1`：first=2026-11-06T12:39:00.861Z；last_start=2026-11-06T14:00:21.061Z；last_finish=2026-11-06T14:00:23.656Z；records=164；缺開始時間=0。
- **C211** `/home/nyu-data/cc4d_run/runs_qwen32/q32l_h4_k4;video=True;k=4`：first=2026-11-06T03:10:39.187Z；last_start=2026-11-06T04:34:58.525Z；last_finish=2026-11-06T04:35:02.509Z；records=704；缺開始時間=0。
- **C212** `/home/nyu-data/cc4d_run/runs_qwen32/q32l_h4_rev_k4;video=True;k=4`：first=2026-11-06T05:51:33.034Z；last_start=2026-11-06T07:15:39.798Z；last_finish=2026-11-06T07:15:43.805Z；records=704；缺開始時間=0。
- **C213** `/home/nyu-data/cc4d_run/runs_qwen32/q32l_h8_k8;video=True;k=8`：first=2026-11-06T01:54:06.037Z；last_start=2026-11-06T03:10:28.754Z；last_finish=2026-11-06T03:10:33.562Z；records=352；缺開始時間=0。
- **C214** `/home/nyu-data/cc4d_run/runs_qwen32/q32l_h8_rev_k8;video=True;k=8`：first=2026-11-06T04:35:06.026Z；last_start=2026-11-06T05:51:22.200Z；last_finish=2026-11-06T05:51:27.321Z；records=352；缺開始時間=0。
- **C215** `/home/nyu-data/cc4d_run/runs_qwen32/q32l_not_done_k1;video=True;k=1`：first=2026-11-06T11:22:09.015Z；last_start=2026-11-06T12:38:56.376Z；last_finish=2026-11-06T12:38:58.775Z；records=748；缺開始時間=0。
- **C216** `/home/nyu-data/cc4d_run/runs_qwen32/q32s_base_k1;video=True;k=1`：first=2026-11-05T00:08:23.649Z；last_start=2026-11-05T01:10:41.721Z；last_finish=2026-11-05T01:10:43.357Z；records=2024；缺開始時間=0。
- **C217** `/home/nyu-data/cc4d_run/runs_qwen32/q32s_e4_k8;video=True;k=8`：first=2026-11-04T20:30:25.421Z；last_start=2026-11-04T21:25:22.482Z；last_finish=2026-11-04T21:25:29.340Z；records=506；缺開始時間=0。
- **C218** `/home/nyu-data/cc4d_run/runs_qwen32/q32s_e4_rev_k8;video=True;k=8`：first=2026-11-04T21:25:34.029Z；last_start=2026-11-04T22:20:22.652Z；last_finish=2026-11-04T22:20:28.014Z；records=506；缺開始時間=0。
- **C219** `/home/nyu-data/cc4d_run/runs_qwen32/q32s_e5_dur_base_k16;video=True;k=16`：first=2026-11-04T23:18:52.267Z；last_start=2026-11-04T23:20:49.081Z；last_finish=2026-11-04T23:20:57.593Z；records=6；缺開始時間=0。
- **C220** `/home/nyu-data/cc4d_run/runs_qwen32/q32s_e5_dur_base_k1;video=True;k=1`：first=2026-11-05T00:05:24.143Z；last_start=2026-11-05T00:08:07.947Z；last_finish=2026-11-05T00:08:09.755Z；records=96；缺開始時間=0。
- **C221** `/home/nyu-data/cc4d_run/runs_qwen32/q32s_e5_dur_base_k4;video=True;k=4`：first=2026-11-04T23:45:08.723Z；last_start=2026-11-04T23:47:14.857Z；last_finish=2026-11-04T23:47:18.583Z；records=24；缺開始時間=0。
- **C222** `/home/nyu-data/cc4d_run/runs_qwen32/q32s_e5_dur_base_k8;video=True;k=8`：first=2026-11-04T23:31:59.146Z；last_start=2026-11-04T23:33:55.665Z；last_finish=2026-11-04T23:34:01.737Z；records=12；缺開始時間=0。
- **C223** `/home/nyu-data/cc4d_run/runs_qwen32/q32s_e5_dur_base_rev_k16;video=True;k=16`：first=2026-11-04T23:20:58.116Z；last_start=2026-11-04T23:21:50.422Z；last_finish=2026-11-04T23:21:58.484Z；records=6；缺開始時間=0。
- **C224** `/home/nyu-data/cc4d_run/runs_qwen32/q32s_e5_dur_base_rev_k4;video=True;k=4`：first=2026-11-04T23:47:19.210Z；last_start=2026-11-04T23:48:23.626Z；last_finish=2026-11-04T23:48:27.384Z；records=24；缺開始時間=0。
- **C225** `/home/nyu-data/cc4d_run/runs_qwen32/q32s_e5_dur_base_rev_k8;video=True;k=8`：first=2026-11-04T23:34:02.286Z；last_start=2026-11-04T23:34:56.956Z；last_finish=2026-11-04T23:35:02.985Z；records=12；缺開始時間=0。
- **C226** `/home/nyu-data/cc4d_run/runs_qwen32/q32s_e5_loc_base_k16;video=True;k=16`：first=2026-11-04T23:21:59.039Z；last_start=2026-11-04T23:26:23.750Z；last_finish=2026-11-04T23:26:34.139Z；records=9；缺開始時間=0。
- **C227** `/home/nyu-data/cc4d_run/runs_qwen32/q32s_e5_loc_base_k1;video=True;k=1`：first=2026-11-04T23:59:20.026Z；last_start=2026-11-05T00:05:20.440Z；last_finish=2026-11-05T00:05:22.936Z；records=144；缺開始時間=0。
- **C228** `/home/nyu-data/cc4d_run/runs_qwen32/q32s_e5_loc_base_k4;video=True;k=4`：first=2026-11-04T23:48:28.089Z；last_start=2026-11-04T23:53:12.875Z；last_finish=2026-11-04T23:53:17.773Z；records=36；缺開始時間=0。
- **C229** `/home/nyu-data/cc4d_run/runs_qwen32/q32s_e5_loc_base_k8;video=True;k=8`：first=2026-11-04T23:35:03.580Z；last_start=2026-11-04T23:39:31.598Z；last_finish=2026-11-04T23:39:39.749Z；records=18；缺開始時間=0。
- **C230** `/home/nyu-data/cc4d_run/runs_qwen32/q32s_e5_loc_base_rev_k16;video=True;k=16`：first=2026-11-04T23:26:34.687Z；last_start=2026-11-04T23:30:56.517Z；last_finish=2026-11-04T23:31:06.996Z；records=9；缺開始時間=0。
- **C231** `/home/nyu-data/cc4d_run/runs_qwen32/q32s_e5_loc_base_rev_k4;video=True;k=4`：first=2026-11-04T23:53:18.511Z；last_start=2026-11-04T23:58:03.243Z；last_finish=2026-11-04T23:58:08.156Z；records=36；缺開始時間=0。
- **C232** `/home/nyu-data/cc4d_run/runs_qwen32/q32s_e5_loc_base_rev_k8;video=True;k=8`：first=2026-11-04T23:39:40.345Z；last_start=2026-11-04T23:44:08.806Z；last_finish=2026-11-04T23:44:16.955Z；records=18；缺開始時間=0。
- **C233** `/home/nyu-data/cc4d_run/runs_qwen32/q32s_e5_loc_h16_k16;video=True;k=16`：first=2026-11-04T23:31:07.497Z；last_start=2026-11-04T23:31:23.816Z；last_finish=2026-11-04T23:31:34.307Z；records=3；缺開始時間=0。
- **C234** `/home/nyu-data/cc4d_run/runs_qwen32/q32s_e5_loc_h16_rev_k16;video=True;k=16`：first=2026-11-04T23:31:34.779Z；last_start=2026-11-04T23:31:48.651Z；last_finish=2026-11-04T23:31:58.589Z；records=3；缺開始時間=0。
- **C235** `/home/nyu-data/cc4d_run/runs_qwen32/q32s_e5_loc_h4_k4;video=True;k=4`：first=2026-11-04T23:58:08.703Z；last_start=2026-11-04T23:58:35.206Z；last_finish=2026-11-04T23:58:40.028Z；records=12；缺開始時間=0。
- **C236** `/home/nyu-data/cc4d_run/runs_qwen32/q32s_e5_loc_h4_rev_k4;video=True;k=4`：first=2026-11-04T23:58:40.547Z；last_start=2026-11-04T23:59:06.034Z；last_finish=2026-11-04T23:59:10.477Z；records=12；缺開始時間=0。
- **C237** `/home/nyu-data/cc4d_run/runs_qwen32/q32s_e5_loc_h8_k8;video=True;k=8`：first=2026-11-04T23:44:17.475Z；last_start=2026-11-04T23:44:35.431Z；last_finish=2026-11-04T23:44:43.458Z；records=6；缺開始時間=0。
- **C238** `/home/nyu-data/cc4d_run/runs_qwen32/q32s_e5_loc_h8_rev_k8;video=True;k=8`：first=2026-11-04T23:44:43.972Z；last_start=2026-11-04T23:45:00.472Z；last_finish=2026-11-04T23:45:08.096Z；records=6；缺開始時間=0。
- **C239** `/home/nyu-data/cc4d_run/runs_qwen32/q32s_e5_loc_not_done_k1;video=True;k=1`：first=2026-11-04T23:59:10.944Z；last_start=2026-11-04T23:59:16.806Z；last_finish=2026-11-04T23:59:18.667Z；records=3；缺開始時間=0。
- **C240** `/home/nyu-data/cc4d_run/runs_qwen32/q32s_eight_step_k1;video=True;k=1`：first=2026-11-04T22:48:27.231Z；last_start=2026-11-04T23:18:49.479Z；last_finish=2026-11-04T23:18:51.651Z；records=92；缺開始時間=0。
- **C241** `/home/nyu-data/cc4d_run/runs_qwen32/q32s_h4_k4;video=True;k=4`：first=2026-11-04T18:58:43.630Z；last_start=2026-11-04T19:30:06.133Z；last_finish=2026-11-04T19:30:10.512Z；records=330；缺開始時間=0。
- **C242** `/home/nyu-data/cc4d_run/runs_qwen32/q32s_h4_rev_k4;video=True;k=4`：first=2026-11-04T19:58:52.784Z；last_start=2026-11-04T20:30:16.094Z；last_finish=2026-11-04T20:30:20.335Z；records=330；缺開始時間=0。
- **C243** `/home/nyu-data/cc4d_run/runs_qwen32/q32s_h8_rev_k8;video=True;k=8`：first=2026-11-04T19:30:12.620Z；last_start=2026-11-04T19:58:44.267Z；last_finish=2026-11-04T19:58:49.893Z；records=165；缺開始時間=0。
- **C244** `/home/nyu-data/cc4d_run/runs_qwen32/q32s_not_done_k1;video=True;k=1`：first=2026-11-04T22:20:31.937Z；last_start=2026-11-04T22:48:24.184Z；last_finish=2026-11-04T22:48:25.806Z；records=440；缺開始時間=0。
- **C245** `/home/nyu-data/cc4d_run/runs_qwen32_novideo/k32nv_fwd_k16;video=False;k=16`：first=2026-11-11T03:15:50.923Z；last_start=2026-11-11T03:22:01.420Z；last_finish=2026-11-11T03:22:02.528Z；records=240；缺開始時間=0。
- **C246** `/home/nyu-data/cc4d_run/runs_qwen32_novideo/k32nv_fwd_k32;video=False;k=32`：first=2026-11-11T03:03:25.879Z；last_start=2026-11-11T03:09:28.046Z；last_finish=2026-11-11T03:09:33.431Z；records=129；缺開始時間=0。
- **C247** `/home/nyu-data/cc4d_run/runs_qwen32_novideo/k32nv_fwd_k8;video=False;k=8`：first=2026-11-11T03:28:26.394Z；last_start=2026-11-11T03:34:50.229Z；last_finish=2026-11-11T03:34:51.260Z；records=452；缺開始時間=0。
- **C248** `/home/nyu-data/cc4d_run/runs_qwen32_novideo/k32nv_fwd_kall;video=False;k=all`：first=2026-11-11T02:51:10.571Z；last_start=2026-11-11T02:57:09.941Z；last_finish=2026-11-11T02:57:17.219Z；records=64；缺開始時間=0。
- **C249** `/home/nyu-data/cc4d_run/runs_qwen32_novideo/k32nv_rev_k16;video=False;k=16`：first=2026-11-11T03:22:04.880Z；last_start=2026-11-11T03:28:21.507Z；last_finish=2026-11-11T03:28:22.790Z；records=240；缺開始時間=0。
- **C250** `/home/nyu-data/cc4d_run/runs_qwen32_novideo/k32nv_rev_k32;video=False;k=32`：first=2026-11-11T03:09:34.940Z；last_start=2026-11-11T03:15:42.875Z；last_finish=2026-11-11T03:15:48.568Z；records=129；缺開始時間=0。
- **C251** `/home/nyu-data/cc4d_run/runs_qwen32_novideo/k32nv_rev_k8;video=False;k=8`：first=2026-11-11T03:34:55.065Z；last_start=2026-11-11T03:41:22.882Z；last_finish=2026-11-11T03:41:24.053Z；records=452；缺開始時間=0。
- **C252** `/home/nyu-data/cc4d_run/runs_qwen32_novideo/k32nv_rev_kall;video=False;k=all`：first=2026-11-11T02:57:18.279Z；last_start=2026-11-11T03:03:16.911Z；last_finish=2026-11-11T03:03:24.086Z；records=64；缺開始時間=0。
- **C253** `/home/nyu-data/cc4d_run/runs_qwen32_novideo/nv_pilot_fwd_k8;video=False;k=8`：first=2026-11-11T02:45:23.847Z；last_start=2026-11-11T02:45:51.643Z；last_finish=2026-11-11T02:45:53.292Z；records=33；缺開始時間=0。
- **C254** `/home/nyu-data/cc4d_run/runs_ref/ref_qwen_novideo_ctx7;video=False;k=1`：first=2026-11-13T06:39:04.909Z；last_start=2026-11-13T06:44:12.872Z；last_finish=2026-11-13T06:44:13.195Z；records=1528；缺開始時間=0。
- **C255** `/home/nyu-data/cc4d_run/runs_ref/ref_qwen_novideo_single;video=False;k=1`：first=2026-11-13T06:34:30.266Z；last_start=2026-11-13T06:38:52.954Z；last_finish=2026-11-13T06:38:53.290Z；records=1528；缺開始時間=0。
- **C256** `/home/nyu-data/cc4d_run/runs_ref/ref_qwen_video_ctx7;video=True;k=1`：first=2026-11-13T04:23:15.562Z；last_start=2026-11-13T06:34:16.975Z；last_finish=2026-11-13T06:34:18.738Z；records=1528；缺開始時間=0。
- **C257** `/home/nyu-data/cc4d_run/runs_ref/ref_qwen_video_single;video=True;k=1`：first=2026-11-13T02:15:19.536Z；last_start=2026-11-13T04:23:00.220Z；last_finish=2026-11-13T04:23:02.070Z；records=1530；缺開始時間=0。
- **C258** `/home/nyu-data/cc4d_run/runs_ref_smoke/smoke_novideo_ctx7;video=False;k=1`：first=2026-11-13T02:14:55.076Z；last_start=2026-11-13T02:14:55.982Z；last_finish=2026-11-13T02:14:56.393Z；records=6；缺開始時間=0。
- **C259** `/home/nyu-data/cc4d_run/runs_ref_smoke/smoke_novideo_single;video=False;k=1`：first=2026-11-13T02:14:53.414Z；last_start=2026-11-13T02:14:54.194Z；last_finish=2026-11-13T02:14:54.532Z；records=6；缺開始時間=0。
- **C260** `/home/nyu-data/cc4d_run/runs_ref_smoke/smoke_video_ctx7;video=True;k=1`：first=2026-11-13T02:14:45.857Z；last_start=2026-11-13T02:14:51.407Z；last_finish=2026-11-13T02:14:52.864Z；records=6；缺開始時間=0。
- **C261** `/home/nyu-data/cc4d_run/runs_ref_smoke/smoke_video_single;video=True;k=1`：first=2026-11-13T02:14:07.361Z；last_start=2026-11-13T02:14:43.956Z；last_finish=2026-11-13T02:14:45.313Z；records=6；缺開始時間=0。
- **C262** `qwen35_gate3_audit_20261129/F_32B/responses;video=True;k=2`：first=2026-11-30T03:59:13Z；last_start=2026-11-30T04:11:07Z；last_finish=2026-11-30T04:11:11Z；records=100；缺開始時間=0。
- **C263** `qwen_oracle_retry_20261207/.;video=True;k=2`：first=2026-12-07T22:42:22Z；last_start=2026-12-07T22:42:22Z；last_finish=2026-12-07T22:42:48Z；records=1；缺開始時間=0。
- **C264** `qwen_oracle_single_20261207/32B_full/responses;video=True;k=2`：first=2026-12-07T21:49:58Z；last_start=2026-12-07T21:56:35Z；last_finish=2026-12-07T21:57:02Z；records=84；缺開始時間=0。
- **C265** `qwen_oracle_single_20261207/32B_pilot/responses;video=True;k=2`：first=2026-12-07T21:34:44Z；last_start=2026-12-07T21:35:28Z；last_finish=2026-12-07T21:35:37Z；records=10；缺開始時間=0。

### Qwen3-VL-8B × HD-EPIC

- 完整模型ID／served alias：/home/nyu-data/models/Qwen3-VL-8B-Instruct；條件 C288,C289,C290,C291,C292,C293,C294,C295,C296,C297,C298,C299,C300,C301,C302,C303,C304。證據：`CAPSTONE/capacity_audit/hd_inventory.json#[0](/home/nyu-data/Capstone-14/outputs/qwen_capacity_20261103/calls/hdepic-dense-076__batch-1.json)#record.model / record.config.model`。
- API回應版本字串：無紀錄；條件 C288,C289,C290,C291,C292,C293,C294,C295,C296,C297,C298,C299,C300,C301,C302,C303,C304。證據：`CAPSTONE/capacity_audit/hd_inventory.json#[0](/home/nyu-data/Capstone-14/outputs/qwen_capacity_20261103/calls/hdepic-dense-076__batch-1.json)#欄位不存在／無可用證據`。
- Endpoint／server綁定：無紀錄；條件 C288,C289,C290,C291,C292,C293,C294,C295,C296,C297,C298,C299,C300,C301,C302,C303,C304。證據：`CAPSTONE/capacity_audit/hd_inventory.json#[0](/home/nyu-data/Capstone-14/outputs/qwen_capacity_20261103/calls/hdepic-dense-076__batch-1.json)#欄位不存在／無可用證據`。
- Region：無紀錄；條件 C288,C289,C290,C291,C292,C293,C294,C295,C296,C297,C298,C299,C300,C301,C302,C303,C304。證據：`CAPSTONE/capacity_audit/hd_inventory.json#[0](/home/nyu-data/Capstone-14/outputs/qwen_capacity_20261103/calls/hdepic-dense-076__batch-1.json)#欄位不存在／無可用證據`。
- 權重來源／本機路徑：/home/nyu-data/models/Qwen3-VL-8B-Instruct；條件 C288,C289,C290,C291,C292,C293,C294,C295,C296,C297,C298,C299,C300,C301,C302,C303,C304。證據：`CAPSTONE/capacity_audit/hd_inventory.json#[0](/home/nyu-data/Capstone-14/outputs/qwen_capacity_20261103/calls/hdepic-dense-076__batch-1.json)#record.model / record.config.model（本機權重路徑）`。
- 權重revision：0c351dd01ed87e9c1b53cbc748cba10e6187ff3b；條件 C293,C294,C295,C296,C297,C298,C299,C300,C301,C302,C303,C304。證據：`CAPSTONE/capacity_audit/hd_inventory.json#[0](/home/nyu-data/Capstone-14/outputs/qwen_capacity_20261103/calls/hdepic-dense-076__batch-1.json)#record.model_revision`。
- 權重revision：無紀錄；條件 C288,C289,C290,C291,C292。證據：`CAPSTONE/hd_epic_video_gain_followups/results/hd_epic_video_gain_followups_20261207/inputs/vm2/qwen_novideo_hdepic_20261201/out_8b/calls.jsonl.gz:L1#欄位不存在／無可用證據`。
- 量化：無紀錄；條件 C288,C289,C290,C291,C292,C293,C294,C295,C296,C297,C298,C299,C300,C301,C302,C303,C304。證據：`CAPSTONE/capacity_audit/hd_inventory.json#[0](/home/nyu-data/Capstone-14/outputs/qwen_capacity_20261103/calls/hdepic-dense-076__batch-1.json)#欄位不存在／無可用證據`。
- 推論框架與版本：HF Transformers（版本另列；僅記錄HF/config）；條件 C293,C294,C295,C296,C297,C298,C299,C300,C301,C302,C303,C304。證據：`CAPSTONE/capacity_audit/hd_inventory.json#[0](/home/nyu-data/Capstone-14/outputs/qwen_capacity_20261103/calls/hdepic-dense-076__batch-1.json)#record.backend / record.config`。
- 推論框架與版本：無紀錄；條件 C288,C289,C290,C291,C292。證據：`CAPSTONE/hd_epic_video_gain_followups/results/hd_epic_video_gain_followups_20261207/inputs/vm2/qwen_novideo_hdepic_20261201/out_8b/calls.jsonl.gz:L1#欄位不存在／無可用證據`。
- Thinking：無紀錄；條件 C288,C289,C290,C291,C292,C293,C294,C295,C296,C297,C298,C299,C300,C301,C302,C303,C304。證據：`CAPSTONE/capacity_audit/hd_inventory.json#[0](/home/nyu-data/Capstone-14/outputs/qwen_capacity_20261103/calls/hdepic-dense-076__batch-1.json)#欄位不存在／無可用證據`。
- Temperature：無紀錄；條件 C288,C289,C290,C291,C292,C293,C294,C295,C296,C297,C298,C299,C300,C301,C302,C303,C304。證據：`CAPSTONE/capacity_audit/hd_inventory.json#[0](/home/nyu-data/Capstone-14/outputs/qwen_capacity_20261103/calls/hdepic-dense-076__batch-1.json)#record.config.do_sample=false；temperature未記錄，不等同0`。
- Top-p：無紀錄；條件 C288,C289,C290,C291,C292,C293,C294,C295,C296,C297,C298,C299,C300,C301,C302,C303,C304。證據：`CAPSTONE/capacity_audit/hd_inventory.json#[0](/home/nyu-data/Capstone-14/outputs/qwen_capacity_20261103/calls/hdepic-dense-076__batch-1.json)#欄位不存在／無可用證據`。
- Max output tokens：無紀錄；條件 C288,C289,C290,C291,C292。證據：`CAPSTONE/hd_epic_video_gain_followups/results/hd_epic_video_gain_followups_20261207/inputs/vm2/qwen_novideo_hdepic_20261201/out_8b/calls.jsonl.gz:L1#欄位不存在／無可用證據`。
- Max output tokens：2048；條件 C293,C294,C295,C296,C297,C298,C299,C300,C301,C302,C303,C304。證據：`CAPSTONE/capacity_audit/hd_inventory.json#[0](/home/nyu-data/Capstone-14/outputs/qwen_capacity_20261103/calls/hdepic-dense-076__batch-1.json)#record.config.max_new_tokens`。
- JSON模式：prompt要求JSON；API強制模式無紀錄；條件 C288,C289,C290,C291,C292,C293,C294,C295,C296,C297,C298,C299,C300,C301,C302,C303,C304。證據：`CAPSTONE/capacity_audit/hd_inventory.json#[0](/home/nyu-data/Capstone-14/outputs/qwen_capacity_20261103/calls/hdepic-dense-076__batch-1.json)#record.source_request.system/user`。
- Response schema：無紀錄；條件 C288,C289,C290,C291,C292,C293,C294,C295,C296,C297,C298,C299,C300,C301,C302,C303,C304。證據：`CAPSTONE/capacity_audit/hd_inventory.json#[0](/home/nyu-data/Capstone-14/outputs/qwen_capacity_20261103/calls/hdepic-dense-076__batch-1.json)#欄位不存在／無可用證據`。
- 影片fps：無紀錄；條件 C288,C289,C290,C291,C292。證據：`CAPSTONE/hd_epic_video_gain_followups/results/hd_epic_video_gain_followups_20261207/inputs/vm2/qwen_novideo_hdepic_20261201/out_8b/calls.jsonl.gz:L1#欄位不存在／無可用證據`。
- 影片fps：2.0；條件 C293,C294,C295,C296,C297,C298,C299,C300,C301,C302,C303,C304。證據：`CAPSTONE/capacity_audit/hd_inventory.json#[0](/home/nyu-data/Capstone-14/outputs/qwen_capacity_20261103/calls/hdepic-dense-076__batch-1.json)#record.source_request.fps`。
- 解析度／像素上限：無紀錄；條件 C288,C289,C290,C291,C292。證據：`CAPSTONE/hd_epic_video_gain_followups/results/hd_epic_video_gain_followups_20261207/inputs/vm2/qwen_novideo_hdepic_20261201/out_8b/calls.jsonl.gz:L1#欄位不存在／無可用證據`。
- 解析度／像素上限：[480,480]；條件 C293,C294,C295,C296,C297,C298,C299,C300,C301,C302,C303,C304。證據：`CAPSTONE/capacity_audit/hd_inventory.json#[0](/home/nyu-data/Capstone-14/outputs/qwen_capacity_20261103/calls/hdepic-dense-076__batch-1.json)#record.video_shape[1:3]=height,width`。
- 影片token預算：無紀錄；條件 C288,C289,C290,C291,C292,C293,C294,C295,C296,C297,C298,C299,C300,C301,C302,C303,C304。證據：`CAPSTONE/capacity_audit/hd_inventory.json#[0](/home/nyu-data/Capstone-14/outputs/qwen_capacity_20261103/calls/hdepic-dense-076__batch-1.json)#欄位不存在／無可用證據`。
- 音訊：無紀錄；條件 C288,C289,C290,C291,C292,C293,C294,C295,C296,C297,C298,C299,C300,C301,C302,C303,C304。證據：`CAPSTONE/capacity_audit/hd_inventory.json#[0](/home/nyu-data/Capstone-14/outputs/qwen_capacity_20261103/calls/hdepic-dense-076__batch-1.json)#欄位不存在／無可用證據`。
- 時間窗口：77 種已記錄值（含缺值狀態）；完整值與逐值來源在 CSV `time_window`。例：無紀錄。來源：`CAPSTONE/hd_epic_video_gain_followups/results/hd_epic_video_gain_followups_20261207/inputs/vm2/qwen_novideo_hdepic_20261201/out_8b/calls.jsonl.gz:L1#欄位不存在／無可用證據`。

權重／環境補充（保留適用範圍，不回填缺失的逐call值）：

{"decoding":{"caveat":"temperature值無紀錄；do_sample=false不寫成temperature=0；量化方法無紀錄","source":"CAPSTONE/capacity_audit/hd_inventory.json#[].record.config","value":"有影片 HF config.do_sample=false; max_new_tokens=2048; dtype=bfloat16"},"framework_environment":{"scope":"20261103 setup環境；非每一筆call的runtime版本回應","source":"HIST/qwen_gpu_setup_20261103/setup_manifest.json#transformers,torch,environment,model","value":"Transformers 5.20.2; torch 2.14.0+cu130"},"weight_source":{"source":"HIST/qwen_gpu_setup_20261103/download_status.json#model_id,path,revision","value":"Qwen/Qwen3-VL-8B-Instruct"}}


一致性：已記錄欄位未見差異；部分欄位無紀錄，無法確認完全一致。已記錄不同值的欄位：無。

收集日期（UTC；數量為證據筆數；完整邊界 call ID、來源與缺失數在 CSV）：

- **C288** `novideo_20261201/out_8b;video=False;k=1`：first=無紀錄；last_start=無紀錄；last_finish=無紀錄；records=2336；缺開始時間=2336。
- **C289** `novideo_20261201/out_8b;video=False;k=16`：first=無紀錄；last_start=無紀錄；last_finish=無紀錄；records=146；缺開始時間=146。
- **C290** `novideo_20261201/out_8b;video=False;k=32`：first=無紀錄；last_start=無紀錄；last_finish=無紀錄；records=73；缺開始時間=73。
- **C291** `novideo_20261201/out_8b;video=False;k=4`：first=無紀錄；last_start=無紀錄；last_finish=無紀錄；records=584；缺開始時間=584。
- **C292** `novideo_20261201/out_8b;video=False;k=8`：first=無紀錄；last_start=無紀錄；last_finish=無紀錄；records=292；缺開始時間=292。
- **C293** `qwen8b_scheduled_20261103/k1;video=True;k=1`：first=2026-11-04T08:14:04.176703Z；last_start=2026-11-05T18:37:46.719595Z；last_finish=2026-11-05T18:39:39.426037Z；records=3212；缺開始時間=0。
- **C294** `qwen8b_scheduled_20261103/k4;video=True;k=4`：first=2026-11-04T05:26:42.742826Z；last_start=2026-11-05T02:26:01.441449Z；last_finish=2026-11-05T02:27:57.547315Z；records=584；缺開始時間=0。
- **C295** `qwen8b_scheduled_20261103/k8;video=True;k=8`：first=2026-11-04T03:58:57.479119Z；last_start=2026-11-04T23:41:46.071887Z；last_finish=2026-11-04T23:43:45.997108Z；records=288；缺開始時間=0。
- **C296** `qwen_capacity_20261103;video=True;k=32`：first=2026-11-03T20:17:47.245495Z；last_start=2026-11-03T20:17:47.245495Z；last_finish=2026-11-03T20:20:15.182185Z；records=1；缺開始時間=0。
- **C297** `qwen_capacity_single_20261103;video=True;k=1`：first=2026-11-03T22:32:57.479925Z；last_start=2026-11-03T22:32:57.479925Z；last_finish=2026-11-03T22:33:21.919585Z；records=1；缺開始時間=0。
- **C298** `qwen_capacity_single_20261103;video=True;k=8`：first=2026-11-03T22:31:51.482597Z；last_start=2026-11-03T22:40:18.636420Z；last_finish=2026-11-03T22:40:50.179583Z；records=47；缺開始時間=0。
- **C299** `qwen_capacity_single_v2_20261103;video=True;k=1`：first=2026-11-03T22:42:33.960455Z；last_start=2026-11-03T22:58:54.803305Z；last_finish=2026-11-03T23:00:32.579811Z；records=3；缺開始時間=0。
- **C300** `qwen_capacity_single_v2_20261103;video=True;k=8`：first=2026-11-03T22:41:27.220268Z；last_start=2026-11-03T22:59:55.199356Z；last_finish=2026-11-03T23:01:32.003386Z；records=73；缺開始時間=0。
- **C301** `qwen_hdepic_forward_20261103/k16;video=True;k=16`：first=2026-11-03T21:05:55.432697Z；last_start=2026-11-03T22:17:00.413957Z；last_finish=2026-11-03T22:19:10.365293Z；records=146；缺開始時間=0。
- **C302** `qwen_hdepic_forward_20261103/k32;video=True;k=32`：first=2026-11-03T20:17:47.245495Z；last_start=2026-11-03T21:03:13.916323Z；last_finish=2026-11-03T21:05:39.168241Z；records=73；缺開始時間=0。
- **C303** `qwen_hdepic_forward_20261103/k8;video=True;k=8`：first=2026-11-03T22:19:27.383498Z；last_start=2026-11-03T22:19:44.129565Z；last_finish=2026-11-03T22:20:00.190294Z；records=4；缺開始時間=0。
- **C304** `qwen_pilot_20261103;video=True;k=8`：first=2026-11-03T19:41:25.375960Z；last_start=2026-11-03T19:43:05.790447Z；last_finish=2026-11-03T19:43:40.593064Z；records=6；缺開始時間=0。

## 證據限制與論文可用表述

- 只對本機可讀的存檔負責；不以雲端目前狀態、網站文件或供應商預設補值。部分 CC4D 舊主批次只保留評分 rows、YAML 或 run 摘要；這些沒有逐call日期與modelVersion。
- 122B 的下載 revision可確認為 `30cd92cba9707a9aba09d1e490ed4b66b78e9606`，但使用本機模型的server未固定revision參數；32B HD-EPIC回應紀錄中的revision為 `0cfaf48183f594c314753d30a4c4974bc75f3ccb`；8B為 `0c351dd01ed87e9c1b53cbc748cba10e6187ff3b`。不能把這些revision無條件套到其他資料集／無影片批次。
- Qwen3-VL-32B 的API served alias是 `qwen3-vl-32b`；122B是 `qwen35-122b-int4-gate`。它們不構成供應商模型版本字串。CSV仍逐字保存API response.model，並明列alias性質。
- JSON要求出現在prompt、normalized generation.response_format=json，或真正wire response_format/type、responseMimeType時分別記錄；schema缺失寫無紀錄，不能把prompt列出的key當作API response_schema。
- 可用於 §2.3：明列各研究批次的生成上限與解碼方式，特別揭露32B混合HF/vLLM。附錄A可引用CSV逐條件日期與來源；不寫「所有模型均temperature=0」或「Flash-Lite thinking disabled」。

## 驗證與工作紀錄

- 以Python標準函式庫進行離線解析與比對；沒有執行研究runner、安裝依賴或載入模型。
- CSV以UTF-8 BOM輸出，共8個唯一模型×資料集；每個設定值都有來源欄位／明確缺值說明，條件時間保留來源與缺失計數。輸出讀回驗證、條件引用驗證與Git差異檢查見本次交付訊息。
- 只新增兩個要求的交付檔，原始設定／request／log／response未改動。研究工作紀錄保存在本節，以符合不新增其他工作紀錄檔的限制。
- 後續若要補「無紀錄」，需另有歷史wire request或runtime manifest；本次不重跑、不觸發API或GPU。
