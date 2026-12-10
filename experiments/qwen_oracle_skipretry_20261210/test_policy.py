import unittest
from policy import split_attempt


class PolicyTest(unittest.TestCase):
    def test_oom_preserves_successes_and_leaves_later_calls_to_run(self):
        outcome = {'status': 'stopped', 'failure_kind': 'oom',
                   'clean_report_ids': ['a'], 'failed_report_id': 'b'}
        self.assertEqual(split_attempt(['a', 'b', 'c'], outcome), (['a'], 'b', ['c']))

    def test_failed_isolated_retry_has_no_automatic_second_retry(self):
        outcome = {'status': 'stopped', 'failure_kind': 'request_error',
                   'clean_report_ids': [], 'failed_report_id': 'b'}
        self.assertEqual(split_attempt(['b'], outcome), ([], 'b', []))

    def test_token_or_format_failure_is_not_skippable(self):
        for reason in ['token_mismatch', 'format_rate', 'disk', 'startup', 'unexpected']:
            with self.assertRaises(RuntimeError):
                split_attempt(['a', 'b'], {'status': 'stopped', 'failure_kind': reason,
                                          'clean_report_ids': ['a'], 'failed_report_id': 'b'})

    def test_invalid_prefix_or_missing_failure_cannot_drop_work(self):
        for clean, bad in [(['b'], 'a'), (['a'], 'c'), (['a'], None)]:
            with self.assertRaises(AssertionError):
                split_attempt(['a', 'b'], {'status': 'stopped', 'failure_kind': 'oom',
                                          'clean_report_ids': clean, 'failed_report_id': bad})

    def test_completed_attempt_requires_all_requested_ids(self):
        self.assertEqual(split_attempt(['a', 'b'], {'status': 'completed',
                          'clean_report_ids': ['a', 'b']}), (['a', 'b'], None, []))
        with self.assertRaises(AssertionError):
            split_attempt(['a', 'b'], {'status': 'completed', 'clean_report_ids': ['a']})


if __name__ == '__main__':
    unittest.main()
