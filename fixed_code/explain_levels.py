"""
Rendu à deux registres pour les 9 détecteurs "Core 8" (build_report.py) --
extension 2026-12-01 du principe déjà appliqué à push/fold
(cf. explain_pushfold.py), suite à la décision produit du même jour
(Olivier) : adapter le langage au niveau déclaré du joueur (amateur /
confirmé), pas afficher le même vocabulaire technique à tout le monde.

Ce module NE REMPLACE PAS build_report._describe() -- il s'appuie dessus
pour le registre "confirmé" (texte déjà existant, déjà validé, inchangé)
et ajoute une version "amateur" en plain langage pour chaque détecteur.
Toujours ancré dans les chiffres réellement calculés (jamais de texte
générique flottant) -- même principe que le registre confirmé. Les mêmes
réserves épistémiques sont gardées dans les deux registres (ex. "ce
chiffre seul ne prouve rien"), juste formulées plus simplement.
"""
from player_level import AMATEUR, CONFIRME, normalize_level


def _pct(dist, key):
    return dist.get(key, 0)


def _describe_amateur(opp):
    """Miroir en langage simple de build_report._describe() -- une branche
    par détecteur, mêmes chiffres, vocabulaire sans jargon (pas de "c-bet",
    "3-bet", "SRP", "barrel" non expliqués -- soit reformulés, soit
    introduits entre parenthèses en clair)."""
    det = opp["detector"]
    n = opp["evidence_n"]
    dist = opp.get("distribution", {})

    if det == "D.4.1":
        description = (f"Quand ton adversaire relance depuis le bouton (la dernière position à "
                        f"parler) et que tu es au gros blind, tu te couches {_pct(dist,'fold')}% "
                        f"du temps sur {n} situations de ce type. Ce chiffre décrit juste ce que "
                        f"tu fais aujourd'hui ; il ne dit pas encore si c'est trop ou pas assez.")
        preuves = [
            f"{_pct(dist,'fold')}% couche / {_pct(dist,'call')}% suit / {_pct(dist,'3bet')}% relance derrière, sur {n} situations",
            "Les limites de chaque session réelle ne sont pas connues avec certitude à partir des fichiers exportés.",
            "Seulement les mains à deux joueurs, tables non standards écartées",
        ]
        hypothese = ("À vérifier : certaines mains où tu te couches mériteraient d'être regardées "
                     "une par une, en tenant compte de ta main et du prix à payer pour suivre.")
    elif det == "D.4.2":
        description = (f"Quand tu as juste suivi une relance avant les 3 premières cartes "
                        f"communes (le flop), et que ton adversaire mise juste après, tu te "
                        f"couches {_pct(dist,'fold')}% du temps sur {n} situations.")
        preuves = [
            f"{_pct(dist,'fold')}% couche / {_pct(dist,'call')}% suit, sur {n} situations",
            "Les limites de chaque session réelle ne sont pas connues avec certitude à partir des fichiers exportés.",
            "Uniquement les pots à deux joueurs sans relance avant le flop (les pots avec relance sont comptés à part)",
        ]
        hypothese = ("À vérifier : ce chiffre doit être regardé selon ta position à table, ce "
                     "qu'il y a sur le flop et la taille de la mise adverse, avant de dire que tu "
                     "te couches trop.")
    elif det == "D.4.3":
        barrel = opp.get("turn_barrel_rate")
        extra = (f" Une autre mesure, sur un autre groupe de mains, montre que tu remets une "
                 f"mise à la carte suivante {barrel}% du temps — ces deux chiffres ne sont pas "
                 "additionnés.") if barrel is not None else ""
        description = (f"Quand c'est toi qui as relancé avant le flop et que ton adversaire ne "
                        f"mise pas après les 3 premières cartes, tu mises quand même "
                        f"{_pct(dist,'cbet')}% du temps sur {n} situations.{extra}")
        preuves = [
            f"{_pct(dist,'cbet')}% tu mises / {_pct(dist,'check')}% tu ne mises pas, sur {n} situations",
            "Les limites de chaque session réelle ne sont pas connues avec certitude à partir des fichiers exportés.",
            f"Mesure séparée à la carte suivante : {barrel}%, non additionnée à ce chiffre" if barrel is not None else "Signal à confirmer avec ton comportement à la carte suivante",
        ]
        hypothese = ("Tu mises peut-être systématiquement après le flop sans pouvoir toujours "
                     "tenir cette mise à la carte suivante — ça peut déplacer le problème d'une "
                     "carte à l'autre plutôt que de le régler.")
    elif det == "D.4.4":
        description = (f"Si ton adversaire remet une mise à la 4e carte commune (le tournant) "
                        f"après que tu as suivi sa mise au flop, tu te couches "
                        f"{_pct(dist,'fold')}% du temps sur {n} situations. Ce chiffre ne tient "
                        f"pas compte de la taille des mises adverses.")
        preuves = [
            f"{_pct(dist,'fold')}% couche / {_pct(dist,'call')}% suit / {_pct(dist,'raise')}% relance, sur {n} situations",
            "Les limites de chaque session réelle ne sont pas connues avec certitude à partir des fichiers exportés.",
            "Aucune comparaison par taille de mise n'est disponible dans cette analyse",
        ]
        hypothese = ("À vérifier : avant de changer quoi que ce soit, il faut comparer ces "
                     "décisions à des repères adaptés et regarder la taille des mises, pas "
                     "seulement ce chiffre global.")
    elif det == "D.4.5":
        cbet = opp.get("flop_cbet_rate")
        extra = (f" (mesure séparée au flop : tu mises dans {cbet}% des cas, sur un groupe de "
                 "mains différent)") if cbet is not None else ""
        description = (f"Après avoir misé au flop et t'être fait suivre, tu arrêtes de miser à "
                        f"la 4e carte (le tournant) {_pct(dist,'check')}% du temps sur "
                        f"{n} situations{extra}.")
        preuves = [
            f"{_pct(dist,'barrel')}% tu remises / {_pct(dist,'check')}% tu arrêtes, sur {n} situations",
            "Les limites de chaque session réelle ne sont pas connues avec certitude à partir des fichiers exportés.",
            f"Mesure séparée au flop : {cbet}%, sur un groupe de mains différent" if cbet is not None else "Signal à confirmer avec ton comportement au flop",
        ]
        hypothese = ("Tu mises peut-être trop souvent au flop pour pouvoir tenir la pression à "
                     "la carte suivante — tu relances fort au début, puis tu lâches vite.")
    elif det == "D.4.6":
        rates = opp.get("per_position_3bet_rate", {})
        top = max(rates, key=rates.get) if rates else "?"
        low = min(rates, key=rates.get) if rates else "?"
        description = (f"Tu relances une relance adverse beaucoup plus souvent depuis {top} "
                        f"({rates.get(top,'?')}%) que depuis {low} ({rates.get(low,'?')}%) — un "
                        f"écart de {opp.get('divergence_pts','?')} points sur {n} situations "
                        f"comparées.")
        preuves = [
            "Fréquence de relance par position : " + ", ".join(f"{p} {r}%" for p, r in sorted(rates.items(), key=lambda x: -x[1])),
            "Les limites de chaque session réelle ne sont pas connues avec certitude à partir des fichiers exportés.",
            "Comparaison avec tes propres chiffres à d'autres positions, pas avec une référence extérieure",
        ]
        hypothese = (f"L'un de ces deux chiffres est probablement décalé par rapport à l'autre : "
                     f"soit tu relances trop depuis {top}, soit pas assez depuis {low} — c'est "
                     f"l'écart entre les deux qui compte, pas le chiffre pris seul.")
    elif det.startswith("D.4.7"):
        by_pos = opp.get("by_position_fold_rate", {})
        focus_pos = opp["id"].split("_")[-1]
        description = (f"Quand tu as toi-même relancé en premier depuis {focus_pos} et qu'on te "
                        f"relance derrière, tu te couches {_pct(dist,'fold')}% du temps sur "
                        f"{n} situations — nettement plus que depuis tes autres positions "
                        f"d'ouverture ({opp.get('baseline_fold_rate_other_positions','?')}%).")
        preuves = [
            f"{_pct(dist,'fold')}% couche / {_pct(dist,'call')}% suit / {_pct(dist,'4bet')}% re-relance, sur {n} situations",
            "Taux de couche par position d'ouverture : " + ", ".join(f"{p} {r}%" for p, r in sorted(by_pos.items(), key=lambda x: -x[1])),
            "Les limites de chaque session réelle ne sont pas connues avec certitude à partir des fichiers exportés.",
        ]
        hypothese = (f"Tu ouvres peut-être avec trop de mains différentes depuis {focus_pos} "
                     f"pour bien répondre quand on te relance, ou tu te couches trop facilement "
                     f"dans ce cas précis.")
    elif det == "D.4.8A":
        description = (f"Quand tu es en bonne position pour parler en dernier (bouton ou juste "
                        f"avant) et que personne n'a encore misé, tu tentes de prendre les "
                        f"blinds {_pct(dist,'open')}% du temps sur {n} situations.")
        preuves = [
            f"{_pct(dist,'open')}% tu tentes / {_pct(dist,'fold')}% tu te couches, sur {n} situations",
            "Les limites de chaque session réelle ne sont pas connues avec certitude à partir des fichiers exportés.",
            "Détail par position : " + ", ".join(f"{p} {d.get('open','?')}% tentatives" for p, d in opp.get("by_position", {}).items()),
        ]
        hypothese = ("Ta fréquence pour tenter de prendre les blinds peut être ajustée selon ce "
                     "que montre le détail par position ci-dessus.")
    else:  # D.4.8B
        description = (f"Quand un adversaire en bonne position tente de prendre tes blinds, tu "
                        f"te couches {_pct(dist,'fold')}% du temps sur {n} situations (en dehors "
                        f"du cas où tu es au gros blind face au bouton, déjà compté à part).")
        preuves = [
            f"{_pct(dist,'fold')}% couche / {_pct(dist,'3bet')}% relance / {_pct(dist,'call')}% suit, sur {n} situations",
            "Les limites de chaque session réelle ne sont pas connues avec certitude à partir des fichiers exportés.",
            "Limité aux cas où tu es au petit blind face au bouton/avant-dernière position, ou au gros blind face à l'avant-dernière position",
        ]
        hypothese = ("Ta façon de défendre tes blinds en dehors de ce cas précis mérite "
                     "probablement un ajustement du même type.")

    return description, preuves, hypothese


def describe_for_level(opp, declared_level=CONFIRME):
    """Point d'entrée unique : renvoie (description, preuves, hypothese)
    dans le registre demandé. Importe build_report localement pour éviter
    un import circulaire (build_report pourra importer ce module)."""
    level = normalize_level(declared_level)
    if level == AMATEUR:
        return _describe_amateur(opp)
    import build_report
    return build_report._describe(opp)
