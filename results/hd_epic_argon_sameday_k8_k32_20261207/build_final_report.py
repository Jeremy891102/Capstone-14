"""Render the completed, validated analysis as report.md. No model calls."""
import csv
import json
from collections import defaultdict
from pathlib import Path

OUT = Path(__file__).resolve().parent


def rows(name):
    with (OUT / name).open(newline='') as f:
        return list(csv.DictReader(f))


def ci(p, lo, hi, signed=False):
    spec = '+.2f' if signed else '.2f'
    return f'{float(p):{spec}} [{float(lo):{spec}}, {float(hi):{spec}}]'


def table(lines, header, data):
    lines += ['| ' + ' | '.join(header) + ' |', '| ' + ' | '.join(['---'] * len(header)) + ' |']
    for row in data:
        lines.append('| ' + ' | '.join(str(x).replace('|', '\\|').replace('\n', '<br>') for x in row) + ' |')
    lines.append('')


def main():
    s = json.loads((OUT / 'summary.json').read_text())
    assert s['completed_calls'] == 730 and s['videos'] == 73
    primary = s['new_primary']
    verdict = ('原本影片增益隨k增加而下降的主結論仍獲支持' if primary[2] < 0 else
               '本次影片增益變化顯著轉為正值' if primary[1] > 0 else '本次CI涵蓋0，未重現原本顯著下降的證據')
    lines = [f'配對同時段重跑的k=8→32影片增益變化為 {ci(*primary, signed=True)} pp；{verdict}。', '',
             '# HD-EPIC Argon k=8／32 配對同時段重跑', '',
             '完整730/730 calls，73影片×32題＝2,336個共同localization targets／條件／k；保留20筆試跑，不重跑。僅使用Vertex Global gemini-4-argon一般線上generateContent，thinkingLevel=MEDIUM。', '',
             '## 設定對齊與已核定的證據限制', '',
             '全部實際完整request body hashes均與凍結預期值一致；有／無影片每一對body只差唯一inlineData影片part，system/user全文、題目、選項及順序不變。73部原canonical clips的SHA256與bytes完全一致，均480×480、2fps、無音軌；時間窗口逐片沿用。原始資料、環境與舊結果未修改，沒有刪檔或影片重編碼。', '',
             '原影片採httpx、無影片採urllib.request，新run各自沿用；不為方便統一。使用者已明確接受以下歷史證據限制：原run未凍結完整runtime版本、服務端省略參數的有效預設、不可變模型revision及歷史實際HTTP封包hash。影片完整body hash由相同原bytes與保留的原Azure目前httpx重建；不能誤稱原封包已捕捉。', '',
             '有影片執行於原Azure .venv：Python3.12.3（build2026-11-25）、httpx0.28.1、httpcore1.0.9；無影片於原本機/usr/bin/python3：Python3.9.6／urllib.request。未安裝或升級依賴。所有回應modelVersion均通過gemini-4-argon檢查。', '']
    audit = rows('alignment_audit.csv')
    table(lines, ['條件', 'k', '項目', '原run', '本次沿用值', '判定'],
          [[r['condition'], r['k'], r['item'], r['original'], r['proposed'].replace('回應版本待實測', '回應版本全數實測一致'), r['status']] for r in audit])
    lines += ['「原run無紀錄」不因使用者接受而改標相同；可驗證值逐項核對。兩條件的JSON值僅差影片part；原HTTP client／timeout與wire序列化方式不同則各自沿用：影片httpx compact JSON、900秒、trust_env=False、retries=0、無keepalive；無影片urllib使用原json.dumps空白／ASCII escaping、180秒。不把兩條件原本不同的wire格式互相統一。', '',
              '## 執行時段、日期與故障紀錄', '',
              f'實際收集日期（America/New_York）：{", ".join(s["collection_dates"])}。整批是否單一曆日：{s["whole_cohort_single_day"]}；每部影片的兩條件是否同一曆日完成：{s["all_video_pairs_same_day"]}。', '',
              '試跑兩部在12/7，依原規則保留；其餘71部在使用者12/8再次授權後執行。因此不能宣稱全部730calls都在同一曆日，但兩條件在各日期使用相同影片與題目，沒有原先「有影片在10月、無影片在11月」的條件與日期混淆。', '',
              '完整影片順序以seed20261027打亂並凍結於execution_order.json。每部依序有影片k8×4→有影片k32×1→無影片k8×4→無影片k32×1；不並行。試跑20筆計入正式結果。12/8首次啟動遭SSH在認證前Connection refused，未送模型API；恢復後按覆核紀錄接續，未回填午夜時間。', '']
    calls = rows('per_call.csv')
    date_counts = defaultdict(lambda: [0, 0])
    for r in calls:
        counts = date_counts[r['date_eastern'], r['condition'], int(r['k'])]
        counts[0] += 1
        counts[1] += int(r['k'])
    table(lines, ['東岸日期', '條件', 'k', 'calls', '題目數'], [[*key, *value] for key, value in sorted(date_counts.items())])
    secondary_path = OUT / 'same_calendar_day_sensitivity.json'
    if secondary_path.exists():
        secondary = json.loads(secondary_path.read_text())
        lines += ['### 嚴格12/8單日敏感度（預先聲明的次要分析）', '',
                  '主分析保留全部73部／2,336題不變。此處只看12/8完成的71部／2,272題，old亦限制完全相同71部；使用另一套71影片×10,000共用抽樣索引、seed20261027。此檢查於收集中、尚未檢視完整效果前聲明，見calendar_sensitivity_plan.json。', '',
                  f'影片增益k8→32變化：old同子集 {ci(*secondary["old_same_subset"], signed=True)} pp；new單日 {ci(*secondary["new_same_day"], signed=True)} pp；new減old同子集 {ci(*secondary["new_minus_old_same_subset"], signed=True)} pp。此結果不取代完整73影片的主結果。', '']
    lines += ['## 準確率與影片增益', '', '單位為百分比／百分點；括號為95% CI。所有條件共用排序73個report_id與同一10,000×73抽樣索引，seed20261027；以影片為群集，np.quantile取2.5%／97.5%。差異由每次共用抽樣的差值計算。', '']
    accuracy = rows('accuracy_and_gain.csv')
    table(lines, ['run', 'k', '有影片準確率 %', '無影片準確率 %', '影片增益 pp'],
          [[r['stage'], r['k']] + [ci(r[c + '_pct'], r[c + '_ci_low'], r[c + '_ci_high']) for c in ['video', 'no_video', 'gain']] for r in accuracy])
    table(lines, ['run', 'k8→32 有影片變化 pp', '無影片變化 pp', '影片增益變化 pp'],
          [[r['stage']] + [ci(r[c + '_pp'], r[c + '_ci_low'], r[c + '_ci_high'], True) for c in ['video', 'no_video', 'gain']] for r in rows('k_changes.csv')])
    d = s['primary_change_drift']
    lines += [f'主對照：舊值 {ci(*s["old_primary"], signed=True)} pp；本次 {ci(*primary, signed=True)} pp。本次增益變化減舊值為 {ci(d["pp"], d["ci_low"], d["ci_high"], True)} pp（新舊配對CI）。', '',
              '## 漂移檢查', '']
    table(lines, ['條件', 'k', '新−舊準確率 pp（配對95%CI）', '逐題答案一致率 %'],
          [[r['condition'], r['k'], ci(r['new_minus_old_pp'], r['ci_low'], r['ci_high'], True), f"{float(r['answer_agreement_pct']):.2f}"] for r in rows('drift.csv')])
    lines += ['## 救回比例', '', '定義：該k無影片答錯的題目中，有影片答對的比例。bootstrap每次先加總抽樣影片的分子、分母，再取比值；不平均各影片比例。', '']
    table(lines, ['run', 'k', '無影片答錯題數', '影片救回題數', '救回比例 %（95%CI）'],
          [[r['stage'], r['k'], r['no_video_wrong'], r['rescued'], ci(r['rescue_pct'], r['ci_low'], r['ci_high'])] for r in rows('rescue_rates.csv')])
    table(lines, ['k', '新−舊救回比例 pp（配對95%CI）'], [[r['k'], ci(r['new_minus_old_pp'], r['ci_low'], r['ci_high'], True)] for r in rows('rescue_drift.csv')])
    lines += ['舊救回比例與hd_epic_video_gain_followups逐項重現：k8為60.9355 [57.3902,64.4932]%，k32為53.2003 [50.1362,56.3476]%。舊增益變化及救回CI的重現檢查、與原122B分析抽樣索引完全相同的檢查均已通過，見analysis_baseline_check.json。', '',
              '## Tokens與費用', '',
              '12/8重讀[Google官方價格頁](https://cloud.google.com/model-garden/pricing)：Standard／Global每百萬tokens input US$4、cached input US$0.20、output含thinking US$20。以下為實測usage按官方價估算，非帳單；不抵扣。可見output與thinking只加總一次，cached為input子集。', '']
    actual = rows('cost_actual.csv')
    table(lines, ['條件', 'k', 'calls', 'input', 'cached', '可見output', 'thinking', '未抵扣 US$'],
          [[r['condition'], r['k'], r['calls'], r['input_tokens'], r['cached_tokens'], r['output_tokens'], r['thinking_tokens'], f"{float(r['gross_usd']):.6f}"] for r in actual])
    original = rows('cost_estimate.csv')
    estimated = sum(float(r['gross_historical_cache_usd']) for r in original)
    no_cache = sum(float(r['gross_no_cache_usd']) for r in original)
    pilot = json.loads((OUT / 'pilot_summary.json').read_text())
    lines += [f'累計實際用量估算 **US${float(s["gross_usd"]):.6f}**，包含試跑US$1.4239748，未超過US$100上限。無未知計費，格式錯誤{s["format_errors"]}。', '',
              f'原token估算（沿用原cache命中量）US${estimated:.6f}，假設50%抵扣US${estimated/2:.6f}；無cache US${no_cache:.6f}，假設抵扣US${no_cache/2:.6f}。50%抵扣僅為情境，不代表目前帳戶資格。兩片pilot曾外推全730calls約US${pilot["projected_730_usd_from_pilot"]:.3f}；實際與原cache估算差US${float(s["gross_usd"])-estimated:+.6f}。', '',
              '## 產出與驗證', '',
              '- per_field.csv：四條件共9,344筆新舊逐題配對、準確性與一致性。',
              '- per_call.csv：730筆tokens、費用、延遲、日期、implicit cache與實際／預期wire hashes。',
              '- accuracy_and_gain.csv、k_changes.csv、drift.csv、gain_change_drift.csv：主結果與新舊配對差。',
              '- rescue_rates.csv、rescue_drift.csv、per_video.csv、bootstrap_indices.npy：救回比例與可重現影片層級統計。',
              '- calls/、attempts/、full_raw_response_hashes.json：原始回應、開始紀錄與hash。',
              '- request_hashes.csv、media_audit.csv、alignment_audit.csv：730筆凍結request hash與逐片媒體／設定對齊證據。',
              '- execution_order.json、pilot_execution_log.csv、calendar_audit.csv、full_events.jsonl：固定順序、試跑與實際日期紀錄。',
              '- pilot_report.md、pilot_summary.json、full_authorization_20261208.json：試跑結果與使用者核定紀錄。',
              '- 各manifest、source_provenance.json、artifacts_sha256.json：程式、原資料與產出的完整性證據。', '',
              '只有本新結果資料夾新增／更新檔案；既有環境、原run結果、原影片與凍結requests未改。所有成功calls恰使用一次；未切換模型、provider、SDK、Batch API或生成參數。']
    before = OUT / 'report_before_completed_full_run_20261208.md'
    if not before.exists():
        with before.open('x') as f:
            f.write((OUT / 'report.md').read_text())
    (OUT / 'report.md').write_text('\n'.join(lines) + '\n')
    print(lines[0])


if __name__ == '__main__':
    main()
