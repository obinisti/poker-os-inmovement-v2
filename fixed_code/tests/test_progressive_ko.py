import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import progressive_ko


class EliminatePayoutTests(unittest.TestCase):
    def test_splits_exactly_in_half_deterministically(self):
        cash, added = progressive_ko.eliminate_payout(0.90)
        self.assertEqual(cash, 0.45)
        self.assertEqual(added, 0.45)

    def test_repeated_calls_give_identical_result_no_randomness(self):
        results = {progressive_ko.eliminate_payout(1.23) for _ in range(50)}
        self.assertEqual(len(results), 1)  # un seul résultat possible, jamais varié

    def test_sums_to_full_opponent_bounty(self):
        cash, added = progressive_ko.eliminate_payout(10.0)
        self.assertAlmostEqual(cash + added, 10.0, places=9)

    def test_zero_bounty_pays_nothing(self):
        self.assertEqual(progressive_ko.eliminate_payout(0.0), (0.0, 0.0))


if __name__ == "__main__":
    unittest.main()
