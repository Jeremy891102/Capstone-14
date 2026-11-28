#!/usr/bin/env python3
"""Offline check that every requested bool field predicts from the JSON colon token."""
import argparse
import gzip
import json
import sys
from pathlib import Path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("attn_dir", type=Path)
    ap.add_argument("rows", type=Path)
    ap.add_argument("runs_dir", type=Path)
    ap.add_argument("model", type=Path)
    ap.add_argument("probe_script", type=Path, help="qwen_attention_pred.py for answer_spans")
    args = ap.parse_args()
    sys.path.insert(0, str(args.probe_script.parent))
    from qwen_attention_pred import answer_spans
    from video_report.run_store import call_key
    from transformers import AutoProcessor

    types = {}
    for row in json.load(gzip.open(args.rows, "rt")):
        order, k, report, field, answer_type = row[:5]
        types[order, k, report, field] = answer_type

    tok = AutoProcessor.from_pretrained(str(args.model)).tokenizer
    checks = 0
    passed = 0
    missing = []
    by_file = {}
    for attn_path in sorted(args.attn_dir.glob("k32_*.jsonl")):
        name = attn_path.stem
        order = "rev" if "_rev_" in name else "fwd"
        k = "8" if name.endswith("k8") else "all"
        run_name = name[:-2] if name.endswith("_B") else name
        run_dir = args.runs_dir / run_name
        reqs = {
            obj["call_id"]: obj
            for obj in map(json.loads, (run_dir / "snapshot/requests.jsonl").read_text().splitlines())
        }
        seen = set()
        good = total = 0
        for line in attn_path.open():
            out = json.loads(line)
            call_id = out["call_id"]
            if call_id in seen:
                continue
            seen.add(call_id)
            req = reqs[call_id]
            key = call_key(call_id)
            state = json.loads((run_dir / "calls" / f"{key}.json").read_text())
            attempt = state["final_attempt"]
            response = json.loads((run_dir / f"responses/{key}/attempt-{attempt:04d}.json").read_text())
            text = response["response"]["text"]
            offsets = tok(text, add_special_tokens=False, return_offsets_mapping=True)["offset_mapping"]
            spans = answer_spans(text, req["field_ids"])
            token_ids = tok(text, add_special_tokens=False)["input_ids"]
            for field in req["field_ids"]:
                if types.get((order, k, out["report_id"], field)) != "bool":
                    continue
                span = spans.get(field)
                if span is None:
                    missing.append((name, call_id, field, "missing JSON value span"))
                    continue
                start, end = span
                positions = [i for i, (a, b) in enumerate(offsets) if a < end and b > start]
                if not positions or positions[0] == 0:
                    missing.append((name, call_id, field, "no predecessor token"))
                    continue
                decoded = tok.decode([int(token_ids[positions[0] - 1])])
                total += 1
                good += decoded.endswith(":")
        checks += total
        passed += good
        by_file[name] = (good, total)

    print(f"bool prediction-position delimiter check: {passed}/{checks} ({passed/checks:.2%})")
    for name, (good, total) in by_file.items():
        print(f"{name}: {good}/{total} ({good/total:.2%})")
    print(f"uncheckable fields: {len(missing)}")
    for item in missing[:10]:
        print("MISSING", *item)
    if missing or passed != checks or passed / checks < 0.99:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
