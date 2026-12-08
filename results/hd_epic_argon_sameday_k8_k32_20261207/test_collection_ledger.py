import json
import unittest
from pathlib import Path
from collection_ledger import call_path, attempt_path, known_billing_records, budget_ok, review

OUT = Path(__file__).resolve().parent


class CollectionLedger(unittest.TestCase):
    def test_only_interrupted_nonpilot_video_uses_new_namespace(self):
        r = review()
        for row in json.loads((OUT / 'pilot_plan.json').read_text()):
            self.assertEqual(call_path(row).parent, OUT / 'calls')
        row = {'condition':'video','k':8,'call_id':'hdepic-dense-058::batch=1','report_id':'hdepic-dense-058'}
        self.assertIn(r['namespace'], str(call_path(row)))
        self.assertIn(r['namespace'], str(attempt_path(row)))

    def test_superseded_success_costs_still_count(self):
        records = known_billing_records([])
        self.assertEqual(len(records), 9)
        self.assertAlmostEqual(sum(r['usage']['gross_usd'] for r in records), .8319534)

    def test_unknown_reserve_cannot_be_spent_twice(self):
        self.assertFalse(budget_ok([{'status':'succeeded','usage':{'gross_usd':90}}]))
        self.assertTrue(budget_ok([{'status':'succeeded','usage':{'gross_usd':80}}]))

    def test_failed_original_is_still_present_and_unchanged(self):
        r = review()
        failures=[e for e in r['original_records'] if e['status']=='failed']
        self.assertEqual(len(failures),1)
        self.assertTrue((OUT/failures[0]['path']).exists())


if __name__ == '__main__':
    unittest.main()
