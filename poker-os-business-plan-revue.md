
# Poker OS / InMovement — Revue Business (fil dédié)

*Créé le 01/12/2026, suite à la décision d'Olivier de séparer le travail en deux fils : technique (Claude Code, sur son Mac) et business (ce fil). Synthétise la revue du business plan, des cibles clients, et de la stratégie marketing/commerciale existants — distinct du doc de suivi technique (`claude/poker-os-synthese-et-suivi.md`).*

**⚠️ Note du fil technique (01/12/2026, même jour) :** le §6 ci-dessous ("MTT standard en premier", Mystery KO différé) a été **rouvert et inversé** côté technique, suite à l'examen du vrai historique Winamax d'Olivier (presque tout son volume réel de mars 2026 est en formats bounty/Mystery KO — CYGNUS/Space KO, KO Battles, Thunder Mystery — pas en MTT standard sans bounty). Détail et raisonnement complet dans `VISION.md` §5bis de ce même dépôt. Ce fil business devra reconcilier ses propres sections dépendantes (ICP §7, éventuellement le calendrier §10) avec ce changement.

## 1. Constat n°1 — le plan GTM n'a jamais été exécuté dans la réalité

Le `Poker_GTM_90_Day_Playbook_v28.docx` est un document très rigoureux (506 paragraphes, 44 tableaux, un journal de décisions daté sur plusieurs mois) : thèse de positionnement, ICP détaillé, calendrier de 12 semaines avec seuils go/no-go datés (24/08 → J90 ≈ 22/11), budget, grille de décision Accelerate/Iterate/Pivot/Stop.

Mais selon la note de transmission du 27/11/2026 (`261127_TRANSMISSION_POKER_OS...md`) : **zéro utilisateur réel, zéro corpus cash réel obtenu, zéro check-up pilote envoyé, zéro signal de paiement**, à cette date. Le calendrier daté prévoyait pourtant 15 "design partners" cumulés dès la semaine 2 (fin août) et une décision J90 vers le 22/11 — **cette date est déjà dépassée de 9 jours à ce jour (01/12)**, sans qu'aucune des étapes réelles (recrutement, check-ups, paiement) n'ait eu lieu. Seul le code et les décisions de conception ont avancé.

Une note de cadrage du 5/11 (`Poker_OS_Synthese_et_Plan_Action.docx`, mentionnée par Olivier comme "perdue" et non retrouvée dans les fichiers disponibles) semble avoir déjà acté ce constat et proposé de repartir sur un calendrier relatif (semaine 1 = quand le corpus réel arrive), plutôt que sur les dates fixes du Playbook v28 — implicitement, le calendrier daté du Playbook est caduc.

## 2. Constat n°2 — tension entre le scope verrouillé (cash) et les données réelles disponibles (tournoi)

Le Playbook verrouillait explicitement le scope V1 (§2.0) : "NLHE 6-max cash game online uniquement", MTT explicitement hors scope, avec une décision motivée datée du 17/08 ("l'ICM et la profondeur de stack variable invalident les seuils calibrés pour un stack stable").

Or le seul corpus réel dont dispose Olivier — `history.zip`, ses propres mains Winamax — est à 100% du tournoi/SNG (Expresso, Mystery KO, Payback, etc.). Le travail technique a déjà buté concrètement sur la raison même invoquée en août : l'équité calculée n'a de sens que si elle est ajustée ICM/bounty.

## 3. Ce qui avance réellement (jalon du 27/11 : "démontrer que le moteur comprend les mains réelles")

- Bugs P0 corrigés et validés sur les 6 545+ vraies mains d'Olivier.
- Couverture de parsing portée à 97,2%.
- Premier détecteur spécifiquement tournoi (push/fold) construit et calibré sur ces vraies mains.
- Rendu à deux registres de langage (amateur/confirmé) implémenté.

Jalon factuel réel, mais sur une population et un format que le business plan d'origine n'adressait pas — d'où la décision ci-dessous.

## 4. Décision arbitrée (01/12/2026) : pivot vers le MTT/tournoi

Olivier a tranché, sur la base de la comparaison de taille de marché ci-dessous (§5) : **le business plan est réécrit autour du tournoi (MTT)**, et non plus du cash 6-max. Les trois options posées (A. pivot complet / B. cash reste la cible, MTT en parenthèse / C. double cible) sont résolues en faveur de **A**.

Conséquence directe sur le Playbook existant : le scope lock du 17/08 (§2.0, Annexe F) est **explicitement remplacé**, pas réconcilié silencieusement. Le motif technique invoqué alors (ICM/stack depth) reste valide en soi — mais devient une **spécification à construire** (équité ICM-aware) plutôt qu'une raison d'exclure le format.

## 5. Comparaison de taille de marché MTT vs cash — ce qui a tranché la décision

Recherche menée le 01/12/2026 pour répondre à la question d'Olivier : *"comparer les tailles de marché potentielles... pour trancher d'un point de vue business"*.

**Marché mondial : le chiffre d'affaires penche cash, la participation penche tournoi.**
Plusieurs agrégateurs du secteur (Grand View Research via deucescracked.com, worldmetrics.org, citant un rapport Bloomberg 2023) convergent vers un partage **cash ≈ 70% du CA online poker, tournois ≈ 30%** — mais c'est une mesure du rake prélevé, pas du nombre de joueurs touchés. Côté participation : la participation aux MTT en ligne a crû de +18% en un an pour atteindre **500 millions d'inscriptions en 2023** (gitnux.org), et les cash games NLHE 6-max ne représentent que 55% du trafic (unité différente — trafic simultané, pas inscriptions — donc pas directement comparable terme à terme, mais révélateur). Sur les gros réseaux, l'écart de volume est net : GGPoker enregistre ~649 000 inscriptions MTT/jour contre ~9 700 sièges cash en moyenne (vip-grinders.com, juillet 2026) ; Winamax, la salle d'Olivier, est 2ᵉ réseau par inscriptions MTT avec ~310 000/jour.

**Marché français (celui d'Olivier, de sa communauté ClubPoker, et de son propre corpus) : le tournoi domine très largement, et le cash recule.** C'est le chiffre le plus décisif : au S1 2025, selon le rapport semestriel de l'ANJ, le cash game est en net recul (PBJ en baisse de -15%, 47 M€), alors que les formats MTT et Sit&Go se maintiennent à 199 M€ — soit **plus de 4 fois le poids du cash**, cash en érosion, tournoi stable. Même tendance en Espagne (DGOJ 2026, via track360.io) : tournois = 71,19% du PBJ poker, cash = 28,81%. Les deux seuls marchés régulés européens avec données publiques penchent fortement tournoi — à l'inverse de la moyenne mondiale, tirée vers le cash par des marchés moins régulés (notamment US).

**Le comparable cité dans le Playbook (GTO Wizard) investit lourdement sur le MTT/ICM.** GTO Wizard structure son offre en deux familles de plans, Cash et Tournament (pokernews.com, mars 2026), et a ajouté : plus de 50 000 nouvelles solutions ICM de table finale (pokernews.com, 2025), puis le calcul ICM préflop avec import direct des hand histories (pokernews.com, sept. 2026). Ce n'est pas un à-côté : c'est l'axe d'investissement produit le plus récent du leader du secteur.

**Limite honnête à garder en tête :** ces chiffres mesurent le chiffre d'affaires des opérateurs (le rake) ou la participation brute — pas directement "combien de joueurs sérieux paieraient pour un outil d'étude". Un marché plus gros ne garantit pas une conversion plus facile. Mais sur les trois angles mobilisables (marché mondial en participation, marché français en CA, stratégie produit du comparable de référence), aucun ne pousse vers le cash ; tous poussent vers le tournoi — ce qui a suffi à trancher.

## 6. Sous-décision tranchée (01/12/2026) : MTT standard en premier

Le corpus réel d'Olivier mélange plusieurs formats MTT très différents du point de vue du calcul ICM : MTT standard (freezeout/rebuy), Mystery KO (bounty — ICM+bounty, modèle différent), Expresso (SNG hyper-turbo 3-max à jackpot — ICM à stack ultra-court), Payback (format maison Winamax avec assurance partielle). Le Playbook pose une règle anti-dispersion (§10.2) : *"un seul format de jeu prioritaire tant que le parser n'est pas stable"* — règle qui s'applique maintenant à l'intérieur même du MTT.

**Olivier a validé la recommandation : MTT standard (freezeout/rebuy, sans bounty) en premier.** Mystery KO (ICM+bounty) et Expresso (ICM hyper-court) sont explicitement différés — pas abandonnés, mais hors du scope de lancement. C'est désormais verrouillé, au même titre que le §2.0 du Playbook d'origine l'était pour le cash : tout upload Mystery KO/Expresso/Payback/cash reste hors scope de calibration tant que ce n'est pas revu explicitement.

## 7. ICP réécrit (MTT standard, joueur francophone)

Les segments du Playbook (§1.3) étaient pensés pour le cash 6-max. Reformulés pour le MTT, par analogie de rôle (pas de données nouvelles sur les comportements MTT eux-mêmes — à valider sur le terrain) :

- **Segment de lancement — "Grinder MTT régulier multi-table" (équivalent du "grinder sérieux" cash).** Joue plusieurs MTT par semaine, multi-table (souvent 4 à 8+ tables), suit son ROI/ITM, a déjà un vocabulaire ICM de base (bulle, ITM, FT). C'est le public le plus probable pour payer vite : il a déjà la douleur ("je sais que je joue mal ma bulle mais je ne sais pas quantifier combien ça me coûte") et le niveau pour comprendre une explication ICM-aware sans qu'elle soit vulgarisée à l'excès.
- **Cœur de cible payant — "Joueur de tournois du dimanche / séries" (équivalent du "récréatif avancé" cash).** Joue les gros rendez-vous (Winamax Series, Sunday majors), format et enjeu occasionnels mais significatifs (un buy-in plus élevé, une irrégularité de jeu qui le pénalise sur les spots à enjeu — bulle, table finale). Profil probablement plus nombreux que le grinder régulier (cohérent avec la participation MTT massive vs le trafic cash constaté au §5), et c'est historiquement le public que le rendu "amateur" (déjà construit) visait.
- **Haut de funnel — "Joueur récréatif occasionnel de tournois".** Joue des MTT à petit buy-in ou des freerolls, peu de vocabulaire technique. Le rendu à deux registres (amateur/confirmé), déjà construit, est pertinent pour ce segment mais ce n'est pas lui qui paiera en premier.
- **Design partner tardif — "Pro MTT / grinder volume".** Multi-table à 8-12+ tables, déjà équipé (souvent déjà abonné GTO Wizard côté tournoi). Utile pour valider la rigueur du moteur avant un éventuel segment B2B, mais hors cible de lancement — inchangé par rapport au Playbook d'origine sur ce point.
- **Hors scope MVP — coach/stable.** Inchangé, toujours hors scope comme dans le Playbook d'origine.

**Ce qui ne change pas par rapport au Playbook :** le principe même de la segmentation (lancement sur un public intermédiaire qui a à la fois la douleur et le niveau, cœur de cible payant plus large, pro en dernier) — seule la description comportementale de chaque case change de format.

## 8. Pricing — pas de changement de structure, le TAM sous-jacent est simplement réévalué à la hausse

Les comparables cités au Playbook (§8.5 — GTO Wizard, Run It Once, Upswing) restent valides tels quels : les trois couvrent le tournoi/MTT aussi bien que le cash (GTO Wizard a même ses plans Tournament distincts, voir §5). La grille de prix GTO Wizard pour ses plans Tournament (Starter ~39-49€/mois, Premium ~79-99€/mois, Ultra ~229-359€/mois selon les offres early-bird) est dans le même ordre de grandeur que ses plans Cash — rien n'indique que le MTT justifierait un prix structurellement différent.

**Donc : le test séquentiel 19€/29€/39€/mois et la cible de 3 000 à 5 000 abonnés payants à 25-30€ d'ARPU (≈0,9-1,5 M€ ARR) restent le calibrage de référence**, sans changement mécanique. Ce qui change, c'est la confiance dans l'atteignabilité de ce chiffre : le §5 montre un bassin de joueurs MTT nettement plus large que le bassin cash sur le marché français — ce qui soutient (sans le garantir) qu'atteindre 3-5k payeurs est plus plausible en MTT qu'en cash pur, sans changer la cible elle-même.

**Point à surveiller, pas encore tranché :** GTO Wizard sépare ses plans Cash et Tournament plutôt que de les fusionner — signal que le marché lui-même traite les deux publics comme suffisamment différents pour justifier une offre distincte. Olivier n'a qu'un seul produit (pas de double offre prévue), donc rien à changer dans l'immédiat, mais si un jour il envisage d'élargir au cash en parallèle, s'attendre à devoir le traiter comme une offre réellement différente, pas une variante mineure.

## 9. Canaux — ClubPoker reste pertinent, à re-cibler sur le contenu, pas sur la plateforme

Le canal de recrutement prévu (ClubPoker, communauté francophone) n'a pas besoin de changer de plateforme : ClubPoker couvre à la fois cash et tournoi, et la communauté MTT/Winamax y est déjà présente (section forum "Tournois", "Winamax Series", etc. — cohérent avec le fait que Winamax lui-même organise des séries MTT massives, en hausse : 137 événements aux Winamax Islands 2026 contre 55 en 2023, selon gamblinginsider.com).

Ce qui change, c'est le **contenu du post de recrutement déjà rédigé** (`clubpoker_post_draft.md`) : il doit être adapté pour parler ICM/bulle/table finale plutôt que ranges cash 6-max, et le choix du sous-forum (section Tournois plutôt que Cash Game) sur ClubPoker. Point de vigilance repris du §2 technique : l'honnêteté du post ("moteur basé sur des règles, pas de l'IA, jamais testé sur du cash 6-max réel") doit être mise à jour — c'est maintenant testé sur du tournoi réel, pas du cash, et ça devrait être dit comme un atout (la donnée est réelle, pas synthétique) plutôt que caché.

**Non traité ici, à faire dans une prochaine passe si Olivier le demande :** réécriture complète du draft ClubPoker, et vérification d'un sous-forum/flair Reddit plus pertinent pour le tournoi que r/poker générique.

## 10. Calendrier d'exécution réécrit (scope MTT standard) — remplace le calendrier daté du Playbook (§9.3)

Le calendrier original (24/08 → J90 ≈ 22/11) est caduc (§1) : aucune étape réelle n'a eu lieu alors que les seuils de recrutement et de paiement étaient censés être déjà franchis. Ce calendrier repart de zéro sur la partie commerciale (message, recrutement, service manuel), mais hérite de l'avance réelle côté moteur (§3) — d'où un calendrier qui n'est pas une simple translation dans le temps de l'original : certaines briques "produit" sont déjà partiellement faites, la partie "utilisateurs" repart intégralement de zéro.

**Prérequis non négociable avant la semaine 3 (premiers check-ups) :** l'ajustement ICM de l'équité, actuellement manquant (§2, §3), doit être livré et validé sur le corpus réel côté fil technique. Envoyer un check-up push/fold dont l'équité n'est pas ICM-aware répéterait exactement l'angle mort identifié en août — ça ne doit pas se reproduire avec de vrais joueurs en face. Si ce n'est pas prêt à temps, la semaine 3 glisse ; mieux vaut glisser que d'envoyer un calcul faux à un design partner.

La structure générique (gates Message→Service→Automatisation→Beta→Pricing→Scale, §9.1 du Playbook) et la cadence solo 8-12h/semaine (§10) restent inchangées — seul le contenu de chaque semaine est réaligné sur le MTT standard. Dates à partir du lundi 07/12/2026 (laissant la semaine du 01-06/12 pour la réécriture du post ClubPoker et le démarrage de l'ajustement ICM côté technique) :

[TABLE]
Sem. | Dates | Focus | Livrable (scope MTT standard) | Seuil / résultat
1 | 07-13/12 | Message | Post ClubPoker réécrit (vocabulaire ICM/bulle/FT, section Tournois) publié ; site revu pour le vocabulaire tournoi | Post publié + ajustement ICM livré et validé côté technique (prérequis bloquant, voir ci-dessus)
2 | 14-20/12 | Recrutement | Contribution fils ClubPoker section Tournois (règle 4.2, pas de promo directe avant contribution) ; outreach ciblé vers joueurs MTT déjà actifs sur ces fils | 15 design partners cumulés (seuil inchangé du Playbook)
3-4 | 21/12-03/01 | Service manuel | 5-8 check-ups MTT standard uniquement (exclure Mystery KO/Expresso/Payback/cash, §6) ; grille d'analyse v1 adaptée tournoi (bulle/ITM/FT) | ≥60% jugent la priorité crédible, puis 10-15 check-ups cumulés et ≥8 cycles démarrés — **période à chevaucher les fêtes : à ajuster avec Olivier si le rythme doit lever le pied**
5 | 04-10/01 | Standardiser | Template de rapport et taxonomie adaptés au vocabulaire tournoi ; upload fiable | Délai <48h (inchangé)
6 | 11-17/01 | Automatiser | Parsing + métriques + génération assistée pour MTT standard (le push/fold ICM-aware est déjà en avance ici si le prérequis de la semaine 1 est tenu) | Temps <60min/rapport
7 | 18-24/01 | Closed beta | Self-serve limité, 50 joueurs MTT invités (FR/EN) | 25 uploads réussis
8 | 25-31/01 | Retention | Rappels, second upload, vérification | 8 cycles vérifiés cumulés
9 | 01-07/02 | Monétiser | Offre unique, premier test 19/29/39€ (§8) | 5 paiements ou objections claires
10 | 08-14/02 | Optimiser | Amélioration aha, paywall, séquence | 10 payants cumulés visés
11 | 15-21/02 | Referral | Carte partageable, invitation partenaire | 10% des actifs invitent
12 | 22-28/02 | Décider | Cohorte, métriques, entretiens, revue | Stop / Iterate / Accelerate (nouveau J90 ≈ 28/02/2027)
[/TABLE]

**Ce qui ne doit toujours pas être construit avant ce nouveau J90** (reprise du §9.2 du Playbook, inchangé, avec l'ajout explicite du MTT hors-scope) : application mobile native, communauté, solver, chatbot généraliste, marketplace de coaching/staking, tableau de bord concurrent de PokerTracker/Hand2Note, langues autres que FR/EN avant preuve du funnel, partenariats complexes — **et désormais aussi : Mystery KO, Expresso, Payback et cash game, différés par la décision du §6.**

## 11. Ce qui reste à faire

- Réécrire concrètement le post ClubPoker (§9) — prochaine étape immédiate si Olivier veut avancer sur ce fil cette semaine.
- Sur le fil technique (hors scope de ce document, mais prérequis bloquant du calendrier ci-dessus, §10) : livrer l'ajustement ICM de l'équité avant d'envoyer le moindre check-up à un vrai design partner.
- Revoir le budget et le dimensionnement du Resource Graph (178 ressources, calibrées cash) pour le contenu MTT-spécifique (bulle, ICM, ajustements table finale) — non chiffré ici, à faire si Olivier le demande.
- Reconfirmer avec Olivier si la période fêtes (semaines 3-4 du nouveau calendrier) doit être allégée ou décalée.
