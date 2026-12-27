"""Swing gate driven by a StamPLC."""

from __future__ import annotations

from homeassistant.const import CONF_HOST, Platform
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed, ConfigEntryNotReady
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import InvalidCode, PortailClient, PortailError
from .const import CONF_CODE
from .coordinator import PortailConfigEntry, PortailCoordinator

PLATFORMS = [Platform.BUTTON, Platform.COVER]


async def async_setup_entry(hass: HomeAssistant, entry: PortailConfigEntry) -> bool:
    """Connect to the board."""
    client = PortailClient(
        async_get_clientsession(hass), entry.data[CONF_HOST], entry.data[CONF_CODE]
    )
    try:
        await client.check_code()
    except InvalidCode as err:
        raise ConfigEntryAuthFailed(str(err)) from err
    except PortailError as err:
        raise ConfigEntryNotReady(str(err)) from err
    coordinator = PortailCoordinator(hass, entry, client)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: PortailConfigEntry) -> bool:
    """Remove the entities."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
