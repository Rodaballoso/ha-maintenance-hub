"""Pure logic of the life safety module."""

from datetime import date, datetime, timedelta, timezone

from custom_components.maintenance_hub.life_safety.const import DEFAULT_OPTIONS
from custom_components.maintenance_hub.life_safety.logic import (
    WalkTestSession,
    add_years,
    device_status,
    expiry_date,
    summary,
)

TODAY = date(2026, 12, 8)
SMOKE = {"device_type": "smoke", "installed": "2024-06-15", "manufactured": "2024-03", "lifetime_years": 10}


def test_expiry_from_manufacture_date():
    assert expiry_date(SMOKE) == date(2034, 3, 1)
    assert expiry_date({**SMOKE, "manufactured": None}) == date(2034, 6, 15)
    assert expiry_date({**SMOKE, "lifetime_years": None}) is None
    assert add_years(date(2024, 2, 29), 1) == date(2025, 2, 28)


def test_default_interval_is_90_days():
    status = device_status(SMOKE, DEFAULT_OPTIONS, TODAY, date(2026, 9, 12))
    assert status["next_test"] == date(2026, 12, 11)
    assert status["state"] == "due_soon"
    assert status["life_used_pct"] == 28


def test_device_interval_overrides_global():
    status = device_status({**SMOKE, "test_interval_days": 30}, DEFAULT_OPTIONS, TODAY, date(2026, 11, 1))
    assert status["state"] == "overdue"


def test_state_priority():
    expired = device_status({**SMOKE, "manufactured": "2016-01"}, DEFAULT_OPTIONS, TODAY, TODAY)
    assert expired["state"] == "expired"
    offline = device_status(SMOKE, DEFAULT_OPTIONS, TODAY, TODAY, available=False)
    assert offline["state"] == "unavailable"
    battery = device_status(SMOKE, DEFAULT_OPTIONS, TODAY, TODAY, battery=12)
    assert battery["state"] == "battery_low"
    assert device_status(SMOKE, DEFAULT_OPTIONS, TODAY, TODAY)["state"] == "ok"


def test_snooze_hides_overdue():
    status = device_status(SMOKE, DEFAULT_OPTIONS, TODAY, date(2026, 1, 1), snoozed_until=TODAY + timedelta(days=3))
    assert status["state"] == "due_soon"


def test_summary():
    result = summary(["ok"] * 13 + ["due_soon"] * 2 + ["overdue"])
    assert result["compliance"] == 94
    assert (result["ok"], result["due_soon"], result["overdue"]) == (13, 2, 1)


def test_walk_test_session():
    start = datetime(2026, 12, 8, 10, 0, tzinfo=timezone.utc)
    session = WalkTestSession("s1", start, timedelta(minutes=30), ["door", "pir", "garage", "bath"])
    assert session.on_active("door", start + timedelta(seconds=41))
    assert session.on_rest("door", start + timedelta(seconds=45))
    assert not session.on_rest("pir", start)  # never triggered
    session.on_active("garage", start + timedelta(minutes=2))  # stays open
    session.mark("bath", "skipped")
    assert session.progress() == 75
    session.finish(start + timedelta(minutes=5))
    counts = session.counts()
    assert counts["passed"] == 1 and counts["no_return"] == 1
    assert counts["not_tested"] == 1 and counts["skipped"] == 1
    assert session.items["door"]["seconds"] == 41
    restored = WalkTestSession.from_dict(session.to_dict())
    assert restored.counts() == counts
