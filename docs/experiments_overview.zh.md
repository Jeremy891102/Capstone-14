# 實驗總覽（截至 2026-11-26）

**用詞:** 「時間定位」問的是事情發生在影片的哪個時間段(temporal localization),不是物品的空間位置。HD-EPIC 是動作時間定位(給一個動作,選它發生的時間段);CC4D 是步驟時間定位(步驟何時開始、某時段內是否在做)。CC4D 的另外兩種內容是步驟錯誤辨識(error recognition,簡稱錯誤辨識)和步驟時長估計(簡稱時長)。「無法回答題」問的是未執行的步驟,正確答案是 `not_visible`。圖和英文文件裡的 t-loc 指時間定位。

每個實驗只列主要設定、結論和檔案路徑，細節請看各實驗的文件。

**路徑寫法：**
- 沒有前綴：本 repo 的路徑（目前在 `experiment/qwen-attention-probe` branch）。
- `branch:路徑`：還沒 merge 進 main 的 branch，用 `git show <branch>:<路徑>` 讀。
- **Azure VM**：使用者 `azureuser`，10 月的 HD-EPIC 和 Argon 實驗在這台跑。
- **vm2**：使用者 `nyu-data`，4 張 A100 80GB，Qwen 實驗在這台跑。

**模型：** Gemini 3.5 Flash-Lite、Gemini 4 Argon、Qwen3-VL-8B / 32B（以 vLLM 自架）。
**k：** 一次呼叫問幾題，k = all 是整份 report 一次問完。

## 主軸

> 探測 Gemini 和 Qwen 系列影片模型，在一次呼叫中回答多個關於同一支影片的問題時，表現如何隨題數（k）變化。使用 HD-EPIC 和 CaptainCook4D 兩個資料集，看準確率、作答偏誤、幻覺，以及模型是否真的在用影片，並進一步分析原因。

專案的起點是比較「整份 report 一次問完」和「逐題問」，後來擴成 k = 1/4/8/16/32/all。下面的實驗依資料集排列，這張表把它們對到三個層次（# 是後面實驗的編號）：

| 層次 | 問題 | 實驗 |
|---|---|---|
| **1. 現象** | k 變大時，準確率怎麼變？ | #2、#4、#9（Q1）、#10 |
| | 其他「怎麼問」的因素有沒有影響？（題型、順序、混題型） | #2（Q3）、#9（Q2、Q4、Q6） |
| **2. 偏誤、幻覺、影片使用** | 有沒有固定的答題偏好？ | #9（Q1、Q2）、#10、#16 |
| | 步驟沒做時會不會亂答？ | #9（Q5）、#10 |
| | 分數是不是真的來自影片？ | #5、#6、#11、#12 |
| **3. 原因與改善** | 為什麼 k 大會變差？ | #14、#16 |
| | 改善輸入有沒有用？ | #7、#13、#15、#16 |

**兩個資料集的角色：**
- **HD-EPIC**：5 選 1 選擇題，題型單一，是比較乾淨的 batching 與成本實驗。
- **CC4D**：多種題型，還有「步驟做錯」和「步驟沒做」的題目，所以偏誤和幻覺的分析主要來自 CC4D。

---

## 一、HD-EPIC

題目是 HD-EPIC 官方 VQA 的 5 選 1 選擇題，以時間定位為主。

### 1. 端到端 smoke test（10/8）

- **設定：** 5 支影片 × 8 題時間定位，Flash-Lite（Vertex），分成「整份一次問」和「逐題問」兩種。
- **結果：** 45 次呼叫全部成功，80 個答案全部合法，pipeline 驗收通過。整份一次問 37.5%，逐題問 30%。樣本只是用來驗收，不比較高低。
- **路徑：** `docs/smoke_test_results.md`、`experiments/exp006_*`、`data/hd_epic_smoke5_loc8_v1/`

### 2. Flash-Lite baseline（10/20）：k、題型、混題型

- **設定：** `hd_epic_q40_v1`，73 支影片。k = 1/4/8/16/32，每個 k 都問同一批 2,336 題時間定位。E1 逐題問全部 3,212 題。E6 混題型。共 4,355 次呼叫，US$43。
- **結果：**
  - **Q1（k）：** k = 1～8 都在 33～35%，k = 16 和 32 下降，8→32 為 −8.4 pt [−11.0, −5.7]。k = 8 比 k = 1 省 86% 費用、81% 時間。
  - **Q2（題型）：** Why 69% > How 56% > 時間定位 32%。Weight 只有 16 題，不能下結論。
  - **Q3（混題型）：** 沒有效果（41/96 vs 40/96）。
- **路徑：** 報告和資料在 `results/hd_epic_q40_v1_gemini35_flash_lite_20261020/`（`report.md`、`data/per_field.csv`、`analyze.py`）；設定在 `docs/baseline_pilot.md`；原始呼叫在 Azure VM `~/Capstone-14/outputs/hd_epic_baseline_20261017/`。

### 3. Q2 題型擴充（10/22）

- **設定：** 把同一批 76 支影片上剩下的 how / why / weight 題全部補問（新增 514 題）。
- **結果：** 排序不變（Why 71% > How 50% > 時間定位 32%）。Weight 從 18% 變成 37%，可見原本的估計很不穩。
- **路徑：** `results/hd_epic_q2_full_v1_gemini35_flash_lite_20261022/`、`data/hd_epic_q2_full_v1/`；原始呼叫在 Azure VM `~/Capstone-14/outputs/hd_epic_q2_full_20261022/`。

### 4. 四模型 baseline（Jeremy，11/10）

- **設定：** 同一批 2,336 題時間定位，k = 1～32。模型為 Flash-Lite、Argon、Qwen3-VL-8B、Qwen3-VL-32B。
- **結果：** 各模型最高的 k：Argon 66.4%（k = 8）、Flash-Lite 35.0%（k = 8）、Qwen-32B 33.5%（k = 4）、Qwen-8B 27.6%（k = 4）。**四個模型 k = 32 都低於自己的最高點。** Argon 在 why 題 93%、how 題 76%。位置效應：Gemini 越靠近 prompt 結尾越準，Qwen-32B 相反。
- **路徑：** `origin/docs/hd-epic-four-model-baseline-20261110:results/hd_epic_q40_v1_four_model_baseline_20261110/`（`batch_summary.csv`、`per_field.csv`、`baseline_report.html`）。Argon 原始呼叫在 Azure VM `~/Capstone-14/outputs/vertex_argon_full_size{1,4,8,16,32}_*/`；Qwen 原始呼叫在 vm2 `~/Capstone-14/outputs/qwen32b_baseline_20261107/`、`qwen32b_accelerated_baseline_20261109/`、`qwen8b_baseline_verified_20261105/`。

### 5. Argon reference 題 × 影片（Jeremy，11/12）

- **設定：** 每次只問一題 target，比較「target 單獨問」和「target + 同 batch 其他 7 題當 reference」，各自分有影片、無影片兩種情況，共 73 支影片。D = 有影片時 reference 帶來的增益 − 無影片時的增益。
- **結果：** 加 reference 不論有沒有影片都 +7～8 pt。D = −1.2 [−4.2, +1.8]，沒有證據顯示 reference 在有影片時比較有用。
- **路徑：** `origin/codex/hd-epic-argon-novideo-20261125:results/hd_epic_argon_reference_video_control_20261112/full73/README.md`；原始呼叫在 Azure VM `~/Capstone-14/outputs/argon_context_full_20261029/`。

### 6. Argon 無影片 batching（Jeremy，11/25）

- **設定：** 用和 #4 完全相同的 Argon prompt，只拿掉影片，跑 k = 1～32（新跑 1,095 次）。影片增益 = 有影片 − 無影片。
- **結果：**
  - **k 1→8 的提升幾乎都來自文字：** 無影片 +5.7 pt，有影片 +6.4 pt，影片增益只差 +0.7 [−2.2, +3.6]。
  - **k 8→32 影片的優勢明顯縮小：** 影片增益從 34 pt 降到 23 pt（−10.7 [−13.7, −7.7]），無影片的準確率反而繼續上升。
- **路徑：** `origin/codex/hd-epic-argon-novideo-20261125:results/hd_epic_argon_novideo_batching_20261125/README.md`

### 7. Argon agentic，k = 8（10/23，只放在 VM 上）

- **設定：** 和 #4 的 Argon k = 8 完全相同的題目、分組、影片 bytes，改用 OpenRouter 的 agentic 處理模式，共 292 次呼叫，US$24。
- **結果：** 66.9%（1562/2336），一般 k = 8 是 66.4%，**沒有提升**。報告自己註明沒有獨立驗證模型真的有在影片裡跳轉（`navigation_independently_verified: false`）。
- **路徑：** Azure VM `~/Capstone-14/outputs/argon_agentic_size8_20261023/`（`report.md`、`summary.json`、`per_field.csv`）

### 8. 其他只放在 VM 上的小實驗（不能下結論）

- **多模型 smoke test（10/19，40 題，1 fps）：** GPT-6 Astra 62.5%、GPT-6.1 Sol 60%、Claude Opus 5.5 52.5%、Claude Haiku 5.5 25%。兩個 Qwen 沒有跑成。路徑：Azure VM `~/Capstone-14/outputs/multimodel_smoke5_1fps_20261019/`
- **Gemini 3.6 打亂順序，k = 32（10/21）：** 中途停掉（292 次只跑了 55 次），原順序 45.6%，3 種打亂順序 41～45%。路徑：Azure VM `~/Capstone-14/outputs/gemini36_position32_20261021_output32768/`

---

## 二、CC4D

CaptainCook4D 是錄影做食譜的資料集，題目問步驟有沒有做錯、步驟長度、步驟發生的時間點（時間定位），題型有 bool / 單選 / 多選 / 整數 / 秒數 / 開放式。

### 9. 答題型態實驗 Q1–Q6（11/3～11/8）

- **設定：** `cc4d_answer_types_v1`，64 支錄影。k = 1/4/8（E5 加到 16），正序和倒序都跑。另外有無法回答題（步驟沒做，正確答案是 `not_visible`）和混題型（E4）。Flash-Lite 全部跑完（41 組、25,711 次呼叫），Qwen-32B 全部跑完，Argon 只跑了 5 格。
- **結果：**
  - **Q1（k）：** 只有 Qwen 隨 k 變差（k 1→8 約 −4.6 pt，集中在時間定位），部分原因是 bool 題越來越偏向答「yes」。兩個 Gemini 模型沒有穩定的效果。
  - **Q2（同一事實換題型問）：** 準確率會變，但**主要是作答偏誤，不是能力**。錯誤偵測題幾乎全靠「沒有錯誤」的步驟得分，真正有錯的步驟答對率低於 33%。
  - **Q3（內容）：** Qwen 和 Argon 都是時間定位 > 時長 > 錯誤辨識。Flash-Lite 三種內容都接近隨機。
  - **Q4（混題型）：** 沒有壞處，bool 題約 +2 pt。
  - **Q5（幻覺）：** 步驟沒做卻照樣作答的比例 67～70%，主要由題型決定。k 變大時 Flash-Lite 的幻覺變少，Qwen 略增。
  - **Q6（順序）：** 只有 Qwen 在倒序時變差（k = 16 的時間定位 −19 pt），原因是倒序本身，不是題目排在後面。
- **路徑：**
  - 文件：`docs/cc4d/result/overview.md`、`q1.md`～`q6.md`；設計在 `docs/cc4d/cc4d_answer_type_proposal.md`、`cc4d_format_questions.md`。
  - 分析：`results/cc4d_q*.py` 和 `*_out.txt`。
  - 結果：`results/cc4d_answer_types_v1_{gemini35_flash_lite_20261103,qwen3vl_32b_20261107,gemini4_argon_planA_20261108}/`。
  - 資料：`data/cc4d_answer_types_v1/`；設定：`experiments/cc4d_answer_types/`、`cc4d_qwen*/`、`cc4d_argon_a/`。
  - 原始呼叫：Qwen 在 vm2 `~/cc4d_run/runs_qwen32/q32*`；Argon 在 Azure VM `~/cc4d_argon/runs_argon/ar_base_*`。

### 10. Q7：整份 report 一次問 vs 分批問（11/9～11/10）

- **設定：** `cc4d_k32_v1`，64 份 report，每份 31～79 題。k = 8/16/32/all，正序和倒序都跑。每個模型（Argon、Qwen-32B）1,770 次呼叫。
- **結果：** 兩個模型 k = all 都只比 k = 8 少約 2 pt，正序和倒序沒有差別。Argon 61%，高於 baseline；Qwen 35%，低於「永遠答最常見答案」。Argon 弱在多選題「哪種錯誤」和未執行步驟的幻覺；Qwen 的秒數題和 bool 題接近亂猜，而且 k 越大越常答「沒有錯誤」。
- **路徑：** `docs/cc4d/new_experiment/q7.md`、`cc4d_k32_experiment_design.md`；`results/cc4d_k32*.py`、`*_out.txt`；`results/cc4d_k32_v1_{gemini4_argon_20261109,qwen3vl32b_20261110}/rows.json.gz`；`experiments/cc4d_k32/`、`cc4d_k32_qwen/`；原始呼叫在 vm2 `~/cc4d_run/runs_qwen32/k32_*`、Azure VM `~/cc4d_argon/runs_argon/`。

### 11. 無影片對照（11/11）

- **設定：** 和 Q7 相同，只是不送影片。
- **結果：** 影片增益隨 k 縮小。Argon 從 +27 降到 +23 pt，仍然在用影片；**Qwen 從 +6 降到 −1 pt**，k = all 時有沒有影片答案都一樣。
- **路徑：** `docs/cc4d/new_experiment/novideo.md`；`results/cc4d_k32_novideo.py`、`cc4d_k32_novideo_out.txt`；`results/cc4d_k32_v1_*_novideo_20261111/`；`experiments/cc4d_k32_novideo/`、`cc4d_k32_qwen_novideo/`；Argon 原始呼叫在 Azure VM `~/cc4d_argon/runs_argon_novideo/`。

### 12. Reference 題 × 影片（11/12～11/17）

- **設定：** 和 HD-EPIC #5 相同的設計，1,528 個 target，每個模型 8 個 run。Qwen 另外跑了一次不允許答 `not_visible` 的版本。
- **結果：** Argon 加 reference 沒有幫助（−2～3 pt），D = +1.0 [−2.3, +4.3]。Qwen（不允許 `not_visible`）D = +1.2 [−1.0, +3.6]。**兩個模型都沒有證據顯示 reference 在有影片時比較有用。** 和 HD-EPIC 的差別是：HD-EPIC 的 reference 有影片沒影片都有幫助，CC4D 則都沒有。
- **路徑：** `docs/cc4d/new_experiment/reference_context.md`、`reference_context_design.zh.md`；`results/cc4d_reference.py`、`cc4d_reference_out.txt`、`results/cc4d_reference_v1/`；`data/cc4d_ref_v1*/`；`experiments/cc4d_ref/`、`cc4d_ref_nonv/`；Argon 原始呼叫在 Azure VM `~/cc4d_argon/runs_ref/`。

### 13. Argon 單步 oracle 片段（Jeremy，11/25）

- **設定：** 951 個有做的步驟，每個只給該步驟前後 ±5 秒的片段，用單步 prompt 問。
- **結果：** 整體 balanced accuracy（BA，做對與做錯兩組答對率的平均）69.96%，完整影片 k = 8 是 69.39%，沒有差別。排除 Order 類錯誤後，oracle 高 +4.2 pt [+0.8, +7.4]，但提升來自比較少把做對的步驟誤判成錯，抓出錯誤的能力沒有變好。
- **路徑：** `origin/codex/argon-oracle-single-20261125:results/cc4d_oracle_argon_20261125/README.md`；vm2 `~/argon_oracle_20261125/`

---

## 三、Qwen3-VL-32B 機制分析（11/18～11/21）

資料都是 `cc4d_k32_v1`，只用 A 類（≤ 11 分鐘）和 B 類（11～17 分鐘）的 report。

### 14. Attention probe

- **設定：** 拿 vLLM 已經生成的答案，在 HF Transformers 裡用 teacher forcing 跑一次 forward，量每個答案 token 的 attention 分到影片、prompt、前面的答案各多少。
- **結果：**
  - **題目排得越後面，看影片並沒有越少。** 後面的答案改成更多看前面已經寫出的答案。
  - **k = all 比 k = 8 少看影片，差在最後 1/4 層：** 同一題、同位置、同答案下，影片的 attention 佔比 47% vs 60%（−13 pp）。
  - 準確率的差距方向一致但很小（+1.8～4.0 pp），區間都含 0。
- **路徑：** `docs/attention/attention_probe.zh.md`（英文版 `attention_probe.md`）；`scripts/qwen_attention.py`；`results/cc4d_attention*.py`；vm2 `~/cc4d_run/`、`~/attn_*.log`

### 15. Attention intervention

- **設定：** 在 k = all 時，把最後 1/4 層對影片的 attention 乘上 α = 1.5、2、3，另外做「全部層」和「只放大文字」兩種對照。
- **結果：** 影片佔比從 50% 拉到 69%（已經超過 k = 8 的水準），**準確率仍然不變**（−0.6～+0.2 pp）。attention 的差距不是 k = all 掉分的原因。
- **路徑：** `docs/attention/attention_intervention.zh.md`；`scripts/qwen_intervene.py`；`results/cc4d_intervene_score.py`；vm2 `~/cc4d_run/gen/intervene_{A,B}.jsonl`

### 16. 作答偏誤與 oracle 片段

- **作答偏誤：** k = all 時第 32 題以後 91% 是預設答案（ground truth 只有 39%），答案塌縮成幾乎固定的值。「答預設值」和「照抄上一題」重疊太多，分不開。
- **Oracle 片段（每個步驟 ±5 秒）：** BA 53%，接近隨機的 50%。給了正確片段只是讓答案從偏向「做對」變成偏向「做錯」。**錯誤偵測的瓶頸在看不出細微錯誤，不在輸入。**
- **路徑：** `docs/attention/attention_probe.zh.md` 第 6、7 節；`results/cc4d_answer_bias.py`、`cc4d_oracle_compare.py`；`scripts/build_cc4d_oracle.py`；`experiments/cc4d_oracle_qwen/`；vm2 `~/cc4d_run/runs_qwen32/oracle_pad5_k2*`

---

## 四、跨實驗重點

1. **k 的效果因模型和資料集而異。** HD-EPIC 上 k > 8 明顯下降；CC4D 上影響很小，只有 Qwen 比較敏感。
2. **batching 帶來的提升多半來自文字，不是影片。** k 變大時影片增益縮小，Qwen 甚至縮到 0（#6、#11）。
3. **作答偏誤比能力差異更普遍。** 「沒有錯誤」、「yes」、答案塌縮成預設值到處都是，看準確率時要按真實答案拆開來看。
4. **改善輸入的方法目前都沒有幫助。** Agentic（#7）、oracle 片段（#13、#16）、放大影片 attention（#15）都沒有提升準確率。
5. **位置效應方向相反：** Gemini 越靠近結尾越準，Qwen 相反。影片永遠放在題目前面，所以「離結尾遠」和「離影片近」目前分不開。

## 五、未完成

- **Probe 改版（`attention_pred`，修正 off-by-one）：** 資料已經在 vm2 跑完（`~/cc4d_run/attn_pred/*.jsonl`，11/26），**分析還沒跑**：`ATTN_KEY=attention_pred python results/cc4d_attention.py ...`。說明在 `origin/followup-20261124:docs/followup_20261124.md`。
- **時間定位題的 oracle 片段實驗：** 這是 agentic 輸入唯一可能有幫助的情況，還沒做。
- **用單步 prompt 跑 Qwen oracle：** 檢查 Qwen oracle 偏向答「做錯」是不是完整 report 的 prompt 造成的。
- **Qwen3.5-122B gate：** vm2 `~/open_model_gates_20261125/`，因為 vLLM 啟動參數的問題失敗了。
- **還沒 merge 進 main 的 branch：** `docs/hd-epic-four-model-baseline-20261110`、`codex/argon-oracle-single-20261125`、`codex/hd-epic-argon-novideo-20261125`、`followup-20261124`、`oracle-order-scoring`。

---

## 六、論文架構建議

### 各實驗的定位

| 定位 | 實驗 | 說明 |
|---|---|---|
| **主實驗** | #4 HD-EPIC 四模型 k = 1～32、#10 CC4D Q7 k = 8～all | 準確率隨 k 變化的曲線，先不討論成本與時間。#2 的 Flash-Lite 已經包含在 #4 裡。#9 Q1（CC4D k = 1～16）當補充，因為 Argon 只跑了 5 格 |
| **消融：拿掉影片** | #6 HD-EPIC、#11 CC4D | 只給文字的 baseline。影片增益 = 有影片 − 無影片，回答「k 造成的變化是不是來自影片」 |
| **消融：拆解 batch context** | #5 HD-EPIC、#12 CC4D | 參考題 × 影片的 2×2 設計。把「看到其他題的文字」和「要一起回答」分開，再用影片條件看交互作用 D |
| **分析：偏誤與幻覺** | #9 Q2、Q5，#10 的 7.5～7.6，#16 答案塌縮 | 沒有新的操作，是把主實驗的輸出按真實答案拆開來看 |
| **敏感度（穩健性）** | #9 Q4、Q6，#2 Q3，#10 的 7.2 | 題目順序和混題型等 prompt 格式的變動，篇幅短 |
| **機制分析（Qwen）** | #14 attention probe | 相關性證據 |
| **介入與上限實驗** | #15 intervention、#13 與 #16 oracle 片段 | intervention 是因果檢驗。oracle 是給模型正確輸入，看輸入是不是瓶頸，**不算消融**，因為它是加資訊而不是拿掉 |
| **附錄** | #1 smoke test、#3 Q2 擴充（併入題型表）、#9 Q3 內容難度（描述性）、評分規則與 judge 一致率 | |
| **不放，或最多寫在註腳** | #7 agentic（只跑一次，沒有驗證真的有跳轉）、#8 多模型 smoke test 與 Gemini 3.6 打亂順序（沒跑完）、Qwen3.5-122B | |

### 章節順序

1. **引言：** 一次問多題是省成本的實務做法（k = 8 比 k = 1 省 86% 費用），但會不會犧牲準確率，會不會讓模型不看影片？
2. **相關研究**
3. **實驗設定：** 兩個資料集、模型、固定的協定（影片 bytes、題目、順序都凍結）、k 的定義、評分、normalized accuracy、以影片或錄影為單位 bootstrap
4. **結果一：k 對準確率的影響**（#4、#10，補充 #9 Q1）
5. **結果二（消融）：變化是不是來自影片？**（#6、#11，再接 #5、#12）
6. **結果三：作答偏誤與幻覺**（#9 Q2、Q5，#10，#16）。這一章說明影片增益消失以後，答案被什麼取代
7. **結果四：題目格式的敏感度**（Q6 順序、Q4 混題型），短
8. **機制與介入（Qwen）：** probe → intervention → oracle，加上 Argon oracle
9. **討論與限制**
10. **結論**

消融放在偏誤分析前面，是因為它先確認「k 大時影片增益會縮小」，偏誤分析再接著回答「那答案變成什麼」。

### 主要圖

1. 四個模型的準確率隨 k 變化（HD-EPIC），旁邊放 CC4D Q7 的兩個模型
2. 影片增益隨 k 變化（HD-EPIC Argon，CC4D Argon 與 Qwen）
3. 預設答案比例隨題目位置變化（k = 8 vs k = all）
4. 最後 1/4 層的影片 attention（k = 8 vs k = all），加上 intervention 後準確率沒有變動

### 投稿前要補或要寫清楚

1. **跑完 `attention_pred` 的分析。** off-by-one 修正可能改變 #14 的數字。
2. **條件不完全一致，要寫進限制：**
   - CC4D 的 Qwen 長影片解析度有降低。
   - HD-EPIC 的 Qwen-32B 混用了 HF 和 vLLM。
   - #6 的有影片與無影片結果不是同時期收集的。
3. **多重比較沒有校正。** 主要結論只用事先定好的比較，其他標成探索性結果。
4. **兩個資料集的 reference 協定不同：** CC4D 的 target 放在最後，HD-EPIC 保留原位置。比較 #5 和 #12 時要寫明。
5. **部分評分規則是事後調整的**（例如 `typed_v3`），open_text judge 和人工標註的一致率是 78%，要揭露。
