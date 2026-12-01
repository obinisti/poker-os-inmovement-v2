from datetime import datetime, timedelta, timezone
import json
import os
import re
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import build_report
import detect
import process_submission
import purge_expired
import resource_graph


class ConfidenceTests(unittest.TestCase):
    def test_missing_session_boundaries_do_not_inflate_confidence(self):
        self.assertIsNone(detect._session_count([{"session": None}, {"session": None}]))
        self.assertEqual(detect.confidence_bb_vs_btn(500, None), "Medium")
        self.assertEqual(detect.confidence_turn_barrel(500, None), "Medium")
        self.assertEqual(detect.confidence_steal_defend(500, None), "Medium")
        self.assertEqual(detect.confidence_flop_cbet_freq(500), "Medium")


class ReportSafetyTests(unittest.TestCase):
    def test_steal_detector_variants_use_shared_resource_graph_entries(self):
        shared_resource = {
            "detector": "D.4.8",
            "provider": "PokerCoaching",
            "language": "FR",
            "type": "Vidéo",
            "cost": "Gratuit",
            "status": "Disponible",
            "url": "https://example.test/steal",
            "title": "Steal et défense",
        }
        with patch.object(resource_graph, "all_rows", return_value=[shared_resource]):
            for detector_code in ("D.4.8A", "D.4.8B"):
                with self.subTest(detector_code=detector_code):
                    picked = resource_graph.pick_resources(detector_code, n=1)
                    self.assertEqual(len(picked), 1)
                    self.assertEqual(picked[0]["url"], shared_resource["url"])
                    self.assertFalse(resource_graph.has_gap(detector_code))

    def test_report_recommends_one_action_and_one_resource(self):
        priority = {
            "detector": "D.4.1",
            "label": "BB vs BTN — défense préflop",
            "evidence_n": 320,
            "distribution": {"fold": 50, "call": 40, "3bet": 10},
            "confidence": "High",
            "impact": "High",
            "frequency": "High",
            "trainability": "High",
            "effort": "Medium",
            "score": 90,
        }
        selected_resource = {
            "provider": "PokerCoaching",
            "language": "FR",
            "type": "Vidéo",
            "cost": "Gratuit",
            "url": "https://example.test/resource",
            "title": "Défendre sa big blind",
            "repeat": False,
        }
        with patch.object(build_report, "pick_resources", return_value=[selected_resource]) as picker:
            values, resources = build_report.build({
                "priority": priority,
                "total_hands": 1000,
                "n_files": 2,
                "parse_errors": 0,
                "not_now": [],
            }, prenom="Test")

        picker.assert_called_once_with(
            "D.4.1", preferred_format="Peu importe", language="FR", n=1, email=None, record=False,
        )
        self.assertEqual(resources, [selected_resource])
        self.assertIn("marque jusqu'à trois mains", values["ACTION_UNIQUE"])
        self.assertEqual(values["RESSOURCE_1_TITRE"], "Défendre sa big blind")
        self.assertFalse(any(key.startswith("RESSOURCE_2_") for key in values))

        template = Path(__file__).resolve().parents[2] / "site" / "report_template.html"
        markup = template.read_text(encoding="utf-8")
        self.assertNotIn("RESSOURCE_2_", markup)
        self.assertNotIn("PLAN_LEARN", markup)
        self.assertNotIn("OPPORTUNITE_ECARTEE", markup)
        with patch.object(build_report, "TEMPLATE_PATH_CANDIDATES", [str(template)]):
            rendered = build_report.render(values)
        self.assertEqual(rendered.count('class="resource"'), 1)
        self.assertIn("marque jusqu&#x27;à trois mains", rendered)

    def test_current_template_renders_all_fields_and_has_no_external_fonts(self):
        template = Path(__file__).resolve().parents[2] / "site" / "report_template.html"
        placeholders = set(re.findall(r"\{\{([A-Z_0-9]+)\}\}", template.read_text(encoding="utf-8")))
        values = {
            key: ("https://example.test/resource" if key.endswith("_URL") and key != "PRENOM_URL" else "Olivier")
            for key in placeholders - {"CHAMP"}
        }
        with patch.object(build_report, "TEMPLATE_PATH_CANDIDATES", [str(template)]):
            rendered = build_report.render(values)
        self.assertNotIn("fonts.googleapis.com", rendered)
        self.assertIn('name="referrer" content="no-referrer"', rendered)

    def test_render_escapes_values_and_allows_https_links(self):
        with tempfile.TemporaryDirectory() as directory:
            template = Path(directory) / "template.html"
            template.write_text(
                "<title>{{PRENOM}}</title><a href=\"{{PRENOM_URL}}\">start</a>"
                "<a href=\"{{RESSOURCE_1_URL}}\">resource</a>",
                encoding="utf-8",
            )
            with patch.object(build_report, "TEMPLATE_PATH_CANDIDATES", [str(template)]):
                rendered = build_report.render({
                    "PRENOM": "<script>{{RESSOURCE_1_URL}}</script>&Jo",
                    "PRENOM_URL": "Olivier%20%26%20Jo",
                    "RESSOURCE_1_URL": "https://example.test/?a=1&b=2",
                })

        self.assertIn("&lt;script&gt;{{RESSOURCE_1_URL}}&lt;/script&gt;&amp;Jo", rendered)
        self.assertIn('href="Olivier%20%26%20Jo"', rendered)
        self.assertIn("https://example.test/?a=1&amp;b=2", rendered)
        self.assertNotIn("<script>", rendered)

    def test_render_rejects_non_http_resource_urls(self):
        with tempfile.TemporaryDirectory() as directory:
            template = Path(directory) / "template.html"
            template.write_text("<a href=\"{{RESSOURCE_1_URL}}\">resource</a>", encoding="utf-8")
            with patch.object(build_report, "TEMPLATE_PATH_CANDIDATES", [str(template)]):
                with self.assertRaisesRegex(ValueError, "URL de ressource non sûre"):
                    build_report.render({"RESSOURCE_1_URL": "javascript:alert(1)"})

    def test_turn_barrel_report_does_not_claim_sizing_was_analyzed(self):
        description, evidence, _ = build_report._describe({
            "detector": "D.4.4",
            "evidence_n": 120,
            "distribution": {"fold": 70, "call": 25, "raise": 5},
        })
        self.assertIn("taille des mises n'est pas prise en compte", description)
        self.assertIn("Aucune comparaison par taille de mise", evidence[2])


class ArchiveSafetyTests(unittest.TestCase):
    def test_zip_paths_are_flattened_and_only_text_histories_are_extracted(self):
        with tempfile.TemporaryDirectory() as directory:
            archive_path = Path(directory) / "hands.zip"
            with zipfile.ZipFile(archive_path, "w") as archive:
                archive.writestr("../../outside.txt", "hand history")
                archive.writestr("folder/readme.md", "not a hand history")

            process_submission._extract_zips(directory)

            extracted = list(Path(directory).glob("zip*_*.txt"))
            self.assertEqual(len(extracted), 1)
            self.assertEqual(extracted[0].read_text(encoding="utf-8"), "hand history")
            self.assertFalse((Path(directory).parent / "outside.txt").exists())

    def test_zip_expansion_limit_is_enforced_before_extraction(self):
        with tempfile.TemporaryDirectory() as directory:
            archive_path = Path(directory) / "hands.zip"
            with zipfile.ZipFile(archive_path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
                archive.writestr("hands.txt", "12345")

            with patch.object(process_submission, "MAX_EXTRACTED_BYTES", 4):
                with self.assertRaisesRegex(ValueError, "taille décompressée"):
                    process_submission._extract_zips(directory)

            self.assertEqual(list(Path(directory).glob("zip*_*.txt")), [])


class RetentionTests(unittest.TestCase):
    def test_mark_delivered_records_timestamp(self):
        with tempfile.TemporaryDirectory() as directory:
            intake_path = Path(directory) / "intake.json"
            history_path = Path(directory) / "resource_history.json"
            intake_path.write_text(json.dumps({
                "token": "a" * 20,
                "waitlist_only": False,
                "email": "PLAYER@example.test",
                "resources_to_record": {
                    "detector": "D.4.1",
                    "urls": ["https://example.test/resource"],
                },
            }), encoding="utf-8")

            with patch.object(resource_graph, "_history_path", return_value=str(history_path)):
                process_submission._mark_delivered(str(intake_path))

            intake = json.loads(intake_path.read_text(encoding="utf-8"))
            self.assertTrue(intake["delivered_at"].endswith("+00:00"))
            self.assertNotIn("resources_to_record", intake)
            history = json.loads(history_path.read_text(encoding="utf-8"))
            self.assertEqual(
                history["player@example.test"]["D.4.1"],
                ["https://example.test/resource"],
            )

    def test_expired_submission_is_removed_with_report_and_resource_history(self):
        now = datetime.now(timezone.utc)
        old = (now - timedelta(days=91)).isoformat()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "private-uploads"
            reports = Path(directory) / "reports"
            root.mkdir()
            reports.mkdir()
            token = "b" * 20
            submission = root / token
            submission.mkdir()
            (submission / "intake.json").write_text(json.dumps({
                "token": token,
                "submitted_at": old,
                "delivered_at": old,
                "email": "player@example.test",
            }), encoding="utf-8")
            (submission / "hands.zip").write_bytes(b"raw")
            report = reports / f"{token}.html"
            report.write_text("report", encoding="utf-8")
            history_file = Path(directory) / "resource_history.json"
            history_file.write_text(json.dumps({"player@example.test": {"D.4.1": ["resource"]}}), encoding="utf-8")

            self.assertEqual(
                purge_expired.purge_expired(root, reports, history_file, now=now, apply=False),
                1,
            )
            self.assertTrue(submission.exists())

            self.assertEqual(
                purge_expired.purge_expired(root, reports, history_file, now=now, apply=True),
                1,
            )
            self.assertFalse(submission.exists())
            self.assertFalse(report.exists())
            self.assertEqual(json.loads(history_file.read_text(encoding="utf-8")), {})

    def test_active_submission_keeps_shared_resource_history(self):
        now = datetime.now(timezone.utc)
        old = (now - timedelta(days=91)).isoformat()
        recent = now.isoformat()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "private-uploads"
            reports = Path(directory) / "reports"
            root.mkdir()
            reports.mkdir()
            history_file = Path(directory) / "resource_history.json"
            history_file.write_text(json.dumps({"player@example.test": {"D.4.1": ["resource"]}}), encoding="utf-8")
            for token, submitted_at in (("c" * 20, old), ("d" * 20, recent)):
                submission = root / token
                submission.mkdir()
                (submission / "intake.json").write_text(json.dumps({
                    "token": token,
                    "submitted_at": submitted_at,
                    "email": "player@example.test",
                }), encoding="utf-8")

            purge_expired.purge_expired(root, reports, history_file, now=now, apply=True)

            self.assertFalse((root / ("c" * 20)).exists())
            self.assertTrue((root / ("d" * 20)).exists())
            self.assertIn("player@example.test", json.loads(history_file.read_text(encoding="utf-8")))


if __name__ == "__main__":
    unittest.main()
