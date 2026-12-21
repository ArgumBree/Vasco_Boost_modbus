"""Button platform."""

from __future__ import annotations

from homeassistant.components.button import ButtonEntity
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import VascoConfigEntry
from .const import BUTTONS, ButtonDef
from .coordinator import VascoCoordinator
from .entity import VascoEntity
from .hub import VascoError


async def async_setup_entry(
    hass: HomeAssistant,
    entry: VascoConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up buttons."""
    coordinator = entry.runtime_data
    async_add_entities(VascoButton(coordinator, d) for d in BUTTONS)


class VascoButton(VascoEntity, ButtonEntity):
    """Writes a fixed value to a register."""

    def __init__(self, coordinator: VascoCoordinator, definition: ButtonDef) -> None:
        super().__init__(coordinator, definition.key, definition.name)
        self._def = definition
        self._attr_entity_category = definition.entity_category

    @property
    def available(self) -> bool:
        # Write-only: no read-back value to depend on.
        return self.coordinator.last_update_success

    async def async_press(self) -> None:
        try:
            await self.coordinator.hub.write_register(
                self._def.address, self._def.value
            )
        except VascoError as err:
            raise HomeAssistantError(f"Could not press {self._def.name}: {err}") from err
        await self.coordinator.async_request_refresh()
