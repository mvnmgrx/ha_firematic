# Example dashboard

![Boiler dashboard with demo values](screenshot.png)

The pictures of the boiler, buffer tank and heating circuit follow the overview pages of the
T-CONTROL. Select a value or a pump to see its history. The flame appears when the boiler is
burning. While the return pump or the charging pump is running, a green arrow appears below it and
the water in the pipes of that card moves. The mixers and the pump of the heating circuit are only
drawn, they do not show whether they are running. The screenshot shows made-up values.

## The system in this example

The dashboard was made for a firematic 20 with a buffer tank and a heating circuit. The T-CONTROL
lists its modules in the module menu, here with these names and numbers:

| T-CONTROL | English name | Card | Added in Home Assistant as | Registers from |
|---|---|---|---|---|
| `KESSEL 000` | Boiler | Left | The integration itself | 40000 |
| `PUFFER i000` | Buffer | Middle | Buffer tank, number `000` | 41000 |
| `HK i002` | Heating circuit | Right | Heating circuit, number `002` | 41080 |
| `ZEITBETRIEB 001` | Time mode | None | Not possible | None |

*HK* is short for *Heizkreis*. *Zeitbetrieb* is a time program that requests heat from the boiler.
It has no sensors, and its slot is reported as empty. That is why number `001` is missing in the
selection. Your numbers may differ, so check them on your display.

The parts in the pictures have these names on the German display:

| Card | Picture | T-CONTROL | Sensor |
|---|---|---|---|
| Boiler | Upper pipe | Kesseltemperatur | Boiler temperature |
| Boiler | Lower pipe | Rücklauftemperatur | Return temperature |
| Boiler | Pump in the lower pipe | RL-Pumpe | Return pump |
| Boiler | Mixer between the pipes | RL-Mischer | |
| Boiler | Fire | Brennraum, Feuerraumtemperatur | Combustion chamber temperature |
| Boiler | Flue | Abgastemperatur | Flue gas temperature |
| Buffer tank | From top to bottom | Puffer Oben, Mitte, Unten | Top, middle, bottom |
| Buffer tank | Pump in the upper pipe | Pufferladepumpe | Charging pump |
| Heating circuit | Red pipe to the radiator | Vorlauftemperatur | Flow temperature |
| Heating circuit | Blue pipe from the radiator | Rücklauftemperatur | Return temperature |
| Heating circuit | Pump in the red pipe | Heizkreispumpe | |
| Heating circuit | Mixer in the red pipe | Heizkreismischer | |

*RL* is short for *Rücklauf*, the return. The RL-Mischer adds hot water to the return, so that it
reaches its target temperature before it enters the boiler. The outdoor temperature on both module
cards is the same sensor. The integration reads it from the buffer tank module.

## Requirements

- The integration with one buffer tank and one heating circuit. Without them, delete the sections
  with `custom:herz-buffer-card` and `custom:herz-circuit-card`.
- [Bubble Card](https://github.com/Clooos/Bubble-Card) for the two buttons and their pop-ups,
  tested with version 3.4.3.

## Installation

1. Copy [herz-cards.js](herz-cards.js) into the `www` folder of your configuration. Create the
   folder if it does not exist, and restart Home Assistant in that case.
2. Go to **Settings → Dashboards → ⋮ → Resources** and add `/local/herz-cards.js` as a
   **JavaScript module**. The menu entry is only visible in the advanced mode of your profile.
3. Create a new, empty dashboard, open its **Raw configuration editor** and paste the contents of
   [dashboard.yaml](dashboard.yaml).
4. Adjust the entity IDs. The file uses the defaults of an English Home Assistant with modules named
   *Buffer tank* and *Heating circuit*. In other languages or with other names, they differ.

The texts of the cards are German or English, depending on your language in Home Assistant. The
names in `dashboard.yaml` are English.

After an update of `herz-cards.js`, change the resource to `/local/herz-cards.js?v=2` and so on, or
your browser may keep using the old file.
