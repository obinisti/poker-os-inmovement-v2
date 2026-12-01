"""
Détecteur pilote push/fold -- ajout 2026-12-01, suite à la décision du 01/12
d'évaluer le pivot MTT/tournoi. Room-agnostic comme le reste du moteur : ne
lit que la structure canonique (hand_common), jamais le texte brut.

Portée volontairement limitée pour cette première passe :
- Tables à 2 ou 3 joueurs seulement (le push/fold "pur" est le mieux défini
  heads-up/3-max ; au-delà, la théorie se complique -- hors scope ici).
- Stack effectif de Hero <= max_stack_bb (par défaut 20bb).
- Nécessite "hero_cards" connu (sinon on ne peut rien évaluer) et "bb" connu.
- Classe le format du tournoi (bounty mystère vs multiplicateur mystère vs
  inconnu) à partir du nom -- heuristique simple sur les noms Winamax
  observés dans l'historique réel d'Olivier, PAS une liste exhaustive de
  tous les formats Winamax.
"""

_FORMAT_FAMILIES = {
    "Mystery KO": "bounty_mystere",
    "Expresso": "multiplicateur_mystere",
}


def classify_format(tournament_name):
    """Renvoie la famille de format si reconnue, sinon None (inconnu --
    jamais deviné)."""
    if not tournament_name:
        return None
    return _FORMAT_FAMILIES.get(tournament_name, "autre_ou_inconnu")


def extract_pushfold_situations(hand, hero, max_stack_bb=20.0, session_id=None):
    """Renvoie une liste de 0 ou 1 situation push/fold pour cette main (type
    "pushfold_open_shove" si Hero est celui qui envoie tapis en premier,
    "pushfold_vs_shove" si Hero répond à un tapis adverse). Ignore tout le
    reste (main hors scope, cartes de Hero inconnues, stack ou bb inconnus)."""
    out = []
    hero_pos = hand.get("hero_pos")
    if hero_pos is None:
        return out
    n_seats = hand.get("n_seats")
    if n_seats is None or n_seats > 3:
        return out
    bb = hand.get("bb")
    stacks = hand.get("stacks") or {}
    if not bb or hero not in stacks:
        return out
    hero_stack_bb = stacks[hero] / bb
    if hero_stack_bb > max_stack_bb:
        return out
    hero_cards = hand.get("hero_cards")
    if hero_cards is None:
        return out

    pf = hand.get("preflop_actions", [])
    allin_names = hand.get("preflop_allin_names", set())

    hero_act = None
    someone_shoved_before_hero = False
    shover_before_hero = None
    for name, act, amt, total in pf:
        if name == hero:
            hero_act = (name, act, amt, total)
            break
        if name in allin_names:
            someone_shoved_before_hero = True
            shover_before_hero = name
    if hero_act is None:
        return out

    base = {
        "session": session_id,
        "room": hand.get("room"),
        "hero_pos": hero_pos,
        "stack_bb": round(hero_stack_bb, 1),
        "hero_cards": hero_cards,
        "n_seats": n_seats,
        "tournament_name": hand.get("tournament_name"),
        "format_family": classify_format(hand.get("tournament_name")),
    }

    if someone_shoved_before_hero:
        # Hero répond à un tapis adverse déjà posé.
        label = {"fold": "fold", "call": "call_off"}.get(hero_act[1])
        if label:
            out.append({**base, "type": "pushfold_vs_shove", "action": label})
    elif hero in allin_names and hero_act[1] == "raise":
        # Hero envoie tapis en premier (pas de raise ni de shove avant lui).
        out.append({**base, "type": "pushfold_open_shove", "action": "shove"})
    elif hero_act[1] == "fold":
        # Hero aurait pu ouvrir tapis mais a fold -- situation "open fold"
        # utile pour mesurer la range de shove réelle d'Olivier (les mains
        # qu'il refuse de pousser à ce stack, pas seulement celles qu'il pousse).
        out.append({**base, "type": "pushfold_open_fold", "action": "fold"})

    return out


def load_pushfold_situations(hands_by_session, hero, max_stack_bb=20.0):
    all_situations = []
    for session_id, hands in hands_by_session:
        for h in hands:
            all_situations.extend(extract_pushfold_situations(h, hero, max_stack_bb, session_id))
    return all_situations
