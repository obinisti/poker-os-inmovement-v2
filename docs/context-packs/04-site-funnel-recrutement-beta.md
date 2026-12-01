# [CONFIDENTIEL] InMovement — Site, funnel & recrutement bêta

## Pitch
Un site public honnête sur ses limites (bêta manuelle, 3 salles, pas d'outil temps réel) qui fait tourner un vrai pipeline d'intake vers un moteur de détection, adossé à un recrutement organique ciblé (ClubPoker, r/poker) sans publicité ni Discord froid.

## Objectif & état actuel
Objectif : convertir des joueurs en soumissions de check-up réelles, sans survendre l'automatisation ni le stade du produit. État au 2026-09-13 : le site (`inmovmt.com`, EN + FR) et le pipeline d'intake (`intake.php` → `process_submission.py`) sont en ligne et fonctionnels depuis le 2026-09-02, testés bout-en-bout avec un export synthétique. Le recrutement suit un calendrier en 4 semaines (24 août–20 sept.) : S1 QA site + contribution ClubPoker + post ; S2 post EN sur r/poker + outreach ciblé, cible cumulée 15 partenaires design ; S3–S4 service manuel, 5–8 check-ups en S3, 10–15 cumulés en S4. Aucun chiffre réel de recrutement n'est encore disponible (tracker vide à ce jour).

## Décisions & arbitrages déjà tranchés (à ne pas rejouer)
- **Correction de langage (2026-09-02)** : le site et le post ClubPoker disaient "service manuel" alors que l'analyse est en fait automatisée — reformulé en "analyse automatisée, mais chaque rapport est relu et approuvé personnellement avant envoi". Ne pas revenir à l'ancienne formulation.
- **Aucune mention de prix (19/29/39€) sur le site public** — vérifié par recherche de texte sur `index.html`, `vision.html`, `checkup.html` (zéro occurrence). Le pricing reste interne/test de cohorte uniquement.
- **`vision.html` distingue explicitement ce qui est réel de ce qui ne l'est pas encore** : bandeau "✅ UPDATE (2026-09-02) — le flux d'intake ci-dessous est maintenant réel", par opposition au traitement zéro-humain totalement instantané qui reste un mockup.
- **`legal.html` fixe le statut** : bêta gratuite, non commerciale (pas de paiement demandé), opérateur unique, pas de société enregistrée, hébergement OVH SAS, "le fichier d'historique brut est supprimé peu après l'analyse".
- **Le mot "IA" est délibérément évité** dans le post de recrutement ClubPoker (note interne du brouillon), avec un bloc Q&A préparé en cas de question technique sur le forum.
- **Discord exclu du calendrier de recrutement** — canal relationnel/sur invitation uniquement, jamais de démarchage à froid.
- **Règle "contribuer avant de promouvoir"** appliquée à la présence ClubPoker (§6.1) — cible 20–30 partenaires design sur les 4 premières semaines.
- **`.htaccess` protège `private-uploads/`** (deny-all, pas d'exécution de script, pas de listing de dossier) — choix de sécurité déjà en place.

## À écarter
- Réintroduire le mot "IA" dans la communication publique sans y avoir réfléchi (choix délibéré, pas un oubli).
- Publicité payante comme canal de recrutement au lancement.
- Démarchage à froid sur Discord.
- Afficher un prix sur le site public avant la fin des tests de pricing.

## Livrables existants
- Pages site : `index.html` / `fr/index.html` (landing), `vision.html` / `fr/vision.html` (roadmap public), `checkup.html` / `fr/checkup.html` (formulaire d'intake réel), `checkup-thanks.html` / `fr/checkup-thanks.html`, `demo-report.html` (rapport démo sur 420 mains synthétiques, clairement bannerisé fictif), `report_template.html`, `legal.html` / `fr/legal.html`, `intake.php`, `.htaccess`.
- `clubpoker_post_draft.md` — brouillon complet (titre, corps, notes internes, bloc Q&A préparé).
- Premier envoi réel testé de bout en bout le 2026-09-02 : `synthetic_hh_export.zip` (30 fichiers Winamax, 9 000 mains, 348 Ko — **synthétique**) soumis via `checkup.html`, notification email reçue sur `hello@inmovmt.com`, rapport publié à `site/reports/de695d54be34e9755864.html`.
- Contenu "Sample output" de la landing page (ex. "71% de sur-fold sur 96 spots comparables, Confiance Directional") — à traiter comme copie illustrative documentée, pas comme une métrique utilisateur réelle.

## Prochaines étapes & questions ouvertes
- Lancer réellement le recrutement S2–S4 (post r/poker, outreach) — statut au 2026-09-13 non confirmé dans les sources lues.
- Remplir `cohort_tracker.xlsx` avec de vraies données au fur et à mesure des recrutements (actuellement gabarit vide).
- Décider si/quand introduire une mention de prix sur le site, une fois le test de pricing lancé (voir pack Stratégie GTM).

## Contexte utile
- **Personnes** : Olivier (opérateur unique, contact `hello@inmovmt.com`).
- **Outils** : OVH SAS (hébergement, cluster129), PHP (`intake.php`), ClubPoker (forum communautaire), r/poker (Reddit).
- **Sources** : fichiers `site/*.html`, `site/fr/*`, `clubpoker_post_draft.md`, `Poker_GTM_90_Day_Playbook_v27.docx` §9.3 et journal Annexe F.
- **Chiffres clés (sourcés)** : calendrier S1–S4 avec cibles 15 partenaires design cumulés (S2), 5–8 check-ups (S3), 10–15 cumulés (S4) ; 20–30 partenaires design visés sur 4 semaines via ClubPoker ; test réel du 2026-09-02 sur 9 000 mains synthétiques.
- **Attention confidentialité** : le brouillon ClubPoker et le journal contiennent un détail biographique identifiant réel — Olivier indique avoir animé "le premier podcast poker français, diffusé sur TF1 2006–2008" et se décrit comme "un petit joueur/perdant sur la durée si on est honnête". Ne pas diffuser ce pack tel quel en externe sans retirer ce passage si besoin.

## Comment bosser avec moi
Direct, sans flatterie ni remplissage. Jamais de chiffre inventé — le contenu "Sample output" de la landing page doit toujours être présenté comme illustratif, pas comme une donnée réelle. Signale les vrais risques (aucune donnée de recrutement réelle à ce jour) et challenge mes hypothèses faibles. Approfondis sur les décisions à enjeu (statut légal, prix public). Valide par lots. Livrables propres.
