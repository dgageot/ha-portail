"""Orders that a cover cannot give."""

from __future__ import annotations

from homeassistant.components.button import ButtonEntity, ButtonEntityDescription
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import PortailConfigEntry, PortailCoordinator
from .entity import PortailEntity

PARALLEL_UPDATES = 0  # a second press may be a stop: it never waits

PATHS = {"toggle": "/step/both", "left_leaf": "/open/2"}


async def async_setup_entry(
    hass: HomeAssistant,
    entry: PortailConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add the buttons."""
    async_add_entities(PortailButton(entry.runtime_data, key) for key in PATHS)


class PortailButton(PortailEntity, ButtonEntity):
    """The single button (open, stop, close), or the opening of the left leaf."""

    def __init__(self, coordinator: PortailCoordinator, key: str) -> None:
        super().__init__(coordinator, key)
        self.entity_description = ButtonEntityDescription(key=key, translation_key=key)

    async def async_press(self) -> None:
        """Send the order."""
        await self.coordinator.order(PATHS[self.entity_description.key])
