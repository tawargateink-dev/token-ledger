from __future__ import annotations

import os
import tempfile
import unittest
from argparse import Namespace
from pathlib import Path
from unittest.mock import patch

from tokentrack import config
from tokentrack.alerts import maybe_send_alerts
from tokentrack.cli import cmd_keygen
from tokentrack.analytics import forecast, summary
from tokentrack.ingest import scan_path
from tokentrack.licensing import generate_key, is_pro, set_key, verify_key
from tokentrack.reports import build_report_pdf
from tokentrack.store import Database
from tokentrack.web import create_app

SAMPLE = Path(__file__).resolve().parents[1] / "examples" / "sessions"


class LicenseTests(unittest.TestCase):
    def test_generate_verify_and_tamper(self):
        key = generate_key("buyer@example.com")
        self.assertTrue(key.startswith("TL-PRO-"))
        ok, ident = verify_key(key)
        self.assertTrue(ok)
        self.assertEqual(ident, "buyer@example.com")
        ok, _ = verify_key(key[:-2] + "xx")
        self.assertFalse(ok)

    def test_expired_key(self):
        ok, _ = verify_key(generate_key("old", expires="2020-01-01"))
        self.assertFalse(ok)

    def test_activate_in_db(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = Database(Path(tmp) / "x.sqlite3")
            self.assertFalse(is_pro(db))
            ok, _ = set_key(db, generate_key("buyer"))
            self.assertTrue(ok)
            self.assertTrue(is_pro(db))

    def test_batch_keys_are_valid(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "keys.csv"
            with patch("builtins.print"):
                cmd_keygen(Namespace(email="buyer", expires="", batch=3, out=str(out)))
            lines = out.read_text().splitlines()
            self.assertEqual(lines[0], "key,id,expires")
            keys = [line.split(",")[0] for line in lines[1:]]
            self.assertEqual(len(keys), 3)
            for key in keys:
                ok, _ = verify_key(key)
                self.assertTrue(ok)


class ReportTests(unittest.TestCase):
    def test_pdf_preview_and_full(self):
        rows = scan_path(SAMPLE)
        stats = summary(rows)
        preview = build_report_pdf(rows, stats, full=False)
        full = build_report_pdf(rows, stats, full=True)
        self.assertTrue(preview.startswith(b"%PDF-1.4"))
        self.assertIn(b"FREE PREVIEW", preview)
        self.assertIn(b"PRO REPORT", full)
        self.assertNotIn(b"FREE PREVIEW", full)

        try:
            import pymupdf  # type: ignore

            doc = pymupdf.open(stream=full, filetype="pdf")
            text = doc[0].get_text()
            self.assertIn("TokenLedger Report", text)
            self.assertIn("claude-opus", text)
        except ImportError:
            pass


class AlertTests(unittest.TestCase):
    def test_warn_once_then_silence(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = Database(Path(tmp) / "x.sqlite3")
            db.insert(scan_path(SAMPLE))
            db.set_setting("license_key", generate_key("buyer"))
            db.set_setting("monthly_budget", "1")
            db.set_setting("alert_channel", "slack")
            db.set_setting("alert_target", "https://example.invalid/hook")
            sent = []
            sender = lambda database, message: (sent.append(message), (True, "ok"))[1]
            self.assertEqual(len(maybe_send_alerts(db, sender)), 1)
            self.assertEqual(len(sent), 1)
            self.assertEqual(maybe_send_alerts(db, sender), [])
            self.assertEqual(len(sent), 1)

    def test_forecast_math(self):
        rows = scan_path(SAMPLE)
        result = forecast(rows, 100.0, 30)
        self.assertGreater(result["average_daily"], 0)
        self.assertAlmostEqual(result["projected"], round(result["average_daily"] * 30, 4))


class WebProTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.env = patch.dict(os.environ, {"TOKENLEDGER_HOME": self.tmp.name})
        self.env.start()
        self.app = create_app()
        self.client = self.app.test_client()
        Database(config.db_path()).insert(scan_path(SAMPLE))

    def tearDown(self):
        self.env.stop()
        self.tmp.cleanup()

    def test_gates_and_unlock(self):
        self.assertIn(b"Unlock Pro", self.client.get("/").data)
        self.assertEqual(self.client.get("/pro").status_code, 200)
        report = self.client.get("/report.pdf")
        self.assertEqual(report.status_code, 200)
        self.assertEqual(report.content_type, "application/pdf")
        self.assertIn(b"FREE PREVIEW", report.data)

        self.client.post("/pro", data={"license_key": generate_key("buyer")})
        self.assertIn(b"Pro active", self.client.get("/").data)
        full = self.client.get("/report.pdf").data
        self.assertIn(b"PRO REPORT", full)
        self.assertNotIn(b"FREE PREVIEW", full)

    def test_bad_key_has_no_false_success(self):
        response = self.client.post(
            "/pro", data={"license_key": "TL-PRO-eyJwbGFuIjoicHJvIn0.badbad"}, follow_redirects=True
        )
        self.assertIn(b"license key was rejected", response.data)
        self.assertNotIn(b"Pro settings saved.", response.data)
        self.assertIn(b"check that TOKENLEDGER_LICENSE_SECRET", response.data)

    def test_test_alert_saves_typed_settings(self):
        with patch("tokentrack.web.send_alert") as sender:
            sender.return_value = (True, "Sent.")
            self.client.post(
                "/pro",
                data={"test_alert": "1", "alert_channel": "slack", "alert_target": "https://hook.invalid/x"},
            )
        db = Database(config.db_path())
        self.assertEqual(db.get_setting("alert_channel"), "slack")
        self.assertEqual(db.get_setting("alert_target"), "https://hook.invalid/x")
        self.assertTrue(sender.called)


class RepricingTests(unittest.TestCase):
    def test_reprice_updates_existing_costs(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = Database(Path(tmp) / "x.sqlite3")
            db.insert(scan_path(SAMPLE))
            before = db.rows()[0]["cost"]
            pricing = {"claude-opus-4-1": {"input": 30.0, "output": 150.0}}
            count = db.reprice(pricing)
            self.assertEqual(count, 12)
            opus = [r for r in db.rows() if r["model"].startswith("claude-opus-4-1")][0]
            self.assertGreater(opus["cost"], 0)

            all_high = {name: {"input": 100.0, "output": 500.0} for name in ("default",)}
            db.reprice(all_high)
            self.assertGreater(sum(r["cost"] for r in db.rows()), before)


if __name__ == "__main__":
    unittest.main()
