# Contributing

## Keep it modular

The integration must work for any Herz boiler with T-CONTROL, never just for one system.

- Do not hard-code module numbers, names, temperatures or the number of modules. Users add their
  modules themselves.
- Do not assume that a value or module exists. A value the controller does not know gets no entity.
- Describe modules by type, with addresses relative to the start of the module.
- Only read from the boiler.

## Help identify values

There is no public register list. You can help without writing code:

1. Take photos of the status pages on the boiler display.
2. At the same time, download the diagnostics: **Settings → Devices & services → Herz firematic → ⋮
   → Download diagnostics**. The file contains all raw register values, but not the address of your
   boiler.
3. Check the photos for passwords and network settings. Then open an issue with both, and mention
   the boiler model and software version.

## Add a value

Only add values that Herz documents or that you compared with the display. For on/off values,
compare both states.

1. Add the value to `sensor.py` or `binary_sensor.py`: boiler values to `SENSORS` or
   `BINARY_SENSORS`, module values to `MODULE_SENSORS` or `MODULE_BINARY_SENSORS`.
2. Add its name to both files in `translations/`, and an icon to `icons.json` if the default one
   does not fit.
3. Add it to the table in the [README](README.md) with its source, and to the tests.

A new module type also needs a constant in `const.py`, an entry in `MODULE_PREVIEW` in
`config_flow.py` and its own texts in `translations/`.

## Check your changes

```
pip install -r requirements_test.txt
ruff check . && ruff format --check .
pytest
```

The tests need no boiler. They run against a small Modbus server that behaves like the T-CONTROL.
