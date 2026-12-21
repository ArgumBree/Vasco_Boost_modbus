"""Vasco D Boost ventilation integration (Modbus)."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant

from .const import (
    CONF_ADDRESS_OFFSET,
    CONF_REQUEST_DELAY,
    DEFAULT_ADDRESS_OFFSET,
    DEFAULT_REQUEST_DELAY,
)
from .coordinator import VascoCoordinator
from .hub import VascoHub

PLATFORMS: list[Platform] = [
    Platform.SENSOR,
    Platform.BINARY_SENSOR,
    Platform.SELECT,
    Platform.NUMBER,
    Platform.BUTTON,
]

type VascoConfigEntry = ConfigEntry[VascoCoordinator]


async def async_setup_entry(hass: HomeAssistant, entry: VascoConfigEntry) -> bool:
    """Set up from a config entry."""
    hub = VascoHub(
        dict(entry.data),
        request_delay=entry.options.get(CONF_REQUEST_DELAY, DEFAULT_REQUEST_DELAY),
        address_offset=entry.options.get(CONF_ADDRESS_OFFSET, DEFAULT_ADDRESS_OFFSET),
    )
    coordinator = VascoCoordinator(hass, entry, hub)
    entry.async_on_unload(hub.async_close)

    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(_async_reload_on_update))
    return True


async def async_unload_entry(hass: HomeAssistant, entry: VascoConfigEntry) -> bool:
    """Unload a config entry."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def _async_reload_on_update(hass: HomeAssistant, entry: VascoConfigEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)
