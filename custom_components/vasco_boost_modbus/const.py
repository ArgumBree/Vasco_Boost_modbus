"""Constants and register map for the Vasco D Boost ventilation integration."""

from __future__ import annotations

from dataclasses import dataclass

from homeassistant.components.number import NumberDeviceClass
from homeassistant.components.sensor import SensorDeviceClass, SensorStateClass
from homeassistant.const import PERCENTAGE, EntityCategory, UnitOfTemperature, UnitOfTime

DOMAIN = "vasco_boost_modbus"
MANUFACTURER = "Vasco"

# Config entry data
CONF_CONNECTION_TYPE = "connection_type"
CONF_SERIAL_PORT = "serial_port"
CONF_BAUDRATE = "baudrate"
CONF_PARITY = "parity"
CONF_STOPBITS = "stopbits"
CONF_BYTESIZE = "bytesize"
CONF_SLAVE_ID = "slave_id"
CONF_MODEL = "model"

# Config entry options
CONF_SCAN_INTERVAL = "scan_interval"
CONF_REQUEST_DELAY = "request_delay"
CONF_ADDRESS_OFFSET = "address_offset"

CONNECTION_TCP = "tcp"
CONNECTION_SERIAL = "serial"

MODELS = ["275", "350", "425", "500"]

DEFAULT_NAME = "Vasco D350 Boost"
DEFAULT_PORT = 502
DEFAULT_SLAVE_ID = 1
DEFAULT_BAUDRATE = 9600
DEFAULT_PARITY = "N"
DEFAULT_STOPBITS = 1
DEFAULT_BYTESIZE = 8
DEFAULT_SCAN_INTERVAL = 30  # seconds
DEFAULT_REQUEST_DELAY = 0.1  # seconds between two modbus requests
DEFAULT_ADDRESS_OFFSET = 0

DATA_UINT16 = "uint16"
DATA_FLOAT32 = "float32"


@dataclass(frozen=True, kw_only=True)
class RegisterDef:
    """A value in the device, living in one or more holding registers."""

    key: str
    name: str
    address: int
    data_type: str = DATA_UINT16
    # For float32: True means the *second* register holds the high word
    # (this is what "swap: word" meant in the Modbus Manager template).
    swap_words: bool = False
    entity_category: EntityCategory | None = None

    @property
    def count(self) -> int:
        """Number of 16-bit registers that make up the value."""
        return 2 if self.data_type == DATA_FLOAT32 else 1


@dataclass(frozen=True, kw_only=True)
class SensorDef(RegisterDef):
    """Read-only sensor."""

    unit: str | None = None
    device_class: SensorDeviceClass | None = None
    state_class: SensorStateClass | None = None
    precision: int | None = None
    value_map: dict[int, str] | None = None


@dataclass(frozen=True, kw_only=True)
class BinarySensorDef(RegisterDef):
    """Read-only on/off value."""

    on_value: int = 1


@dataclass(frozen=True, kw_only=True)
class SelectDef(RegisterDef):
    """Read/write enumerated value."""

    options: dict[int, str]


@dataclass(frozen=True, kw_only=True)
class NumberDef(RegisterDef):
    """Read/write numeric value."""

    unit: str | None = None
    device_class: NumberDeviceClass | None = None
    min_value: float = 0
    max_value: float = 100
    step: float = 1


@dataclass(frozen=True, kw_only=True)
class ButtonDef:
    """Write-only register (no read-back)."""

    key: str
    name: str
    address: int
    value: int
    entity_category: EntityCategory | None = None


ERROR_CODES: dict[int, str] = {
    0: "Geen storing",
    1: "Niet-specifieke storing",
    2: "Noodstop",
    3: "Ventilator 1 toevoerfout",
    4: "X22 sensorfout",
    # The original template had a duplicate key "4" for X23, which silently
    # overwrote X22. Following the numbering (X22=4, X23=5, X21=6, X20=7).
    5: "X23 sensorfout",
    6: "X21 sensorfout",
    7: "X20 sensorfout",
    8: "Ventilator 2 fout",
    254: "Bindingsmodus actief",
    255: "Apparaatidentificatie actief",
}

SENSORS: tuple[SensorDef, ...] = (
    SensorDef(
        key="werkelijke_snelheid_afzuigventilator",
        name="Werkelijke snelheid afzuigventilator",
        address=41001,
        unit=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        precision=0,
    ),
    SensorDef(
        key="werkelijke_snelheid_inlaatventilator",
        name="Werkelijke snelheid inlaatventilator",
        address=41002,
        unit=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        precision=0,
    ),
    SensorDef(
        key="foutcode",
        entity_category=EntityCategory.DIAGNOSTIC,
        name="Foutcode",
        address=41003,
        value_map=ERROR_CODES,
    ),
    SensorDef(
        key="resterende_tijd_timer",
        name="Resterende tijd timer",
        address=41004,
        unit=UnitOfTime.MINUTES,
        device_class=SensorDeviceClass.DURATION,
        state_class=SensorStateClass.MEASUREMENT,
        precision=0,
    ),
    SensorDef(
        key="binnentemperatuur",
        name="Binnentemperatuur",
        address=41005,
        data_type=DATA_FLOAT32,
        swap_words=True,
        unit=UnitOfTemperature.CELSIUS,
        device_class=SensorDeviceClass.TEMPERATURE,
        state_class=SensorStateClass.MEASUREMENT,
        precision=1,
    ),
    SensorDef(
        key="buitentemperatuur",
        name="Buitentemperatuur",
        address=41007,
        data_type=DATA_FLOAT32,
        swap_words=True,
        unit=UnitOfTemperature.CELSIUS,
        device_class=SensorDeviceClass.TEMPERATURE,
        state_class=SensorStateClass.MEASUREMENT,
        precision=1,
    ),
    SensorDef(
        key="uitlaattemperatuur",
        name="Uitlaattemperatuur",
        address=41009,
        data_type=DATA_FLOAT32,
        swap_words=True,
        unit=UnitOfTemperature.CELSIUS,
        device_class=SensorDeviceClass.TEMPERATURE,
        state_class=SensorStateClass.MEASUREMENT,
        precision=1,
    ),
    SensorDef(
        key="voedingstemperatuur",
        name="Voedingstemperatuur",
        address=41011,
        data_type=DATA_FLOAT32,
        swap_words=True,
        unit=UnitOfTemperature.CELSIUS,
        device_class=SensorDeviceClass.TEMPERATURE,
        state_class=SensorStateClass.MEASUREMENT,
        precision=1,
    ),
    SensorDef(
        key="rpm_uitlaatventilator",
        entity_category=EntityCategory.DIAGNOSTIC,
        name="RPM uitlaatventilator",
        address=41043,
        unit="rpm",
        state_class=SensorStateClass.MEASUREMENT,
        precision=0,
    ),
    SensorDef(
        key="rpm_toevoerventilator",
        entity_category=EntityCategory.DIAGNOSTIC,
        name="RPM toevoerventilator",
        address=41044,
        unit="rpm",
        state_class=SensorStateClass.MEASUREMENT,
        precision=0,
    ),
    SensorDef(
        key="luchtfilter_resterende_tijd",
        entity_category=EntityCategory.DIAGNOSTIC,
        name="Luchtfilter resterende tijd",
        address=41040,
        state_class=SensorStateClass.MEASUREMENT,
        precision=0,
    ),
    SensorDef(
        key="bypass_status",
        name="Bypass status",
        address=41051,
        value_map={0: "Volledig gesloten", 100: "Volledig open"},
    ),
)

BINARY_SENSORS: tuple[BinarySensorDef, ...] = (
    BinarySensorDef(
        key="filter_vuil",
        name="Filter vuil",
        address=41014,
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
)

SELECTS: tuple[SelectDef, ...] = (
    SelectDef(
        key="gewenste_snelheid",
        name="Gewenste snelheid",
        address=41500,
        options={
            0: "UIT",
            1: "Laag",
            2: "Gemiddeld",
            3: "Hoog",
            11: "Timer stand laag",
            12: "Timer stand gemiddeld",
            13: "Timer stand hoog",
        },
    ),
)

NUMBERS: tuple[NumberDef, ...] = (
    NumberDef(
        key="tijdsduur_timer",
        entity_category=EntityCategory.CONFIG,
        name="Timer duurtijd",
        address=41501,
        unit=UnitOfTime.MINUTES,
        device_class=NumberDeviceClass.DURATION,
        min_value=0,
        max_value=180,
        step=1,
    ),
)

BUTTONS: tuple[ButtonDef, ...] = (
    ButtonDef(
        key="filtertimer_resetten",
        entity_category=EntityCategory.CONFIG,
        name="Filtertimer resetten",
        address=42000,
        value=0,
    ),
)

# Everything that has to be read on each poll, in a fixed order.
POLLED_REGISTERS: tuple[RegisterDef, ...] = (
    *SENSORS,
    *BINARY_SENSORS,
    *SELECTS,
    *NUMBERS,
)
