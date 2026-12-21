<img width="699" height="268" alt="logo vasco" src="https://github.com/user-attachments/assets/8d9552be-a39c-4191-bd7e-8ede327ed65e" /># Vasco 275/350/425/500 Boost – Home Assistant integration

Stand-alone custom integration for Vasco Boost WtW units over Modbus
(TCP gateway or RTU serial). A separate modbus tcp/rtu gateway is needed.

## Install
1. Copy `custom_components/vasco_boost_modbus` into your HA `config/custom_components/`.
2. Restart Home Assistant.
3. Settings → Devices & services → Add integration → **Vasco 275/350/425/500 Boost**.
4. Choose Modbus TCP or serial, enter host/port (or serial settings) and the slave ID.
5. Modbus gateway communication settings: 9600 8N1

<img width="1305" height="1034" alt="image" src="https://github.com/user-attachments/assets/c4c8b5e1-63b6-44ed-8758-8c7ce4a21047" />
