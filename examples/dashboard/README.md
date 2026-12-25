# Example dashboard

![Boiler dashboard with demo values](screenshot.png)

The pictures of the boiler, buffer tank and heating circuit follow the overview pages of the
T-CONTROL. Select a value to see its history. The flame and the flow in the pipes appear when the
boiler is burning. The pumps and mixers are only drawn, they do not show whether they are running.
The screenshot shows made-up values.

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
