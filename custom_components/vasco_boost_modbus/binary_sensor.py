"""Binary sensor platform."""

from __future__ import annotations

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import VascoConfigEntry
from .const import BINARY_SENSORS, BinarySensorDef
from .coordinator import VascoCoordinator
from .entity import VascoEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: VascoConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up binary sensors."""
    coordinator = entry.runtime_data
    async_add_entities(VascoBinarySensor(coordinator, d) for d in BINARY_SENSORS)


class VascoBinarySensor(VascoEntity, BinarySensorEntity):
    """Filter dirty indicator."""

    _attr_device_class = BinarySensorDeviceClass.PROBLEM

    def __init__(
        self, coordinator: VascoCoordinator, definition: BinarySensorDef
    ) -> None:
        super().__init__(coordinator, definition.key, definition.name)
        self._def = definition
        self._attr_entity_category = definition.entity_category

    @property
    def is_on(self) -> bool | None:
        raw = self._raw
        return None if raw is None else int(raw) == self._def.on_value
