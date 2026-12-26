"""Config flow for the Herz firematic integration."""

import asyncio
from typing import Any

from homeassistant.config_entries import (
    SOURCE_RECONFIGURE,
    ConfigEntry,
    ConfigEntryState,
    ConfigFlow,
    ConfigFlowResult,
    ConfigSubentryFlow,
    OptionsFlow,
    SubentryFlowResult,
)
from homeassistant.const import CONF_HOST, CONF_NAME, CONF_PORT, CONF_SCAN_INTERVAL
from homeassistant.core import callback
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.selector import (
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
    SelectOptionDict,
    SelectSelector,
    SelectSelectorConfig,
)
import voluptuous as vol

from .client import HerzClient, HerzConnectionError, HerzError, HerzResponseError
from .const import (
    BOILER_TEMPERATURE,
    CONF_SLOT,
    CONF_UNIT_ID,
    DEFAULT_PORT,
    DEFAULT_SCAN_INTERVAL,
    DEFAULT_UNIT_ID,
    DOMAIN,
    MAX_SCAN_INTERVAL,
    MIN_SCAN_INTERVAL,
    MODULE_BASE,
    MODULE_BUFFER_TANK,
    MODULE_COUNT,
    MODULE_EMPTY,
    MODULE_HEATING_CIRCUIT,
    MODULE_SIZE,
)

DATA_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_HOST): cv.string,
        vol.Required(CONF_PORT, default=DEFAULT_PORT): cv.port,
        vol.Required(CONF_UNIT_ID, default=DEFAULT_UNIT_ID): vol.All(
            vol.Coerce(int), vol.Range(min=0, max=255)
        ),
    }
)

OPTIONS_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_SCAN_INTERVAL, default=DEFAULT_SCAN_INTERVAL): vol.All(
            NumberSelector(
                NumberSelectorConfig(
                    min=MIN_SCAN_INTERVAL,
                    max=MAX_SCAN_INTERVAL,
                    unit_of_measurement="s",
                    mode=NumberSelectorMode.BOX,
                )
            ),
            vol.Coerce(int),
        ),
    }
)

# Temperatures that help to recognize a module, relative to its slot
MODULE_PREVIEW = {
    MODULE_BUFFER_TANK: (2, 8, 4),  # top, middle, bottom
    MODULE_HEATING_CIRCUIT: (2, 4),  # flow, return
}


async def _validate(data: dict[str, Any]) -> dict[str, str]:
    """Check that a T-CONTROL answers and return form errors."""
    client = HerzClient(data[CONF_HOST], data[CONF_PORT], data[CONF_UNIT_ID])
    try:
        values = await client.read([BOILER_TEMPERATURE])
    except HerzConnectionError:
        return {"base": "cannot_connect"}
    except HerzError:
        return {"base": "unexpected_response"}
    if BOILER_TEMPERATURE not in values:
        return {"base": "unexpected_response"}
    return {}


class HerzConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a config flow."""

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        """Return the options flow."""
        return HerzOptionsFlow()

    @classmethod
    @callback
    def async_get_supported_subentry_types(
        cls, config_entry: ConfigEntry
    ) -> dict[str, type[ConfigSubentryFlow]]:
        """Return the module types that can be added."""
        return dict.fromkeys(MODULE_PREVIEW, ModuleSubentryFlow)

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Handle the initial step."""
        errors: dict[str, str] = {}
        if user_input is not None:
            self._async_abort_entries_match(
                {
                    CONF_HOST: user_input[CONF_HOST],
                    CONF_PORT: user_input[CONF_PORT],
                }
            )
            errors = await _validate(user_input)
            if not errors:
                return self.async_create_entry(title="Herz firematic", data=user_input)
        return self.async_show_form(
            step_id="user",
            data_schema=self.add_suggested_values_to_schema(DATA_SCHEMA, user_input),
            errors=errors,
        )

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Change the connection settings of an existing entry."""
        entry = self._get_reconfigure_entry()
        errors: dict[str, str] = {}
        if user_input is not None:
            self._async_abort_entries_match(
                {
                    CONF_HOST: user_input[CONF_HOST],
                    CONF_PORT: user_input[CONF_PORT],
                }
            )
            errors = await _validate(user_input)
            if not errors:
                if entry.update_listeners:  # reloads the entry
                    return self.async_update_and_abort(entry, data_updates=user_input)
                return self.async_update_reload_and_abort(
                    entry, data_updates=user_input
                )
        return self.async_show_form(
            step_id="reconfigure",
            data_schema=self.add_suggested_values_to_schema(
                DATA_SCHEMA, user_input or entry.data
            ),
            errors=errors,
        )


class HerzOptionsFlow(OptionsFlow):
    """Change how often the boiler is polled."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Show the options."""
        if user_input is not None:
            return self.async_create_entry(data=user_input)
        return self.async_show_form(
            step_id="init",
            data_schema=self.add_suggested_values_to_schema(
                OPTIONS_SCHEMA, self.config_entry.options
            ),
        )


class ModuleSubentryFlow(ConfigSubentryFlow):
    """Add or change a module of the T-CONTROL."""

    _search: asyncio.Task[list[SelectOptionDict]] | None = None

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> SubentryFlowResult:
        """Add a module."""
        if user_input is not None:
            slot = int(user_input[CONF_SLOT])
            return self.async_create_entry(
                title=user_input[CONF_NAME], data={CONF_SLOT: slot}, unique_id=str(slot)
            )
        return await self._async_show_modules({})

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> SubentryFlowResult:
        """Change the name or the number of a module."""
        subentry = self._get_reconfigure_subentry()
        if user_input is not None:
            slot = int(user_input[CONF_SLOT])
            return self.async_update_and_abort(
                self._get_entry(),
                subentry,
                title=user_input[CONF_NAME],
                data={CONF_SLOT: slot},
                unique_id=str(slot),
            )
        return await self._async_show_modules(
            {CONF_NAME: subentry.title, CONF_SLOT: str(subentry.data[CONF_SLOT])}
        )

    async def _async_show_modules(
        self, suggested_values: dict[str, str]
    ) -> SubentryFlowResult:
        """Show the form with all modules that are not configured yet."""
        if self._search is None:
            if self._get_entry().state is not ConfigEntryState.LOADED:
                return self.async_abort(reason="not_loaded")
            self._search = self.hass.async_create_task(self._async_find_modules())
            return await self.async_step_search()
        try:
            options = await self._search
        except HerzError:
            return self.async_abort(reason="cannot_connect")
        if not options:
            return self.async_abort(reason="no_modules")
        schema = vol.Schema(
            {
                vol.Required(CONF_SLOT): SelectSelector(
                    SelectSelectorConfig(options=options)
                ),
                vol.Required(CONF_NAME): vol.All(
                    cv.string, vol.Strip, vol.Length(min=1)
                ),
            }
        )
        return self.async_show_form(
            step_id=self.source,
            data_schema=self.add_suggested_values_to_schema(schema, suggested_values),
        )

    async def async_step_search(
        self, user_input: dict[str, Any] | None = None
    ) -> SubentryFlowResult:
        """Show the progress, because the search takes about two seconds."""
        assert self._search
        if not self._search.done():
            return self.async_show_progress(
                step_id="search", progress_action="search", progress_task=self._search
            )
        return self.async_show_progress_done(next_step_id=self.source)

    async def _async_find_modules(self) -> list[SelectOptionDict]:
        """Return all modules in use that are not configured yet."""
        entry = self._get_entry()
        current: int | None = None
        if self.source == SOURCE_RECONFIGURE:
            current = self._get_reconfigure_subentry().data[CONF_SLOT]
        configured = {s.data[CONF_SLOT] for s in entry.subentries.values()} - {current}
        slots = {
            slot: MODULE_BASE + slot * MODULE_SIZE
            for slot in range(MODULE_COUNT)
            if slot not in configured
        }
        preview = MODULE_PREVIEW[self._subentry_type]
        client = entry.runtime_data.client
        # Every slot takes a request, so read the temperatures of used slots only
        used = await client.read(slots.values())
        if not used:
            raise HerzResponseError("No module can be read")
        slots = {
            slot: start
            for slot, start in slots.items()
            if slot == current or used.get(start, MODULE_EMPTY) != MODULE_EMPTY
        }
        if not slots:
            return []
        values = await client.read(
            start + offset for start in slots.values() for offset in preview
        )
        options = []
        for slot, start in slots.items():
            temperatures = " / ".join(
                "?" if raw is None else f"{raw / 10:.1f}"
                for raw in (values.get(start + offset) for offset in preview)
            )
            options.append(
                SelectOptionDict(
                    value=str(slot), label=f"{slot:03} ({temperatures} °C)"
                )
            )
        return options
