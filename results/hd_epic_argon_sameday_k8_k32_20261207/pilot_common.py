"""Frozen pilot validation and gross-cost accounting; no transport here."""
import hashlib
import json
import math
from pathlib import Path

MODEL = 'gemini-4-argon'
URL = 'https://aiplatform.googleapis.com/v1/projects/663601952811/locations/global/publishers/google/models/gemini-4-argon:generateContent'
RESERVE_USD = (1048576 * 4 + 32768 * 20) / 1e6


def sha(data):
    return hashlib.sha256(data).hexdigest()


def digest(obj):
    return sha(json.dumps(obj, sort_keys=True).encode())


def verify_wire(expected, data):
    if not isinstance(expected, str) or len(expected) != 64 or sha(data) != expected:
        raise ValueError('Complete request body SHA256 mismatch; do not send')


def usage(raw):
    if not isinstance(raw, dict):
        raise ValueError('Missing usageMetadata; billing unknown')
    values = [raw.get('promptTokenCount'), raw.get('cachedContentTokenCount', 0),
              raw.get('candidatesTokenCount'), raw.get('thoughtsTokenCount', 0)]
    if any(type(v) is not int or v < 0 for v in values):
        raise ValueError('Missing or invalid usage; billing unknown')
    prompt, cache, answer, thinking = values
    if prompt <= 0 or answer <= 0 or cache > prompt:
        raise ValueError('Invalid usage breakdown')
    return dict(input_tokens=prompt, cached_tokens=cache, output_tokens=answer,
                thinking_tokens=thinking, output_including_thinking=answer + thinking,
                gross_usd=((prompt - cache) * 4 + cache * .2 + (answer + thinking) * 20) / 1e6)


def budget_ok(records, budget=100):
    spent = 0.0
    for r in records:
        cost = r.get('usage', {}).get('gross_usd')
        if r.get('status') != 'succeeded' or type(cost) not in (int, float) or not math.isfinite(cost) or cost < 0:
            raise ValueError('Failed/uncertain call or unknown billing; manual review required')
        spent += cost
    return spent < budget and spent + RESERVE_USD <= budget


def parse_result(raw, ids):
    if raw.get('modelVersion') != MODEL:
        raise ValueError('Unexpected response modelVersion')
    candidates = raw.get('candidates', [])
    if len(candidates) != 1 or candidates[0].get('finishReason') != 'STOP':
        raise ValueError('Missing/ambiguous candidate or non-STOP output')
    text = ''.join(p.get('text', '') for p in candidates[0].get('content', {}).get('parts', []) if not p.get('thought'))
    def unique(pairs):
        result = {}
        for k, v in pairs:
            if k in result:
                raise ValueError('Duplicate answer key')
            result[k] = v
        return result
    predictions = json.loads(text, object_pairs_hook=unique)
    if not isinstance(predictions, dict) or set(predictions) != set(ids):
        raise ValueError('Answer keys differ from requested fields')
    if any(type(v) is not str or len(v) != 1 or v not in 'ABCDE' for v in predictions.values()):
        raise ValueError('Answers must be one A-E letter')
    return text, predictions


def identity(row):
    return f"{row['condition']}__k{row['k']}__" + row['call_id'].replace('::', '__').replace('=', '-')


def write_once(path, obj):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('x') as f:
        f.write(json.dumps(obj, ensure_ascii=False, indent=2) + '\n')
