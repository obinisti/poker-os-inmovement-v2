"""
Niveau du joueur -- ajout 2026-12-01, suite à la décision produit du même
jour (Olivier) : le signal doit s'adapter au niveau du joueur (amateur vs
confirmé), pas afficher le même vocabulaire technique à tout le monde.

V1 volontairement simple, décidée explicitement par Olivier : déclaratif,
pas inféré. Le joueur choisit son niveau (ex. à l'inscription) ; rien ici
ne déduit un niveau à partir de son comportement -- ce serait un chantier
de classification séparé, pas fait aujourd'hui, à reconsidérer plus tard
si le déclaratif s'avère insuffisant ou trop optimiste (un joueur peut se
surestimer).
"""

AMATEUR = "amateur"
CONFIRME = "confirme"

VALID_LEVELS = {AMATEUR, CONFIRME}


def normalize_level(declared_level):
    """Ramène une valeur déclarée (ex. venant d'un formulaire d'inscription)
    à l'une des deux valeurs connues. Par défaut, si rien n'est déclaré ou
    valeur inconnue : AMATEUR -- en cas de doute, on simplifie plutôt que
    d'afficher du jargon à quelqu'un qui n'a rien demandé de tel."""
    if declared_level in VALID_LEVELS:
        return declared_level
    return AMATEUR
