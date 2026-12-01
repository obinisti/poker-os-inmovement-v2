"""
Adaptateur de salle : GGPoker / GGNetwork (cash game).
Texte propriétaire GGPoker (export officiel PokerCraft) -> structure
canonique (hand_common).

IMPORTANT -- statut de cet adaptateur (2026-08-17) : contrairement au premier
jet de l'adaptateur PokerStars (écrit à partir de la documentation publique
puis seulement durci après coup), celui-ci est écrit DIRECTEMENT à partir de
deux vraies hand histories GGPoker complètes, postées par des joueurs réels
sur le forum officiel PokerTracker (support technique GGPoker, nov-dec 2019) :
  - https://www.pokertracker.com/forums/viewtopic.php?t=97829&p=353432
Confirmé également par la configuration guide officielle PokerTracker 4 pour
GGPoker (export via PokerCraft, 90 jours, "Get Hands From Disk") :
  - https://docs.pokertracker.com/pt4/site-configuration/ggpoker-configuration-guide/
N'a donc jamais été "deviné" -- mais reste non testé sur un gros volume réel
(contrairement à l'adaptateur Winamax, durci sur 7209 vraies mains de
tournoi). À faire dès qu'un vrai export GGPoker volumineux est disponible :
même démarche de stress-test que pour Winamax (cf. Annexe E.6).

Différences structurelles avec PokerStars (dont le format est très proche) :
  - En-tête : "Poker Hand #RC57841036:" (pas de préfixe "PokerStars"), et
    l'identifiant de main mélange lettres et chiffres selon le type de jeu
    (RC = Rush & Cash, OM = Omaha, etc.) -- jamais purement numérique.
  - Un seul timestamp (pas de double fuseau horaire ET/local comme PokerStars).
  - Le joueur qui exporte son historique est TOUJOURS nommé littéralement
    "Hero" dans le fichier (confirmé par le support PokerTracker : « You need
    to search for 'Hero' and not your actual screenname »). Les adversaires
    sont anonymisés sous forme de chaînes hexadécimales aléatoires
    (ex. "353b127e") -- traités comme un nom de joueur normal par le parseur,
    peu importe leur forme.
  - Lignes "Dealt to X" présentes pour CHAQUE siège (pas seulement Hero),
    mais seule celle de Hero contient les cartes -- ignorées de la même façon
    pour tous les sièges (elles ne portent pas d'action).
  - Fonctionnalité "Run It Twice / Three Times" (répandue sur GGPoker,
    notamment en Rush & Cash) : les marqueurs de rue deviennent "*** FIRST
    FLOP ***", "*** SECOND FLOP ***", "*** FIRST TURN ***", etc. au lieu de
    "*** FLOP ***" / "*** TURN ***". Le tag "FIRST" est reconnu comme
    équivalent au marqueur normal (borne correctement la fin du préflop) ;
    les runs multiples n'ajoutent jamais de vraie décision flop/turn (tout le
    tapis est déjà engagé avant que les cartes ne tombent), donc rien à
    extraire au-delà -- comportement attendu, pas une erreur de parsing.
"""
import os
import re
import glob

from hand_common import positions_for_n, build_order_for_button

ROOM = "ggpoker"

HEADER_RE = re.compile(r"Poker Hand #(\w+): Hold'em No Limit \(\$?([\d.]+)/\$?([\d.]+)\)")
TABLE_RE = re.compile(r"Seat #(\d+) is the button")
# Pseudos anonymisés en hexadécimal pour les adversaires, "Hero" en clair pour
# le joueur qui exporte -- dans les deux cas ".+?" suffit (pas d'espaces
# rencontrés dans les pseudos anonymisés, mais on reste tolérant).
SEAT_RE = re.compile(r"Seat (\d+): (.+?) \(\$?([\d.]+) in chips\)")
FOLD_RE = re.compile(r"^(.+?): folds$")
CALL_RE = re.compile(r"^(.+?): calls \$?([\d.]+)")
RAISE_RE = re.compile(r"^(.+?): raises \$?([\d.]+) to \$?([\d.]+)")
BET_RE = re.compile(r"^(.+?): bets \$?([\d.]+)")
CHECK_RE = re.compile(r"^(.+?): checks$")
# Lignes rencontrées dans le texte réel mais non pertinentes pour nos 3
# détecteurs (ignorées silencieusement -- ne matchent aucune regex ci-dessus) :
# "Dealt to Name [...]", "Name: posts small/big blind $X", "Cash Drop to Pot
# : total $X", "Name: shows [...] (...)", "Name collected $X from pot",
# "Uncalled bet ($X) returned to Name", "Seat N: Name (...) showed/folded...".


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
    # Ante non capturé par ce HEADER_RE -- laissé à None (inconnu), pas
    # implémenté dans cette passe.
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

    def find_idx(*markers):
        for i, l in enumerate(lines):
            if any(l.startswith(mk) for mk in markers):
                return i
        return None

    idx_preflop = find_idx("*** HOLE CARDS ***")
    if idx_preflop is None:
        raise ValueError("no_preflop_marker")
    # Tolère le format "Run It Twice/Three Times" de GGPoker : "*** FIRST
    # FLOP ***" etc. borne le préflop tout aussi bien que "*** FLOP ***".
    idx_flop = find_idx("*** FLOP ***", "*** FIRST FLOP ***")
    idx_turn = find_idx("*** TURN ***", "*** FIRST TURN ***")
    idx_river = find_idx("*** RIVER ***", "*** FIRST RIVER ***")
    idx_show = find_idx("*** SHOWDOWN ***", "*** FIRST SHOWDOWN ***")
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


def parse_file(path, hero="Hero"):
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


def load_all(directory, hero="Hero"):
    """Note : sur GGPoker, `hero` vaut quasi toujours littéralement "Hero"
    (le joueur qui exporte son historique via PokerCraft est systématiquement
    anonymisé sous ce nom dans son propre fichier) -- contrairement à
    Winamax/PokerStars où `hero` est le vrai pseudo du joueur."""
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
