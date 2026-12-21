# Vasco 275/350/425/500 Boost ventilation unit – Home Assistant integration

[![HACS Custom](https://img.shields.io/badge/HACS-Custom-orange.svg)](https://hacs.xyz)
[![HACS validation](https://github.com/ArgumBree/Vasco_Boost_modbus/actions/workflows/hacs.yml/badge.svg)](https://github.com/ArgumBree/Vasco_Boost_modbus/actions/workflows/hacs.yml)
[![Hassfest](https://github.com/ArgumBree/Vasco_Boost_modbus/actions/workflows/hassfest.yml/badge.svg)](https://github.com/ArgumBree/Vasco_Boost_modbus/actions/workflows/hassfest.yml)

<p align="center">
  <img src="custom_components/vasco_boost_modbus/brand/logo.png" alt="Vasco" width="300">
</p>

A stand-alone Home Assistant integration for **Vasco 275/350/425/500 Boost** ventilation units, using **Modbus** (TCP gateway or RTU serial). It reads temperatures, fan speeds, filter and error status, and lets you set the ventilation speed and timer from Home Assistant.

It replaces the earlier *Modbus Manager* YAML template: no YAML needed, everything is set up from the UI.

> This is an unofficial, community project. It is not affiliated with or endorsed by Vasco.

## Features

- Set up entirely from the UI (config flow), with a connection test
- Modbus **TCP** and Modbus **RTU (serial)** support
- **Every register is read with its own Modbus request** (one register per request), with a configurable delay between requests. This is gentle on slower units and gateways.
- A register the unit rejects only makes that one entity unavailable; the rest keep working
- Local polling only, no cloud
- Dutch and English translations

## Requirements

- A Vasco 275, 350, 425, 500 Boost unit reachable over Modbus
- A Modbus connection to the unit, either:
  - a Modbus TCP gateway (host/IP and port), or
  - a serial (RS-485) adapter connected to Home Assistant
- Home Assistant **2024.12.0** or newer
- The unit's Modbus slave ID (default `1`)

## Installation

### HACS (recommended)

1. Open **HACS** in Home Assistant.
2. Menu (⋮, top right) → **Custom repositories**.
3. Add `https://github.com/ArgumBree/Vasco_Boost_modbus` with category **Integration**.
4. Search for **Vasco 275/350/425/500 Boost** and click **Download**.
5. Restart Home Assistant.

### Manual

1. Download the latest release from the [releases page](https://github.com/ArgumBree/Vasco_Boost_modbus/releases).
2. Copy the folder `custom_components/vasco_boost_modbus` to `<config>/custom_components/`.
3. Restart Home Assistant.

## Configuration

1. Go to **Settings → Devices & services → Add integration**.
2. Search for **Vasco 275/350/425/500 Boost**.
3. Choose the connection type and fill in the details:

| Field | Applies to | Default | Description |
|---|---|---|---|
| Host | TCP | – | IP address or hostname of the Modbus gateway |
| Port | TCP | `502` | Modbus TCP port |
| Serial port | Serial | – | e.g. `/dev/ttyUSB0` |
| Baud rate | Serial | `9600` | Must match the unit's setting |
| Parity | Serial | `N` | `N`, `E` or `O` |
| Stop bits | Serial | `1` | `1` or `2` |
| Data bits | Serial | `8` | `7` or `8` |
| Name | Both | `Vasco D350 Boost` | Device name in Home Assistant |
| Modbus slave ID | Both | `1` | Slave/unit address of the ventilation unit |
| Model | Both | `275` | `350`, `425` or `500` |

The integration tests the connection before it is created.

### Options

After setup, open the integration and click **Configure**:

| Option | Default | Description |
|---|---|---|
| Update interval | `30` s | How often all registers are read |
| Delay between requests | `0.1` s | Pause after each single-register request. Increase it if you see timeouts. |
| Address offset | `0` | Added to every register address. Use `-1` (or `1`) if all values appear shifted by one register. |

## Entities

### Sensors

| Entity | Register | Type | Unit / values | Category |
|---|---|---|---|---|
| Werkelijke snelheid afzuigventilator | 41001 | uint16 | % | – |
| Werkelijke snelheid inlaatventilator | 41002 | uint16 | % | – |
| Foutcode | 41003 | uint16 | see [error codes](#error-codes) | Diagnostic |
| Resterende tijd timer | 41004 | uint16 | min | – |
| Binnentemperatuur | 41005–41006 | float32 | °C | – |
| Buitentemperatuur | 41007–41008 | float32 | °C | – |
| Uitlaattemperatuur | 41009–41010 | float32 | °C | – |
| Voedingstemperatuur | 41011–41012 | float32 | °C | – |
| Luchtfilter resterende tijd | 41040 | uint16 | – | Diagnostic |
| RPM uitlaatventilator | 41043 | uint16 | rpm | Diagnostic |
| RPM toevoerventilator | 41044 | uint16 | rpm | Diagnostic |
| Bypass status | 41051 | uint16 | `Volledig gesloten` (0) / `Volledig open` (100) | – |

### Binary sensor

| Entity | Register | Description | Category |
|---|---|---|---|
| Filter vuil | 41014 | On when the filter needs cleaning/replacing | Diagnostic |

### Controls

| Entity | Type | Register | Values | Category |
|---|---|---|---|---|
| Gewenste snelheid | Select | 41500 | `UIT` (0), `Laag` (1), `Gemiddeld` (2), `Hoog` (3), `Timer stand laag` (11), `Timer stand gemiddeld` (12), `Timer stand hoog` (13) | – |
| Timer duurtijd | Number | 41501 | 0–180 min | Configuration |
| Filtertimer resetten | Button | 42000 | writes `0` to reset the filter timer | Configuration |

### Error codes

| Code | Meaning |
|---|---|
| 0 | Geen storing |
| 1 | Niet-specifieke storing |
| 2 | Noodstop |
| 3 | Ventilator 1 toevoerfout |
| 4 | X22 sensorfout |
| 5 | X23 sensorfout |
| 6 | X21 sensorfout |
| 7 | X20 sensorfout |
| 8 | Ventilator 2 fout |
| 254 | Bindingsmodus actief |
| 255 | Apparaatidentificatie actief |

Unknown codes are shown as `Onbekend (<code>)`.

## Example automation

Notify when the filter is dirty (adjust the entity ID to yours):

```yaml
automation:
  - alias: "Vasco filter dirty"
    triggers:
      - trigger: state
        entity_id: binary_sensor.vasco_d350_boost_filter_vuil
        to: "on"
    actions:
      - action: notify.notify
        data:
          message: "The ventilation filter needs cleaning."
```

Set the ventilation to high for 30 minutes:

```yaml
actions:
  - action: number.set_value
    target:
      entity_id: number.vasco_boost_timer_duurtijd
    data:
      value: 30
  - action: select.select_option
    target:
      entity_id: select.vasco_boost_gewenste_snelheid
    data:
      option: "Timer stand hoog"
```

## Troubleshooting

**Cannot connect during setup**
Check host/port (TCP) or port and serial settings (RTU), and the slave ID. Make sure nothing else (for example another Modbus integration) is using the same serial port or gateway connection at the same time.

**Entities are unavailable or values are wrong**
- If all values seem shifted by one register, set **Address offset** to `-1` or `1` in the options.
- If temperatures show nonsense, the float word order is probably different on your unit. Set `swap_words=False` for the four temperature sensors in `custom_components/vasco_boost_modbus/const.py`.
- Increase **Delay between requests** if you get timeouts.

**Enable debug logging**

```yaml
logger:
  default: warning
  logs:
    custom_components.vasco_boost_modbus: debug
```

## Notes

- Addresses are used exactly as listed in the original Modbus Manager template (41001 … 42000).
- Entity names are in Dutch, matching the original template.
- Several values (bypass states other than fully open/closed, filter remaining-time unit) are not documented in the template; unknown values are shown as raw numbers.

## Contributing

Issues and pull requests are welcome at [github.com/ArgumBree/Vasco_Boost_modbus](https://github.com/ArgumBree/Vasco_Boost_modbus/issues). When reporting a problem, please include your Home Assistant version, the integration version, your connection type, and debug logs.

## Disclaimer

Use at your own risk. This integration writes to the unit's registers (speed, timer, filter reset). Vasco is a trademark of its owner; the logo is used only to identify the supported product.
