"""
Générateur de hand histories synthétiques (format Winamax cash game, 6-max NLHE)
pour le dry-run de l'Opportunity Detection Engine v1 (Poker OS).

Ce jeu de données est FICTIF, généré pour tester le pipeline détection -> scoring -> rapport.
Trois leaks sont injectés délibérément, correspondant aux 3 détecteurs pilotes de l'Annexe E.4 :
  - BB vs BTN preflop defense : sur-fold marqué
  - Fold vs turn barrel (SRP) : sur-fold marqué face au second barrel
  - Fold to 3-bet : sur-fold concentré sur les opens depuis BTN
"""
import random
import os

random.seed(42)

OUT_DIR = "/sessions/adoring-funny-archimedes/mnt/outputs/synthetic_history"
os.makedirs(OUT_DIR, exist_ok=True)

HERO = "TestHero"
VILLAINS = ["Villain_A", "Villain_B", "Villain_C", "Villain_D", "Villain_E"]
POSITIONS_ORDER = ["UTG", "HJ", "CO", "BTN", "SB", "BB"]  # ordre d'action preflop

RANKS = "23456789TJQKA"
SUITS = "cdhs"

def rand_card(excluded):
    while True:
        c = random.choice(RANKS) + random.choice(SUITS)
        if c not in excluded:
            excluded.add(c)
            return c

def deal_board(n, excluded):
    return [rand_card(excluded) for _ in range(n)]

def fmt_cards(cards):
    return " ".join(cards)

hand_counter = 1000000
def next_hand_id():
    global hand_counter
    hand_counter += 1
    return f"#{hand_counter}00000000-1-1700000000"

TABLE_NAMES = ["Alesia 06", "Nice 5", "Deauville 9", "Cannes 3", "Biarritz 7"]

def new_session_players():
    """6 seats: Hero + 5 villains, ordre de sièges fixe, le bouton tourne."""
    return [HERO] + VILLAINS

def play_hand(seat_players, button_seat_idx, stakes=(5, 10), stack=1000):
    """
    seat_players: liste de 6 noms, index = numéro de siège (0-5)
    button_seat_idx: index du bouton dans seat_players
    Retourne (hand_text, situations) où situations est une liste de dict décrivant
    les situations détectées pour Hero dans cette main (pour vérification / stats).
    """
    n = 6
    order_idx = [(button_seat_idx + 1 + i) % n for i in range(n)]  # SB, BB, UTG, HJ, CO, BTN
    # position map: order_idx[0]=SB, [1]=BB, [2]=UTG, [3]=HJ, [4]=CO, [5]=BTN
    pos_of_seat = {}
    labels = ["SB", "BB", "UTG", "HJ", "CO", "BTN"]
    for lbl, idx in zip(labels, order_idx):
        pos_of_seat[idx] = lbl

    sb_seat = order_idx[0]
    bb_seat = order_idx[1]
    acting_order_preflop = [order_idx[2], order_idx[3], order_idx[4], order_idx[5], order_idx[0], order_idx[1]]
    # UTG, HJ, CO, BTN, SB, BB

    stacks = {i: stack for i in range(n)}
    excluded = set()
    board_full = deal_board(5, excluded)
    hero_seat = seat_players.index(HERO)
    hero_hole = [rand_card(excluded), rand_card(excluded)]

    lines = []
    situations = []

    sb, bb = stakes
    stacks[sb_seat] -= sb
    stacks[bb_seat] -= bb
    pot = sb + bb
    current_bet = bb
    committed = {i: 0 for i in range(n)}
    committed[sb_seat] = sb
    committed[bb_seat] = bb
    folded = set()

    lines.append(f"Winamax Poker - CashGame - HandId: {next_hand_id()} - Holdem no limit ({sb}/{bb}) - DATEPLACEHOLDER UTC")
    table_name = random.choice(TABLE_NAMES)
    lines.append(f"Table: '{table_name}' 6-max (real money) Seat #{button_seat_idx + 1} is the button")
    for i in range(n):
        lines.append(f"Seat {i + 1}: {seat_players[i]} ({stacks[i] + committed[i]})")
    lines.append("*** ANTE/BLINDS ***")
    lines.append(f"{seat_players[sb_seat]} posts small blind {sb}")
    lines.append(f"{seat_players[bb_seat]} posts big blind {bb}")
    lines.append("*** PRE-FLOP ***")
    lines.append(f"Dealt to {HERO} [{fmt_cards(hero_hole)}]")

    # --- Preflop betting ---
    opener_seat = None
    opener_pos = None
    num_raises = 0
    callers = set()
    hero_preflop_action = None
    hero_open_pos = None
    threebet_seat = None

    def villain_open_prob(pos):
        return {"UTG": 0.14, "HJ": 0.18, "CO": 0.24, "BTN": 0.40, "SB": 0.30}.get(pos, 0.15)

    def villain_3bet_prob():
        return 0.09

    def villain_vs_3bet_fold_prob():
        return 0.55

    active = [i for i in range(n)]
    acted_this_round = set()

    # Simplified single-street preflop sequence: iterate acting order once, then a raise triggers
    # a follow-up loop for players after the raiser (only one extra raise level modeled: the 3-bet).
    i_ptr = 0
    seq = list(acting_order_preflop)
    seat_ptr = 0
    while seat_ptr < len(seq):
        seat = seq[seat_ptr]
        seat_ptr += 1
        if seat in folded:
            continue
        pos = pos_of_seat[seat]
        name = seat_players[seat]
        to_call = current_bet - committed[seat]

        if name == HERO:
            if opener_seat is None:
                # Hero decides to open or fold
                if pos == "BTN":
                    open_now = random.random() < 0.60  # LEAK 3 setup: hero open BTN freq
                else:
                    open_now = random.random() < {"UTG": 0.16, "HJ": 0.20, "CO": 0.28, "SB": 0.30, "BB": 0.0}.get(pos, 0.18)
                if open_now:
                    raise_to = current_bet * 3
                    add = raise_to - committed[seat]
                    stacks[seat] -= add
                    committed[seat] = raise_to
                    current_bet = raise_to
                    pot += add
                    opener_seat = seat
                    opener_pos = pos
                    hero_open_pos = pos
                    lines.append(f"{name} raises {add} to {raise_to}")
                    num_raises += 1
                else:
                    folded.add(seat)
                    lines.append(f"{name} folds")
                # D.4.8A steal attempt: Hero unopened pot from CO/BTN
                if pos in ("CO", "BTN"):
                    situations.append({"type": "steal_attempt", "hero_pos": pos,
                                        "action": "open" if open_now else "fold"})
            elif opener_seat is not None and threebet_seat is None and opener_seat != seat:
                # Facing an open (no 3-bet yet)
                opener_name = seat_players[opener_seat]
                is_btn_open_vs_bb = (pos == "BB" and opener_pos == "BTN" and num_raises == 1)
                if is_btn_open_vs_bb:
                    # LEAK 1: BB vs BTN defense — sur-fold
                    r = random.random()
                    if r < 0.78:
                        folded.add(seat)
                        lines.append(f"{name} folds")
                        hero_preflop_action = "fold"
                    elif r < 0.95:
                        add = to_call
                        stacks[seat] -= add
                        committed[seat] += add
                        pot += add
                        lines.append(f"{name} calls {add}")
                        hero_preflop_action = "call"
                        callers.add(seat)
                    else:
                        raise_to = current_bet * 3
                        add = raise_to - committed[seat]
                        stacks[seat] -= add
                        committed[seat] = raise_to
                        current_bet = raise_to
                        pot += add
                        threebet_seat = seat
                        lines.append(f"{name} raises {add} to {raise_to}")
                        hero_preflop_action = "3bet"
                        num_raises += 1
                    situations.append({"type": "BB_vs_BTN_preflop", "action": hero_preflop_action})
                else:
                    # generic flat-call frequency for hero facing an open elsewhere
                    # LEAK 6 setup (D.4.6): 3-bet freq volontairement inégale par position --
                    # Hero 3-bet beaucoup plus souvent depuis SB/BB que depuis CO/HJ.
                    threebet_p = {"SB": 0.22, "BB": 0.20}.get(pos, 0.07)
                    # LEAK 8B setup (D.4.8): sur-fold quand Hero défend SB/BB face à un steal CO/BTN.
                    is_defend_spot = (pos == "SB" and opener_pos in ("CO", "BTN")) or (pos == "BB" and opener_pos == "CO")
                    fold_p = 0.72 if is_defend_spot else 0.60
                    r = random.random()
                    if r < threebet_p:
                        raise_to = current_bet * 3
                        add = raise_to - committed[seat]
                        stacks[seat] -= add
                        committed[seat] = raise_to
                        current_bet = raise_to
                        pot += add
                        threebet_seat = seat
                        lines.append(f"{name} raises {add} to {raise_to}")
                        num_raises += 1
                        hero_preflop_action = "3bet"
                    elif r < threebet_p + (1 - fold_p - threebet_p if fold_p + threebet_p < 1 else 0):
                        add = to_call
                        stacks[seat] -= add
                        committed[seat] += add
                        pot += add
                        lines.append(f"{name} calls {add}")
                        hero_preflop_action = "call_generic"
                        callers.add(seat)
                    else:
                        folded.add(seat)
                        lines.append(f"{name} folds")
                        hero_preflop_action = "fold"
                    situations.append({"type": "threebet_freq_by_position", "hero_pos": pos,
                                        "action": hero_preflop_action})
                    if is_defend_spot:
                        situations.append({"type": "defend_steal", "hero_pos": pos, "opener_pos": opener_pos,
                                            "action": hero_preflop_action})
            elif threebet_seat is not None and seat == opener_seat:
                # Hero opened, now facing a 3-bet (this is the ONLY path here since threebet_seat set by villain later too - handled below)
                pass
        else:
            # Villain logic
            if opener_seat is None:
                if random.random() < villain_open_prob(pos):
                    raise_to = current_bet * 3
                    add = raise_to - committed[seat]
                    stacks[seat] -= add
                    committed[seat] = raise_to
                    current_bet = raise_to
                    pot += add
                    opener_seat = seat
                    opener_pos = pos
                    lines.append(f"{name} raises {add} to {raise_to}")
                    num_raises += 1
                else:
                    folded.add(seat)
                    lines.append(f"{name} folds")
            elif threebet_seat is None and seat != opener_seat:
                # facing hero's or villain's open
                is_vs_hero_btn_open = (opener_seat == hero_seat and hero_open_pos == "BTN")
                threebet_p = 0.18 if is_vs_hero_btn_open else villain_3bet_prob()  # LEAK 3 setup
                r = random.random()
                if r < threebet_p:
                    raise_to = current_bet * 3
                    add = raise_to - committed[seat]
                    stacks[seat] -= add
                    committed[seat] = raise_to
                    current_bet = raise_to
                    pot += add
                    threebet_seat = seat
                    lines.append(f"{name} raises {add} to {raise_to}")
                    num_raises += 1
                elif r < threebet_p + 0.20:
                    add = to_call
                    stacks[seat] -= add
                    committed[seat] += add
                    pot += add
                    lines.append(f"{name} calls {add}")
                    callers.add(seat)
                else:
                    folded.add(seat)
                    lines.append(f"{name} folds")
            else:
                # facing a 3-bet already (only opener needs to react, others already folded mostly)
                if seat == opener_seat and seat != hero_seat:
                    if random.random() < villain_vs_3bet_fold_prob():
                        folded.add(seat)
                        lines.append(f"{name} folds")
                    else:
                        add = to_call
                        stacks[seat] -= add
                        committed[seat] += add
                        pot += add
                        lines.append(f"{name} calls {add}")
                        callers.add(seat)
                elif seat not in folded and committed[seat] < current_bet:
                    folded.add(seat)
                    lines.append(f"{name} folds")

        # if a new raise happened this street, extend the sequence so players after get another turn
        if seat == opener_seat or seat == threebet_seat:
            remaining = [s for s in seq[seat_ptr:] if s not in folded]
            # add players before the raiser back in (already handled by natural order for simplicity)

    # Handle hero facing a 3-bet after opening (fold-to-3bet detector)
    hero_facing_3bet_action = None
    if opener_seat == hero_seat and threebet_seat is not None and threebet_seat != hero_seat and hero_seat not in folded:
        to_call = current_bet - committed[hero_seat]
        is_btn_open = (hero_open_pos == "BTN")
        if is_btn_open:
            r = random.random()  # LEAK 3: over-fold when opened BTN
            if r < 0.80:
                folded.add(hero_seat)
                lines.append(f"{HERO} folds")
                hero_facing_3bet_action = "fold"
            elif r < 0.95:
                add = to_call
                stacks[hero_seat] -= add
                committed[hero_seat] += add
                pot += add
                lines.append(f"{HERO} calls {add}")
                hero_facing_3bet_action = "call"
                callers.add(hero_seat)
            else:
                add = stacks[hero_seat]
                committed[hero_seat] += add
                stacks[hero_seat] = 0
                pot += add
                lines.append(f"{HERO} raises {add} to {committed[hero_seat]} and is all-in")
                hero_facing_3bet_action = "4bet"
        else:
            r = random.random()  # normal-ish baseline for non-BTN opens
            if r < 0.55:
                folded.add(hero_seat)
                lines.append(f"{HERO} folds")
                hero_facing_3bet_action = "fold"
            elif r < 0.90:
                add = to_call
                stacks[hero_seat] -= add
                committed[hero_seat] += add
                pot += add
                lines.append(f"{HERO} calls {add}")
                hero_facing_3bet_action = "call"
                callers.add(hero_seat)
            else:
                add = stacks[hero_seat]
                committed[hero_seat] += add
                stacks[hero_seat] = 0
                pot += add
                lines.append(f"{HERO} raises {add} to {committed[hero_seat]} and is all-in")
                hero_facing_3bet_action = "4bet"
        situations.append({"type": "fold_to_3bet", "open_pos": hero_open_pos, "action": hero_facing_3bet_action})

    active_players = [i for i in range(n) if i not in folded]

    def finish_no_showdown(winner_seat):
        lines.append("*** SUMMARY ***")
        lines.append(f"{seat_players[winner_seat]} collected {pot} from pot")

    if len(active_players) <= 1:
        if active_players:
            finish_no_showdown(active_players[0])
        return "\n".join(lines), situations

    # --- Postflop (only modeled in depth for SRP hero-is-caller turn-barrel spot) ---
    is_srp = (num_raises == 1)  # single raised pot (no 3-bet)
    hero_is_pf_caller_srp = (is_srp and hero_seat in callers and opener_seat != hero_seat and hero_seat in active_players)
    hero_is_pf_aggressor = (opener_seat == hero_seat and hero_seat in active_players)

    flop = board_full[:3]
    turn = board_full[3]
    river = board_full[4]

    lines.append(f"*** FLOP *** [{fmt_cards(flop)}]")

    hero_folded_flop = False
    hero_called_flop = False
    villain_cbet_flop = False
    hero_flop_cbet_called = False

    if hero_is_pf_caller_srp:
        # villain (opener) c-bets flop with some probability
        villain_cbet_flop = random.random() < 0.68
        if villain_cbet_flop:
            bet_amt = max(10, int(pot * 0.6))
            stacks[opener_seat] -= bet_amt
            pot += bet_amt
            lines.append(f"{seat_players[opener_seat]} bets {bet_amt}")
            # hero flop response: normal-ish (not the injected leak street)
            if random.random() < 0.60:
                stacks[hero_seat] -= bet_amt
                pot += bet_amt
                lines.append(f"{HERO} calls {bet_amt}")
                hero_called_flop = True
            else:
                lines.append(f"{HERO} folds")
                hero_folded_flop = True
                folded.add(hero_seat)
        else:
            lines.append(f"{seat_players[opener_seat]} checks")
            lines.append(f"{HERO} checks")
    elif hero_is_pf_aggressor and len(active_players) == 2:
        # LEAK 5/7 setup (D.4.3 / D.4.5): villain checks to Hero (simplifié, heads-up),
        # Hero c-bet quasi systématiquement puis abandonne très souvent le second barrel --
        # signal croisé "over-cbet + under-barrel" décrit en D.4.5.
        villain_seat = active_players[0] if active_players[0] != hero_seat else active_players[1]
        lines.append(f"{seat_players[villain_seat]} checks")
        hero_cbets = random.random() < 0.93
        hero_flop_action = "check"
        villain_calls_flop = False
        if hero_cbets:
            bet_amt = max(10, int(pot * 0.55))
            stacks[hero_seat] -= bet_amt
            pot += bet_amt
            lines.append(f"{HERO} bets {bet_amt}")
            hero_flop_action = "bet"
            villain_calls_flop = random.random() < 0.55
            if villain_calls_flop:
                stacks[villain_seat] -= bet_amt
                pot += bet_amt
                lines.append(f"{seat_players[villain_seat]} calls {bet_amt}")
            else:
                lines.append(f"{seat_players[villain_seat]} folds")
                folded.add(villain_seat)
        else:
            lines.append(f"{HERO} checks")
        situations.append({"type": "flop_cbet_freq", "action": "cbet" if hero_cbets else "check"})
        hero_flop_cbet_called = hero_cbets and villain_calls_flop
    else:
        # generic simplified flop for other pot types: someone bets, someone calls/folds
        actor = active_players[0]
        other = active_players[1] if len(active_players) > 1 else active_players[0]
        if random.random() < 0.55:
            bet_amt = max(10, int(pot * 0.55))
            stacks[actor] -= bet_amt
            pot += bet_amt
            lines.append(f"{seat_players[actor]} bets {bet_amt}")
            if random.random() < 0.55:
                stacks[other] -= bet_amt
                pot += bet_amt
                lines.append(f"{seat_players[other]} calls {bet_amt}")
            else:
                lines.append(f"{seat_players[other]} folds")
                folded.add(other)
        else:
            lines.append(f"{seat_players[actor]} checks")
            if other != actor:
                lines.append(f"{seat_players[other]} checks")

    active_players = [i for i in range(n) if i not in folded]
    if len(active_players) <= 1:
        if active_players:
            finish_no_showdown(active_players[0])
        return "\n".join(lines), situations

    lines.append(f"*** TURN *** [{fmt_cards(flop)}][{turn}]")

    if hero_is_pf_caller_srp and hero_called_flop and not hero_folded_flop:
        villain_barrels_turn = random.random() < 0.62
        if villain_barrels_turn:
            size_roll = random.random()
            if size_roll < 0.34:
                bucket = "small"
                bet_amt = max(15, int(pot * 0.40))
            elif size_roll < 0.70:
                bucket = "medium"
                bet_amt = max(20, int(pot * 0.75))
            else:
                bucket = "large"
                bet_amt = max(25, int(pot * 1.10))
            stacks[opener_seat] -= bet_amt
            pot += bet_amt
            lines.append(f"{seat_players[opener_seat]} bets {bet_amt}")
            # LEAK 2: fold vs turn barrel — sur-fold marqué, quel que soit le sizing
            r = random.random()
            if r < 0.74:
                lines.append(f"{HERO} folds")
                folded.add(hero_seat)
                hero_turn_action = "fold"
            elif r < 0.95:
                stacks[hero_seat] -= bet_amt
                pot += bet_amt
                lines.append(f"{HERO} calls {bet_amt}")
                hero_turn_action = "call"
            else:
                raise_to = bet_amt * 2
                stacks[hero_seat] -= raise_to
                pot += raise_to
                lines.append(f"{HERO} raises {raise_to - bet_amt} to {raise_to}")
                hero_turn_action = "raise"
            situations.append({"type": "fold_vs_turn_barrel", "size_bucket": bucket, "action": hero_turn_action})
        else:
            lines.append(f"{seat_players[opener_seat]} checks")
            lines.append(f"{HERO} checks")
    elif hero_is_pf_aggressor and hero_flop_cbet_called and hero_seat in active_players and len(active_players) == 2:
        # suite du LEAK 5/7 : Hero a c-bet le flop et s'est fait suivre -- au tour,
        # le villain checke à nouveau et Hero abandonne le second barrel très souvent.
        villain_seat = active_players[0] if active_players[0] != hero_seat else active_players[1]
        lines.append(f"{seat_players[villain_seat]} checks")
        hero_barrels = random.random() < 0.28  # LEAK: barrel bas malgré un c-bet flop quasi systématique
        if hero_barrels:
            bet_amt = max(15, int(pot * 0.65))
            stacks[hero_seat] -= bet_amt
            pot += bet_amt
            lines.append(f"{HERO} bets {bet_amt}")
        else:
            lines.append(f"{HERO} checks")
        situations.append({"type": "turn_barrel_after_cbet", "action": "barrel" if hero_barrels else "check"})
    else:
        active_players = [i for i in range(n) if i not in folded]
        if len(active_players) >= 2:
            a, b = active_players[0], active_players[1]
            if random.random() < 0.45:
                bet_amt = max(15, int(pot * 0.55))
                stacks[a] -= bet_amt
                pot += bet_amt
                lines.append(f"{seat_players[a]} bets {bet_amt}")
                if random.random() < 0.55:
                    stacks[b] -= bet_amt
                    pot += bet_amt
                    lines.append(f"{seat_players[b]} calls {bet_amt}")
                else:
                    lines.append(f"{seat_players[b]} folds")
                    folded.add(b)
            else:
                lines.append(f"{seat_players[a]} checks")
                if b != a:
                    lines.append(f"{seat_players[b]} checks")

    active_players = [i for i in range(n) if i not in folded]
    if len(active_players) <= 1:
        if active_players:
            finish_no_showdown(active_players[0])
        return "\n".join(lines), situations

    lines.append(f"*** RIVER *** [{fmt_cards(flop)} {turn}][{river}]")
    a, b = active_players[0], active_players[1]
    if random.random() < 0.5:
        bet_amt = max(20, int(pot * 0.6))
        stacks[a] -= bet_amt
        pot += bet_amt
        lines.append(f"{seat_players[a]} bets {bet_amt}")
        if random.random() < 0.5:
            stacks[b] -= bet_amt
            pot += bet_amt
            lines.append(f"{seat_players[b]} calls {bet_amt}")
            lines.append("*** SHOW DOWN ***")
            winner = random.choice([a, b])
            lines.append(f"{seat_players[winner]} collected {pot} from pot")
        else:
            lines.append(f"{seat_players[b]} folds")
            lines.append("*** SUMMARY ***")
            lines.append(f"{seat_players[a]} collected {pot} from pot")
    else:
        lines.append(f"{seat_players[a]} checks")
        lines.append(f"{seat_players[b]} checks")
        lines.append("*** SHOW DOWN ***")
        winner = random.choice([a, b])
        lines.append(f"{seat_players[winner]} collected {pot} from pot")

    return "\n".join(lines), situations


def generate_dataset(n_hands=9000, hands_per_session=(200, 420)):
    all_situations = []
    session_idx = 0
    hands_left = n_hands
    day = 1
    while hands_left > 0:
        session_idx += 1
        n_this_session = min(hands_left, random.randint(*hands_per_session))
        hands_left -= n_this_session
        players = new_session_players()
        random.shuffle(players)  # varie les sièges de Hero d'une session à l'autre
        button = random.randint(0, 5)
        date_str = f"2026{(2 + (day // 28)) % 12 + 1:02d}{(day % 28) + 1:02d}"
        session_lines = []
        for h in range(n_this_session):
            button = (button + 1) % 6
            hand_text, sits = play_hand(list(players), button)
            hand_text = hand_text.replace("DATEPLACEHOLDER", f"{date_str[:4]}/{date_str[4:6]}/{date_str[6:8]} 20:00:00")
            session_lines.append(hand_text)
            for s in sits:
                s["session"] = session_idx
            all_situations.extend(sits)
        day += 1
        fname = os.path.join(OUT_DIR, f"{date_str}_CashGame_session{session_idx}_real_holdem_no-limit.txt")
        with open(fname, "w", encoding="utf-8") as f:
            f.write("\n\n".join(session_lines) + "\n")
    return session_idx, all_situations


if __name__ == "__main__":
    n_sessions, situations = generate_dataset(n_hands=9000)
    print("sessions:", n_sessions)
    print("total situations logged by generator:", len(situations))
    from collections import Counter
    print(Counter(s["type"] for s in situations))
