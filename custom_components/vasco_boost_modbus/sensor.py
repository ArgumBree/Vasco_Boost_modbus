"""Sensor platform."""

from __future__ import annotations

from homeassistant.components.sensor import SensorEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import VascoConfigEntry
from .const import SENSORS, SensorDef
from .coordinator import VascoCoordinator
from .entity import VascoEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: VascoConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up sensors."""
    coordinator = entry.runtime_data
    async_add_entities(VascoSensor(coordinator, d) for d in SENSORS)


class VascoSensor(VascoEntity, SensorEntity):
    """Read-only register."""

    def __init__(self, coordinator: VascoCoordinator, definition: SensorDef) -> None:
        super().__init__(coordinator, definition.key, definition.name)
        self._def = definition
        self._attr_entity_category = definition.entity_category
        self._attr_native_unit_of_measurement = definition.unit
        self._attr_device_class = definition.device_class
        self._attr_state_class = definition.state_class
        self._attr_suggested_display_precision = definition.precision

    @property
    def native_value(self) -> str | int | float | None:
        raw = self._raw
        if raw is None:
            return None
        if self._def.value_map is not None:
            return self._def.value_map.get(int(raw), f"Onbekend ({int(raw)})")
        return raw
