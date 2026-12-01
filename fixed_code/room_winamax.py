"""
Adaptateur de salle : Winamax (cash game + tournoi).
Texte propriétaire Winamax -> structure canonique (hand_common).

Durci contre les formats réels rencontrés lors du stress-test sur tournoi
(2026-08-17) : antes ("60/250/500"), stacks avec bounty ("52907, 9€ bounty"),
bouton pointant vers un siège absent de la main (joueur déjà éliminé).
"""
import os
import re
import glob

from hand_common import positions_for_n, build_order_for_button

ROOM = "winamax"

HEADER_RE = re.compile(r"HandId: (#\S+) - Holdem no limit \((\d+)/(\d+)(?:/(\d+))?\) - (\S+) (\S+) UTC")
TABLE_RE = re.compile(r"Seat #(\d+) is the button")
# Correctif 2026-12-01 : (\S+) supposait un pseudo sans espace. Un pseudo
# Winamax réel peut contenir des espaces ("LetsGo Vinoo", "Dr. Jackson",
# "THE barajas") -- (\S+) ne captait alors que le premier mot, la suite
# ("Vinoo (36820...") ne correspondait plus au reste du motif, et tout le
# siège (y compris, potentiellement, celui du bouton) disparaissait de la
# main. (.+?) non-gourmand capture le pseudo complet jusqu'au premier
# "(<chiffres>" rencontré, ce qui couvre aussi bien les pseudos à un seul
# mot que les pseudos à plusieurs mots. Voir la preuve sur donnée réelle
# (history.zip) : ce bug explique 664 des 757 échecs de parsing observés
# (460 button_seat_missing_from_seats + 204 less_than_2_seats).
SEAT_RE = re.compile(r"Seat (\d+): (.+?) \((\d+)(?:,[^)]*)?\)$")
DEALT_RE = re.compile(r"^Dealt to (\S+) \[(\w\w) (\w\w)\]")
FOLD_RE = re.compile(r"^(\S+) folds$")
CALL_RE = re.compile(r"^(\S+) calls (\d+)")
RAISE_RE = re.compile(r"^(\S+) raises (\d+) to (\d+)")
BET_RE = re.compile(r"^(\S+) bets (\d+)")
CHECK_RE = re.compile(r"^(\S+) checks$")
# Nom du format de tournoi, pour pouvoir distinguer plus tard les formats à
# bounty mystère (ex. Mystery KO) des formats à prize pool fixe/multiplicateur
# mystère (ex. Expresso) -- nécessaire pour tout calcul d'EV correct en
# push/fold (ajout 2026-12-01, voir hand_common.py).
TOURNAMENT_NAME_RE = re.compile(r'Tournament\s+"([^"]+)"')
# Détecte un all-in explicite (texte Winamax : "X raises A to B and is all-in"
# ou "X calls A and is all-in") -- utilisé par pushfold.py pour repérer un
# vrai shove, pas juste un gros raise.
ALLIN_RE = re.compile(r"^(\S+) .* and is all-in$")


def _parse_actions(action_lines):
    acts = []
    for l in action_lines:
        if FOLD_RE.match(l):
            acts.append((FOLD_RE.match(l).group(1), "fold", None, None))
        elif RAISE_RE.match(l):
            mm = RAISE_RE.match(l)
            acts.append((mm.group(1), "raise", int(mm.group(2)), int(mm.group(3))))
        elif CALL_RE.match(l):
            mm = CALL_RE.match(l)
            acts.append((mm.group(1), "call", int(mm.group(2)), None))
        elif BET_RE.match(l):
            mm = BET_RE.match(l)
            acts.append((mm.group(1), "bet", int(mm.group(2)), None))
        elif CHECK_RE.match(l):
            acts.append((CHECK_RE.match(l).group(1), "check", None, None))
    return acts


def parse_hand(lines, hero):
    header = lines[0]
    m = HEADER_RE.search(header)
    if not m:
        raise ValueError("header_no_match")
    hand_id = m.group(1)
    sb = int(m.group(2))
    bb = int(m.group(3))
    ante = int(m.group(4)) if m.group(4) else None

    table_line = lines[1]
    tm = TABLE_RE.search(table_line)
    if not tm:
        raise ValueError("table_line_no_button")
    button_seat_num = int(tm.group(1))

    seats = {}
    stacks = {}
    idx = 2
    while idx < len(lines) and lines[idx].startswith("Seat "):
        sm = SEAT_RE.match(lines[idx])
        if sm:
            seat_num, name, stack = int(sm.group(1)), sm.group(2), int(sm.group(3))
            seats[seat_num] = name
            stacks[name] = stack
        idx += 1

    n = len(seats)
    if n < 2:
        raise ValueError("less_than_2_seats")
    seat_nums_sorted = sorted(seats.keys())
    if button_seat_num not in seat_nums_sorted:
        # Cas légitime, pas un bug : règle du "dead button". Un joueur
        # éliminé juste avant cette main laisse le bouton sur un siège
        # vide pour UNE main -- confirmé sur donnée réelle (history.zip) :
        # la SB/BB suivent bien les sièges occupés suivants dans l'ordre,
        # sans joueur réel au bouton. Il n'existe donc aucune attribution
        # sûre de l'étiquette "BTN" à un joueur réel pour cette main --
        # deviner introduirait une vraie erreur de position (pire que
        # l'exclusion). Main exclue volontairement (~1,5% du volume,
        # 110/7302 sur history.zip après le correctif SEAT_RE du 2026-12-01).
        raise ValueError("dead_button_seat_vacant")
    # Correctif 2026-12-01 : build_order_for_button() gère correctement le
    # cas heads-up (n==2), là où l'ancienne construction inversait BTN/BB --
    # voir hand_common.py pour le détail et la preuve sur donnée réelle.
    order = build_order_for_button(seat_nums_sorted, button_seat_num)
    labels = positions_for_n(n)
    pos_of_name = {}
    for lbl, seat_num in zip(labels, order):
        pos_of_name[seats[seat_num]] = lbl

    def find_idx(marker):
        for i, l in enumerate(lines):
            if l.startswith(marker):
                return i
        return None

    idx_preflop = find_idx("*** PRE-FLOP ***")
    if idx_preflop is None:
        raise ValueError("no_preflop_marker")
    idx_flop = find_idx("*** FLOP ***")
    idx_turn = find_idx("*** TURN ***")
    idx_river = find_idx("*** RIVER ***")
    idx_show = find_idx("*** SHOW DOWN ***")
    idx_summary = find_idx("*** SUMMARY ***")

    # Correctif 2026-12-01 : la ligne "Dealt to HERO [Xx Yx]" était filtrée
    # puis jetée -- les cartes de Hero n'étaient captées nulle part. Or toute
    # analyse de range (push/fold vs Nash/ICM, composition d'un 3-bet, etc.)
    # en a besoin. Capturée ici dans "hero_cards" (None si absente -- ex. main
    # où Hero n'a pas été servi, cas rare mais possible en fin de tournoi).
    # La ligne "Dealt to X [..]" apparaît AVANT "*** PRE-FLOP ***" (dans la
    # section ANTE/BLINDS), pas après -- chercher sur l'ensemble des lignes.
    hero_cards = None
    for l in lines:
        dm = DEALT_RE.match(l)
        if dm and dm.group(1) == hero:
            hero_cards = (dm.group(2), dm.group(3))
            break

    section_bounds = [i for i in [idx_flop, idx_turn, idx_river, idx_show, idx_summary, len(lines)] if i is not None]
    preflop_end = min([b for b in section_bounds if b > idx_preflop], default=len(lines))
    preflop_lines = [l for l in lines[idx_preflop + 1: preflop_end] if not l.startswith("Dealt to")]
    preflop_actions = _parse_actions(preflop_lines)
    preflop_allin_names = {m.group(1) for m in (ALLIN_RE.match(l) for l in preflop_lines) if m}

    tm_name = TOURNAMENT_NAME_RE.search(header)
    tournament_name = tm_name.group(1) if tm_name else None

    flop_actions, turn_actions = [], []
    if idx_flop is not None:
        end_f = min([b for b in section_bounds if b > idx_flop], default=len(lines))
        flop_actions = _parse_actions(lines[idx_flop + 1:end_f])
    if idx_turn is not None:
        end_t = min([b for b in section_bounds if b > idx_turn], default=len(lines))
        turn_actions = _parse_actions(lines[idx_turn + 1:end_t])

    return {
        "hand_id": hand_id,
        "room": ROOM,
        "n_seats": n,
        "pos_of_name": pos_of_name,
        "hero_pos": pos_of_name.get(hero),
        "stacks": stacks,
        "sb": sb,
        "bb": bb,
        "ante": ante,
        "hero_cards": hero_cards,
        "tournament_name": tournament_name,
        "preflop_allin_names": preflop_allin_names,
        "preflop_actions": preflop_actions,
        "flop_actions": flop_actions,
        "turn_actions": turn_actions,
    }


def parse_file(path, hero):
    with open(path, encoding="utf-8") as f:
        content = f.read()
    blocks = [b for b in content.split("\n\n") if b.strip()]
    hands, errors = [], []
    for b in blocks:
        lines = b.strip().split("\n")
        try:
            hands.append(parse_hand(lines, hero))
        except Exception as e:
            errors.append(str(e))
    return hands, errors


def load_all(directory, hero, exclude_summary=True):
    """Retourne (hands_by_session, total_errors) prêt pour hand_common.load_situations."""
    files = sorted(glob.glob(os.path.join(directory, "*.txt")))
    if exclude_summary:
        files = [f for f in files if "_summary" not in f]
    hands_by_session = []
    all_errors = []
    # Les exports ne donnent pas de frontière de session fiable : un fichier
    # peut contenir plusieurs sessions et plusieurs fichiers peuvent n'en être qu'une.
    for path in files:
        hands, errors = parse_file(path, hero)
        hands_by_session.append((None, hands))
        all_errors.extend(errors)
    return hands_by_session, len(files), all_errors
