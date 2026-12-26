"""Tests for setup, sensors and diagnostics."""

import json
from pathlib import Path
from unittest.mock import patch

from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import STATE_UNAVAILABLE, STATE_UNKNOWN
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.herz_firematic.binary_sensor import (
    BINARY_SENSORS,
    MODULE_BINARY_SENSORS,
)
from custom_components.herz_firematic.client import HerzConnectionError
from custom_components.herz_firematic.const import DOMAIN, MODULE_BUFFER_TANK
from custom_components.herz_firematic.diagnostics import (
    async_get_config_entry_diagnostics,
)
from custom_components.herz_firematic.sensor import (
    BOILER_STATES,
    MODULE_SENSORS,
    SENSORS,
)

from .fake_boiler import FakeBoiler


async def _setup(hass: HomeAssistant, entry: MockConfigEntry) -> None:
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()


def _state(
    hass: HomeAssistant,
    entry: MockConfigEntry,
    key: str,
    prefix: str | None = None,
    platform: str = "sensor",
) -> str:
    entity_id = er.async_get(hass).async_get_entity_id(
        platform, DOMAIN, f"{prefix or entry.entry_id}_{key}"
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
    assert _state(hass, entry, "service_1_remaining") == "170.0"
    assert _state(hass, entry, "induced_draft_fan") == "34.0"
    assert _state(hass, entry, "induced_draft_fan_speed") == "57.2"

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


async def test_binary_sensors(
    hass: HomeAssistant, entry_with_modules: MockConfigEntry, boiler: FakeBoiler
) -> None:
    """Every binary sensor shows its own bit."""
    entry = entry_with_modules
    await _setup(hass, entry)
    buffer = next(iter(entry.subentries))

    def states() -> dict[str, str]:
        result = {
            sensor.key: _state(hass, entry, sensor.key, platform="binary_sensor")
            for sensor in BINARY_SENSORS
        }
        pump = _state(hass, entry, "charging_pump", buffer, "binary_sensor")
        return result | {"charging_pump": pump}

    assert len(hass.states.async_all("binary_sensor")) == len(states())
    assert states() == {
        "room_discharge": "off",
        "return_pump": "on",
        "lambda_probe_heating": "on",
        "burn_back_flap_open": "on",
        "burn_back_flap_closed": "off",
        "charging_pump": "on",
    }

    # Read while the boiler was ready, except for the discharge
    boiler.values |= {40034: 96, 40036: 192, 40038: 1, 40040: 250, 41012: 0}
    await entry.runtime_data.async_refresh()
    await hass.async_block_till_done()
    assert states() == {
        "room_discharge": "on",
        "return_pump": "off",
        "lambda_probe_heating": "off",
        "burn_back_flap_open": "off",
        "burn_back_flap_closed": "on",
        "charging_pump": "off",
    }

    boiler.values[40036] = -333333
    await entry.runtime_data.async_refresh()
    await hass.async_block_till_done()
    assert states()["return_pump"] == STATE_UNKNOWN


async def test_unknown_address_has_no_entity(
    hass: HomeAssistant, entry: MockConfigEntry, boiler: FakeBoiler
) -> None:
    """Models without a value do not get the entity."""
    del boiler.values[40026]
    await _setup(hass, entry)
    assert len(hass.states.async_all("sensor")) == len(SENSORS) - 1


async def test_modules(
    hass: HomeAssistant, entry_with_modules: MockConfigEntry, boiler: FakeBoiler
) -> None:
    """Every module is a device with its own sensors."""
    entry = entry_with_modules
    await _setup(hass, entry)
    count = len(SENSORS) + sum(len(sensors) for sensors in MODULE_SENSORS.values())
    assert len(hass.states.async_all("sensor")) == count
    buffer, circuit = entry.subentries.values()
    assert _state(hass, entry, "top_temperature", buffer.subentry_id) == "77.6"
    assert _state(hass, entry, "bottom_temperature", buffer.subentry_id) == "72.0"
    assert _state(hass, entry, "flow_temperature", circuit.subentry_id) == "75.8"
    assert _state(hass, entry, "return_temperature", circuit.subentry_id) == "42.1"
    assert _state(hass, entry, "return_temperature") == "66.6"
    assert _state(hass, entry, "demand_temperature", buffer.subentry_id) == "85.0"

    def devices() -> dict[str | None, dr.DeviceEntry]:
        registry = dr.async_get(hass)
        found = dr.async_entries_for_config_entry(registry, entry.entry_id)
        return {device.name: device for device in found}

    assert set(devices()) == {"Herz firematic", "Buffer", "Ground floor"}
    assert devices()["Buffer"].via_device_id == devices()["Herz firematic"].id
    assert devices()["Ground floor"].model_id == "i002"

    # Removing a module removes its device and stops reading its registers
    hass.config_entries.async_remove_subentry(entry, buffer.subentry_id)
    await hass.async_block_till_done()
    assert set(devices()) == {"Herz firematic", "Ground floor"}
    count -= len(MODULE_SENSORS[MODULE_BUFFER_TANK])
    assert len(hass.states.async_all("sensor")) == count
    boiler.requests.clear()
    await entry.runtime_data.async_refresh()
    assert not any(41000 <= start < 41040 for _, start, _ in boiler.requests)


async def test_retry(
    hass: HomeAssistant, entry: MockConfigEntry, boiler: FakeBoiler
) -> None:
    """Setup is retried if the boiler is offline."""
    await boiler.stop()
    await _setup(hass, entry)
    assert entry.state is ConfigEntryState.SETUP_RETRY


async def test_all_values_rejected(
    hass: HomeAssistant, entry: MockConfigEntry, boiler: FakeBoiler
) -> None:
    """Sensors are unavailable and recover if the controller rejects everything."""
    await _setup(hass, entry)
    boiler.exception_code = 2
    await entry.runtime_data.async_refresh()
    await hass.async_block_till_done()
    assert _state(hass, entry, "boiler_output") == STATE_UNAVAILABLE
    boiler.exception_code = None
    await entry.runtime_data.async_refresh()
    await hass.async_block_till_done()
    assert _state(hass, entry, "boiler_output") == "100.0"


async def test_diagnostics(
    hass: HomeAssistant, entry_with_modules: MockConfigEntry, boiler: FakeBoiler
) -> None:
    """Diagnostics contain raw registers but not the host."""
    entry = entry_with_modules
    await _setup(hass, entry)
    result = await async_get_config_entry_diagnostics(hass, entry)
    assert result["entry"]["host"] == "**REDACTED**"
    assert result["modules"] == [
        {"type": "buffer_tank", "slot": 0},
        {"type": "heating_circuit", "slot": 2},
    ]
    assert result["registers"]["40000"] == 787
    assert result["registers"]["41010"] is None
    assert "40912" not in result["registers"]
    # The message of a connection error can contain the address
    with patch.object(
        entry.runtime_data.client, "read", side_effect=HerzConnectionError("192.0.2.1")
    ):
        result = await async_get_config_entry_diagnostics(hass, entry)
    assert result["error"] == "HerzConnectionError"
    assert "192.0.2.1" not in str(result)


async def test_diagnostics_not_loaded(
    hass: HomeAssistant, entry: MockConfigEntry, boiler: FakeBoiler
) -> None:
    """Diagnostics work while the boiler is offline since the start."""
    await boiler.stop()
    await _setup(hass, entry)
    result = await async_get_config_entry_diagnostics(hass, entry)
    assert result["error"] == "not_loaded"
    assert result["entry"]["host"] == "**REDACTED**"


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
    assert set(languages[0]["entity"]["binary_sensor"]) == {
        sensor.translation_key
        for group in (BINARY_SENSORS, *MODULE_BINARY_SENSORS.values())
        for sensor in group
    }
    assert set(sensors) == {
        sensor.translation_key
        for group in (SENSORS, *MODULE_SENSORS.values())
        for sensor in group
    }
    assert set(languages[0]["config_subentries"]) == set(MODULE_SENSORS)
    assert list(sensors["boiler_state"]["state"]) == BOILER_STATES
