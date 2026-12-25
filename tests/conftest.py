"""Shared fixtures."""

from collections.abc import AsyncGenerator

from homeassistant.const import CONF_HOST, CONF_PORT
from homeassistant.core import HomeAssistant
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.herz_firematic.const import CONF_UNIT_ID, DOMAIN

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
