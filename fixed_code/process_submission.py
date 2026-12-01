"""
Workflow de traitement d'une soumission réelle (Playbook 2.15/6.4bis,
architecture 2026-09-02).

Ce script est la moitié "humaine" du pipeline : intake.php (côté serveur
OVH) a déjà reçu le formulaire et enregistré un dossier de soumission
(intake.json + fichiers de hand history). Ce script prend le relais UNE
FOIS QUE ce dossier a été récupéré en local (par FTP/SFTP -- Olivier a déjà
les identifiants, cf. le site OVH existant) :

1. Lit intake.json.
2. Si c'est un simple signal de liste d'attente (pas de vraie demande), il
   le dit et s'arrête -- pas de moteur à lancer.
3. Sinon, appelle build_report.run_real() (le même moteur Core 8 que la
   démo, mais sur les vraies mains du joueur).
4. Si le moteur ne trouve pas d'opportunité en confiance suffisante,
   imprime un brouillon de réponse honnête ("pas encore assez de données")
   plutôt que de forcer un rapport.
5. Sinon, imprime un brouillon d'e-mail de réponse avec le lien privé, et
   une checklist claire des étapes MANUELLES restantes -- ce script
   n'envoie jamais rien lui-même et ne supprime jamais les fichiers bruts
   tout seul. La relecture humaine avant tout envoi est le garde-fou
   explicitement choisi (Olivier, 2026-09-02) tant que le moteur n'a pas
   été validé sur un vrai volume de mains cash 6-max.

Ce script marque les ressources comme envoyées seulement après que
--mark-delivered a confirmé l'envoi manuel du rapport (Annexe E.14,
2026-09-17). La génération d'un brouillon ne consomme donc pas la rotation.

Usage :
    python3 process_submission.py /chemin/vers/private-uploads/<token>

Ce chemin correspond au dossier tel que créé par intake.php sur le
serveur (site/private-uploads/<token>/), une fois récupéré en local.

Après l'envoi manuel du rapport, lancer ce script avec --mark-delivered,
puis synchroniser le intake.json mis à jour sur le serveur. La purge à 90
jours est effectuée par purge_expired.py, à planifier quotidiennement sur
le serveur et sur la copie locale.
"""
import argparse
from datetime import datetime, timezone
import json
import os
import re
import sys
import zipfile

from build_report import run_real
from resource_graph import record_resources

MAX_ARCHIVE_FILES = 2_000
MAX_EXTRACTED_BYTES = 250 * 1024 * 1024
COPY_CHUNK_BYTES = 1024 * 1024


def _extract_zips(directory):
    """room_*.load_all() ne regarde que les *.txt d'un dossier -- si le
    joueur a uploadé un .zip (autorisé par checkup.html/intake.php), il
    faut l'extraire ici avant d'appeler le moteur, sinon load_all() le
    silence purement et simplement (0 fichier trouvé, pas d'erreur visible).
    Seules les hand histories texte sont extraites, avec des limites de taille
    et de nombre de fichiers pour éviter une décompression non maîtrisée."""
    extracted_total = 0
    archive_entries = 0
    zip_index = 0
    for name in sorted(os.listdir(directory)):
        if not name.lower().endswith(".zip"):
            continue
        zip_index += 1
        zpath = os.path.join(directory, name)
        with zipfile.ZipFile(zpath) as zf:
            infos = zf.infolist()
            archive_entries += len(infos)
            if archive_entries > MAX_ARCHIVE_FILES:
                raise ValueError(f"Archives : trop d'entrées (limite {MAX_ARCHIVE_FILES}).")
            members = [
                info for info in infos
                if not info.is_dir() and info.filename.lower().endswith(".txt")
            ]
            declared_size = sum(info.file_size for info in members)
            if extracted_total + declared_size > MAX_EXTRACTED_BYTES:
                raise ValueError(
                    f"Archive {name!r} : taille décompressée supérieure à la limite "
                    f"({MAX_EXTRACTED_BYTES // (1024 * 1024)} Mo)."
                )
            for member_index, info in enumerate(members, start=1):
                basename = os.path.basename(info.filename.replace("\\", "/"))
                safe_basename = re.sub(r"[^A-Za-z0-9_.-]", "_", basename) or "hands.txt"
                dest = os.path.join(directory, f"zip{zip_index}_{member_index}_{safe_basename}")
                temporary_dest = dest + ".tmp"
                written = 0
                try:
                    with zf.open(info) as src, open(temporary_dest, "xb") as out:
                        while chunk := src.read(COPY_CHUNK_BYTES):
                            written += len(chunk)
                            extracted_total += len(chunk)
                            if extracted_total > MAX_EXTRACTED_BYTES:
                                raise ValueError(
                                    f"Archive {name!r} : taille décompressée supérieure à la limite "
                                    f"({MAX_EXTRACTED_BYTES // (1024 * 1024)} Mo)."
                                )
                            out.write(chunk)
                    if written != info.file_size:
                        raise ValueError(f"Archive {name!r} : taille incohérente pour {info.filename!r}.")
                    os.replace(temporary_dest, dest)
                finally:
                    if os.path.exists(temporary_dest):
                        os.remove(temporary_dest)
        print(f"(zip {name} extrait dans {directory})")


def _mark_delivered(intake_path):
    with open(intake_path, encoding="utf-8") as f:
        intake = json.load(f)
    if intake.get("waitlist_only"):
        raise ValueError("Une inscription de liste d'attente n'a pas de rapport à dater.")
    if intake.get("delivered_at"):
        raise ValueError("Cette soumission a déjà une date d'envoi.")

    resources_to_record = intake.pop("resources_to_record", None)
    if resources_to_record:
        if not isinstance(resources_to_record, dict):
            raise ValueError("Les ressources à historiser dans intake.json sont invalides.")
        detector = resources_to_record.get("detector")
        urls = resources_to_record.get("urls")
        if not isinstance(detector, str) or not isinstance(urls, list) or not all(isinstance(url, str) for url in urls):
            raise ValueError("Les ressources à historiser dans intake.json sont invalides.")
        record_resources(intake.get("email"), detector, [{"url": url} for url in urls])

    intake["delivered_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    temporary_path = intake_path + ".tmp"
    try:
        with open(temporary_path, "x", encoding="utf-8") as f:
            json.dump(intake, f, ensure_ascii=False, indent=2)
            f.write("\n")
        os.replace(temporary_path, intake_path)
    finally:
        if os.path.exists(temporary_path):
            os.remove(temporary_path)
    print("Date d'envoi enregistrée :", intake["delivered_at"])
    print("Après l'envoi du rapport, synchroniser ce intake.json sur le serveur pour démarrer le délai de purge.")


REPLY_TEMPLATES = {
    "FR": {
        "subject": "Ton Poker Improvement Check-up est prêt",
        "body": (
            "Salut {prenom},\n\n"
            "Ton check-up est prêt : {url}\n\n"
            "Priorité identifiée : {priority_label} (confiance {confidence}, sur {evidence_n} situations).\n\n"
            "Tu y trouveras les éléments qui l'étayent, une seule action à tester et une ressource "
            "pour commencer. Si ça ne te semble pas juste, tu peux me le dire directement depuis "
            "le rapport.\n\n"
            "Rejoue, et reviens uploader de nouvelles mains quand tu auras atteint le seuil indiqué "
            "dans le rapport -- on vérifiera ensemble si ton comportement a changé.\n\n"
            "À bientôt,\nOlivier"
        ),
        "not_enough": (
            "Salut {prenom},\n\n"
            "J'ai bien reçu tes {n_hands} mains ({n_files} fichier(s)) -- merci ! Pour l'instant, "
            "aucune opportunité ne ressort avec assez de confiance pour te donner une priorité "
            "fiable (le système préfère ne rien affirmer plutôt que de se tromper sur un volume "
            "trop faible).\n\n"
            "Rejoue un peu et renvoie de nouvelles mains -- je relancerai l'analyse dès que le "
            "volume sera suffisant.\n\n"
            "À bientôt,\nOlivier"
        ),
    },
    "EN": {
        "subject": "Your Poker Improvement Check-up is ready",
        "body": (
            "Hey {prenom},\n\n"
            "Your check-up is ready: {url}\n\n"
            "Priority identified: {priority_label} (confidence {confidence}, on {evidence_n} situations).\n\n"
            "You'll find the evidence behind it, one action to try, and one resource to start with. "
            "If it doesn't feel right, you can tell me directly from the report.\n\n"
            "Keep playing, and come back to upload new hands once you hit the threshold noted in the "
            "report -- we'll check together whether your behavior actually changed.\n\n"
            "Talk soon,\nOlivier"
        ),
        "not_enough": (
            "Hey {prenom},\n\n"
            "Got your {n_hands} hands ({n_files} file(s)) -- thanks! Right now, no opportunity comes "
            "out with enough confidence for a reliable priority (the system would rather say nothing "
            "than guess on too little volume).\n\n"
            "Keep playing and send more hands whenever you can -- I'll rerun the analysis once there's "
            "enough volume.\n\n"
            "Talk soon,\nOlivier"
        ),
    },
}

DOMAIN = "https://inmovmt.com"  # à ajuster si le domaine final diffère


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("submission_dir", help="Dossier de la soumission récupéré en local (contient intake.json)")
    ap.add_argument("--mark-delivered", action="store_true",
                    help="Enregistrer l'envoi réel après avoir expédié le rapport manuellement")
    args = ap.parse_args()

    intake_path = os.path.join(args.submission_dir, "intake.json")
    if not os.path.exists(intake_path):
        print(f"intake.json introuvable dans {args.submission_dir}", file=sys.stderr)
        sys.exit(1)

    with open(intake_path, encoding="utf-8") as f:
        intake = json.load(f)

    if args.mark_delivered:
        _mark_delivered(intake_path)
        return

    token = intake["token"]
    lang = intake.get("language", "FR")
    email = intake.get("email", "?")
    prenom = intake.get("prenom", "?")

    print(f"=== Soumission {token} ===")
    print(f"Langue : {lang} | Email : {email} | Prénom : {prenom}")
    print(f"Éligibilité déclarée : {intake.get('eligibility')}")

    if intake.get("waitlist_only"):
        print("\n--> Signal de liste d'attente, pas une vraie demande de check-up.")
        print("    Pas de moteur à lancer. Réponds manuellement si tu veux, ou ignore si c'est un doublon")
        print("    du lien mailto de liste d'attente déjà présent sur le site.")
        return

    hero = intake.get("hero")
    room = intake.get("room")
    study_format = intake.get("study_format", "Peu importe")

    print(f"Room : {room} | Hero : {hero} | Format d'étude : {study_format}")
    print(f"Fichiers reçus : {intake.get('hh_files')}")
    print()

    _extract_zips(args.submission_dir)

    outcome = run_real(
        hh_dir=args.submission_dir,
        hero=hero,
        prenom=prenom,
        format_etude=study_format,
        room=room,
        language=lang,
        token=token,
        email=email,
        record_history=False,
    )

    tmpl = REPLY_TEMPLATES.get(lang, REPLY_TEMPLATES["FR"])

    if outcome is None:
        # Pas assez de données -- run_real() a déjà imprimé le détail (mains
        # analysées, erreurs de parsing). On propose directement le brouillon
        # de réponse honnête plutôt que de laisser Olivier improviser.
        body = tmpl["not_enough"].format(
            prenom=prenom,
            n_hands=intake.get("_n_hands", "?"),
            n_files=len(intake.get("hh_files", [])),
        )
        print("\n" + "=" * 70)
        print("BROUILLON DE RÉPONSE (pas assez de données -- ne pas générer de rapport) :")
        print("=" * 70)
        print(f"À : {email}")
        print(f"Objet : {tmpl['subject']}")
        print()
        print(body)
        return

    result = outcome["result"]
    priority = result["priority"]
    intake["resources_to_record"] = {
        "detector": priority["detector"],
        "urls": [resource["url"] for resource in outcome["resources"] if resource.get("url") not in (None, "", "#")],
    }
    temporary_intake_path = intake_path + ".tmp"
    try:
        with open(temporary_intake_path, "x", encoding="utf-8") as f:
            json.dump(intake, f, ensure_ascii=False, indent=2)
            f.write("\n")
        os.replace(temporary_intake_path, intake_path)
    finally:
        if os.path.exists(temporary_intake_path):
            os.remove(temporary_intake_path)

    url = f"{DOMAIN}/reports/{token}.html" if lang != "FR" else f"{DOMAIN}/reports/{token}.html"

    body = tmpl["body"].format(
        prenom=prenom,
        url=url,
        priority_label=priority["label"],
        confidence=priority["confidence"],
        evidence_n=priority["evidence_n"],
    )

    print("\n" + "=" * 70)
    print("CHECKLIST AVANT D'ENVOYER QUOI QUE CE SOIT :")
    print("=" * 70)
    print(f"1. Ouvrir {outcome['out']} et relire la priorité + les preuves -- est-ce que ça semble juste ?")
    print(f"2. Si oui : uploader ce fichier par FTP vers site/reports/{token}.html sur le serveur.")
    print(f"3. Envoyer le brouillon ci-dessous (ou l'adapter).")
    print(f"4. Après l'envoi effectif, dater la livraison :")
    print(f"   python3 process_submission.py {args.submission_dir} --mark-delivered")
    print(f"   Puis renvoyer intake.json sur le serveur par FTP/SFTP.")
    print("5. Configurer la purge quotidienne des copies serveur et locale avec purge_expired.py.")
    print("   Vérifier d'abord la simulation sans --apply ; la suppression couvre le dossier, le rapport")
    print("   et l'historique de ressources associé, sous 90 jours après envoi (ou demande non envoyée).")
    print()
    print("=" * 70)
    print("BROUILLON DE RÉPONSE :")
    print("=" * 70)
    print(f"À : {email}")
    print(f"Objet : {tmpl['subject']}")
    print()
    print(body)


if __name__ == "__main__":
    main()
