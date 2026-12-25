"""Data update coordinator for the Herz firematic integration."""

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .client import HerzClient, HerzError
from .const import DOMAIN, LOGGER, SCAN_INTERVAL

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
            update_interval=SCAN_INTERVAL,
        )
        self.client = client
        self._addresses = addresses

    async def _async_update_data(self) -> dict[int, int | None]:
        """Read all values that have an entity."""
        try:
            return await self.client.read(self._addresses)
        except HerzError as err:
            raise UpdateFailed(
                translation_domain=DOMAIN,
                translation_key="update_failed",
                translation_placeholders={"error": str(err)},
            ) from err
