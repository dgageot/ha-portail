"""Follows the state of the gate."""

from __future__ import annotations

import asyncio
from datetime import timedelta
import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import InvalidCode, PortailClient, PortailError, Refused
from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)

IDLE = timedelta(seconds=4)
MOVING = timedelta(seconds=1.5)

type PortailConfigEntry = ConfigEntry[PortailCoordinator]


class PortailCoordinator(DataUpdateCoordinator[str]):
    """Polls the board, more often while the gate moves."""

    config_entry: PortailConfigEntry

    def __init__(
        self, hass: HomeAssistant, entry: PortailConfigEntry, client: PortailClient
    ) -> None:
        super().__init__(
            hass, _LOGGER, config_entry=entry, name=DOMAIN, update_interval=IDLE
        )
        self.client = client

    async def _async_update_data(self) -> str:
        try:
            state = await self.client.state()
        except PortailError as err:
            raise UpdateFailed(str(err)) from err
        self.update_interval = MOVING if state in ("opening", "closing") else IDLE
        return state

    async def order(self, path: str) -> None:
        """Send an order and show its effect."""
        try:
            await self.client.order(path)
        except InvalidCode as err:
            self.config_entry.async_start_reauth(self.hass)
            raise HomeAssistantError(
                translation_domain=DOMAIN, translation_key="invalid_code"
            ) from err
        except Refused as err:
            raise HomeAssistantError(
                translation_domain=DOMAIN,
                translation_key="refused",
                translation_placeholders={"reason": str(err)},
            ) from err
        except PortailError as err:
            raise HomeAssistantError(
                translation_domain=DOMAIN, translation_key="unreachable"
            ) from err
        # Not async_request_refresh: it waits up to 10 s between two readings, and
        # a second press must already see the movement to stop it.
        await asyncio.sleep(0.1)
        await self.async_refresh()
