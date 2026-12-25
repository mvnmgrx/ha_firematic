"""Tests for the config flow."""

from homeassistant.config_entries import SOURCE_USER
from homeassistant.const import CONF_HOST, CONF_PORT
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.herz_firematic.const import CONF_UNIT_ID, DOMAIN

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
    """The connection can be changed."""
    result = await entry.start_reconfigure_flow(hass)
    assert result["type"] is FlowResultType.FORM
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {**entry.data, CONF_UNIT_ID: 2}
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "reconfigure_successful"
    assert entry.data[CONF_UNIT_ID] == 2
    await hass.async_block_till_done()
