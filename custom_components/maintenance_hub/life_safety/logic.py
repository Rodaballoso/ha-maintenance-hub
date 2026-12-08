"""Pure logic for the life safety module: dates, device state and walk test sessions.

Nothing here touches Home Assistant, so it can be tested with plain pytest.
"""

from __future__ import annotations

import calendar
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from typing import Any

from .const import (
    BATTERY_LOW_PERCENT,
    CONF_INSTALLED,
    CONF_INTERVAL,
    CONF_LIFETIME,
    CONF_MANUFACTURED,
    ITEM_FAILED,
    ITEM_NO_RETURN,
    ITEM_NOT_TESTED,
    ITEM_PASSED,
    ITEM_PENDING,
    ITEM_SKIPPED,
    ITEM_TRIGGERED,
    OPT_DUE_SOON_DAYS,
    OPT_EOL_WARNING_DAYS,
    OPT_TEST_INTERVAL_DAYS,
    STATE_BATTERY_LOW,
    STATE_DUE_SOON,
    STATE_EOL_SOON,
    STATE_EXPIRED,
    STATE_OK,
    STATE_OVERDUE,
    STATE_UNAVAILABLE,
    WT_CANCELLED,
    WT_COMPLETED,
    WT_RUNNING,
    WT_TIMED_OUT,
)


def parse_day(value: str | None) -> date | None:
    """Parse 'YYYY-MM-DD' or 'YYYY-MM' (first day of the month)."""
    if not value:
        return None
    if len(value) == 7:
        value = f"{value}-01"
    return date.fromisoformat(value[:10])


def add_years(day: date, years: int) -> date:
    """Add whole years, moving 29 February to 28 February when needed."""
    year = day.year + years
    last = calendar.monthrange(year, day.month)[1]
    return date(year, day.month, min(day.day, last))


def expiry_date(device: dict[str, Any]) -> date | None:
    """End of service life: from manufacture date if known, else installation date."""
    lifetime = device.get(CONF_LIFETIME)
    if not lifetime:
        return None
    start = parse_day(device.get(CONF_MANUFACTURED)) or parse_day(device.get(CONF_INSTALLED))
    if start is None:
        return None
    return add_years(start, int(lifetime))


def interval_days(device: dict[str, Any], options: dict[str, Any]) -> int:
    """Test interval: the device's own value, else the global option."""
    return int(device.get(CONF_INTERVAL) or options[OPT_TEST_INTERVAL_DAYS])


def device_status(
    device: dict[str, Any],
    options: dict[str, Any],
    today: date,
    last_test: date | None,
    battery: float | None = None,
    available: bool = True,
    snoozed_until: date | None = None,
) -> dict[str, Any]:
    """Compute dates and the single state of one device.

    The test clock starts at the last passed test, or at the installation date.
    """
    start = last_test or parse_day(device.get(CONF_INSTALLED)) or today
    next_test = start + timedelta(days=interval_days(device, options))
    days_to_test = (next_test - today).days

    expires = expiry_date(device)
    days_to_expiry = (expires - today).days if expires else None
    life_used = None
    if expires:
        begin = parse_day(device.get(CONF_MANUFACTURED)) or parse_day(device.get(CONF_INSTALLED))
        total = (expires - begin).days if begin else 0
        if total > 0:
            life_used = max(0, min(100, round((today - begin).days * 100 / total)))

    snoozed = snoozed_until is not None and snoozed_until >= today

    if days_to_expiry is not None and days_to_expiry <= 0:
        state = STATE_EXPIRED
    elif days_to_test < 0 and not snoozed:
        state = STATE_OVERDUE
    elif not available:
        state = STATE_UNAVAILABLE
    elif battery is not None and battery < BATTERY_LOW_PERCENT:
        state = STATE_BATTERY_LOW
    elif days_to_expiry is not None and days_to_expiry <= options[OPT_EOL_WARNING_DAYS]:
        state = STATE_EOL_SOON
    elif days_to_test <= options[OPT_DUE_SOON_DAYS] or snoozed:
        state = STATE_DUE_SOON
    else:
        state = STATE_OK

    return {
        "state": state,
        "next_test": next_test,
        "days_to_test": days_to_test,
        "expires": expires,
        "days_to_expiry": days_to_expiry,
        "life_used_pct": life_used,
        "snoozed": snoozed,
    }


def summary(states: list[str]) -> dict[str, Any]:
    """Counters for the overview card and the compliance percentage.

    A device is compliant unless it is overdue, expired or not reporting.
    """
    total = len(states)
    bad = sum(1 for s in states if s in (STATE_OVERDUE, STATE_EXPIRED, STATE_UNAVAILABLE))
    return {
        "total": total,
        "compliance": round((total - bad) * 100 / total) if total else 100,
        "ok": sum(1 for s in states if s in (STATE_OK, STATE_BATTERY_LOW)),
        "due_soon": states.count(STATE_DUE_SOON),
        "overdue": states.count(STATE_OVERDUE),
        "end_of_life": states.count(STATE_EOL_SOON) + states.count(STATE_EXPIRED),
        "unavailable": states.count(STATE_UNAVAILABLE),
    }


@dataclass
class WalkTestSession:
    """One walk test: devices are pending until their signal arrives."""

    session_id: str
    started: datetime
    timeout: timedelta
    device_ids: list[str]
    label: str = ""
    state: str = WT_RUNNING
    ended: datetime | None = None
    items: dict[str, dict[str, Any]] = field(default_factory=dict)

    def __post_init__(self) -> None:
        for device_id in self.device_ids:
            self.items.setdefault(device_id, {"state": ITEM_PENDING, "seconds": None, "note": None})

    @property
    def deadline(self) -> datetime:
        return self.started + self.timeout

    def _seconds(self, now: datetime) -> int:
        return int((now - self.started).total_seconds())

    def on_active(self, device_id: str, now: datetime) -> bool:
        """The device's signal turned on. Returns True if its item changed."""
        item = self.items.get(device_id)
        if self.state != WT_RUNNING or item is None or item["state"] != ITEM_PENDING:
            return False
        item["state"] = ITEM_TRIGGERED
        item["seconds"] = self._seconds(now)
        return True

    def on_rest(self, device_id: str, now: datetime) -> bool:
        """The device returned to rest after being triggered: test passed."""
        item = self.items.get(device_id)
        if self.state != WT_RUNNING or item is None or item["state"] != ITEM_TRIGGERED:
            return False
        item["state"] = ITEM_PASSED
        return True

    def mark(self, device_id: str, result: str, note: str | None = None) -> None:
        """Mark a device by hand: passed, failed or skipped."""
        if device_id not in self.items:
            raise ValueError(f"Device '{device_id}' is not in this walk test")
        self.items[device_id]["state"] = {
            "passed": ITEM_PASSED,
            "failed": ITEM_FAILED,
            "skipped": ITEM_SKIPPED,
        }[result]
        self.items[device_id]["note"] = note

    @property
    def all_done(self) -> bool:
        return all(i["state"] in (ITEM_PASSED, ITEM_FAILED, ITEM_SKIPPED) for i in self.items.values())

    def finish(self, now: datetime, cancelled: bool = False, timed_out: bool = False) -> None:
        """Close the session. Pending devices become 'not tested'; triggered ones 'no return'."""
        for item in self.items.values():
            if item["state"] == ITEM_PENDING:
                item["state"] = ITEM_NOT_TESTED
            elif item["state"] == ITEM_TRIGGERED:
                item["state"] = ITEM_NO_RETURN
        self.ended = now
        self.state = WT_CANCELLED if cancelled else WT_TIMED_OUT if timed_out else WT_COMPLETED

    def counts(self) -> dict[str, int]:
        result = {key: 0 for key in (ITEM_PENDING, ITEM_TRIGGERED, ITEM_PASSED, ITEM_NO_RETURN,
                                     ITEM_FAILED, ITEM_SKIPPED, ITEM_NOT_TESTED)}
        for item in self.items.values():
            result[item["state"]] += 1
        return result

    def progress(self) -> int:
        """Percentage of devices with a final or triggered result."""
        if not self.items:
            return 0
        done = sum(1 for i in self.items.values() if i["state"] != ITEM_PENDING)
        return round(done * 100 / len(self.items))

    def to_dict(self) -> dict[str, Any]:
        return {
            "session_id": self.session_id,
            "label": self.label,
            "state": self.state,
            "started": self.started.isoformat(),
            "ended": self.ended.isoformat() if self.ended else None,
            "timeout_s": int(self.timeout.total_seconds()),
            "items": self.items,
            "counts": self.counts(),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> WalkTestSession:
        session = cls(
            session_id=data["session_id"],
            started=datetime.fromisoformat(data["started"]),
            timeout=timedelta(seconds=data["timeout_s"]),
            device_ids=list(data["items"]),
            label=data.get("label", ""),
            state=data["state"],
            ended=datetime.fromisoformat(data["ended"]) if data.get("ended") else None,
            items=data["items"],
        )
        return session
