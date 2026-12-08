"""Services of the life safety module (all prefixed `safety_`)."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.core import HomeAssistant, ServiceCall, ServiceResponse, SupportsResponse
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import config_validation as cv
from homeassistant.util import dt as dt_util

from ..const import DOMAIN
from .const import (
    CONF_INSTALLED,
    CONF_MANUFACTURED,
    DEVICE_TYPES,
    ORIGIN_MANUAL,
    RESULTS,
    SERVICE_GET_REPORT,
    SERVICE_REGISTER_TEST,
    SERVICE_REPLACE_DEVICE,
    SERVICE_SNOOZE,
    SERVICE_WT_MARK,
    SERVICE_WT_START,
    SERVICE_WT_STOP,
)
from .manager import SafetyManager

REGISTER_SCHEMA = vol.Schema(
    {
        vol.Required("device_id"): cv.string,
        vol.Optional("result", default="passed"): vol.In(RESULTS),
        vol.Optional("note"): cv.string,
        vol.Optional("date"): cv.datetime,
    }
)
WT_START_SCHEMA = vol.Schema(
    {
        vol.Optional("device_ids"): vol.All(cv.ensure_list, [cv.string]),
        vol.Optional("areas"): vol.All(cv.ensure_list, [cv.string]),
        vol.Optional("types"): vol.All(cv.ensure_list, [vol.In(list(DEVICE_TYPES))]),
        vol.Optional("timeout"): vol.All(vol.Coerce(int), vol.Range(min=1, max=240)),
        vol.Optional("label", default=""): cv.string,
    }
)
WT_MARK_SCHEMA = vol.Schema(
    {
        vol.Required("device_id"): cv.string,
        vol.Required("result"): vol.In(RESULTS),
        vol.Optional("note"): cv.string,
    }
)
WT_STOP_SCHEMA = vol.Schema({vol.Optional("cancel", default=False): cv.boolean})
REPLACE_SCHEMA = vol.Schema(
    {
        vol.Required("device_id"): cv.string,
        vol.Required(CONF_INSTALLED): cv.date,
        vol.Optional(CONF_MANUFACTURED): cv.date,
    }
)
SNOOZE_SCHEMA = vol.Schema(
    {
        vol.Required("device_id"): cv.string,
        vol.Required("days"): vol.All(vol.Coerce(int), vol.Range(min=1, max=90)),
        vol.Optional("reason"): cv.string,
    }
)
REPORT_SCHEMA = vol.Schema({vol.Optional("session_id"): cv.string})


def _manager(hass: HomeAssistant) -> SafetyManager:
    manager = hass.data.get(DOMAIN, {}).get("safety")
    if manager is None:
        raise HomeAssistantError("Maintenance Hub is not set up")
    return manager


def register_services(hass: HomeAssistant) -> None:
    """Register the safety services once, in async_setup."""

    async def _run(coro) -> Any:
        try:
            return await coro
        except ValueError as err:
            raise HomeAssistantError(str(err)) from err

    async def register_test(call: ServiceCall) -> None:
        when = call.data.get("date")
        if when is not None and when.tzinfo is None:
            when = when.replace(tzinfo=dt_util.get_default_time_zone())
        await _run(
            _manager(hass).async_register_test(
                call.data["device_id"], call.data["result"], ORIGIN_MANUAL,
                call.data.get("note"), when, call.context.user_id,
            )
        )

    async def wt_start(call: ServiceCall) -> ServiceResponse:
        session = await _run(
            _manager(hass).async_walk_test_start(
                call.data.get("device_ids"), call.data.get("areas"), call.data.get("types"),
                call.data.get("timeout"), call.data["label"],
            )
        )
        return {"session_id": session.session_id, "device_ids": list(session.items)}

    async def wt_mark(call: ServiceCall) -> None:
        await _run(
            _manager(hass).async_walk_test_mark(
                call.data["device_id"], call.data["result"], call.data.get("note")
            )
        )

    async def wt_stop(call: ServiceCall) -> ServiceResponse:
        return await _run(_manager(hass).async_walk_test_stop(cancel=call.data["cancel"]))

    async def replace_device(call: ServiceCall) -> None:
        manager = _manager(hass)
        device_id = call.data["device_id"]
        try:
            manager.device(device_id)
        except ValueError as err:
            raise HomeAssistantError(str(err)) from err
        sub = manager.entry.subentries[device_id]
        data = {**dict(sub.data), CONF_INSTALLED: call.data[CONF_INSTALLED].isoformat()}
        if CONF_MANUFACTURED in call.data:
            data[CONF_MANUFACTURED] = call.data[CONF_MANUFACTURED].isoformat()
        else:
            data.pop(CONF_MANUFACTURED, None)
        hass.config_entries.async_update_subentry(manager.entry, sub, data=data)
        await manager.async_register_test(device_id, "passed", ORIGIN_MANUAL, "Equipo sustituido")

    async def snooze(call: ServiceCall) -> None:
        await _run(_manager(hass).async_snooze(call.data["device_id"], call.data["days"]))

    async def get_report(call: ServiceCall) -> ServiceResponse:
        try:
            return _manager(hass).report(call.data.get("session_id"))
        except ValueError as err:
            raise HomeAssistantError(str(err)) from err

    hass.services.async_register(DOMAIN, SERVICE_REGISTER_TEST, register_test, schema=REGISTER_SCHEMA)
    hass.services.async_register(
        DOMAIN, SERVICE_WT_START, wt_start, schema=WT_START_SCHEMA, supports_response=SupportsResponse.OPTIONAL
    )
    hass.services.async_register(DOMAIN, SERVICE_WT_MARK, wt_mark, schema=WT_MARK_SCHEMA)
    hass.services.async_register(
        DOMAIN, SERVICE_WT_STOP, wt_stop, schema=WT_STOP_SCHEMA, supports_response=SupportsResponse.OPTIONAL
    )
    hass.services.async_register(DOMAIN, SERVICE_REPLACE_DEVICE, replace_device, schema=REPLACE_SCHEMA)
    hass.services.async_register(DOMAIN, SERVICE_SNOOZE, snooze, schema=SNOOZE_SCHEMA)
    hass.services.async_register(
        DOMAIN, SERVICE_GET_REPORT, get_report, schema=REPORT_SCHEMA, supports_response=SupportsResponse.ONLY
    )

