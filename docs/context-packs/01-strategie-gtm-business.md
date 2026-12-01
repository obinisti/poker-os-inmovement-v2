# [CONFIDENTIEL] InMovement — Stratégie GTM & Business

## Pitch
InMovement est un "Personal Poker Improvement System" bootstrap, solo, qui dit au joueur quoi travailler ensuite (pas un tracker, un solveur ni un coach humain) — lancé en beta manuelle sur 3 salles et sans capital externe.

## Objectif & état actuel
Objectif : valider un cycle "check-up → priorité → plan → vérification" avec de vrais joueurs, en bootstrap, avant toute décision d'accélération. État au 2026-09-13 : le pipeline d'intake est en ligne sur `inmovmt.com` (OVH), un premier passage bout-en-bout a été validé le 2026-09-02 — mais avec des mains **synthétiques**, pas encore avec de vrais joueurs. Statut légal : bêta gratuite, non commerciale, exploitée par une seule personne, pas de société enregistrée. Le calendrier de lancement (S1–S4, 24 août–20 sept.) cible 15 partenaires design cumulés en semaine 2 et 10–15 check-ups cumulés en semaine 4 — aucun chiffre réel de cohorte n'est encore disponible (`cohort_tracker.xlsx` est un gabarit vide, ligne 1 explicitement marquée "Exemple — à remplacer").

## Décisions & arbitrages déjà tranchés (à ne pas rejouer)
- **Bootstrap, pas de levée** (journal 2026-08-21). Olivier a envisagé une levée (ticket ~150k€, Kima Ventures cité comme exemple) pour accélérer à l'international, puis a tranché pour le bootstrap. Comparables cités : GTO Wizard (22 500 abonnés payants, 39–199$/mois), Run It Once Training (25$/mois), Upswing Poker (49–99$/mois) — tous fondateurs-only, profitables, jamais VC. Les seuls poker-startups VC-backed identifiés (Virtue Poker 5M$, PurePoker 8M$) sont des plateformes real-money régulées, catégorie de risque différente.
- **Cible ICP large, pas restreinte aux limites** (journal 2026-08-18). Un audit externe suggérait de restreindre aux NL10–NL50 ; rejeté. Mix cohorte visé : 60% récréatif avancé / 40% grinder sérieux (Table 17).
- **Un seul tier payant**, testé successivement à 3 prix : 19€, 29€, 39€/mois (§7–8, Table 20) — pas de test A/B simultané, pas de 4 tiers.
- **Pas de publicité payante au lancement** ; canaux = communautés, contenu, recherche, recommandation.
- **North Star metric = "Verified Improvement Cycles"**, explicitement pas les téléchargements, le temps passé ou le volume de mains.
- **Nom de marque : InMovement** (domaine `inmovmt.com`), après deux tentatives abandonnées : *Momentum* (domaine devenu indisponible + collision avec des marques productivité) puis *NextEdge* (collision avec ≥5 apps poker existantes). Le nom de code interne du document reste "Personal Poker Improvement System" — décision explicite de ne pas renommer le projet en interne.
- **Décision de financement/budget** : budget cash total estimé 165–1 040€ (hors temps et conseil juridique) — postes : domaine/DNS, hébergement, email transactionnel, LLM, analytics, design, contingence (Table 29).
- **Cible de revenu bootstrap** (hypothèse de travail, pas un engagement) : 3 000–5 000 abonnés payants à 25–30€/mois ARPU ≈ 0,9–1,5M€ ARR. Le scénario "leader de catégorie" (~7–9M€ ARR, échelle GTO Wizard) est noté comme aspiration long terme, pas un objectif de calibrage.

## À écarter
- Application mobile native, plateforme communautaire, solveur, chatbot généraliste, marketplace de coaching/staking — avant J90.
- Support multi-format / multi-salle au-delà des 3 salles de lancement — avant preuve du funnel EN/FR.
- Traductions ES/PT/IT/DE — avant preuve sur EN/FR.
- Partenariats commerciaux ou affiliation influençant les recommandations.
- Mode "auto-diagnostic sans historique de mains" — un joueur sans HH exploitable n'est pas dans l'ICP MVP, il va en liste d'attente.
- Notion de leak "résolu" — abandonnée, le poker est jugé "trop complexe" pour déclarer un leak corrigé.
- Discord comme canal d'acquisition à froid — exclu du calendrier de lancement (relationnel/invitation uniquement).

## Livrables existants
- `Poker_GTM_90_Day_Playbook_v27.docx` (497 paragraphes, 44 tableaux) — document de référence actuel, "mémoire vivante" du projet. `v26` et versions `_old/v3` à `v25` conservées comme historique (v2 manquante, v1 est une version précoce beaucoup plus courte, sans Annexes D/E/F).
- Calendrier d'exécution 12 semaines avec seuils go/no-go (Table 22–23) et grille de décision à J90 (Accelerate/Iterate/Pivot/Stop, Table 31 — ex. Accelerate exige 15+ cycles vérifiés et 25–30 payants).
- `legal.html` (site) — mention légale bêta gratuite/non commerciale déjà publiée.

## Prochaines étapes & questions ouvertes
- Aucun test de prix réel n'a encore eu lieu (pas de cohorte réelle à ce jour).
- Statut juridique/société à trancher — toujours "pas de société enregistrée" au dernier état lu.
- Le scénario "leader de catégorie" n'a pas d'échéance engagée.
- La grille de décision J90 dépend de données de cohorte qui n'existent pas encore — premier jalon réel = accumuler des soumissions réelles via le pipeline d'intake désormais en ligne.

## Contexte utile
- **Personnes** : Olivier (fondateur solo, opérateur unique).
- **Outils** : OVH SAS (hébergement, cluster129), `hello@inmovmt.com` (contact), Excel (`cohort_tracker.xlsx` pour le suivi cohorte — actuellement vide).
- **Sources** : `Poker_GTM_90_Day_Playbook_v27.docx` (corps + Annexe F journal daté, 48 entrées), `legal.html`.
- **Chiffres clés (tous sourcés, aucun inventé)** : ARPU cible 25–30€/mois ; prix testés 19/29/39€ ; budget cash 165–1 040€ ; cible bootstrap 3 000–5 000 payants ≈ 0,9–1,5M€ ARR ; comparables marché GTO Wizard 22 500 abonnés payants (39–199$/mois), Run It Once 25$/mois, Upswing 49–99$/mois, Virtue Poker 5M$ levés, PurePoker 8M$ levés (sources externes citées dans le playbook, à re-vérifier si utilisées publiquement).
- **Attention confidentialité** : ce pack contient des chiffres financiers réels et une réflexion de levée nominative (Kima Ventures, ticket ~150k€) — ne pas diffuser tel quel en externe.

## Comment bosser avec moi
Direct, sans flatterie ni remplissage. Jamais de chiffre inventé — tout sourcé, hypothèses explicites (ex. formule de score, seuils de confiance = hypothèses v0.1, pas des vérités). Signale les vrais risques et challenge mes hypothèses faibles, y compris les miennes (ex. cible de revenu bootstrap tant qu'aucune cohorte réelle n'existe). Approfondis sur les décisions à enjeu (pricing, statut juridique, go/no-go J90). Valide par lots. Livrables propres.
