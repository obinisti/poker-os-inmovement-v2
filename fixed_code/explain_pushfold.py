"""
Rendu texte à deux registres pour les situations push/fold -- ajout
2026-12-01, suite à la décision produit du même jour (Olivier) : le signal
doit s'adapter au niveau du joueur.

Principe de fond, repris du reste du moteur (cf. detect.py / D.7) : on ne
compare JAMAIS à un benchmark GTO absolu -- le projet rejette explicitement
cette approche. On compare la situation à la PROPRE moyenne du joueur sur
ce même type de situation (self-comparison), ce qui est cohérent avec la
philosophie déjà actée pour les autres détecteurs.

Ce module ne calcule pas lui-même les moyennes -- il les reçoit en entrée
(own_averages), calculées une fois sur l'ensemble des situations du joueur
(cf. pilot_run/run_pilot.py pour un exemple de calcul).

Limite assumée et à rappeler dans le registre "confirmé" : l'équité utilisée
ici est une équité Monte Carlo CONTRE UNE MAIN ADVERSE ALÉATOIRE (equity.py),
pas un calcul d'EV de push/fold correct (pas de range de call réaliste, pas
d'ajustement ICM/bounty). Le registre "amateur" ne mentionne pas cette
limite techniquement (elle n'aiderait pas un débutant), mais le verdict
reste toujours formulé comme une piste à vérifier, jamais comme une
certitude -- cohérent avec l'absence de calcul d'EV correct à ce stade.
"""
from player_level import AMATEUR, CONFIRME, normalize_level

_SUITS_FR = {"s": "♠", "h": "♥", "d": "♦", "c": "♣"}
_WIDE_RANGE_STACK_BB = 3.5  # en-dessous, pousser presque toute main est standard -- pas un verdict ici, juste pas de surprise.
_SHOVE_LOW_MARGIN = 0.05
_FOLD_HIGH_MARGIN = 0.10


def _fmt_card(card):
    rank, suit = card[0], card[1].lower()
    return f"{rank}{_SUITS_FR.get(suit, suit)}"


def _fmt_cards(cards):
    return " ".join(_fmt_card(c) for c in cards)


def _verdict(situation, equity, own_averages):
    """Renvoie une étiquette de verdict interne (pas affichée telle
    quelle) -- jamais "erreur confirmée", toujours une piste à examiner ou
    un constat de cohérence, en ligne avec l'absence de calcul d'EV correct
    à ce stade (cf. docstring du module)."""
    sit_type = situation["type"]
    stack_bb = situation["stack_bb"]
    own_avg = own_averages.get(sit_type)

    if sit_type == "pushfold_open_shove":
        if stack_bb <= _WIDE_RANGE_STACK_BB:
            return "wide_range_expected"
        if own_avg is not None and equity < own_avg - _SHOVE_LOW_MARGIN:
            return "shove_below_own_average"
        return "within_own_norm"

    if sit_type == "pushfold_open_fold":
        if own_avg is not None and equity > own_avg + _FOLD_HIGH_MARGIN:
            return "fold_above_own_average"
        return "within_own_norm"

    # pushfold_vs_shove : pas encore de seuils calibrés dans cette V1 --
    # on rapporte le constat sans verdict tranché (le choix call/fold face
    # à un tapis adverse dépend aussi de la taille du tapis adverse, pas
    # seulement de la main de Hero, ce que ce pilote ne compare pas encore).
    return "report_only"


def render(situation, equity, own_averages, declared_level):
    """Renvoie une chaîne de texte adaptée au niveau déclaré du joueur,
    pour UNE situation push/fold donnée. `equity` est l'équité Monte Carlo
    vs main aléatoire (0-1, cf. equity.py). `own_averages` est un dict
    {type_situation: équité moyenne du joueur sur ce type}."""
    level = normalize_level(declared_level)
    verdict = _verdict(situation, equity, own_averages)
    cards = _fmt_cards(situation["hero_cards"])
    stack = situation["stack_bb"]
    pos = situation.get("hero_pos", "?")
    fmt = situation.get("format_family")
    is_bounty = fmt == "bounty_mystere"

    if level == AMATEUR:
        return _render_amateur(situation, verdict, cards, stack, pos)
    return _render_confirme(situation, verdict, cards, stack, pos, equity, own_averages, is_bounty)


def _render_amateur(situation, verdict, cards, stack, pos):
    sit_type = situation["type"]

    if sit_type == "pushfold_open_shove":
        if verdict == "wide_range_expected":
            return (f"Tu as poussé tout ton tapis avec {cards}. Ça peut surprendre, mais à "
                     f"seulement {stack} jetons de big blind, c'est presque toujours la bonne "
                     f"décision, quelle que soit la main — il n'y a plus assez de jetons pour "
                     f"attendre mieux. Rien à corriger ici.")
        if verdict == "shove_below_own_average":
            return (f"Tu as poussé ton tapis avec {cards} à {stack} jetons de big blind. "
                     f"C'est une main plus faible que ce que tu pousses d'habitude à cette "
                     f"profondeur — pas forcément une erreur, mais un coup à revoir.")
        return (f"Tu as poussé ton tapis avec {cards} à {stack} jetons de big blind. "
                f"C'est cohérent avec ce que tu pousses généralement à cette profondeur.")

    if sit_type == "pushfold_open_fold":
        if verdict == "fold_above_own_average":
            return (f"Tu as jeté {cards} avec encore {stack} jetons de big blind. À ce niveau "
                     f"de stack, une main comme celle-ci est en général assez forte pour "
                     f"continuer plutôt que la jeter — un coup à regarder de plus près.")
        return (f"Tu as jeté {cards} à {stack} jetons de big blind. C'est cohérent avec ce "
                f"que tu jettes d'habitude à cette profondeur.")

    # pushfold_vs_shove
    action_fr = {"call_off": "suivi", "fold": "jeté"}.get(situation.get("action"), "joué")
    return (f"Un adversaire a poussé son tapis et tu as {action_fr} avec {cards} à "
            f"{stack} jetons de big blind.")


def _render_confirme(situation, verdict, cards, stack, pos, equity, own_averages, is_bounty):
    sit_type = situation["type"]
    own_avg = own_averages.get(sit_type)
    own_avg_txt = f", moyenne perso sur ce type {own_avg:.2f}" if own_avg is not None else ""
    bounty_caveat = (" Format à bounty progressif : l'EV réelle dépend aussi de la prime de "
                      "kill, pas seulement de l'équité — à vérifier avec un calcul ICM/bounty "
                      "avant de parler de leak." if is_bounty else "")

    if sit_type == "pushfold_open_shove":
        base = (f"Shove open {pos} à {stack}bb, {cards} (équité brute {equity:.2f} vs main "
                f"aléatoire{own_avg_txt}).")
        if verdict == "wide_range_expected":
            return base + " Cohérent avec la théorie push/fold à cette profondeur. Pas un leak."
        if verdict == "shove_below_own_average":
            return base + " Nettement en dessous de ta propre moyenne sur ce type de situation." + bounty_caveat
        return base + " Dans la norme de ta propre moyenne sur ce type de situation."

    if sit_type == "pushfold_open_fold":
        base = (f"Open-fold {pos}, {stack}bb, {cards} (équité brute {equity:.2f} vs main "
                f"aléatoire{own_avg_txt}).")
        if verdict == "fold_above_own_average":
            return base + " Nettement au-dessus de ta propre moyenne des folds de ce lot." + bounty_caveat + \
                   " Le signal brut pointe dans cette direction, mais ce n'est pas encore un calcul d'EV correct."
        return base + " Dans la norme de ta propre moyenne sur ce type de situation."

    action_fr = {"call_off": "call", "fold": "fold"}.get(situation.get("action"), "action")
    return (f"Réponse à un tapis adverse, {pos}, {stack}bb, {cards} : {action_fr} "
            f"(équité brute {equity:.2f} vs main aléatoire{own_avg_txt}). Pas encore de seuil "
            f"calibré pour ce type de situation dans cette V1.")
