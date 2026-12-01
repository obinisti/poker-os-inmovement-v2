"""
Couche commune, indépendante de la salle de poker (room-agnostic).

Principe d'architecture (Annexe E.5 du Playbook) : le Layer 1 (Parse) est
spécifique à chaque salle (un texte de hand history différent par site), mais
DOIT produire cette même structure canonique en sortie. Les Layers 2+
(situations, métriques, détection, priorisation, recommandation) ne
connaissent QUE cette structure -- jamais le texte brut d'origine, jamais le
nom de la salle.

Structure canonique d'une main (dict) :
    {
        "hand_id": str,
        "room": str,                 # "winamax", "pokerstars", ...
        "n_seats": int,
        "pos_of_name": {name: position_label},
        "hero_pos": str | None,
        "stacks": {name: int|float},  # NOUVEAU (2026-12-01) : stack de chaque
                                       # joueur au DÉBUT de la main (avant blinds/
                                       # antes), tel que lu dans la ligne "Seat".
        "sb": int|float | None,       # NOUVEAU : montant de la petite blinde
        "bb": int|float | None,       # NOUVEAU : montant de la grosse blinde
        "ante": int|float | None,     # NOUVEAU : ante si présent, sinon None
        "preflop_actions": [(name, action, amount, total), ...],
        "flop_actions": [...],
        "turn_actions": [...],
    }

Un adaptateur de salle (room_winamax.py, room_pokerstars.py, ...) n'a qu'une
responsabilité : lire le texte propriétaire du site et retourner une liste de
dicts dans ce format. Tout le reste (positions_for_n, build_order_for_button,
extract_situations, detect.py) est partagé et ne change jamais quand on
ajoute une salle.

--------------------------------------------------------------------------
Correctifs du 2026-12-01 (audit du 01/12, confirmé sur données réelles
d'Olivier -- history.zip, 6 545 mains, 1 852 mains heads-up) :

1. Ajout de "stacks"/"sb"/"bb"/"ante" à la structure canonique. Avant ce
   correctif, le stack de chaque joueur était lu par chaque adaptateur
   (regex de la ligne "Seat") puis immédiatement jeté -- aucune profondeur de
   stack n'était calculable, alors que le Playbook v28 (§336, §357, §372)
   prévoit la profondeur de stack comme variable de segmentation sur
   plusieurs détecteurs cash, jamais codée faute de donnée disponible. C'est
   aussi le préalable technique à toute analyse push/fold ou ICM pour une
   extension tournoi/MTT.
2. build_order_for_button() : corrige l'inversion BTN/BB en heads-up.
   positions_for_n(2) renvoie ["BTN","BB"] (le bouton EST le label "BTN" en
   heads-up), mais l'ancienne construction de `order` dans chaque adaptateur
   partait toujours du siège APRÈS le bouton -- correct pour n>=3 (où le
   premier label est "SB", qui est bien le siège après le bouton), mais faux
   pour n==2, où le premier label ("BTN") doit être le bouton lui-même.
   Vérifié sur une main réelle (#2892412319235571713-10, Expresso 22/06/2023) :
   le texte source et son résumé confirment explicitement qui est au bouton ;
   l'ancien code lui donnait l'étiquette inverse. Bug présent sur les 1 852
   mains heads-up de l'historique réel testé, donc sur 28,3% des mains.
3. extract_situations() : les détecteurs #1 (BB vs BTN), #7 (steal attempt),
   #8 (defend steal) et #9 (3-bet by position) ne tenaient compte que des
   `raise` avant l'action de Hero, jamais des `call` (limps, ou callers
   intermédiaires après l'open). Un limp avant Hero en CO/BTN passait pour un
   "pot unopened" (steal valide) ; un call de la SB après l'open du BTN
   faisait passer une situation à 3 joueurs pour un pur "BB vs BTN"
   heads-up ; un call entre l'open et le 3-bet de Hero (squeeze) n'était pas
   distingué d'un 3-bet simple. Ces 4 détecteurs excluent désormais toute
   situation où un call volontaire a eu lieu avant l'action de Hero.
   Les détecteurs postflop (#2 à #6, multiway/donk bets) ne sont PAS corrigés
   dans cette passe -- périmètre volontairement limité aux bugs P0 déjà
   tracés par l'audit, voir le document de suivi du projet pour le reste.
4. La règle D.7 ("écart significatif, pas seulement volume suffisant") reste
   à coder dans detect.py, pas ici -- voir ce fichier pour une première
   implémentation, explicitement provisoire.
--------------------------------------------------------------------------
"""
from collections import defaultdict

POS_6MAX = ["SB", "BB", "UTG", "HJ", "CO", "BTN"]


def positions_for_n(n):
    """Étiquette les positions pour une table de n joueurs, dans l'ordre à
    partir de la SB jusqu'au bouton. Généralisé au-delà du 6-max (utile pour
    le SNG/MTT ou des tables courtes sur d'autres salles).

    Cas particulier n==2 (heads-up) : convention "BTN"/"BB" (le bouton est
    aussi la petite blinde en heads-up, mais l'usage courant -- trackers,
    Playbook -- l'étiquette simplement "BTN"). Voir build_order_for_button()
    pour la correspondance avec les sièges réels : c'est LÀ qu'était le bug,
    pas dans cette fonction."""
    if n == 6:
        return POS_6MAX
    if n == 2:
        return ["BTN", "BB"]
    labels = ["SB", "BB"]
    n_middle = n - 3
    middle = []
    for i in range(max(n_middle - 1, 0)):
        middle.append(f"UTG{i+1}" if n_middle - 1 > 1 else "UTG")
    if n_middle >= 1:
        middle.append("CO")
    labels += middle
    labels.append("BTN")
    return labels


def build_order_for_button(seat_nums_sorted, button_seat_num):
    """Renvoie la liste des numéros de siège dans l'ordre correspondant aux
    labels de positions_for_n(n) -- c'est-à-dire : order[i] est le siège qui
    doit recevoir labels[i].

    Pour n>=3, labels commence par "SB" : order part donc du siège
    immédiatement après le bouton et boucle jusqu'au bouton inclus (dernier
    élément = siège du bouton, qui reçoit le label "BTN").

    Pour n==2, labels = ["BTN","BB"] : le PREMIER label est le bouton
    lui-même (pas le siège après). Cas spécial nécessaire -- c'est l'endroit
    exact où l'ancien code se trompait (voir docstring du module)."""
    n = len(seat_nums_sorted)
    if n == 2:
        other_seat = next(s for s in seat_nums_sorted if s != button_seat_num)
        return [button_seat_num, other_seat]
    button_pos_in_list = seat_nums_sorted.index(button_seat_num)
    return [seat_nums_sorted[(button_pos_in_list + 1 + i) % n] for i in range(n)]


def effective_stack_bb(hand, name_a, name_b):
    """Profondeur de stack effective (en big blinds) entre deux joueurs au
    début de la main = min(stack_a, stack_b) / bb. Renvoie None si une
    donnée manque (stack ou bb inconnus) -- ne jamais extrapoler."""
    stacks = hand.get("stacks") or {}
    bb = hand.get("bb")
    if not bb or name_a not in stacks or name_b not in stacks:
        return None
    return min(stacks[name_a], stacks[name_b]) / bb


def raise_count(actions):
    return sum(1 for a in actions if a[1] == "raise")


def first_raiser(actions):
    for name, act, amt, total in actions:
        if act == "raise":
            return name
    return None


def action_of(actions, name, occurrence=1):
    """Renvoie la n-ième action de `name` dans la liste (1-indexed)."""
    count = 0
    for a in actions:
        if a[0] == name:
            count += 1
            if count == occurrence:
                return a
    return None


def _voluntary_counts_before(pf, hero):
    """Parcourt les actions préflop jusqu'à la première action de Hero et
    renvoie (raises_before, calls_before, hero_act). calls_before compte
    tout `call` volontaire avant Hero (limp en position d'ouverture, ou
    caller intermédiaire après un raise) -- c'est ce comptage qui manquait
    avant le correctif du 2026-12-01 (voir docstring du module)."""
    raises_before = 0
    calls_before = 0
    hero_act = None
    for name, act, amt, total in pf:
        if name == hero:
            hero_act = (name, act, amt, total)
            break
        if act == "raise":
            raises_before += 1
        elif act == "call":
            calls_before += 1
    return raises_before, calls_before, hero_act


def extract_situations(hand, hero, session_id=None):
    """Détecteurs pilotes (Annexe D.4.1/2/3 + E.4). Room-agnostic : ne lit
    que la structure canonique, jamais le texte d'origine ni le nom de salle."""
    out = []
    pf = hand["preflop_actions"]
    pos_of_name = hand["pos_of_name"]
    hero_pos = hand["hero_pos"]
    if hero_pos is None:
        return out

    n_raises_pf = raise_count(pf)
    opener = first_raiser(pf)
    opener_pos = pos_of_name.get(opener) if opener else None

    # --- 1. BB vs BTN preflop defense ---
    # Correctif 2026-12-01 : exige désormais calls_before_hero == 0, pour ne
    # garder que les vrais face-à-face BB vs BTN (exclut les pots à 3+ joueurs
    # où quelqu'un a callé l'open du BTN avant que Hero n'agisse).
    if hero_pos == "BB" and opener_pos == "BTN":
        raises_before_hero, calls_before_hero, hero_act = _voluntary_counts_before(pf, hero)
        if hero_act and raises_before_hero == 1 and calls_before_hero == 0:
            label = {"fold": "fold", "call": "call", "raise": "3bet"}.get(hero_act[1])
            if label:
                out.append({"type": "BB_vs_BTN_preflop", "action": label,
                            "session": session_id, "room": hand.get("room")})

    # --- 2. Fold to 3-bet (hero is opener, faces a re-raise) ---
    if opener == hero and n_raises_pf >= 2:
        hero_actions = [a for a in pf if a[0] == hero]
        if len(hero_actions) >= 2:
            second = hero_actions[1]
            label = {"fold": "fold", "call": "call", "raise": "4bet"}.get(second[1])
            if label:
                out.append({"type": "fold_to_3bet", "open_pos": hero_pos, "action": label,
                            "session": session_id, "room": hand.get("room")})

    # --- 3. Fold vs turn barrel (hero is preflop caller, SRP, faces flop cbet then turn bet) ---
    if opener and opener != hero and n_raises_pf == 1:
        hero_pf_act = action_of(pf, hero, occurrence=1)
        hero_is_caller = hero_pf_act is not None and hero_pf_act[1] == "call"
        if hero_is_caller:
            flop = hand["flop_actions"]
            opener_flop_bet = action_of(flop, opener, occurrence=1)
            hero_flop_act = action_of(flop, hero, occurrence=1)
            flop_srp_cbet_called = (
                opener_flop_bet is not None and opener_flop_bet[1] == "bet"
                and hero_flop_act is not None and hero_flop_act[1] == "call"
            )
            if flop_srp_cbet_called:
                turn = hand["turn_actions"]
                opener_turn_bet = action_of(turn, opener, occurrence=1)
                hero_turn_act = action_of(turn, hero, occurrence=1)
                if opener_turn_bet is not None and opener_turn_bet[1] == "bet" and hero_turn_act is not None:
                    label = {"fold": "fold", "call": "call", "raise": "raise"}.get(hero_turn_act[1])
                    if label:
                        out.append({"type": "fold_vs_turn_barrel", "action": label,
                                    "session": session_id, "room": hand.get("room")})

    # --- 4. Fold vs flop c-bet (D.4.2) : Hero preflop caller, SRP, face au c-bet flop.
    # Même scope que #3 mais capture la décision flop, avant le second barrel.
    if opener and opener != hero and n_raises_pf == 1:
        hero_pf_act = action_of(pf, hero, occurrence=1)
        if hero_pf_act is not None and hero_pf_act[1] == "call":
            flop = hand["flop_actions"]
            opener_flop_bet = action_of(flop, opener, occurrence=1)
            hero_flop_act = action_of(flop, hero, occurrence=1)
            if opener_flop_bet is not None and opener_flop_bet[1] == "bet" and hero_flop_act is not None:
                label = {"fold": "fold", "call": "call", "raise": "raise"}.get(hero_flop_act[1])
                if label:
                    out.append({"type": "fold_vs_flop_cbet", "action": label,
                                "session": session_id, "room": hand.get("room")})

    # --- 5. Flop c-bet frequency (D.4.3) + 6. Turn barrel after flop c-bet (D.4.5) :
    # Hero est l'agresseur préflop (SRP), main checkée jusqu'à lui au flop.
    if opener == hero and n_raises_pf == 1:
        flop = hand["flop_actions"]
        hero_flop_act = action_of(flop, hero, occurrence=1)
        if flop and flop[0][1] == "check" and hero_flop_act is not None:
            label = {"bet": "cbet", "check": "check"}.get(hero_flop_act[1])
            if label:
                out.append({"type": "flop_cbet_freq", "action": label,
                            "session": session_id, "room": hand.get("room")})
                if label == "cbet":
                    turn = hand["turn_actions"]
                    hero_turn_act = action_of(turn, hero, occurrence=1)
                    if hero_turn_act is not None:
                        tlabel = {"bet": "barrel", "check": "check"}.get(hero_turn_act[1])
                        if tlabel:
                            out.append({"type": "turn_barrel_after_cbet", "action": tlabel,
                                        "session": session_id, "room": hand.get("room")})

    # --- 7. Steal attempt (D.4.8A) : Hero en CO/BTN, pot VRAIMENT unopened, raise/fold.
    # Correctif 2026-12-01 : exige calls_before_hero == 0 en plus de
    # raises_before_hero == 0 -- un limp avant Hero n'est plus traité comme
    # un pot unopened (c'était le bug : {"call": "limp"} restait atteignable
    # même quand Hero affrontait un limp, ce qui n'est pas un steal).
    if hero_pos in ("CO", "BTN"):
        raises_before_hero, calls_before_hero, hero_act = _voluntary_counts_before(pf, hero)
        if hero_act and raises_before_hero == 0 and calls_before_hero == 0:
            label = {"raise": "open", "fold": "fold", "call": "limp"}.get(hero_act[1])
            if label:
                out.append({"type": "steal_attempt", "hero_pos": hero_pos, "action": label,
                            "session": session_id, "room": hand.get("room")})

    # --- 8. Defend vs steal (D.4.8B) : Hero SB vs CO/BTN, ou BB vs CO.
    # Scope volontairement disjoint de #1 (BB vs BTN) pour éviter la redondance
    # signalée en D.4.8 -- BB vs BTN reste couvert exclusivement par le détecteur #1.
    # Correctif 2026-12-01 : calls_before_hero == 0 (même raisonnement que #1).
    if (hero_pos == "SB" and opener_pos in ("CO", "BTN")) or (hero_pos == "BB" and opener_pos == "CO"):
        raises_before_hero, calls_before_hero, hero_act = _voluntary_counts_before(pf, hero)
        if hero_act and raises_before_hero == 1 and calls_before_hero == 0:
            label = {"fold": "fold", "call": "call", "raise": "3bet"}.get(hero_act[1])
            if label:
                out.append({"type": "defend_steal", "hero_pos": hero_pos, "opener_pos": opener_pos,
                            "action": label, "session": session_id, "room": hand.get("room")})

    # --- 9. 3-bet frequency by position (D.4.6) : Hero face à N'IMPORTE QUEL open
    # (comparaison V1 = contre soi-même, distribution inter-positions).
    # Attention : on compte les relances AVANT l'action de Hero, pas le nombre
    # total de relances de la main -- sinon un 3-bet de Hero (qui ajoute une
    # relance) exclurait à tort tous les cas "3bet" du calcul (bug corrigé
    # 2026-08-30, détecté au premier test du pipeline sur données synthétiques).
    # Correctif 2026-12-01 : calls_before_hero == 0 -- exclut les squeezes
    # (un call entre l'open et l'action de Hero change la situation).
    if opener and opener != hero and opener_pos != hero_pos:
        raises_before_hero, calls_before_hero, hero_pf_act = _voluntary_counts_before(pf, hero)
        if hero_pf_act is not None and raises_before_hero == 1 and calls_before_hero == 0:
            label = {"fold": "fold", "call": "call", "raise": "3bet"}.get(hero_pf_act[1])
            if label:
                out.append({"type": "threebet_freq_by_position", "hero_pos": hero_pos,
                            "action": label, "session": session_id, "room": hand.get("room")})

    return out


def load_situations(hands_by_session, hero):
    """hands_by_session: liste de (session_id, [hand, hand, ...]) déjà
    parsées par N'IMPORTE QUEL adaptateur de salle. Room-agnostic."""
    all_situations = []
    total_hands = 0
    for session_id, hands in hands_by_session:
        total_hands += len(hands)
        for h in hands:
            all_situations.extend(extract_situations(h, hero, session_id))
    return total_hands, all_situations
