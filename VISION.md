# InMovement — Poker Improvement System — Mémoire vivante du projet

*Document vivant : à mettre à jour à chaque décision structurante (pivot,
verrouillage de scope, changement d'architecture) — pas seulement relu.
Dernière mise à jour : 2026-12-01. Complète `poker-os-business-plan-revue.md`
(revue business du 01/12, décision de pivot) et les packs archivés dans
`docs/context-packs/` (état pré-pivot du 13/09/2026).*

## 1. Pitch

InMovement est un **"Personal Poker Improvement System"** : il dit au joueur
**quoi travailler ensuite**, et pourquoi, à partir de ses vraies mains — ce
n'est **ni un tracker** (pas de tableau de stats à explorer soi-même), **ni
un solveur** (pas de comparaison à un optimum GTO abstrait), **ni un coach
humain**. Il compare le joueur à **lui-même** dans des situations comparables,
et relie chaque priorité à au plus deux ressources d'étude vérifiées.

Projet solo, bootstrap, sans capital externe, opéré par Olivier.

## 2. État au 01/12/2026

- **Pivot stratégique acté le 01/12/2026** : le projet, conçu et construit
  jusqu'ici pour le cash game 6-max (NLHE), est réécrit autour du **tournoi
  (MTT)** — voir §5 et `poker-os-business-plan-revue.md`. Raison : le seul
  corpus réel disponible (les propres mains d'Olivier, Winamax) est 100%
  tournoi, et trois angles de marché indépendants (participation mondiale,
  chiffre d'affaires France/Espagne régulés, stratégie produit du comparable
  GTO Wizard) poussent tous vers le MTT plutôt que le cash.
- **Avant le pivot** (état au 13/09/2026, détaillé dans les context-packs) :
  pipeline d'intake en ligne sur `inmovmt.com` (OVH), premier passage
  bout-en-bout validé le 02/09/2026 — mais sur mains **synthétiques**
  uniquement. Zéro joueur réel, zéro check-up réel envoyé à cette date.
- **Depuis le pivot** (fil technique, 01/12/2026) : bugs P0 corrigés et
  validés sur 6 545+ vraies mains d'Olivier, couverture de parsing à 97,2%,
  premier détecteur spécifiquement tournoi (push/fold) construit et
  calibré sur ces vraies mains, rendu à deux registres de langage
  (amateur/confirmé) implémenté pour push/fold et pour les Core 8.
- **Prérequis bloquant non résolu** : l'équité utilisée par le détecteur
  push/fold (`equity.py`) est une équité Monte Carlo **contre une main
  adverse aléatoire**, **pas ajustée ICM/bounty**. Un vrai calcul d'EV de
  push/fold demande une range de call réaliste par profondeur de stack et
  un ajustement ICM — **pas encore livré**. Aucun check-up push/fold ne doit
  être envoyé à un vrai joueur avant que ce soit fait et validé (cf. §9).

## 3. Décisions verrouillées (à ne pas rejouer)

Ce qui suit a déjà été tranché explicitement ; une nouvelle discussion dessus
doit partir de ce qui a changé depuis, pas de zéro.

**Business / go-to-market**
- Bootstrap, pas de levée (décision du 21/08/2026, option levée ~150k€
  étudiée puis écartée).
- ICP large (pas restreint à des limites de mise), mix visé 60% récréatif
  avancé / 40% grinder sérieux — reformulé pour le MTT en §7 de la revue
  business (grinder MTT régulier → cœur de cible "joueur de tournois du
  dimanche/séries" → haut de funnel récréatif occasionnel → pro MTT en
  dernier → coach/stable hors scope).
- Un seul tier payant, testé séquentiellement à 19€/29€/39€ par mois — pas
  de test A/B simultané, pas de multi-tiers. Cible 3 000-5 000 abonnés
  payants à 25-30€ ARPU (≈0,9-1,5M€ ARR), confirmée comme calibrage de
  référence après le pivot (le pool de joueurs MTT France est plus large que
  le pool cash, ce qui soutient l'atteignabilité sans changer la cible).
- Pas de publicité payante au lancement ; canaux = communautés (ClubPoker,
  r/poker), contenu, recherche, recommandation. Discord exclu comme canal
  de recrutement à froid (relationnel/invitation uniquement).
- North Star metric : **"Verified Improvement Cycles"** — explicitement pas
  les téléchargements, le temps passé, ou le volume de mains.
- Nom de marque : **InMovement** (`inmovmt.com`), après deux tentatives
  abandonnées (Momentum, NextEdge — collisions de marque/domaine).
- ~~MTT standard (freezeout/rebuy, sans bounty) prioritaire au lancement ;
  Mystery KO (ICM+bounty), Expresso (ICM hyper-court) et Payback différés~~
  **Décision remplacée le 01/12/2026 (fil technique), cf. §5bis** : l'examen
  du vrai historique Winamax d'Olivier (site, "Historique des tournois")
  montre que l'écrasante majorité de son volume réel est en formats
  bounty/Mystery KO (CYGNUS/Space KO, KO Battles, Thunder Mystery, Mystery
  KO) — pas en MTT standard sans bounty. Olivier a tranché : **le bounty
  (Mystery KO/Space KO) devient prioritaire pour l'ICM**, pas différé,
  parce que c'est ce qu'il joue réellement et que c'est sur ce corpus qu'on
  pourra tester. Expresso et Payback restent différés (aucune donnée
  n'indique le contraire pour l'instant).

**Produit**
- Check-up en 10 écrans à structure fixe (complet → snapshot → priorité #1
  → pourquoi maintenant → preuve → hypothèse → plan 7 jours → ressources
  max 2 → pas maintenant → vérification).
- **Jamais de score composite affiché au joueur** (toujours 3 chiffres bruts
  à l'écran "pourquoi maintenant" : situations, sessions, confiance) — choix
  de transparence tranché définitivement.
- Max 2 ressources par recommandation, sélectionnées selon le format d'étude
  préféré du joueur, avec rotation pour éviter de répéter les 2 mêmes liens
  à chaque cycle mensuel (depuis le 17/09/2026).
- Une priorité ne devient "#1 affichée" qu'en confiance **High**, même si un
  autre détecteur a un score proche.
- Niveau du joueur (amateur/confirmé) **déclaratif**, jamais inféré du
  comportement (décision du 01/12/2026, `player_level.py`).
- Pas de notion de leak "résolu" — le poker est jugé trop complexe pour
  déclarer un leak définitivement corrigé.

**Architecture technique**
- Séparation stricte **déterministe / LLM** : le moteur calcule, le LLM
  explique — jamais l'inverse. Choix de crédibilité, pas de commodité.
- Comparaison toujours **à soi-même** (cohérence interne selon le contexte),
  jamais à un benchmark GTO absolu — positionnement anti-solveur explicite.
- Le moteur (Layers 2+) ne connaît que la **structure canonique**
  (`hand_common.py`), jamais le texte brut ni la salle d'origine — un seul
  endroit où vit la logique "quelle situation est-ce que je regarde".
- Librairies établies plutôt que réécrites à la main quand la correction
  n'est pas le risque à prendre sous contrainte de temps (ex. `treys` pour
  l'évaluation de mains dans `equity.py`).
- `process_submission.py` ne pousse jamais aucun envoi ou suppression
  automatiquement — contrôle humain systématique avant toute action sur une
  vraie soumission de joueur.

**Site / recrutement**
- Jamais de score ou de prix sur le site public avant la fin des tests de
  pricing.
- Formulation honnête : "analyse automatisée, mais chaque rapport est relu
  et approuvé personnellement avant envoi" (pas "service manuel").
- Le mot "IA" délibérément évité dans la communication publique (pas un
  oubli).
- Règle "contribuer avant de promouvoir" sur ClubPoker.

## 4. Architecture technique (pipeline à 6 couches)

```
1. Parse            room_winamax.py / room_pokerstars.py / room_ggpoker.py
                     texte propriétaire de salle -> structure canonique
2. Situations        hand_common.py (structure canonique partagée)
3. Metrics          )
4. Detection         } detect.py — Core 8 + détecteur pilote push/fold
5. Prioritization   )            (pushfold.py)
6. Recommendation    build_report.py (+ explain_levels.py / explain_pushfold.py
                     pour le rendu à deux registres amateur/confirmé)
```

- **Core 8** (cash game, hérité pré-pivot) : BB vs BTN preflop defense,
  Fold vs flop c-bet, C-bet flop frequency, Fold vs turn barrel, Turn barrel
  after flop c-bet, 3-bet frequency by position, Fold to 3-bet, Steal/defend
  steal.
- **Push/fold** (MTT, ajouté 01/12/2026, `pushfold.py`) : limité aux tables
  2-3 joueurs, stack effectif Hero ≤ 20bb, nécessite cartes Hero et bb
  connus ; classe open-shove / vs-shove / open-fold ; équité calculée via
  `equity.py` (Monte Carlo, **pas encore ICM-aware**, cf. §9).
- **Resource Graph** : 178 ressources vérifiées manuellement
  (`resource_graph.xlsx`, audit du 02/09/2026), lues par `resource_graph.py`
  — jamais d'URL inventée.
- Salles de lancement, par ordre de maturité : **Winamax** (adaptateur
  durci sur 7 209 vraies mains de tournoi, 90,8%→97,2% de parsing après les
  correctifs du 01/12), **PokerStars** (écrit à partir du format documenté,
  jamais validé sur un export réel en masse), **GGPoker** (écrit à partir de
  2 vraies mains postées publiquement, jamais testé en masse).

## 5. Le pivot MTT — ce qui change, ce qui reste

| | Avant le pivot (≤13/09/2026) | Après le pivot (01/12/2026) |
|---|---|---|
| Format cible | Cash 6-max NLHE | MTT standard (freezeout/rebuy) |
| Scope lock | §2.0 Playbook : MTT explicitement hors scope ("ICM et profondeur de stack variable invalident les seuils") | §2.0 remplacé, pas réconcilié — le motif technique devient une spec à construire (équité ICM-aware), pas une exclusion |
| Corpus réel | Aucun (seulement synthétique) | 6 545+ vraies mains tournoi d'Olivier |
| ICP | Grinder sérieux / récréatif avancé cash | Grinder MTT régulier → joueur de tournois du dimanche/séries → récréatif occasionnel → pro MTT → coach (hors scope) |
| Détecteurs | Core 8 (cash) | Core 8 inchangés + pilote push/fold (MTT) |
| Pricing / North Star / canaux / nom de marque | — | **Inchangés** (§3) |

Ce qui ne change **pas** avec le pivot : la structure du check-up en 10
écrans, la règle des 2 ressources max, le refus du score composite affiché,
la séparation déterministe/LLM, le bootstrap, le pricing testé en séquence,
le canal ClubPoker (reciblé sur son contenu, pas changé de plateforme).

## 5bis. Deuxième renversement (01/12/2026, même jour) : bounty/Mystery KO prioritaire, pas différé

En cherchant un fichier réel pour calibrer l'ICM (§8), l'examen du vrai
historique de tournois d'Olivier sur le site Winamax ("Historique des
tournois", puis le détail public d'un tournoi, ex. `CYGNUS #1053273787`) a
montré que son volume réel de mars 2026 est **presque entièrement en
formats bounty à prime mystère** : CYGNUS (= "Space KO" — à l'élimination,
le token adverse est converti en un prix aléatoire, partagé moitié/moitié
entre l'éliminateur et son propre token), KO Battles, Thunder Mystery,
Mystery KO. Un seul tournoi de la période ("AFTER FOOT") n'a pas ce
nom/format a priori.

Ce constat contredit directement la décision du §6 ci-dessus ("MTT standard
sans bounty prioritaire, Mystery KO différé") : si quasiment tout le corpus
réel d'Olivier est bounty, construire d'abord l'ICM "pur" sans bounty
produirait un outil qu'on ne peut valider sur aucune de ses vraies mains.

**Olivier a tranché (01/12/2026) : on rouvre cette décision.** Le bounty
(Mystery KO/Space KO) devient la priorité pour l'ajustement ICM, à la place
du MTT standard sans bounty. Expresso et Payback restent différés (aucun
signal pour l'instant qu'il y joue significativement).

Conséquence technique directe (cf. §8, risques ouverts) : l'ajustement ICM
ne suffira pas seul. Il faut aussi modéliser le mécanisme spécifique de
prime mystère (token → prix aléatoire → partage 50/50) — **pas la variante
"bounty fixe" plus simple qu'on trouve dans la littérature ICM+KO standard**.
La distribution exacte des prix mystère n'est pas publique/connue à ce
stade (cf. §8) : ne pas l'inventer.

## 6. Hors scope explicite (avant le prochain J90, ≈28/02/2027)

Application mobile native, communauté, solveur, chatbot généraliste,
marketplace de coaching/staking, tableau de bord concurrent de
PokerTracker/Hand2Note, langues autres que FR/EN avant preuve du funnel,
partenariats complexes, publicité payante, démarchage Discord à froid,
mode "auto-diagnostic sans historique de mains", Expresso et Payback
(différés — inchangé). **Depuis le 01/12, ne sont plus hors scope** : MTT
standard sans bounty (reste utile, juste plus la priorité n°1) et
Mystery KO/Space KO (désormais prioritaire, cf. §5bis).

## 7. Roadmap (calendrier réécrit, à partir du 07/12/2026)

Remplace le calendrier daté du Playbook v28 (24/08→22/11), devenu caduc :
aucune étape commerciale réelle n'a eu lieu alors que les seuils de
recrutement/paiement étaient censés être franchis. Repart de zéro côté
utilisateurs, hérite de l'avance réelle côté moteur. Détail complet des 12
semaines (livrables, seuils go/no-go) dans `poker-os-business-plan-revue.md`
§10. Prérequis non négociable avant la semaine 3 : l'ajustement ICM de
l'équité doit être livré et validé sur le corpus réel.

## 8. Risques ouverts / prochaines étapes

- **Bloquant, en cours** : ajustement ICM/bounty de l'équité push/fold.
  - **Fait (01/12/2026)** : `icm.py` — calcul ICM standard (modèle
    Malmuth-Harville), exact par programmation dynamique pour un champ
    restant ≤15 joueurs, approximé par simulation Monte Carlo au-delà ;
    11 tests (`tests/test_icm.py`), dont plusieurs dérivés et vérifiés à la
    main (pas de chiffre recopié d'une source externe). Prend en entrée des
    stacks + une structure de gains déjà extraits — ne lit aucun fichier.
  - **En cours** : export réel demandé par Olivier sur le site Winamax
    (Compte → historique, fenêtre 1 mois max) pour mars 2026 — en attente
    de réception (traitement différé côté Winamax, pas instantané). Le
    dossier public d'un tournoi de cette période (`CYGNUS #1053273787`,
    26/02/2026) donne déjà, lui, un exemple réel de structure de gains et
    de taille de champ (3 265 inscriptions, 683 re-entries, prizepool
    13 970,63€, classement complet) — mais c'est un format bounty
    (Space KO), pas un fichier de synthèse "hand-level" ; utile pour
    valider `icm.py` sur un vrai payout réel, pas suffisant seul pour
    relier une main précise à l'état du champ à ce moment-là.
  - **Fait (01/12/2026)** : `mystery_bounty.py` — table de distribution du
    multiplicateur de prime mystère Space KO (sourcée du guide PokerFuse,
    **source secondaire, pas la doc officielle Winamax** — somme à 100%,
    espérance exactement 1x, vérifié par calcul en test, pas juste recopié) ;
    `expected_elimination_payout()` (EV cash immédiat + ajout au token
    propre) ; prime de départ estimée à 50% du buy-in total, dérivée d'UN
    exemple réel (`CYGNUS #1053273787`, 26/02/2026 : 2,00€ stake + 0,50€
    rake + 2,50€ primes = 5,00€, cohérent avec le "Buy In: 5€" listé) — à
    confirmer sur un second exemple avant de généraliser. 8 tests
    (`tests/test_mystery_bounty.py`).
  - **Découverte (01/12/2026)** : il existe RÉELLEMENT deux mécaniques
    bounty distinctes sur Winamax, confirmées chacune par sa propre
    description officielle sur sa page de tournoi :
    - **Knockout Progressif** (ex. `AFTER FOOT #1071499280`, 31/03/2026) —
      déterministe, sans aléa : "vous remportez la moitié de sa prime, le
      reste est ajouté à votre prime personnelle". Modélisé maintenant dans
      `progressive_ko.py` (4 tests). La prime de départ est affichée
      directement par Winamax (ex. 0,90€ ici) — pas besoin de l'estimer.
    - **Space KO** (ex. `CYGNUS #1053273787`) — avec tirage aléatoire.
      Reste modélisé par `mystery_bounty.py`, dont le docstring précise
      maintenant explicitement qu'il NE s'applique PAS au Knockout
      Progressif.
    Ne pas supposer qu'un tournoi bounty est l'un ou l'autre sans avoir vu
    sa description officielle — AFTER FOOT, qu'on pensait être le seul
    tournoi "sans bounty" d'Olivier (cf. §5bis), s'est révélé être un
    Knockout Progressif via l'inspection du vrai flux de mains du replayer
    Winamax (voir ci-dessous).
  - **Fait (01/12/2026), via le lien replayer Winamax qu'Olivier a
    partagé** : en reconstruisant l'URL réelle derrière le replayer JS
    (`https://poker-assets.winamax.fr/replayer/hand/{sharding}/{token}`,
    trouvée en lisant le bundle JS du client), on obtient 24 vraies mains
    consécutives de la table d'Olivier dans AFTER FOOT (niveaux 10 à 16),
    avec cartes de Hero, stacks par siège ET un champ `BOUNTY` par joueur à
    chaque main — confirmation directe que le "token" existe bien dans les
    données réelles. Format JSON interne du replayer, PAS le format texte
    `HandId:` attendu par `room_winamax.py` — utile pour comprendre la
    mécanique bounty en situation réelle, pas (encore) branché sur le
    pipeline de parsing existant.
  - **Fait (01/12/2026)** : barème de gains réel complet d'AFTER FOOT
    #1071499280 (58 places payées sur 539 entrées, collé par Olivier depuis
    la page publique du tournoi) ajouté comme fixture
    (`tests/fixtures.py`) et utilisé pour vérifier qu'`icm.py` se comporte
    raisonnablement sur une vraie structure de paiement longue et
    irrégulière (pas seulement des exemples jouets à 2-3 joueurs) — somme
    vérifiée par calcul (416,70€). **Point non élucidé, à ne pas présenter
    comme résolu** : la page affiche "Prizepool : 833,40€", exactement le
    double de cette somme — hypothèse plausible mais non vérifiée que
    l'autre moitié correspond à l'agrégat de la colonne "Bounty" sur les
    539 entrées (nous n'en avons que ~387 sur 539).
  - **Fait (01/12/2026)** : second exemple réel Space KO ajouté,
    `#120 - W SERIES - SPACE KO - 5 MAX #1081708602` (807 places payées sur
    8 173 entrées, collé par Olivier). Deux apports :
    - **Confirme sur un 2e exemple indépendant** (buy-in différent : 10€
      vs 5€ pour CYGNUS) que la prime de départ Space KO = 50% du buy-in
      total (5,00/10,00 = 50%, comme 2,50/5,00 pour CYGNUS) —
      `mystery_bounty.py` n'affirme donc plus ce ratio sur un seul cas.
    - **Infirme une hypothèse** : contrairement à AFTER FOOT, la somme des
      gains payés ici (25 449,00€, vérifié par calcul) n'est PAS la moitié
      du "Prizepool" affiché (81 402,90€) — la relation Gains/Prizepool
      observée sur AFTER FOOT ne se généralise donc pas à ce tournoi ; ne
      pas la réutiliser ailleurs sans revérifier à chaque fois.
    - **Limite de performance découverte en testant à cette échelle** :
      `icm_equity_monte_carlo` coûte O(n² × trials) (retrait d'un joueur
      d'une liste Python à chaque étape de chaque essai) — praticable pour
      n~200 mais beaucoup trop lent pour n dans les milliers (la taille
      réelle d'un champ de MTT en début de tournoi). Documenté comme
      limitation connue dans `icm.py`, **pas corrigée** — à revoir avant
      d'utiliser ce module sur un champ de plusieurs milliers de joueurs.
  - **Toujours pas résolu** : ce que devient le token d'un joueur Space KO
    qui survit jusqu'au bout sans être éliminé (le vainqueur, par exemple)
    — aucune source lue ne le dit. La dynamique multi-éliminations sur tout
    un tournoi n'est pas simulée (seule l'EV d'UNE élimination l'est, pour
    les deux mécaniques). Aucun des trois modules (`icm.py`,
    `mystery_bounty.py`, `progressive_ko.py`) n'est encore relié à une
    vraie main pour produire une décision push/fold complète — toujours en
    attente du fichier d'export Winamax au format texte (en cours, mars
    2026, cf. ci-dessus) pour le parsing en masse, même si le replayer a
    déjà donné un aperçu réel de la mécanique bounty en attendant.
  - **Pas fait non plus** : relier `icm.py` à `pushfold.py`/`equity.py` pour
    produire une vraie décision d'EV push/fold (nécessite aussi une range
    de call réaliste par profondeur de stack — chantier distinct, non
    commencé).
  - Formule de Priority Score (0,30×Impact + 0,25×Frequency +
  0,25×Confidence + 0,15×Trainability − 0,05×Effort) et seuils de confiance
  par détecteur : **hypothèses v0.1**, à recalibrer sur cohorte réelle — ne
  pas les retraiter comme validées.
- Règle D.7 (écart statistiquement ET pratiquement significatif) : pas
  encore codée — un détecteur peut devenir la priorité affichée en ayant
  assez de volume, sans confirmation que l'écart est significatif.
- Adaptateurs PokerStars et GGPoker jamais validés sur un vrai export en
  masse.
- Resource Graph à réviser pour le contenu MTT-spécifique (bulle, ICM,
  ajustements table finale) — pas encore chiffré.
- Statut juridique/société toujours à trancher (pas de société enregistrée
  à ce jour).
- Réécriture du post ClubPoker (vocabulaire ICM/bulle/FT, section Tournois)
  — prochaine étape immédiate côté recrutement.

## 9. Où vivent les choses

- **Ce dépôt** (`Poker OS - InMovement V2`, privé, GitHub `obinisti/poker-os-inmovement-v2`)
  — fil technique : code (`fixed_code/`), ce document de vision, la revue
  business du pivot (`poker-os-business-plan-revue.md`), l'archive des
  context-packs pré-pivot (`docs/context-packs/`).
- **`OUTPUTS/Poker Improvement System/`** (OneDrive, hors de ce dépôt) —
  historique complet : `Poker_GTM_90_Day_Playbook_v28.docx` (document de
  référence pré-pivot, versions `_old/v3` à `v27`), `site/` (pages publiques
  `inmovmt.com`), `clubpoker_post_draft.md` (contient un détail
  biographique identifiant — ne pas diffuser tel quel), `cohort_tracker.xlsx`,
  `resource_graph.xlsx`, `code/` (version pré-pivot du moteur, antérieure
  aux correctifs de `fixed_code/`).
- **Fil business** (conversation séparée, cf. en-tête de
  `poker-os-business-plan-revue.md`) — revue GTM, cibles clients, stratégie
  commerciale ; distinct de ce fil technique.

## 10. Comment maintenir ce document

Mettre à jour ce fichier dès qu'une décision verrouille ou remplace
explicitement quelque chose (comme le pivot du 01/12 a remplacé le scope
lock cash du 17/08) — pas seulement ajouter en fin de fichier. Si une
section devient trop longue ou trop datée, l'archiver dans
`docs/context-packs/` (à la façon des 4 packs du 13/09/2026) plutôt que de
la supprimer. Toujours sourcer les chiffres ; signaler explicitement une
hypothèse non validée (ex. "v0.1", "synthétique") plutôt que de la
présenter comme un fait.
