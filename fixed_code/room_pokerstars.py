"""
Adaptateur de salle : PokerStars (cash game).
Texte propriétaire PokerStars -> structure canonique (hand_common).

IMPORTANT -- statut de cet adaptateur (2026-08-17) : écrit à partir du format
PokerStars documenté publiquement (largement standardisé, utilisé comme
référence par la plupart des HUD/trackers), PAS ENCORE VALIDÉ sur un vrai
fichier PokerStars exporté. Contrairement à l'adaptateur Winamax (durci sur
7209 vraies mains de tournoi), celui-ci n'a été testé que sur des mains
d'exemple construites à la main, au format documenté. À faire dès qu'un
premier fichier réel PokerStars est disponible : même démarche de stress-test
que pour Winamax (cf. Annexe E.5).

Différences structurelles avec Winamax, gérées ici :
  - En-tête : devise/format monétaire ("$0.50/$1.00 USD") au lieu de jetons
    entiers, et "PokerStars Hand #N:" au lieu de "HandId: #N".
  - Sièges : "Seat 1: Name ($105.20 in chips)" (montant décimal + " in chips")
    au lieu de "Seat 1: Name (500)".
  - Actions : "Name: raises $2 to $3" (deux-points après le nom) au lieu de
    "Name raises 40 to 60" (pas de deux-points).
  - Marqueur de début de préflop : "*** HOLE CARDS ***" au lieu de
    "*** PRE-FLOP ***".
"""
import os
import re
import glob

from hand_common import positions_for_n, build_order_for_button

ROOM = "pokerstars"

HEADER_RE = re.compile(r"PokerStars\s+(?:Hand|Game)\s+#(\d+):\s+Hold'em No Limit \(\$?([\d.]+)/\$?([\d.]+)(?:\s+\w+)?\)")
TABLE_RE = re.compile(r"Seat #(\d+) is the button")
# Noms de joueurs : PokerStars autorise les espaces dans les pseudos (confirmé par la
# librairie pokerregion/poker, référence de facto pour ce format) -- ".+?" non-greedy
# au lieu de "\S+" utilisé initialement (qui aurait cassé sur un pseudo avec espace).
SEAT_RE = re.compile(r"Seat (\d+): (.+?) \(\$?([\d.]+) in chips\)")
FOLD_RE = re.compile(r"^(.+?): folds$")
CALL_RE = re.compile(r"^(.+?): calls \$?([\d.]+)")
RAISE_RE = re.compile(r"^(.+?): raises \$?([\d.]+) to \$?([\d.]+)")
BET_RE = re.compile(r"^(.+?): bets \$?([\d.]+)")
CHECK_RE = re.compile(r"^(.+?): checks$")
# Lignes rencontrées dans le texte réel mais non pertinentes pour nos 3 détecteurs
# (ignorées silencieusement -- ne matchent aucune regex ci-dessus, donc pas d'erreur) :
# "Uncalled bet ($X) returned to Name", "Name: doesn't show hand [...]",
# "Name collected $X from pot", "Name said, "texte"" (chat).


def _parse_actions(action_lines):
    acts = []
    for l in action_lines:
        if FOLD_RE.match(l):
            acts.append((FOLD_RE.match(l).group(1), "fold", None, None))
        elif RAISE_RE.match(l):
            mm = RAISE_RE.match(l)
            acts.append((mm.group(1), "raise", float(mm.group(2)), float(mm.group(3))))
        elif CALL_RE.match(l):
            mm = CALL_RE.match(l)
            acts.append((mm.group(1), "call", float(mm.group(2)), None))
        elif BET_RE.match(l):
            mm = BET_RE.match(l)
            acts.append((mm.group(1), "bet", float(mm.group(2)), None))
        elif CHECK_RE.match(l):
            acts.append((CHECK_RE.match(l).group(1), "check", None, None))
    return acts


def parse_hand(lines, hero):
    header = lines[0]
    m = HEADER_RE.search(header)
    if not m:
        raise ValueError("header_no_match")
    hand_id = m.group(1)
    sb = float(m.group(2))
    bb = float(m.group(3))
    # Ante non capturé par ce HEADER_RE (format PokerStars le pose en ligne
    # séparée "posts the ante", pas dans l'en-tête) -- laissé à None, pas
    # encore implémenté. Ne pas déduire un ante à 0 : None = inconnu.
    ante = None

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
            seat_num, name, stack = int(sm.group(1)), sm.group(2), float(sm.group(3))
            seats[seat_num] = name
            stacks[name] = stack
        idx += 1

    n = len(seats)
    if n < 2:
        raise ValueError("less_than_2_seats")
    seat_nums_sorted = sorted(seats.keys())
    if button_seat_num not in seat_nums_sorted:
        raise ValueError("button_seat_missing_from_seats")
    # Correctif 2026-12-01 : voir room_winamax.py / hand_common.py pour le
    # détail du bug d'inversion BTN/BB en heads-up (même construction buguée
    # ici, même correctif).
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

    idx_preflop = find_idx("*** HOLE CARDS ***")
    if idx_preflop is None:
        raise ValueError("no_preflop_marker")
    idx_flop = find_idx("*** FLOP ***")
    idx_turn = find_idx("*** TURN ***")
    idx_river = find_idx("*** RIVER ***")
    idx_show = find_idx("*** SHOW DOWN ***")
    idx_summary = find_idx("*** SUMMARY ***")

    section_bounds = [i for i in [idx_flop, idx_turn, idx_river, idx_show, idx_summary, len(lines)] if i is not None]
    preflop_end = min([b for b in section_bounds if b > idx_preflop], default=len(lines))
    preflop_lines = [l for l in lines[idx_preflop + 1: preflop_end] if not l.startswith("Dealt to")]
    preflop_actions = _parse_actions(preflop_lines)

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


def load_all(directory, hero):
    files = sorted(glob.glob(os.path.join(directory, "*.txt")))
    hands_by_session = []
    all_errors = []
    # Les exports ne donnent pas de frontière de session fiable : un fichier
    # peut contenir plusieurs sessions et plusieurs fichiers peuvent n'en être qu'une.
    for path in files:
        hands, errors = parse_file(path, hero)
        hands_by_session.append((None, hands))
        all_errors.extend(errors)
    return hands_by_session, len(files), all_errors
