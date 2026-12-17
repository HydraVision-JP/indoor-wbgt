"""Regression tests for the last estimate shown during a reporting gap."""
from datetime import datetime, timedelta, timezone
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "custom_components" / "indoor_wbgt"))
from engine import DEFAULTS, Reading, evaluate
from history import LastValid


class HistoryTests(unittest.TestCase):
    def setUp(self):
        self.room = LastValid()
        self.now = datetime(2026, 12, 12, 13, 0, tzinfo=timezone.utc)

    def update(self, temperature=31, temp_age=10, rh_age=5):
        result = evaluate(Reading(temperature, "°C", temp_age),
                          Reading(25, "%", rh_age), DEFAULTS)
        return result, self.room.update(result, self.now, temp_age, rh_age)

    def test_stale_keeps_original_reports_separate_from_current_value(self):
        self.assertIsNone(self.update()[1])
        self.now += timedelta(seconds=890)
        result, reference = self.update(temp_age=900, rh_age=895)
        self.assertEqual((result.status, result.guideline, result.wbgt),
                         ("stale", "not_assessed", None))
        self.assertEqual(reference, {
            "last_valid_wbgt": 22,
            "last_valid_temperature_reported": "2026-12-12T12:59:50+00:00",
            "last_valid_humidity_reported": "2026-12-12T12:59:55+00:00",
        })
        self.assertEqual(self.update(temp_age=915, rh_age=1)[1], reference)

    def test_fresh_entry_and_other_room(self):
        self.update()
        self.room = LastValid()
        self.assertIsNone(self.update(temp_age=None)[1])

    def test_recovery_replaces_reference(self):
        self.update()
        self.update(temp_age=900)
        self.assertIsNone(self.update(32)[1])
        self.assertEqual(self.update(temp_age=900)[1]["last_valid_wbgt"], 23)

    def test_invalid_input_clears_reference(self):
        for value in (41, 20, "unknown", "nan"):
            with self.subTest(value=value):
                self.update()
                self.assertIsNone(self.update(value)[1])
                self.assertIsNone(self.update(temp_age=900)[1])
