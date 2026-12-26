"""Data update coordinator for the Herz firematic integration."""

from datetime import timedelta

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_SCAN_INTERVAL
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .client import HerzClient, HerzError, HerzResponseError
from .const import BOILER_TEMPERATURE, DEFAULT_SCAN_INTERVAL, DOMAIN, LOGGER

type HerzConfigEntry = ConfigEntry[HerzCoordinator]


class HerzCoordinator(DataUpdateCoordinator[dict[int, int | None]]):
    """Poll the boiler."""

    config_entry: HerzConfigEntry

    def __init__(
        self,
        hass: HomeAssistant,
        entry: HerzConfigEntry,
        client: HerzClient,
        addresses: frozenset[int],
    ) -> None:
        """Initialize the coordinator."""
        super().__init__(
            hass,
            LOGGER,
            config_entry=entry,
            name=DOMAIN,
            update_interval=timedelta(
                seconds=entry.options.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL)
            ),
        )
        self.client = client
        self._addresses = addresses

    async def _async_update_data(self) -> dict[int, int | None]:
        """Read all values that have an entity."""
        try:
            values = await self.client.read(self._addresses)
            if BOILER_TEMPERATURE not in values:
                raise HerzResponseError("The boiler temperature is missing")
        except HerzError as err:
            raise UpdateFailed(
                translation_domain=DOMAIN,
                translation_key="update_failed",
                translation_placeholders={"error": str(err)},
            ) from err
        return values
