"""Number platform."""

from __future__ import annotations

from homeassistant.components.number import NumberEntity, NumberMode
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import VascoConfigEntry
from .const import NUMBERS, NumberDef
from .coordinator import VascoCoordinator
from .entity import VascoEntity
from .hub import VascoError


async def async_setup_entry(
    hass: HomeAssistant,
    entry: VascoConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up numbers."""
    coordinator = entry.runtime_data
    async_add_entities(VascoNumber(coordinator, d) for d in NUMBERS)


class VascoNumber(VascoEntity, NumberEntity):
    """Read/write numeric register."""

    _attr_mode = NumberMode.BOX

    def __init__(self, coordinator: VascoCoordinator, definition: NumberDef) -> None:
        super().__init__(coordinator, definition.key, definition.name)
        self._def = definition
        self._attr_entity_category = definition.entity_category
        self._attr_native_unit_of_measurement = definition.unit
        self._attr_device_class = definition.device_class
        self._attr_native_min_value = definition.min_value
        self._attr_native_max_value = definition.max_value
        self._attr_native_step = definition.step

    @property
    def native_value(self) -> float | None:
        return self._raw

    async def async_set_native_value(self, value: float) -> None:
        raw = int(round(value))
        try:
            await self.coordinator.hub.write_register(self._def.address, raw)
        except VascoError as err:
            raise HomeAssistantError(f"Could not set {self._def.name}: {err}") from err
        self.coordinator.async_set_updated_data(
            {**self.coordinator.data, self._key: raw}
        )
