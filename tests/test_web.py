from __future__ import annotations

import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from tokentrack import config
from tokentrack.store import Database
from tokentrack.web import create_app

SAMPLE = str(Path(__file__).resolve().parents[1] / "examples" / "sessions")


class WebPhaseOneTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.env = patch.dict(os.environ, {"TOKENLEDGER_HOME": self.tmp.name})
        self.env.start()
        self.app = create_app()
        self.client = self.app.test_client()

    def tearDown(self):
        self.env.stop()
        self.tmp.cleanup()

    def test_setup_banner_and_pages(self):
        home = self.client.get("/")
        self.assertEqual(home.status_code, 200)
        self.assertIn(b"Finish the 1-minute setup", home.data)

        setup = self.client.get("/setup")
        self.assertEqual(setup.status_code, 200)
        self.assertIn(b"First-time setup", setup.data)

        settings = self.client.get("/settings")
        self.assertEqual(settings.status_code, 200)
        self.assertIn(b"Pricing settings", settings.data)

        self.client.post("/setup/skip")
        self.assertNotIn(b"Finish the 1-minute setup", self.client.get("/").data)

    def test_setup_imports_and_sets_budget(self):
        response = self.client.post(
            "/setup",
            data={"path": SAMPLE, "budget": "42", "source": "claude-code"},
            follow_redirects=True,
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Imported 12 new rows", response.data)

        db = Database(config.db_path())
        self.assertEqual(len(db.rows()), 12)
        self.assertEqual(db.get_setting("monthly_budget"), "42.0")
        self.assertEqual(db.get_setting("setup_done"), "1")

    def test_friendly_missing_path(self):
        response = self.client.post(
            "/scan", data={"path": "/definitely/not/here"}, follow_redirects=True
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Couldn", response.data)

    def test_settings_save_reset(self):
        response = self.client.post(
            "/settings",
            data={
                "action": "save",
                "new_model": "my-private-model",
                "new_input": "0.5",
                "new_output": "2",
            },
            follow_redirects=True,
        )
        self.assertEqual(response.status_code, 200)
        saved = json.loads(config.pricing_path().read_text())
        self.assertEqual(saved["models"]["my-private-model"]["input"], 0.5)
        self.assertIn(b"my-private-model", self.client.get("/settings").data)

        self.client.post("/settings/reset")
        self.assertFalse(config.pricing_path().exists())
        self.assertIn(b"claude-sonnet-4-5", self.client.get("/settings").data)


if __name__ == "__main__":
    unittest.main()
