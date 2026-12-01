"""Purge expired submission records, reports, and resource-rotation history.

Run once per day on each copy of the data (server and operator workstation):
    python3 purge_expired.py <private-uploads> --reports-dir <reports> \
        --history-file <resource_history.json> --apply

Without --apply, the command reports the records that would be removed.
"""
import argparse
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import re
import shutil
import tempfile

RETENTION_DAYS = 90
TOKEN_RE = re.compile(r"[a-f0-9]{20}\Z")


def _parse_datetime(value, field, directory):
    if not isinstance(value, str) or not value:
        raise ValueError(f"{directory}: champ {field!r} absent ou invalide.")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError(f"{directory}: date {field!r} invalide.") from exc
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def _write_json_atomic(path, data):
    path = Path(path)
    fd, temporary_path = tempfile.mkstemp(prefix=path.name + ".", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2, sort_keys=True)
            f.write("\n")
        os.replace(temporary_path, path)
    finally:
        if os.path.exists(temporary_path):
            os.remove(temporary_path)


def purge_expired(submission_root, reports_dir, history_file, days=RETENTION_DAYS,
                  now=None, apply=False):
    root = Path(submission_root).resolve(strict=True)
    reports = Path(reports_dir).resolve(strict=True)
    history_path = Path(history_file)
    if not root.is_dir() or not reports.is_dir():
        raise ValueError("Les chemins des soumissions et des rapports doivent être des dossiers.")
    if days <= 0:
        raise ValueError("Le délai de conservation doit être positif.")

    now = now or datetime.now(timezone.utc)
    if now.tzinfo is None:
        now = now.replace(tzinfo=timezone.utc)
    cutoff = now.astimezone(timezone.utc) - timedelta(days=days)
    expired = []
    expired_emails = set()
    active_emails = set()
    unreadable_records = False

    for directory in sorted(root.iterdir()):
        if not directory.is_dir() or directory.is_symlink():
            continue
        intake_path = directory / "intake.json"
        if not intake_path.is_file():
            print(f"Conservé (intake.json absent) : {directory.name}")
            unreadable_records = True
            continue
        try:
            with intake_path.open(encoding="utf-8") as f:
                intake = json.load(f)
            token = intake.get("token")
            if not isinstance(token, str) or not TOKEN_RE.fullmatch(token) or token != directory.name:
                raise ValueError("token absent, invalide ou différent du nom du dossier")
            submitted_at = _parse_datetime(intake.get("submitted_at"), "submitted_at", directory.name)
            reference_at = _parse_datetime(
                intake.get("delivered_at") or intake.get("submitted_at"),
                "delivered_at/submitted_at",
                directory.name,
            )
        except (OSError, json.JSONDecodeError, ValueError) as exc:
            print(f"Conservé (métadonnées à vérifier) : {directory.name} — {exc}")
            unreadable_records = True
            continue

        email = intake.get("email")
        if reference_at <= cutoff:
            expired.append((directory, token, email))
            if isinstance(email, str) and email.strip():
                expired_emails.add(email.strip().lower())
        elif isinstance(email, str) and email.strip():
            active_emails.add(email.strip().lower())

    history = None
    if history_path.exists():
        with history_path.open(encoding="utf-8") as f:
            history = json.load(f)
        if not isinstance(history, dict):
            raise ValueError(f"Historique de ressources invalide : {history_path}")

    if apply:
        for directory, token, _email in expired:
            report_path = reports / f"{token}.html"
            if report_path.is_dir() and not report_path.is_symlink():
                raise ValueError(f"Refus de supprimer un dossier inattendu à la place d'un rapport : {report_path}")
            if report_path.is_symlink() or report_path.is_file():
                report_path.unlink()
            if directory.resolve().parent != root:
                raise ValueError(f"Refus de supprimer un dossier hors racine : {directory}")
            shutil.rmtree(directory)
            print(f"Supprimé : soumission {token} et rapport associé")
    else:
        for _directory, token, _email in expired:
            print(f"À supprimer : soumission {token} et rapport associé")

    if history is not None:
        if unreadable_records:
            print("Historique de ressources conservé : au moins un dossier ne permet pas de vérifier sa date d'expiration.")
        else:
            expired_emails.difference_update(active_emails)
            expired_emails = [
                email for email in history
                if email.strip().lower() in expired_emails
            ]
            if expired_emails:
                if apply:
                    for email in expired_emails:
                        del history[email]
                    _write_json_atomic(history_path, history)
                    print(f"Supprimé de l'historique de ressources : {len(expired_emails)} adresse(s)")
                else:
                    print(f"À supprimer de l'historique de ressources : {len(expired_emails)} adresse(s)")

    return len(expired)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("submission_root", help="Dossier contenant un sous-dossier par token")
    parser.add_argument("--reports-dir", required=True, help="Dossier des rapports HTML publiés")
    parser.add_argument("--history-file", required=True, help="Chemin de resource_history.json")
    parser.add_argument("--days", type=int, default=RETENTION_DAYS)
    parser.add_argument("--apply", action="store_true", help="Effectuer les suppressions (sinon, simulation)")
    args = parser.parse_args()
    count = purge_expired(
        args.submission_root,
        args.reports_dir,
        args.history_file,
        days=args.days,
        apply=args.apply,
    )
    print(f"{count} soumission(s) expirée(s)" + (" supprimée(s)." if args.apply else " à purger (simulation)."))


if __name__ == "__main__":
    main()
