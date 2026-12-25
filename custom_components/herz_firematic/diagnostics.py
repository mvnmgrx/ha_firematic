"""Diagnostics for the Herz firematic integration."""

from typing import Any

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import CONF_HOST
from homeassistant.core import HomeAssistant

from .client import HerzError
from .const import DIAGNOSTIC_ADDRESSES
from .coordinator import HerzConfigEntry


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: HerzConfigEntry
) -> dict[str, Any]:
    """Return the raw registers, which help to identify unknown ones."""
    result: dict[str, Any] = {
        "entry": async_redact_data(entry.data, {CONF_HOST}),
        "modules": [
            {"type": subentry.subentry_type, **subentry.data}
            for subentry in entry.subentries.values()
        ],
    }
    if entry.state is not ConfigEntryState.LOADED:
        return result | {"error": "not_loaded"}
    try:
        registers = await entry.runtime_data.client.read(DIAGNOSTIC_ADDRESSES)
    except HerzError as err:
        # The message can contain the address of the boiler
        result["error"] = type(err).__name__
    else:
        result["registers"] = {str(k): v for k, v in sorted(registers.items())}
    return result
