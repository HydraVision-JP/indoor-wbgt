"""Entities for the monitor."""
from homeassistant.components.sensor import SensorEntity, SensorDeviceClass, SensorStateClass
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.helpers.device_registry import DeviceInfo
from .const import DOMAIN
from .engine import STATUS, LEVELS

async def async_setup_entry(hass,entry,async_add_entities):
    c=hass.data[DOMAIN][entry.entry_id]
    async_add_entities([MonitorSensor(c,entry,key,opts) for key,opts in
                        (("wbgt",None),("status",STATUS),("guideline",LEVELS),("di",None))])
class MonitorSensor(CoordinatorEntity,SensorEntity):
    _attr_has_entity_name=True
    def __init__(self,coordinator,entry,key,opts):
        super().__init__(coordinator)
        self.key=key
        self._attr_unique_id=f"{entry.entry_id}_{key}"
        self._attr_translation_key=key
        self._attr_device_info=DeviceInfo(identifiers={(DOMAIN,entry.entry_id)},name=entry.title,
            manufacturer="HydraVision",model="Indoor WBGT Monitor")
        if opts is None:
            self._attr_icon="mdi:gauge"
            self._attr_suggested_display_precision = 1 if key == "di" else 0
            self._attr_state_class=SensorStateClass.MEASUREMENT
        else:
            self._attr_device_class=SensorDeviceClass.ENUM
            self._attr_options=list(opts)
        if key == "status":
            cfg = {**entry.data, **entry.options}
            self._sources = {
                "temperature_entity_id": cfg["temperature"],
                "humidity_entity_id": cfg["humidity"],
            }
    @property
    def available(self):
        if not super().available:
            return False
        if self.key == "di":
            result = self.coordinator.data["result"]
            return result.di is not None or result.status == "above_range"
        if self.key != "wbgt":
            return True
        result = self.coordinator.data["result"]
        # A fresh reading outside the table has no estimate (HA unknown).
        return result.wbgt is not None or result.status in ("outside_range", "above_range")
    @property
    def native_value(self):
        return getattr(self.coordinator.data["result"], self.key)

    @property
    def extra_state_attributes(self):
        if self.key == "status" and self.coordinator.last_update_success:
            return {**self._sources, **self.coordinator.data["health"], **(self.coordinator.data["reference"] or {})}
        return None
