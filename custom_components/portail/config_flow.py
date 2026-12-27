"""Asks for the address and the code of the board."""

from __future__ import annotations

from collections.abc import Mapping
import re
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import (
    SOURCE_REAUTH,
    SOURCE_RECONFIGURE,
    ConfigFlow,
    ConfigFlowResult,
)
from homeassistant.const import CONF_HOST
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import (
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)

from .api import InvalidCode, PortailClient, PortailError
from .const import CONF_CODE, DEFAULT_HOST, DOMAIN


class PortailConfigFlow(ConfigFlow, domain=DOMAIN):
    """One form, to add the gate or to change its settings."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Add the gate."""
        return await self._form("user", DEFAULT_HOST, user_input)

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Change the address or the code."""
        host = self._get_reconfigure_entry().data[CONF_HOST]
        return await self._form("reconfigure", host, user_input)

    async def async_step_reauth(
        self, entry_data: Mapping[str, Any]
    ) -> ConfigFlowResult:
        """Ask again for a code that the board refused."""
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ask again for a code that the board refused."""
        host = self._get_reauth_entry().data[CONF_HOST]
        return await self._form("reauth_confirm", host, user_input)

    async def _form(
        self, step: str, host: str, user_input: dict[str, Any] | None
    ) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            host = user_input[CONF_HOST].strip()
            data = {CONF_HOST: host, CONF_CODE: user_input[CONF_CODE].strip()}
            errors = await self._check(data)
            if not errors:
                if self.source == SOURCE_REAUTH:
                    return self.async_update_reload_and_abort(
                        self._get_reauth_entry(), data=data
                    )
                if self.source == SOURCE_RECONFIGURE:
                    return self.async_update_reload_and_abort(
                        self._get_reconfigure_entry(), data=data
                    )
                return self.async_create_entry(title="Portail", data=data)
        schema = vol.Schema(
            {
                vol.Required(CONF_HOST, default=host): str,
                vol.Required(CONF_CODE): TextSelector(
                    TextSelectorConfig(type=TextSelectorType.PASSWORD)
                ),
            }
        )
        return self.async_show_form(step_id=step, data_schema=schema, errors=errors)

    async def _check(self, data: dict[str, str]) -> dict[str, str]:
        if not re.fullmatch(r"[A-Za-z0-9.-]+(:\d+)?", data[CONF_HOST]):
            return {CONF_HOST: "invalid_host"}
        if not re.fullmatch(r"\d{6,}", data[CONF_CODE]):
            return {CONF_CODE: "invalid_code"}
        client = PortailClient(
            async_get_clientsession(self.hass), data[CONF_HOST], data[CONF_CODE]
        )
        try:
            await client.state()
            await client.check_code()
        except InvalidCode:
            return {CONF_CODE: "invalid_code"}
        except PortailError:
            return {"base": "cannot_connect"}
        return {}
