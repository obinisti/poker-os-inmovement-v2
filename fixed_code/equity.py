"""
Calculateur d'équité Monte Carlo -- ajout 2026-12-01.

Objectif : donner un signal RÉEL et calculé (jamais inventé ni recopié d'une
charte tierce) sur la force d'une main de départ, pour commencer à évaluer
les décisions de push/fold. Volontairement simple et explicitement limité :

- Équité calculée contre une main adverse PRISE AU HASARD (uniforme sur les
  combos restants), PAS contre une range de call réaliste resserrée, et PAS
  ajustée à l'ICM (bounty mystère ou multiplicateur mystère). C'est un
  indicateur de force brute de la main, pas un calcul d'EV de shove correct.
  Un vrai calcul d'EV de push/fold demanderait : une range de call par
  profondeur de stack, un ajustement ICM/bounty selon le format, et un
  équilibre (la range de shove optimale dépend de la range de call, qui
  dépend de la range de shove...). Cette étape-ci n'est PAS ce calcul --
  c'est la brique de base (force de main mesurée), posée pour permettre ce
  calcul plus tard sans qu'il repose sur une évaluation inventée.
- S'appuie sur `treys` (bibliothèque Python établie et testée pour l'évaluation
  de mains, pas réécrite à la main ici -- la correction de l'évaluateur de
  mains n'est pas le risque qu'on veut prendre sous contrainte de temps).
"""
import random

from treys import Card, Evaluator

_EVALUATOR = Evaluator()
_RANKS = "23456789TJQKA"
_SUITS = "shdc"
ALL_CARDS = [r + s for r in _RANKS for s in _SUITS]


def monte_carlo_equity_vs_random(hero_cards, trials=1500, rng=None):
    """hero_cards : tuple/liste de 2 chaînes, ex. ("Kd","Ac"). Renvoie
    l'équité (0-1) contre une main adverse aléatoire uniforme, sur un board
    complet à 5 cartes tiré aléatoirement à chaque essai. `rng` optionnel
    (random.Random) pour la reproductibilité des tests."""
    rng = rng or random.Random()
    hero_ints = [Card.new(c) for c in hero_cards]
    remaining = [c for c in ALL_CARDS if c not in hero_cards]
    remaining_ints = [Card.new(c) for c in remaining]
    wins = 0.0
    for _ in range(trials):
        draw = rng.sample(remaining_ints, 7)
        opp = draw[:2]
        board = draw[2:7]
        hero_score = _EVALUATOR.evaluate(board, hero_ints)
        opp_score = _EVALUATOR.evaluate(board, opp)
        if hero_score < opp_score:
            wins += 1.0
        elif hero_score == opp_score:
            wins += 0.5
    return wins / trials
