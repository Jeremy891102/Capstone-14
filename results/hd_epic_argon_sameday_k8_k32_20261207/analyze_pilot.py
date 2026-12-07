"""Analyze retained pilot responses against the exact original calls; no API calls."""
import csv
import json
from collections import defaultdict
from decimal import Decimal
from pathlib import Path

from pilot_common import identity, parse_result, usage

OUT = Path(__file__).resolve().parent
OLD_VIDEO = Path('/Users/jeremy/Documents/Codex/2026-10-06/git/outputs')
OLD_NOV = Path('/Users/jeremy/Documents/ChatGPT/Capstone/results/hd_epic_argon_novideo_batching_20261125')


def csv_save(name, data):
    if not data:
        return
    with (OUT / name).open('w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(data[0]), lineterminator='\n')
        w.writeheader()
        w.writerows(data)


def main():
    plan = json.loads((OUT / 'pilot_plan.json').read_text())
    old_fields = {(int(r['k']), r['report_id'], r['field_id']): r for r in csv.DictReader((OUT / 'baseline_per_field.csv').open())}
    calls, fields, groups = [], [], defaultdict(list)
    for index, row in enumerate(plan, 1):
        path = OUT / 'calls' / (identity(row) + '.json')
        if not path.exists():
            continue
        r = json.loads(path.read_text())
        assert r['actual_wire_sha256'] == row['proposed_wire_sha256']
        assert r['snapshot_sha256'] == row['snapshot_sha256']
        name = row['call_id'].replace('::', '__').replace('=', '-') + '.json'
        if row['condition'] == 'video':
            root = OLD_VIDEO / f"vertex_argon_full_size{row['k']}_20261028"
            evidence = root / 'evidence' if (root / 'evidence').exists() else OLD_VIDEO / 'vertex_backend_control_20261028/evidence' / root.name
            old = json.loads((evidence / 'calls' / name).read_text())
        else:
            old = json.loads((OLD_NOV / 'calls' / (f"k{row['k']}__" + name)).read_text())
        old_u = usage(old['raw_response']['usageMetadata'])
        old_predictions = parse_result(old['raw_response'], row['field_ids'])[1]
        current_u = r.get('usage', {})
        item = dict(sequence=index, condition=row['condition'], k=row['k'], call_id=row['call_id'],
                    report_id=row['report_id'], status=r['status'], valid=r.get('valid', False),
                    model_version=(r.get('raw_response') or {}).get('modelVersion'),
                    input_tokens=current_u.get('input_tokens'), cached_tokens=current_u.get('cached_tokens'),
                    output_tokens=current_u.get('output_tokens'), thinking_tokens=current_u.get('thinking_tokens'),
                    gross_usd=current_u.get('gross_usd'), api_latency_s=r['api_latency_s'],
                    implicit_cache_hit=bool(current_u.get('cached_tokens', 0)),
                    started_unix=r['started_unix'], finished_unix=r['finished_unix'],
                    expected_wire_sha256=row['proposed_wire_sha256'], actual_wire_sha256=r['actual_wire_sha256'],
                    wire_sha256_matches=True, old_input_tokens=old_u['input_tokens'],
                    old_cached_tokens=old_u['cached_tokens'], old_output_tokens=old_u['output_tokens'],
                    old_thinking_tokens=old_u['thinking_tokens'],
                    thinking_tokens_change=current_u.get('thinking_tokens', 0) - old_u['thinking_tokens'] if current_u else None,
                    old_gross_usd_at_current_rates=old_u['gross_usd'])
        calls.append(item)
        groups[row['condition'], row['k']].append(item)
        if r['status'] != 'succeeded':
            continue
        answer, predictions = parse_result(r['raw_response'], row['field_ids'])
        assert answer == r['answer'] and predictions == r['predictions'] and usage(r['raw_response']['usageMetadata']) == current_u
        for fid in row['field_ids']:
            b = old_fields[row['k'], row['report_id'], fid]
            old_prediction = b['old_video_prediction'] if row['condition'] == 'video' else b['old_no_video_prediction']
            assert old_prediction == old_predictions[fid]
            fields.append(dict(condition=row['condition'], k=row['k'], call_id=row['call_id'],
                               report_id=row['report_id'], field_id=fid, target=b['target'],
                               new_prediction=predictions[fid], old_prediction=old_prediction,
                               new_correct=int(predictions[fid] == b['target']), old_correct=int(old_prediction == b['target']),
                               answer_agrees=int(predictions[fid] == old_prediction)))
    assert len({(f['condition'], f['k'], f['report_id'], f['field_id']) for f in fields}) == len(fields)
    summaries = []
    for (condition, k), selected in sorted(groups.items()):
        fs = [f for f in fields if f['condition'] == condition and f['k'] == k]
        n = len(fs)
        sumval = lambda key: sum(c.get(key) or 0 for c in selected)
        summaries.append(dict(condition=condition, k=k, completed_calls=len(selected), valid_calls=sum(c['valid'] for c in selected),
                              targets=n, new_correct=sum(f['new_correct'] for f in fs), old_correct=sum(f['old_correct'] for f in fs),
                              new_accuracy_pct=100 * sum(f['new_correct'] for f in fs) / n if n else None,
                              old_accuracy_pct=100 * sum(f['old_correct'] for f in fs) / n if n else None,
                              accuracy_change_pp=100 * sum(f['new_correct'] - f['old_correct'] for f in fs) / n if n else None,
                              answer_agreement_pct=100 * sum(f['answer_agrees'] for f in fs) / n if n else None,
                              input_tokens=sumval('input_tokens'), cached_tokens=sumval('cached_tokens'),
                              output_tokens=sumval('output_tokens'), thinking_tokens=sumval('thinking_tokens'),
                              old_thinking_tokens=sumval('old_thinking_tokens'), thinking_tokens_change=sumval('thinking_tokens_change'),
                              gross_usd=sumval('gross_usd'), old_same_calls_gross_usd_at_current_rates=sumval('old_gross_usd_at_current_rates'),
                              implicit_cache_hit_calls=sum(c['implicit_cache_hit'] for c in selected),
                              total_api_latency_s=sumval('api_latency_s'),
                              projected_730_contribution_usd=sumval('gross_usd') / len(selected) * (292 if k == 8 else 73)))
    total_cost = sum(c['gross_usd'] or 0 for c in calls)
    old_cost = sum(c['old_gross_usd_at_current_rates'] for c in calls)
    summary = dict(phase='pilot_only', planned_calls=20, completed_calls=len(calls), succeeded=sum(c['valid'] for c in calls),
                   format_error_count=sum(not c['valid'] for c in calls), unknown_billing=sum(c['gross_usd'] is None for c in calls),
                   gross_usd=total_cost, old_same_calls_expected_gross_usd=old_cost,
                   cost_difference_usd=total_cost - old_cost, phase3_started=False, successful_pilot_retained=True,
                   model_versions=sorted({c['model_version'] for c in calls if c['model_version']}),
                   all_actual_wire_hashes_match=True, by_condition_k=summaries,
                   sample_scope='Two pilot videos only; not the full 73-video result or a test of the main conclusion.',
                   projected_730_usd_from_pilot=sum(g['projected_730_contribution_usd'] for g in summaries))
    for token in ['input', 'cached', 'output', 'thinking']:
        summary['total_' + token + '_tokens'] = sum(c[token + '_tokens'] or 0 for c in calls)
    exact = ((Decimal(summary['total_input_tokens'] - summary['total_cached_tokens']) * 4 +
              Decimal(summary['total_cached_tokens']) * Decimal('.2') +
              Decimal(summary['total_output_tokens'] + summary['total_thinking_tokens']) * 20) / 1000000)
    summary.update(gross_usd_exact_decimal=str(exact), budget_remaining_usd=float(Decimal(100) - exact),
                   projected_remaining_710_usd=summary['projected_730_usd_from_pilot'] - float(exact),
                   elapsed_collection_s=max(c['finished_unix'] for c in calls) - min(c['started_unix'] for c in calls) if calls else None)
    csv_save('pilot_per_call.csv', calls)
    csv_save('pilot_per_field.csv', fields)
    csv_save('pilot_comparison.csv', summaries)
    csv_save('pilot_execution_log.csv', [{key: c[key] for key in ['sequence', 'condition', 'k', 'call_id', 'report_id', 'started_unix', 'finished_unix', 'api_latency_s', 'status']} for c in calls])
    (OUT / 'pilot_summary.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2) + '\n')
    text = [f"試跑完成 {len(calls)}/20 calls、格式有效 {summary['succeeded']}/{len(calls)}；未抵扣費用 US${total_cost:.6f}。第3步未啟動，成功結果將沿用，不重跑。", '', '# 20-call 試跑報告', '',
            '兩部影片 hdepic-dense-035、hdepic-dense-024，seed20261027。每部依序 video k8×4 → video k32×1 → no-video k8×4 → no-video k32×1。全部實際送出完整body hash與預期一致。每個條件×k最多64題；下表僅代表這兩部影片，不能推論73部正式結果或主結論。', '',
            '## 格式、tokens、費用與延遲', '',
            '| 序號 | 條件 | k | call_id | input | cached | output | thinking | 未抵扣 US$ | 延遲秒 | implicit cache | 格式 |',
            '| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |']
    for c in calls:
        text.append('| ' + ' | '.join([str(c['sequence']), c['condition'], str(c['k']), c['call_id'], str(c['input_tokens']), str(c['cached_tokens']), str(c['output_tokens']), str(c['thinking_tokens']), f"{c['gross_usd']:.6f}" if c['gross_usd'] is not None else '未知', f"{c['api_latency_s']:.3f}", '命中' if c['implicit_cache_hit'] else '未命中', '有效' if c['valid'] else '失敗']) + ' |')
    text += ['', 'output為可見答案，不含thinking；費用已將兩者加總一次。request未設定explicit cachedContent，故cached tokens>0視為implicit cache命中。', '',
             '## 與原 run 的逐題比較', '', '| 條件 | k | 題數 | 新準確率 % | 舊準確率 % | 新−舊 pp | 答案一致率 % | 新 thinking tokens | 舊 thinking tokens | 差值 |',
             '| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |']
    for g in summaries:
        text.append('| ' + ' | '.join([g['condition'], str(g['k']), str(g['targets'])] + [f"{g[key]:.3f}" if g[key] is not None else '未知' for key in ['new_accuracy_pct', 'old_accuracy_pct', 'accuracy_change_pp', 'answer_agreement_pct']] + [str(g[key]) for key in ['thinking_tokens', 'old_thinking_tokens', 'thinking_tokens_change']]) + ' |')
    text += ['', f'相同20個原calls按今日費率推估US${old_cost:.6f}；本次差US${total_cost - old_cost:+.6f}。全730calls按本試跑分條件×k平均成本外推約US${summary["projected_730_usd_from_pilot"]:.3f}，僅兩部影片，受影片長度、thinking與cache差異影響；不是保證或帳單。原730calls歷史估算未抵扣$44.993701（原cache命中量）／$68.690824（無cache）。', '',
             '原始回應在calls/*.json；逐題答案、逐call tokens/費用/延遲、執行時間與hash見pilot_per_field.csv、pilot_per_call.csv及pilot_execution_log.csv。正式73影片的bootstrap、漂移CI與rescue分析尚未執行，須完成其餘71部後計算。']
    (OUT / 'pilot_report.md').write_text('\n'.join(text) + '\n')
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
