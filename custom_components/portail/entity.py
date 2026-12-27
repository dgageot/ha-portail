"""What the entities of the gate share."""

from __future__ import annotations

from homeassistant.const import CONF_HOST
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import PortailCoordinator


class PortailEntity(CoordinatorEntity[PortailCoordinator]):
    """An entity of the gate."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: PortailCoordinator, key: str) -> None:
        super().__init__(coordinator)
        entry = coordinator.config_entry
        self._attr_unique_id = f"{entry.entry_id}_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name="Portail",
            manufacturer="M5Stack",
            model="StamPLC K141",
            configuration_url=f"http://{entry.data[CONF_HOST]}/",
        )

    async def async_update(self) -> None:
        """Read the board now, when homeassistant.update_entity asks for it."""
        await self.coordinator.async_refresh()
