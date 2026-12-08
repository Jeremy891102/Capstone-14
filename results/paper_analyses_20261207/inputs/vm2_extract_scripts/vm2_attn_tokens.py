"""Read-only, CPU-only: re-tokenize the saved Qwen3-VL-32B CC4D responses that the attention probe scored and count,
for each field's predicting positions, how many response tokens precede them (the 'earlier answers' region).
Same span/position rules as scripts/qwen_attention.py (answer_spans, query_positions). Writes gzipped JSON to stdout."""
import glob, gzip, json, os, sys
from tokenizers import Tokenizer
tok = Tokenizer.from_file(os.path.expanduser("~/models/Qwen3-VL-32B-Instruct/tokenizer.json"))


def answer_spans(text, field_ids):
    dec = json.JSONDecoder(); spans = {}
    for f in field_ids:
        key = text.find(json.dumps(f))
        if key < 0:
            continue
        start = text.index(":", key + len(json.dumps(f))) + 1
        while text[start].isspace():
            start += 1
        try:
            _, end = dec.raw_decode(text, start)
        except json.JSONDecodeError:
            continue
        spans[f] = (start, end)
    return spans


out = []
for run in ("k32_fwd_k8", "k32_fwd_kall", "k32_rev_kall"):
    r = os.path.expanduser(f"~/cc4d_run/runs_qwen32/{run}")
    for p in sorted(glob.glob(f"{r}/calls/*.json")):
        c = json.load(open(p))
        n = c["final_attempt"]
        a = [x for x in c["attempts"] if x["attempt"] == n][0]
        text = json.load(open(f"{r}/{a['response_file']}"))["response"]["text"]
        enc = tok.encode(text, add_special_tokens=False)
        offs = enc.offsets
        spans = answer_spans(text, c["field_ids"])
        vpos = {f: [i for i, (x, y) in enumerate(offs) if x < e and y > s] for f, (s, e) in spans.items()}
        for i, f in enumerate(c["field_ids"]):
            if not vpos.get(f):
                continue
            pred = [q - 1 for q in vpos[f]]
            # tokens of earlier answer values (fields whose value tokens all precede the first predicting position)
            earlier = [g for g in c["field_ids"][:i] if vpos.get(g) and max(vpos[g]) < pred[0]]
            out.append(dict(run=run, call_id=c["call_id"], report_id=c["report_id"], field_id=f, index=i,
                            response_tokens=len(offs), pred_positions=pred, value_positions=vpos[f],
                            earlier_value_tokens=sum(len(vpos[g]) for g in earlier), earlier_fields=len(earlier)))
sys.stdout.buffer.write(gzip.compress(json.dumps(out).encode()))
