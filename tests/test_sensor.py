"""Exercise the real sensor properties with a minimal HA coordinator stand-in."""
import sys
import unittest
from pathlib import Path
from types import ModuleType, SimpleNamespace
from unittest.mock import patch


class Coordinator:
    @property
    def available(self):
        return self.coordinator.last_update_success


package = ModuleType("trial_wbgt")
package.__path__ = [str(Path(__file__).resolve().parents[1] / "custom_components" / "indoor_wbgt")]
with patch.dict(sys.modules, {
    package.__name__: package,
    "homeassistant.components.sensor": SimpleNamespace(
        SensorEntity=object, SensorDeviceClass=None, SensorStateClass=None),
    "homeassistant.helpers.update_coordinator": SimpleNamespace(CoordinatorEntity=Coordinator),
    "homeassistant.helpers.device_registry": SimpleNamespace(DeviceInfo=None),
}):
    from trial_wbgt.engine import DEFAULTS, Reading, Result, evaluate
    from trial_wbgt.sensor import MonitorSensor, async_setup_entry


class SensorTests(unittest.TestCase):
    def setUp(self):
        self.sensor = MonitorSensor.__new__(MonitorSensor)
        self.sensor.coordinator = SimpleNamespace(data={}, last_update_success=True)

    def check(self, result, available, value=None):
        self.sensor.coordinator.data["result"] = result
        self.sensor.key = "wbgt"
        self.assertEqual(self.sensor.available, available)
        self.assertEqual(self.sensor.native_value, value)
        for key in ("status", "guideline"):
            self.sensor.key = key
            self.assertTrue(self.sensor.available)
            self.assertEqual(self.sensor.native_value, getattr(result, key))

    def test_range_is_unknown_disconnect_is_unavailable_and_recovery_is_numeric(self):
        for temp, rh, connected, status, available, value in [
            (31, 25, True, "valid", True, 22),
            (17.4, 37.4, True, "outside_range", True, None),
            (31, 15, True, "outside_range", True, None),
            (41, 25, True, "above_range", True, None),
            (41, 25, False, "input_unavailable", False, None),
            (31, 25, True, "valid", True, 22),
        ]:
            with self.subTest(temp=temp, rh=rh, connected=connected):
                result = evaluate(Reading(temp, "°C", 1), Reading(rh, "%", 1), DEFAULTS, connected)
                self.assertEqual(result.status, status)
                self.assertEqual(result.guideline, "caution" if value else "not_assessed")
                self.check(result, available, value)

    def test_other_invalid_states_remain_unavailable(self):
        for status in ("waiting", "stale", "invalid_input", "invalid_unit", "not_applicable"):
            with self.subTest(status=status):
                self.check(Result(None, status, "not_assessed"), False)

    def test_di_entity(self):
        self.sensor.key = "di"
        for t, expected, available in [(17, 61.3, True), (41, None, True), (None, None, False)]:
            result = evaluate(Reading(t, "°C", 0), Reading(50, "%", 0), DEFAULTS)
            self.sensor.coordinator.data["result"] = result
            self.assertEqual(self.sensor.available, available)
            self.assertEqual(self.sensor.native_value, expected)

    def test_failed_update_overrides_range(self):
        self.sensor.coordinator.data["result"] = Result(None, "outside_range", "not_assessed")
        self.sensor.coordinator.last_update_success = False
        for key in ("wbgt", "status", "guideline", "di"):
            self.sensor.key = key
            self.assertFalse(self.sensor.available)


class RegistrationTests(unittest.IsolatedAsyncioTestCase):
    async def test_di_joins_existing_room(self):
        entry = SimpleNamespace(entry_id="room", title="Room", options={},
                                data={"temperature":"sensor.t", "humidity":"sensor.h"})
        hass = SimpleNamespace(data={"indoor_wbgt":{"room":object()}})
        entities = []
        with patch.object(Coordinator, "__init__", lambda self, c: None), patch.multiple(
            package.sensor, DeviceInfo=dict, SensorDeviceClass=SimpleNamespace(ENUM="enum"),
            SensorStateClass=SimpleNamespace(MEASUREMENT="measurement")
        ):
            await async_setup_entry(hass, entry, entities.extend)
        self.assertEqual([e._attr_unique_id for e in entities],
                         ["room_wbgt", "room_status", "room_guideline", "room_di"])
        self.assertEqual(entities[-1]._attr_device_info, entities[0]._attr_device_info)
        self.assertEqual(entities[-1]._attr_suggested_display_precision, 1)
        self.assertEqual(entities[-1]._attr_state_class, "measurement")
