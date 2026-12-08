import copy
import json
import unittest
from pathlib import Path

from pilot_common import budget_ok, identity
from run_remaining import check_existing, ordered_requests

OUT = Path(__file__).resolve().parent


class RemainingGuards(unittest.TestCase):
    def test_frozen_order_reuses_twenty_and_leaves_710(self):
        rows = ordered_requests()
        pilot = json.loads((OUT / 'pilot_plan.json').read_text())
        self.assertEqual(len(rows), 730)
        self.assertEqual([identity(r) for r in rows[:20]], [identity(r) for r in pilot])
        self.assertEqual(len(rows[20:]), 710)
        self.assertTrue(set(r['report_id'] for r in rows[:20]).isdisjoint(r['report_id'] for r in rows[20:]))

    def test_saved_success_is_reused_only_with_exact_evidence(self):
        row = ordered_requests()[0]
        r = json.loads((OUT / 'calls' / (identity(row) + '.json')).read_text())
        check_existing(row, r)
        bad = copy.deepcopy(r)
        bad['actual_wire_sha256'] = '0' * 64
        with self.assertRaises(ValueError):
            check_existing(row, bad)
        bad = copy.deepcopy(r)
        bad['status'] = 'in_flight'
        with self.assertRaises(ValueError):
            check_existing(row, bad)

    def test_tampered_saved_prediction_rejected(self):
        row = ordered_requests()[0]
        r = json.loads((OUT / 'calls' / (identity(row) + '.json')).read_text())
        r['predictions'][row['field_ids'][0]] = 'Z'
        with self.assertRaises(ValueError):
            check_existing(row, r)

    def test_pilot_spend_is_counted_toward_same_100_dollars(self):
        self.assertTrue(budget_ok([{'status': 'succeeded', 'usage': {'gross_usd': 94}}]))
        self.assertFalse(budget_ok([{'status': 'succeeded', 'usage': {'gross_usd': 94}},
                                   {'status': 'succeeded', 'usage': {'gross_usd': 1.4239748}}]))


if __name__ == '__main__':
    unittest.main()
