"""
Génère un check-up resserré (8 écrans, Playbook 2.7) en remplissant
site/report_template.html à partir de la sortie du moteur de détection
(detect.analyze), pour N'IMPORTE LEQUEL des 8 détecteurs Core 8 -- pas
seulement les 3 pilotes comme l'ancienne version markdown.

Usage réel (par joueur) :
    python3 build_report.py <dossier_hh> <hero> <prenom> <format_etude> --out chemin.html

Usage démo (données synthétiques, sample 420 mains) :
    python3 build_report.py --demo
"""
import argparse
import html as html_lib
import os
import re
import secrets
import sys
from urllib.parse import quote, urlsplit

from detect import analyze, ROOM_ADAPTERS
from resource_graph import pick_resources

REPORTS_DIR_CANDIDATES = [
    # Disposition livrée réelle : ce script vit dans code/, site/ est un
    # dossier FRÈRE (pas un sous-dossier) -- corrigé le 2026-09-02 après un
    # premier test réel d'Olivier qui a révélé que l'ancien candidat
    # (site/ imbriqué sous code/) ne correspondait à aucune disposition
    # réelle sur son poste.
    os.path.join(os.path.dirname(__file__), "..", "site", "reports"),
    os.path.join(os.path.dirname(__file__), "site", "reports"),  # si script et site/ sont au même niveau
]


def new_token():
    """Token d'URL privée, imprononçable et non-devinable -- pas un ID
    séquentiel. 12 octets -> 16 caractères url-safe, assez court pour un
    lien envoyé par e-mail, assez long pour ne pas être brute-forçable en
    scannant des URLs (Playbook 2.15/2.17bis : lien privé par joueur,
    pas d'authentification par mot de passe)."""
    return secrets.token_urlsafe(12)

TEMPLATE_PATH_CANDIDATES = [
    # Même correction que REPORTS_DIR_CANDIDATES ci-dessus : site/ est un
    # dossier FRÈRE de code/ dans la disposition livrée, pas un sous-dossier.
    os.path.join(os.path.dirname(__file__), "..", "site", "report_template.html"),
    os.path.join(os.path.dirname(__file__), "site", "report_template.html"),
    os.path.join(os.path.dirname(__file__), "report_template.html"),
]

# Seuils de vérification -- repris tels quels de l'Annexe D.4 du Playbook,
# pour rester cohérent avec ce qui a servi à calibrer chaque détecteur.
VERIFICATION_THRESHOLD = {
    "D.4.1": "≥ 150 nouvelles situations BB vs BTN, couvrant plusieurs sessions réelles",
    "D.4.2": "≥ 150 nouvelles situations de fold vs c-bet flop, réparties sur plusieurs contextes",
    "D.4.3": "≥ 200 nouvelles opportunités de c-bet flop ; le barrel turn est évalué séparément",
    "D.4.4": "≥ 100-150 nouvelles situations ; la taille des mises devra être relevée séparément",
    "D.4.5": "≥ 100-150 nouvelles opportunités de barrel turn après c-bet flop",
    "D.4.6": "≥ 50 nouvelles situations par position comparée, sur au moins 2 positions exploitables",
    "D.4.7": "≥ 100 nouvelles situations facing 3-bet sur la position concernée",
    "D.4.8A": "≥ 150 nouvelles tentatives de steal (CO/BTN, pot unopened)",
    "D.4.8B": "≥ 150 nouvelles situations de défense face à un steal",
}


def _pct(dist, key):
    return dist.get(key, 0)


def _describe(opp):
    """Retourne (description, [preuve1, preuve2, preuve3], hypothese) pour
    l'opportunité retenue comme priorité -- une fonction par détecteur,
    toutes ancrées dans les chiffres réellement calculés, pas de texte
    générique flottant."""
    det = opp["detector"]
    n = opp["evidence_n"]
    dist = opp.get("distribution", {})

    if det == "D.4.1":
        description = (f"Face à une ouverture du bouton en tant que big blind, tu abandonnes "
                        f"{_pct(dist,'fold')}% du temps sur {n} situations comparables. Ce taux "
                        f"décrit l'échantillon ; il ne suffit pas, à lui seul, à établir que ta "
                        f"défense est trop étroite.")
        preuves = [
            f"{_pct(dist,'fold')}% fold / {_pct(dist,'call')}% call / {_pct(dist,'3bet')}% 3-bet sur {n} situations BB vs BTN",
            "Les limites de session réelles ne sont pas identifiables à partir des exports.",
            "Situations heads-up uniquement, tables non standard exclues",
        ]
        hypothese = ("Hypothèse à vérifier : certaines décisions de fold pourraient mériter une "
                     "analyse par main, cote de pot et stratégie de référence.")
    elif det == "D.4.2":
        description = (f"Quand tu es preflop caller en pot ouvert une fois et que tu fais face à un "
                        f"c-bet flop, tu abandonnes {_pct(dist,'fold')}% du temps sur {n} situations.")
        preuves = [
            f"{_pct(dist,'fold')}% fold / {_pct(dist,'call')}% call sur {n} situations de fold vs c-bet flop",
            "Les limites de session réelles ne sont pas identifiables à partir des exports.",
            "Scope limité aux pots ouverts une fois, heads-up (3-bet pots traités séparément)",
        ]
        hypothese = ("Hypothèse à vérifier : ce taux doit être segmenté par position, texture du flop "
                     "et taille de mise avant de conclure à un défaut de défense.")
    elif det == "D.4.3":
        barrel = opp.get("turn_barrel_rate")
        extra = (f" Un taux de second barrel distinct de {barrel}% est mesuré sur une autre population "
                 "conditionnelle ; ces deux taux ne sont pas combinés.") if barrel is not None else ""
        description = (f"En tant qu'agresseur préflop, tu continues avec un c-bet flop "
                        f"{_pct(dist,'cbet')}% du temps sur {n} situations checkées jusqu'à toi.{extra}")
        preuves = [
            f"{_pct(dist,'cbet')}% c-bet / {_pct(dist,'check')}% check sur {n} situations",
            "Les limites de session réelles ne sont pas identifiables à partir des exports.",
            f"Taux de second barrel turn mesuré séparément : {barrel}%, non combiné au taux de c-bet" if barrel is not None else "Signal à confirmer avec le comportement au tour suivant",
        ]
        hypothese = ("Ta stratégie de c-bet flop est peut-être trop systématique pour être soutenue "
                     "jusqu'au tour, ce qui déplace le problème une rue plus tard plutôt que de le résoudre.")
    elif det == "D.4.4":
        description = (f"Face à un second barrel au tour après avoir call le c-bet flop, tu abandonnes "
                        f"{_pct(dist,'fold')}% du temps sur {n} situations. La taille des mises n'est "
                        f"pas prise en compte par ce détecteur.")
        preuves = [
            f"{_pct(dist,'fold')}% fold / {_pct(dist,'call')}% call / {_pct(dist,'raise')}% raise sur {n} situations",
            "Les limites de session réelles ne sont pas identifiables à partir des exports.",
            "Aucune comparaison par taille de mise n'est disponible dans cette analyse",
        ]
        hypothese = ("Hypothèse à vérifier : avant de modifier ta défense au tour, il faut comparer "
                     "les décisions à des références adaptées et tenir compte de la taille de mise.")
    elif det == "D.4.5":
        cbet = opp.get("flop_cbet_rate")
        extra = f" (taux de c-bet flop mesuré séparément : {cbet}%, avec un dénominateur différent)" if cbet is not None else ""
        description = (f"Après avoir c-bet le flop et t'être fait suivre, tu abandonnes le second "
                        f"barrel au tour {_pct(dist,'check')}% du temps sur {n} situations{extra}.")
        preuves = [
            f"{_pct(dist,'barrel')}% barrel / {_pct(dist,'check')}% check sur {n} situations",
            "Les limites de session réelles ne sont pas identifiables à partir des exports.",
            f"Taux de c-bet flop mesuré séparément : {cbet}%, avec un dénominateur différent" if cbet is not None else "Signal à confirmer avec le comportement flop",
        ]
        hypothese = ("Ta stratégie actuelle crée peut-être trop de décisions difficiles au tour : tu "
                     "c-bet très souvent le flop mais abandonnes le relais dès que ça se complique.")
    elif det == "D.4.6":
        rates = opp.get("per_position_3bet_rate", {})
        top = max(rates, key=rates.get) if rates else "?"
        low = min(rates, key=rates.get) if rates else "?"
        description = (f"Ta fréquence de 3-bet varie fortement selon la position : {rates.get(top,'?')}% "
                        f"depuis {top} contre seulement {rates.get(low,'?')}% depuis {low}, un écart de "
                        f"{opp.get('divergence_pts','?')} points sur {n} situations comparées.")
        preuves = [
            f"3-bet% par position : " + ", ".join(f"{p} {r}%" for p, r in sorted(rates.items(), key=lambda x: -x[1])),
            "Les limites de session réelles ne sont pas identifiables à partir des exports.",
            "Comparaison contre ta propre distribution inter-positions, pas un benchmark externe",
        ]
        hypothese = (f"Ta stratégie de 3-bet depuis {top} est probablement sur-agressive, ou celle "
                     f"depuis {low} trop passive — l'écart lui-même compte plus que la valeur absolue.")
    elif det.startswith("D.4.7"):
        by_pos = opp.get("by_position_fold_rate", {})
        focus_pos = opp["id"].split("_")[-1]
        description = (f"Face à un 3-bet après avoir ouvert depuis {focus_pos}, tu abandonnes "
                        f"{_pct(dist,'fold')}% du temps sur {n} situations — nettement au-dessus de ta "
                        f"moyenne de fold face au 3-bet depuis les autres positions d'ouverture "
                        f"({opp.get('baseline_fold_rate_other_positions','?')}%).")
        preuves = [
            f"{_pct(dist,'fold')}% fold / {_pct(dist,'call')}% call / {_pct(dist,'4bet')}% 4-bet sur {n} situations",
            "Fold% par position d'ouverture : " + ", ".join(f"{p} {r}%" for p, r in sorted(by_pos.items(), key=lambda x: -x[1])),
            "Les limites de session réelles ne sont pas identifiables à partir des exports.",
        ]
        hypothese = (f"Ta range d'open depuis {focus_pos} est probablement trop large pour la défendre "
                     f"correctement face à un 3-bet, ou tu sur-values le fold dans ce spot précis.")
    elif det == "D.4.8A":
        description = (f"Depuis CO/BTN, pot non ouvert, tu tentes un steal {_pct(dist,'open')}% du "
                        f"temps sur {n} situations.")
        preuves = [
            f"{_pct(dist,'open')}% open / {_pct(dist,'fold')}% fold sur {n} situations de steal",
            "Les limites de session réelles ne sont pas identifiables à partir des exports.",
            "Détail par position : " + ", ".join(f"{p} {d.get('open','?')}% open" for p, d in opp.get("by_position", {}).items()),
        ]
        hypothese = "Ta fréquence de steal peut être ajustée selon ce que montre la comparaison par position ci-dessus."
    else:  # D.4.8B
        description = (f"Face à un steal depuis CO/BTN (hors BB vs BTN, déjà couvert séparément), tu "
                        f"abandonnes {_pct(dist,'fold')}% du temps sur {n} situations.")
        preuves = [
            f"{_pct(dist,'fold')}% fold / {_pct(dist,'3bet')}% 3-bet / {_pct(dist,'call')}% call sur {n} situations",
            "Les limites de session réelles ne sont pas identifiables à partir des exports.",
            "Scope limité à SB vs CO/BTN et BB vs CO, pour ne pas doublonner avec BB vs BTN",
        ]
        hypothese = "Ta défense face au steal en dehors du spot BB vs BTN mérite un ajustement similaire."

    return description, preuves, hypothese


def _next_action(opp):
    """Propose une seule action légère qui aide à vérifier le signal en bêta."""
    return (f"Pendant tes deux prochaines sessions, marque jusqu'à trois mains où "
            f"« {opp['label']} » se présente. "
            "On en reverra une ensemble avant de décider quoi changer.")


def _resource_meta(res):
    """Format compact 'TYPE · LANGUE · GRATUIT/PAYANT', repris du modèle vu
    par Olivier (POK5) -- plus scannable que la parenthèse précédente.
    Le coût vient de resource_graph._infer_cost (colonne Note du xlsx) --
    jamais "GRATUIT" affiché en dur, certaines ressources du graphe sont
    explicitement payantes (livres, abonnement RIO)."""
    type_label = str(res.get("type", "")).upper() or "—"
    lang = res.get("language", "")
    cost = str(res.get("cost", "")).upper()
    return " · ".join(x for x in [type_label, lang, cost] if x and x != "—") or "—"


def build(result, prenom, preferred_format="Peu importe", language="FR", email=None, record_history=False,
          niveau="confirme"):
    """`niveau` ("amateur" ou "confirme", défaut "confirme" pour ne rien
    changer à l'existant) -- ajout 2026-12-01, décision produit du même
    jour : adapter le vocabulaire au niveau déclaré du joueur plutôt que
    d'afficher la même explication technique à tout le monde. Le registre
    "confirme" reste exactement le texte existant (_describe ci-dessus,
    inchangé) ; le registre "amateur" est généré par explain_levels.py."""
    priority = result["priority"]
    if priority is None:
        raise ValueError("Aucune opportunité en confiance High -- pas de priorité à restituer (règle D.7).")
    from explain_levels import describe_for_level
    description, preuves, hypothese = describe_for_level(priority, niveau)
    next_action = _next_action(priority)

    resources = pick_resources(priority["detector"], preferred_format=preferred_format, language=language,
                               n=1, email=email, record=record_history)
    if not resources:
        resources = [{
            "provider": "InMovement",
            "language": "",
            "type": "À préparer",
            "url": "#",
            "title": "Aucune ressource vérifiée pour ce point pour l'instant",
            "repeat": False,
        }]

    values = {
        "PRENOM": prenom,
        "PRENOM_URL": quote(str(prenom), safe=""),
        "NB_MAINS": f"{result['total_hands']:,}".replace(",", " "),
        "NB_FICHIERS": str(result["n_files"]),
        "FORMAT": "NLHE 6-max cash game online",
        "QUALITE_DONNEES": "Aucune erreur technique de parsing signalée ; relecture toujours nécessaire" if result["parse_errors"] == 0 else f"{result['parse_errors']} mains non parsées, à vérifier",
        "NOM_PRIORITE": priority["label"],
        "DESCRIPTION_PRIORITE": description,
        "IMPACT": priority["impact"],
        "FREQUENCE": priority["frequency"],
        "CONFIANCE": priority["confidence"],
        "TRAINABILITE": priority["trainability"],
        "EFFORT": priority["effort"],
        "JUSTIFICATION_CHOIX": ("Cette priorité obtient le meilleur score parmi les signaux en confiance "
                                 "High. Les autres pistes restent en réserve pour ne pas disperser ton travail."),
        "PREUVE_1": preuves[0], "PREUVE_2": preuves[1], "PREUVE_3": preuves[2],
        "HYPOTHESE": hypothese,
        "ACTION_UNIQUE": next_action,
        "RESSOURCE_1_NOM": resources[0]["provider"],
        "RESSOURCE_1_META": _resource_meta(resources[0]),
        "RESSOURCE_1_URL": resources[0]["url"],
        "RESSOURCE_1_TITRE": resources[0]["title"],
        "SEUIL_VERIFICATION": VERIFICATION_THRESHOLD.get(priority["detector"], "≥ 150 nouvelles situations comparables"),
        "EQUIVALENT_VOLUME": ("Estimation indicative pour cette démo (données synthétiques) : à un rythme de jeu "
                               "moyen déclaré en intake, ce seuil est généralement atteint en 2 à 4 semaines de jeu régulier."),
    }
    return values, resources


def render(values, demo_banner=False):
    path = next((p for p in TEMPLATE_PATH_CANDIDATES if os.path.exists(p)), None)
    if path is None:
        raise FileNotFoundError("report_template.html introuvable (cherché : " + ", ".join(TEMPLATE_PATH_CANDIDATES) + ")")
    with open(path, encoding="utf-8") as f:
        html = f.read()

    # {{CHAMP}} est un placeholder générique dans le commentaire du gabarit,
    # pas un champ à remplir.
    missing = set(re.findall(r"\{\{([A-Z_0-9]+)\}\}", html)) - set(values) - {"CHAMP"}
    if missing:
        raise ValueError(f"Placeholders non remplis : {sorted(missing)}")

    def replace_placeholder(match):
        key = match.group(1)
        if key not in values:
            return match.group(0)
        val = str(values[key])
        if key.endswith("_URL") and key != "PRENOM_URL":
            parsed = urlsplit(val)
            if val != "#" and (parsed.scheme not in ("http", "https") or not parsed.netloc):
                raise ValueError(f"URL de ressource non sûre pour {key} : {val!r}")
        return html_lib.escape(val, quote=True)

    html = re.sub(r"\{\{([A-Z_0-9]+)\}\}", replace_placeholder, html)

    if demo_banner:
        banner = (
            '<div style="background:#211F29;border-bottom:1px solid #2C2A35;'
            'padding:10px 24px;text-align:center;font-family:\'IBM Plex Mono\',monospace;'
            'font-size:0.75rem;letter-spacing:0.05em;color:#8B6BFF;">'
            '⚠ DÉMO — analyse générée sur un échantillon de mains 100% fictif, pour montrer le '
            'format du check-up. Ce n\'est pas ton rapport.</div>'
        )
        html = html.replace("</header>", "</header>\n" + banner, 1)

    return html


def run_real(hh_dir, hero, prenom, format_etude, room="winamax", language="FR", token=None, out=None,
             email=None, record_history=False):
    """Pipeline réel (Playbook 2.15/6.4bis, architecture 2026-09-02) : un
    vrai joueur, un vrai dossier de hand histories -- pas les données
    synthétiques du mode --demo. Ne remplace PAS la relecture humaine
    décidée par Olivier : ce script produit le rapport, il ne l'envoie pas.
    Olivier relit le fichier généré avant de le publier et de répondre au
    joueur (cf. process_submission.py).

    email/record_history (Annexe E.14, 2026-09-17) : active la mémoire de
    rotation des ressources pour ce joueur. Le traitement de soumission
    conserve les ressources proposées puis ne les marque comme envoyées
    qu'après confirmation manuelle de la livraison."""
    if room not in ROOM_ADAPTERS:
        raise ValueError(f"Room inconnue : {room!r} (attendu : {sorted(ROOM_ADAPTERS)})")
    if format_etude not in ("Écrit", "Vidéo", "Peu importe"):
        raise ValueError(f"Format d'étude inconnu : {format_etude!r} (attendu : Écrit / Vidéo / Peu importe)")

    result = analyze(hh_dir, hero=hero, room=room)

    if result["parse_errors"]:
        print(f"⚠ {result['parse_errors']} main(s) non parsée(s) sur {result['n_files']} fichier(s) "
              f"-- à vérifier avant d'envoyer quoi que ce soit au joueur.", file=sys.stderr)

    if result["priority"] is None:
        print(f"Aucune opportunité en confiance High sur {result['total_hands']} mains / "
              f"{result['n_files']} fichier(s) -- pas assez de données pour un check-up "
              f"'Actionable' (règle D.7, section 2.3 du Playbook). Ne pas envoyer de rapport : "
              f"répondre au joueur qu'il faut encore jouer/uploader avant un premier verdict.",
              file=sys.stderr)
        return None

    token = token or new_token()
    values, resources = build(result, prenom=prenom, preferred_format=format_etude, language=language,
                               email=email, record_history=record_history)
    html = render(values, demo_banner=False)

    repeated = [r for r in resources if r.get("repeat")]
    if repeated:
        print(f"⚠ {len(repeated)} ressource(s) déjà envoyée(s) à ce joueur lors d'un cycle précédent "
              f"(pool frais épuisé pour {result['priority']['detector']}) : "
              + ", ".join(r["title"] for r in repeated), file=sys.stderr)

    if out is None:
        reports_dir = next((p for p in REPORTS_DIR_CANDIDATES if os.path.isdir(os.path.dirname(p)) or os.path.isdir(p)),
                            REPORTS_DIR_CANDIDATES[0])
        out = os.path.join(reports_dir, f"{token}.html")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        f.write(html)

    print("Token :", token)
    print("Fichier généré :", out)
    print("Mains analysées :", result["total_hands"], "/ fichiers :", result["n_files"], "/ erreurs de parsing :", result["parse_errors"])
    print("Priorité choisie :", result["priority"]["label"], "(", result["priority"]["detector"], ") -- confiance",
          result["priority"]["confidence"], "sur", result["priority"]["evidence_n"], "situations")
    print("\n--> À FAIRE avant tout envoi au joueur : ouvrir ce fichier, relire la priorité et les preuves,")
    print("    puis seulement si ça semble juste : uploader vers site/reports/ par FTP et répondre au joueur")
    print("    avec le lien https://inmovmt.com/reports/" + token + ".html (adapter le domaine si besoin).")
    return {"token": token, "out": out, "result": result, "resources": resources}


if __name__ == "__main__":
    ap = argparse.ArgumentParser(
        description="Génère un check-up (demo ou réel). Le mode réel ne fait qu'écrire le fichier "
                     "-- il ne l'envoie jamais tout seul, la relecture humaine reste manuelle."
    )
    ap.add_argument("--demo", action="store_true", help="Génère le rapport de démo sur données synthétiques")
    ap.add_argument("hh_dir", nargs="?", help="Dossier contenant les hand histories du joueur (mode réel)")
    ap.add_argument("hero", nargs="?", help="Nom/pseudo du joueur dans les hand histories (mode réel)")
    ap.add_argument("prenom", nargs="?", help="Prénom à afficher dans le rapport (mode réel)")
    ap.add_argument("format_etude", nargs="?", choices=["Écrit", "Vidéo", "Peu importe"],
                     help="Format d'étude préféré déclaré en intake (mode réel)")
    ap.add_argument("--room", default="winamax", choices=sorted(ROOM_ADAPTERS), help="Salle (mode réel)")
    ap.add_argument("--language", default="FR", choices=["FR", "EN"], help="Langue du rapport (mode réel)")
    ap.add_argument("--token", default=None, help="Token de lien privé (généré automatiquement si omis)")
    ap.add_argument("--out", default=None)
    ap.add_argument("--email", default=None,
                     help="Email du joueur (mode réel) -- active la mémoire de rotation des ressources (E.14)")
    ap.add_argument("--record-history", action="store_true",
                     help="Mémorise immédiatement les ressources choisies comme envoyées (à réserver au vrai envoi, "
                          "pas à un test/re-génération manuelle -- cf. process_submission.py)")
    args = ap.parse_args()

    if args.demo:
        result = analyze("/sessions/adoring-funny-archimedes/mnt/outputs/synthetic_history", hero="TestHero")
        values, _resources = build(result, prenom="Sample", preferred_format="Peu importe", language="EN")
        html = render(values, demo_banner=True)
        out = args.out or os.path.join(os.path.dirname(__file__), "site", "demo-report.html")
        os.makedirs(os.path.dirname(out), exist_ok=True)
        with open(out, "w", encoding="utf-8") as f:
            f.write(html)
        print("Écrit :", out)
        print("Priorité choisie :", result["priority"]["label"], "(", result["priority"]["detector"], ")")
    elif args.hh_dir and args.hero and args.prenom and args.format_etude:
        outcome = run_real(args.hh_dir, args.hero, args.prenom, args.format_etude,
                            room=args.room, language=args.language, token=args.token, out=args.out,
                            email=args.email, record_history=args.record_history)
        sys.exit(0 if outcome else 2)
    else:
        print("Usage :\n"
              "  Démo   : python3 build_report.py --demo\n"
              "  Réel   : python3 build_report.py <dossier_hh> <hero> <prenom> <\"Écrit\"|\"Vidéo\"|\"Peu importe\"> "
              "[--room winamax|pokerstars|ggpoker] [--language FR|EN] [--token ...] [--out ...]",
              file=sys.stderr)
        sys.exit(1)
