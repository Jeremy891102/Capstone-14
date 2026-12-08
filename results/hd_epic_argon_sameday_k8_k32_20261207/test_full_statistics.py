import unittest
import numpy as np
from analyze_full import ratio, interval, old_analysis


class FullStatistics(unittest.TestCase):
    def test_rescue_is_ratio_of_sums_not_mean_of_video_rates(self):
        point, draws = ratio(np.array([1, 0]), np.array([1, 9]), np.array([[0, 0], [1, 1], [0, 1]]))
        self.assertEqual(point, 10)
        np.testing.assert_array_equal(draws, [100, 0, 10])

    def test_paired_identical_answers_have_exact_zero_change(self):
        idx = np.random.default_rng(20261027).integers(0, 3, (100, 3))
        p, d = ratio(np.array([10, 15, 20]), np.array([32, 32, 32]), idx)
        self.assertEqual(interval(p - p, d - d), (0.0, 0.0, 0.0))

    def test_zero_denominator_draw_cannot_be_silently_dropped(self):
        with self.assertRaises(ValueError):
            ratio(np.array([0, 1]), np.array([0, 2]), np.array([[0, 0]]))

    def test_old_primary_effect_and_rescue_reproduce_followups(self):
        result = old_analysis()
        self.assertAlmostEqual(result['primary'][0], -10.7020547945, places=8)
        self.assertAlmostEqual(result['primary'][1], -13.7414, places=3)
        self.assertAlmostEqual(result['primary'][2], -7.7055, places=3)
        self.assertAlmostEqual(result['rescue'][8][0], 60.9355, places=3)
        self.assertAlmostEqual(result['rescue'][32][0], 53.2003, places=3)


if __name__ == '__main__':
    unittest.main()
