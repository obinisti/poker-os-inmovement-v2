"""
Calcul ICM (Independent Chip Model) -- ajout 2026-12-01, pour l'ajustement
ICM de l'équité push/fold identifié comme prérequis bloquant (cf. equity.py,
VISION.md section "Risques ouverts").

Modèle Malmuth-Harville standard : seule hypothèse primitive -- la
probabilité qu'un joueur gagne l'ensemble (prenne tous les jetons, "termine
1er") est proportionnelle à son stack parmi les joueurs encore en lice. Les
places suivantes se déduisent en retirant successivement le gagnant supposé
et en recalculant récursivement sur le sous-champ restant.

Deux implémentations, choisies automatiquement selon la taille du champ :

- `icm_equity_exact` : calcul exact par programmation dynamique sur les
  sous-ensembles de joueurs restants (mémoïsation). Coût ~ O(n * 2^n) --
  praticable jusqu'à ~15-18 joueurs restants, pas au-delà.
- `icm_equity_monte_carlo` : simulation (tirages sans remise, pondérés par
  stack, répétés `trials` fois) -- seule option pour un champ restant large
  (milieu de tournoi). Résultat approximatif, à documenter comme tel partout
  où il est utilisé -- même principe de transparence que equity.py : jamais
  présenté comme un calcul exact.
  **Limite de performance connue, pas corrigée** (constatée 01/12/2026 en
  testant sur un vrai tournoi Winamax à 8 173 entrées, cf. tests/fixtures.py)
  : chaque essai retire un joueur à la fois d'une liste Python (coût O(n)),
  répété n fois par essai -> coût total O(n² x trials). Pour n~200 et
  trials~4000 c'est rapide (<1s) ; pour n dans les milliers (taille réelle
  d'un champ de MTT Winamax en début de tournoi), ce serait beaucoup trop
  lent en l'état -- à revoir (ex. structure de données type arbre de
  Fenwick/segment tree pour un tirage pondéré en O(log n)) avant d'appeler
  ce module sur un champ de cette taille.
- `icm_equity` : choisit automatiquement entre les deux selon la taille du
  champ (seuil `EXACT_MAX_PLAYERS`), et renvoie aussi `is_exact` pour que
  l'appelant puisse l'afficher honnêtement au joueur.

Ce qui n'est PAS fait ici (prérequis distincts, non traités par ce module) :

- Lire le nombre de joueurs restants et les stacks du champ complet depuis
  un fichier de synthèse de tournoi réel -- aucun format de fichier Winamax
  réel n'a encore été observé pour ça (cf. VISION.md). Ce module prend des
  stacks/payouts déjà extraits, en entrée ; il ne lit aucun fichier.
- Modéliser une range de call réaliste par profondeur de stack pour en
  déduire un EV de push/fold complet -- ce module fournit l'équité ICM
  d'une distribution de stacks donnée, pas une décision push/fold.
"""
from functools import lru_cache
import random

EXACT_MAX_PLAYERS = 15
DEFAULT_TRIALS = 20000


def icm_equity_exact(stacks, payouts):
    """stacks : séquence de chip counts (float/int), un par joueur restant.
    payouts : séquence de gains pour les places 1..len(payouts) (les places
    au-delà de len(payouts) rapportent 0, càd hors des places payées).
    Renvoie un tuple d'équités, même ordre et même longueur que `stacks`."""
    stacks = tuple(float(s) for s in stacks)
    payouts = tuple(float(p) for p in payouts)
    n = len(stacks)

    @lru_cache(maxsize=None)
    def equities_for(remaining_idx):
        m = len(remaining_idx)
        if m == 0:
            return ()
        sub_total = sum(stacks[i] for i in remaining_idx)
        place = n - m  # place distribuée à cette étape (0 = 1re place)
        payout_here = payouts[place] if place < len(payouts) else 0.0
        result = {i: 0.0 for i in remaining_idx}
        for winner in remaining_idx:
            p_win = stacks[winner] / sub_total
            result[winner] += p_win * payout_here
            if m > 1:
                rest = tuple(i for i in remaining_idx if i != winner)
                sub_eq = equities_for(rest)
                for i, eq in zip(rest, sub_eq):
                    result[i] += p_win * eq
        return tuple(result[i] for i in remaining_idx)

    return equities_for(tuple(range(n)))


def icm_equity_monte_carlo(stacks, payouts, trials=DEFAULT_TRIALS, rng=None):
    """Même contrat que `icm_equity_exact`, mais approximé par simulation :
    à chaque essai, on tire un ordre de finish complet en choisissant à
    chaque étape le prochain "gagnant parmi les restants" avec une
    probabilité proportionnelle à son stack -- exactement le processus
    génératif dont `icm_equity_exact` calcule la version exacte. `rng`
    optionnel (random.Random) pour la reproductibilité des tests."""
    rng = rng or random.Random()
    stacks = [float(s) for s in stacks]
    payouts = tuple(float(p) for p in payouts)
    n = len(stacks)
    totals = [0.0] * n
    for _ in range(trials):
        remaining = list(range(n))
        weights = list(stacks)
        for place in range(n):
            if place >= len(payouts):
                break  # places restantes toutes à 0 -- inutile de finir le tirage
            total_w = sum(weights)
            r = rng.uniform(0.0, total_w)
            upto = 0.0
            chosen = len(weights) - 1
            for pos, w in enumerate(weights):
                upto += w
                if r <= upto:
                    chosen = pos
                    break
            totals[remaining[chosen]] += payouts[place]
            del remaining[chosen]
            del weights[chosen]
    return tuple(t / trials for t in totals)


def icm_equity(stacks_by_name, payouts, trials=DEFAULT_TRIALS, rng=None,
                exact_max_players=EXACT_MAX_PLAYERS):
    """stacks_by_name : dict {nom: chips}. payouts : liste de gains pour les
    places 1..len(payouts). Renvoie (equities_by_name, is_exact) --
    equities_by_name a les mêmes clés que stacks_by_name ; is_exact dit si
    le calcul est exact (True) ou une approximation Monte Carlo (False)."""
    names = list(stacks_by_name.keys())
    stacks = [stacks_by_name[name] for name in names]
    if len(names) <= exact_max_players:
        eq = icm_equity_exact(stacks, payouts)
        is_exact = True
    else:
        eq = icm_equity_monte_carlo(stacks, payouts, trials=trials, rng=rng)
        is_exact = False
    return dict(zip(names, eq)), is_exact
