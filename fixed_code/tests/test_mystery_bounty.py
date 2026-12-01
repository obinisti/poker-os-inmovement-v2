import random
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import mystery_bounty


class DistributionTests(unittest.TestCase):
    def test_probabilities_sum_to_one(self):
        total = sum(mystery_bounty.SPACE_KO_MULTIPLIER_DISTRIBUTION.values())
        self.assertAlmostEqual(total, 1.0, places=9)

    def test_expected_multiplier_is_exactly_one(self):
        # Propriété affirmée par la source (PokerFuse) ET recalculée ici
        # indépendamment à partir de la table brute -- ne pas juste recopier
        # l'affirmation de la source sans la vérifier par le calcul.
        self.assertAlmostEqual(mystery_bounty.expected_multiplier(), 1.0, places=9)

    def test_invalid_distribution_is_rejected(self):
        with self.assertRaises(ValueError):
            mystery_bounty._assert_valid_distribution({1.0: 0.5, 2.0: 0.4})  # somme = 0.9


class SampleMultiplierTests(unittest.TestCase):
    def test_sampled_values_are_always_from_the_table(self):
        rng = random.Random(123)
        valid_values = set(mystery_bounty.SPACE_KO_MULTIPLIER_DISTRIBUTION)
        for _ in range(500):
            self.assertIn(mystery_bounty.sample_prize_multiplier(rng), valid_values)

    def test_long_run_average_converges_to_expected_multiplier(self):
        rng = random.Random(7)
        n = 50000
        total = sum(mystery_bounty.sample_prize_multiplier(rng) for _ in range(n))
        self.assertAlmostEqual(total / n, 1.0, delta=0.05)


class EliminationPayoutTests(unittest.TestCase):
    def test_payout_splits_evenly_and_sums_to_token_value_in_expectation(self):
        cash, added_to_own = mystery_bounty.expected_elimination_payout(10.0)
        self.assertAlmostEqual(cash, 5.0, places=9)
        self.assertAlmostEqual(added_to_own, 5.0, places=9)
        self.assertAlmostEqual(cash + added_to_own, 10.0, places=9)

    def test_payout_scales_linearly_with_token_value(self):
        cash_1, added_1 = mystery_bounty.expected_elimination_payout(1.0)
        cash_10, added_10 = mystery_bounty.expected_elimination_payout(10.0)
        self.assertAlmostEqual(cash_10, cash_1 * 10, places=9)
        self.assertAlmostEqual(added_10, added_1 * 10, places=9)

    def test_zero_token_value_pays_nothing(self):
        cash, added_to_own = mystery_bounty.expected_elimination_payout(0.0)
        self.assertEqual(cash, 0.0)
        self.assertEqual(added_to_own, 0.0)


class StartingBountyTests(unittest.TestCase):
    def test_matches_real_cygnus_example(self):
        # CYGNUS #1053273787 (26/02/2026) : buy-in total 5,00€ (2,00 stake +
        # 0,50 rake + 2,50 primes) -> prime de départ 2,50€, soit 50%.
        self.assertAlmostEqual(mystery_bounty.starting_bounty(5.0), 2.5, places=9)

    def test_custom_fraction_override(self):
        self.assertAlmostEqual(mystery_bounty.starting_bounty(10.0, fraction=0.25), 2.5, places=9)


if __name__ == "__main__":
    unittest.main()
