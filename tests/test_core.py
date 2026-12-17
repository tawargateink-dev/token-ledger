from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from tokentrack.analytics import breakdown, budget_status, daily_series, summary
from tokentrack.ingest import scan_path
from tokentrack.pricing import BUILTIN_PRICING, cost_for, load_pricing, resolve
from tokentrack.store import Database

SAMPLE = Path(__file__).resolve().parents[1] / "examples" / "sessions"


class PricingTests(unittest.TestCase):
    def test_prefix_match(self):
        pricing = load_pricing()
        price = resolve("claude-sonnet-4-5-20250929", pricing)
        self.assertEqual(price.matched, "claude-sonnet-4-5")
        self.assertEqual(price.input, 3.0)
        self.assertEqual(price.cache_read, 0.3)

    def test_unknown_uses_fallback(self):
        pricing = load_pricing()
        price = resolve("totally-new-model-v9", pricing)
        self.assertTrue(price.estimated)

    def test_cost_math(self):
        tokens = {
            "input_tokens": 1_000_000,
            "output_tokens": 1_000_000,
            "cache_write_tokens": 0,
            "cache_read_tokens": 0,
        }
        cost, _ = cost_for("claude-sonnet-4-5", tokens, BUILTIN_PRICING)
        self.assertAlmostEqual(cost, 18.0)


class IngestTests(unittest.TestCase):
    def test_scan_samples(self):
        events = scan_path(SAMPLE, source="claude-code")
        self.assertEqual(len(events), 12)
        self.assertEqual(len({e["event_key"] for e in events}), 12)
        self.assertTrue(all(e["cost"] >= 0 for e in events))
        self.assertIn("my-app", {e["project"] for e in events})

    def test_dedupe_in_store(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = Database(Path(tmp) / "test.sqlite3")
            events = scan_path(SAMPLE)
            self.assertEqual(db.insert(events), 12)
            self.assertEqual(db.insert(events), 0)
            self.assertEqual(len(db.rows()), 12)


class AnalyticsTests(unittest.TestCase):
    def test_summary_and_breakdown(self):
        rows = scan_path(SAMPLE)
        s = summary(rows)
        self.assertEqual(s["requests"], 12)
        self.assertGreater(s["cost"], 0)
        self.assertEqual(len(breakdown(rows, "model")), 6)
        self.assertEqual(len(breakdown(rows, "project")), 3)

    def test_series_and_budget(self):
        rows = scan_path(SAMPLE)
        series = daily_series(rows, 7)
        self.assertEqual(len(series), 7)
        self.assertEqual(sum(day["requests"] for day in series), 12)
        status = budget_status(12.0, 10.0)
        self.assertTrue(status["over"])
        self.assertEqual(status["percent"], 100.0)


if __name__ == "__main__":
    unittest.main()
