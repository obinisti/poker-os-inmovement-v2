"""
Mécanique de prime mystère -- Winamax Space KO (et formats apparentés à
tirage aléatoire comme Mystery KO) -- ajout 2026-12-01, suite à la décision
du même jour de prioriser le bounty pour l'ajustement ICM (cf. VISION.md
§5bis), plutôt que de le différer.

**Ne couvre PAS le "Knockout Progressif" standard** (ex. tournoi réel
`AFTER FOOT #1071499280`) -- ce format, confirmé différent par sa propre
description officielle ("vous remportez la moitié de sa prime, le reste
est ajouté à votre prime personnelle", SANS tirage aléatoire), est modélisé
à part dans `progressive_ko.py`. Les deux mécaniques existent réellement et
séparément sur Winamax -- ne pas supposer qu'un tournoi bounty est forcément
l'une ou l'autre sans l'avoir vérifié sur sa page de description.

Mécanique (confirmée par un article Winamax lui-même, cité par le guide
PokerFuse ci-dessous) : à l'élimination d'un joueur, son token (= sa prime
accumulée) est converti en un prix aléatoire -- token_value * multiplicateur,
le multiplicateur étant tiré selon une distribution fixe. La moitié du prix
est versée immédiatement en cash à l'éliminateur, l'autre moitié est ajoutée
à son propre token (prime future, à toucher s'il se fait éliminer à son tour
ou -- hypothèse non confirmée -- à la fin s'il survit, cf. "Non résolu"
ci-dessous).

SOURCE ET LIMITES -- à lire avant d'utiliser ce module :

- La table de distribution `SPACE_KO_MULTIPLIER_DISTRIBUTION` ci-dessous
  vient du guide PokerFuse "Comparing JPKO Pay Tables"
  (pokerfuse.com/online-poker/guides/jackpot-pkos/, "dernière vérification
  novembre 2026"), colonne spécifique "Winamax Space KO" de son tableau
  comparatif à 3 opérateurs. **Ce n'est PAS la documentation officielle
  Winamax** -- c'est une source tierce (secondaire), explicitement signalée
  comme telle. Si Winamax publie un jour sa propre table officielle, la
  remplacer et mettre à jour cette note.
- `STARTING_BOUNTY_FRACTION_OF_BUYIN` (0.5) est, lui, dérivé de DEUX
  exemples RÉELS Winamax, à deux paliers de buy-in différents :
  `CYGNUS #1053273787` (26/02/2026, Buy-in 2,00€ + Rake 0,50€ +
  Primes 2,50€ = 5,00€, soit 2,50/5,00 = 50%) et `#120 - W SERIES -
  SPACE KO - 5 MAX #1081708602` (08/04/2026, Buy-in 4,00€ + Rake 1,00€ +
  Primes 5,00€ = 10,00€, soit 5,00/10,00 = 50%). Le ratio de 50% est donc
  confirmé sur 2 tournois Space KO indépendants, pas seulement 1 -- toujours
  pas vérifié sur d'autres formats (Thunder Mystery, KO Battles...).
- Propriété utile, vérifiée par calcul (cf. tests) : l'espérance du
  multiplicateur vaut exactement 1x (le PokerFuse guide l'affirme aussi :
  "the multipliers average out to exactly 1x, so a bounty is worth its face
  value in the long run"). Conséquence directe : pour une décision basée sur
  l'EV (pas sur le risque/variance), l'élimination d'un adversaire peut être
  valorisée à sa valeur de token faciale SANS tirer le multiplicateur au
  hasard -- le tirage mystère n'affecte que la variance, pas l'espérance de
  gain en argent. `sample_prize_multiplier()` reste fourni pour qui aurait
  besoin de la variance (pas le cas de la décision push/fold EV actuelle).

CE QUI N'EST PAS RÉSOLU (ne pas supposer, à vérifier avant d'aller plus
loin) :
- Ce que devient le token d'un joueur qui survit jusqu'à la fin sans se
  faire éliminer (le gagnant du tournoi, par exemple) : est-il payé à sa
  valeur faciale, avec un tirage de multiplicateur, ou autrement ? Aucune
  source lue ne le dit explicitement.
- La dynamique complète multi-éliminations (un token qui grossit plusieurs
  fois avant d'être enfin converti) n'est pas modélisée ici -- ce module ne
  fournit que l'EV d'UNE élimination, pas une simulation de tournoi entière.
"""
import random

# Winamax Space KO -- source : guide PokerFuse (secondaire, pas la doc
# officielle Winamax), colonne "Winamax Space KO", novembre 2026.
SPACE_KO_MULTIPLIER_DISTRIBUTION = {
    100.0: 0.0010,
    10.0: 0.0050,
    3.0: 0.0450,
    2.0: 0.1260,
    1.0: 0.2230,
    0.4: 0.6000,
}

# Dérivé d'un seul exemple réel (CYGNUS #1053273787, 26/02/2026) -- voir
# docstring du module. Ne pas supposer valable pour d'autres formats/paliers
# sans un second exemple réel pour confirmer.
STARTING_BOUNTY_FRACTION_OF_BUYIN = 0.5


def _assert_valid_distribution(distribution):
    total = sum(distribution.values())
    if abs(total - 1.0) > 1e-9:
        raise ValueError(f"distribution de probabilités invalide (somme = {total}, attendu 1.0)")


_assert_valid_distribution(SPACE_KO_MULTIPLIER_DISTRIBUTION)


def expected_multiplier(distribution=SPACE_KO_MULTIPLIER_DISTRIBUTION):
    """Espérance du multiplicateur de prime mystère. Pour la distribution
    Space KO sourcée ci-dessus, vaut exactement 1.0 (vérifié en test) --
    cohérent avec l'affirmation du guide PokerFuse."""
    return sum(mult * proba for mult, proba in distribution.items())


def sample_prize_multiplier(rng=None, distribution=SPACE_KO_MULTIPLIER_DISTRIBUTION):
    """Tire un multiplicateur au hasard selon la distribution donnée. Utile
    pour une simulation Monte Carlo de la VARIANCE d'un tournoi -- pas
    nécessaire pour une décision basée sur l'EV (cf. docstring module)."""
    rng = rng or random.Random()
    r = rng.random()
    upto = 0.0
    # Ordre d'itération non garanti sur les valeurs d'un dict Python avant
    # 3.7 -- mais l'ordre d'insertion est garanti depuis 3.7, donc stable ici.
    for mult, proba in distribution.items():
        upto += proba
        if r <= upto:
            return mult
    return next(reversed(distribution))  # filet de sécurité (erreur d'arrondi flottant)


def expected_elimination_payout(opponent_token_value, distribution=SPACE_KO_MULTIPLIER_DISTRIBUTION):
    """EV en argent d'éliminer un adversaire dont le token vaut
    `opponent_token_value`, décomposée en (cash_immediat, ajoute_a_son_propre_token)
    -- chacun la moitié du prix mystère espéré. Ne tire PAS de multiplicateur
    au hasard : utilise directement l'espérance (cf. docstring -- l'EV ne
    dépend pas du tirage précis, seule la variance en dépend)."""
    expected_prize = opponent_token_value * expected_multiplier(distribution)
    return expected_prize / 2.0, expected_prize / 2.0


def starting_bounty(total_buyin, fraction=STARTING_BOUNTY_FRACTION_OF_BUYIN):
    """Prime de départ estimée à partir du buy-in total payé (stake + rake +
    prime), selon le ratio observé sur l'exemple réel CYGNUS (cf. docstring
    module -- n=1, à confirmer sur d'autres exemples)."""
    return total_buyin * fraction
