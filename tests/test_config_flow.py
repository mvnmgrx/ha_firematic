"""Tests for the config flow."""

from datetime import timedelta

from homeassistant.config_entries import (
    SOURCE_RECONFIGURE,
    SOURCE_USER,
    ConfigEntryState,
    SubentryFlowResult,
)
from homeassistant.const import CONF_HOST, CONF_NAME, CONF_PORT, CONF_SCAN_INTERVAL
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType, InvalidData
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


async def test_user(hass: HomeAssistant, boiler: FakeBoiler) -> None:
    """Errors are shown and the entry is created afterwards."""
    data = {CONF_HOST: "127.0.0.1", CONF_PORT: boiler.port, CONF_UNIT_ID: 1}
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {}

    values, boiler.values = boiler.values, {}
    result = await hass.config_entries.flow.async_configure(result["flow_id"], data)
    assert result["errors"] == {"base": "unexpected_response"}

    boiler.garbage = True
    result = await hass.config_entries.flow.async_configure(result["flow_id"], data)
    assert result["errors"] == {"base": "unexpected_response"}

    boiler.garbage = False
    await boiler.stop()
    result = await hass.config_entries.flow.async_configure(result["flow_id"], data)
    assert result["errors"] == {"base": "cannot_connect"}

    boiler.values = values
    await boiler.start()
    result = await hass.config_entries.flow.async_configure(result["flow_id"], data)
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"] == data
    await hass.async_block_till_done()


async def test_already_configured(hass: HomeAssistant, entry: MockConfigEntry) -> None:
    """The same boiler cannot be added twice."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}, data=dict(entry.data)
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"


async def test_reconfigure(hass: HomeAssistant, entry: MockConfigEntry) -> None:
    """The connection can be changed before and after the setup."""
    result = await entry.start_reconfigure_flow(hass)
    assert result["type"] is FlowResultType.FORM
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {**entry.data, CONF_UNIT_ID: 2}
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "reconfigure_successful"
    assert entry.data[CONF_UNIT_ID] == 2
    await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.LOADED

    result = await entry.start_reconfigure_flow(hass)
    await hass.config_entries.flow.async_configure(
        result["flow_id"], {**entry.data, CONF_UNIT_ID: 3}
    )
    await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.LOADED
    assert entry.runtime_data.client._unit_id == 3


async def test_reconfigure_to_other_entry(
    hass: HomeAssistant, entry: MockConfigEntry
) -> None:
    """The address of another entry is rejected."""
    other = MockConfigEntry(domain=DOMAIN, data={**entry.data, CONF_PORT: 1})
    other.add_to_hass(hass)
    result = await other.start_reconfigure_flow(hass)
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], dict(entry.data)
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"
    assert other.data[CONF_PORT] == 1


async def _start_module_flow(
    hass: HomeAssistant, entry: MockConfigEntry, subentry_type: str
) -> SubentryFlowResult:
    result = await hass.config_entries.subentries.async_init(
        (entry.entry_id, subentry_type), context={"source": SOURCE_USER}
    )
    return await _finish_search(hass, result)


async def _finish_search(
    hass: HomeAssistant, result: SubentryFlowResult
) -> SubentryFlowResult:
    """Return what follows the progress of the module search."""
    if result["type"] is FlowResultType.ABORT:
        return result
    assert result["type"] is FlowResultType.SHOW_PROGRESS
    assert result["progress_action"] == "search"
    await hass.async_block_till_done()
    return await hass.config_entries.subentries.async_configure(result["flow_id"])


async def test_polling_interval(hass: HomeAssistant, entry: MockConfigEntry) -> None:
    """The polling interval has a default and limits, and a change takes effect."""
    assert await hass.config_entries.async_setup(entry.entry_id)
    assert entry.runtime_data.update_interval == timedelta(seconds=30)

    result = await hass.config_entries.options.async_init(entry.entry_id)
    assert result["type"] is FlowResultType.FORM
    for invalid in (0, 301):
        with pytest.raises(InvalidData):
            await hass.config_entries.options.async_configure(
                result["flow_id"], {CONF_SCAN_INTERVAL: invalid}
            )
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {CONF_SCAN_INTERVAL: 1}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert entry.options == {CONF_SCAN_INTERVAL: 1}
    await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.LOADED
    assert entry.runtime_data.update_interval == timedelta(seconds=1)


def _options(result: SubentryFlowResult) -> dict[str, str]:
    schema = result["data_schema"]
    assert schema
    options = schema.schema[CONF_SLOT].config["options"]
    return {option["value"]: option["label"] for option in options}


async def test_add_module(
    hass: HomeAssistant, entry: MockConfigEntry, boiler: FakeBoiler
) -> None:
    """Modules in use are offered until they are configured."""
    await hass.config_entries.async_setup(entry.entry_id)
    result = await _start_module_flow(hass, entry, MODULE_BUFFER_TANK)
    assert result["type"] is FlowResultType.FORM
    assert _options(result) == {
        "0": "000 (77.6 / 78.0 / 72.0 °C)",
        "2": "002 (75.8 / ? / 42.1 °C)",
        "7": "007 (40.1 / ? / ? °C)",
    }
    # Only the first value of the empty slot 1 is read
    assert not {start for _, start, _ in boiler.requests} & set(range(41041, 41080))
    other = await _start_module_flow(hass, entry, MODULE_BUFFER_TANK)
    with pytest.raises(InvalidData):
        await hass.config_entries.subentries.async_configure(
            result["flow_id"], {CONF_SLOT: "0", CONF_NAME: "  "}
        )
    data = {CONF_SLOT: "0", CONF_NAME: " Buffer "}
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], data
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    (subentry,) = entry.subentries.values()
    assert subentry.title == "Buffer"
    assert subentry.data == {CONF_SLOT: 0}
    state = hass.states.get("sensor.buffer_top_temperature")
    assert state
    assert state.state == "77.6"

    # A second dialog that was already open cannot add the module again
    other = await hass.config_entries.subentries.async_configure(other["flow_id"], data)
    assert other["type"] is FlowResultType.ABORT
    assert other["reason"] == "already_configured"

    result = await _start_module_flow(hass, entry, MODULE_HEATING_CIRCUIT)
    assert _options(result) == {
        "2": "002 (75.8 / 42.1 °C)",
        "7": "007 (40.1 / ? °C)",
    }


async def test_change_module(
    hass: HomeAssistant, entry_with_modules: MockConfigEntry
) -> None:
    """The number can be changed and the entities are kept."""
    entry = entry_with_modules
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    _, circuit = entry.subentries.values()
    result = await hass.config_entries.subentries.async_init(
        (entry.entry_id, circuit.subentry_type),
        context={
            "source": SOURCE_RECONFIGURE,
            "subentry_id": circuit.subentry_id,
        },
    )
    result = await _finish_search(hass, result)
    assert set(_options(result)) == {"2", "7"}
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], {CONF_SLOT: "7", CONF_NAME: "Upper floor"}
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "reconfigure_successful"
    await hass.async_block_till_done()
    changed = entry.subentries[circuit.subentry_id]
    assert (changed.title, changed.unique_id) == ("Upper floor", "7")
    state = hass.states.get("sensor.ground_floor_flow_temperature")
    assert state
    assert state.state == "40.1"
    assert state.name == "Upper floor Flow temperature"


async def test_module_not_possible(
    hass: HomeAssistant, entry_with_modules: MockConfigEntry, boiler: FakeBoiler
) -> None:
    """The dialog explains why no module can be added."""
    entry = entry_with_modules
    result = await _start_module_flow(hass, entry, MODULE_BUFFER_TANK)
    assert result["reason"] == "not_loaded"

    await hass.config_entries.async_setup(entry.entry_id)
    boiler.exception_code = 2
    result = await _start_module_flow(hass, entry, MODULE_BUFFER_TANK)
    assert result["reason"] == "cannot_connect"

    boiler.exception_code = None
    boiler.values[41280] = 2
    result = await _start_module_flow(hass, entry, MODULE_BUFFER_TANK)
    assert result["reason"] == "no_modules"

    await boiler.stop()
    result = await _start_module_flow(hass, entry, MODULE_BUFFER_TANK)
    assert result["reason"] == "cannot_connect"
