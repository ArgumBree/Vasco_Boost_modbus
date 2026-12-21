"""Base entity."""

from __future__ import annotations

from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .coordinator import VascoCoordinator


class VascoEntity(CoordinatorEntity[VascoCoordinator]):
    """Common behaviour for all Vasco entities."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: VascoCoordinator, key: str, name: str) -> None:
        super().__init__(coordinator)
        self._key = key
        self._attr_name = name
        self._attr_unique_id = f"{coordinator.config_entry.entry_id}_{key}"
        self._attr_device_info = coordinator.device_info

    @property
    def _raw(self) -> int | float | None:
        return (self.coordinator.data or {}).get(self._key)

    @property
    def available(self) -> bool:
        """Unavailable when the register could not be read."""
        return super().available and self._raw is not None
