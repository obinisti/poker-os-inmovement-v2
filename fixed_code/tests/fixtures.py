"""
Données réelles figées, utilisées comme fixtures de test -- ajout
2026-12-01. Jamais inventées : chaque constante cite sa source exacte.
"""

# Barème de gains réel, place par place (1 à 58, seules places payées sur
# un total de 539 entrées), tournoi Winamax "AFTER FOOT #1071499280"
# (Knockout Progressif, 31/03/2026, 463 inscriptions + 76 re-entries),
# collé par Olivier depuis la page publique des résultats du tournoi
# (https://www.winamax.fr/poker/tournament.php?ID=1071499280), 01/12/2026.
#
# Vérifié par calcul : somme = 416,70€. La page affiche "Prizepool :
# 833,40€", soit exactement le double -- hypothèse non vérifiée : l'autre
# moitié correspondrait à la somme de la colonne "Bounty" sur les 539
# entrées (pas seulement les 58 places payées en cash), mais nous n'avons
# que les ~387 premières lignes de cette colonne, pas les 539 -- NE PAS
# présenter cette hypothèse comme confirmée.
AFTERFOOT_1071499280_GAINS_BY_PLACE = [
    67.33, 67.01, 47.86, 34.19, 24.42, 17.44, 12.46, 8.90, 8.90, 6.35,
    6.35, 4.64, 4.64, 4.64, 3.55, 3.55, 3.55, 2.85, 2.85, 2.85,
    2.85, 2.85, 2.85, 2.41, 2.41, 2.41, 2.41, 2.41, 2.41, 2.15,
    2.15, 2.15, 2.15, 2.15, 2.15, 2.02, 2.02, 2.02, 2.02, 2.02,
    2.02, 2.02, 2.02, 2.02, 2.02, 2.02, 2.02, 2.02, 2.02, 2.02,
    2.02, 2.02, 2.02, 2.02, 2.02, 2.02, 2.02, 2.02,
]

AFTERFOOT_1071499280_TOTAL_ENTRIES = 463 + 76  # inscriptions + re-entries

# Barème de gains réel du tournoi Winamax "#120 - W SERIES - SPACE KO - 5
# MAX #1081708602" (Space KO, 08-09/04/2026, 6 456 inscriptions + 1 717
# re-entries = 8 173 entrées), collé par Olivier depuis la page publique
# (https://www.winamax.fr/poker/tournament.php?ID=1081708602), 01/12/2026.
# Buy-in 4,00€ + Rake 1,00€ + Primes 5,00€ = 10,00€ -- Primes/Total = 50%,
# **second exemple réel** confirmant le même ratio que CYGNUS (2,50/5,00),
# cf. mystery_bounty.py.
#
# Représenté en paliers (nombre_de_places, gain_par_place) -- 807 places
# payées au total, reconstruites et vérifiées par calcul (807 places
# reconstruites = 807, frontière confirmée par la dernière place payée
# "807 ... 10,01€" suivie de "808 ... 0,00€" dans le tableau original).
# Les 3 premières places touchent en plus un "Ticket spécial 125€" non
# inclus ici (pas un montant cash directement comparable, cf. page
# d'origine) -- NE PAS le compter dans la somme ci-dessous.
# Somme vérifiée par calcul : 25 449,00€. Point non élucidé : la page
# affiche "Prizepool : 81 402,90€", qui n'est PAS le double de cette somme
# (contrairement à AFTER FOOT) -- l'hypothèse "Gains = moitié du Prizepool
# affiché" testée sur AFTER FOOT ne se généralise donc PAS à ce tournoi ;
# ne pas la réutiliser ailleurs sans revérifier.
WSERIES_1081708602_GAINS_TIERS = [
    (1, 2342.25), (1, 2339.04), (1, 1622.04), (1, 1251.23), (1, 905.31),
    (1, 661.79), (1, 488.84), (2, 364.90), (2, 275.29), (3, 209.93),
    (3, 161.83), (6, 126.13), (6, 99.40), (6, 79.22), (6, 63.86),
    (12, 52.07), (12, 42.95), (12, 35.85), (12, 30.27), (24, 25.88),
    (24, 22.39), (24, 19.62), (24, 17.40), (48, 15.63), (48, 14.22),
    (48, 13.11), (48, 12.24), (96, 11.58), (96, 11.03), (96, 10.51),
    (142, 10.01),
]


def wseries_1081708602_gains_by_place():
    """Déplie `WSERIES_1081708602_GAINS_TIERS` en liste plate [place1,
    place2, ...], format attendu par `icm_equity*`."""
    return [gain for count, gain in WSERIES_1081708602_GAINS_TIERS for _ in range(count)]


WSERIES_1081708602_TOTAL_ENTRIES = 6456 + 1717  # inscriptions + re-entries
