"""The gate, as a cover."""

from __future__ import annotations

from typing import Any

from homeassistant.components.cover import (
    CoverDeviceClass,
    CoverEntity,
    CoverEntityFeature,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import PortailConfigEntry, PortailCoordinator
from .entity import PortailEntity

PARALLEL_UPDATES = 0  # a stop never waits for another order


async def async_setup_entry(
    hass: HomeAssistant,
    entry: PortailConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add the gate."""
    async_add_entities([PortailCover(entry.runtime_data)])


class PortailCover(PortailEntity, CoverEntity):
    """Both leaves."""

    _attr_device_class = CoverDeviceClass.GATE
    _attr_name = None
    _attr_supported_features = (
        CoverEntityFeature.OPEN | CoverEntityFeature.CLOSE | CoverEntityFeature.STOP
    )

    def __init__(self, coordinator: PortailCoordinator) -> None:
        super().__init__(coordinator, "gate")

    @property
    def is_opening(self) -> bool:
        """Tell whether the gate opens."""
        return self.coordinator.data == "opening"

    @property
    def is_closing(self) -> bool:
        """Tell whether the gate closes."""
        return self.coordinator.data == "closing"

    @property
    def is_closed(self) -> bool | None:
        """Tell whether the gate is closed: unknown until it reaches its stops."""
        if self.coordinator.data == "unknown":
            return None
        return self.coordinator.data == "closed"

    async def async_open_cover(self, **kwargs: Any) -> None:
        """Open both leaves."""
        await self.coordinator.order("/open/both")

    async def async_close_cover(self, **kwargs: Any) -> None:
        """Close both leaves."""
        await self.coordinator.order("/close/both")

    async def async_stop_cover(self, **kwargs: Any) -> None:
        """Stop both leaves."""
        await self.coordinator.order("/stop")
