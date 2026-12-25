"""Shared fixtures."""

from collections.abc import AsyncGenerator

from homeassistant.config_entries import ConfigSubentryData
from homeassistant.const import CONF_HOST, CONF_PORT
from homeassistant.core import HomeAssistant
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.herz_firematic.const import (
    CONF_SLOT,
    CONF_UNIT_ID,
    DOMAIN,
    MODULE_BUFFER_TANK,
    MODULE_HEATING_CIRCUIT,
)

from .fake_boiler import FakeBoiler


@pytest.fixture(autouse=True)
def _enable_custom_integrations(enable_custom_integrations: None) -> None:
    """Load the integration from this repository."""


@pytest.fixture
async def boiler(socket_enabled: None) -> AsyncGenerator[FakeBoiler]:
    """Run a fake boiler."""
    server = FakeBoiler()
    await server.start()
    yield server
    await server.stop()


@pytest.fixture
async def entry(hass: HomeAssistant, boiler: FakeBoiler) -> MockConfigEntry:
    """Return a config entry that points to the fake boiler."""
    config_entry = MockConfigEntry(
        domain=DOMAIN,
        title="Herz firematic",
        data={CONF_HOST: "127.0.0.1", CONF_PORT: boiler.port, CONF_UNIT_ID: 1},
    )
    config_entry.add_to_hass(hass)
    return config_entry


@pytest.fixture
async def entry_with_modules(
    hass: HomeAssistant, boiler: FakeBoiler
) -> MockConfigEntry:
    """Return a config entry with the two modules of the fake boiler."""
    config_entry = MockConfigEntry(
        domain=DOMAIN,
        title="Herz firematic",
        data={CONF_HOST: "127.0.0.1", CONF_PORT: boiler.port, CONF_UNIT_ID: 1},
        subentries_data=[
            ConfigSubentryData(
                subentry_type=subentry_type,
                title=title,
                data={CONF_SLOT: slot},
                unique_id=str(slot),
            )
            for subentry_type, title, slot in (
                (MODULE_BUFFER_TANK, "Buffer", 0),
                (MODULE_HEATING_CIRCUIT, "Ground floor", 2),
            )
        ],
    )
    config_entry.add_to_hass(hass)
    return config_entry
