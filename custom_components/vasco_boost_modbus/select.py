"""Select platform."""

from __future__ import annotations

from homeassistant.components.select import SelectEntity
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import VascoConfigEntry
from .const import SELECTS, SelectDef
from .coordinator import VascoCoordinator
from .entity import VascoEntity
from .hub import VascoError


async def async_setup_entry(
    hass: HomeAssistant,
    entry: VascoConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up selects."""
    coordinator = entry.runtime_data
    async_add_entities(VascoSelect(coordinator, d) for d in SELECTS)


class VascoSelect(VascoEntity, SelectEntity):
    """Read/write enumerated register."""

    def __init__(self, coordinator: VascoCoordinator, definition: SelectDef) -> None:
        super().__init__(coordinator, definition.key, definition.name)
        self._def = definition
        self._attr_entity_category = definition.entity_category
        self._attr_options = list(definition.options.values())

    @property
    def current_option(self) -> str | None:
        raw = self._raw
        return None if raw is None else self._def.options.get(int(raw))

    async def async_select_option(self, option: str) -> None:
        value = next((k for k, v in self._def.options.items() if v == option), None)
        if value is None:
            raise HomeAssistantError(f"Unknown option {option}")
        try:
            await self.coordinator.hub.write_register(self._def.address, value)
        except VascoError as err:
            raise HomeAssistantError(f"Could not set {self._def.name}: {err}") from err
        self.coordinator.async_set_updated_data(
            {**self.coordinator.data, self._key: value}
        )
