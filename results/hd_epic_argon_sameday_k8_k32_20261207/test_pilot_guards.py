import hashlib
import unittest

from pilot_common import budget_ok, parse_result, usage, verify_wire


class PilotGuards(unittest.TestCase):
    def test_changed_body_rejected_before_send(self):
        expected = hashlib.sha256(b'{"x":1}').hexdigest()
        verify_wire(expected, b'{"x":1}')
        with self.assertRaises(ValueError):
            verify_wire(expected, b'{"x":2}')

    def test_output_and_thinking_both_billed_once(self):
        u = usage({'promptTokenCount': 100, 'cachedContentTokenCount': 50,
                   'candidatesTokenCount': 10, 'thoughtsTokenCount': 20})
        self.assertAlmostEqual(u['gross_usd'], .00081)
        self.assertEqual(u['output_including_thinking'], 30)

    def test_unknown_usage_is_not_free(self):
        with self.assertRaises(ValueError):
            usage({})
        with self.assertRaises(ValueError):
            budget_ok([{'status': 'failed'}])

    def test_budget_includes_conservative_next_call_reserve(self):
        self.assertTrue(budget_ok([{'status': 'succeeded', 'usage': {'gross_usd': 1.0}}]))
        self.assertFalse(budget_ok([{'status': 'succeeded', 'usage': {'gross_usd': 99.0}}]))

    def test_invalid_cache_breakdown_rejected(self):
        with self.assertRaises(ValueError):
            usage({'promptTokenCount': 1, 'cachedContentTokenCount': 2, 'candidatesTokenCount': 1})

    def test_strict_answer_schema(self):
        raw = {'modelVersion': 'gemini-4-argon', 'candidates': [{'finishReason': 'STOP',
               'content': {'parts': [{'text': '{"x":"A"}'}]}}]}
        self.assertEqual(parse_result(raw, ['x'])[1], {'x': 'A'})
        for text in ['{"x":"A","x":"B"}', '{"x":"A","extra":"B"}', '{"x":"AA"}']:
            raw['candidates'][0]['content']['parts'][0]['text'] = text
            with self.assertRaises(ValueError):
                parse_result(raw, ['x'])

    def test_other_model_rejected(self):
        with self.assertRaises(ValueError):
            parse_result({'modelVersion': 'other-model'}, ['x'])


if __name__ == '__main__':
    unittest.main()
