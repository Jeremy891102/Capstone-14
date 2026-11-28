import importlib
from pathlib import Path


def test_answer_spans(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    spans = importlib.import_module("qwen_attention").answer_spans
    text = '{"s1_ok": true, "s1_err": ["A", "C"], "s1_sec": 12.5, "note": "a, b"}'
    got = {
        f: text[a:b]
        for f, (a, b) in spans(text, ["s1_ok", "s1_err", "s1_sec", "note", "gone"]).items()
    }
    assert got == {"s1_ok": "true", "s1_err": '["A", "C"]', "s1_sec": "12.5", "note": '"a, b"'}


def test_query_positions_for_json_values(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    query_positions = importlib.import_module("qwen_attention").query_positions
    text = '{"s1_ok": true, "s1_err": [], "s1_sec": 34}'
    # The value's leading space can be part of its token; the predecessor is then `":`.
    # For the seconds value, the tokenizer splits a leading-space token and each digit.
    offsets = [(i, i + 1) for i in range(7)] + [(7, 9), (9, 14)]
    offsets += [(i, i + 1) for i in range(14, 23)] + [(23, 25), (25, 28)]
    offsets += [(i, i + 1) for i in range(28, 39)] + [(39, 40), (40, 41), (41, 42), (42, 43)]
    spans = {"s1_ok": (10, 14), "s1_err": (26, 28), "s1_sec": (40, 42)}
    values, preds = query_positions(offsets, spans, n_prompt=100)
    assert offsets[values["s1_ok"][0] - 100] == (9, 14)
    assert offsets[values["s1_err"][0] - 100] == (25, 28)
    assert [text[s:e] for s, e in (offsets[p - 100] for p in values["s1_sec"])] == ["3", "4"]
    assert offsets[preds["s1_ok"][0] - 100] == (7, 9)
    assert offsets[preds["s1_err"][0] - 100] == (23, 25)
    assert [text[s:e] for s, e in (offsets[p - 100] for p in preds["s1_sec"])] == [" ", "3"]
