# Herz firematic for Home Assistant

Reads a Herz wood chip or pellet boiler with T-CONTROL over Modbus TCP. No cloud is involved, and the integration never writes to the boiler.

This is an unofficial project and not affiliated with Herz.

## Supported devices

Developed against one **firematic 20-60**. Other Herz boilers with T-CONTROL may work, but nobody has tested them yet. Values your controller does not know are left out.

## Installation

Requires Home Assistant 2026.10.4 or newer.

1. On the T-CONTROL, enable **Modbus TCP** in the system settings. The option may only be visible with the installer login.
2. Add this repository as a custom repository of type *Integration* in HACS or the Home Assistant marketplace and install it. Or copy `custom_components/herz_firematic` into the `custom_components` folder of your configuration.
3. Restart Home Assistant.
4. Go to **Settings → Devices & services → Add integration** and choose **Herz firematic**. Enter the address of the boiler. Port 502 and unit ID 1 are the defaults.

The boiler is polled every 30 seconds.

## Sensors

| Address | Sensor | Unit | Source |
|---|---|---|---|
| 40000 | Boiler temperature | °C | Herz |
| 40002 | Demand temperature | °C | Herz |
| 40004 | Boiler state | | Herz |
| 40006 | Boiler output | % | Herz |
| 40008 | Return temperature | °C | Herz |
| 40010 | Return target temperature | °C | Herz |
| 40012 | Flue gas temperature | °C | Herz |
| 40014 | Combustion chamber temperature | °C | Herz |
| 40026 / 40028 | Flue gas O2 / target | % | derived |
| 40030 / 40032 | Flue gas CO2 / target | % | derived |
| 40044 | Operating hours nominal load | h | derived |
| 40046 | Operating hours modulation | h | derived |
| 40048 | Operating hours partial load | h | derived |
| 40050 | Operating hours burn-on and burn-out | h | derived |
| 40052 | Boiler running time | h | derived |
| 40054 | Total operating hours | h | derived |

*Herz* means the address appears in an excerpt of the manufacturer's Modbus parameter list (2022), published in a [project report of FH Burgenland](https://fhburgenland.contentdm.oclc.org/digital/api/collection/p15425dc/id/132016/download).

*derived* means the meaning was worked out from measurements and has not been compared with the display yet:

- O2 and CO2 added up to 20.1 to 20.7 % in every measurement, and both are missing when there is no fire. Their targets add up to 20.3 % while the boiler is running, and the O2 target rises when the output drops. During burn-out the controller reports targets of 0 and 20 %.
- 40044 + 40046 + 40048 + 40050 equals 40052 exactly. That is how the operating manual defines the boiler running time, and the order matches its operating hours menu. The counters also advanced as expected: modulation below 95 % output, burn-on and burn-out during burn-out.

## Help identify more values

The boiler reports many more values, for example for buffer tanks and heating circuits, but there is no public register list. You can help:

1. Take photos of the status pages on the boiler display.
2. At the same time, download the diagnostics: **Settings → Devices & services → Herz firematic → ⋮ → Download diagnostics**. The file contains all raw register values. The address of your boiler is removed.
3. Open an issue with both, and mention the boiler model and software version.

## Protocol notes

- Function code 3. Each value is a signed 32-bit integer in two registers, high word first, usually in tenths.
- The demand temperature drops to 0 when no heat is requested.
- The T-CONTROL is modular. From 41000 there are 69 slots with 12 values each, 40 addresses apart. Empty slots start with `2` and contain no readings. On the test system slot 0 (41000) looks like the buffer tank and slot 2 (41080) like a heating circuit. Which slot a module uses may differ between systems.
- `-333333` appears to mean "no sensor". `-9999` is reported for O2 and CO2 when there is no fire. Both are shown as unknown.
- Reading a single register, or a block that includes an unknown address, is rejected.
- Exception responses announce a length of 6 but contain only 3 bytes, so clients that rely on the header run into a timeout.
- The controller closes a connection after about one second without a request.

## Development

```
pip install -r requirements_test.txt
ruff check . && ruff format --check .
pytest
```

The tests run against a small Modbus server that imitates the behaviour above.
