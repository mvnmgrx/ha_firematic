"""The Herz firematic integration."""

from homeassistant.const import CONF_HOST, CONF_PORT, Platform
from homeassistant.core import HomeAssistant

from .client import HerzClient
from .const import CONF_UNIT_ID
from .coordinator import HerzConfigEntry, HerzCoordinator
from .sensor import SENSORS

PLATFORMS = [Platform.SENSOR]


async def async_setup_entry(hass: HomeAssistant, entry: HerzConfigEntry) -> bool:
    """Set up a boiler from a config entry."""
    client = HerzClient(
        entry.data[CONF_HOST], entry.data[CONF_PORT], entry.data[CONF_UNIT_ID]
    )
    coordinator = HerzCoordinator(
        hass, entry, client, frozenset(sensor.address for sensor in SENSORS)
    )
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: HerzConfigEntry) -> bool:
    """Unload a config entry."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
