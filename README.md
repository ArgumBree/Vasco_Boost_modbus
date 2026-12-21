# Vasco 275/350/425/500 Boost – Home Assistant integration

Stand-alone custom integration for Vasco Boost WtW units over Modbus
(TCP gateway or RTU serial). It replaces the Modbus Manager YAML template.

## Install
1. Copy `custom_components/vasco_boost_modbus` into your HA `config/custom_components/`.
2. Restart Home Assistant.
3. Settings → Devices & services → Add integration → **Vasco 275/350/425/500 Boost**.
4. Choose Modbus TCP or serial, enter host/port (or serial settings) and the slave ID.
5. Modbus gateway communication settings: 9600 8N1

## Behaviour
* Every register is read with its **own** Modbus request (function 03, count 1). The
  float32 temperatures are two separate single-register reads, combined (word-swapped,
  as in the original template).
* Registers are polled one after another with a small delay between requests
  (options: update interval, request delay).
* A register the unit rejects only makes that one entity unavailable.
* Entities: 12 sensors, 1 binary sensor (filter dirty), 1 select (desired speed),
  1 number (timer duration), 1 button (reset filter timer).

## If values look wrong
* Addresses are used as written in the template (41001 … 42000). If every value is
  shifted by one register, set **Address offset** to `-1` (or `1`) in the integration options.
* If temperatures are nonsense, the word order is the other way around: set
  `swap_words=False` for the float32 sensors in `const.py`.

## Changes compared to the Modbus Manager template
* Error code map had key `4` twice (X22 and X23); X23 is now code `5`.
* Removed invalid device/state classes (`power` on %, `time` on minutes); the timer is now a duration.
* "Filter vuil" is a binary sensor (problem) instead of a text sensor.
