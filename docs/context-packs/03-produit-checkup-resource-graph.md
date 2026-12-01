# InMovement — Produit Check-up & Resource Graph

## Pitch
Un check-up en 10 écrans qui montre une seule priorité justifiée par 3 chiffres bruts (jamais un score composite affiché au joueur), reliée à au plus 2 ressources d'étude vérifiées et adaptées au format préféré du joueur.

## Objectif & état actuel
Objectif : que le joueur reparte avec "quoi travailler, pourquoi maintenant, avec quoi" — pas un tableau de stats. État au 2026-09-13 : le flow des 10 écrans et le modèle de scoring/confiance sont entièrement spécifiés et testés sur un **dry-run synthétique** (`Checkup_Dryrun_Report.docx` — 9 000 mains synthétiques, 31 sessions, NL10 6-max, leaks injectés délibérément, explicitement labellisé "ce ne sont pas de vraies mains"). La validation sur de vrais joueurs est le jalon suivant, conditionné à l'accumulation de soumissions réelles via le pipeline d'intake désormais en ligne. Le Resource Graph, lui, est une base réelle et peuplée : 178 ressources vérifiées (audit du 2026-09-02), pas un gabarit.

## Décisions & arbitrages déjà tranchés (à ne pas rejouer)
- **Structure fixe en 10 écrans** (§2.7, Table 9) : Check-up complet → Snapshot → #1 Priorité → Pourquoi maintenant ? → Preuve → Hypothèse → Plan 7 jours → Ressources (max 2) → Pas maintenant → Vérification.
- **Écran 4 ("Pourquoi maintenant ?") toujours 3 chiffres bruts** (situations, sessions, niveau de confiance) — **jamais un score composite affiché au joueur** ("jamais 84,7/100"). Choix de transparence/crédibilité, tranché.
- **Max 2 ressources par recommandation**, sélectionnées selon le format d'étude préféré du joueur (`resource_graph.py` / `pick_resources()`).
- **Un détecteur devient priorité #1 seulement en confiance High** — même si un autre détecteur a un score proche (ex. dry-run : "Fold to 3-bet" score 76,5 retenu vs. "BB vs BTN" score 75,0 non retenu, faute de confiance High).
- **Canal social (X/Twitter) explicitement écarté** comme source de ressource pour les 8 détecteurs — "aucun contenu jugé substantiel/durable" pour être cité.
- **Croissance du Resource Graph, traçable et documentée** (Annexe F) : 7 ressources (2026-08-17, 3 détecteurs pilotes) → 33 → 122 (2026-08-21, élargi à 8 détecteurs / 8 fronts de recherche) → 178 (audit 2026-09-02 : 1 ressource morte retirée — l'article PokerStars France c-bet redirige maintenant vers FanDuel.com —, 6 URLs corrigées, 1 gap FR comblé, 57 ressources ajoutées, 115 confirmées inchangées).
- Deux URLs candidates trouvées par Olivier lui-même (kill-tilt.fr, upswingpoker.com big-blind-defense) ont été vérifiées **mortes** et non ajoutées — discipline de vérification appliquée même à ses propres trouvailles.
- Le chiffre "122 références" resté en dur dans `report_template.html` était périmé — corrigé à 178 après l'audit.

## À écarter
- Afficher un score composite au joueur (rejeté définitivement, pas seulement pour l'instant).
- Sélectionner plus de 2 ressources par recommandation.
- Considérer un leak comme "résolu" un jour.
- X/Twitter comme source de ressources citables.

## Livrables existants
- `Checkup_Dryrun_Report.docx` — dry-run complet et étiqueté synthétique.
- `resource_graph.xlsx` — 178 lignes de données réelles (colonnes : ID détecteur, Détecteur, Pilote/Étendu, Langue, Type, Titre, Source, URL, Statut, Date vérif., Note) + feuille "Légende".
- `report_template.html` — gabarit à 47 placeholders utilisé pour les rapports démo et réels.
- Gaps FR documentés honnêtement à ce jour : pas de livre FR pour D.4.2, D.4.3, D.4.7, D.4.8 ; pas de vidéo FR pour D.4.4 (Fold vs Turn Barrel).

## Prochaines étapes & questions ouvertes
- Valider le flow des 10 écrans et les seuils de confiance sur de **vrais** check-ups (pas seulement dry-run synthétique).
- Combler les gaps de ressources FR identifiés (livres D.4.2/D.4.3/D.4.7/D.4.8, vidéo D.4.4).
- Suivre l'usure du Resource Graph dans le temps (des URLs meurent ou redirigent, comme montré par l'audit du 2026-09-02) — cadence de ré-audit à définir.

## Contexte utile
- **Personnes** : Olivier.
- **Outils** : Excel (`resource_graph.xlsx`), `resource_graph.py`, `build_report.py`.
- **Sources** : `Checkup_Dryrun_Report.docx`, `Poker_GTM_90_Day_Playbook_v27.docx` §2.7 (Table 9) et Annexe F (journal des audits de ressources).
- **Chiffres clés (sourcés)** : 178 ressources vérifiées au 2026-09-02 (vs. 122 avant audit) ; dry-run sur 9 000 mains synthétiques / 31 sessions NL10 6-max ; 3 opportunités détectées dans le dry-run (Fold to 3-bet score 76,5, BB vs BTN score 75,0, Fold vs turn barrel).

## Comment bosser avec moi
Direct, sans flatterie ni remplissage. Jamais de chiffre inventé — tout sourcé, et les données du dry-run doivent toujours être présentées comme synthétiques, jamais comme des résultats réels. Signale les vrais risques (rien n'est encore validé sur de vrais joueurs) et challenge mes hypothèses faibles. Approfondis sur les décisions à enjeu. Valide par lots. Livrables propres.
