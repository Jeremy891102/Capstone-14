"""Offline evidence audit only. No model client, credentials, or network calls."""
import ast
import copy
import csv
import hashlib
import json
import subprocess
from collections import Counter
from pathlib import Path

OUT = Path(__file__).resolve().parent
CAPSTONE = Path('/Users/jeremy/Documents/ChatGPT/Capstone')
SOURCES = Path('/Users/jeremy/Documents/Codex/2026-10-06/git/outputs')
NOV = CAPSTONE / 'results/hd_epic_argon_novideo_batching_20261125'
REPO = OUT.parents[1]
URL = 'https://aiplatform.googleapis.com/v1/projects/663601952811/locations/global/publishers/google/models/gemini-4-argon:generateContent'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def digest(obj):
    # Preserve the historical snapshot hash convention exactly.
    return sha(json.dumps(obj, sort_keys=True).encode())


def rows(path):
    return [json.loads(s) for s in path.read_text().splitlines() if s.strip()]


def save_json(name, value):
    (OUT / name).write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n')


def save_csv(name, data):
    with (OUT / name).open('w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(data[0]), lineterminator='\n')
        w.writeheader()
        w.writerows(data)


def main():
    provenance, checks, hashes, planned, fields, media, costs = [], [], [], [], [], {}, []
    remote_path = OUT / 'remote_readonly_audit_result_attempt3.json'
    remote = json.loads(remote_path.read_text()) if remote_path.exists() and remote_path.stat().st_size else None
    remote_media = {m['report_id']: m for m in remote['media']} if remote else {}
    remote_calls = {(c['k'], c['call_id']): c for c in remote['calls']} if remote else {}
    authorization_path = OUT / 'pilot_authorization.json'
    accepted = authorization_path.exists() and json.loads(authorization_path.read_text()).get('original_runtime_backend_defaults_revision_wire_capture_limits_accepted') is True
    actual = [json.loads(f.read_text()) for f in (OUT / 'calls').glob('*.json')]
    actual_spend = sum(r.get('usage', {}).get('gross_usd', 0) for r in actual)
    def source(path):
        provenance.append({'path': str(path), 'sha256': sha(path.read_bytes())})

    def check(condition, k, item, old, new, status='相同', evidence=''):
        def fmt(x):
            return x if isinstance(x, str) else json.dumps(x, ensure_ascii=False, sort_keys=True)
        checks.append(dict(condition=condition, k=k, item=item, original=fmt(old), proposed=fmt(new), status=status, evidence=evidence))

    manifest = json.loads((NOV / 'inputs/manifest.json').read_text())
    if remote:
        source(remote_path)
    source(NOV / 'inputs/manifest.json')
    expected_gen = {'maxOutputTokens': 32768, 'thinkingConfig': {'thinkingLevel': 'MEDIUM'}, 'responseMimeType': 'application/json'}
    canonical_path = SOURCES / 'e5_all_v2_20261020/canonical_media_manifest.json'
    canonical = json.loads(canonical_path.read_text())
    source(canonical_path)
    all_cohorts = []
    for k, count in [(8, 292), (32, 73)]:
        root = SOURCES / f'vertex_argon_full_size{k}_20261028'
        evidence = root / 'evidence' if (root / 'evidence').exists() else SOURCES / 'vertex_backend_control_20261028/evidence' / root.name
        plan = json.loads((evidence / 'plan.json').read_text())
        for p in [root / 'full.py', root / 'pilot_adapter.py', root / 'inputs/requests.jsonl', root / 'per_field.csv', root / 'per_call.csv', root / 'experiment.log', evidence / 'plan.json', evidence / 'equivalence_audit.json']:
            source(p)
        original = rows(root / 'inputs/requests.jsonl')
        nofile = NOV / f'inputs/k{k}.jsonl'
        no = rows(nofile)
        source(nofile)
        assert sha(nofile.read_bytes()) == manifest['files_sha256'][f'k{k}.jsonl']
        published = subprocess.check_output(['git', 'show', f'codex/hd-epic-argon-novideo-20261125:results/hd_epic_argon_novideo_batching_20261125/inputs/k{k}.jsonl'], cwd=REPO)
        assert published == nofile.read_bytes(), 'Local no-video input differs from requested baseline branch'
        assert sha((root / 'inputs/requests.jsonl').read_bytes()) == plan['requests_sha256']
        assert sha((root / 'full.py').read_bytes()) == plan['runner_sha256']
        assert sha((root / 'pilot_adapter.py').read_bytes()) == plan['adapter_sha256']
        for p in [root / 'inputs/requests.jsonl', root / 'full.py']:
            assert sha(p.read_bytes()) == manifest['source_files_sha256'][str(p)]
        tree = ast.parse((root / 'full.py').read_text())
        fn = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'snapshot_for')
        ns = {}
        exec(compile(ast.Module(body=[fn], type_ignores=[]), str(root / 'full.py'), 'exec'), ns)
        assert len(original) == len(no) == count
        cohorts = set()
        versions = {'video': set(), 'no_video': set()}
        totals = {c: Counter() for c in versions}
        for i, (v, n) in enumerate(zip(original, no)):
            r = v['request']
            snap = ns['snapshot_for'](v)
            without = copy.deepcopy(snap)
            without['contents'][0]['parts'] = [p for p in without['contents'][0]['parts'] if 'inlineData' not in p]
            assert without == n['body'], 'Conditions differ beyond media'
            assert digest(snap) == plan['snapshot_sha256'][i] == n['video_body_sha256']
            assert digest(v) == n['source_row_sha256']
            assert digest(n['body']) == n['body_sha256']
            assert r['call_id'] == n['call_id'] and r['field_ids'] == n['field_ids']
            assert snap['generationConfig'] == n['body']['generationConfig'] == expected_gen
            clip = v['canonical_clip']
            canon = canonical[r['report_id']]
            assert all(clip[key] == canon[key] for key in ['clip_path', 'clip_sha256', 'clip_bytes'])
            assert r['videos'] == canon['frozen_request']['videos']
            media[r['report_id']] = dict(report_id=r['report_id'], original_sha256=clip['clip_sha256'], proposed_sha256=clip['clip_sha256'], bytes=clip['clip_bytes'], fps=canon['fps'], height=canon['height'], width='原 run 無紀錄（本次檢視的凍結 manifest）', audio=False, start_s=canon['start_s'], end_s=canon['end_s'], clip_path=clip['clip_path'], local_frozen_path_exists=Path(clip['clip_path']).is_file(), new_bytes_verified=False)
            if remote:
                m = remote_media[r['report_id']]
                assert m['sha256'] == clip['clip_sha256'] and m['bytes'] == clip['clip_bytes']
                assert m['height'] == 480 and m['fps'] == 2 and m['audio_streams'] == 0
                assert remote_calls[k, r['call_id']]['snapshot_sha256'] == digest(snap)
                media[r['report_id']].update(width=m['width'], new_bytes_verified=True)
            name = r['call_id'].replace('::', '__').replace('=', '-') + '.json'
            vr_path = evidence / 'calls' / name
            nr_path = NOV / 'calls' / (f'k{k}__' + name)
            vr, nr = json.loads(vr_path.read_text()), json.loads(nr_path.read_text())
            source(vr_path)
            source(nr_path)
            assert vr['status'] == nr['status'] == 'succeeded'
            assert vr['source_request'] == r and vr['canonical_clip'] == clip
            assert vr['wire_input'] == {'method': 'POST', 'url': URL, 'body': snap}
            assert vr['input_sha256'] == digest(snap)
            assert nr['request'] == n and nr['input_sha256'] == n['body_sha256'] and nr['wire_url'] == URL
            for condition, body, rec, path in [('video', snap, vr, vr_path), ('no_video', n['body'], nr, nr_path)]:
                versions[condition].add(rec['raw_response']['modelVersion'])
                u = rec['raw_response']['usageMetadata']
                prompt, answer, think, cache = [u.get(key, 0) for key in ['promptTokenCount', 'candidatesTokenCount', 'thoughtsTokenCount', 'cachedContentTokenCount']]
                assert all(type(x) is int and x >= 0 for x in [prompt, answer, think, cache]) and cache <= prompt
                totals[condition].update(input_tokens=prompt, cached_tokens=cache, output_tokens=answer, thinking_tokens=think)
                encoded = json.dumps(body).encode()
                wire_hash = sha(encoded) if condition == 'no_video' else remote_calls[k, r['call_id']]['reconstructed_wire_sha256'] if remote else ''
                hashes.append(dict(condition=condition, k=k, call_id=r['call_id'], report_id=r['report_id'], field_ids=json.dumps(r['field_ids']), system_prompt_sha256=sha(r['system'].encode()), user_prompt_sha256=sha(r['user'].encode()), full_text_parts_sha256=digest([p['text'] for c in body['contents'] for p in c['parts'] if 'text' in p]), original_snapshot_sha256=digest(body), proposed_snapshot_sha256=digest(body), snapshot_equal=True, recorded_original_wire_body_sha256='', reconstructed_original_wire_body_sha256=wire_hash, proposed_wire_body_sha256=wire_hash, wire_hash_basis=('原影片bytes＋原Azure目前httpx重建；不是歷史封包hash' if remote else '原 run 無紀錄；保存的是媒體脫敏快照，非 HTTP body') if condition == 'video' else '由原 urllib json.dumps(body).encode() 重建；未保存原封包', source_record=str(path)))
                planned.append(dict(condition=condition, k=k, call_id=r['call_id'], report_id=r['report_id'], field_ids=r['field_ids'], endpoint=URL, body_kind='media_redacted_snapshot_NOT_SENDABLE' if condition == 'video' else 'complete_body', body=body, snapshot_sha256=digest(body), proposed_wire_sha256=wire_hash, executed=False))
            vp = {f['field_id']: f['prediction'] for f in vr['field_scores']}
            ngt = {f['field_id']: f['target'] for f in vr['field_scores']}
            for position, fid in enumerate(r['field_ids'], 1):
                assert (r['report_id'], fid) not in cohorts
                cohorts.add((r['report_id'], fid))
                fields.append(dict(k=k, call_id=r['call_id'], report_id=r['report_id'], position=position, field_id=fid, target=ngt[fid], old_video_prediction=vp[fid], old_no_video_prediction=nr['predictions'][fid]))
        assert len(cohorts) == 2336 and len({a for a, b in cohorts}) == 73
        all_cohorts.append(cohorts)
        for condition in versions:
            assert versions[condition] == {'gemini-4-argon'}
            check(condition, k, 'model ID / response modelVersion', 'gemini-4-argon / gemini-4-argon', '相同 ID；回應版本待實測', evidence='每一筆原始回應已核對；無固定 revision 證據')
            check(condition, k, '不可變模型 revision', '原 run 無紀錄', '不新增 revision；是否接受無法證明權重固定待確認', '原 run 無紀錄')
            check(condition, k, 'endpoint', URL, URL)
            check(condition, k, 'region / API', 'Global / POST generateContent（非 Batch API）', '原樣沿用')
            client = 'httpx；未使用 Google SDK' if condition == 'video' else 'urllib.request（Python 標準函式庫）；未使用 Google SDK'
            check(condition, k, 'SDK / HTTP client', client, client)
            proposed_runtime = ('待確認：原 Azure .venv；Python ' + remote['python'] + '；httpx ' + remote['packages']['httpx']['version']) if remote and condition == 'video' else '待確認：原11/25本機 /usr/bin/python3 現為3.9.6；urllib.request；未安裝新套件' if remote else '待恢復原環境版本後再決定，不採用本機版本'
            if accepted:
                proposed_runtime = proposed_runtime.replace('待確認：', '已核定：')
            check(condition, k, 'HTTP client / Python 版本', '原 Argon 執行時無凍結紀錄；較早10/16 Azure為Python3.12.3/httpx0.28.1', proposed_runtime, '原 run 無紀錄')
            for item, old in [('thinking level', 'MEDIUM'), ('max output tokens', 32768), ('response MIME type', 'application/json')]:
                check(condition, k, item, old, old)
            for item in ['temperature', 'top_p', 'top_k', 'seed', 'candidate count', 'stop sequences', 'response schema', 'safety settings', 'media resolution 參數']:
                check(condition, k, item + '（request）', '省略，原完整 body 可證', '省略；不補值')
            check(condition, k, '省略參數的服務端有效預設值', '原 run 無紀錄', '繼續省略僅能保證 request 相同，不能證明服務端預設未變；待確認', '原 run 無紀錄')
            check(condition, k, 'system / user SHA256、call_id、題目／選項／順序', f'{count} calls 已逐筆核對', '逐筆原樣複製；見 request_hashes.csv / proposed_requests.jsonl')
            check(condition, k, '完整 request 快照 SHA256', f'{count} 筆對上原 input_sha256 與 manifest', f'{count} 筆相同（影片為脫敏快照）')
            check(condition, k, '原實際 HTTP body bytes SHA256', '原 run 未保存實際 HTTP bytes hash', '730筆完整body hash已重建；原捕捉封包仍無紀錄' if remote else '無影片可由原序列化方式重建；影片須取得原 bytes；不得以 snapshot hash 代替', '原 run 無紀錄')
            if condition == 'video':
                check(condition, k, '影片 SHA256／bytes（凍結 manifest）', '73 個 SHA256／byte count', '完全沿用；見 media_audit.csv')
                check(condition, k, '影片檔案可用性（非已知內容差異）', '原執行主機可讀且已驗 SHA256', '原Azure主機73部原檔全部SHA256/bytes通過，不需複製或重編碼' if remote else '本機凍結路徑不存在，尚未驗證；只允許取回 SHA 相同原檔，不重編碼', '相同' if remote else '不同', '已只讀驗證原主機' if remote else '執行位置的檔案可用性不同；未宣稱影片 bytes 已不同；尚未查遠端')
                check(condition, k, '影片 fps／height／window／audio', '2 fps / height 480 / 每片 start_s,end_s / 無音訊', '原樣沿用；原檔73部SHA/bytes/2fps/480×480/無音軌全部通過' if remote else '原樣沿用，尚未以實際檔案驗證')
                check(condition, k, '影片完整解析度（width×height）', '480×480（SHA相同的原檔已恢復並只讀檢查）' if remote else '原 run 無紀錄 width；height=480', '480×480；原 bundled FFmpeg 7.0.2只讀檢查；2fps；無音軌' if remote else '取得原檔後只讀 ffprobe，不改檔；待確認', '相同' if remote else '原 run 無紀錄')
                check(condition, k, '影片位置／傳送方式', 'contents[0].parts[1] / inlineData video/mp4 base64', '原樣沿用')
            else:
                check(condition, k, '影片全部項目', '無影片；仍保留兩段原文 text（含 Video head_cam 前綴）', '原樣沿用；不刪改前綴')
            t = totals[condition]
            gross_cache = ((t['input_tokens'] - t['cached_tokens']) * 4 + t['cached_tokens'] * .2 + (t['output_tokens'] + t['thinking_tokens']) * 20) / 1e6
            gross_none = (t['input_tokens'] * 4 + (t['output_tokens'] + t['thinking_tokens']) * 20) / 1e6
            costs.append(dict(condition=condition, k=k, calls=count, **t, gross_historical_cache_usd=gross_cache, hypothetical_50pct_credit_historical_cache_usd=gross_cache / 2, gross_no_cache_usd=gross_none, hypothetical_50pct_credit_no_cache_usd=gross_none / 2))
    assert all_cohorts[0] == all_cohorts[1]
    assert len(hashes) == len(planned) == 730 and len(media) == 73
    assert len(fields) == 4672
    if accepted:
        for item in checks:
            item['user_resolution'] = '2026-12-07 已接受歷史證據限制，准20-call試跑；第3步未授權' if item['status'] == '原 run 無紀錄' else '沿用原設定／原檔'
    save_csv('alignment_audit.csv', checks)
    save_csv('request_hashes.csv', hashes)
    save_csv('media_audit.csv', list(media.values()))
    save_csv('baseline_per_field.csv', fields)
    save_csv('cost_estimate.csv', costs)
    save_json('source_provenance.json', provenance)
    with (OUT / 'proposed_requests.jsonl').open('w') as f:
        for r in planned:
            f.write(json.dumps(r, ensure_ascii=False) + '\n')
    total = {key: sum(c[key] for c in costs) for key in costs[0] if key not in ['condition', 'k']}
    save_json('audit_status.json', dict(status='pilot_completed_waiting_for_phase3_confirmation' if len(actual) == 20 and all(r['status'] == 'succeeded' for r in actual) else 'stopped_before_pilot_missing_historical_evidence', model_api_calls=len(actual), new_spend_usd=actual_spend, snapshot_matches=730, calls=730, videos=73, targets_per_condition_k=2336, condition_body_comparison='exactly one inlineData part removed; all other JSON values identical', status_counts=dict(Counter(c['status'] for c in checks)), missing_local_media=sum(not m['local_frozen_path_exists'] for m in media.values()), verified_original_media_on_azure=len(remote_media), reconstructed_video_wire_hashes=len(remote_calls), costs_total=total, phase2_started=bool(actual), runtime_limits_accepted=accepted, phase3_authorized=False, proposed_execution_order='execution_order.json; seed20261027; pilot035/024' if accepted else 'NOT_FROZEN: stopped at step 0; no pilot videos selected', source_branch='codex/hd-epic-argon-novideo-20261125'))
    print(json.dumps({'hash_rows': len(hashes), 'media_rows': len(media), 'status_counts': dict(Counter(c['status'] for c in checks)), 'costs': costs, 'total': total}, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
