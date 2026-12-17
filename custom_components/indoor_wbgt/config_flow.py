"""Set up a room or reconfigure its sources without replacing the entry."""
import voluptuous as vol

from homeassistant import config_entries
from homeassistant.helpers import entity_registry as er, selector

from .const import DOMAIN
from .engine import settings_valid

SOURCES = ("temperature", "humidity", "connection")


def entity(domain):
    return selector.EntitySelector(selector.EntitySelectorConfig(domain=domain))


def monitoring_fields(data):
    return {
        vol.Required("applicable", default=data.get("applicable", False)): bool,
        vol.Required("timeout", default=data.get("timeout", 900)): vol.All(
            vol.Coerce(int), vol.Range(min=60, max=86400)
        ),
    }


class ConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input=None):
        return await self._select("user", {}, user_input)

    async def async_step_reconfigure(self, user_input=None):
        entry = self._get_reconfigure_entry()
        return await self._select("reconfigure", entry.data, user_input)

    def _errors(self, data):
        errors = {}
        if data["temperature"] == data["humidity"]:
            errors["base"] = "same_entity"
        registry = er.async_get(self.hass)
        for key in SOURCES:
            if not (eid := data.get(key)):
                continue
            state = self.hass.states.get(eid)
            if state is None and registry.async_get(eid) is None:
                errors[key] = "missing_source"
            elif state is not None and key != "connection":
                unit = state.attributes.get("unit_of_measurement")
                allowed = ("°C", "°F") if key == "temperature" else ("%",)
                if unit and unit not in allowed:
                    errors[key] = "wrong_unit"
        return errors

    async def _select(self, step, current, user_input):
        initial = step == "user"
        errors = {}
        if user_input is not None:
            errors = self._errors(user_input)
            if initial and not user_input["name"].strip():
                errors["name"] = "invalid_name"
            if initial and not settings_valid(user_input):
                errors["timeout"] = "invalid_timeout"
            if not errors:
                self._pending = dict(user_input)
                self._initial = initial
                return await self._review()

        fields = {}
        if initial:
            fields[vol.Required("name", default="Indoor WBGT")] = str
        fields[vol.Required("temperature")] = entity("sensor")
        fields[vol.Required("humidity")] = entity("sensor")
        # A default would silently restore the previous sensor after clearing it.
        fields[vol.Optional("connection")] = entity("binary_sensor")
        if initial:
            fields.update(monitoring_fields(user_input or {}))
        schema = self.add_suggested_values_to_schema(
            vol.Schema(fields), user_input if user_input is not None else current
        )
        return self.async_show_form(step_id=step, data_schema=schema, errors=errors,
                                    last_step=False)

    def _relationship(self):
        registry = er.async_get(self.hass)
        t, h = (registry.async_get(self._pending[k]) for k in SOURCES[:2])
        if not t or not h or not t.device_id or not h.device_id:
            return "unknown"
        return "same" if t.device_id == h.device_id else "separate"

    async def async_step_review_same(self, user_input=None):
        return await self._review(user_input)

    async def async_step_review_separate(self, user_input=None):
        return await self._review(user_input)

    async def async_step_review_unknown(self, user_input=None):
        return await self._review(user_input)

    async def _review(self, user_input=None):
        data = self._pending
        relation = self._relationship()
        if user_input is not None:
            if self._errors(data) or relation != self._reviewed:
                return self.async_abort(reason="sources_changed")
            if self._initial:
                name = data["name"].strip()
                return self.async_create_entry(title=name, data={**data, "name": name})
            entry = self._get_reconfigure_entry()
            updated = {k: v for k, v in entry.data.items() if k not in SOURCES}
            updated.update(data)
            # The existing entry listener reloads only this room on a change.
            return self.async_update_and_abort(entry, data=updated)

        self._reviewed = relation
        return self.async_show_form(
            step_id="review_" + relation, data_schema=vol.Schema({}), last_step=True,
            description_placeholders={
                "temperature": data["temperature"], "humidity": data["humidity"],
                "connection": data.get("connection", "—"),
            },
        )

    @staticmethod
    def async_get_options_flow(config_entry):
        return OptionsFlow()


class OptionsFlow(config_entries.OptionsFlow):
    async def async_step_init(self, user_input=None):
        errors = {}
        if user_input is not None:
            if settings_valid(user_input):
                return self.async_create_entry(title="", data=user_input)
            errors["base"] = "invalid_timeout"
        values = user_input or {**self.config_entry.data, **self.config_entry.options}
        return self.async_show_form(step_id="init", data_schema=vol.Schema(monitoring_fields(values)),
                                    errors=errors)
