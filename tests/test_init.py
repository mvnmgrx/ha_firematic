"""Tests for setup, sensors and diagnostics."""

import json
from pathlib import Path

from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import STATE_UNAVAILABLE, STATE_UNKNOWN
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.herz_firematic.const import DOMAIN
from custom_components.herz_firematic.diagnostics import (
    async_get_config_entry_diagnostics,
)
from custom_components.herz_firematic.sensor import BOILER_STATES, SENSORS

from .fake_boiler import FakeBoiler


async def _setup(hass: HomeAssistant, entry: MockConfigEntry) -> None:
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()


def _state(hass: HomeAssistant, entry: MockConfigEntry, key: str) -> str:
    entity_id = er.async_get(hass).async_get_entity_id(
        "sensor", DOMAIN, f"{entry.entry_id}_{key}"
    )
    assert entity_id
    state = hass.states.get(entity_id)
    assert state
    return state.state


async def test_sensors(
    hass: HomeAssistant, entry: MockConfigEntry, boiler: FakeBoiler
) -> None:
    """Values are scaled, missing values are unknown, outages recover."""
    await _setup(hass, entry)
    assert entry.state is ConfigEntryState.LOADED
    assert len(hass.states.async_all("sensor")) == len(SENSORS)
    assert _state(hass, entry, "boiler_temperature") == "78.7"
    assert _state(hass, entry, "boiler_state") == "start_up"
    assert _state(hass, entry, "boiler_output") == "100.0"
    assert _state(hass, entry, "hours_total") == "42897.1"

    # -9999 is what the boiler reports for O2 when there is no fire
    boiler.values |= {40000: -333333, 40004: 99, 40026: -9999}
    await entry.runtime_data.async_refresh()
    await hass.async_block_till_done()
    assert _state(hass, entry, "boiler_temperature") == STATE_UNKNOWN
    assert _state(hass, entry, "boiler_state") == STATE_UNKNOWN
    assert _state(hass, entry, "oxygen") == STATE_UNKNOWN

    await boiler.stop()
    await entry.runtime_data.async_refresh()
    await hass.async_block_till_done()
    assert _state(hass, entry, "boiler_output") == STATE_UNAVAILABLE

    await boiler.start()
    await entry.runtime_data.async_refresh()
    await hass.async_block_till_done()
    assert _state(hass, entry, "boiler_output") == "100.0"

    assert await hass.config_entries.async_unload(entry.entry_id)
    assert entry.state is ConfigEntryState.NOT_LOADED


async def test_unknown_address_has_no_entity(
    hass: HomeAssistant, entry: MockConfigEntry, boiler: FakeBoiler
) -> None:
    """Models without a value do not get the entity."""
    del boiler.values[40026]
    await _setup(hass, entry)
    assert len(hass.states.async_all("sensor")) == len(SENSORS) - 1


async def test_retry(
    hass: HomeAssistant, entry: MockConfigEntry, boiler: FakeBoiler
) -> None:
    """Setup is retried if the boiler is offline."""
    await boiler.stop()
    await _setup(hass, entry)
    assert entry.state is ConfigEntryState.SETUP_RETRY


async def test_diagnostics(
    hass: HomeAssistant, entry: MockConfigEntry, boiler: FakeBoiler
) -> None:
    """Diagnostics contain raw registers but not the host."""
    await _setup(hass, entry)
    result = await async_get_config_entry_diagnostics(hass, entry)
    assert result["entry"]["host"] == "**REDACTED**"
    assert result["registers"]["40000"] == 787
    assert result["registers"]["41010"] is None
    assert "40912" not in result["registers"]
    await boiler.stop()
    assert "error" in await async_get_config_entry_diagnostics(hass, entry)


def test_translations() -> None:
    """Both languages are complete."""
    folder = Path(__file__).parent.parent / "custom_components" / DOMAIN
    languages = [
        json.loads((folder / "translations" / f"{name}.json").read_text("utf-8"))
        for name in ("en", "de")
    ]

    def keys(node: object, path: str = "") -> set[str]:
        if not isinstance(node, dict):
            return {path}
        return {k for name, sub in node.items() for k in keys(sub, f"{path}/{name}")}

    assert keys(languages[0]) == keys(languages[1])
    sensors = languages[0]["entity"]["sensor"]
    assert set(sensors) == {sensor.key for sensor in SENSORS}
    assert list(sensors["boiler_state"]["state"]) == BOILER_STATES
