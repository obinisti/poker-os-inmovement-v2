# InMovement — Moteur technique (Opportunity Detection Engine)

## Pitch
Un pipeline déterministe à 6 couches (Parse → Situations → Metrics → Detection → Prioritization → Recommendation) qui détecte 8 opportunités de jeu ("Core 8") à partir de vraies mains, le LLM n'intervenant qu'en dernière couche pour expliquer — jamais pour calculer.

## Objectif & état actuel
Objectif : produire, à partir d'un export d'historique de mains, une priorité unique et défendable ("pourquoi maintenant") plutôt qu'un tableau de stats. État au 2026-09-13 : le pipeline tourne en bout-en-bout sur infrastructure réelle (test du 2026-09-02), mais **uniquement sur données synthétiques** (`synthetic_hh_export.zip`, 9 000 mains générées par `gen_hh.py`, seed fixe 42, 3 leaks injectés délibérément). Aucune main de cash game réelle n'a encore traversé le moteur — c'est le risque ouvert n°1, répété plusieurs fois dans les échanges. Le seul test "réel" effectué (`test_real_parser.py`) valide que le parser Winamax survit à du texte réel, mais sur un fichier de **tournoi**, pas de cash 6-max, et ne valide aucun seuil de détection.

## Décisions & arbitrages déjà tranchés (à ne pas rejouer)
- **Séparation stricte déterministe / LLM** (§2.5) : le moteur calcule, le LLM explique — jamais l'inverse. Choix de crédibilité, pas de commodité technique.
- **3 salles de lancement, dans cet ordre de priorité** : Winamax (adaptateur durci sur 7 209 mains de tournoi réelles, 90,8% de succès de parsing après corrections), PokerStars (adaptateur écrit à partir d'une librairie de référence "pokerregion/poker", jamais testé sur un vrai export), GGPoker (adaptateur écrit à partir de 2 mains réelles postées publiquement sur le forum support PokerTracker, validé sur ces 2 + 3 mains synthétiques, jamais testé sur un vrai export en masse). Choix justifié par la couverture marché (Winamax fort seulement FR/ES/PT/DE ; PokerStars couvre DE/ES/UK/US régulé/Brésil) et par la politique GGPoker (export HH post-session autorisé pour analyse personnelle, pas de HUD temps réel — vérifié via leur Security & Ecology Policy).
- **Comparaison V1 = cohérence interne du joueur (vs. lui-même selon contexte), pas un benchmark GTO** — positionnement anti "solveur", tranché explicitement.
- **3 détecteurs pilotes** pour les 15–20 premiers check-ups manuels : BB vs BTN defense, Fold vs turn barrel, Fold to 3-bet.
- **Migration du code** (2026-08-30) : `detect.py` consomme désormais `hand_common.py` + adaptateurs de salle directement ; l'ancien `parser.py` dupliqué est abandonné.
- **`resource_graph.py` lit directement `resource_graph.xlsx`** (plus de dictionnaire codé en dur) ; sélectionne ≤2 ressources par détecteur selon le format d'étude préféré du joueur ; `has_gap()` signale les détecteurs sans ressource vérifiée.
- **`process_submission.py` n'automatise jamais l'envoi ni la suppression** — script local qu'Olivier lance après récupération FTP, produit une checklist de revue + un brouillon de réponse, contrôle humain systématique avant envoi.
- Formule de Priority Score v0.1 (Annexe A) : `0,30×Impact + 0,25×Frequency + 0,25×Confidence + 0,15×Trainability − 0,05×Effort` — **explicitement documentée comme hypothèse de travail v0.1, pas une vérité poker**. Ne pas la retraiter comme validée sans données réelles.
- Seuils de confiance (Exploratory/Directional/Actionable) fixés par détecteur (ex. BB vs BTN : High ≥300 spots + 10 sessions ; Medium 150–300 ; Low <150) — mêmes réserves, seuils v0.1 à recalibrer sur cohorte réelle.

## À écarter
- Support multi-format/multi-salle au-delà des 3 salles de lancement, avant preuve.
- Mode "auto-diagnostic sans historique de mains".
- Notion de leak "résolu" (le poker est jugé trop complexe pour ça).
- Règle D.7 ("écart statistiquement ET pratiquement significatif") : **pas encore codée** — un détecteur peut aujourd'hui devenir la priorité affichée simplement en ayant assez de volume, sans confirmation que l'écart est significatif. Point ouvert, pas un choix définitif d'écarter la règle.

## Livrables existants
- Code : `hand_common.py`, `room_winamax.py`, `room_pokerstars.py`, `room_ggpoker.py`, `detect.py`, `resource_graph.py`, `build_report.py`, `process_submission.py`, `gen_hh.py` — aucun TODO/FIXME/XXX trouvé dans le code (les gaps connus sont suivis dans le Playbook, pas en commentaire de code).
- Core 8 détecteurs (Annexe D.3/D.4) : 1. BB vs BTN preflop defense, 2. Fold vs flop c-bet, 3. C-bet flop frequency, 4. Fold vs turn barrel, 5. Turn barrel after flop c-bet, 6. 3-bet frequency by position, 7. Fold to 3-bet, 8. Steal/defend steal.
- "Expansion 7" (9 détecteurs supplémentaires) planifiée pour V1.5 ; opportunités 21–25 en backlog (nécessitent un historique plus long ou des données indisponibles).
- Premier passage bout-en-bout réel (2026-09-02) : rapport généré et publié à `https://inmovmt.com/reports/de695d54be34e9755864.html` (fichier présent sur disque). Deux bugs trouvés et corrigés pendant ce test : chemin `site/` mal résolu par `build_report.py`, et dépendance `openpyxl` manquante localement.

## Prochaines étapes & questions ouvertes
- **Faire tourner le moteur sur de vraies mains de cash game 6-max** — non fait à ce jour, priorité n°1.
- Coder la règle D.7 (significativité pratique, pas seulement statistique).
- Valider les adaptateurs PokerStars et GGPoker sur un vrai export en masse (aujourd'hui : jamais testés / testés sur seulement 2 mains).
- Taxonomie formelle des situations (Annexe E.1, "chantier 2") — reste secondaire/ouvert.
- Recalibrer la formule de score et les seuils de confiance une fois des données réelles disponibles.

## Contexte utile
- **Personnes** : Olivier (dev solo).
- **Outils** : Python, `openpyxl` (lecture du Resource Graph), FTP (récupération manuelle des soumissions), OVH (hébergement).
- **Sources** : code (`code/*.py`), `Poker_GTM_90_Day_Playbook_v27.docx` Annexes D et E, journal Annexe F (entrées 2026-08-17 → 2026-09-02), `test_real_parser.py`.
- **Chiffres clés (sourcés)** : 7 209 mains de tournoi réelles testées sur l'adaptateur Winamax, 90,8% de succès de parsing ; 9 000 mains synthétiques pour le test bout-en-bout ; GGPoker validé sur 2 mains réelles + 3 synthétiques.

## Comment bosser avec moi
Direct, sans flatterie ni remplissage. Jamais de chiffre inventé — tout sourcé, hypothèses explicites (la formule de score et les seuils de confiance sont des hypothèses v0.1, pas des faits). Signale les vrais risques (le plus important ici : rien n'a encore tourné sur du vrai cash game) et challenge mes hypothèses faibles, y compris les miennes. Approfondis sur les décisions à enjeu (validation des adaptateurs, règle de significativité). Valide par lots. Livrables propres.
