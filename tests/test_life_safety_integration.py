"""Life safety module running inside Home Assistant."""

from homeassistant.core import HomeAssistant
from homeassistant.helpers import issue_registry as ir
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.maintenance_hub.const import DOMAIN


def _entry(devices: list[dict]) -> MockConfigEntry:
    return MockConfigEntry(
        domain=DOMAIN,
        title="Nodara Maintenance Hub",
        data={},
        unique_id=DOMAIN,
        subentries_data=[
            {"data": d, "subentry_type": "safety_device", "title": d["name"], "unique_id": None}
            for d in devices
        ],
    )


async def _setup(hass: HomeAssistant, devices: list[dict]) -> MockConfigEntry:
    entry = _entry(devices)
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


SMOKE = {"name": "Humo pasillo", "device_type": "smoke", "entity_id": "binary_sensor.humo",
         "installed": "2026-12-01", "lifetime_years": 10}
DOOR = {"name": "Puerta entrada", "device_type": "contact", "entity_id": "binary_sensor.puerta",
        "installed": "2026-12-01", "lifetime_years": None}


async def test_entities_and_auto_test(hass: HomeAssistant) -> None:
    hass.states.async_set("binary_sensor.humo", "off", {"device_class": "smoke"})
    await _setup(hass, [SMOKE])

    status = hass.states.get("sensor.humo_pasillo_status")
    assert status is not None and status.state == "ok"
    assert hass.states.get("sensor.nodara_seguridad_compliance").state == "100"
    assert hass.states.get("sensor.humo_pasillo_last_test").state == "unknown"

    # Pressing the detector's test button turns the smoke sensor on: a test is logged.
    hass.states.async_set("binary_sensor.humo", "on", {"device_class": "smoke"})
    await hass.async_block_till_done()
    assert hass.states.get("sensor.humo_pasillo_last_test").state != "unknown"
    assert hass.states.get("event.humo_pasillo_test").attributes["event_type"] == "passed"


async def test_door_opening_is_not_a_test(hass: HomeAssistant) -> None:
    hass.states.async_set("binary_sensor.puerta", "off", {"device_class": "door"})
    await _setup(hass, [DOOR])
    hass.states.async_set("binary_sensor.puerta", "on", {"device_class": "door"})
    await hass.async_block_till_done()
    assert hass.states.get("sensor.puerta_entrada_last_test").state == "unknown"


async def test_walk_test(hass: HomeAssistant) -> None:
    hass.states.async_set("binary_sensor.humo", "off", {"device_class": "smoke"})
    hass.states.async_set("binary_sensor.puerta", "off", {"device_class": "door"})
    await _setup(hass, [SMOKE, DOOR])

    response = await hass.services.async_call(
        DOMAIN, "safety_walk_test_start", {"types": ["contact"]}, blocking=True, return_response=True
    )
    assert len(response["device_ids"]) == 1
    await hass.async_block_till_done()
    assert hass.states.get("sensor.nodara_seguridad_walk_test").state == "running"
    assert hass.states.get("switch.nodara_seguridad_maintenance_mode").state == "on"

    hass.states.async_set("binary_sensor.puerta", "on", {"device_class": "door"})
    await hass.async_block_till_done()
    hass.states.async_set("binary_sensor.puerta", "off", {"device_class": "door"})
    await hass.async_block_till_done()

    # The only device passed, so the session closes by itself.
    assert hass.states.get("sensor.nodara_seguridad_walk_test").state == "completed"
    assert hass.states.get("switch.nodara_seguridad_maintenance_mode").state == "off"
    assert hass.states.get("sensor.puerta_entrada_last_test").state != "unknown"
    report = await hass.services.async_call(DOMAIN, "safety_get_report", {}, blocking=True, return_response=True)
    assert report["counts"]["passed"] == 1


async def test_failed_test_opens_repair(hass: HomeAssistant) -> None:
    hass.states.async_set("binary_sensor.humo", "off", {"device_class": "smoke"})
    entry = await _setup(hass, [SMOKE])
    device_id = next(iter(entry.subentries))
    await hass.services.async_call(
        DOMAIN, "safety_register_test", {"device_id": device_id, "result": "failed"}, blocking=True
    )
    issues = ir.async_get(hass)
    assert issues.async_get_issue(DOMAIN, f"safety_failed_{device_id}") is not None
    await hass.services.async_call(DOMAIN, "safety_register_test", {"device_id": device_id}, blocking=True)
    assert issues.async_get_issue(DOMAIN, f"safety_failed_{device_id}") is None


async def test_bulk_add_flow(hass: HomeAssistant) -> None:
    hass.states.async_set("binary_sensor.humo", "off", {"device_class": "smoke", "friendly_name": "Humo salón"})
    hass.states.async_set("binary_sensor.pir", "off", {"device_class": "motion", "friendly_name": "PIR salón"})
    hass.states.async_set("binary_sensor.otro", "off", {"device_class": "power"})
    entry = await _setup(hass, [])

    result = await hass.config_entries.subentries.async_init(
        (entry.entry_id, "safety_device"), context={"source": "user"}
    )
    assert result["type"] == "menu"
    result = await hass.config_entries.subentries.async_configure(result["flow_id"], {"next_step_id": "add_bulk"})
    assert result["step_id"] == "add_bulk"
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], {"entities": ["binary_sensor.humo", "binary_sensor.pir"], "installed": "2026-12-01"}
    )
    assert result["type"] == "create_entry"
    await hass.async_block_till_done()
    devices = [s.data for s in entry.subentries.values() if s.subentry_type == "safety_device"]
    assert sorted(d["device_type"] for d in devices) == ["motion", "smoke"]
    assert {d["name"] for d in devices} == {"Humo salón", "PIR salón"}
    smoke = next(d for d in devices if d["device_type"] == "smoke")
    assert smoke["lifetime_years"] == 10


async def test_options_flow_default_interval(hass: HomeAssistant) -> None:
    entry = await _setup(hass, [])
    result = await hass.config_entries.options.async_init(entry.entry_id)
    assert result["step_id"] == "init"
    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {"safety_test_interval_days": 60, "safety_due_soon_days": 14, "safety_overdue_grace_days": 7,
         "safety_eol_warning_days": 90, "safety_walk_test_timeout_min": 30, "safety_stale_hours": 48},
    )
    assert entry.options["safety_test_interval_days"] == 60
