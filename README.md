# Herz firematic for Home Assistant

Reads a Herz wood chip or pellet boiler with T-CONTROL over Modbus TCP. No cloud is involved, and
the integration never writes to the boiler.

This is an unofficial project and not affiliated with Herz.

![ha_firematic](custom_components/herz_firematic/brand/logo@2x.png)

## Supported devices

Developed and tested with a single **firematic 20** (20-60 series, software 01.80). Other Herz
boilers with T-CONTROL may work, but nobody has tested them yet. Values your controller does not
know are left out.

## Installation

Requires Home Assistant 2026.10.4 or newer.

1. On the T-CONTROL, enable **Modbus TCP** in the system settings. The option may only be visible
   with the installer login.
2. Add `https://github.com/mvnmgrx/ha_firematic` under **Settings → Marketplace → Add from link**
   and install it. Before Home Assistant 2026.11, add it in HACS as a custom repository of type
   *Integration*. Or copy `custom_components/herz_firematic` into the `custom_components` folder of
   your configuration.
3. Restart Home Assistant.
4. Go to **Settings → Devices & services → Add integration** and choose **Herz firematic**. Enter
   the address of the boiler. Port 502 and unit ID 1 are the defaults.

The boiler is polled every 30 seconds. If its address changes, use **Reconfigure** in the menu of
the integration. The integration is available in English and German.

Modbus TCP has no password or encryption. Keep the boiler in your home network and do not forward
the port to the internet.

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
| 40016 | Stoker temperature | °C | display |
| 40018 | Induced draft fan | % | display |
| 40020 | Secondary air damper | % | display |
| 40022 / 40024 | Induced draft fan speed / target speed | % | display |
| 40026 / 40028 | Flue gas O2 / target | % | display |
| 40030 / 40032 | Flue gas CO2 / target | % | display |
| 40034, bit 5 | Room discharge | on/off | display |
| 40036, bit 2 | Return pump | on/off | display |
| 40038, bit 2 | Lambda probe heating | on/off | display |
| 40040, bit 2 | Burn-back flap open | on/off | display |
| 40040, bit 3 | Burn-back flap closed | on/off | display |
| 40044 | Operating hours nominal load | h | display |
| 40046 | Operating hours modulation | h | display |
| 40048 | Operating hours partial load | h | display |
| 40050 | Operating hours burn-on and burn-out | h | display |
| 40052 | Boiler running time | h | display |
| 40054 | Total operating hours | h | display |
| 40076 / 40078 | Time until service 1 / 2 | h | display |

*Herz* means the address appears in an excerpt of the manufacturer's Modbus parameter list (2022),
published in a [project report of FH Burgenland][report].

*display* means the value was compared with the boiler display of the test system.

Bits are counted from 0, the lowest bit. On the test system, the room discharge ran for only about 3
seconds at a time. As the boiler is polled every 30 seconds, the sensor misses most of these runs.
Do not use it to count them.

The boiler state has these values, which you need for automations: `after_reset`, `off`, `ready`,
`ignition_preparation`, `pre_ventilation`, `cold_start`, `burn_on`, `start_up`, `control`,
`burn_out`, `chimney_sweep`, `lambda_calibration`, `suction`, `burner_cleaning`, `ignition`,
`restart`, `reheating`, `warm_start`, `waiting`.

A sensor is *unknown* when the boiler reports no reading, for example O2 without a fire or an input
without a connected probe. All sensors are *unavailable* when the boiler cannot be reached.

## Modules

Buffer tanks and heating circuits are modules of the T-CONTROL. The registers do not tell the type
of a module, so you add them yourself:

1. Note the number of the module on the boiler display, for example `i000`.
2. Open **Settings → Devices & services → Herz firematic** and choose **Add buffer tank** or **Add
   heating circuit**. The boiler must be reachable.
3. Select the number and enter a name. Only numbers in use are listed, with their current
   temperatures to help you recognize them.

Each module becomes a device of its own. You can change its number and name later without losing the
history.

A module starts at address 41000 + 40 × number. These values are known so far, all compared with the
display:

| Offset | Buffer tank | Heating circuit |
|---|---|---|
| 2 | Top temperature | Flow temperature |
| 4 | Bottom temperature | Return temperature |
| 6 | Outdoor temperature | |
| 8 | Middle temperature | |
| 12, bit 2 | Charging pump (on/off) | |
| 14 | Demand temperature | |
| 16 | Bottom target temperature | |
| 18 | Switchover temperature (damped outdoor temperature) | |
| 20 | Top target temperature | |

## Example dashboard

[![Example dashboard](examples/dashboard/screenshot.png)](examples/dashboard/README.md)

The cards, the dashboard and instructions are in [examples/dashboard](examples/dashboard/README.md).

## Help identify more values

The boiler reports many more values, for example for other types of modules, but there is no public
register list. You can help:

1. Take photos of the status pages on the boiler display.
2. At the same time, download the diagnostics: **Settings → Devices & services → Herz firematic → ⋮
   → Download diagnostics**. The file contains all raw register values. The address of your boiler
   is removed.
3. Check the photos for passwords and network settings. Then open an issue with both, and mention
   the boiler model and software version.

## Protocol notes

- Function code 3. Each value is a signed 32-bit integer in two registers, high word first. Most
  values are in tenths. The boiler state (40004) and the time until service (40076, 40078) are whole
  numbers.
- The demand temperature drops to 0 when no heat is requested.
- The T-CONTROL is modular. From 41000 there are 69 slots with 12 values each, 40 addresses apart.
  Empty slots start with `2` and contain no readings. The slot is the number on the boiler display:
  `i002` starts at 41000 + 40 × 2 = 41080.
- `-333333` appears to mean "no sensor". `-9999` is reported for O2 and CO2 when there is no fire.
  Both are shown as unknown.
- Reading a single register, or a block that includes an unknown address, is rejected.
- Exception responses announce a length of 6 but contain only 3 bytes, so clients that rely on the
  header run into a timeout.
- The controller closes a connection after about one second without a request.

## Development

```
pip install -r requirements_test.txt
ruff check . && ruff format --check .
pytest
```

The tests run against a small Modbus server that imitates the behaviour above.

## License

[MIT](LICENSE)

[report]: https://fhburgenland.contentdm.oclc.org/digital/api/collection/p15425dc/id/132016/download
