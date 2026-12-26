/* Dashboard cards for the Herz firematic integration, without external dependencies.
   Texts are German or English, depending on the language of Home Assistant. */
let lang = "en", hour12;
const setLang = (hass) => {
  lang = hass.locale?.language || hass.language || "en";
  hour12 = { 12: true, 24: false }[hass.locale?.time_format];
};
const tr = (de, en) => (lang.startsWith("de") ? de : en);
const num = (hass, id) => {
  const v = parseFloat(hass.states[id]?.state);
  return Number.isFinite(v) ? v : null;
};
const nf = (v, d = 0) => v.toLocaleString(lang, { minimumFractionDigits: d, maximumFractionDigits: d });
const fmt = (v, unit, d = 0) => (v === null ? "–" : `${nf(v, d)} ${unit}`);
const moreInfo = (el, entityId) =>
  el.dispatchEvent(new CustomEvent("hass-more-info", { bubbles: true, composed: true, detail: { entityId } }));
const need = (config, keys) => {
  for (const k of keys) if (!config[k]) throw new Error(`Entity "${k}" is missing`);
};

// Boiler states of the integration, grouped into phases
const PHASES = {
  start: ["ignition_preparation", "pre_ventilation", "cold_start", "burn_on", "ignition", "restart", "warm_start"],
  heat: ["start_up", "control", "reheating", "chimney_sweep"],
  out: ["burn_out"],
};
const phaseName = (p) => ({ start: tr("Zünden", "Igniting"), heat: tr("Heizen", "Heating"), out: tr("Ausbrennen", "Burning out"),
  off: tr("Kein Feuer", "No fire"), none: tr("Keine Daten", "No data") })[p];
const phaseOf = (state) => {
  if (!state || state === "unavailable" || state === "unknown") return "none";
  return Object.keys(PHASES).find((p) => PHASES[p].includes(state)) || "off";
};

const COLORS = `
  :host {
    --boiler: #f47230; --return: #257de0;
    --p-start: #f2a65e; --p-heat: #d95a15; --p-out: #8a3206;
    --p-off: color-mix(in srgb, var(--primary-text-color) 22%, transparent);
    --p-none: transparent;
    --line: color-mix(in srgb, var(--primary-text-color) 14%, transparent);
    --soft: color-mix(in srgb, var(--primary-text-color) 8%, transparent);
    --surface: var(--ha-card-background, var(--card-background-color));
  }
  :host([dark]) {
    --boiler: #e76624; --return: #338ced;
    --p-start: #f7b98a; --p-heat: #e76624; --p-out: #94390c;
  }
  button { all: unset; box-sizing: border-box; cursor: pointer; }
  button:focus-visible, [role=button]:focus-visible { outline: 2px solid var(--primary-color); outline-offset: 2px; border-radius: 6px; }
  h2, h3 { margin: 0; font-weight: 600; color: var(--primary-text-color); }
  h2 { font-size: 1.25rem; line-height: 1.3; }
  h3 { font-size: 1.05rem; }
  p { margin: 2px 0 0; font-size: .9rem; color: var(--secondary-text-color); }
`;

/* ---------- Pictures, modelled on the overview pages of the T-CONTROL ---------- */

const PICTURE = `
  svg { display: block; width: 100%; max-width: 480px; margin: 0 auto; }
  text { fill: var(--primary-text-color); font-family: inherit; }
  .val { font-size: 17px; font-weight: 600; text-anchor: middle; font-variant-numeric: tabular-nums; }
  .unit { font-size: 15px; }
  .l { font-size: 14px; fill: var(--secondary-text-color); }
  .box { fill: var(--surface); stroke: var(--secondary-text-color); stroke-width: 1.2; }
  .hit { cursor: pointer; }
  .hit:hover .box { stroke: var(--primary-color); }
  .pipe path { fill: none; stroke-linejoin: round; }
  .hot path:first-child { stroke: #8e1f19; stroke-width: 8; }
  .hot path:last-child { stroke: #d2584c; stroke-width: 2.5; }
  .cold path:first-child { stroke: #2560b4; stroke-width: 8; }
  .cold path:last-child { stroke: #7db4f0; stroke-width: 2.5; }
  .arrow { fill: var(--secondary-text-color); opacity: .55; }
  .go { fill: #2fa836; opacity: 0; transition: opacity .6s; }
  .on .go { opacity: 1; }
  .run { fill: none; stroke: #fff; stroke-width: 3; stroke-linecap: round; stroke-dasharray: 1 15; opacity: 0;
         animation: run 1.6s linear infinite; transition: opacity .6s; }
  .run.back { animation-direction: reverse; }
  .flow .run { opacity: .8; }
  @keyframes run { from { stroke-dashoffset: 16; } to { stroke-dashoffset: 0; } }
  @media (prefers-reduced-motion: reduce) { .run { animation: none; stroke-dasharray: none; stroke-width: 2; } }
`;
const pipe = (kind, d) => `<g class="pipe ${kind}"><path d="${d}"/><path d="${d}"/></g>`;
// Circulation pump, centred on the pipe
const pump = (x, y, turn = 0) => `<g transform="translate(${x} ${y}) rotate(${turn})">
  <path d="M-17-13l3-12h28l3 12-4 5h-26z" fill="#aab3bf" stroke="#6b7684"/><path d="M-14-25h28l-1 4h-26z" fill="#d5dae0"/>
  <rect x="2" y="-20" width="9" height="6" rx="1" fill="#39424e"/>
  <path d="M-20-7h5v3q5-5 15-5t15 5v-3h5v14h-5v-3q-5 6-15 6t-15-6v3h-5z" fill="#4f9fd0" stroke="#2f6f9c"/></g>`;
// Three-way mixer with the actuator at the bottom
const mixer = (x, y, turn = 0) => `<g transform="translate(${x} ${y}) rotate(${turn})">
  <path d="M-11-6h5v-5h12v5h5v12h-22z" fill="#efe6c8" stroke="#a89c74"/>
  <rect x="-12" y="9" width="24" height="9" fill="#2a2a2e" stroke="#6b7684"/><rect x="-12" y="18" width="24" height="8" fill="#d8402a"/><rect x="-5" y="26" width="10" height="4" fill="#2a2a2e"/></g>`;
const arrow = (x, y, turn, cls = "arrow") => `<path class="${cls}" transform="translate(${x} ${y}) rotate(${turn})" d="M-13-4h13v-6l13 10-13 10v-6h-13z"/>`;
// Pump with a green arrow while it is running, like on the boiler display. Only drawn without an entity.
const livePump = (config, x, y, turn) => !config.pump ? pump(x, y) : `<g class="hit" id="pump" data-e="pump" tabindex="0" role="button">
  <title></title><rect x="${x - 26}" y="${y - 28}" width="52" height="66" fill="transparent"/>${pump(x, y)}${arrow(x, y + 27, turn, "go")}</g>`;
// Returns null if the state is not known
const updatePump = (hass, config, $) => {
  if (!config.pump) return null;
  const so = hass.states[config.pump], on = so?.state === "on";
  const state = so && hass.formatEntityState ? hass.formatEntityState(so) : so?.state ?? "–";
  const text = `${so?.attributes.friendly_name ?? config.pump}: ${state}`;
  $("pump").classList.toggle("on", on);
  $("pump").setAttribute("aria-label", text);
  $("pump").querySelector("title").textContent = text;
  return on || so?.state === "off" ? on : null;
};
// Framed value like on the boiler display, with the label above
const value = (key, x, y, label = "") => `<g class="hit" data-e="${key}" tabindex="0" role="button">
  <rect x="${x - 3}" y="${y - 20}" width="84" height="46" fill="transparent"/>
  <text class="l" x="${x}" y="${y - 6}" id="l-${key}">${label}</text>
  <rect class="box" x="${x}" y="${y}" width="46" height="24" rx="2"/>
  <text class="val" x="${x + 23}" y="${y + 18}" id="v-${key}"></text><text class="unit" x="${x + 52}" y="${y + 18}">°C</text></g>`;
const whole = (v) => (v === null ? "–" : nf(v));
const bindDetails = (card) => card.shadowRoot.querySelectorAll("[data-e]").forEach((el) => {
  const open = () => moreInfo(card, card._c[el.dataset.e]);
  el.addEventListener("click", open);
  if (el.localName === "g") {
    el.addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); open(); } });
  }
});

/* ---------- Boiler ---------- */

const STEPS = [
  [() => tr("Zünden", "Ignition"), ["ignition_preparation", "pre_ventilation", "cold_start", "ignition", "restart", "warm_start"]],
  [() => tr("Anbrennen", "Burn-on"), ["burn_on"]],
  [() => tr("Hochlauf", "Start-up"), ["start_up"]],
  [() => tr("Regeln", "Control"), ["control", "reheating", "chimney_sweep"]],
  [() => tr("Ausbrennen", "Burn-out"), ["burn_out"]],
];

class HerzBoilerCard extends HTMLElement {
  setConfig(config) {
    need(config, ["state", "output", "boiler", "demand", "return", "return_target", "flue", "chamber", "oxygen", "oxygen_target"]);
    this._c = config;
    this._built = false;
  }
  getCardSize() { return 7; }
  getGridOptions() { return { columns: "full", rows: "auto" }; }

  _build() {
    const root = this.shadowRoot || this.attachShadow({ mode: "open" });
    root.innerHTML = `
      <style>
        ${COLORS}
        ha-card { padding: 16px 16px 14px; overflow: hidden; }
        header { min-height: 48px; }
        .steps { display: grid; grid-template-columns: repeat(5, 1fr); gap: 4px; margin: 12px 0 6px; }
        .steps span { font-size: .72rem; color: var(--secondary-text-color); text-align: center; white-space: nowrap; }
        .steps span::before { content: ""; display: block; height: 5px; border-radius: 3px; margin-bottom: 4px; background: var(--soft); }
        .steps .now { color: var(--primary-text-color); font-weight: 600; }
        .steps .now::before { background: var(--p-heat); }
        ${PICTURE}
        #flame { transform-origin: 180px 303px; transition: transform 1.2s ease-out, opacity 1.2s; }
        #flame path { transform-origin: 180px 303px; animation: lick 1.7s ease-in-out infinite alternate; }
        #flame path:nth-child(2) { animation-duration: 1.2s; }
        #flame path:nth-child(3) { animation-duration: .9s; }
        .gas { fill: none; stroke: #ffa04a; stroke-width: 3; stroke-linecap: round; stroke-dasharray: 7 5; opacity: 0; transition: opacity 1.2s;
               animation: gas 1.2s linear infinite; }
        .fire .gas { opacity: 1; }
        @keyframes gas { from { stroke-dashoffset: 12; } to { stroke-dashoffset: 0; } }
        @keyframes lick { from { transform: scale(1, .94) skewX(-2deg); } to { transform: scale(.95, 1.05) skewX(2.5deg); } }
        @media (prefers-reduced-motion: reduce) { * { animation: none !important; } }
        .meters { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; margin-top: 10px; align-items: start; }
        .m { display: block; }
        .m > div:first-child { display: flex; justify-content: space-between; align-items: center; height: 24px; font-size: .85rem; color: var(--secondary-text-color); }
        .m b { font-size: 1rem; font-weight: 600; color: var(--primary-text-color); }
        .track { position: relative; height: 8px; border-radius: 4px; margin-top: 6px; background: color-mix(in srgb, var(--boiler) 20%, transparent); }
        .fill { height: 100%; border-radius: 4px; background: var(--boiler); transition: width .8s; }
        .tick { position: absolute; top: -3px; width: 2px; height: 14px; margin-left: -1px; background: var(--primary-text-color); }
        .m small { display: block; margin-top: 4px; font-size: .75rem; color: var(--secondary-text-color); min-height: 1.2em; }
      </style>
      <ha-card>
        <header><h2></h2><p></p></header>
        <div class="steps">${STEPS.map(([n]) => `<span>${n()}</span>`).join("")}</div>
        <svg viewBox="0 0 400 260" role="group" aria-label="${tr("Kessel", "Boiler")}">
          ${pipe("hot", "M174 112L202 94H396")}${pipe("cold", "M174 176L202 198H396")}${pipe("hot", "M350 94V190")}
          <path class="run" d="M178 110L202 94H396"/><path class="run back" d="M178 179L202 198H396"/>
          <g transform="translate(-56.2 -88) scale(.86)" stroke-linejoin="round">
            <path d="M271 156h12q4 0 4 5v22q0 7-7 7h-9z" fill="#b3bac4" stroke="#6b7684"/><path d="M279 156v-14" stroke="#8b94a0" stroke-width="9"/>
            <path class="gas" d="M279 166v-36"/>
            <path d="M172 158L271 142V347L190 360L165 352Z" fill="#dfe3e8" stroke="#6b7684"/>
            <path d="M172 158L271 142V268L172 285Z" fill="#1f6d3c"/>
            <path d="M115 149Q115 144 122 143L227 128L271 142L172 158Z" fill="#f4f6f8" stroke="#6b7684"/>
            <path d="M115 149L172 158V290L115 275Z" fill="#c9cfd7" stroke="#6b7684"/><path d="M115 196L172 209" stroke="#8b94a0"/>
            <path d="M129 155L153 160V180L129 174Z" fill="#eef1f4" stroke="#6b7684"/><path d="M133 160L149 163V175L133 171Z" fill="#3f7fc0"/>
            <path d="M154 222C182 216 200 172 236 167Q256 166 256 188V312Q256 334 200 357L154 350Z" fill="#2a201c"/>
            <path d="M238 169Q253 170 253 190V310Q252 324 238 333" fill="none" stroke="#efc94c" stroke-width="5"/>
            <path d="M208 205H246V306H208Z" fill="#2858b5"/><path d="M216 205V300M227 205V306M238 198V300" stroke="#17120f" stroke-width="7"/>
            <path class="gas" d="M184 232C196 196 216 178 216 206V292Q216 304 227 304T238 292V186"/>
            <path d="M154 220H164V262H154Z" fill="#d98a35"/><path d="M154 262H160V346H154Z" fill="#efc94c"/><path d="M160 262H165V304H160Z" fill="#2858b5"/>
            <path d="M165 264H172V304H165ZM188 264H205V304H188Z" fill="#c4c8ce"/><path d="M193 272v1M200 272v1M193 284v1M200 284v1M193 296v1M200 296v1M168 274v1M168 286v1M168 298v1" stroke="#4b5360" stroke-width="3" stroke-linecap="round"/>
            <g id="flame"><path fill="#e4572e" d="M181 226c3 20 17 34 17 56 0 14-7 21-18 21s-18-7-18-21c0-22 14-32 19-56z"/>
              <path fill="#f9a03f" d="M182 248c2 14 11 22 11 37 0 12-5 18-13 18s-13-6-13-18c0-15 12-22 15-37z"/>
              <path fill="#ffe08a" d="M180 270c2 8 7 12 7 21 0 8-3 12-7 12s-7-4-7-12c0-9 6-13 7-21z"/></g>
            <path d="M163 306H206" stroke="#8b94a0" stroke-width="4" stroke-dasharray="5 3"/>
            <path d="M160 346Q174 330 190 336T236 326L200 355L160 350Z" fill="#8d8983"/>
            <path d="M70 246L98 238L116 241V252L112 252Z" fill="#f4f6f8" stroke="#6b7684"/><path d="M70 246L113 252V336L70 327Z" fill="#d3d8de" stroke="#6b7684"/>
            <path d="M106 276L122 270L158 276V284Z" fill="#1f6d3c"/><path d="M106 276L158 284V353L128 359L106 350Z" fill="#dfe3e8" stroke="#6b7684"/><path d="M128 280V359" stroke="#8b94a0"/>
          </g>
          ${livePump(this._c, 222, 198, 180)}${mixer(350, 198)}${arrow(370, 146, 90)}${arrow(384, 217, 180)}
          ${value("flue", 252, 4)}<text class="l" x="246" y="22" text-anchor="end">${tr("Abgas", "Flue gas")}</text>
          ${value("boiler", 252, 56)}
          ${value("return", 252, 130, tr("Rücklauf", "Return"))}<text class="l" x="252" y="172" id="rett"></text>
          ${value("chamber", 252, 232)}<text class="l" x="246" y="250" text-anchor="end">${tr("Brennraum", "Chamber")}</text>
        </svg>
        <div class="meters">
          <button class="m" data-e="output"><div><span>${tr("Leistung", "Output")}</span><b id="vo"></b></div>
            <div class="track"><div class="fill" id="fo"></div></div><small></small></button>
          <button class="m" data-e="oxygen"><div><span>${tr("Restsauerstoff", "Residual oxygen")}</span><b id="vx"></b></div>
            <div class="track"><div class="fill" id="fx"></div><div class="tick" id="tx"></div></div><small id="sx"></small></button>
        </div>
      </ha-card>`;
    this._$ = (id) => root.getElementById(id);
    bindDetails(this);
    this._built = true;
  }

  set hass(hass) {
    setLang(hass);
    if (!this._built) this._build();
    this.toggleAttribute("dark", !!hass.themes?.darkMode);
    const c = this._c, $ = this._$, root = this.shadowRoot;
    const v = Object.fromEntries(["output", "boiler", "demand", "return", "return_target", "flue", "chamber", "oxygen", "oxygen_target"]
      .map((k) => [k, num(hass, c[k])]));
    const so = hass.states[c.state];
    const phase = phaseOf(so?.state);
    const label = so && hass.formatEntityState ? hass.formatEntityState(so) : so?.state ?? "";
    const wants = v.demand !== null && v.demand >= 1; // the boiler reports 0 without demand

    let head = label, sub = "";
    if (phase === "none") { head = tr("Kessel nicht erreichbar", "Boiler not reachable"); sub = tr("Prüfe Netzwerk und Modbus am Kessel", "Check the network and Modbus on the boiler"); }
    else {
      if (phase === "heat") head = v.output === null ? tr("Kessel heizt", "Boiler is heating") : `${tr("Kessel heizt mit", "Boiler is heating at")} ${nf(v.output)} %`;
      else if (phase === "start") head = tr("Kessel startet", "Boiler is starting");
      else if (phase === "out") head = tr("Kessel brennt aus", "Boiler is burning out");
      if (!wants) sub = tr("Gerade wird keine Wärme angefordert", "No heat is requested right now");
      else if (v.boiler !== null && v.boiler < v.demand) sub = tr(`Noch ${nf(v.demand - v.boiler, 1)} °C bis zur Bedarfstemperatur`, `${nf(v.demand - v.boiler, 1)} °C below the demand temperature`);
      else sub = tr("Bedarfstemperatur erreicht", "Demand temperature reached");
    }
    root.querySelector("h2").textContent = head;
    root.querySelector("p").textContent = sub;
    root.querySelectorAll(".steps span").forEach((el, i) => el.classList.toggle("now", STEPS[i][1].includes(so?.state)));

    const burning = phase === "heat" || phase === "out" || phase === "start";
    root.querySelector("svg").classList.toggle("fire", burning);
    root.querySelector("svg").classList.toggle("flow", updatePump(hass, c, $) ?? (phase === "heat" && wants));
    const size = phase === "start" ? 0.45 : 0.45 + 0.55 * Math.min((v.output ?? 0) / 100, 1);
    $("flame").style.transform = `scale(${burning ? size : 0.1})`;
    $("flame").style.opacity = burning ? 1 : 0;

    for (const k of ["flue", "boiler", "return", "chamber"]) $(`v-${k}`).textContent = whole(v[k]);
    $("l-boiler").textContent = wants ? `${tr("Kessel, Bedarf", "Boiler, demand")} ${nf(v.demand)} °C`
      : v.demand === null ? tr("Kessel", "Boiler") : tr("Kessel, kein Bedarf", "Boiler, no demand");
    $("rett").textContent = `${tr("Soll", "Target")} ${fmt(v.return_target, "°C")}`;

    $("vo").textContent = fmt(v.output, "%");
    $("fo").style.width = `${Math.min(Math.max(v.output ?? 0, 0), 100)}%`;
    const ox = (x) => (Math.min(Math.max(x ?? 0, 0), 21) / 21) * 100; // air contains 21 % O2
    $("vx").textContent = fmt(v.oxygen, "%", 1);
    $("fx").style.width = `${ox(v.oxygen)}%`;
    const target = v.oxygen_target > 0;
    $("tx").style.display = target ? "" : "none";
    $("tx").style.left = `${ox(v.oxygen_target)}%`;
    $("sx").textContent = target ? `${tr("Soll", "Target")} ${nf(v.oxygen_target, 1)} %` : v.oxygen_target === null ? "" : tr("Zurzeit kein Sollwert", "No target at the moment");
  }
}

/* ---------- Buffer tank and heating circuit ---------- */

class HerzPictureCard extends HTMLElement {
  setConfig(config) {
    need(config, this.constructor.keys);
    this._c = config;
    this._built = false;
  }
  getCardSize() { return 6; }
  getGridOptions() { return { columns: "full", rows: "auto" }; }

  set hass(hass) {
    setLang(hass);
    const { keys, title, picture } = this.constructor;
    if (!this._built) {
      const root = this.shadowRoot || this.attachShadow({ mode: "open" });
      root.innerHTML = `
        <style>${COLORS}${PICTURE}
          ha-card { padding: 16px 16px 14px; }
          header { min-height: 48px; margin-bottom: 12px; }
          header button { font-size: .9rem; color: var(--secondary-text-color); margin-top: 2px; }
        </style>
        <ha-card><header><h2></h2><button data-e="outdoor"></button></header>
          <svg viewBox="0 0 400 260" role="group" aria-label="${title}">${picture(this._c)}</svg></ha-card>`;
      root.querySelector("h2").textContent = this._c.title || title;
      bindDetails(this);
      this._built = true;
    }
    this.toggleAttribute("dark", !!hass.themes?.darkMode);
    const v = Object.fromEntries(keys.map((k) => [k, num(hass, this._c[k])]));
    this.shadowRoot.querySelector("header button").textContent = `${tr("Außentemperatur", "Outdoor temperature")} ${fmt(v.outdoor, "°C")}`;
    const $ = (id) => this.shadowRoot.getElementById(id);
    this.shadowRoot.querySelector("svg").classList.toggle("flow", updatePump(hass, this._c, $) === true);
    this._update(v, $);
  }
}

// Colour of the water between blue (25 °C) and red (85 °C)
const waterColor = (v) => {
  if (v === null) return "#8b94a0";
  const f = Math.min(Math.max((v - 25) / 60, 0), 1);
  return `rgb(${[[31, 196], [103, 34], [214, 24]].map(([a, b]) => Math.round(a + (b - a) * f)).join()})`;
};

class HerzBufferCard extends HerzPictureCard {
  static keys = ["top", "middle", "bottom", "top_target", "bottom_target", "outdoor"];
  static get title() { return tr("Pufferspeicher", "Buffer tank"); }
  static picture = (config) => `
    <defs>
      <linearGradient id="water" x1="0" y1="0" x2="0" y2="1"><stop id="s-top" offset=".12"/><stop id="s-middle" offset=".5"/><stop id="s-bottom" offset=".88"/></linearGradient>
      <linearGradient id="steel"><stop stop-color="#a9b1bb"/><stop offset=".45" stop-color="#eceff2"/><stop offset="1" stop-color="#9aa3ae"/></linearGradient>
    </defs>
    ${pipe("hot", "M4 50H142")}${pipe("cold", "M4 216H142")}
    <path class="run" d="M4 50H136"/><path class="run back" d="M4 216H136"/>${livePump(config, 72, 50, 0)}
    <path d="M136 20V240Q190 256 246 240V20Z" fill="url(#steel)" stroke="#6b7684"/>
    <path d="M136 20Q190 32 246 20V13Q190 1 136 13Z" fill="#40322e"/><path d="M136 13Q190 25 246 13Q190 1 136 13Z" fill="#5d4a44"/>
    <path d="M147 31Q162 33 178 34V239Q162 238 147 235Z" fill="url(#water)" stroke="#2a2a2e" stroke-width="1.5"/>
    <rect x="184" y="42" width="13" height="9" rx="1" fill="#39424e"/><path d="M187 45h3M187 48h7M192 45h2" stroke="#cfd6de"/>
    <circle cx="191" cy="66" r="7" fill="#17171a"/><circle cx="191" cy="66" r="2" fill="#8b94a0"/>
    <circle cx="215" cy="66" r="7" fill="#fff" stroke="#6b7684"/><path d="M215 66l4-4" stroke="#d8402a" stroke-width="1.5"/>
    <circle cx="215" cy="152" r="7" fill="#17171a"/><circle cx="215" cy="218" r="7" fill="#17171a"/>
    ${value("top", 262, 40)}${value("middle", 262, 124, tr("Mitte", "Middle"))}${value("bottom", 262, 206)}`;

  _update(v, $) {
    for (const k of ["top", "middle", "bottom"]) {
      $(`v-${k}`).textContent = whole(v[k]);
      $(`s-${k}`).setAttribute("stop-color", waterColor(v[k]));
    }
    $("l-top").textContent = `${tr("Oben, Soll", "Top, target")} ${fmt(v.top_target, "°C")}`;
    $("l-bottom").textContent = `${tr("Unten, Soll", "Bottom, target")} ${fmt(v.bottom_target, "°C")}`;
  }
}

class HerzCircuitCard extends HerzPictureCard {
  static keys = ["flow", "return", "outdoor"];
  static get title() { return tr("Heizkreis", "Heating circuit"); }
  static picture = () => `
    ${pipe("cold", "M256 100H274V256")}${pipe("cold", "M112 200H274")}${pipe("hot", "M112 256V24H132")}
    ${Array.from({ length: 8 }, (_, i) => {
      const x = 136 + i * 15.5;
      return `<path d="M${x} 16q0-7 6-7t6 7V108q0 7-6 7t-6-7z" fill="#f4f6f8" stroke="#6b7684"/><path d="M${x + 13.7} 28V96" stroke="#2a2a2e" stroke-width="3"/>`;
    }).join("")}
    <path d="M132 19H262M132 101H262" stroke="#6b7684" stroke-width="9"/><path d="M132 19H262M132 101H262" stroke="#e3e7eb" stroke-width="7"/>
    ${pump(112, 146, -90)}${mixer(112, 200, 90)}${arrow(92, 238, -90)}${arrow(144, 218, 180)}
    ${value("flow", 14, 46, tr("Vorlauf", "Flow"))}${value("return", 292, 140, tr("Rücklauf", "Return"))}`;

  _update(v, $) {
    for (const k of ["flow", "return"]) $(`v-${k}`).textContent = whole(v[k]);
  }
}

/* ---------- History with a band for the phases ---------- */

class HerzHistoryCard extends HTMLElement {
  setConfig(config) {
    need(config, ["state", "boiler", "return"]);
    this._c = { hours: 24, ...config };
  }
  getCardSize() { return 5; }
  getGridOptions() { return { columns: "full", rows: "auto" }; }

  connectedCallback() {
    this._timer = setInterval(() => this._load(), 120000);
    if (this._hass) this._load();
  }
  disconnectedCallback() { clearInterval(this._timer); this._ro?.disconnect(); this._ro = null; }

  set hass(hass) {
    setLang(hass);
    const first = !this._hass;
    this._hass = hass;
    this.toggleAttribute("dark", !!hass.themes?.darkMode);
    if (first) { this._build(); this._load(); }
    this._legend();
  }

  _build() {
    const root = this.attachShadow({ mode: "open" });
    root.innerHTML = `
      <style>
        ${COLORS}
        ha-card { padding: 16px; }
        .key { display: flex; flex-wrap: wrap; gap: 4px 16px; margin: 6px 0 8px; font-size: .85rem; color: var(--secondary-text-color); }
        .key b { color: var(--primary-text-color); font-weight: 600; }
        .key i { display: inline-block; width: 14px; height: 3px; border-radius: 2px; margin-right: 6px; vertical-align: middle; }
        .key .sq { width: 10px; height: 10px; border-radius: 3px; vertical-align: -1px; }
        .plot { position: relative; height: 190px; touch-action: pan-y; }
        svg { display: block; width: 100%; height: 100%; }
        text { font-size: 11px; font-family: inherit; fill: var(--secondary-text-color); font-variant-numeric: tabular-nums; }
        .tip { position: absolute; top: 0; pointer-events: none; padding: 6px 9px; border-radius: 8px; font-size: .8rem; line-height: 1.45; white-space: nowrap;
               background: var(--surface); color: var(--primary-text-color); box-shadow: 0 2px 10px rgba(0,0,0,.28); display: none; }
        .empty { position: absolute; inset: 0; display: grid; place-items: center; font-size: .9rem; color: var(--secondary-text-color); }
      </style>
      <ha-card>
        <h3></h3><div class="key" id="lines"></div>
        <div class="plot"><svg role="img" aria-label="${tr("Verlauf von Kessel- und Rücklauftemperatur mit Kesselphasen", "History of boiler and return temperature with boiler phases")}"></svg><div class="tip"></div><div class="empty">${tr("Verlauf wird geladen", "Loading history")}</div></div>
        <div class="key" id="phases" style="margin:8px 0 0"></div>
      </ha-card>`;
    const plot = root.querySelector(".plot");
    plot.addEventListener("pointermove", (e) => this._hover(e));
    plot.addEventListener("pointerdown", (e) => this._hover(e));
    plot.addEventListener("pointerleave", () => this._hover(null));
    this._observe();
  }

  _observe() {
    if (this._ro || !this.shadowRoot) return;
    this._ro = new ResizeObserver(() => this._draw());
    this._ro.observe(this.shadowRoot.querySelector(".plot"));
  }

  _legend() {
    const el = this.shadowRoot.getElementById("lines");
    const items = [["boiler", tr("Kessel", "Boiler")], ["return", tr("Rücklauf", "Return")]];
    const key = items.map(([k]) => this._hass.states[this._c[k]]?.state).join();
    if (key === this._lk) return;
    this._lk = key;
    el.innerHTML = items.map(([k, n]) =>
      `<button data-k="${k}"><i style="background:var(--${k})"></i>${n} <b>${fmt(num(this._hass, this._c[k]), "°C", 1)}</b></button>`).join("");
    el.querySelectorAll("button").forEach((b) => b.addEventListener("click", () => moreInfo(this, this._c[b.dataset.k])));
  }

  async _load() {
    if (!this._hass || !this.isConnected) return;
    this._observe();
    const c = this._c, end = Date.now() / 1000, start = end - c.hours * 3600;
    const ids = [c.state, c.boiler, c.return];
    let r;
    try {
      r = await this._hass.callWS({
        type: "history/history_during_period", start_time: new Date(start * 1000).toISOString(),
        entity_ids: ids, minimal_response: true, no_attributes: true, significant_changes_only: false,
      });
    } catch (e) {
      this.shadowRoot.querySelector(".empty").textContent = tr("Verlauf nicht verfügbar", "History not available");
      return;
    }
    const pts = (id) => (r[id] || []).map((p) => ({ t: Math.max(p.lu ?? p.lc, start), s: p.s }));
    const nums = (id) => pts(id).map((p) => ({ t: p.t, v: Number.isFinite(parseFloat(p.s)) ? parseFloat(p.s) : null }));
    this._d = { end, boiler: nums(c.boiler), ret: nums(c.return), state: pts(c.state) };
    const first = Math.min(...[this._d.boiler, this._d.ret, this._d.state].map((a) => a[0]?.t ?? end));
    this._d.first = first;
    this._d.start = Math.min(first, end - 1800); // not before the first reading, at least 30 min
    this._draw();
  }

  _draw() {
    const d = this._d, root = this.shadowRoot;
    if (!d) return;
    const plot = root.querySelector(".plot"), svg = root.querySelector("svg");
    const W = plot.clientWidth, H = plot.clientHeight;
    if (!W) return;
    const L = 30, R = 6, T = 8, B = 42, band = H - 32;
    const vals = [...d.boiler, ...d.ret].map((p) => p.v).filter((v) => v !== null);
    root.querySelector(".empty").style.display = vals.length ? "none" : "";
    if (!vals.length) { root.querySelector(".empty").textContent = tr("Noch keine Messwerte", "No readings yet"); svg.innerHTML = ""; return; }
    let lo = Math.floor(Math.min(...vals) / 10) * 10, hi = Math.ceil(Math.max(...vals) / 10) * 10;
    if (hi - lo < 20) hi = lo + 20;
    const step = hi - lo > 60 ? 20 : 10;
    const x = (t) => L + ((t - d.start) / (d.end - d.start)) * (W - L - R);
    const y = (v) => T + (1 - (v - lo) / (hi - lo)) * (H - T - B);
    this._x = { x, y, L, R, W, H };

    let out = "";
    for (let v = lo; v <= hi; v += step) {
      out += `<path d="M${L} ${y(v).toFixed(1)}H${W - R}" stroke="var(--line)"/><text x="${L - 6}" y="${y(v) + 4}" text-anchor="end">${v}°</text>`;
    }
    const span = (d.end - d.start) / 3600;
    const every = [0.25, 0.5, 1, 2, 3, 6, 12].find((h) => span / h <= Math.max(W / 75, 3)) || 12;
    const day = new Date(d.start * 1000); day.setHours(0, 0, 0, 0);
    for (let t = day / 1000; t < d.end; t += every * 3600) {
      if (t < d.start || x(t) < L + 12 || x(t) > W - 20) continue;
      out += `<text x="${x(t)}" y="${H - 4}" text-anchor="middle">${this._time(t)}</text>`;
    }
    const path = (a) => {
      let p = "", pen = false;
      for (const q of a) {
        if (q.v === null) { pen = false; continue; }
        p += `${pen ? "L" : "M"}${x(q.t).toFixed(1)} ${y(q.v).toFixed(1)}`; pen = true;
      }
      const z = a.at(-1);
      return z && z.v !== null ? `${p}L${x(d.end).toFixed(1)} ${y(z.v).toFixed(1)}` : p;
    };
    // Merge consecutive states of the same phase
    const segs = [];
    d.state.forEach((p) => {
      const ph = phaseOf(p.s);
      if (segs.at(-1)?.ph !== ph) segs.push({ ph, t: p.t });
    });
    segs.forEach((s, i) => {
      const a = x(s.t), b = i + 1 < segs.length ? x(segs[i + 1].t) - 2 : x(d.end);
      if (b > a) out += `<rect x="${a.toFixed(1)}" y="${band}" width="${Math.max(b - a, 1).toFixed(1)}" height="10" rx="3" fill="var(--p-${s.ph})"/>`;
    });
    for (const [k, a] of [["return", d.ret], ["boiler", d.boiler]]) {
      out += `<path d="${path(a)}" fill="none" stroke="var(--${k})" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"/>`;
    }
    svg.setAttribute("viewBox", `0 0 ${W} ${H}`);
    svg.innerHTML = `${out}<path id="hair" stroke="var(--secondary-text-color)" d=""/><circle id="cb" r="4" fill="var(--boiler)" stroke="var(--surface)" stroke-width="2" cx="-20"/><circle id="cr" r="4" fill="var(--return)" stroke="var(--surface)" stroke-width="2" cx="-20"/>`;

    root.querySelector("h3").textContent = span >= this._c.hours - 0.5 ? tr(`Letzte ${this._c.hours} Stunden`, `Last ${this._c.hours} hours`)
      : tr(`Aufzeichnung seit ${this._time(d.first)} Uhr`, `Recorded since ${this._time(d.first)}`);
    const seen = ["start", "heat", "out", "off"].filter((p) => segs.some((s) => s.ph === p));
    root.getElementById("phases").innerHTML = seen.map((p) => {
      const min = Math.round(segs.reduce((sum, s, i) => (s.ph === p ? sum + ((segs[i + 1]?.t ?? d.end) - s.t) : sum), 0) / 60);
      const dur = min >= 60 ? `${Math.floor(min / 60)} h ${String(min % 60).padStart(2, "0")} min` : `${min} min`;
      return `<span><i class="sq" style="background:var(--p-${p})"></i>${phaseName(p)} <b>${dur}</b></span>`;
    }).join("");
  }

  _time(t) { return new Date(t * 1000).toLocaleTimeString(lang, { hour: "2-digit", minute: "2-digit", hour12 }); }

  _hover(e) {
    const root = this.shadowRoot, tip = root.querySelector(".tip"), hair = root.getElementById("hair");
    if (!this._x || !hair) return;
    const cb = root.getElementById("cb"), cr = root.getElementById("cr");
    if (!e) { tip.style.display = "none"; hair.setAttribute("d", ""); cb.setAttribute("cx", -20); cr.setAttribute("cx", -20); return; }
    const { x, y, L, R, W, H } = this._x, d = this._d;
    const px = Math.min(Math.max(e.clientX - root.querySelector(".plot").getBoundingClientRect().left, L), W - R);
    const t = d.start + ((px - L) / (W - L - R)) * (d.end - d.start);
    const at = (a) => a.findLast((p) => p.t <= t);
    const b = at(d.boiler)?.v ?? null, r = at(d.ret)?.v ?? null;
    hair.setAttribute("d", `M${px} 4V${H - 22}`);
    for (const [el, v] of [[cb, b], [cr, r]]) { el.setAttribute("cx", v === null ? -20 : px); if (v !== null) el.setAttribute("cy", y(v)); }
    const s = at(d.state)?.s, so = this._hass.states[this._c.state];
    const label = s && so && this._hass.formatEntityState ? this._hass.formatEntityState(so, s) : s ?? "–";
    tip.innerHTML = `<b>${this._time(t)}${tr(" Uhr", "")}</b><br>${tr("Kessel", "Boiler")} ${fmt(b, "°C", 1)}<br>${tr("Rücklauf", "Return")} ${fmt(r, "°C", 1)}<br><span></span>`;
    tip.querySelector("span").textContent = label;
    tip.style.display = "block";
    tip.style.left = `${px > W / 2 ? px - tip.offsetWidth - 12 : px + 12}px`;
  }
}

/* ---------- Operating hours ---------- */

class HerzHoursCard extends HTMLElement {
  setConfig(config) {
    need(config, ["nominal", "modulation", "partial", "burn", "running", "total"]);
    this._c = config;
  }
  getCardSize() { return 3; }
  getGridOptions() { return { columns: "full", rows: "auto" }; }

  set hass(hass) {
    setLang(hass);
    const c = this._c, dark = !!hass.themes?.darkMode;
    this.toggleAttribute("dark", dark);
    const v = Object.fromEntries(["nominal", "modulation", "partial", "burn", "running", "total"].map((k) => [k, num(hass, c[k])]));
    const key = JSON.stringify([v, dark]);
    if (key === this._key) return;
    this._key = key;
    const parts = [
      ["nominal", tr("Nennlast", "Nominal load"), "var(--p-out)", "#fff"],
      ["modulation", tr("Modulation", "Modulation"), "var(--p-heat)", dark ? "#191919" : "#fff"],
      ["partial", tr("Teillast", "Partial load"), "var(--p-start)", "#191919"],
      ["burn", tr("An-/Ausbrennen", "Burn-on/-out"), "var(--p-off)", "var(--primary-text-color)"],
    ];
    const sum = parts.reduce((s, [k]) => s + (v[k] ?? 0), 0);
    const share = (k) => (sum > 0 ? ((v[k] ?? 0) / sum) * 100 : 0);
    const root = this.shadowRoot || this.attachShadow({ mode: "open" });
    root.innerHTML = `
      <style>
        ${COLORS}
        ha-card { padding: 16px; }
        .bar { display: flex; gap: 2px; height: 28px; margin: 12px 0 10px; }
        .bar button { min-width: 3px; height: 28px; border-radius: 4px; padding-left: 8px; line-height: 28px; font-size: .85rem; font-weight: 600; overflow: hidden; }
        .bar .thin { padding: 0; }
        ul { list-style: none; margin: 0; padding: 0; display: grid; grid-template-columns: 1fr 1fr; gap: 6px 16px; font-size: .85rem; color: var(--secondary-text-color); }
        li button { display: flex; align-items: center; gap: 6px; width: 100%; }
        li i { width: 10px; height: 10px; border-radius: 3px; flex: none; }
        li b { margin-left: auto; font-weight: 600; color: var(--primary-text-color); font-variant-numeric: tabular-nums; white-space: nowrap; }
      </style>
      <ha-card>
        <h3>${v.running === null ? tr("Betriebsstunden", "Operating hours") : `${nf(v.running)} ${tr("Stunden Feuer", "hours of fire")}`}</h3>
        <p>${v.running !== null && v.total ? `${nf((v.running / v.total) * 100)} % ${tr(`der ${nf(v.total)} Stunden seit Inbetriebnahme`, `of the ${nf(v.total)} hours since commissioning`)}` : ""}</p>
        <div class="bar">${parts.filter(([k]) => v[k] > 0).map(([k, n, bg, ink]) => {
          const s = share(k), wide = s >= 12;
          return `<button data-k="${k}" class="${wide ? "" : "thin"}" style="flex:${s} 1 0;background:${bg};color:${ink}" title="${n}: ${nf(v[k])} h, ${nf(s, 1)} %" aria-label="${n}: ${nf(v[k])} h, ${nf(s, 1)} %">${wide ? `${nf(s)} %` : ""}</button>`;
        }).join("")}</div>
        <ul>${parts.map(([k, n, bg]) => `<li><button data-k="${k}"><i style="background:${bg}"></i>${n}<b>${fmt(v[k], "h")}</b></button></li>`).join("")}</ul>
      </ha-card>`;
    root.querySelectorAll("[data-k]").forEach((b) => b.addEventListener("click", () => moreInfo(this, c[b.dataset.k])));
  }
}

customElements.define("herz-boiler-card", HerzBoilerCard);
customElements.define("herz-buffer-card", HerzBufferCard);
customElements.define("herz-circuit-card", HerzCircuitCard);
customElements.define("herz-history-card", HerzHistoryCard);
customElements.define("herz-hours-card", HerzHoursCard);
