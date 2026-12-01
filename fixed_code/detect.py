"""
Layers 3-6 (Metrics -> Detection -> Prioritization -> Recommendation) de
l'Opportunity Detection Engine v1, Core 8 complet (Annexe D.4 du Playbook).

Migration 2026-08-30 : ce module consommait auparavant parser.py, une copie
Winamax-cash-only de la logique de situations, dupliquée avec celle de
hand_common.py. Il consomme désormais directement hand_common.load_situations()
+ un adaptateur de salle (room_winamax, room_pokerstars, room_ggpoker), pour
qu'il n'existe plus qu'UN SEUL endroit où la logique "quelle situation est-ce
que je regarde" est codée (Annexe E.5 : le moteur ne doit connaître que la
structure canonique, jamais le texte brut ni la salle d'origine). parser.py
est conservé tel quel pour référence historique mais n'est plus utilisé par
le pipeline réel.
"""
from collections import Counter, defaultdict

from hand_common import load_situations
import room_winamax
import room_pokerstars
import room_ggpoker

LEVELS = {"High": 90, "Medium": 60, "Low": 30}

ROOM_ADAPTERS = {
    "winamax": room_winamax,
    "pokerstars": room_pokerstars,
    "ggpoker": room_ggpoker,
}


# ---------------------------------------------------------------------------
# Modèles de confiance (Annexe D.4, seuils v0.1 -- à recalibrer une fois un
# vrai volume de mains cash 6-max réelles observé, cf. Playbook 8.x risque).
# ---------------------------------------------------------------------------
#
# Correctif 2026-12-01 -- Règle D.7 ("écart significatif, PAS SEULEMENT
# volume suffisant") : le Playbook la documente comme non codée, et l'audit
# du 01/12 confirme qu'elle ne l'est toujours pas. La coder correctement
# demande une décision produit que ce correctif ne prend pas à la place
# d'Olivier : à quoi compare-t-on un taux observé pour juger qu'il "s'écarte"
# -- un taux fixe type GTO (que le projet refuse explicitement ailleurs,
# "comparaison V1 = cohérence interne, pas un benchmark GTO"), ou seulement
# une comparaison à soi-même dans un autre contexte (ce que font déjà
# confidence_threebet_by_position et confidence_fold_to_3bet ci-dessous, et
# qui n'est pas disponible pour un détecteur à contexte unique comme BB vs
# BTN, le steal ou le c-bet flop) ? Tant que ce choix n'est pas fait, le
# correctif retenu ici est le plus honnête : AUCUN de ces détecteurs à
# contexte unique ne peut atteindre "High" sur le seul volume. Ça évite
# qu'un comportement parfaitement normal devienne la priorité affichée juste
# parce qu'il y a assez de mains -- le risque exact pointé par l'audit --
# sans prétendre résoudre la question du baseline à la place d'Olivier.

def confidence_bb_vs_btn(n, sessions):
    """D.4.1 -- plafonné à "Medium" : voir note D.7 ci-dessus."""
    if n >= 150:
        return "Medium"
    return "Low"


def confidence_fold_vs_flop_cbet(n, sessions):
    """D.4.2 -- plafonné à "Medium" : voir note D.7 ci-dessus."""
    if n >= 150:
        return "Medium"
    return "Low"


def confidence_flop_cbet_freq(n):
    """D.4.3 -- confiance pondérée plus bas qu'un détecteur "réponse" : une
    fréquence seule ne prouve rien. Les dénominateurs du c-bet flop et du
    barrel turn étant différents, ils ne sont pas combinés en un signal croisé."""
    if n >= 200:
        return "Medium"
    return "Low"


def confidence_turn_barrel(n, sessions):
    """D.4.4 et D.4.5 (même palier, le Playbook les traite en miroir) --
    plafonné à "Medium" : voir note D.7 ci-dessus."""
    if n >= 100:
        return "Medium"
    return "Low"


def confidence_threebet_by_position(per_position_n, divergence_pts):
    """D.4.6 -- une position n'est exploitable qu'à partir d'un volume seuil ;
    la confiance dépend du nombre de positions exploitables ET de l'écart
    observé entre elles (comparaison contre soi-même, pas de benchmark externe)."""
    exploitable = [n for n in per_position_n.values() if n >= 50]
    if len(exploitable) >= 3 and divergence_pts >= 15:
        return "High"
    if len(exploitable) >= 2:
        return "Medium"
    return "Low"


def confidence_fold_to_3bet(n_focus, fold_rate_focus, baseline_rate):
    """D.4.7"""
    concentrated = (fold_rate_focus - baseline_rate) >= 0.12
    if n_focus >= 100 and concentrated:
        return "High"
    if n_focus >= 60:
        return "Medium"
    return "Low"


def confidence_steal_defend(n, sessions):
    """D.4.8A/8B -- plafonné à "Medium" : voir note D.7 ci-dessus."""
    if n >= 80:
        return "Medium"
    return "Low"


def priority_score(impact, frequency, confidence, trainability, effort):
    i, f, c, t, e = (LEVELS[x] for x in (impact, frequency, confidence, trainability, effort))
    return round(0.30 * i + 0.25 * f + 0.25 * c + 0.15 * t - 0.05 * e, 1)


def _dist_pct(actions):
    n = len(actions)
    if n == 0:
        return {}
    return {k: round(v / n * 100, 1) for k, v in Counter(actions).items()}


def _session_count(situations):
    session_ids = [s.get("session") for s in situations]
    if not session_ids or any(session_id is None for session_id in session_ids):
        return None
    return len(set(session_ids))


def analyze(directory, hero, room="winamax"):
    adapter = ROOM_ADAPTERS[room]
    hands_by_session, n_files, parse_errors = adapter.load_all(directory, hero)
    total_hands, situations = load_situations(hands_by_session, hero)

    opportunities = []

    # --- D.4.1 BB vs BTN preflop defense ---
    bb = [s for s in situations if s["type"] == "BB_vs_BTN_preflop"]
    if bb:
        bb_n = len(bb)
        bb_sessions = _session_count(bb)
        bb_dist = _dist_pct([s["action"] for s in bb])
        opp = {
            "id": "BB_vs_BTN_preflop_defense", "detector": "D.4.1",
            "label": "BB vs BTN — défense préflop",
            "evidence_n": bb_n, "sessions": bb_sessions, "distribution": bb_dist,
            "confidence": confidence_bb_vs_btn(bb_n, bb_sessions),
            "impact": "High", "frequency": "High", "trainability": "High", "effort": "Medium",
        }
        opp["score"] = priority_score(opp["impact"], opp["frequency"], opp["confidence"], opp["trainability"], opp["effort"])
        opportunities.append(opp)

    # --- D.4.2 Fold vs flop c-bet ---
    fc = [s for s in situations if s["type"] == "fold_vs_flop_cbet"]
    if fc:
        fc_n = len(fc)
        fc_sessions = _session_count(fc)
        fc_dist = _dist_pct([s["action"] for s in fc])
        opp = {
            "id": "fold_vs_flop_cbet", "detector": "D.4.2",
            "label": "Fold vs flop c-bet (SRP)",
            "evidence_n": fc_n, "sessions": fc_sessions, "distribution": fc_dist,
            "confidence": confidence_fold_vs_flop_cbet(fc_n, fc_sessions),
            "impact": "High", "frequency": "High", "trainability": "Medium", "effort": "Medium",
        }
        opp["score"] = priority_score(opp["impact"], opp["frequency"], opp["confidence"], opp["trainability"], opp["effort"])
        opportunities.append(opp)

    # --- D.4.3 Flop c-bet frequency + D.4.5 Turn barrel after c-bet ---
    cb = [s for s in situations if s["type"] == "flop_cbet_freq"]
    tba = [s for s in situations if s["type"] == "turn_barrel_after_cbet"]
    if cb:
        cb_n = len(cb)
        cb_sessions = _session_count(cb)
        cb_dist = _dist_pct([s["action"] for s in cb])
        barrel_rate = _dist_pct([s["action"] for s in tba]).get("barrel", None) if tba else None
        opp = {
            "id": "flop_cbet_freq", "detector": "D.4.3",
            "label": "Flop c-bet frequency (Hero agresseur, SRP)",
            "evidence_n": cb_n, "sessions": cb_sessions, "distribution": cb_dist,
            "confidence": confidence_flop_cbet_freq(cb_n),
            "impact": "Medium", "frequency": "High", "trainability": "Medium", "effort": "Low",
            "turn_barrel_rate": barrel_rate,
        }
        opp["score"] = priority_score(opp["impact"], opp["frequency"], opp["confidence"], opp["trainability"], opp["effort"])
        opportunities.append(opp)

    if tba:
        tba_n = len(tba)
        tba_sessions = _session_count(tba)
        tba_dist = _dist_pct([s["action"] for s in tba])
        opp = {
            "id": "turn_barrel_after_cbet", "detector": "D.4.5",
            "label": "Turn barrel after flop c-bet (Hero agresseur)",
            "evidence_n": tba_n, "sessions": tba_sessions, "distribution": tba_dist,
            "confidence": confidence_turn_barrel(tba_n, tba_sessions),
            "impact": "High", "frequency": "Medium", "trainability": "Medium", "effort": "Medium",
            "flop_cbet_rate": cb_dist.get("cbet") if cb else None,
        }
        opp["score"] = priority_score(opp["impact"], opp["frequency"], opp["confidence"], opp["trainability"], opp["effort"])
        opportunities.append(opp)

    # --- D.4.4 Fold vs turn barrel (Hero preflop caller, SRP) ---
    tb = [s for s in situations if s["type"] == "fold_vs_turn_barrel"]
    if tb:
        tb_n = len(tb)
        tb_sessions = _session_count(tb)
        tb_dist = _dist_pct([s["action"] for s in tb])
        opp = {
            "id": "fold_vs_turn_barrel", "detector": "D.4.4",
            "label": "Fold vs turn barrel (SRP)",
            "evidence_n": tb_n, "sessions": tb_sessions, "distribution": tb_dist,
            "confidence": confidence_turn_barrel(tb_n, tb_sessions),
            "impact": "High", "frequency": "Medium", "trainability": "Medium", "effort": "Medium",
        }
        opp["score"] = priority_score(opp["impact"], opp["frequency"], opp["confidence"], opp["trainability"], opp["effort"])
        opportunities.append(opp)

    # --- D.4.6 3-bet frequency by position ---
    t3p = [s for s in situations if s["type"] == "threebet_freq_by_position"]
    if t3p:
        by_pos = defaultdict(list)
        for s in t3p:
            by_pos[s["hero_pos"]].append(s["action"])
        per_position_n = {pos: len(acts) for pos, acts in by_pos.items()}
        per_position_3bet_rate = {
            pos: round(Counter(acts)["3bet"] / len(acts) * 100, 1)
            for pos, acts in by_pos.items() if len(acts) >= 50
        }
        divergence_pts = (max(per_position_3bet_rate.values()) - min(per_position_3bet_rate.values())) \
            if len(per_position_3bet_rate) >= 2 else 0
        opp = {
            "id": "threebet_freq_by_position", "detector": "D.4.6",
            "label": "3-bet frequency by position",
            "evidence_n": sum(per_position_n.values()),
            "sessions": _session_count(t3p),
            "per_position_n": per_position_n,
            "per_position_3bet_rate": per_position_3bet_rate,
            "divergence_pts": round(divergence_pts, 1),
            "confidence": confidence_threebet_by_position(per_position_n, divergence_pts),
            "impact": "Medium", "frequency": "Medium", "trainability": "High", "effort": "Low",
        }
        opp["score"] = priority_score(opp["impact"], opp["frequency"], opp["confidence"], opp["trainability"], opp["effort"])
        opportunities.append(opp)

    # --- D.4.7 Fold to 3-bet, concentré par position d'ouverture ---
    f3 = [s for s in situations if s["type"] == "fold_to_3bet"]
    if f3:
        by_pos = defaultdict(list)
        for s in f3:
            by_pos[s["open_pos"]].append(s["action"])
        focus_pos = max(by_pos, key=lambda p: len(by_pos[p]))
        focus_acts = by_pos[focus_pos]
        focus_n = len(focus_acts)
        focus_fold_rate = Counter(focus_acts)["fold"] / focus_n if focus_n else 0
        other_acts = [a for pos, acts in by_pos.items() if pos != focus_pos for a in acts]
        baseline_fold_rate = Counter(other_acts)["fold"] / len(other_acts) if other_acts else 0
        opp = {
            "id": f"fold_to_3bet_{focus_pos}", "detector": "D.4.7",
            "label": f"Fold to 3-bet — concentré sur les opens {focus_pos}",
            "evidence_n": focus_n,
            "sessions": _session_count([s for s in f3 if s["open_pos"] == focus_pos]),
            "distribution": _dist_pct(focus_acts),
            "baseline_fold_rate_other_positions": round(baseline_fold_rate * 100, 1),
            "by_position_fold_rate": {
                pos: round(Counter(acts)["fold"] / len(acts) * 100, 1) for pos, acts in by_pos.items()
            },
            "confidence": confidence_fold_to_3bet(focus_n, focus_fold_rate, baseline_fold_rate),
            "impact": "High", "frequency": "Medium", "trainability": "High", "effort": "Low",
        }
        opp["score"] = priority_score(opp["impact"], opp["frequency"], opp["confidence"], opp["trainability"], opp["effort"])
        opportunities.append(opp)

    # --- D.4.8A Steal attempt (CO/BTN, pot unopened) ---
    st = [s for s in situations if s["type"] == "steal_attempt"]
    if st:
        st_n = len(st)
        st_sessions = _session_count(st)
        opp = {
            "id": "steal_attempt", "detector": "D.4.8A",
            "label": "Steal attempt (CO/BTN, pot unopened)",
            "evidence_n": st_n, "sessions": st_sessions,
            "distribution": _dist_pct([s["action"] for s in st]),
            "by_position": {
                pos: _dist_pct([s["action"] for s in st if s["hero_pos"] == pos])
                for pos in ("CO", "BTN")
            },
            "confidence": confidence_steal_defend(st_n, st_sessions),
            "impact": "Medium", "frequency": "High", "trainability": "Medium", "effort": "Low",
        }
        opp["score"] = priority_score(opp["impact"], opp["frequency"], opp["confidence"], opp["trainability"], opp["effort"])
        opportunities.append(opp)

    # --- D.4.8B Defend vs steal (SB vs CO/BTN, BB vs CO) ---
    ds = [s for s in situations if s["type"] == "defend_steal"]
    if ds:
        ds_n = len(ds)
        ds_sessions = _session_count(ds)
        # Garde-fou D.4.8 : éviter la redondance perçue avec #1 (BB vs BTN) --
        # si #1 est déjà l'opportunité retenue, #8B est signalé mais non répété
        # comme priorité indépendante (cf. D.5, moteur de regroupement).
        opp = {
            "id": "defend_steal", "detector": "D.4.8B",
            "label": "Defend vs steal (SB/BB vs CO/BTN, hors BB vs BTN déjà couvert par #1)",
            "evidence_n": ds_n, "sessions": ds_sessions,
            "distribution": _dist_pct([s["action"] for s in ds]),
            "confidence": confidence_steal_defend(ds_n, ds_sessions),
            "impact": "Medium", "frequency": "Medium", "trainability": "Medium", "effort": "Medium",
            "redundant_with": "BB_vs_BTN_preflop_defense",
        }
        opp["score"] = priority_score(opp["impact"], opp["frequency"], opp["confidence"], opp["trainability"], opp["effort"])
        opportunities.append(opp)

    # --- Règle D.7 : seule la confiance High déclenche un cycle automatique ---
    # + garde-fou anti-redondance D.5/D.4.8 : si #8B et #1 sont tous deux
    # éligibles High, ne garder que le plus fort des deux comme candidat.
    eligible = [o for o in opportunities if o["confidence"] == "High"]
    bb_elig = next((o for o in eligible if o["id"] == "BB_vs_BTN_preflop_defense"), None)
    ds_elig = next((o for o in eligible if o["id"] == "defend_steal"), None)
    if bb_elig and ds_elig:
        eligible.remove(ds_elig if ds_elig["score"] <= bb_elig["score"] else bb_elig)

    ranked_eligible = sorted(eligible, key=lambda o: -o["score"])
    priority = ranked_eligible[0] if ranked_eligible else None
    not_now = [o for o in opportunities if not priority or o["id"] != priority["id"]]
    not_now = sorted(not_now, key=lambda o: -o["score"])

    return {
        "total_hands": total_hands,
        "n_files": n_files,
        "parse_errors": len(parse_errors),
        "opportunities": sorted(opportunities, key=lambda o: -o["score"]),
        "priority": priority,
        "not_now": not_now,
    }


if __name__ == "__main__":
    result = analyze("/sessions/adoring-funny-archimedes/mnt/outputs/synthetic_history", hero="TestHero")
    print(f"total_hands={result['total_hands']} files={result['n_files']} parse_errors={result['parse_errors']}")
    print()
    for o in result["opportunities"]:
        print(f"[{o['detector']}] {o['label']:55s} | n={o['evidence_n']:4d} sessions={str(o.get('sessions', '?')):>4s} conf={o['confidence']:6s} score={o['score']}")
        if "distribution" in o:
            print("    distribution:", o["distribution"])
        if "by_position_fold_rate" in o:
            print("    fold% by open position:", o["by_position_fold_rate"])
        if "per_position_3bet_rate" in o:
            print("    3bet% by position:", o["per_position_3bet_rate"], "| divergence:", o["divergence_pts"], "pts")
    print()
    print("PRIORITY #1:", result["priority"]["label"] if result["priority"] else None)
    print("NOT NOW:", [o["label"] for o in result["not_now"]])
