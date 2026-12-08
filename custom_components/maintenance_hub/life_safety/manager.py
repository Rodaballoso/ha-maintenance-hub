"""Binds the life safety logic to Home Assistant: storage, listeners, repairs and events."""

from __future__ import annotations

from datetime import date, datetime, timedelta
import logging
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import STATE_ON, STATE_UNAVAILABLE, STATE_UNKNOWN
from homeassistant.core import CALLBACK_TYPE, Event, EventStateChangedData, HomeAssistant, callback
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.helpers.event import async_call_later, async_track_state_change_event
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util
from homeassistant.util import ulid as ulid_util

from ..const import DOMAIN
from .const import (
    CONF_BATTERY_ENTITY,
    CONF_ENTITY,
    CONF_NAME,
    CONF_TEST_ENTITY,
    CONF_TYPE,
    DEFAULT_OPTIONS,
    EVENT_EOL_SOON,
    EVENT_TEST_DUE,
    EVENT_TEST_OVERDUE,
    EVENT_TEST_RECORDED,
    EVENT_WT_COMPLETED,
    EVENT_WT_DEVICE,
    EVENT_WT_STARTED,
    ITEM_FAILED,
    ITEM_NO_RETURN,
    ITEM_PASSED,
    MAX_HISTORY_PER_DEVICE,
    MAX_SESSIONS,
    OPT_EOL_WARNING_DAYS,
    OPT_OVERDUE_GRACE_DAYS,
    OPT_STALE_HOURS,
    OPT_WALK_TEST_TIMEOUT_MIN,
    ORIGIN_AUTO,
    ORIGIN_MANUAL,
    ORIGIN_WALK_TEST,
    RESULT_FAILED,
    RESULT_PASSED,
    SIGNAL_SAFETY_UPDATED,
    STATE_DUE_SOON,
    STATE_EOL_SOON,
    STATE_EXPIRED,
    STATE_OVERDUE,
    STORAGE_KEY_SAFETY,
    STORAGE_VERSION_SAFETY,
    SUBENTRY_SAFETY,
    WT_RUNNING,
)
from .logic import WalkTestSession, device_status, summary

_LOGGER = logging.getLogger(__name__)

# Types whose own test (pressing the test button, wetting the probe) is recorded
# automatically outside a walk test. Contacts and motion sensors change state all
# day, so they only count as tested inside a walk test.
AUTO_TEST_TYPES = {"smoke", "co", "heat", "gas", "water_leak", "panic", "siren"}


class SafetyManager:
    """State, history and walk tests for every safety device of the entry."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        self.hass = hass
        self.entry = entry
        self._store: Store = Store(hass, STORAGE_VERSION_SAFETY, STORAGE_KEY_SAFETY)
        # device_id -> list of test records, newest first
        self.history: dict[str, list[dict[str, Any]]] = {}
        self.snoozes: dict[str, str] = {}
        self.sessions: list[dict[str, Any]] = []
        self.session: WalkTestSession | None = None
        self.manual_maintenance_mode = False
        self._unsubs: list[CALLBACK_TYPE] = []
        self._timeout_unsub: CALLBACK_TYPE | None = None
        self._fired: set[tuple[str, str, str]] = set()

    # ----- setup -------------------------------------------------------------

    @property
    def options(self) -> dict[str, Any]:
        return {**DEFAULT_OPTIONS, **self.entry.options}

    async def async_load(self) -> None:
        data = await self._store.async_load() or {}
        self.history = data.get("history", {})
        self.snoozes = data.get("snoozes", {})
        self.sessions = data.get("sessions", [])
        valid = set(self.device_ids())
        self.history = {k: v for k, v in self.history.items() if k in valid}
        # A session left running by a restart is closed as cancelled.
        for session in self.sessions:
            if session["state"] == WT_RUNNING:
                restored = WalkTestSession.from_dict(session)
                restored.finish(dt_util.now(), cancelled=True)
                session.update(restored.to_dict())

    async def _async_save(self) -> None:
        await self._store.async_save(
            {"history": self.history, "snoozes": self.snoozes, "sessions": self.sessions}
        )

    @callback
    def async_start(self) -> None:
        """Listen to the devices' entities."""
        entity_ids: list[str] = []
        for device in self.devices().values():
            entity_ids.append(device[CONF_ENTITY])
            if device.get(CONF_TEST_ENTITY):
                entity_ids.append(device[CONF_TEST_ENTITY])
        if entity_ids:
            self._unsubs.append(
                async_track_state_change_event(self.hass, entity_ids, self._handle_state)
            )
        self.async_check()

    @callback
    def async_stop(self) -> None:
        for unsub in self._unsubs:
            unsub()
        self._unsubs.clear()
        if self._timeout_unsub:
            self._timeout_unsub()
            self._timeout_unsub = None

    # ----- devices and state -------------------------------------------------

    def devices(self) -> dict[str, dict[str, Any]]:
        return {
            sub_id: dict(sub.data)
            for sub_id, sub in self.entry.subentries.items()
            if sub.subentry_type == SUBENTRY_SAFETY
        }

    def device_ids(self) -> list[str]:
        return list(self.devices())

    def device(self, device_id: str) -> dict[str, Any]:
        device = self.devices().get(device_id)
        if device is None:
            raise ValueError(f"Unknown safety device '{device_id}'")
        return device

    def last_test(self, device_id: str, passed_only: bool = True) -> dict[str, Any] | None:
        for record in self.history.get(device_id, []):
            if not passed_only or record["result"] == RESULT_PASSED:
                return record
        return None

    def battery(self, device: dict[str, Any]) -> float | None:
        entity_id = device.get(CONF_BATTERY_ENTITY)
        state = self.hass.states.get(entity_id) if entity_id else None
        try:
            return float(state.state) if state else None
        except ValueError:
            return None

    def _available(self, device: dict[str, Any]) -> tuple[bool, datetime | None]:
        """A device is available if its entity reports and has done so recently."""
        state = self.hass.states.get(device[CONF_ENTITY])
        if state is None or state.state in (STATE_UNAVAILABLE, STATE_UNKNOWN):
            return False, None
        last = state.last_reported
        stale = dt_util.utcnow() - last > timedelta(hours=self.options[OPT_STALE_HOURS])
        # Battery devices that only report on change look stale; only flag it
        # when the entity also has no battery reading that is newer.
        return (not stale) or self.battery(device) is not None, last

    def status(self, device_id: str) -> dict[str, Any]:
        device = self.device(device_id)
        last = self.last_test(device_id)
        available, last_seen = self._available(device)
        snooze = self.snoozes.get(device_id)
        result = device_status(
            device,
            self.options,
            dt_util.now().date(),
            date.fromisoformat(last["date"][:10]) if last else None,
            battery=self.battery(device),
            available=available,
            snoozed_until=date.fromisoformat(snooze) if snooze else None,
        )
        result["last_test"] = last
        result["last_seen"] = last_seen
        return result

    def overview(self) -> dict[str, Any]:
        statuses = {device_id: self.status(device_id) for device_id in self.device_ids()}
        result = summary([s["state"] for s in statuses.values()])
        order = {STATE_EXPIRED: 0, STATE_OVERDUE: 1, "unavailable": 2, "battery_low": 3,
                 STATE_EOL_SOON: 4, STATE_DUE_SOON: 5}
        devices = self.devices()
        pending = [
            {
                "device_id": device_id,
                "name": devices[device_id][CONF_NAME],
                "type": devices[device_id][CONF_TYPE],
                "state": status["state"],
                "next_test": status["next_test"].isoformat(),
                "days_to_test": status["days_to_test"],
            }
            for device_id, status in statuses.items()
            if status["state"] in order
        ]
        pending.sort(key=lambda p: (order[p["state"]], p["days_to_test"]))
        result["pending"] = pending
        return result

    # ----- tests -------------------------------------------------------------

    async def async_register_test(
        self,
        device_id: str,
        result: str,
        origin: str = ORIGIN_MANUAL,
        note: str | None = None,
        when: datetime | None = None,
        user_id: str | None = None,
    ) -> None:
        self.device(device_id)
        when = when or dt_util.now()
        records = self.history.setdefault(device_id, [])
        records.insert(
            0,
            {"date": when.isoformat(), "result": result, "origin": origin, "note": note, "user_id": user_id},
        )
        records.sort(key=lambda r: r["date"], reverse=True)
        del records[MAX_HISTORY_PER_DEVICE:]
        if result == RESULT_PASSED:
            self.snoozes.pop(device_id, None)
            for kind in ("overdue", "expired", "failed"):
                ir.async_delete_issue(self.hass, DOMAIN, f"safety_{kind}_{device_id}")
        elif result == RESULT_FAILED:
            self._create_issue("failed", device_id)
        await self._async_save()
        self.hass.bus.async_fire(
            EVENT_TEST_RECORDED,
            {"device_id": device_id, "name": self.device(device_id)[CONF_NAME], "result": result, "origin": origin},
        )
        self.async_refresh()

    async def async_snooze(self, device_id: str, days: int) -> None:
        self.device(device_id)
        self.snoozes[device_id] = (dt_util.now().date() + timedelta(days=days)).isoformat()
        ir.async_delete_issue(self.hass, DOMAIN, f"safety_overdue_{device_id}")
        await self._async_save()
        self.async_refresh()

    @callback
    def _handle_state(self, event: Event[EventStateChangedData]) -> None:
        new = event.data["new_state"]
        old = event.data["old_state"]
        if new is None:
            return
        entity_id = event.data["entity_id"]
        now = dt_util.now()
        for device_id, device in self.devices().items():
            if entity_id not in (device[CONF_ENTITY], device.get(CONF_TEST_ENTITY)):
                continue
            turned_on = new.state == STATE_ON and (old is None or old.state != STATE_ON)
            turned_off = old is not None and old.state == STATE_ON and new.state != STATE_ON
            if self.session and self.session.state == WT_RUNNING and device_id in self.session.items:
                changed = (turned_on and self.session.on_active(device_id, now)) or (
                    turned_off and self.session.on_rest(device_id, now)
                )
                if changed:
                    self._session_changed(device_id)
            elif turned_on and device[CONF_TYPE] in AUTO_TEST_TYPES:
                self.hass.async_create_task(
                    self.async_register_test(device_id, RESULT_PASSED, ORIGIN_AUTO)
                )

    # ----- walk test ---------------------------------------------------------

    @property
    def maintenance_mode(self) -> bool:
        return self.manual_maintenance_mode or (
            self.session is not None and self.session.state == WT_RUNNING
        )

    async def async_walk_test_start(
        self,
        device_ids: list[str] | None = None,
        areas: list[str] | None = None,
        types: list[str] | None = None,
        timeout_min: int | None = None,
        label: str = "",
    ) -> WalkTestSession:
        if self.session and self.session.state == WT_RUNNING:
            raise ValueError("A walk test is already running")
        selected = self._select_devices(device_ids, areas, types)
        if not selected:
            raise ValueError("No safety devices match the selection")
        now = dt_util.now()
        timeout = timedelta(minutes=timeout_min or self.options[OPT_WALK_TEST_TIMEOUT_MIN])
        self.session = WalkTestSession(
            session_id=ulid_util.ulid_now(), started=now, timeout=timeout,
            device_ids=selected, label=label,
        )
        self._timeout_unsub = async_call_later(self.hass, timeout, self._handle_timeout)
        self.hass.bus.async_fire(
            EVENT_WT_STARTED, {"session_id": self.session.session_id, "device_ids": selected}
        )
        self.async_refresh()
        return self.session

    def _select_devices(self, device_ids, areas, types) -> list[str]:
        from homeassistant.helpers import entity_registry as er

        registry = er.async_get(self.hass)
        result = []
        for device_id, device in self.devices().items():
            if device_ids and device_id not in device_ids:
                continue
            if types and device[CONF_TYPE] not in types:
                continue
            if areas:
                entry = registry.async_get(device[CONF_ENTITY])
                area = entry.area_id if entry else None
                if area is None and entry and entry.device_id:
                    from homeassistant.helpers import device_registry as dr

                    dev = dr.async_get(self.hass).async_get(entry.device_id)
                    area = dev.area_id if dev else None
                if area not in areas:
                    continue
            result.append(device_id)
        return result

    async def async_walk_test_mark(self, device_id: str, result: str, note: str | None = None) -> None:
        if not self.session or self.session.state != WT_RUNNING:
            raise ValueError("No walk test is running")
        self.session.mark(device_id, result, note)
        self._session_changed(device_id)

    @callback
    def _session_changed(self, device_id: str) -> None:
        session = self.session
        assert session is not None
        item = session.items[device_id]
        self.hass.bus.async_fire(
            EVENT_WT_DEVICE,
            {"session_id": session.session_id, "device_id": device_id,
             "result": item["state"], "seconds": item["seconds"]},
        )
        if session.all_done:
            self.hass.async_create_task(self.async_walk_test_stop())
        self.async_refresh()

    @callback
    def _handle_timeout(self, _now) -> None:
        self._timeout_unsub = None
        self.hass.async_create_task(self.async_walk_test_stop(timed_out=True))

    async def async_walk_test_stop(self, cancel: bool = False, timed_out: bool = False) -> dict[str, Any]:
        session = self.session
        if not session or session.state != WT_RUNNING:
            raise ValueError("No walk test is running")
        if self._timeout_unsub:
            self._timeout_unsub()
            self._timeout_unsub = None
        session.finish(dt_util.now(), cancelled=cancel, timed_out=timed_out)
        if not cancel:
            for device_id, item in session.items.items():
                if item["state"] == ITEM_PASSED:
                    await self.async_register_test(device_id, RESULT_PASSED, ORIGIN_WALK_TEST)
                elif item["state"] in (ITEM_FAILED, ITEM_NO_RETURN):
                    note = item["note"] or ("no return to rest" if item["state"] == ITEM_NO_RETURN else None)
                    await self.async_register_test(device_id, RESULT_FAILED, ORIGIN_WALK_TEST, note)
        report = session.to_dict()
        self.sessions.insert(0, report)
        del self.sessions[MAX_SESSIONS:]
        await self._async_save()
        counts = session.counts()
        self.hass.bus.async_fire(
            EVENT_WT_COMPLETED,
            {"session_id": session.session_id, "state": session.state,
             "passed": counts[ITEM_PASSED], "failed": counts[ITEM_FAILED] + counts[ITEM_NO_RETURN],
             "not_tested": counts["not_tested"]},
        )
        self.async_refresh()
        return report

    def report(self, session_id: str | None = None) -> dict[str, Any]:
        """Return a stored session (the last one by default), with device names."""
        source = [self.session.to_dict()] if self.session else []
        source += self.sessions
        for session in source:
            if session_id in (None, session["session_id"]):
                names = {k: v[CONF_NAME] for k, v in self.devices().items()}
                return {**session, "names": {k: names.get(k, k) for k in session["items"]}}
        raise ValueError("No walk test report found")

    # ----- periodic check: events and repairs --------------------------------

    def _create_issue(self, kind: str, device_id: str, **placeholders: Any) -> None:
        ir.async_create_issue(
            self.hass, DOMAIN, f"safety_{kind}_{device_id}",
            is_fixable=False,
            severity=ir.IssueSeverity.ERROR if kind == "expired" else ir.IssueSeverity.WARNING,
            translation_key=f"safety_{kind}",
            translation_placeholders={"name": self.device(device_id)[CONF_NAME],
                                      **{k: str(v) for k, v in placeholders.items()}},
        )

    def _fire_once(self, event_type: str, device_id: str, data: dict[str, Any]) -> None:
        key = (event_type, device_id, dt_util.now().date().isoformat())
        if key not in self._fired:
            self._fired.add(key)
            self.hass.bus.async_fire(event_type, {"device_id": device_id, **data})

    @callback
    def async_check(self) -> None:
        """Run hourly: fire due/overdue/end-of-life events and sync repairs."""
        grace = self.options[OPT_OVERDUE_GRACE_DAYS]
        for device_id, device in self.devices().items():
            status = self.status(device_id)
            name = device[CONF_NAME]
            if status["days_to_test"] == 0:
                self._fire_once(EVENT_TEST_DUE, device_id, {"name": name, "type": device[CONF_TYPE]})
            if status["state"] == STATE_OVERDUE and -status["days_to_test"] > grace:
                self._fire_once(EVENT_TEST_OVERDUE, device_id,
                                {"name": name, "days_overdue": -status["days_to_test"]})
                self._create_issue("overdue", device_id, days=-status["days_to_test"])
            elif status["state"] != STATE_OVERDUE:
                ir.async_delete_issue(self.hass, DOMAIN, f"safety_overdue_{device_id}")
            if status["state"] == STATE_EXPIRED:
                self._create_issue("expired", device_id)
            else:
                ir.async_delete_issue(self.hass, DOMAIN, f"safety_expired_{device_id}")
            if status["days_to_expiry"] == self.options[OPT_EOL_WARNING_DAYS]:
                self._fire_once(EVENT_EOL_SOON, device_id,
                                {"name": name, "expires": status["expires"].isoformat()})
        self.async_refresh()

    @callback
    def async_refresh(self) -> None:
        async_dispatcher_send(self.hass, SIGNAL_SAFETY_UPDATED)
