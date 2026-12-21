"""Modbus communication with the Vasco unit.

Every register is read with its own request (function 03, count=1). A float32
value is therefore two separate single-register reads that are combined here.
"""

from __future__ import annotations

import asyncio
import inspect
import logging
import math
import struct
from typing import Any

from pymodbus.client import AsyncModbusSerialClient, AsyncModbusTcpClient
from pymodbus.exceptions import ModbusException

from .const import (
    CONF_BAUDRATE,
    CONF_BYTESIZE,
    CONF_CONNECTION_TYPE,
    CONF_PARITY,
    CONF_SERIAL_PORT,
    CONF_SLAVE_ID,
    CONF_STOPBITS,
    CONNECTION_SERIAL,
    DATA_FLOAT32,
    DEFAULT_ADDRESS_OFFSET,
    DEFAULT_REQUEST_DELAY,
    RegisterDef,
)
from homeassistant.const import CONF_HOST, CONF_PORT

_LOGGER = logging.getLogger(__name__)

REQUEST_TIMEOUT = 3


class VascoError(Exception):
    """Base error."""


class VascoConnectionError(VascoError):
    """No (valid) answer from the device: link down, timeout, I/O error."""


class VascoRegisterError(VascoError):
    """The device answered, but with a Modbus exception (e.g. illegal address)."""


class VascoHub:
    """Thin async wrapper around a pymodbus client."""

    def __init__(
        self,
        config: dict[str, Any],
        request_delay: float = DEFAULT_REQUEST_DELAY,
        address_offset: int = DEFAULT_ADDRESS_OFFSET,
    ) -> None:
        self._config = config
        self._delay = request_delay
        self._offset = address_offset
        self._slave = config[CONF_SLAVE_ID]
        self._client: AsyncModbusTcpClient | AsyncModbusSerialClient | None = None
        self._slave_kw = "slave"
        self._lock = asyncio.Lock()

    # ------------------------------------------------------------------ setup
    def _build_client(self) -> AsyncModbusTcpClient | AsyncModbusSerialClient:
        cfg = self._config
        if cfg[CONF_CONNECTION_TYPE] == CONNECTION_SERIAL:
            return AsyncModbusSerialClient(
                cfg[CONF_SERIAL_PORT],
                baudrate=cfg[CONF_BAUDRATE],
                bytesize=cfg[CONF_BYTESIZE],
                parity=cfg[CONF_PARITY],
                stopbits=cfg[CONF_STOPBITS],
                timeout=REQUEST_TIMEOUT,
            )
        return AsyncModbusTcpClient(
            cfg[CONF_HOST], port=cfg[CONF_PORT], timeout=REQUEST_TIMEOUT
        )

    async def _ensure_connected(self) -> None:
        if self._client is None:
            self._client = self._build_client()
            # pymodbus >= 3.10 renamed "slave" to "device_id".
            params = inspect.signature(self._client.read_holding_registers).parameters
            self._slave_kw = "device_id" if "device_id" in params else "slave"
        if not self._client.connected:
            try:
                await self._client.connect()
            except (ModbusException, OSError, asyncio.TimeoutError) as err:
                raise VascoConnectionError(f"Cannot connect: {err}") from err
            if not self._client.connected:
                raise VascoConnectionError("Cannot connect to the Modbus device")

    async def async_close(self) -> None:
        """Close the connection."""
        async with self._lock:
            self._close_client()

    def _close_client(self) -> None:
        if self._client is not None:
            try:
                self._client.close()
            except Exception:  # noqa: BLE001
                _LOGGER.debug("Error while closing Modbus client", exc_info=True)
            self._client = None

    # ------------------------------------------------------------ primitives
    async def _read_one(self, address: int) -> int:
        """Read exactly one holding register (caller holds the lock)."""
        await self._ensure_connected()
        assert self._client is not None
        wire_address = address + self._offset
        try:
            response = await self._client.read_holding_registers(
                wire_address, count=1, **{self._slave_kw: self._slave}
            )
        except (ModbusException, OSError, asyncio.TimeoutError) as err:
            self._close_client()
            raise VascoConnectionError(
                f"Read of register {wire_address} failed: {err}"
            ) from err

        if response.isError():
            if hasattr(response, "exception_code"):
                raise VascoRegisterError(
                    f"Register {wire_address}: Modbus exception "
                    f"{response.exception_code}"
                )
            self._close_client()
            raise VascoConnectionError(f"Register {wire_address}: {response}")
        if not response.registers:
            raise VascoRegisterError(f"Register {wire_address}: empty response")
        return response.registers[0]

    async def read_register(self, address: int) -> int:
        """Read a single raw 16-bit register."""
        async with self._lock:
            try:
                return await self._read_one(address)
            finally:
                await asyncio.sleep(self._delay)

    async def read_value(self, reg: RegisterDef) -> int | float | None:
        """Read and decode a value. Each register is its own request."""
        async with self._lock:
            try:
                words: list[int] = []
                for i in range(reg.count):
                    words.append(await self._read_one(reg.address + i))
                    await asyncio.sleep(self._delay)
            except VascoError:
                await asyncio.sleep(self._delay)
                raise

        if reg.data_type == DATA_FLOAT32:
            high, low = (words[1], words[0]) if reg.swap_words else (words[0], words[1])
            value = struct.unpack(">f", struct.pack(">HH", high, low))[0]
            if math.isnan(value) or math.isinf(value):
                return None
            return round(value, 3)
        return words[0]

    async def write_register(self, address: int, value: int) -> None:
        """Write a single holding register (function 06)."""
        async with self._lock:
            await self._ensure_connected()
            assert self._client is not None
            wire_address = address + self._offset
            try:
                response = await self._client.write_register(
                    wire_address, value, **{self._slave_kw: self._slave}
                )
            except (ModbusException, OSError, asyncio.TimeoutError) as err:
                self._close_client()
                raise VascoConnectionError(
                    f"Write to register {wire_address} failed: {err}"
                ) from err
            finally:
                await asyncio.sleep(self._delay)
            if response.isError():
                raise VascoRegisterError(
                    f"Write to register {wire_address} rejected: {response}"
                )


async def async_test_connection(config: dict[str, Any], probe_address: int) -> None:
    """Check that the device answers.

    A Modbus exception response still proves a device is there, so only
    connection-level problems raise.
    """
    hub = VascoHub(config, request_delay=0)
    try:
        try:
            await hub.read_register(probe_address)
        except VascoRegisterError:
            pass
    finally:
        await hub.async_close()
