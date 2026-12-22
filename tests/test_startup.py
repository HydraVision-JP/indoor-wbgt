"""Startup behaviour without a running Home Assistant or an MQTT broker."""
from datetime import datetime, timedelta, timezone
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "custom_components" / "indoor_wbgt"))
from engine import Reading, StartupCheck
from history import LastValid


class StartupTests(unittest.TestCase):
    def setUp(self):
        self.start = datetime(2026, 12, 12, 13, 32, 8, tzinfo=timezone.utc)
        self.gate = StartupCheck(self.start)
        self.history = LastValid()

    def poll(self, elapsed, t=-13, h=-13, temp=31, rh=25, unit="°C",
             connected=True, applicable=True, timeout=900):
        now = self.start + timedelta(seconds=elapsed)
        ta = elapsed - t if t is not None else None
        ha = elapsed - h if h is not None else None
        result = self.gate.evaluate(now, Reading(temp, unit, ta), Reading(rh, "%", ha),
                                    {"timeout": timeout}, connected, applicable)
        reference = self.history.update(result, now, ta, ha)
        if result.status != "valid":
            self.assertEqual((result.guideline, result.wbgt), ("not_assessed", None))
        return result.status, reference

    def test_di_requires_two_new_reports_even_outside_wbgt_range(self):
        for t in (17, 28):
            gate = StartupCheck(self.start)
            for seconds, age, ready in [(0, 0, False), (10, 10, False), (20, 0, True)]:
                result = gate.evaluate(self.start + timedelta(seconds=seconds),
                                       Reading(t, "°C", 0), Reading(50, "%", age), {"timeout": 900})
                self.assertEqual(result.di is not None, ready)

    def test_replay_and_timeout_without_reference(self):
        self.assertEqual(self.poll(0), ("waiting", None))
        self.assertEqual(self.poll(886), ("waiting", None))
        self.assertEqual(self.poll(887), ("stale", None))
        self.assertEqual(self.poll(900), ("stale", None))
        self.assertEqual(self.poll(915, t=910), ("stale", None))
        self.assertEqual(self.poll(930, t=910, h=925), ("valid", None))

    def test_same_values_either_order(self):
        for t, h in [(5, -13), (-13, 5)]:
            self.gate = StartupCheck(self.start)
            self.assertEqual(self.poll(0), ("waiting", None))
            self.assertEqual(self.poll(15, t, h), ("waiting", None))
            self.assertEqual(self.poll(30, t, h), ("waiting", None))
            self.assertEqual(self.poll(45, 35 if t == -13 else t, 35 if h == -13 else h), ("valid", None))
            self.assertEqual(self.poll(915, 5, 5)[1]["last_valid_wbgt"], 22)

    def test_late_first_values_and_deadline(self):
        self.assertEqual(self.poll(0, temp="unavailable", rh="unknown")[0], "input_unavailable")
        self.assertEqual(self.poll(45, 40, 42, timeout=60), ("waiting", None))
        self.assertEqual(self.poll(60, 55, 42, timeout=60), ("stale", None))
        self.assertEqual(self.poll(75, 55, 70, timeout=60), ("valid", None))

    def test_independent_baselines(self):
        self.assertEqual(self.poll(0, rh="unknown")[0], "input_unavailable")
        self.assertEqual(self.poll(15, 5, 10), ("waiting", None))
        self.assertEqual(self.poll(30, 5, 23), ("valid", None))

    def test_missing_invalid_future_and_older_reports(self):
        for kwargs, expected in [
            ({"connected":False}, "input_unavailable"), ({"rh":101}, "invalid_input"),
            ({"unit":"K"}, "invalid_unit"), ({"temp":41}, "above_range"),
            ({"rh":19}, "outside_range"), ({"applicable":False}, "not_applicable"),
            ({"t":None}, "stale"), ({"h":60}, "stale")]:
            self.assertEqual(self.poll(0, **kwargs), (expected, None))
        self.assertEqual(self.poll(15, -12, -2), ("waiting", None))
        self.assertEqual(self.poll(30, 0, 0), ("waiting", None))

    def test_invalid_first_poll_cannot_confirm_next_pair(self):
        self.poll(0, temp="unknown", rh=120)
        self.assertEqual(self.poll(15, 10, 10), ("waiting", None))
        self.assertEqual(self.poll(30, 10, 20), ("waiting", None))
        self.assertEqual(self.poll(45, 31, 20), ("valid", None))

    def test_isolated_rooms_and_reload(self):
        self.poll(0)
        self.assertEqual(self.poll(15, 4, 8)[0], "valid")
        original = self.gate
        self.gate = StartupCheck(self.start + timedelta(seconds=16))
        self.history = LastValid()
        self.assertEqual(self.poll(30, 4, 8), ("waiting", None))
        self.assertTrue(original.ready)
        self.assertEqual(self.poll(940, 4, 8), ("stale", None))
