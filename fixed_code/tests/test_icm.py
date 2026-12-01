import random
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from icm import icm_equity, icm_equity_exact, icm_equity_monte_carlo
from fixtures import (
    AFTERFOOT_1071499280_GAINS_BY_PLACE,
    WSERIES_1081708602_TOTAL_ENTRIES,
    wseries_1081708602_gains_by_place,
)


class RealPayoutCurveTests(unittest.TestCase):
    """Utilise le vrai barème de gains d'AFTER FOOT #1071499280 (Winamax,
    cf. fixtures.py) -- pas pour vérifier un chiffre d'équité ICM connu
    (aucune source externe ne le publie), mais pour s'assurer qu'icm.py se
    comporte raisonnablement sur une vraie structure de paiement longue et
    irrégulière, pas seulement sur des exemples jouets à 2-3 joueurs."""

    def test_fixture_sum_matches_what_was_verified_by_hand(self):
        # Garde-fou : si quelqu'un modifie la fixture par erreur, ce test
        # casse avant les tests qui en dépendent.
        self.assertAlmostEqual(sum(AFTERFOOT_1071499280_GAINS_BY_PLACE), 416.70, places=2)

    def test_exact_icm_on_subset_of_real_payouts(self):
        payouts = AFTERFOOT_1071499280_GAINS_BY_PLACE[:8]  # <=15 joueurs -> chemin exact
        stacks = [20000, 15000, 12000, 9000, 7000, 5000, 3000, 1000]
        eq = icm_equity_exact(stacks, payouts)
        self.assertAlmostEqual(sum(eq), sum(payouts), places=6)
        # Monotonie attendue : plus de jetons -> au moins autant d'équité.
        for bigger, smaller in zip(eq, eq[1:]):
            self.assertGreaterEqual(bigger, smaller)

    def test_monte_carlo_icm_on_full_real_payout_curve(self):
        payouts = AFTERFOOT_1071499280_GAINS_BY_PLACE  # 58 places payées
        n_players = 70  # > 58 : certains joueurs restants n'ont droit à rien
        # Stacks synthétiques (pas réels -- on n'a pas les stacks exacts de
        # ce champ à un instant donné), juste assez variés pour exercer le
        # calcul sur une structure réaliste.
        stacks = {f"p{i}": 1000 + i * 437 for i in range(n_players)}
        eq, is_exact = icm_equity(stacks, payouts, trials=20000, rng=random.Random(99))
        self.assertFalse(is_exact)  # 70 > EXACT_MAX_PLAYERS -> Monte Carlo
        self.assertAlmostEqual(sum(eq.values()), sum(payouts), delta=2.0)
        self.assertTrue(all(v >= 0 for v in eq.values()))

    def test_fixture_wseries_reconstruction_matches_place_count_and_sum(self):
        # Garde-fou de la reconstruction par paliers (cf. fixtures.py) :
        # 807 places payées, somme vérifiée par calcul.
        gains = wseries_1081708602_gains_by_place()
        self.assertEqual(len(gains), 807)
        self.assertAlmostEqual(sum(gains), 25449.00, places=2)

    def test_monte_carlo_icm_on_wseries_massive_real_field(self):
        # Champ bien plus grand que AFTER FOOT (8 173 entrées au total pour
        # ce tournoi, 807 places payées) -- vérifie qu'icm.py tient la route
        # sur un vrai barème de gains à longue traîne, pas seulement sur un
        # champ de quelques dizaines de joueurs. Volontairement limité à
        # 200 joueurs restants simulés (pas les 8 173 réels) : le coût de
        # `icm_equity_monte_carlo` est O(n^2 x trials), et 8 173^2 serait
        # beaucoup trop lent pour un test -- cf. limitation connue, non
        # corrigée ici (pas l'objet de ce test).
        payouts = wseries_1081708602_gains_by_place()
        n_players = 200  # < 807 places payées : seules les 200 premières
                          # places peuvent être atteintes avec ce nombre de
                          # joueurs -- l'équité totale distribuée est donc
                          # plafonnée à la somme de CES places-là, pas des
                          # 807 (vérifié ci-dessous, pas une approximation).
        stacks = {f"p{i}": 500 + (i * 977) % 50000 for i in range(n_players)}
        eq, is_exact = icm_equity(stacks, payouts, trials=4000, rng=random.Random(2026))
        self.assertFalse(is_exact)
        self.assertAlmostEqual(sum(eq.values()), sum(payouts[:n_players]), delta=150.0)
        self.assertTrue(all(v >= 0 for v in eq.values()))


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
