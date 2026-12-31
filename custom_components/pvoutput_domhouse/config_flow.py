"""Config flow per PVOutput DomHouse."""

from __future__ import annotations

import asyncio
from typing import Any

import aiohttp
import voluptuous as vol

from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlow,
)
from homeassistant.const import CONF_API_KEY
from homeassistant.core import HomeAssistant, callback
from homeassistant.data_entry_flow import section
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import (
    BooleanSelector,
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
    EntitySelector,
    EntitySelectorConfig,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)

from .const import (
    API_GET_SYSTEM,
    CONF_CUMULATIVE,
    CONF_FAIL_THRESHOLD,
    CONF_INTERVAL,
    CONF_SYSTEM_ID,
    DEFAULT_FAIL_THRESHOLD,
    DEFAULT_INTERVAL,
    DOMAIN,
    INTERVALS,
    MAIN_VALUES,
    SECTION_SETTINGS,
    SECTIONS,
    conf_entity,
)


class CannotConnect(Exception):
    """Errore di connessione."""


class InvalidAuth(Exception):
    """Credenziali non valide."""


async def _validate(hass: HomeAssistant, api_key: str, system_id: str) -> str:
    """Verifica le credenziali e ritorna il nome dell'impianto."""
    session = async_get_clientsession(hass)
    headers = {"X-Pvoutput-Apikey": api_key, "X-Pvoutput-SystemId": system_id}
    try:
        async with asyncio.timeout(15):
            resp = await session.get(API_GET_SYSTEM, headers=headers)
            text = (await resp.text()).strip()
    except (aiohttp.ClientError, TimeoutError) as err:
        raise CannotConnect from err
    if resp.status in (400, 401, 403):
        raise InvalidAuth
    if resp.status != 200:
        raise CannotConnect
    return text.split(",")[0].strip() or system_id


def _sensors_schema(defaults: dict[str, Any]) -> vol.Schema:
    entity_sel = EntitySelector(EntitySelectorConfig(domain="sensor"))
    schema: dict[Any, Any] = {}
    for name, keys in SECTIONS.items():
        fields = {
            vol.Optional(
                conf_entity(k),
                description={"suggested_value": defaults.get(conf_entity(k))},
            ): entity_sel
            for k in keys
        }
        schema[vol.Required(name)] = section(
            vol.Schema(fields), {"collapsed": name == "extra"}
        )
    schema[vol.Required(SECTION_SETTINGS)] = section(
        vol.Schema(
            {
                vol.Required(
                    CONF_INTERVAL,
                    default=str(defaults.get(CONF_INTERVAL, DEFAULT_INTERVAL)),
                ): SelectSelector(
                    SelectSelectorConfig(
                        options=INTERVALS,
                        mode=SelectSelectorMode.DROPDOWN,
                        translation_key=CONF_INTERVAL,
                    )
                ),
                vol.Required(
                    CONF_CUMULATIVE, default=defaults.get(CONF_CUMULATIVE, False)
                ): BooleanSelector(),
                vol.Required(
                    CONF_FAIL_THRESHOLD,
                    default=defaults.get(CONF_FAIL_THRESHOLD, DEFAULT_FAIL_THRESHOLD),
                ): vol.All(
                    NumberSelector(
                        NumberSelectorConfig(
                            min=1, max=50, step=1, mode=NumberSelectorMode.BOX
                        )
                    ),
                    vol.Coerce(int),
                ),
            }
        ),
        {"collapsed": False},
    )
    return vol.Schema(schema)


def _flatten(user_input: dict[str, Any]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for value in user_input.values():
        if isinstance(value, dict):
            out.update({k: v for k, v in value.items() if v not in (None, "")})
    return out


def _has_main(options: dict[str, Any]) -> bool:
    return any(options.get(conf_entity(k)) for k in MAIN_VALUES)


class PVOutputConfigFlow(ConfigFlow, domain=DOMAIN):
    """Configurazione da UI."""

    VERSION = 1

    def __init__(self) -> None:
        self._data: dict[str, Any] = {}
        self._title = ""

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            api_key = user_input[CONF_API_KEY].strip()
            system_id = user_input[CONF_SYSTEM_ID].strip()
            await self.async_set_unique_id(system_id)
            self._abort_if_unique_id_configured()
            try:
                name = await _validate(self.hass, api_key, system_id)
            except InvalidAuth:
                errors["base"] = "invalid_auth"
            except CannotConnect:
                errors["base"] = "cannot_connect"
            else:
                self._data = {CONF_API_KEY: api_key, CONF_SYSTEM_ID: system_id}
                self._title = f"PVOutput · {name}"
                return await self.async_step_sensori()

        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_API_KEY): TextSelector(
                        TextSelectorConfig(type=TextSelectorType.PASSWORD)
                    ),
                    vol.Required(CONF_SYSTEM_ID): TextSelector(),
                }
            ),
            errors=errors,
        )

    async def async_step_sensori(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        defaults: dict[str, Any] = {}
        if user_input is not None:
            options = _flatten(user_input)
            if _has_main(options):
                return self.async_create_entry(
                    title=self._title, data=self._data, options=options
                )
            errors["base"] = "no_main_value"
            defaults = options
        return self.async_show_form(
            step_id="sensori", data_schema=_sensors_schema(defaults), errors=errors
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        return PVOutputOptionsFlow()


class PVOutputOptionsFlow(OptionsFlow):
    """Modifica sensori e impostazioni."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        defaults = dict(self.config_entry.options)
        if user_input is not None:
            options = _flatten(user_input)
            if _has_main(options):
                return self.async_create_entry(data=options)
            errors["base"] = "no_main_value"
            defaults = options
        return self.async_show_form(
            step_id="init", data_schema=_sensors_schema(defaults), errors=errors
        )
