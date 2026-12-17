from datetime import datetime, timezone, timedelta
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"custom_components"/"indoor_wbgt"))
from engine import Reading, StartupCheck, diagnostics, evaluate


class HealthTests(unittest.TestCase):
    now = datetime(2026,12,13,2,53,tzinfo=timezone.utc)

    def check(self, t=0, h=0, ids=("x","x"), connected=True, confirmed=("temperature","humidity"),
              value=31, unit="°C", timeout=900):
        temp, rh = Reading(value,unit,t), Reading(25,"%",h)
        info=diagnostics(self.now,temp,rh,timeout,connected,ids,confirmed)
        result=evaluate(temp,rh,{"timeout":timeout},connected)
        if info["temperature_health"]!="fresh" or info["humidity_health"]!="fresh":
            if len(confirmed)==2:
                self.assertIsNone(result.wbgt)
        return info

    def test_one_input_stale(self):
        for t,h in ((900,899),(899,900)):
            info=self.check(t,h)
            self.assertEqual(info["device_activity"],"active")
            self.assertEqual(info["temperature_health"],"stale" if t==900 else "fresh")
            self.assertEqual(info["humidity_health"],"stale" if h==900 else "fresh")
            self.assertEqual(info["temperature_reported"],(self.now-timedelta(seconds=t)).isoformat())

    def test_both_and_long_gap(self):
        self.assertEqual(self.check(900,900)["device_activity"],"unconfirmed")
        self.assertEqual(self.check(7199)["temperature_health"],"stale")
        self.assertEqual(self.check(7200)["temperature_health"],"overdue")
        self.assertEqual(self.check(h=7200)["humidity_health"],"overdue")
        self.assertEqual(self.check(7200,timeout=8000)["temperature_health"],"fresh")

    def test_distinct_and_missing_ids(self):
        for ids,expected in [(("a","b"),"separate"),((None,None),"unknown"),(("a",None),"unknown")]:
            self.assertEqual(self.check(950,ids=ids)["device_activity"],expected)

    def test_connection_overrides(self):
        info=self.check(connected=False)
        self.assertEqual(info["device_activity"],"disconnected")
        self.assertEqual(info["humidity_health"],"disconnected")

    def test_bad_source(self):
        for kwargs,state in [({"t":None},"unconfirmed"),({"t":-1},"unconfirmed"),
                             ({"unit":"K"},"invalid_unit"),({"value":"unknown"},"input_unavailable"),
                             ({"value":"nan"},"invalid_input")]:
            info=self.check(**kwargs)
            self.assertEqual(info["temperature_health"],state)
            self.assertEqual(info["device_activity"],"active")

    def test_replayed_pair_and_one_repeat(self):
        gate=StartupCheck(self.now)
        for dt,expected in [(0,"unconfirmed"),(15,"active")]:
            result=gate.evaluate(self.now+timedelta(seconds=dt),Reading(31,"°C",dt),Reading(25,"%",0),{"timeout":900})
            self.assertEqual(result.status,"waiting")
            self.assertEqual(self.check(t=dt,confirmed=gate.confirmed)["device_activity"],expected)
