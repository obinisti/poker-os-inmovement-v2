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
