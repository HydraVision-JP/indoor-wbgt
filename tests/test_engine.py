import sys,unittest,pathlib
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/"custom_components"/"indoor_wbgt"))
from engine import *
class EngineTests(unittest.TestCase):
    def calc(self,t,h,ta=10,ha=10,tu="°C",hu="%",connected=True,applicable=True,cfg=DEFAULTS):
        return evaluate(Reading(t,tu,ta),Reading(h,hu,ha),cfg,connected,applicable)
    def test_grid(self):
        for i,row in enumerate(TABLE):
            self.assertEqual(len(row),17)
            for j,v in enumerate(row):
                self.assertEqual(self.calc(i+21,j*5+20).wbgt,v)
                if i and j: self.assertEqual(self.calc(i+20.9,j*5+19.9).wbgt,v)
    def test_boundaries(self):
        for t,h,s in [(20,50,"outside_range"),(41,50,"above_range"),(30,19,"outside_range"),(30,101,"invalid_input"),(30,-1,"invalid_input"),("unknown",50,"input_unavailable"),(30,"unavailable","input_unavailable"),("abc",50,"invalid_input"),("nan",50,"invalid_input"),(30,"inf","invalid_input")]:
            r=self.calc(t,h);self.assertEqual(r.status,s);self.assertIsNone(r.wbgt)
    def test_freshness(self):
        self.assertEqual(self.calc(30,50,ta=900).status,"stale")
        self.assertEqual(self.calc(30,50,ha=900).guideline,"not_assessed")
        self.assertEqual(self.calc(30,50,ta=900).guideline,"not_assessed")
        self.assertEqual(self.calc(30,50,ta=899,ha=899).status,"valid")
        self.assertEqual(self.calc(30,50,ta=-1).status,"stale")
        self.assertEqual(self.calc(30,50,ha=None).status,"stale")
    def test_known(self):
        self.assertEqual(self.calc(23.8,38.9).wbgt,18)
        self.assertEqual(self.calc(25,90).wbgt,24)
        self.assertEqual(self.calc(86,60,tu="°F"),self.calc(30,60))
        self.assertEqual(self.calc(69.8,20,tu="°F").wbgt,14)
        self.assertEqual(self.calc(30,50,tu="K").status,"invalid_unit")
        self.assertEqual(self.calc(30,50,hu="ratio").status,"invalid_unit")
    def test_guideline(self):
        self.assertEqual(self.calc(36,None).guideline,"not_assessed")
        self.assertEqual(self.calc(41,50).status,"above_range")
        self.assertEqual(self.calc(23.8,39).guideline,"caution")
        self.assertEqual(self.calc(23.8,39,connected=False).guideline,"not_assessed")
        self.assertEqual(self.calc(23.8,39,applicable=False).guideline,"not_assessed")
        for t,h,level in [(24,100,"caution"),(25,100,"warning"),(27,100,"warning"),(28,100,"severe_warning"),(30,100,"severe_warning"),(31,100,"danger")]:
            self.assertEqual(self.calc(t,h).guideline,level)
    def test_settings(self):
        self.assertTrue(settings_valid(DEFAULTS))
        self.assertFalse(settings_valid({"timeout":10}))
        self.assertFalse(settings_valid({"timeout":900.5}))
        self.assertTrue(settings_valid({"timeout":86400}))
        self.assertFalse(settings_valid({"timeout":86401}))


class DiscomfortTests(unittest.TestCase):
    def test_japanese_di_before_table_rounding(self):
        for t, rh, unit, expected in [
            (28, 70, "°C", 78.4), (82.4, 70, "°F", 78.4),
            (17.4, 37.4, "°C", 61.5), (30, 10, "°C", 72.1),
            (25, 0, "°C", 66.6), (40, 100, "°C", 104.0),
        ]:
            with self.subTest(t=t, rh=rh):
                result = evaluate(Reading(t, unit, 0), Reading(rh, "%", 0), DEFAULTS)
                self.assertEqual(result.di, expected)

    def test_di_suppressed(self):
        for t, h, connected, applicable in [
            (41, 50, True, True), (28, 101, True, True), ("nan", 50, True, True),
            (28, 50, False, True), (28, 50, True, False), ("unknown", 50, True, True),
        ]:
            self.assertIsNone(evaluate(Reading(t, "°C", 0), Reading(h, "%", 0),
                                       DEFAULTS, connected, applicable).di)
        for h in (Reading(50, "%", 900), Reading(50, "g", 0)):
            self.assertIsNone(evaluate(Reading(17, "°C", 0), h, DEFAULTS).di)


if __name__ == "__main__":
    unittest.main()
