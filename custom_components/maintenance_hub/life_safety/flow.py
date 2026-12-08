"""Config flows of the life safety module: add one device, add many, edit, options."""

from __future__ import annotations

from types import MappingProxyType
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import (
    ConfigSubentry,
    ConfigSubentryFlow,
    OptionsFlow,
    SubentryFlowResult,
)
from homeassistant.helpers import selector
from homeassistant.util import dt as dt_util
from homeassistant.util import ulid as ulid_util

from .const import (
    CONF_BATTERY_ENTITY,
    CONF_ENTITY,
    CONF_INSTALLED,
    CONF_INTERVAL,
    CONF_LIFETIME,
    CONF_MANUFACTURED,
    CONF_NAME,
    CONF_NOTES,
    CONF_TEST_ENTITY,
    CONF_TYPE,
    DEFAULT_OPTIONS,
    DEVICE_TYPES,
    OPT_DUE_SOON_DAYS,
    OPT_EOL_WARNING_DAYS,
    OPT_OVERDUE_GRACE_DAYS,
    OPT_STALE_HOURS,
    OPT_TEST_INTERVAL_DAYS,
    OPT_WALK_TEST_TIMEOUT_MIN,
    SUBENTRY_SAFETY,
)


def _number(minimum: int, maximum: int, unit: str | None = None) -> selector.NumberSelector:
    return selector.NumberSelector(
        selector.NumberSelectorConfig(
            min=minimum, max=maximum, mode=selector.NumberSelectorMode.BOX, unit_of_measurement=unit
        )
    )


def _type_for_class(device_class: str | None) -> str | None:
    for device_type, spec in DEVICE_TYPES.items():
        if device_class in spec["classes"]:
            return device_type
    return None


def device_schema(defaults: dict[str, Any]) -> vol.Schema:
    """Form for one device. Empty lifetime or interval means 'use the default'."""

    def sv(key: str) -> dict[str, Any]:
        return {"suggested_value": defaults.get(key)}

    return vol.Schema(
        {
            vol.Required(CONF_NAME, description=sv(CONF_NAME)): selector.TextSelector(),
            vol.Required(CONF_TYPE, description=sv(CONF_TYPE)): selector.SelectSelector(
                selector.SelectSelectorConfig(
                    options=list(DEVICE_TYPES),
                    translation_key="safety_device_type",
                    mode=selector.SelectSelectorMode.DROPDOWN,
                )
            ),
            vol.Required(CONF_ENTITY, description=sv(CONF_ENTITY)): selector.EntitySelector(
                selector.EntitySelectorConfig(domain="binary_sensor")
            ),
            vol.Optional(CONF_TEST_ENTITY, description=sv(CONF_TEST_ENTITY)): selector.EntitySelector(
                selector.EntitySelectorConfig(domain="binary_sensor")
            ),
            vol.Optional(CONF_BATTERY_ENTITY, description=sv(CONF_BATTERY_ENTITY)): selector.EntitySelector(
                selector.EntitySelectorConfig(domain="sensor", device_class="battery")
            ),
            vol.Required(
                CONF_INSTALLED, default=defaults.get(CONF_INSTALLED) or dt_util.now().date().isoformat()
            ): selector.DateSelector(),
            vol.Optional(CONF_MANUFACTURED, description=sv(CONF_MANUFACTURED)): selector.DateSelector(),
            vol.Optional(CONF_LIFETIME, description=sv(CONF_LIFETIME)): _number(1, 30, "años"),
            vol.Optional(CONF_INTERVAL, description=sv(CONF_INTERVAL)): _number(1, 730, "d"),
            vol.Optional(CONF_NOTES, description=sv(CONF_NOTES)): selector.TextSelector(
                selector.TextSelectorConfig(multiline=True)
            ),
        }
    )


def clean_device(user_input: dict[str, Any]) -> dict[str, Any]:
    """Fill the type's default lifetime and drop empty optional fields."""
    data = {k: v for k, v in user_input.items() if v not in (None, "")}
    if CONF_LIFETIME not in data:
        data[CONF_LIFETIME] = DEVICE_TYPES[data[CONF_TYPE]]["lifetime"]
    else:
        data[CONF_LIFETIME] = int(data[CONF_LIFETIME])
    if CONF_INTERVAL in data:
        data[CONF_INTERVAL] = int(data[CONF_INTERVAL])
    return data


class SafetyDeviceSubentryFlow(ConfigSubentryFlow):
    """Add one safety device, add several at once, or edit one."""

    def _reload(self) -> None:
        self.hass.config_entries.async_schedule_reload(self._get_entry().entry_id)

    def _registered_entities(self) -> set[str]:
        return {
            sub.data[CONF_ENTITY]
            for sub in self._get_entry().subentries.values()
            if sub.subentry_type == SUBENTRY_SAFETY
        }

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> SubentryFlowResult:
        return self.async_show_menu(step_id="user", menu_options=["add_one", "add_bulk"])

    async def async_step_add_one(self, user_input: dict[str, Any] | None = None) -> SubentryFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            if user_input[CONF_ENTITY] in self._registered_entities():
                errors[CONF_ENTITY] = "already_registered"
            else:
                data = clean_device(user_input)
                self._reload()
                return self.async_create_entry(title=data[CONF_NAME], data=data)
        return self.async_show_form(
            step_id="add_one", data_schema=device_schema(user_input or {}), errors=errors
        )

    def _candidates(self) -> dict[str, tuple[str, str]]:
        """Binary sensors with a safety device class that are not registered yet."""
        registered = self._registered_entities()
        found: dict[str, tuple[str, str]] = {}
        for state in self.hass.states.async_all("binary_sensor"):
            if state.entity_id in registered:
                continue
            device_type = _type_for_class(state.attributes.get("device_class"))
            if device_type:
                found[state.entity_id] = (device_type, state.name)
        return found

    async def async_step_add_bulk(self, user_input: dict[str, Any] | None = None) -> SubentryFlowResult:
        candidates = self._candidates()
        if not candidates:
            return self.async_abort(reason="no_candidates")
        if user_input is not None and user_input.get("entities"):
            installed = user_input[CONF_INSTALLED]
            entry = self._get_entry()
            chosen = [e for e in user_input["entities"] if e in candidates]
            datas = [
                clean_device({CONF_NAME: candidates[e][1], CONF_TYPE: candidates[e][0],
                              CONF_ENTITY: e, CONF_INSTALLED: installed})
                for e in chosen
            ]
            # A flow creates one subentry; the others are added directly.
            for data in datas[:-1]:
                self.hass.config_entries.async_add_subentry(
                    entry,
                    ConfigSubentry(
                        data=MappingProxyType(data), subentry_id=ulid_util.ulid_now(),
                        subentry_type=SUBENTRY_SAFETY, title=data[CONF_NAME], unique_id=None,
                    ),
                )
            last = datas[-1]
            self._reload()
            return self.async_create_entry(title=last[CONF_NAME], data=last)

        return self.async_show_form(
            step_id="add_bulk",
            data_schema=vol.Schema(
                {
                    vol.Required("entities", default=list(candidates)): selector.EntitySelector(
                        selector.EntitySelectorConfig(include_entities=list(candidates), multiple=True)
                    ),
                    vol.Required(CONF_INSTALLED, default=dt_util.now().date().isoformat()): selector.DateSelector(),
                }
            ),
            description_placeholders={"count": str(len(candidates))},
        )

    async def async_step_reconfigure(self, user_input: dict[str, Any] | None = None) -> SubentryFlowResult:
        subentry = self._get_reconfigure_subentry()
        if user_input is not None:
            data = clean_device(user_input)
            self.hass.config_entries.async_update_subentry(
                self._get_entry(), subentry, data=data, title=data[CONF_NAME]
            )
            self._reload()
            return self.async_abort(reason="reconfigure_successful")
        return self.async_show_form(step_id="reconfigure", data_schema=device_schema(dict(subentry.data)))


class SafetyOptionsFlow(OptionsFlow):
    """Global options: test interval (90 days by default) and warning thresholds."""

    async def async_step_init(self, user_input: dict[str, Any] | None = None):
        if user_input is not None:
            return self.async_create_entry(data={k: int(v) for k, v in user_input.items()})
        current = {**DEFAULT_OPTIONS, **self.config_entry.options}
        fields = {
            OPT_TEST_INTERVAL_DAYS: _number(1, 730, "d"),
            OPT_DUE_SOON_DAYS: _number(0, 90, "d"),
            OPT_OVERDUE_GRACE_DAYS: _number(0, 60, "d"),
            OPT_EOL_WARNING_DAYS: _number(0, 365, "d"),
            OPT_WALK_TEST_TIMEOUT_MIN: _number(5, 240, "min"),
            OPT_STALE_HOURS: _number(1, 720, "h"),
        }
        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema({vol.Required(k, default=current[k]): sel for k, sel in fields.items()}),
        )
