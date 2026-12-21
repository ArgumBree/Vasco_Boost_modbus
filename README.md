# Vasco 275/350/425/500 Boost – Home Assistant integration

Stand-alone custom integration for Vasco Boost ventilation units over Modbus
(TCP gateway). A separate modbus rtu to tcp gateway is needed.

## Install
1. Copy `/vasco_boost_modbus` into your HA `config/custom_components/`.
2. Restart Home Assistant.
3. Settings → Devices & services → Add integration → **Vasco 275/350/425/500 Boost**.
4. Choose Modbus TCP, enter host/port and the slave ID. Which type number is selected doesn't make any difference.

Tested with Waveshare RS232/485/422 to RJ45 Ethernet PoE module.


<img width="1305" height="1034" alt="image" src="https://github.com/user-attachments/assets/c4c8b5e1-63b6-44ed-8758-8c7ce4a21047" />
