"""Calendar of next tests and end-of-life dates of the safety devices."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN
from .life_safety.entities import SafetyCalendar


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    safety = hass.data[DOMAIN]["safety"]
    if safety.device_ids():
        async_add_entities([SafetyCalendar(safety)])
