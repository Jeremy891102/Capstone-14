import unittest
from pathlib import Path
import collection_ledger_after_delivery as ledger


class DeliveryLedger(unittest.TestCase):
    def test_two_interrupted_blocks_are_selected_without_touching_pilot(self):
        for rid in ['004', '058']:
            row = dict(condition='video', k=8, report_id='hdepic-dense-'+rid, call_id='hdepic-dense-'+rid+'::batch=1')
            self.assertIn('block_retries/hdepic-dense-'+rid+'/attempt_2', str(ledger.call_path(row)))
        for rid in ['035', '024']:
            row = dict(condition='video', k=8, report_id='hdepic-dense-'+rid, call_id='hdepic-dense-'+rid+'::batch=1')
            self.assertEqual(ledger.call_path(row).parent, ledger.OUT/'calls')

    def test_all_fourteen_superseded_successes_remain_billable(self):
        records = ledger.known_billing_records([])
        self.assertEqual(len(records), 14)
        self.assertAlmostEqual(sum(r['usage']['gross_usd'] for r in records), 1.2703846)

    def test_original004_cannot_be_counted_twice(self):
        with self.assertRaises(ValueError):
            ledger.known_billing_records([dict(report_id='hdepic-dense-004', collection_attempt=1)])

    def test_unknown_charge_reserve_still_reduces_budget(self):
        self.assertFalse(ledger.budget_ok([dict(status='succeeded',usage={'gross_usd':90})]))
        self.assertEqual(ledger.review()['max_total_model_attempts'],745)


if __name__ == '__main__':
    unittest.main()
