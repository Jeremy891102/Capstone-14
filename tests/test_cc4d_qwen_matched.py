"""Verify bootstrap multiplicity and shared draws against explicit samples."""
import importlib.util
import sys
from pathlib import Path

import numpy as np

RESULTS = Path(__file__).resolve().parents[1] / 'results'
sys.path.insert(0, str(RESULTS))
spec = importlib.util.spec_from_file_location('qwen_matched', RESULTS / 'cc4d_qwen_matched.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


def test_recording_bootstrap_preserves_duplicates_and_pairing():
    recordings = ['b', 'a', 'a', 'c', 'c', 'c']
    values = np.array([0, 1, 0, 1, 1, 0], float)
    mask = np.array([True, True, False, True, False, True])
    rate = module.bootstrap(recordings)
    estimate, boot = rate(values, mask)
    _, complement = rate(1-values, mask)
    ids = sorted(set(recordings))
    samples = np.random.default_rng(module.SEED).integers(0, 3, (module.DRAWS, 3))
    explicit = []
    for sample in samples:
        indices = [j for i in sample for j, rec in enumerate(recordings) if rec == ids[i] and mask[j]]
        explicit.append(values[indices].mean())
    assert estimate == values[mask].mean()
    np.testing.assert_allclose(boot, explicit, atol=1e-15)
    np.testing.assert_allclose(boot + complement, 1, atol=1e-15)
