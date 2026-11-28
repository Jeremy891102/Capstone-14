import importlib.util
from pathlib import Path

import numpy as np


SCRIPT = Path(__file__).resolve().parents[1] / "results" / "cc4d_attention_predicting_compare.py"
spec = importlib.util.spec_from_file_location("cc4d_attention_predicting_compare", SCRIPT)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


def test_summarize_matches_existing_attention_measures():
    row = np.tile(np.array([[0.2, 0.1, 0.3, 0.4]]), (8, 1))
    got = mod.summarize(row)
    assert got == {"raw": 20.0, "prompt": 40.0, "late": 40.0, "sink": 10.0, "ans": 40.0}
