"""Event entity per safety device: one event per recorded test."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN
from .life_safety.entities import SafetyTestEvent


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    safety = hass.data[DOMAIN]["safety"]
    for device_id in safety.device_ids():
        async_add_entities([SafetyTestEvent(safety, device_id)], config_subentry_id=device_id)
