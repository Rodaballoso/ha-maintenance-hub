"""Constants for the life safety module (smoke, CO, leaks, intrusion)."""

from __future__ import annotations

# Config subentry type: one per safety device
SUBENTRY_SAFETY = "safety_device"

# Device types and their defaults: (lifetime in years or None, icon, binary_sensor device classes)
DEVICE_TYPES: dict[str, dict] = {
    "smoke": {"lifetime": 10, "icon": "mdi:smoke-detector-variant", "classes": ("smoke",)},
    "co": {"lifetime": 7, "icon": "mdi:molecule-co", "classes": ("carbon_monoxide",)},
    "heat": {"lifetime": 10, "icon": "mdi:fire-alert", "classes": ("heat",)},
    "gas": {"lifetime": 5, "icon": "mdi:gas-cylinder", "classes": ("gas",)},
    "water_leak": {"lifetime": None, "icon": "mdi:water-alert", "classes": ("moisture",)},
    "contact": {
        "lifetime": None,
        "icon": "mdi:door",
        "classes": ("door", "window", "opening", "garage_door"),
    },
    "motion": {"lifetime": None, "icon": "mdi:motion-sensor", "classes": ("motion", "occupancy")},
    "glass_break": {"lifetime": None, "icon": "mdi:window-shutter-alert", "classes": ("vibration",)},
    "siren": {"lifetime": None, "icon": "mdi:alarm-light", "classes": ()},
    "panic": {"lifetime": None, "icon": "mdi:alarm-bell", "classes": ()},
}

# Global options (main config entry options)
OPT_TEST_INTERVAL_DAYS = "safety_test_interval_days"
OPT_DUE_SOON_DAYS = "safety_due_soon_days"
OPT_OVERDUE_GRACE_DAYS = "safety_overdue_grace_days"
OPT_EOL_WARNING_DAYS = "safety_eol_warning_days"
OPT_WALK_TEST_TIMEOUT_MIN = "safety_walk_test_timeout_min"
OPT_STALE_HOURS = "safety_stale_hours"

DEFAULT_OPTIONS = {
    OPT_TEST_INTERVAL_DAYS: 90,
    OPT_DUE_SOON_DAYS: 14,
    OPT_OVERDUE_GRACE_DAYS: 7,
    OPT_EOL_WARNING_DAYS: 90,
    OPT_WALK_TEST_TIMEOUT_MIN: 30,
    OPT_STALE_HOURS: 48,
}

# Device data keys (subentry data)
CONF_NAME = "name"
CONF_TYPE = "device_type"
CONF_ENTITY = "entity_id"
CONF_TEST_ENTITY = "test_entity_id"
CONF_BATTERY_ENTITY = "battery_entity_id"
CONF_INSTALLED = "installed"
CONF_MANUFACTURED = "manufactured"
CONF_LIFETIME = "lifetime_years"
CONF_INTERVAL = "test_interval_days"  # None = follow the global option
CONF_NOTES = "notes"

# Device states, from worst to best. The first that applies wins.
STATE_EXPIRED = "expired"
STATE_OVERDUE = "overdue"
STATE_UNAVAILABLE = "unavailable"
STATE_BATTERY_LOW = "battery_low"
STATE_EOL_SOON = "eol_soon"
STATE_DUE_SOON = "due_soon"
STATE_OK = "ok"
DEVICE_STATES = [
    STATE_EXPIRED,
    STATE_OVERDUE,
    STATE_UNAVAILABLE,
    STATE_BATTERY_LOW,
    STATE_EOL_SOON,
    STATE_DUE_SOON,
    STATE_OK,
]
BATTERY_LOW_PERCENT = 20

# Test results and origins
RESULT_PASSED = "passed"
RESULT_FAILED = "failed"
RESULT_SKIPPED = "skipped"
RESULTS = (RESULT_PASSED, RESULT_FAILED, RESULT_SKIPPED)
ORIGIN_AUTO = "auto"
ORIGIN_MANUAL = "manual"
ORIGIN_WALK_TEST = "walk_test"

# Walk test
WT_IDLE = "idle"
WT_RUNNING = "running"
WT_COMPLETED = "completed"
WT_CANCELLED = "cancelled"
WT_TIMED_OUT = "timed_out"
WT_STATES = [WT_IDLE, WT_RUNNING, WT_COMPLETED, WT_CANCELLED, WT_TIMED_OUT]

ITEM_PENDING = "pending"
ITEM_TRIGGERED = "triggered"  # activated, waiting to return to rest
ITEM_PASSED = "passed"
ITEM_NO_RETURN = "no_return"
ITEM_FAILED = "failed"
ITEM_SKIPPED = "skipped"
ITEM_NOT_TESTED = "not_tested"

MAX_SESSIONS = 20
MAX_HISTORY_PER_DEVICE = 50

# Storage
STORAGE_KEY_SAFETY = "maintenance_hub.life_safety"
STORAGE_VERSION_SAFETY = 1

# Services
SERVICE_REGISTER_TEST = "safety_register_test"
SERVICE_WT_START = "safety_walk_test_start"
SERVICE_WT_MARK = "safety_walk_test_mark"
SERVICE_WT_STOP = "safety_walk_test_stop"
SERVICE_REPLACE_DEVICE = "safety_replace_device"
SERVICE_SNOOZE = "safety_snooze"
SERVICE_GET_REPORT = "safety_get_report"

# Events fired on the bus
EVENT_TEST_DUE = "maintenance_hub_safety_test_due"
EVENT_TEST_OVERDUE = "maintenance_hub_safety_test_overdue"
EVENT_TEST_RECORDED = "maintenance_hub_safety_test_recorded"
EVENT_EOL_SOON = "maintenance_hub_safety_end_of_life_soon"
EVENT_WT_STARTED = "maintenance_hub_safety_walk_test_started"
EVENT_WT_DEVICE = "maintenance_hub_safety_walk_test_device"
EVENT_WT_COMPLETED = "maintenance_hub_safety_walk_test_completed"

SIGNAL_SAFETY_UPDATED = "maintenance_hub_safety_updated"
