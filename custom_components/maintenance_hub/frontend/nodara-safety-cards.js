/*
 * Nodara Maintenance Hub · safety cards (style "Señal").
 * Three cards, no build step: overview, walk test and device sheet.
 * They only read the integration's entities and call its services.
 */

const DOMAIN = "maintenance_hub";
const STATIC = "/maintenance_hub_static";

// ---------- fonts (served by the integration, no external requests) ----------
(() => {
  if (document.getElementById("nodara-fonts")) return;
  const faces = [
    ["Barlow", 400, "barlow-latin-400-normal"],
    ["Barlow", 600, "barlow-latin-600-normal"],
    ["Barlow Condensed", 700, "barlow-condensed-latin-700-normal"],
    ["Barlow Condensed", 800, "barlow-condensed-latin-800-normal"],
  ];
  const style = document.createElement("style");
  style.id = "nodara-fonts";
  style.textContent = faces
    .map(([family, weight, file]) =>
      `@font-face{font-family:"${family}";font-weight:${weight};font-style:normal;font-display:swap;src:url(${STATIC}/fonts/${file}.woff2) format("woff2")}`)
    .join("");
  document.head.appendChild(style);
})();

// ---------- texts ----------
const TEXTS = {
  es: {
    overdue_n: (n) => `${n} ${n === 1 ? "prueba vencida" : "pruebas vencidas"}`,
    expired_n: (n) => `${n} ${n === 1 ? "equipo caducado" : "equipos caducados"}`,
    due_n: (n) => `${n} ${n === 1 ? "prueba próxima" : "pruebas próximas"}`,
    all_ok: "Todo al día",
    compliance: "Cumplimiento",
    of_devices: (a, b) => `${a} de ${b}<br>equipos al día`,
    ok: "Al día", due_soon: "Próximas", overdue: "Vencidas", end_of_life: "Caducan",
    in_days: (d) => (d === 0 ? "Hoy" : `En ${d} ${d === 1 ? "día" : "días"}`),
    overdue_days: (d) => `Vencida ${d} d`,
    test: "Probar", start_walk: "Iniciar walk test",
    confirm_test: (n) => `¿Registrar una prueba correcta de «${n}»?`,
    no_devices: "No hay equipos de seguridad. Añádelos en Ajustes › Dispositivos y servicios › Nodara Maintenance Hub.",
    walk_test: "Walk test", new_session: "Nueva sesión", zones: "Zonas", types: "Tipo de equipo",
    time_limit: "Tiempo límite", n_devices: "equipos entran en la sesión",
    alarm_armed: "La alarma está armada", alarm_hint: "Desármala antes de empezar o saltarán avisos reales.",
    start: "Iniciar walk test", running: "En curso", next: "Siguiente", next_hint: "Actívalo ahora. Se marca solo al detectarlo.",
    failed: "Fallido", skip: "Omitir", recent: "Últimos detectados", finish: "Terminar", all_items: "Todos",
    no_return_hint: "Hay equipos activados que aún no han vuelto a reposo.",
    done_ok: "Completado", done_issues: "Completado con incidencias", cancelled: "Cancelado", timed_out: "Tiempo agotado",
    correct: "Correctos", no_return: "Sin retorno", not_tested: "Sin probar", skipped: "Omitidos", issues: "Incidencias",
    report_line: (n) => `${n} pruebas registradas en el historial de cada equipo.`,
    repeat: "Repetir incidencias", no_area: "Sin zona",
    state_item: { pending: "Pendiente", triggered: "Activado", passed: "✓ Correcto", no_return: "Sin retorno", failed: "Fallido", skipped: "Omitido", not_tested: "Sin probar" },
    status: { expired: "Caducado", overdue: "Prueba vencida", unavailable: "Sin comunicación", battery_low: "Batería baja", eol_soon: "Caduca pronto", due_soon: "Prueba próxima", ok: "Al día" },
    life: "Vida útil", expires: "Caduca", last: "Última", battery: "Batería", signal: "Señal", history: "Historial",
    register: "Registrar prueba", replaced: "Sustituido", confirm_replaced: (n) => `¿«${n}» se ha sustituido hoy por uno nuevo? Su vida útil vuelve a empezar.`,
    result: { passed: "Correcta", failed: "Fallida", skipped: "Omitida" },
    origin: { auto: "Auto", manual: "Manual", walk_test: "Walk test" },
    ago_min: (m) => (m < 60 ? `${m} min` : m < 1440 ? `${Math.round(m / 60)} h` : `${Math.round(m / 1440)} d`),
    types_label: { smoke: "Humo", co: "CO", heat: "Calor", gas: "Gas", water_leak: "Fugas", contact: "Intrusión", motion: "Intrusión", glass_break: "Intrusión", siren: "Sirenas", panic: "Pánico" },
    pick_entity: "Elige el sensor de estado de un equipo (entity).",
  },
  en: {
    overdue_n: (n) => `${n} ${n === 1 ? "test overdue" : "tests overdue"}`,
    expired_n: (n) => `${n} ${n === 1 ? "device expired" : "devices expired"}`,
    due_n: (n) => `${n} ${n === 1 ? "test due soon" : "tests due soon"}`,
    all_ok: "All up to date",
    compliance: "Compliance",
    of_devices: (a, b) => `${a} of ${b}<br>devices up to date`,
    ok: "Up to date", due_soon: "Due soon", overdue: "Overdue", end_of_life: "Expiring",
    in_days: (d) => (d === 0 ? "Today" : `In ${d} ${d === 1 ? "day" : "days"}`),
    overdue_days: (d) => `Overdue ${d} d`,
    test: "Test", start_walk: "Start walk test",
    confirm_test: (n) => `Record a passed test of "${n}"?`,
    no_devices: "No safety devices yet. Add them in Settings › Devices & services › Nodara Maintenance Hub.",
    walk_test: "Walk test", new_session: "New session", zones: "Areas", types: "Device type",
    time_limit: "Time limit", n_devices: "devices in this session",
    alarm_armed: "The alarm is armed", alarm_hint: "Disarm it first or real alerts will go off.",
    start: "Start walk test", running: "Running", next: "Next", next_hint: "Trigger it now. It is marked as soon as it is detected.",
    failed: "Failed", skip: "Skip", recent: "Last detected", finish: "Finish", all_items: "All",
    no_return_hint: "Some triggered devices have not returned to rest yet.",
    done_ok: "Completed", done_issues: "Completed with issues", cancelled: "Cancelled", timed_out: "Timed out",
    correct: "Passed", no_return: "No return", not_tested: "Not tested", skipped: "Skipped", issues: "Issues",
    report_line: (n) => `${n} tests recorded in each device's history.`,
    repeat: "Repeat issues", no_area: "No area",
    state_item: { pending: "Pending", triggered: "Triggered", passed: "✓ Passed", no_return: "No return", failed: "Failed", skipped: "Skipped", not_tested: "Not tested" },
    status: { expired: "Expired", overdue: "Test overdue", unavailable: "Not reporting", battery_low: "Battery low", eol_soon: "Expiring soon", due_soon: "Test due soon", ok: "Up to date" },
    life: "Service life", expires: "Expires", last: "Last", battery: "Battery", signal: "Signal", history: "History",
    register: "Register test", replaced: "Replaced", confirm_replaced: (n) => `Was "${n}" replaced with a new one today? Its service life restarts.`,
    result: { passed: "Passed", failed: "Failed", skipped: "Skipped" },
    origin: { auto: "Auto", manual: "Manual", walk_test: "Walk test" },
    ago_min: (m) => (m < 60 ? `${m} min` : m < 1440 ? `${Math.round(m / 60)} h` : `${Math.round(m / 1440)} d`),
    types_label: { smoke: "Smoke", co: "CO", heat: "Heat", gas: "Gas", water_leak: "Leaks", contact: "Intrusion", motion: "Intrusion", glass_break: "Intrusion", siren: "Sirens", panic: "Panic" },
    pick_entity: "Choose the Status sensor of a safety device (entity).",
  },
};

// ---------- palette ----------
const LIGHT = { ground: "#E6E3DA", surface: "#FFFFFF", ink: "#111111", inv: "#121212", invText: "#FEFEFE", muted: "#55534C", dim: "#8A877D",
  redTint: "#F7E3E6", redText: "#A00D25", yellowTint: "#FBF3D1", track: "#EDEBE4", idle: "#F1EFE9", rule: "#DDD9CE" };
const DARK = { ground: "#0F1113", surface: "#1A1D20", ink: "#F2F0EA", inv: "#F2F0EA", invText: "#121212", muted: "#A9A59B", dim: "#6F6C64",
  redTint: "#3A1A1F", redText: "#FF7A8A", yellowTint: "#332C12", track: "#2A2E33", idle: "#25292D", rule: "#2E3237" };

const esc = (v) => String(v ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);

function baseCss(p) {
  return `
  :host{--ok:var(--nodara-ok,#007A47);--warn:var(--nodara-warn,#F2C300);--alert:var(--nodara-alert,#C8102E);
    --surface:var(--nodara-surface,${p.surface});--ink:var(--nodara-ink,${p.ink});--muted:${p.muted};--dim:${p.dim};
    --inv:${p.inv};--inv-text:${p.invText};--red-tint:${p.redTint};--red-text:${p.redText};--yellow-tint:${p.yellowTint};
    --track:${p.track};--idle:${p.idle};--rule:${p.rule};display:block}
  ha-card{background:var(--surface);color:var(--ink);border-radius:4px;overflow:hidden;font-family:Barlow,system-ui,sans-serif;border:none}
  .cond{font-family:"Barlow Condensed","Arial Narrow",sans-serif;text-transform:uppercase;letter-spacing:.02em}
  .tag{font-family:"Barlow Condensed","Arial Narrow",sans-serif;font-weight:700;font-size:13px;letter-spacing:.06em;text-transform:uppercase}
  .muted{color:var(--muted)}
  .band{display:flex;align-items:center;gap:12px;padding:14px 20px}
  .band .cond{font-weight:700;font-size:20px;flex:1}
  .body{padding:20px;display:flex;flex-direction:column;gap:18px}
  button{font-family:"Barlow Condensed","Arial Narrow",sans-serif;font-weight:700;font-size:17px;letter-spacing:.05em;text-transform:uppercase;
    min-height:48px;padding:0 14px;border-radius:2px;cursor:pointer;border:2px solid var(--ink);background:var(--surface);color:var(--ink)}
  button.primary{background:var(--inv);color:var(--inv-text);border-color:var(--inv)}
  button.go{background:var(--ok);color:#fff;border-color:var(--ok)}
  button.danger{color:var(--red-text);border-color:var(--alert)}
  button:focus-visible{outline:3px solid var(--warn);outline-offset:2px}
  .row{display:flex;gap:6px}.row>*{flex:1}
  .big{font-weight:800;line-height:.85}
  .empty{padding:20px;font-size:15px;line-height:1.4}`;
}

function palette(hass) {
  return hass?.themes?.darkMode ? DARK : LIGHT;
}

function lang(hass) {
  return (hass?.locale?.language || hass?.language || "en").startsWith("es") ? TEXTS.es : TEXTS.en;
}

// Integration entities, found by their translation key.
function findEntities(hass, key) {
  return Object.values(hass.entities || {})
    .filter((e) => e.platform === DOMAIN && e.translation_key === key)
    .map((e) => e.entity_id)
    .filter((id) => hass.states[id]);
}

function sibling(hass, statusEntity, key) {
  const reg = hass.entities?.[statusEntity];
  if (!reg) return undefined;
  const match = Object.values(hass.entities).find(
    (e) => e.device_id === reg.device_id && e.platform === DOMAIN && e.translation_key === key,
  );
  return match?.entity_id;
}

function areaOf(hass, entityId) {
  const reg = hass.entities?.[entityId];
  if (!reg) return null;
  if (reg.area_id) return reg.area_id;
  return reg.device_id ? hass.devices?.[reg.device_id]?.area_id ?? null : null;
}

function areaName(hass, areaId, t) {
  return areaId ? hass.areas?.[areaId]?.name ?? areaId : t.no_area;
}

/** All safety devices: device_id -> {status entity, attributes, area}. */
function safetyDevices(hass) {
  const result = {};
  for (const id of findEntities(hass, "safety_status")) {
    const st = hass.states[id];
    const a = st.attributes;
    result[a.device_id] = { statusEntity: id, state: st.state, attrs: a, area: areaOf(hass, a.source_entity) };
  }
  return result;
}

function call(hass, service, data) {
  return hass.callService(DOMAIN, service, data);
}

function stateColor(state) {
  if (["expired", "overdue", "failed"].includes(state)) return "var(--alert)";
  if (["due_soon", "eol_soon", "battery_low", "unavailable", "no_return"].includes(state)) return "var(--warn)";
  return "var(--ok)";
}

function onColor(state) {
  return stateColor(state) === "var(--warn)" ? "#111111" : "#FFFFFF";
}

const ALERT_ICON = `<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3l10 18H2z"/><path d="M12 10v5"/><path d="M12 18h.01"/></svg>`;

class NodaraBase extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._key = "";
  }
  setConfig(config) {
    this._config = config || {};
    this._key = "";
  }
  set hass(hass) {
    this._hass = hass;
    const key = this.renderKey(hass);
    if (key !== this._key) {
      this._key = key;
      this.render();
    }
  }
  getCardSize() {
    return 6;
  }
  /** Re-render only when something the card shows has changed. */
  renderKey(hass) {
    const ids = findEntities(hass, "safety_status")
      .concat(findEntities(hass, "safety_walk_test"), findEntities(hass, "safety_compliance"), findEntities(hass, "safety_pending"));
    return JSON.stringify([hass.themes?.darkMode, ids.map((id) => hass.states[id]?.last_updated), this._local]);
  }
  shell(inner) {
    this.shadowRoot.innerHTML = `<style>${baseCss(palette(this._hass))}${this.css ? this.css() : ""}</style><ha-card>${inner}</ha-card>`;
  }
  bind(selector, handler) {
    this.shadowRoot.querySelectorAll(selector).forEach((el) => el.addEventListener("click", (ev) => handler(el, ev)));
  }
}

// =============================== OVERVIEW ===================================
class NodaraSafetyOverviewCard extends NodaraBase {
  static getStubConfig() {
    return {};
  }
  css() {
    return `
    .counters{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:6px}
    .counter{display:flex;flex-direction:column;align-items:flex-start;padding:8px 8px 6px;border-radius:0;min-height:auto}
    .counter .cond{font-weight:800;font-size:34px;line-height:1;text-transform:none}
    .counter .tag{font-size:12px}
    .counter[aria-pressed=true]{outline:3px solid var(--ink);outline-offset:2px}
    .item{display:flex;align-items:center;gap:12px;padding:10px 12px}
    .item .bar{width:12px;align-self:stretch}
    .item .main{flex:1;display:flex;flex-direction:column;min-width:0}
    .item .name{font-size:15px;font-weight:600}
    .item .sub{font-size:13px;color:var(--muted)}
    .item button{min-height:40px;font-size:15px;padding:0 12px}
    .list{display:flex;flex-direction:column;gap:8px}`;
  }
  render() {
    const hass = this._hass;
    const t = lang(hass);
    const compId = this._config.entity || findEntities(hass, "safety_compliance")[0];
    const pendId = findEntities(hass, "safety_pending")[0];
    const comp = hass.states[compId];
    if (!comp) {
      this.shell(`<div class="empty">${esc(t.no_devices)}</div>`);
      return;
    }
    const a = comp.attributes;
    const pending = hass.states[pendId]?.attributes.devices || [];
    const filter = this._local;
    const shown = filter ? pending.filter((p) => (filter === "end_of_life" ? ["eol_soon", "expired"].includes(p.state) : p.state === filter)) : pending;

    let bandColor = "var(--ok)", bandText = t.all_ok, bandInk = "#FFFFFF";
    if (a.overdue) [bandColor, bandText] = ["var(--alert)", t.overdue_n(a.overdue)];
    else if (pending.some((p) => p.state === "expired")) [bandColor, bandText] = ["var(--alert)", t.expired_n(pending.filter((p) => p.state === "expired").length)];
    else if (a.due_soon) [bandColor, bandText, bandInk] = ["var(--warn)", t.due_n(a.due_soon), "#111111"];

    const counter = (key, value, bg, fg, border) =>
      `<button class="counter" data-filter="${key}" aria-pressed="${filter === key}" style="background:${bg};color:${fg};border:2px solid ${border}">
        <span class="cond">${value}</span><span class="tag">${t[key]}</span></button>`;

    const rows = shown
      .slice(0, this._config.max_items || 6)
      .map((p) => {
        const late = p.state === "overdue" || p.state === "expired";
        const tint = late ? "var(--red-tint)" : "var(--yellow-tint)";
        const area = areaName(hass, safetyDevices(hass)[p.device_id]?.area, t);
        const when = late ? `${esc(area)} · ${esc(t.status[p.state])}` : esc(area);
        const right = late
          ? `<button class="primary" data-test="${esc(p.device_id)}" data-name="${esc(p.name)}">${t.test}</button>`
          : `<span class="cond" style="font-weight:700;font-size:16px">${esc(p.days_to_test < 0 ? t.overdue_days(-p.days_to_test) : t.in_days(p.days_to_test))}</span>`;
        return `<div class="item" style="background:${tint}"><span class="bar" style="background:${stateColor(p.state)}"></span>
          <div class="main"><span class="name">${esc(p.name)}</span><span class="sub">${when}</span></div>${right}</div>`;
      })
      .join("");

    const walk = this._config.walk_test_path
      ? `<button class="primary" data-walk>${t.start_walk}</button>`
      : "";

    this.shell(`
      <div class="band" style="background:${bandColor};color:${bandInk}">${a.overdue || bandColor === "var(--warn)" ? ALERT_ICON : ""}
        <span class="cond">${esc(bandText)}</span><span class="tag" style="font-size:12px;opacity:.85">Nodara</span></div>
      <div class="body">
        <div style="display:flex;align-items:flex-end;justify-content:space-between">
          <div style="display:flex;flex-direction:column"><span class="tag muted">${t.compliance}</span>
            <span class="cond big" style="font-size:104px">${esc(comp.state)}<span style="font-size:48px">%</span></span></div>
          <span class="cond muted" style="font-weight:700;font-size:18px;text-align:right;line-height:1.1">${t.of_devices(a.total - a.overdue - a.unavailable - pending.filter((p) => p.state === "expired").length, a.total)}</span>
        </div>
        <div class="counters">
          ${counter("ok", a.ok, "var(--ok)", "#FFFFFF", "var(--ok)")}
          ${counter("due_soon", a.due_soon, "var(--warn)", "#111111", "var(--warn)")}
          ${counter("overdue", a.overdue, "var(--alert)", "#FFFFFF", "var(--alert)")}
          ${counter("end_of_life", a.end_of_life, "var(--surface)", "var(--ink)", "var(--ink)")}
        </div>
        ${rows ? `<div class="list">${rows}</div>` : ""}
        ${walk}
      </div>`);

    this.bind("[data-filter]", (el) => {
      const key = el.dataset.filter;
      this._local = this._local === key || key === "ok" ? undefined : key;
      this._key = "";
      this.hass = this._hass;
    });
    this.bind("[data-test]", (el) => {
      if (confirm(t.confirm_test(el.dataset.name))) call(hass, "safety_register_test", { device_id: el.dataset.test });
    });
    this.bind("[data-walk]", () => {
      history.pushState(null, "", this._config.walk_test_path);
      window.dispatchEvent(new CustomEvent("location-changed"));
    });
  }
}

// =============================== WALK TEST ==================================
class NodaraSafetyWalkTestCard extends NodaraBase {
  static getStubConfig() {
    return {};
  }
  constructor() {
    super();
    this._sel = null; // { areas:Set, groups:Set, timeout }
    this._showSetup = false;
  }
  connectedCallback() {
    this._timer = setInterval(() => {
      const wt = this._wt();
      if (wt?.state === "running") this.render();
    }, 1000);
  }
  disconnectedCallback() {
    clearInterval(this._timer);
  }
  renderKey(hass) {
    return super.renderKey(hass) + JSON.stringify([this._sel && [...this._sel.areas, "|", ...this._sel.groups, this._sel.timeout], this._showSetup]);
  }
  _wt() {
    const id = findEntities(this._hass, "safety_walk_test")[0];
    return id ? this._hass.states[id] : undefined;
  }
  css() {
    return `
    .chips{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:6px}
    .chips.three{grid-template-columns:repeat(3,minmax(0,1fr))}
    .chips button[aria-pressed=true]{background:var(--ink);color:var(--surface)}
    .seg{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));border:2px solid var(--ink)}
    .seg button{border:none;border-radius:0}
    .seg button[aria-pressed=true]{background:var(--ink);color:var(--surface)}
    .count{display:flex;align-items:baseline;gap:10px;padding:12px 0;border-top:2px solid var(--ink);border-bottom:2px solid var(--ink)}
    .note{display:flex;gap:12px;padding:12px}
    .note .bar{width:12px;flex:none}
    .next{border:2px dashed var(--ink);padding:14px;display:flex;flex-direction:column;gap:8px}
    .tiles{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:6px}
    .tile{padding:8px 10px;display:flex;flex-direction:column;gap:2px}
    .tile .tag{font-size:12px}.tile .name{font-size:14px;font-weight:600}
    .strip{display:grid;gap:3px}.strip span{height:10px}
    .line{display:flex;align-items:center;gap:10px;padding:10px 12px}
    .line .name{flex:1;font-size:15px;font-weight:600}`;
  }
  render() {
    const hass = this._hass;
    const t = lang(hass);
    const wt = this._wt();
    const devices = safetyDevices(hass);
    if (!Object.keys(devices).length || !wt) {
      this.shell(`<div class="empty">${esc(t.no_devices)}</div>`);
      return;
    }
    if (wt.state === "running") this.renderRunning(t, wt, devices);
    else if (wt.attributes.items && !this._showSetup) this.renderResult(t, wt, devices);
    else this.renderSetup(t, devices);
  }

  renderSetup(t, devices) {
    const hass = this._hass;
    const all = Object.values(devices);
    const areas = [...new Set(all.map((d) => d.area))];
    const groups = [...new Set(all.map((d) => t.types_label[d.attrs.device_type]))];
    if (!this._sel) this._sel = { areas: new Set(areas), groups: new Set(groups), timeout: 30 };
    const sel = this._sel;
    const chosen = all.filter((d) => sel.areas.has(d.area) && sel.groups.has(t.types_label[d.attrs.device_type]));
    const armed = Object.entries(hass.states).some(([id, s]) => id.startsWith("alarm_control_panel.") && String(s.state).startsWith("armed"));
    const chip = (kind, value, label) =>
      `<button data-${kind}="${esc(value ?? "")}" aria-pressed="${sel[kind === "area" ? "areas" : "groups"].has(value)}">${sel[kind === "area" ? "areas" : "groups"].has(value) ? "✓ " : ""}${esc(label)}</button>`;

    this.shell(`
      <div class="band" style="background:var(--inv);color:var(--inv-text)"><span class="cond">${t.walk_test}</span><span class="tag" style="font-size:12px;opacity:.85">Nodara</span></div>
      <div class="body">
        <span class="cond big" style="font-size:40px;line-height:.95">${t.new_session}</span>
        <div style="display:flex;flex-direction:column;gap:8px"><span class="tag muted">${t.zones}</span>
          <div class="chips">${areas.map((a) => chip("area", a, areaName(hass, a, t))).join("")}</div></div>
        <div style="display:flex;flex-direction:column;gap:8px"><span class="tag muted">${t.types}</span>
          <div class="chips three">${groups.map((g) => chip("group", g, g)).join("")}</div></div>
        <div style="display:flex;flex-direction:column;gap:8px"><span class="tag muted">${t.time_limit}</span>
          <div class="seg">${[15, 30, 60].map((m) => `<button data-timeout="${m}" aria-pressed="${sel.timeout === m}">${m} min</button>`).join("")}</div></div>
        <div class="count"><span class="cond big" style="font-size:44px;line-height:1">${chosen.length}</span><span class="muted" style="font-size:15px">${t.n_devices}</span></div>
        ${armed ? `<div class="note" style="background:var(--yellow-tint)"><span class="bar" style="background:var(--warn)"></span><div style="display:flex;flex-direction:column;gap:2px"><span style="font-size:15px;font-weight:700">${t.alarm_armed}</span><span class="muted" style="font-size:14px;line-height:1.35">${t.alarm_hint}</span></div></div>` : ""}
        <button class="go" data-start ${chosen.length ? "" : "disabled"} style="min-height:56px;font-size:20px">${t.start}</button>
      </div>`);

    const toggle = (set, value) => (set.has(value) ? set.delete(value) : set.add(value));
    this.bind("[data-area]", (el) => { toggle(sel.areas, el.dataset.area || null); this.refresh(); });
    this.bind("[data-group]", (el) => { toggle(sel.groups, el.dataset.group); this.refresh(); });
    this.bind("[data-timeout]", (el) => { sel.timeout = Number(el.dataset.timeout); this.refresh(); });
    this.bind("[data-start]", () => {
      this._showSetup = false;
      call(hass, "safety_walk_test_start", { device_ids: chosen.map((d) => d.attrs.device_id), timeout: sel.timeout });
    });
  }

  refresh() {
    this._key = "";
    this.hass = this._hass;
  }

  renderRunning(t, wt, devices) {
    const hass = this._hass;
    const a = wt.attributes;
    const ids = Object.keys(a.items);
    const left = Math.max(0, Math.round((new Date(a.deadline) - Date.now()) / 1000));
    const clock = `${String(Math.floor(left / 60)).padStart(2, "0")}:${String(left % 60).padStart(2, "0")}`;
    const done = ids.filter((id) => a.items[id].state !== "pending").length;
    const next = ids.find((id) => a.items[id].state === "pending");
    const strip = ids
      .map((id) => a.items[id].state)
      .sort((x, y) => ["passed", "triggered", "skipped", "failed", "pending"].indexOf(x) - ["passed", "triggered", "skipped", "failed", "pending"].indexOf(y))
      .map((s) => `<span style="background:${s === "pending" ? "var(--track)" : s === "triggered" ? "var(--warn)" : s === "failed" ? "var(--alert)" : "var(--ok)"}"></span>`)
      .join("");
    const recent = ids
      .filter((id) => ["triggered", "passed"].includes(a.items[id].state))
      .sort((x, y) => (a.items[y].seconds ?? 0) - (a.items[x].seconds ?? 0))
      .slice(0, 3)
      .map((id) => {
        const it = a.items[id];
        const waiting = it.state === "triggered";
        return `<div class="line" style="background:${waiting ? "var(--warn)" : "var(--ok)"};color:${waiting ? "#111111" : "#FFFFFF"}"><span class="name">${esc(a.names[id])}</span><span class="tag">${waiting ? t.no_return : "✓ " + Math.floor(it.seconds / 60) + ":" + String(it.seconds % 60).padStart(2, "0")}</span></div>`;
      })
      .join("");
    const nextBlock = next
      ? `<div class="next"><span class="tag muted">${t.next} · ${esc(areaName(hass, devices[next]?.area, t))}</span>
          <span class="cond big" style="font-size:30px;line-height:1">${esc(a.names[next])}</span>
          <span class="muted" style="font-size:15px;line-height:1.35">${t.next_hint}</span>
          <div class="row"><button class="danger" data-mark="failed" data-id="${esc(next)}">${t.failed}</button><button data-mark="skipped" data-id="${esc(next)}">${t.skip}</button></div></div>`
      : `<div class="next"><span class="muted" style="font-size:15px">${t.no_return_hint}</span></div>`;

    this.shell(`
      <div class="band" style="background:var(--ok);color:#FFFFFF"><span class="cond">${t.running}</span><span class="cond" style="flex:none;font-size:20px;font-weight:700">${clock}</span></div>
      <div class="body">
        <div style="display:flex;flex-direction:column"><span class="tag muted">${esc(a.label || t.walk_test)}</span>
          <span class="cond big" style="font-size:80px">${done}<span style="font-size:40px;color:var(--dim)">/${ids.length}</span></span></div>
        <div class="strip" role="img" aria-label="${done}/${ids.length}" style="grid-template-columns:repeat(${ids.length},minmax(0,1fr))">${strip}</div>
        ${nextBlock}
        ${recent ? `<div style="display:flex;flex-direction:column;gap:6px"><span class="tag muted">${t.recent}</span>${recent}</div>` : ""}
        <button class="primary" data-stop>${t.finish}</button>
      </div>`);

    this.bind("[data-mark]", (el) => call(hass, "safety_walk_test_mark", { device_id: el.dataset.id, result: el.dataset.mark }));
    this.bind("[data-stop]", () => call(hass, "safety_walk_test_stop", {}));
  }

  renderResult(t, wt, devices) {
    const hass = this._hass;
    const a = wt.attributes;
    const c = a.counts;
    const ids = Object.keys(a.items);
    const problems = ids.filter((id) => ["failed", "no_return", "not_tested"].includes(a.items[id].state));
    const clean = !problems.length && wt.state === "completed";
    const title = wt.state === "cancelled" ? t.cancelled : wt.state === "timed_out" ? t.timed_out : clean ? t.done_ok : t.done_issues;
    const band = clean ? ["var(--ok)", "#FFFFFF"] : wt.state === "cancelled" ? ["var(--inv)", "var(--inv-text)"] : ["var(--warn)", "#111111"];
    const box = (n, label, bg, fg) => `<div style="background:${bg};color:${fg};padding:8px 10px;display:flex;flex-direction:column"><span class="cond big" style="font-size:32px;line-height:1">${n}</span><span class="tag" style="font-size:12px">${label}</span></div>`;
    const list = problems
      .map((id) => {
        const s = a.items[id].state;
        return `<div class="note" style="background:${s === "failed" ? "var(--red-tint)" : "var(--yellow-tint)"}"><span class="bar" style="background:${s === "failed" ? "var(--alert)" : "var(--warn)"}"></span>
          <div style="display:flex;flex-direction:column;gap:2px"><span style="font-size:15px;font-weight:700">${esc(a.names[id])}</span>
          <span class="muted" style="font-size:14px">${esc(t.state_item[s])}${a.items[id].note ? " · " + esc(a.items[id].note) : ""}</span></div></div>`;
      })
      .join("");

    this.shell(`
      <div class="band" style="background:${band[0]};color:${band[1]}">${clean ? "" : ALERT_ICON}<span class="cond">${title}</span></div>
      <div class="body">
        <div style="display:flex;flex-direction:column"><span class="tag muted">${esc(a.label || t.walk_test)}</span>
          <span class="cond big" style="font-size:80px">${c.passed}<span style="font-size:40px;color:var(--dim)">/${ids.length}</span></span>
          <span class="tag" style="font-size:15px">${t.correct}</span></div>
        <div style="display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:6px">
          ${box(c.passed, t.correct, "var(--ok)", "#FFFFFF")}
          ${box(c.failed, t.failed, "var(--alert)", "#FFFFFF")}
          ${box(c.no_return + c.not_tested, `${t.no_return} / ${t.not_tested}`, "var(--warn)", "#111111")}
        </div>
        ${list ? `<div style="display:flex;flex-direction:column;gap:8px"><span class="tag muted">${t.issues}</span>${list}</div>` : ""}
        ${wt.state !== "cancelled" ? `<span style="font-size:14px;line-height:1.4">${t.report_line(c.passed)}</span>` : ""}
        <div style="display:flex;flex-direction:column;gap:6px">
          ${problems.length ? `<button class="primary" data-repeat>${t.repeat}</button>` : ""}
          <button data-new>${t.new_session}</button>
        </div>
      </div>`);

    this.bind("[data-repeat]", () => call(hass, "safety_walk_test_start", { device_ids: problems }));
    this.bind("[data-new]", () => { this._showSetup = true; this.refresh(); });
  }
}

// =============================== DEVICE =====================================
class NodaraSafetyDeviceCard extends NodaraBase {
  static getStubConfig(hass) {
    return { entity: findEntities(hass, "safety_status")[0] || "" };
  }
  setConfig(config) {
    if (!config || !config.entity) throw new Error(TEXTS.es.pick_entity);
    super.setConfig(config);
  }
  css() {
    return `
    .head{display:flex;gap:14px;align-items:center}
    .icon{width:56px;height:56px;display:flex;align-items:center;justify-content:center;flex:none;color:#fff}
    .life{position:relative;height:22px;background:var(--track)}
    .life i{position:absolute;left:0;top:0;bottom:0;background:var(--ink)}
    .life b{position:absolute;left:50%;top:0;bottom:0;width:2px;background:var(--surface)}
    .boxes{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:6px}
    .box{border:2px solid var(--ink);padding:8px;display:flex;flex-direction:column}
    .box .tag{font-size:11.5px;color:var(--muted)}
    .hist{display:flex;align-items:center;gap:10px;padding:7px 0;border-top:1px solid var(--rule)}
    .hist .dot{width:10px;height:10px;flex:none}`;
  }
  render() {
    const hass = this._hass;
    const t = lang(hass);
    const st = hass.states[this._config.entity];
    if (!st) {
      this.shell(`<div class="empty">${esc(t.pick_entity)}</div>`);
      return;
    }
    const a = st.attributes;
    const state = st.state;
    const iconName = st.attributes.icon || "mdi:shield-check";
    const fmt = (iso) => (iso ? new Date(iso).toLocaleDateString(hass.locale?.language || "es", { day: "numeric", month: "short", year: "numeric" }) : "—");
    const fmtShort = (iso) => (iso ? new Date(iso).toLocaleDateString(hass.locale?.language || "es", { day: "numeric", month: "short" }) : "—");
    let band = t.status[state];
    if (state === "due_soon" || state === "ok") band = `${t.status[state]} · ${t.in_days(a.days_to_test)}`;
    const ago = a.last_seen ? t.ago_min(Math.max(0, Math.round((Date.now() - new Date(a.last_seen)) / 60000))) : "—";
    const lastTest = a.history?.[0]?.date;
    const startYear = a.installed?.slice(0, 4);
    const endYear = a.expires?.slice(0, 4);
    const history = (a.history || [])
      .slice(0, 4)
      .map((h) => `<div class="hist"><span class="dot" style="background:${h.result === "passed" ? "var(--ok)" : h.result === "failed" ? "var(--alert)" : "var(--dim)"}"></span>
        <span class="tag" style="width:96px;font-size:13px">${esc(fmt(h.date))}</span><span style="flex:1;font-size:14px">${esc(t.result[h.result] || h.result)}${h.note ? " · " + esc(h.note) : ""}</span>
        <span class="tag muted" style="font-size:12px">${esc(t.origin[h.origin] || h.origin)}</span></div>`)
      .join("");
    const area = areaName(hass, areaOf(hass, a.source_entity), t);

    this.shell(`
      <div class="band" style="background:${stateColor(state)};color:${onColor(state)}"><span class="cond">${esc(band)}</span>
        <span class="tag" style="font-size:14px">${esc(fmt(a.next_test))}</span></div>
      <div class="body">
        <div class="head"><div class="icon" style="background:${a.device_type === "smoke" || a.device_type === "co" || a.device_type === "heat" ? "var(--alert)" : "var(--inv)"};color:${a.device_type === "smoke" || a.device_type === "co" || a.device_type === "heat" ? "#FFFFFF" : "var(--inv-text)"}"><ha-icon icon="${esc(iconName)}" style="--mdc-icon-size:32px"></ha-icon></div>
          <div style="display:flex;flex-direction:column;min-width:0"><span class="cond" style="font-weight:800;font-size:26px;line-height:1">${esc(a.device_name)}</span><span class="muted" style="font-size:15px">${esc(area)}</span></div></div>
        ${a.expires ? `<div style="display:flex;flex-direction:column;gap:6px">
          <div style="display:flex;justify-content:space-between"><span class="tag muted">${t.life} · ${a.life_used_pct ?? 0} %</span><span class="tag">${t.expires} ${esc(fmt(a.expires))}</span></div>
          <div class="life" role="img" aria-label="${t.life} ${a.life_used_pct ?? 0} %"><i style="width:${a.life_used_pct ?? 0}%"></i><b></b></div>
          <div style="display:flex;justify-content:space-between"><span class="tag muted" style="font-size:12px">${esc(startYear || "")}</span><span class="tag muted" style="font-size:12px">${esc(endYear || "")}</span></div></div>` : ""}
        <div class="boxes">
          <div class="box"><span class="tag">${t.last}</span><span class="cond" style="font-weight:700;font-size:20px">${esc(fmtShort(lastTest))}</span></div>
          <div class="box"><span class="tag">${t.battery}</span><span class="cond" style="font-weight:700;font-size:20px">${a.battery == null ? "—" : Math.round(a.battery) + " %"}</span></div>
          <div class="box"><span class="tag">${t.signal}</span><span class="cond" style="font-weight:700;font-size:20px">${esc(ago)}</span></div>
        </div>
        ${history ? `<div style="display:flex;flex-direction:column"><span class="tag muted" style="padding-bottom:6px">${t.history}</span>${history}</div>` : ""}
        <div class="row"><button class="go" data-register style="flex:2">${t.register}</button><button data-replaced>${t.replaced}</button></div>
      </div>`);

    this.bind("[data-register]", () => call(hass, "safety_register_test", { device_id: a.device_id }));
    this.bind("[data-replaced]", () => {
      if (confirm(t.confirm_replaced(a.device_name))) {
        call(hass, "safety_replace_device", { device_id: a.device_id, installed: new Date().toISOString().slice(0, 10) });
      }
    });
  }
}

customElements.define("nodara-safety-overview-card", NodaraSafetyOverviewCard);
customElements.define("nodara-safety-walk-test-card", NodaraSafetyWalkTestCard);
customElements.define("nodara-safety-device-card", NodaraSafetyDeviceCard);

window.customCards = window.customCards || [];
window.customCards.push(
  { type: "nodara-safety-overview-card", name: "Nodara · Resumen de seguridad", description: "Cumplimiento, contadores y pruebas pendientes.", preview: true },
  { type: "nodara-safety-walk-test-card", name: "Nodara · Walk test", description: "Prepara, sigue y revisa un walk test.", preview: true },
  { type: "nodara-safety-device-card", name: "Nodara · Ficha de equipo", description: "Vida útil, pruebas e historial de un equipo.", preview: true },
);
