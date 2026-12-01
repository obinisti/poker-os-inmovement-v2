import random
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from icm import icm_equity, icm_equity_exact, icm_equity_monte_carlo


class ExactIcmTests(unittest.TestCase):
    def test_two_players_matches_hand_derivation(self):
        # equity_A = 70*0.6 + 30*0.4 = 54 ; equity_B = 70*0.4 + 30*0.6 = 46
        eq = icm_equity_exact([600, 400], [70, 30])
        self.assertAlmostEqual(eq[0], 54.0, places=9)
        self.assertAlmostEqual(eq[1], 46.0, places=9)

    def test_winner_take_all_equals_chip_proportion(self):
        # Un seul gain payé -> l'équité ICM dégénère en simple proportion
        # de stack (pas d'effet ICM sans "bulle" à traverser).
        eq = icm_equity_exact([500, 300, 200], [100])
        self.assertAlmostEqual(eq[0], 50.0, places=9)
        self.assertAlmostEqual(eq[1], 30.0, places=9)
        self.assertAlmostEqual(eq[2], 20.0, places=9)

    def test_equal_stacks_split_evenly(self):
        eq = icm_equity_exact([100, 100, 100], [50, 30, 20])
        for value in eq:
            self.assertAlmostEqual(value, 100 / 3, places=9)

    def test_three_player_two_payouts_matches_hand_derivation(self):
        # Dérivation à la main (cf. commentaire d'implémentation / PR) :
        # equity_A = 43.571428..., equity_B = 33.0, equity_C = 23.428571...
        eq = icm_equity_exact([500, 300, 200], [60, 40])
        self.assertAlmostEqual(eq[0], 43.571428571428571, places=6)
        self.assertAlmostEqual(eq[1], 33.0, places=6)
        self.assertAlmostEqual(eq[2], 23.428571428571429, places=6)

    def test_equities_always_sum_to_total_payouts(self):
        cases = [
            ([600, 400], [70, 30]),
            ([500, 300, 200], [60, 40]),
            ([100, 100, 100], [50, 30, 20]),
            ([1000, 1, 1, 1], [50, 30, 15, 5]),
        ]
        for stacks, payouts in cases:
            eq = icm_equity_exact(stacks, payouts)
            self.assertAlmostEqual(sum(eq), sum(payouts), places=6)

    def test_unpaid_last_place_gets_nothing_in_winner_take_all_bubble(self):
        # 3 joueurs, 1 seule place payée : le dernier restant (m=1) hérite
        # de la "place 3", hors des places payées (payouts a longueur 1).
        eq = icm_equity_exact([400, 400, 200], [100])
        self.assertAlmostEqual(sum(eq), 100.0, places=6)


class MonteCarloIcmTests(unittest.TestCase):
    def test_matches_exact_within_tolerance_given_enough_trials(self):
        stacks = [500, 300, 200]
        payouts = [60, 40]
        exact = icm_equity_exact(stacks, payouts)
        mc = icm_equity_monte_carlo(stacks, payouts, trials=40000, rng=random.Random(42))
        for e, m in zip(exact, mc):
            self.assertAlmostEqual(e, m, delta=1.0)

    def test_monte_carlo_also_sums_close_to_total_payouts(self):
        stacks = [900, 450, 300, 150]
        payouts = [50, 30, 15, 5]
        mc = icm_equity_monte_carlo(stacks, payouts, trials=20000, rng=random.Random(7))
        self.assertAlmostEqual(sum(mc), sum(payouts), delta=0.5)


class IcmEquityDispatchTests(unittest.TestCase):
    def test_small_field_uses_exact_computation(self):
        stacks_by_name = {"Hero": 500, "Villain1": 300, "Villain2": 200}
        eq, is_exact = icm_equity(stacks_by_name, [60, 40])
        self.assertTrue(is_exact)
        self.assertAlmostEqual(eq["Hero"], 43.571428571428571, places=6)

    def test_large_field_falls_back_to_monte_carlo(self):
        stacks_by_name = {"Hero": 500, "Villain1": 300, "Villain2": 200}
        eq, is_exact = icm_equity(
            stacks_by_name, [60, 40], exact_max_players=2, trials=5000,
            rng=random.Random(1),
        )
        self.assertFalse(is_exact)
        self.assertIn("Hero", eq)
        self.assertAlmostEqual(sum(eq.values()), 100.0, delta=1.0)

    def test_output_keys_match_input_names_regardless_of_order(self):
        stacks_by_name = {"Z": 200, "A": 500, "M": 300}
        eq, _ = icm_equity(stacks_by_name, [60, 40])
        self.assertEqual(set(eq.keys()), {"Z", "A", "M"})


if __name__ == "__main__":
    unittest.main()
