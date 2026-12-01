"""
Resource Graph V1 -- section 2.10 du Playbook.

Migration 2026-08-30 : chargé désormais depuis resource_graph.xlsx (178
références couvrant les 8 détecteurs Core 8, vérifiées manuellement -- jamais
d'URL inventée, cf. Annexe E.4 du Playbook) plutôt que d'un dict Python codé
en dur et limité aux 3 détecteurs pilotes. Le xlsx reste la seule source de
vérité (c'est lui que le Playbook référence et que quelqu'un d'autre qu'un
développeur peut mettre à jour) ; ce module se contente de le lire et de
sélectionner les ressources à afficher.

Règle produit (bêta, 2026-10-16) : une seule ressource affichée par check-up,
filtrées selon le format d'étude préféré déclaré par le joueur (Écrit /
Vidéo / Peu importe) -- jamais le catalogue complet d'un coup.

Mémoire de rotation (2026-09-17, Annexe E.14) : avant cette date,
pick_resources() était purement déterministe -- même détecteur + même
langue + même format = toujours les 2 mêmes liens, cycle après cycle. Sur un
produit dont la boucle de rétention est le check-up mensuel répété (pas la
consultation de contenu), un joueur dont la priorité ne change pas d'un mois
sur l'autre (cas courant : corriger un vrai leak prend plusieurs cycles)
recevait donc trois fois de suite exactement le même lien. Ce module tient
désormais un historique par (email joueur, détecteur) et évite de reproposer
une ressource déjà envoyée tant qu'une alternative fraîche existe -- il ne
se rabat sur une répétition que si le pool est réellement épuisé, et le
signale alors explicitement (clé "repeat" sur la ressource retournée).

Décision produit associée (Olivier, 2026-09-17) : la langue n'est plus un
filtre dur mais une simple préférence de tri. Un joueur FR peut très bien
progresser avec une ressource EN -- lui interdire l'accès au pool anglophone
appauvrissait artificiellement certains détecteurs (ex. D.4.4 : 4 ressources
FR seulement contre 13 EN) et accélérait l'épuisement du pool FR alors que
la même information existe, simplement pas encore traduite/écrite en FR.
"""
import json
import os
import openpyxl

_XLSX_CANDIDATES = [
    os.path.join(os.path.dirname(__file__), "resource_graph.xlsx"),
    os.path.join(os.path.dirname(__file__), "..", "resource_graph.xlsx"),
    "/sessions/adoring-funny-archimedes/mnt/Poker OS/OUTPUTS/Poker Improvement System/resource_graph.xlsx",
]

# Historique des ressources déjà envoyées à chaque joueur, par détecteur --
# même logique de résolution de chemin que le xlsx (script isolé en test vs
# disposition livrée où resource_graph.xlsx/resource_history.json sont
# frères de code/ et site/).
_HISTORY_CANDIDATES = [
    os.path.join(os.path.dirname(__file__), "resource_history.json"),
    os.path.join(os.path.dirname(__file__), "..", "resource_history.json"),
    "/sessions/adoring-funny-archimedes/mnt/Poker OS/OUTPUTS/Poker Improvement System/resource_history.json",
]

# Le champ "Format d'étude préféré" (2.4) utilise Écrit/Vidéo/Peu importe ;
# le Resource Graph utilise des types plus fins -- cette table les relie.
_FORMAT_TO_TYPE = {
    "Écrit": {"Écrit", "Outil interactif", "Forum", "Livre"},
    "Vidéo": {"Vidéo"},
}

# The resource workbook groups both steal detectors under D.4.8.
_RESOURCE_DETECTOR_ALIASES = {
    "D.4.8A": "D.4.8",
    "D.4.8B": "D.4.8",
}

_STATUS_RANK = {"Disponible": 0, "Partiel": 1, "Lacune constatée": 2}

_ROWS = None


def _infer_cost(note):
    """Le xlsx n'a pas de colonne coût dédiée -- le statut payant est
    documenté dans la colonne Note en texte libre ("Payant", "Payant
    (abonnement RIO)", etc., cf. audit du 2026-08-30). Mieux vaut cette
    inférence texte qu'un "Gratuit" affiché à tort sur une ressource payante."""
    if not note:
        return "Gratuit"
    n = str(note).lower()
    if "payant" in n or "abonnement" in n or "subscription" in n:
        return "Payant"
    return "Gratuit"


def _load_rows():
    path = next((p for p in _XLSX_CANDIDATES if os.path.exists(p)), None)
    if path is None:
        raise FileNotFoundError(
            "resource_graph.xlsx introuvable (cherché : " + ", ".join(_XLSX_CANDIDATES) + ")"
        )
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    ws = wb["Resource Graph"]
    rows = []
    for r in ws.iter_rows(min_row=2, values_only=True):
        idd, det, pilote, lang, typ, titre, source, url, statut, datev, note = r
        if not idd:
            continue
        rows.append({
            "detector": idd, "detector_label": det, "scope": pilote, "language": lang,
            "type": typ, "title": titre, "provider": source, "url": url,
            "status": statut, "last_checked": datev, "note": note,
            "cost": _infer_cost(note),
        })
    return rows


def all_rows():
    global _ROWS
    if _ROWS is None:
        _ROWS = _load_rows()
    return _ROWS


def _history_path():
    for p in _HISTORY_CANDIDATES:
        if os.path.exists(p):
            return p
    # Rien n'existe encore -- on crée à côté du xlsx si on l'a trouvé, sinon
    # à côté du script (comportement identique à _XLSX_CANDIDATES).
    xlsx_path = next((p for p in _XLSX_CANDIDATES if os.path.exists(p)), None)
    if xlsx_path:
        return os.path.join(os.path.dirname(xlsx_path), "resource_history.json")
    return _HISTORY_CANDIDATES[0]


def _normalize_email(email):
    return (email or "").strip().lower()


def load_history():
    path = _history_path()
    if not os.path.exists(path):
        return {}
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def _save_history(history):
    path = _history_path()
    with open(path, "w", encoding="utf-8") as f:
        json.dump(history, f, ensure_ascii=False, indent=2, sort_keys=True)


def pick_resources(detector_code, preferred_format="Peu importe", language=None, n=2,
                    email=None, record=False):
    """Sélectionne jusqu'à n ressources pour un détecteur donné.

    - preferred_format ("Écrit" / "Vidéo" / "Peu importe") filtre par type ;
      "Peu importe" n'applique aucun filtre.
    - language ("EN" / "FR") est une préférence de TRI, pas un filtre dur
      (décision Olivier, 2026-09-17) : une ressource dans l'autre langue
      reste éligible, elle est juste classée après une ressource équivalente
      dans la langue demandée.
    - email, si fourni, active la mémoire de rotation (Annexe E.14) : les
      ressources déjà envoyées à ce joueur pour ce détecteur sont classées
      en dernier (on ne les reprend que si le pool frais est épuisé), et
      chaque ressource retournée porte une clé "repeat" (True si déjà vue).
    - record=True mémorise immédiatement les ressources choisies pour cet
      email+détecteur. À mettre à False (par défaut) pour une simulation ou
      avant l'envoi effectif ; le flux de soumission confirme l'historique
      après l'envoi manuel du rapport.
    - Priorité de statut : Disponible > Partiel > Lacune constatée. Les
      lignes "Lacune constatée" ne sont JAMAIS renvoyées comme lien -- elles
      signalent qu'une fiche de synthèse maison doit être écrite (E.4),
      cf. has_gap().
    """
    resource_detector = _RESOURCE_DETECTOR_ALIASES.get(detector_code, detector_code)
    rows = [r for r in all_rows() if r["detector"] == resource_detector]
    if not rows:
        return []
    if preferred_format in _FORMAT_TO_TYPE:
        wanted_types = _FORMAT_TO_TYPE[preferred_format]
        filtered = [r for r in rows if r["type"] in wanted_types]
        if filtered:
            rows = filtered

    usable = [r for r in rows if r["status"] != "Lacune constatée"]
    if not usable:
        return []

    email_key = _normalize_email(email)
    history = load_history() if email_key else {}
    shown = set(history.get(email_key, {}).get(detector_code, [])) if email_key else set()

    # Priorité : d'abord ressources jamais vues par ce joueur pour ce
    # détecteur, puis statut (Disponible > Partiel), puis langue demandée
    # (préférence, pas exclusion), puis Gratuit avant Payant -- le produit
    # promet "free, external, or something you already own", pas une
    # surprise payante en première recommandation quand une alternative
    # gratuite existe pour le même détecteur.
    cost_rank = {"Gratuit": 0, "Payant": 1}

    def sort_key(r):
        already_shown = 1 if r["url"] in shown else 0
        lang_match = 0 if (language and r["language"] == language) else 1
        return (already_shown, _STATUS_RANK.get(r["status"], 3), lang_match, cost_rank.get(r["cost"], 1))

    usable = sorted(usable, key=sort_key)
    picked = [dict(r) for r in usable[:n]]  # copie -- on ajoute "repeat" sans muter all_rows()
    for r in picked:
        r["repeat"] = r["url"] in shown

    if email_key and record and picked:
        record_resources(email_key, detector_code, picked)

    return picked


def record_resources(email, detector_code, resources):
    """Mémorise les ressources réellement envoyées à un joueur."""
    email_key = _normalize_email(email)
    if not email_key:
        raise ValueError("Une adresse email est nécessaire pour historiser les ressources envoyées.")
    urls = [resource["url"] for resource in resources if resource.get("url") not in (None, "", "#")]
    if not urls:
        return
    history = load_history()
    per_detector = history.setdefault(email_key, {}).setdefault(detector_code, [])
    for url in urls:
        if url not in per_detector:
            per_detector.append(url)
    _save_history(history)


def has_gap(detector_code):
    """True si CE détecteur n'a que des lignes "Lacune constatée" -- une
    fiche de synthèse maison doit être écrite avant d'envoyer un check-up
    dont la priorité tombe sur ce détecteur (E.4, décision 2026-08-18)."""
    resource_detector = _RESOURCE_DETECTOR_ALIASES.get(detector_code, detector_code)
    rows = [r for r in all_rows() if r["detector"] == resource_detector]
    return bool(rows) and all(r["status"] == "Lacune constatée" for r in rows)


if __name__ == "__main__":
    for det in ["D.4.1", "D.4.2", "D.4.3", "D.4.4", "D.4.5", "D.4.6", "D.4.7", "D.4.8"]:
        picked = pick_resources(det, preferred_format="Peu importe")
        print(det, "->", [(p["title"], p["type"], p["language"]) for p in picked], "| gap:", has_gap(det))
