"""The Herz firematic integration."""

from homeassistant.const import CONF_HOST, CONF_PORT, Platform
from homeassistant.core import HomeAssistant

from .client import HerzClient
from .const import CONF_UNIT_ID
from .coordinator import HerzConfigEntry, HerzCoordinator
from .sensor import SENSORS, module_sensors

PLATFORMS = [Platform.SENSOR]


async def async_setup_entry(hass: HomeAssistant, entry: HerzConfigEntry) -> bool:
    """Set up a boiler from a config entry."""
    client = HerzClient(
        entry.data[CONF_HOST], entry.data[CONF_PORT], entry.data[CONF_UNIT_ID]
    )
    addresses = {sensor.address for sensor in SENSORS}
    for subentry in entry.subentries.values():
        addresses |= {sensor.address for sensor in module_sensors(subentry)}
    coordinator = HerzCoordinator(hass, entry, client, frozenset(addresses))
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(_async_reload))
    return True


async def _async_reload(hass: HomeAssistant, entry: HerzConfigEntry) -> None:
    """Reload after the connection or a module was changed."""
    hass.config_entries.async_schedule_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: HerzConfigEntry) -> bool:
    """Unload a config entry."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
