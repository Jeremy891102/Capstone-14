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
    lines = [f'逐影片同時段配對重跑（整批跨12/7–12/9）的k=8→32影片增益變化為 {ci(*primary, signed=True)} pp；{verdict}。', '',
             '# HD-EPIC Argon k=8／32 配對同時段重跑', '',
             '完整730/730主樣本calls，73影片×32題＝2,336個共同localization targets／條件／k；保留20筆試跑，不重跑。實際745次模型嘗試：744筆成功回應（含時間中斷後重收前的14筆），1筆逾時usage未知。僅使用Vertex Global gemini-4-argon一般線上generateContent，thinkingLevel=MEDIUM。', '',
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
              '試跑兩部在12/7，依原規則保留；62部配對在12/8完成，004與其餘8部在12/9接續後完成。因此不能宣稱全部730calls都在同一曆日，但兩條件在各日期使用相同影片與題目，沒有原先「有影片在10月、無影片在11月」的條件與日期混淆。', '',
              '完整影片順序以seed20261027打亂並凍結於execution_order.json。每部依序有影片k8×4→有影片k32×1→無影片k8×4→無影片k32×1；不並行。試跑20筆計入正式結果。12/8首次啟動遭SSH在認證前Connection refused，未送模型API；恢復後按覆核紀錄接續，未回填午夜時間。', '']
    calls = rows('per_call.csv')
    date_counts = defaultdict(lambda: [0, 0])
    for r in calls:
        counts = date_counts[r['date_eastern'], r['condition'], int(r['k'])]
        counts[0] += 1
        counts[1] += int(r['k'])
    table(lines, ['東岸日期', '條件', 'k', 'calls', '題目數'], [[*key, *value] for key, value in sorted(date_counts.items())])
    lines += ['### 058休眠中斷與完整區塊重收', '',
              '12/8 12:20:04系統發生Clamshell Sleep；12:20:05開始的058無影片k32原180秒呼叫未收到HTTP回應或usage，wall時間跨休眠至13:10:44。15:26開蓋恢復後覆核。為避免該片兩條件相隔數小時，保留原9筆成功與1筆timeout原檔，另將058全部10個完全相同request重收一次；主樣本固定選擇完整連續的attempt_2，並非依答案或準確率挑選，決策與程式均在新回應前保存。另有004因跨日配對中斷而整組重收，詳下；20筆pilot不重跑。', '',
              '原058回應位於calls/；重收位於block_retries/hdepic-dense-058/attempt_2/。所有紀錄均保留，原9筆成功費用仍計入總額，逾時費用未知而不當作零；保守預留US$4.849664。原HTTP client／180與900秒timeout、模型與generationConfig完全不變，API呼叫AST與wire hash均核對。收集期間只以caffeinate -i暫時防閒置睡眠，未修改永久電源偏好或既有環境。', '']
    lines += ['### 004程序中斷、回應回收與配對重收', '', '12/8本機收集程序消失，原因未確認，不能直接歸因休眠；004原5筆有影片其實已在Azure完成，但最後3筆未傳回本機。12/9 SSH恢復後，先只讀回收660個遠端call/start檔，所有既有檔逐bytes一致，沒有重送這3筆。因004無影片尚未送出，為使同片兩條件連續同日，於看完整效果前固定將004完整10-call區塊重收至block_retries/hdepic-dense-004/attempt_2/，原5筆成功費用US$0.4384312與原檔保留。決策、來源hash與程式在新回應前凍結於delivery_interruption_review_20261209.json及full_manifest_after_delivery_20261209.json。004與058合計14筆未選入主分析的成功回應仍全數計費；未更改模型、request、SDK或180/900秒timeout。續跑採與tool host分離的本機程序、暫時caffeinate -i，不修改既有環境。', '']
    secondary_path = OUT / 'same_calendar_day_sensitivity.json'
    if secondary_path.exists():
        secondary = json.loads(secondary_path.read_text())
        lines += ['### 嚴格12/8單日敏感度（預先聲明的次要分析）', '',
                  '主分析保留全部73部／2,336題不變。此處只看12/8完成的62部／1,984題，old亦限制完全相同62部；使用另一套62影片×10,000共用抽樣索引、seed20261027。原71部12/8計畫因中斷而無法完成，原聲明保留；12/9在新回應與完整效果分析前，按已完成日期固定62部子集，見calendar_sensitivity_amendment_20261209.json。', '',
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
    lines += ['四個條件的新減舊準確率配對95% CI皆包含0；逐題答案一致率僅54.07%至80.09%，因此不能把未檢出準確率差異解讀為輸出完全穩定。主增益變化的新減舊為+3.125 pp，CI包含0；這不構成兩次效果完全相同的證明。', '']
    lines += ['## 救回比例', '', '定義：該k無影片答錯的題目中，有影片答對的比例。bootstrap每次先加總抽樣影片的分子、分母，再取比值；不平均各影片比例。', '']
    table(lines, ['run', 'k', '無影片答錯題數', '影片救回題數', '救回比例 %（95%CI）'],
          [[r['stage'], r['k'], r['no_video_wrong'], r['rescued'], ci(r['rescue_pct'], r['ci_low'], r['ci_high'])] for r in rows('rescue_rates.csv')])
    table(lines, ['k', '新−舊救回比例 pp（配對95%CI）'], [[r['k'], ci(r['new_minus_old_pp'], r['ci_low'], r['ci_high'], True)] for r in rows('rescue_drift.csv')])
    lines += ['舊救回比例與hd_epic_video_gain_followups逐項重現：k8為60.9355 [57.3902,64.4932]%，k32為53.2003 [50.1362,56.3476]%。舊增益變化及救回CI的重現檢查、與原122B分析抽樣索引完全相同的檢查均已通過，見analysis_baseline_check.json。', '',
              '## Tokens與費用', '',
              '12/7、12/8及12/9重讀[Google官方價格頁](https://cloud.google.com/model-garden/pricing)：Standard／Global每百萬tokens input US$4、cached input US$0.20、output含thinking US$20。以下為744個成功回應的已知usage按官方價估算，非帳單；逾時1筆usage不明，不以零填入其tokens／費用。可見output與thinking只加總一次，cached為input子集。', '']
    actual = rows('cost_actual.csv')
    table(lines, ['條件', 'k', '實際嘗試', '主樣本calls', 'usage未知', 'input已知', 'cached已知', 'output已知', 'thinking已知', '已知 US$', '未知預留 US$'],
          [[r['condition'], r['k'], r['calls'], r['primary_calls'], r['unknown_usage_attempts'], r['input_tokens'], r['cached_tokens'], r['output_tokens'], r['thinking_tokens'], f"{float(r['gross_usd']):.6f}", f"{float(r['unknown_billing_reserve_usd']):.6f}"] for r in actual])
    original = rows('cost_estimate.csv')
    estimated = sum(float(r['gross_historical_cache_usd']) for r in original)
    no_cache = sum(float(r['gross_no_cache_usd']) for r in original)
    pilot = json.loads((OUT / 'pilot_summary.json').read_text())
    lines += [f'累計已知未抵扣用量估算 **US${float(s["gross_usd"]):.6f}**（包含試跑US$1.4239748及未選入主樣本的14筆成功回應US${float(s["superseded_gross_usd"]):.6f}）；另有1筆timeout未知費用，預留US${float(s["unknown_billing_reserve_usd"]):.6f}，保守總額上界 **US${float(s["gross_budget_envelope_usd"]):.6f}**，未超過US$100。格式錯誤{s["format_errors"]}；傳輸逾時1次，沒有把未知計費當成零。', '',
              f'730筆主樣本本身US${float(s["primary_gross_usd"]):.6f}。同範圍的原token估算（沿用原cache命中量）US${estimated:.6f}，假設50%抵扣US${estimated/2:.6f}；無cache US${no_cache:.6f}，假設抵扣US${no_cache/2:.6f}。50%抵扣僅為情境，不代表目前帳戶資格。兩片pilot曾外推全730calls約US${pilot["projected_730_usd_from_pilot"]:.3f}；主樣本費用與原cache估算差US${float(s["primary_gross_usd"])-estimated:+.6f}。額外重收／未知費用另列，不混入此730筆估算比較。', '',
              '## 產出與驗證', '',
              '- per_field.csv：四條件共9,344筆新舊逐題配對、準確性與一致性。',
              '- per_call.csv：730筆主樣本tokens、費用、延遲、日期、implicit cache與實際／預期wire hashes；attempts_per_call.csv保留全部745嘗試與計費範圍。',
              '- accuracy_and_gain.csv、k_changes.csv、drift.csv、gain_change_drift.csv：主結果與新舊配對差。',
              '- rescue_rates.csv、rescue_drift.csv、per_video.csv、bootstrap_indices.npy：救回比例與可重現影片層級統計。',
              '- calls/、attempts/、full_raw_response_hashes.json：原始回應、開始紀錄與hash。',
              '- request_hashes.csv、media_audit.csv、alignment_audit.csv：730筆凍結request hash與逐片媒體／設定對齊證據。',
              '- execution_order.json、pilot_execution_log.csv、calendar_audit.csv、full_events.jsonl：固定順序、試跑與實際日期紀錄。',
              '- pilot_report.md、pilot_summary.json、full_authorization_20261208.json：試跑結果與使用者核定紀錄。',
              '- 各manifest、source_provenance.json、artifacts_sha256.json：程式、原資料與產出的完整性證據。', '',
              '獨立離線核對通過：730個主樣本wire SHA、9,344筆raw JSON直接評分、745個attempt的Decimal計費、744個成功回應的prompt/output/thinking token總和、原751份source hashes及20個pilot raw hashes、直接逐次計算10,000組bootstrap主結果。Azure375個call與375個start檔全部與本機逐bytes一致；每片10call收集窗口最長268.943秒（約4分29秒），73片均同日完成兩條件。見completion_audit.json及remote_final_receipts_20261209.json。', '',
              '所有原run結果、原影片、凍結requests與生成環境未改，沒有刪檔。主樣本每個預定case恰使用一次；058與004因時間中斷而整組重收的舊14成功也完整保留並計費，不宣稱沒有重複嘗試。20筆pilot不重跑；未切換模型、provider、SDK、Batch API或生成參數。']
    before = OUT / 'report_before_completed_full_run_20261208.md'
    if not before.exists():
        with before.open('x') as f:
            f.write((OUT / 'report.md').read_text())
    (OUT / 'report.md').write_text('\n'.join(lines) + '\n')
    print(lines[0])


if __name__ == '__main__':
    main()
