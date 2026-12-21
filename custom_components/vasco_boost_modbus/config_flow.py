"""Config and options flow."""

from __future__ import annotations

import logging
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult, OptionsFlow
from homeassistant.const import CONF_HOST, CONF_NAME, CONF_PORT
from homeassistant.core import callback
from homeassistant.helpers import selector

from .const import (
    CONF_ADDRESS_OFFSET,
    CONF_BAUDRATE,
    CONF_BYTESIZE,
    CONF_CONNECTION_TYPE,
    CONF_MODEL,
    CONF_PARITY,
    CONF_REQUEST_DELAY,
    CONF_SCAN_INTERVAL,
    CONF_SERIAL_PORT,
    CONF_SLAVE_ID,
    CONF_STOPBITS,
    CONNECTION_SERIAL,
    CONNECTION_TCP,
    DEFAULT_ADDRESS_OFFSET,
    DEFAULT_BAUDRATE,
    DEFAULT_BYTESIZE,
    DEFAULT_NAME,
    DEFAULT_PARITY,
    DEFAULT_PORT,
    DEFAULT_REQUEST_DELAY,
    DEFAULT_SCAN_INTERVAL,
    DEFAULT_SLAVE_ID,
    DEFAULT_STOPBITS,
    DOMAIN,
    MODELS,
    SENSORS,
)
from .hub import VascoConnectionError, async_test_connection

_LOGGER = logging.getLogger(__name__)

PROBE_ADDRESS = SENSORS[0].address


def _select(options: list[str]) -> selector.SelectSelector:
    return selector.SelectSelector(
        selector.SelectSelectorConfig(
            options=options, mode=selector.SelectSelectorMode.DROPDOWN
        )
    )


def _int_box(minimum: int, maximum: int) -> selector.NumberSelector:
    return selector.NumberSelector(
        selector.NumberSelectorConfig(
            min=minimum, max=maximum, step=1, mode=selector.NumberSelectorMode.BOX
        )
    )


def _common_fields(defaults: dict[str, Any]) -> dict:
    return {
        vol.Required(
            CONF_NAME, default=defaults.get(CONF_NAME, DEFAULT_NAME)
        ): selector.TextSelector(),
        vol.Required(
            CONF_SLAVE_ID, default=defaults.get(CONF_SLAVE_ID, DEFAULT_SLAVE_ID)
        ): _int_box(1, 247),
        vol.Required(
            CONF_MODEL, default=defaults.get(CONF_MODEL, MODELS[0])
        ): _select(MODELS),
    }


def _tcp_schema(d: dict[str, Any]) -> vol.Schema:
    return vol.Schema(
        {
            vol.Required(CONF_HOST, default=d.get(CONF_HOST, "")): str,
            vol.Required(CONF_PORT, default=d.get(CONF_PORT, DEFAULT_PORT)): _int_box(
                1, 65535
            ),
            **_common_fields(d),
        }
    )


def _serial_schema(d: dict[str, Any]) -> vol.Schema:
    return vol.Schema(
        {
            vol.Required(CONF_SERIAL_PORT, default=d.get(CONF_SERIAL_PORT, "")): str,
            vol.Required(
                CONF_BAUDRATE, default=str(d.get(CONF_BAUDRATE, DEFAULT_BAUDRATE))
            ): _select(["1200", "2400", "4800", "9600", "19200", "38400", "57600", "115200"]),
            vol.Required(
                CONF_PARITY, default=d.get(CONF_PARITY, DEFAULT_PARITY)
            ): _select(["N", "E", "O"]),
            vol.Required(
                CONF_STOPBITS, default=str(d.get(CONF_STOPBITS, DEFAULT_STOPBITS))
            ): _select(["1", "2"]),
            vol.Required(
                CONF_BYTESIZE, default=str(d.get(CONF_BYTESIZE, DEFAULT_BYTESIZE))
            ): _select(["7", "8"]),
            **_common_fields(d),
        }
    )


class VascoConfigFlow(ConfigFlow, domain=DOMAIN):
    """Set up a Vasco unit."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Choose the connection type."""
        return self.async_show_menu(
            step_id="user", menu_options=[CONNECTION_TCP, CONNECTION_SERIAL]
        )

    async def async_step_tcp(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Modbus TCP."""
        errors: dict[str, str] = {}
        if user_input is not None:
            data = {
                **user_input,
                CONF_CONNECTION_TYPE: CONNECTION_TCP,
                CONF_PORT: int(user_input[CONF_PORT]),
                CONF_SLAVE_ID: int(user_input[CONF_SLAVE_ID]),
            }
            unique = f"{data[CONF_HOST]}:{data[CONF_PORT]}:{data[CONF_SLAVE_ID]}"
            result = await self._async_validate(data, unique, errors)
            if result:
                return result
        return self.async_show_form(
            step_id=CONNECTION_TCP,
            data_schema=_tcp_schema(user_input or {}),
            errors=errors,
        )

    async def async_step_serial(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Modbus RTU over a serial port."""
        errors: dict[str, str] = {}
        if user_input is not None:
            data = {
                **user_input,
                CONF_CONNECTION_TYPE: CONNECTION_SERIAL,
                CONF_BAUDRATE: int(user_input[CONF_BAUDRATE]),
                CONF_STOPBITS: int(user_input[CONF_STOPBITS]),
                CONF_BYTESIZE: int(user_input[CONF_BYTESIZE]),
                CONF_SLAVE_ID: int(user_input[CONF_SLAVE_ID]),
            }
            unique = f"{data[CONF_SERIAL_PORT]}:{data[CONF_SLAVE_ID]}"
            result = await self._async_validate(data, unique, errors)
            if result:
                return result
        return self.async_show_form(
            step_id=CONNECTION_SERIAL,
            data_schema=_serial_schema(user_input or {}),
            errors=errors,
        )

    async def _async_validate(
        self, data: dict[str, Any], unique: str, errors: dict[str, str]
    ) -> ConfigFlowResult | None:
        await self.async_set_unique_id(unique)
        self._abort_if_unique_id_configured()
        try:
            await async_test_connection(data, PROBE_ADDRESS)
        except VascoConnectionError as err:
            _LOGGER.debug("Connection test failed: %s", err)
            errors["base"] = "cannot_connect"
        except Exception:  # noqa: BLE001
            _LOGGER.exception("Unexpected error during connection test")
            errors["base"] = "unknown"
        else:
            return self.async_create_entry(title=data[CONF_NAME], data=data)
        return None

    @staticmethod
    @callback
    def async_get_options_flow(config_entry) -> VascoOptionsFlow:
        """Return the options flow."""
        return VascoOptionsFlow()


class VascoOptionsFlow(OptionsFlow):
    """Polling options."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Manage the options."""
        if user_input is not None:
            return self.async_create_entry(
                data={
                    CONF_SCAN_INTERVAL: int(user_input[CONF_SCAN_INTERVAL]),
                    CONF_REQUEST_DELAY: float(user_input[CONF_REQUEST_DELAY]),
                    CONF_ADDRESS_OFFSET: int(user_input[CONF_ADDRESS_OFFSET]),
                }
            )
        o = self.config_entry.options
        schema = vol.Schema(
            {
                vol.Required(
                    CONF_SCAN_INTERVAL,
                    default=o.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL),
                ): _int_box(5, 3600),
                vol.Required(
                    CONF_REQUEST_DELAY,
                    default=o.get(CONF_REQUEST_DELAY, DEFAULT_REQUEST_DELAY),
                ): selector.NumberSelector(
                    selector.NumberSelectorConfig(
                        min=0,
                        max=2,
                        step=0.05,
                        unit_of_measurement="s",
                        mode=selector.NumberSelectorMode.BOX,
                    )
                ),
                vol.Required(
                    CONF_ADDRESS_OFFSET,
                    default=o.get(CONF_ADDRESS_OFFSET, DEFAULT_ADDRESS_OFFSET),
                ): _int_box(-65535, 65535),
            }
        )
        return self.async_show_form(step_id="init", data_schema=schema)
