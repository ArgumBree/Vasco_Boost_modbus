"""Data update coordinator."""

from __future__ import annotations

from datetime import timedelta
import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .const import (
    CONF_CONNECTION_TYPE,
    CONF_MODEL,
    CONF_SCAN_INTERVAL,
    CONF_SERIAL_PORT,
    CONF_SLAVE_ID,
    CONNECTION_SERIAL,
    DEFAULT_SCAN_INTERVAL,
    DOMAIN,
    MANUFACTURER,
    POLLED_REGISTERS,
)
from .hub import VascoConnectionError, VascoError, VascoHub
from homeassistant.const import CONF_HOST, CONF_PORT

_LOGGER = logging.getLogger(__name__)

MAX_CONSECUTIVE_CONNECTION_ERRORS = 3


class VascoCoordinator(DataUpdateCoordinator[dict[str, int | float | None]]):
    """Polls every register one by one."""

    config_entry: ConfigEntry

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry, hub: VascoHub) -> None:
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=DOMAIN,
            update_interval=timedelta(
                seconds=entry.options.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL)
            ),
        )
        self.hub = hub

        data = entry.data
        if data[CONF_CONNECTION_TYPE] == CONNECTION_SERIAL:
            identifier = f"{data[CONF_SERIAL_PORT]}:{data[CONF_SLAVE_ID]}"
        else:
            identifier = f"{data[CONF_HOST]}:{data[CONF_PORT]}:{data[CONF_SLAVE_ID]}"
        self.device_info = DeviceInfo(
            identifiers={(DOMAIN, identifier)},
            name=entry.title,
            manufacturer=MANUFACTURER,
            model=f"{data[CONF_MODEL]} Boost",
        )

    async def _async_update_data(self) -> dict[str, int | float | None]:
        data: dict[str, int | float | None] = {}
        successes = 0
        connection_errors = 0

        for reg in POLLED_REGISTERS:
            try:
                data[reg.key] = await self.hub.read_value(reg)
                successes += 1
                connection_errors = 0
            except VascoConnectionError as err:
                _LOGGER.debug("Connection problem reading %s: %s", reg.key, err)
                data[reg.key] = None
                connection_errors += 1
                if connection_errors >= MAX_CONSECUTIVE_CONNECTION_ERRORS:
                    raise UpdateFailed(
                        f"Lost connection to the Vasco unit: {err}"
                    ) from err
            except VascoError as err:
                _LOGGER.debug("Cannot read %s: %s", reg.key, err)
                data[reg.key] = None

        if successes == 0:
            raise UpdateFailed("No register could be read from the Vasco unit")
        return data
