"""Indoor WBGT Monitor."""
from datetime import timedelta
import logging
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.event import async_track_state_change_event
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator
from homeassistant.util import dt as dt_util
from .const import DOMAIN, PLATFORMS
from .engine import DEFAULTS, Reading, StartupCheck, diagnostics, numeric
from .history import LastValid
_LOGGER=logging.getLogger(__name__)

async def async_setup_entry(hass, entry):
    cfg={**DEFAULTS, **entry.data, **entry.options}
    registry = er.async_get(hass)
    history = LastValid()
    startup = StartupCheck(dt_util.utcnow())
    async def update():
        now=dt_util.utcnow()
        def read(key):
            state=hass.states.get(cfg[key])
            if state is None: return Reading(None,None,None)
            reported=getattr(state,"last_reported",None)
            return Reading(state.state,state.attributes.get("unit_of_measurement"),
                           (now-reported).total_seconds() if reported else None)
        connection=cfg.get("connection")
        state=hass.states.get(connection) if connection else None
        connected=not connection or (state is not None and state.state=="on")
        temperature = read("temperature")
        humidity = read("humidity")
        result = startup.evaluate(now, temperature, humidity, cfg, connected, cfg.get("applicable", False))
        reference = history.update(result, now, temperature.age, humidity.age)
        device_ids = tuple(
            getattr(registry.async_get(cfg[key]), "device_id", None)
            for key in ("temperature", "humidity")
        )
        health = diagnostics(now, temperature, humidity, cfg["timeout"],
                             connected, device_ids, startup.confirmed)
        # Keep a numeric snapshot so the card can reject mixed entity updates.
        if result.wbgt is not None or result.di is not None:
            health.update(evaluated_temperature=numeric(temperature.value),
                          evaluated_unit=temperature.unit,
                          evaluated_humidity=numeric(humidity.value),
                          evaluated_wbgt=result.wbgt,
                          evaluated_di=result.di)
        return {"result": result, "reference": reference, "health": health}
    coordinator=DataUpdateCoordinator(hass,_LOGGER,name=f"{DOMAIN}_{entry.entry_id}",
        update_method=update,update_interval=timedelta(seconds=15))
    await coordinator.async_config_entry_first_refresh()
    hass.data.setdefault(DOMAIN,{})[entry.entry_id]=coordinator
    entry.async_on_unload(entry.add_update_listener(_reload))
    # Keep polling for expiry and reports that do not change state.
    async def input_changed(event):
        await coordinator.async_refresh()

    inputs = [cfg[key] for key in ("temperature", "humidity", "connection") if cfg.get(key)]
    entry.async_on_unload(async_track_state_change_event(hass, inputs, input_changed))
    await hass.config_entries.async_forward_entry_setups(entry,PLATFORMS)
    return True
async def _reload(hass,entry):
    await hass.config_entries.async_reload(entry.entry_id)
async def async_unload_entry(hass,entry):
    if await hass.config_entries.async_unload_platforms(entry,PLATFORMS):
        hass.data[DOMAIN].pop(entry.entry_id,None)
        return True
    return False
