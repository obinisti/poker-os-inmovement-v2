"""
Knockout Progressif (PKO) -- ajout 2026-12-01, format bounty DISTINCT du
Space KO/Mystery KO (cf. `mystery_bounty.py`).

Confirmé par deux captures d'écran réelles le même jour :
- `AFTER FOOT #1071499280` (Winamax, 31/03/2026) -- description officielle
  affichée sur la page : "Knockout Progressif. Lorsque vous éliminez un
  joueur, vous remportez la moitié de sa prime. Le reste est ajouté à votre
  prime personnelle." Buy-in 0,90€ / Bounty 0,90€ / Rake 0,20€ affichés
  comme trois champs SÉPARÉS -- la prime de départ est donnée directement
  par la page, pas à déduire d'un ratio.
- `CYGNUS #1053273787` (Winamax, 26/02/2026) -- décrit comme "SPACE KO" :
  "... son token est converti en un prix aléatoire. Vous remportez la
  moitié de ce prix, l'autre moitié est ajoutée à votre propre token."

Différence clé : ici, PAS de tirage aléatoire. Éliminer un adversaire dont
la prime vaut B rapporte TOUJOURS, de façon déterministe, B/2 en cash
immédiat et B/2 ajouté à sa propre prime -- jamais plus, jamais moins. Pas
de distribution de probabilité à modéliser, contrairement à `mystery_bounty.py`.

NE PAS utiliser ce module pour un tournoi Space KO/Mystery KO (`CYGNUS`,
`KO BATTLES`, `THUNDER MYSTERY`, `MYSTERY KO`, etc.) -- utiliser
`mystery_bounty.py` à la place. Si le nom/la description du tournoi n'est
pas connue avec certitude, ne pas deviner lequel des deux modèles
s'applique.
"""


def eliminate_payout(opponent_bounty_value):
    """EV (= valeur certaine, pas une espérance sur une distribution) en
    argent d'éliminer un adversaire dont la prime vaut
    `opponent_bounty_value` : (cash_immediat, ajoute_a_sa_propre_prime),
    toujours exactement moitié-moitié, sans aléa."""
    half = opponent_bounty_value / 2.0
    return half, half
