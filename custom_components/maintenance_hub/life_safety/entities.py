"""Entities of the life safety module, created by the integration's platform files."""

from __future__ import annotations

from datetime import date, datetime, timedelta
from typing import Any

from homeassistant.components.button import ButtonEntity
from homeassistant.components.calendar import CalendarEntity, CalendarEvent
from homeassistant.components.event import EventEntity
from homeassistant.components.sensor import SensorDeviceClass, SensorEntity, SensorStateClass
from homeassistant.components.switch import SwitchEntity
from homeassistant.const import PERCENTAGE, EntityCategory
from homeassistant.core import Event, HomeAssistant, callback
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.util import dt as dt_util

from ..const import DOMAIN
from .const import (
    CONF_NAME,
    CONF_TYPE,
    DEVICE_STATES,
    DEVICE_TYPES,
    EVENT_TEST_RECORDED,
    ORIGIN_MANUAL,
    RESULT_PASSED,
    RESULTS,
    SIGNAL_SAFETY_UPDATED,
    WT_IDLE,
    WT_STATES,
)
from .manager import SafetyManager

HUB_ID = "life_safety"
_ONE_DAY = timedelta(days=1)


def hub_device_info() -> DeviceInfo:
    return DeviceInfo(identifiers={(DOMAIN, HUB_ID)}, name="Nodara · Seguridad", model="Life safety")


class _Base:
    """Shared behaviour: no polling, refresh on the module's signal."""

    _attr_has_entity_name = True
    _attr_should_poll = False

    async def async_added_to_hass(self) -> None:
        self.async_on_remove(
            async_dispatcher_connect(self.hass, SIGNAL_SAFETY_UPDATED, self._handle_update)
        )

    @callback
    def _handle_update(self) -> None:
        self.async_write_ha_state()


class SafetyDeviceEntity(_Base):
    """One entity bound to one safety device (a subentry and a HA device)."""

    def __init__(self, manager: SafetyManager, device_id: str, key: str) -> None:
        self._manager = manager
        self._device_id = device_id
        device = manager.device(device_id)
        self._attr_translation_key = f"safety_{key}"
        self._attr_unique_id = f"{DOMAIN}_safety_{device_id}_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, device_id)},
            name=device[CONF_NAME],
            model=f"Safety · {device[CONF_TYPE]}",
            via_device=(DOMAIN, HUB_ID),
        )

    @property
    def _status(self) -> dict[str, Any]:
        return self._manager.status(self._device_id)

    @property
    def available(self) -> bool:
        return self._device_id in self._manager.devices()


class SafetyStatusSensor(SafetyDeviceEntity, SensorEntity):
    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = DEVICE_STATES

    def __init__(self, manager: SafetyManager, device_id: str) -> None:
        super().__init__(manager, device_id, "status")
        self._attr_icon = DEVICE_TYPES.get(manager.device(device_id)[CONF_TYPE], {}).get("icon")

    @property
    def native_value(self) -> str:
        return self._status["state"]

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        status = self._status
        device = self._manager.device(self._device_id)
        battery = self._manager.battery(device)
        return {
            "device_id": self._device_id,
            "device_name": device[CONF_NAME],
            "device_type": device[CONF_TYPE],
            "source_entity": device["entity_id"],
            "battery": battery,
            "last_seen": status["last_seen"].isoformat() if status["last_seen"] else None,
            "installed": device.get("installed"),
            "next_test": status["next_test"].isoformat(),
            "expires": status["expires"].isoformat() if status["expires"] else None,
            "days_to_test": status["days_to_test"],
            "days_to_expiry": status["days_to_expiry"],
            "life_used_pct": status["life_used_pct"],
            "snoozed": status["snoozed"],
            "history": self._manager.history.get(self._device_id, [])[:5],
        }


class SafetyLastTestSensor(SafetyDeviceEntity, SensorEntity):
    _attr_device_class = SensorDeviceClass.TIMESTAMP

    def __init__(self, manager: SafetyManager, device_id: str) -> None:
        super().__init__(manager, device_id, "last_test")

    @property
    def native_value(self) -> datetime | None:
        last = self._manager.last_test(self._device_id, passed_only=False)
        return datetime.fromisoformat(last["date"]) if last else None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        last = self._manager.last_test(self._device_id, passed_only=False) or {}
        return {"result": last.get("result"), "origin": last.get("origin"), "note": last.get("note")}


class SafetyNextTestSensor(SafetyDeviceEntity, SensorEntity):
    _attr_device_class = SensorDeviceClass.DATE

    def __init__(self, manager: SafetyManager, device_id: str) -> None:
        super().__init__(manager, device_id, "next_test")

    @property
    def native_value(self) -> date:
        return self._status["next_test"]


class SafetyExpirySensor(SafetyDeviceEntity, SensorEntity):
    _attr_device_class = SensorDeviceClass.DATE

    def __init__(self, manager: SafetyManager, device_id: str) -> None:
        super().__init__(manager, device_id, "expiry")

    @property
    def native_value(self) -> date | None:
        return self._status["expires"]

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        return {"life_used_pct": self._status["life_used_pct"]}


class SafetyRegisterButton(SafetyDeviceEntity, ButtonEntity):
    _attr_icon = "mdi:clipboard-check-outline"

    def __init__(self, manager: SafetyManager, device_id: str) -> None:
        super().__init__(manager, device_id, "register_test")

    async def async_press(self) -> None:
        user_id = self._context.user_id if self._context else None
        await self._manager.async_register_test(
            self._device_id, RESULT_PASSED, ORIGIN_MANUAL, user_id=user_id
        )


class SafetyTestEvent(SafetyDeviceEntity, EventEntity):
    _attr_event_types = list(RESULTS)

    def __init__(self, manager: SafetyManager, device_id: str) -> None:
        super().__init__(manager, device_id, "test")

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()

        @callback
        def _recorded(event: Event) -> None:
            if event.data.get("device_id") == self._device_id:
                self._trigger_event(event.data["result"], {"origin": event.data.get("origin")})
                self.async_write_ha_state()

        self.async_on_remove(self.hass.bus.async_listen(EVENT_TEST_RECORDED, _recorded))


def device_sensors(manager: SafetyManager, device_id: str) -> list[SensorEntity]:
    return [
        SafetyStatusSensor(manager, device_id),
        SafetyLastTestSensor(manager, device_id),
        SafetyNextTestSensor(manager, device_id),
        SafetyExpirySensor(manager, device_id),
    ]


# ----- module-wide entities (one set, on the hub device) ----------------------


class SafetyHubEntity(_Base):
    def __init__(self, manager: SafetyManager, key: str) -> None:
        self._manager = manager
        self._attr_translation_key = f"safety_{key}"
        self._attr_unique_id = f"{DOMAIN}_safety_{key}"
        self._attr_device_info = hub_device_info()


class SafetyComplianceSensor(SafetyHubEntity, SensorEntity):
    _attr_native_unit_of_measurement = PERCENTAGE
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_icon = "mdi:shield-check"

    def __init__(self, manager: SafetyManager) -> None:
        super().__init__(manager, "compliance")

    @property
    def native_value(self) -> int:
        return self._manager.overview()["compliance"]

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        overview = self._manager.overview()
        return {k: v for k, v in overview.items() if k not in ("compliance", "pending")}


class SafetyPendingSensor(SafetyHubEntity, SensorEntity):
    _attr_icon = "mdi:clipboard-alert-outline"

    def __init__(self, manager: SafetyManager) -> None:
        super().__init__(manager, "pending")

    @property
    def native_value(self) -> int:
        return len(self._manager.overview()["pending"])

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        return {"devices": self._manager.overview()["pending"]}


class SafetyWalkTestSensor(SafetyHubEntity, SensorEntity):
    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = WT_STATES
    _attr_icon = "mdi:walk"

    def __init__(self, manager: SafetyManager) -> None:
        super().__init__(manager, "walk_test")

    @property
    def native_value(self) -> str:
        session = self._manager.session
        return session.state if session else WT_IDLE

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        session = self._manager.session
        if session is None:
            return {}
        names = {k: v[CONF_NAME] for k, v in self._manager.devices().items()}
        return {
            **session.to_dict(),
            "deadline": session.deadline.isoformat(),
            "names": {k: names.get(k, k) for k in session.items},
        }


class SafetyWalkTestProgressSensor(SafetyHubEntity, SensorEntity):
    _attr_native_unit_of_measurement = PERCENTAGE
    _attr_icon = "mdi:progress-check"

    def __init__(self, manager: SafetyManager) -> None:
        super().__init__(manager, "walk_test_progress")

    @property
    def native_value(self) -> int | None:
        session = self._manager.session
        return session.progress() if session else None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        session = self._manager.session
        return session.counts() if session else {}


class SafetyMaintenanceSwitch(SafetyHubEntity, SwitchEntity):
    """On during a walk test, or when turned on by hand. Automations should check it."""

    _attr_icon = "mdi:wrench-clock"
    _attr_entity_category = EntityCategory.CONFIG

    def __init__(self, manager: SafetyManager) -> None:
        super().__init__(manager, "maintenance_mode")

    @property
    def is_on(self) -> bool:
        return self._manager.maintenance_mode

    async def async_turn_on(self, **kwargs: Any) -> None:
        self._manager.manual_maintenance_mode = True
        self._manager.async_refresh()

    async def async_turn_off(self, **kwargs: Any) -> None:
        self._manager.manual_maintenance_mode = False
        self._manager.async_refresh()


class SafetyCalendar(SafetyHubEntity, CalendarEntity):
    """Next test and end of service life of every device, as all-day events."""

    def __init__(self, manager: SafetyManager) -> None:
        super().__init__(manager, "calendar")

    def _events(self) -> list[CalendarEvent]:
        events = []
        for device_id, device in self._manager.devices().items():
            status = self._manager.status(device_id)
            day = status["next_test"]
            events.append(CalendarEvent(start=day, end=day + _ONE_DAY,
                                        summary=f"Prueba · {device[CONF_NAME]}", uid=f"{device_id}_test"))
            if status["expires"]:
                day = status["expires"]
                events.append(CalendarEvent(start=day, end=day + _ONE_DAY,
                                            summary=f"Caducidad · {device[CONF_NAME]}", uid=f"{device_id}_eol"))
        return sorted(events, key=lambda e: e.start)

    @property
    def event(self) -> CalendarEvent | None:
        today = dt_util.now().date()
        upcoming = [e for e in self._events() if e.end > today]
        return upcoming[0] if upcoming else None

    async def async_get_events(
        self, hass: HomeAssistant, start_date: datetime, end_date: datetime
    ) -> list[CalendarEvent]:
        start, end = start_date.date(), end_date.date()
        return [e for e in self._events() if e.start <= end and e.end > start]




def hub_sensors(manager: SafetyManager) -> list[SensorEntity]:
    return [
        SafetyComplianceSensor(manager),
        SafetyPendingSensor(manager),
        SafetyWalkTestSensor(manager),
        SafetyWalkTestProgressSensor(manager),
    ]
