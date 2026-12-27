// Page web de Laser Studio Compagnon : n'utilise que l'API publique (/api/1/), session par cookie.
// Toute requête porte l'en-tête X-Compagnon (protection contre les requêtes forgées, voir auth.py).
// Tout texte venu du serveur passe par esc() avant d'être affiché.
"use strict";

const TEXTS = {
  fr: {
    stop_all: "ARRÊT D'URGENCE", logout: "Se déconnecter", login_title: "Connexion", password: "Mot de passe",
    login_admin: "Administrateur", pairing_code: "Code d'appairage", login_operator: "Opérateur",
    login_hint: "Mot de passe : sudo laser-compagnon set-password. Code : sudo laser-compagnon pair.",
    machines: "Machines", files: "Fichiers", history: "Historique", admin: "Administration", ports: "Ports détectés",
    clients: "Clients appairés", certificate: "Empreinte du certificat", upload: "Envoyer", file_name: "Nom (facultatif)",
    connect: "Connecter", disconnect: "Déconnecter", home: "Origine", unlock: "Déverrouiller", zero: "Zéro ici",
    goto_zero: "Aller au zéro", stop: "Arrêt d'urgence", pause: "Pause", resume: "Reprise", cancel: "Annuler",
    camera: "Caméra", engrave: "Graver", frame: "Cadrer", delete: "Supprimer", resume_job: "Reprendre",
    validate: "Valider", rename: "Renommer", forget: "Oublier", revoke: "Révoquer", none: "Aucun.",
    disconnected: "Déconnectée", not_homed: "origine à faire", homed: "origine faite", no_camera: "sans caméra",
    machine: "Machine", name: "Nom", date: "Date", size: "Dimensions", lines: "Lignes", duration: "Durée",
    status: "Issue", running: "En cours", finished: "Terminée", cancelled: "Annulée", interrupted: "Interrompue",
    confirm_engrave: "Graver « {file} » sur « {machine} » ?\n\nVérifiez que la pièce est en place et que PERSONNE " +
      "n'est près du laser. La machine doit rester surveillée.",
    confirm_resume: "Reprendre « {file} » là où la gravure s'était arrêtée ? La pièce ne doit pas avoir bougé.",
    err_homing_required: "Reprise refusée : la position a été perdue. Faites d'abord une prise d'origine " +
      "(bouton Origine), sinon la fin de la gravure serait décalée.",
    err_already_resumed: "Reprise refusée : cette gravure a déjà été reprise.",
    confirm_delete: "Supprimer « {file} » ?", confirm_forget: "Oublier la machine « {machine} » ?",
    confirm_revoke: "Révoquer « {client} » ?", ask_name: "Nom de la machine :", ask_rename: "Nouveau nom :",
    no_machine: "Aucune machine connectée pour graver.", warning: "Alerte du Compagnon : {code}",
    power_low: "⚠ Alimentation du Raspberry insuffisante : il est {state}. Les liaisons USB et Wi-Fi peuvent se couper " +
      "en pleine gravure. Changez le chargeur (5 V, 3 A minimum) ou le câble.",
    power_undervoltage: "en sous-tension", power_throttled: "bridé", power_both: "en sous-tension et bridé",
    power_past: "Alimentation : OK en ce moment, mais une sous-tension a eu lieu depuis le démarrage.",
    power_ok: "Alimentation : OK",
    connection_lost: "Liaison perdue avec le Compagnon, nouvel essai…",
    system: "Système", console: "Console", send: "Envoyer",
    cameras: "Caméras", clear_history: "Effacer l'historique", reboot: "Redémarrer le Raspberry",
    poweroff: "Éteindre le Raspberry",
    confirm_clear: "Effacer tout l'historique des gravures ?\n\nLes fichiers G-Code sont gardés. Une gravure " +
      "interrompue ne pourra plus être reprise.",
    confirm_reboot: "Redémarrer le Raspberry ? La page ne répondra plus pendant le redémarrage.",
    confirm_poweroff: "Éteindre le Raspberry ? Il faudra couper puis rétablir l'alimentation pour le rallumer.",
    reboot_sent: "Redémarrage demandé. Rechargez la page dans une minute ou deux.",
    poweroff_sent: "Arrêt demandé. Attendez que la LED verte cesse de clignoter avant de couper l'alimentation.",
    err_job_running: "Refusé : une gravure est en cours. Attendez la fin ou annulez-la.",
    err_power_refused: "Le système a refusé l'arrêt ou le redémarrage (autorisation manquante sur le Raspberry).",
    err_too_many_viewers: "Trop de caméras affichées en même temps.",
    camera_failed: "Image impossible pour « {camera} » (caméra débranchée ou trop de vues ouvertes).",
    system_line: "Version {version} · disque libre {free} Mo sur {total} · {temperature} · {engraving} gravure(s) en cours",
    confirm_macro: "Lancer la macro « {macro} » sur « {machine} » ?",
    confirm_macro_laser: "La macro « {macro} » ALLUME LE LASER. La lancer sur « {machine} » ?",
  },
  en: {
    stop_all: "EMERGENCY STOP", logout: "Log out", login_title: "Log in", password: "Password",
    login_admin: "Administrator", pairing_code: "Pairing code", login_operator: "Operator",
    login_hint: "Password: sudo laser-compagnon set-password. Code: sudo laser-compagnon pair.",
    machines: "Machines", files: "Files", history: "History", admin: "Administration", ports: "Detected ports",
    clients: "Paired clients", certificate: "Certificate fingerprint", upload: "Upload", file_name: "Name (optional)",
    connect: "Connect", disconnect: "Disconnect", home: "Home", unlock: "Unlock", zero: "Zero here",
    goto_zero: "Go to zero", stop: "Emergency stop", pause: "Pause", resume: "Resume", cancel: "Cancel",
    camera: "Camera", engrave: "Engrave", frame: "Frame", delete: "Delete", resume_job: "Resume",
    validate: "Add", rename: "Rename", forget: "Forget", revoke: "Revoke", none: "None.",
    disconnected: "Disconnected", not_homed: "not homed", homed: "homed", no_camera: "no camera",
    machine: "Machine", name: "Name", date: "Date", size: "Size", lines: "Lines", duration: "Duration",
    status: "Result", running: "Running", finished: "Finished", cancelled: "Cancelled", interrupted: "Interrupted",
    confirm_engrave: "Engrave “{file}” on “{machine}”?\n\nCheck that the workpiece is in place and that NOBODY " +
      "is near the laser. The machine must stay supervised.",
    confirm_resume: "Resume “{file}” where the engraving stopped? The workpiece must not have moved.",
    err_homing_required: "Resume refused: the position was lost. Home the machine first " +
      "(Home button), otherwise the rest of the engraving would be out of place.",
    err_already_resumed: "Resume refused: this engraving has already been resumed.",
    confirm_delete: "Delete “{file}”?", confirm_forget: "Forget the machine “{machine}”?",
    confirm_revoke: "Revoke “{client}”?", ask_name: "Machine name:", ask_rename: "New name:",
    no_machine: "No connected machine to engrave on.", warning: "Compagnon warning: {code}",
    power_low: "⚠ The Raspberry's power supply is too weak: it is {state}. USB and Wi-Fi may drop in the middle of an " +
      "engraving. Replace the charger (5 V, 3 A minimum) or the cable.",
    power_undervoltage: "under-voltage", power_throttled: "throttled", power_both: "under-voltage and throttled",
    power_past: "Power supply: OK right now, but an under-voltage occurred since boot.",
    power_ok: "Power supply: OK",
    connection_lost: "Connection to the Compagnon lost, retrying…",
    system: "System", console: "Console", send: "Send",
    cameras: "Cameras", clear_history: "Clear history", reboot: "Restart the Raspberry",
    poweroff: "Shut down the Raspberry",
    confirm_clear: "Clear the whole engraving history?\n\nG-Code files are kept. An interrupted engraving " +
      "can no longer be resumed.",
    confirm_reboot: "Restart the Raspberry? The page will not answer while it restarts.",
    confirm_poweroff: "Shut down the Raspberry? You will have to unplug and replug the power to start it again.",
    reboot_sent: "Restart requested. Reload the page in a minute or two.",
    poweroff_sent: "Shutdown requested. Wait until the green LED stops blinking before cutting the power.",
    err_job_running: "Refused: an engraving is running. Wait for it to end or cancel it.",
    err_power_refused: "The system refused to shut down or restart (missing permission on the Raspberry).",
    err_too_many_viewers: "Too many cameras shown at once.",
    camera_failed: "No image from “{camera}” (camera unplugged or too many views open).",
    system_line: "Version {version} · {free} MB free of {total} · {temperature} · {engraving} engraving(s) running",
    confirm_macro: "Run the macro “{macro}” on “{machine}”?",
    confirm_macro_laser: "The macro “{macro}” TURNS THE LASER ON. Run it on “{machine}”?",
  },
};
const LANG = (navigator.language || "fr").startsWith("fr") ? "fr" : "en";
const t = (key, values = {}) => (TEXTS[LANG][key] || key).replace(/\{(\w+)\}/g, (_, k) => values[k] ?? "");
const $ = (selector) => document.querySelector(selector);
const esc = (value) => String(value ?? "").replace(/[&<>"']/g,
  (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);

const state = { me: null, info: null, machines: {}, files: [], jobs: [], cameras: [], ports: [], clients: [],
                macros: [], system: null,
                camerasShown: new Set(), jogStep: 10 };
let events = null;
const dirty = new Set();
// Images des flux caméra, gardées d'un affichage à l'autre : recréées, elles rouvriraient le flux à chaque mise à jour.
const cameraImages = new Map();

// --- échanges avec l'API

async function api(method, path, body) {
  const options = { method, headers: { "X-Compagnon": "1" }, credentials: "same-origin" };
  if (body instanceof FormData) {
    options.body = body;
  } else if (body !== undefined) {
    options.headers["Content-Type"] = "application/json";
    options.body = JSON.stringify(body);
  }
  const response = await fetch(`/api/1${path}`, options);
  if (response.status === 401) {
    showLogin();
    throw new Error("unauthorized");
  }
  const data = response.status === 204 ? null : await response.json().catch(() => null);
  if (!response.ok) {
    const error = new Error((data && data.message) || `HTTP ${response.status}`);
    error.code = data && data.code;  // code stable du refus, traduit par explain()
    throw error;
  }
  return data;
}

async function act(method, path, body) {
  try {
    return await api(method, path, body);
  } catch (error) {
    if (error.message !== "unauthorized") toast(explain(error));
    return null;
  }
}

// Un refus connu s'affiche dans la langue de la page avec ce qu'il faut faire ; sinon le message du serveur.
const explain = (error) => (TEXTS[LANG][`err_${error.code}`] ? t(`err_${error.code}`) : error.message);

function toast(text) {
  const box = $("#toast");
  box.textContent = text;
  box.classList.add("shown");
  clearTimeout(toast.timer);
  toast.timer = setTimeout(() => box.classList.remove("shown"), 4000);
}

// --- connexion

function showLogin() {
  if (events) events.close();
  events = null;
  state.me = null;
  state.camerasShown.clear();                              // coupe les flux caméra
  render("cameras");
  $("#login").hidden = false;
  $("#app").hidden = $("#logout").hidden = $("#stop-all").hidden = true;
  $("#who").textContent = "";
}

async function start() {
  state.info = await act("GET", "/discover");
  if (state.info) {
    $("#title").textContent = state.info.name;
    document.title = `${state.info.name} — Laser Studio Compagnon`;
    $("#fingerprint").textContent = state.info.cert_sha256 || "";
  }
  try {
    state.me = await api("GET", "/web/session");
  } catch (error) {
    if (error.message !== "unauthorized") toast(error.message);
    return;
  }
  $("#login").hidden = true;
  $("#app").hidden = $("#logout").hidden = $("#stop-all").hidden = false;
  $("#admin").hidden = $("#clear-history").hidden = state.me.role !== "admin";
  $("#who").textContent = `${state.me.name} · ${state.me.role}`;
  await Promise.all([loadFiles(), loadJobs(), loadCameras(), loadMacros(), loadAdmin()]);
  listen();
  clearInterval(start.systemTimer);                    // l'alerte d'alimentation s'efface d'elle-même quand elle cesse
  start.systemTimer = setInterval(loadAdmin, 10000);
}

async function login(body) {
  if (await act("POST", "/web/login", body)) start();
}

// --- données

async function loadFiles() { const d = await act("GET", "/files"); if (d) { state.files = d.files; render("files"); } }
async function loadJobs() { const d = await act("GET", "/jobs"); if (d) { state.jobs = d.jobs.slice(0, 20); render("jobs"); } }
async function loadCameras() { const d = await act("GET", "/cameras"); state.cameras = d ? d.cameras : []; render("admin", "cameras"); }

async function loadMacros() { const d = await act("GET", "/macros"); state.macros = d ? d.macros : []; render("machines"); }

async function loadAdmin() {
  if (!state.me || state.me.role !== "admin") return;
  const [ports, clients, system] = await Promise.all([act("GET", "/ports"), act("GET", "/tokens"), act("GET", "/system")]);
  state.ports = ports ? ports.ports : [];
  state.clients = clients ? clients.clients : [];
  state.system = system;
  render("admin");
}

function listen() {
  if (events) events.close();
  events = new EventSource("/api/1/events");
  events.addEventListener("snapshot", (e) => {
    state.machines = {};
    for (const m of JSON.parse(e.data).machines) state.machines[m.id] = m;
    render("machines", "files", "admin");
  });
  const merge = (e) => {
    const m = JSON.parse(e.data);
    state.machines[m.id] = { ...state.machines[m.id], ...m };
    render("machines", "files", "admin");                   // la liste des machines à graver peut changer
  };
  events.addEventListener("machine.state", merge);
  events.addEventListener("machine.added", merge);
  events.addEventListener("machine.removed", (e) => {
    delete state.machines[JSON.parse(e.data).machine_id];
    render("machines", "files", "admin");
  });
  events.addEventListener("machine.position", (e) => {
    const p = JSON.parse(e.data);
    if (state.machines[p.machine_id]) { state.machines[p.machine_id].position = p; render("machines"); }
  });
  events.addEventListener("job.progress", (e) => {
    const job = JSON.parse(e.data);
    if (state.machines[job.machine_id]) { state.machines[job.machine_id].job = job; render("machines"); }
  });
  events.addEventListener("job.finished", (e) => {
    const job = JSON.parse(e.data);
    if (state.machines[job.machine_id]) state.machines[job.machine_id].job = null;
    render("machines");
    loadJobs();
  });
  for (const type of ["file.added", "file.removed"]) events.addEventListener(type, loadFiles);
  for (const type of ["port.added", "port.removed"]) events.addEventListener(type, loadAdmin);
  events.addEventListener("system.warning", (e) => {
    const warning = JSON.parse(e.data);
    if (warning.code === "power_low") loadAdmin(); else toast(t("warning", { code: warning.code }));
  });
  events.onerror = () => toast(t("connection_lost"));        // EventSource se reconnecte tout seul
}

// --- affichage

const RENDERERS = { cameras: () => renderCameras(), machines: () => renderMachines(), files: () => renderFiles(), jobs: () => renderJobs(),
                    admin: () => renderAdmin() };

// Redessine seulement les sections données (toutes par défaut), une fois par image affichée.
function render(...sections) {
  const before = dirty.size;
  for (const name of sections.length ? sections : Object.keys(RENDERERS)) dirty.add(name);
  if (before) return;
  requestAnimationFrame(() => {
    const names = [...dirty];
    dirty.clear();
    for (const name of names) RENDERERS[name]();
  });
}

const button = (action, label, data = {}, cls = "", disabled = false) =>
  `<button data-action="${action}" ${Object.entries(data).map(([k, v]) => `data-${k}="${esc(v)}"`).join(" ")}` +
  ` class="${cls}"${disabled ? " disabled" : ""}>${esc(label)}</button>`;

function renderMachines() {
  const list = Object.values(state.machines);
  $("#machines").innerHTML = list.length ? list.map(machineCard).join("") : `<p class="muted">${t("none")}</p>`;
}

function cameraView(camera) {
  const figure = document.createElement("figure");
  const caption = document.createElement("figcaption");
  const img = document.createElement("img");
  caption.textContent = camera.name;
  img.className = "camera";
  img.alt = camera.name;
  img.onerror = () => {                                     // flux refusé ou coupé
    if (cameraImages.get(camera.id) !== figure || !state.camerasShown.has(camera.id)) return;
    state.camerasShown.delete(camera.id);
    toast(t("camera_failed", { camera: camera.name }));
    render("cameras");
  };
  img.src = `/api/1/cameras/${encodeURIComponent(camera.id)}/stream`;
  figure.append(caption, img);
  return figure;
}

function renderCameras() {
  $("#cameras-section").hidden = !state.cameras.length;
  $("#camera-choice").innerHTML = state.cameras.map((c) =>
    button("camera", c.name, { camera: c.id }, state.camerasShown.has(c.id) ? "primary" : "")).join("");
  for (const [id, figure] of cameraImages) {                // caméra masquée : on coupe son flux
    if (!state.camerasShown.has(id)) {
      figure.querySelector("img").src = "";
      figure.remove();
      cameraImages.delete(id);
    }
  }
  for (const camera of state.cameras) {
    if (state.camerasShown.has(camera.id) && !cameraImages.has(camera.id)) {
      const figure = cameraView(camera);
      cameraImages.set(camera.id, figure);
      $("#camera-views").appendChild(figure);
    }
  }
}

function machineCard(m) {
  const id = { machine: m.id };
  const state_ = m.connected ? (m.state || "?") : t("disconnected");
  const badge = m.connected ? (m.state || "").split(":")[0] : "off";
  const job = m.job;
  const busy = Boolean(job) || m.activity === "homing";
  const pos = m.position ? `X ${m.position.x.toFixed(1)} · Y ${m.position.y.toFixed(1)}` : "";
  let html = `<div class="card"><h3>${esc(m.name)} <span class="badge ${esc(badge)}">${esc(state_)}</span></h3>`;
  html += `<div class="muted">${esc(pos)} · ${m.homed ? t("homed") : t("not_homed")}</div>`;
  if (!m.connected) {
    return html + `<div class="row">${button("connect", t("connect"), id, "primary")}</div></div>`;
  }
  if (job) {
    html += `<div class="row"><strong>${esc(job.name)}</strong> ${esc(job.percent)} %</div>` +
      `<progress max="100" value="${Number(job.percent) || 0}"></progress><div class="row">` +
      (job.status === "paused" ? button("job-resume", t("resume"), id) : button("job-pause", t("pause"), id)) +
      button("job-cancel", t("cancel"), id) + "</div>";
  } else if (m.state === "Hold") {                           // pause hors gravure : le graveur attend une reprise
    html += `<div class="row">${button("machine-resume", t("resume"), id, "primary")}</div>`;
  }
  html += `<div class="row">${button("home", t("home"), id, "", busy)}${button("unlock", t("unlock"), id, "", busy)}` +
    `${button("zero", t("zero"), id, "", busy)}${button("goto-zero", t("goto_zero"), id, "", busy)}</div>`;
  html += `<div class="row"><div class="jog">` +
    `<span></span>${button("jog", "▲", { ...id, dx: 0, dy: 1 }, "", busy)}<span></span>` +
    `${button("jog", "◀", { ...id, dx: -1, dy: 0 }, "", busy)}${button("jog-cancel", "■", id)}` +
    `${button("jog", "▶", { ...id, dx: 1, dy: 0 }, "", busy)}` +
    `<span></span>${button("jog", "▼", { ...id, dx: 0, dy: -1 }, "", busy)}<span></span></div>` +
    `<select data-action="jog-step">${[0.1, 1, 10, 50].map((s) =>
      `<option value="${s}"${s === state.jogStep ? " selected" : ""}>${s} mm</option>`).join("")}</select></div>`;
  if (state.macros.length) {
    html += `<div class="row">${state.macros.map((macro) =>
      button("macro", macro.name, { ...id, macro: macro.id }, macro.fires_laser ? "danger" : "", busy)).join("")}</div>`;
  }
  html += `<div class="row">${button("stop", t("stop"), id, "danger")}${button("disconnect", t("disconnect"), id, "", busy)}`;
  if (m.camera_id) html += button("camera", t("camera"), { camera: m.camera_id });
  html += "</div>";
  return html + "</div>";
}

const connectedMachines = () => Object.values(state.machines).filter((m) => m.connected);

function size(bounds) {
  if (!bounds) return "";
  const mm = (value) => value.toLocaleString(LANG, { minimumFractionDigits: 1, maximumFractionDigits: 1 });
  return `${mm(bounds.xmax - bounds.xmin)} × ${mm(bounds.ymax - bounds.ymin)} mm`;
}

function duration(seconds) {
  if (!seconds) return "";
  const s = Math.round(seconds);
  return s >= 3600 ? `${Math.floor(s / 3600)} h ${String(Math.floor(s % 3600 / 60)).padStart(2, "0")}`
    : `${Math.floor(s / 60)} min ${String(s % 60).padStart(2, "0")} s`;
}

const when = (iso) => (iso ? new Date(iso).toLocaleString(LANG) : "");

function renderFiles() {
  if (!state.files.length) { $("#files").innerHTML = `<p class="muted">${t("none")}</p>`; return; }
  const machines = connectedMachines();
  const choice = `<select class="machine-choice">${machines.map((m) =>
    `<option value="${esc(m.id)}">${esc(m.name)}</option>`).join("")}</select>`;
  $("#files").innerHTML = `<table><tr><th></th><th>${t("name")}</th><th>${t("size")}</th><th>${t("duration")}</th>` +
    `<th></th></tr>${state.files.map((f) => {
      const data = { file: f.id };
      const thumb = f.has_thumbnail ? `<img alt="" src="/api/1/files/${encodeURIComponent(f.id)}/thumbnail">` : "";
      return `<tr><td>${thumb}</td><td>${esc(f.name)}<div class="muted">${esc(when(f.created))}</div></td>` +
        `<td>${esc(size(f.bounds))}</td><td>${esc(duration(f.estimated_seconds))}</td><td><div class="row">` +
        `${choice}${button("engrave", t("engrave"), data, "primary", !machines.length)}` +
        `${button("frame", t("frame"), data, "", !machines.length)}${button("delete", t("delete"), data)}</div></td></tr>`;
    }).join("")}</table>`;
}

function renderJobs() {
  if (!state.jobs.length) { $("#jobs").innerHTML = `<p class="muted">${t("none")}</p>`; return; }
  const names = Object.fromEntries(Object.values(state.machines).map((m) => [m.id, m.name]));
  $("#jobs").innerHTML = `<table><tr><th>${t("date")}</th><th>${t("name")}</th><th>${t("machine")}</th>` +
    `<th>${t("status")}</th><th></th></tr>${state.jobs.map((j) =>
      `<tr><td>${esc(when(j.started))}</td><td>${esc(j.name)}</td><td>${esc(names[j.machine_id] || j.machine_id)}</td>` +
      `<td>${esc(t(j.status))} ${esc(duration(j.duration_s))}</td><td>${j.status === "interrupted" && !j.resumed_by
        ? button("resume-from", t("resume_job"), { job: j.id, machine: j.machine_id }) : ""}</td></tr>`).join("")}</table>`;
}

function renderAdmin() {
  if (!state.me || state.me.role !== "admin") return;
  const cameraChoice = (m) => `<select data-action="set-camera" data-machine="${esc(m.id)}">` +
    `<option value="">${t("no_camera")}</option>${state.cameras.map((c) =>
      `<option value="${esc(c.id)}"${c.id === m.camera_id ? " selected" : ""}>${esc(c.name)}</option>`).join("")}</select>`;
  const known = Object.values(state.machines);
  $("#ports").innerHTML = (state.ports.length ? `<table>${state.ports.map((p) => {
    const machine = known.find((m) => m.id === p.machine_id);
    return `<tr><td class="mono">${esc(p.device)}</td><td>${esc(p.description)}</td><td><div class="row">${machine
      ? `${esc(machine.name)} ${button("rename", t("rename"), { machine: machine.id })}${cameraChoice(machine)}` +
        button("forget", t("forget"), { machine: machine.id }, "", machine.connected)
      : button("validate", t("validate"), { port: p.id })}</div></td></tr>`;
  }).join("")}</table>` : `<p class="muted">${t("none")}</p>`);
  const sys = state.system;
  const line = $("#power-alert");
  const power = sys && sys.power;
  const bad = power && (power.undervoltage || power.throttled);
  line.hidden = !power;
  line.classList.toggle("bad", !!bad);
  if (power) {
    const volts = power.voltage_v != null ? ` · ${power.voltage_v.toFixed(2)} V` : "";
    line.textContent = bad ? t("power_low", { state: t(power.undervoltage && power.throttled ? "power_both"
      : power.undervoltage ? "power_undervoltage" : "power_throttled") }) + volts
      : t(power.undervoltage_since_boot ? "power_past" : "power_ok") + volts;
  }
  $("#system").textContent = sys ? t("system_line", { version: sys.version, free: sys.disk_free_mb,
    total: sys.disk_total_mb, temperature: sys.temperature_c != null ? `${sys.temperature_c.toFixed(0)} °C` : "",
    engraving: sys.engraving }) : "";
  const consoleChoice = $("#console-machine");
  const chosen = consoleChoice.value;
  consoleChoice.innerHTML = connectedMachines().map((m) =>
    `<option value="${esc(m.id)}"${m.id === chosen ? " selected" : ""}>${esc(m.name)}</option>`).join("");
  $("#clients").innerHTML = `<table>${state.clients.map((c) =>
    `<tr><td>${esc(c.name)}</td><td>${esc(c.role)}</td><td>${esc(when(c.created))}</td><td>${c.id === state.me.id
      ? "" : button("revoke", t("revoke"), { client: c.id })}</td></tr>`).join("")}</table>`;
}

// --- actions

async function power(action) {
  if (confirm(t(`confirm_${action}`)) && await act("POST", "/system/power", { action })) {
    alert(t(`${action}_sent`));                             // reste affiché : le Compagnon va cesser de répondre
  }
}

const fileById = (id) => state.files.find((f) => f.id === id) || {};

const ACTIONS = {
  "stop-all": () => act("POST", "/stop"),
  logout: async () => { await act("POST", "/web/logout"); showLogin(); },
  connect: (d) => act("POST", `/machines/${d.machine}/connect`),
  disconnect: (d) => act("POST", `/machines/${d.machine}/disconnect`),
  home: (d) => act("POST", `/machines/${d.machine}/home`),
  unlock: (d) => act("POST", `/machines/${d.machine}/unlock`),
  zero: (d) => act("POST", `/machines/${d.machine}/zero`),
  "goto-zero": (d) => act("POST", `/machines/${d.machine}/goto-zero`),
  stop: (d) => act("POST", `/machines/${d.machine}/stop`),
  jog: (d) => act("POST", `/machines/${d.machine}/jog`,
    { dx: Number(d.dx) * state.jogStep, dy: Number(d.dy) * state.jogStep, speed: 3000 }),
  "jog-cancel": (d) => act("POST", `/machines/${d.machine}/jog/cancel`),
  "job-pause": (d) => act("POST", `/machines/${d.machine}/jobs/current/pause`),
  "machine-resume": (d) => act("POST", `/machines/${d.machine}/resume`),
  "job-resume": (d) => act("POST", `/machines/${d.machine}/jobs/current/resume`),
  "job-cancel": (d) => act("POST", `/machines/${d.machine}/jobs/current/cancel`),
  camera: (d) => {
    if (state.camerasShown.has(d.camera)) state.camerasShown.delete(d.camera); else state.camerasShown.add(d.camera);
    render("cameras");
    if (state.camerasShown.has(d.camera)) $("#cameras-section").scrollIntoView({ behavior: "smooth" });
  },
  "clear-history": async () => {
    if (confirm(t("confirm_clear")) && await act("DELETE", "/jobs")) loadJobs();
  },
  reboot: () => power("reboot"),
  poweroff: () => power("poweroff"),
  engrave: (d, target) => {
    const machine = state.machines[target.closest("tr").querySelector(".machine-choice").value];
    const file = fileById(d.file);
    if (!machine) return toast(t("no_machine"));
    if (confirm(t("confirm_engrave", { file: file.name, machine: machine.name }))) {
      act("POST", `/machines/${machine.id}/jobs`, { file_id: d.file });
    }
  },
  frame: (d, target) => {
    const machine = target.closest("tr").querySelector(".machine-choice").value;
    act("POST", `/machines/${machine}/frame`, { file_id: d.file });
  },
  delete: (d) => { if (confirm(t("confirm_delete", { file: fileById(d.file).name }))) act("DELETE", `/files/${d.file}`); },
  macro: (d) => {
    const macro = state.macros.find((m) => String(m.id) === d.macro);
    const machine = state.machines[d.machine];
    if (!macro || !machine) return;
    const question = macro.fires_laser ? "confirm_macro_laser" : "confirm_macro";
    if ((!macro.fires_laser && !macro.confirm) || confirm(t(question, { macro: macro.name, machine: machine.name }))) {
      act("POST", `/machines/${d.machine}/macros/${d.macro}/run`);
    }
  },
  "resume-from": (d) => {
    const job = state.jobs.find((j) => j.id === d.job) || {};
    if (confirm(t("confirm_resume", { file: job.name }))) {
      act("POST", `/machines/${d.machine}/jobs/${d.job}/resume-from`).then(loadJobs);
    }
  },
  validate: async (d) => {
    const name = prompt(t("ask_name"));
    if (name && await act("POST", "/machines", { port: d.port, name })) loadAdmin();
  },
  rename: async (d) => {
    const name = prompt(t("ask_rename"), state.machines[d.machine].name);
    if (name) await act("PATCH", `/machines/${d.machine}`, { name });
  },
  forget: async (d) => {
    if (confirm(t("confirm_forget", { machine: state.machines[d.machine].name }))) {
      await act("DELETE", `/machines/${d.machine}`);
      loadAdmin();
    }
  },
  revoke: async (d) => {
    const client = state.clients.find((c) => c.id === d.client) || {};
    if (confirm(t("confirm_revoke", { client: client.name }))) { await act("DELETE", `/tokens/${d.client}`); loadAdmin(); }
  },
};

document.addEventListener("click", (event) => {
  const target = event.target.closest("button[data-action]");
  if (target && ACTIONS[target.dataset.action]) ACTIONS[target.dataset.action]({ ...target.dataset }, target);
});

document.addEventListener("change", (event) => {
  const target = event.target;
  if (target.dataset.action === "jog-step") { state.jogStep = Number(target.value); }
  if (target.dataset.action === "set-camera") {
    act("PATCH", `/machines/${target.dataset.machine}`, { camera_id: target.value || null });
  }
});

document.addEventListener("DOMContentLoaded", () => {
  document.documentElement.lang = LANG;
  for (const el of document.querySelectorAll("[data-i18n]")) el.textContent = t(el.dataset.i18n);
  for (const el of document.querySelectorAll("[data-i18n-placeholder]")) el.placeholder = t(el.dataset.i18nPlaceholder);
  $("#login-password").addEventListener("submit", (e) => {
    e.preventDefault();
    login({ password: e.target.password.value });
    e.target.reset();
  });
  $("#login-code").addEventListener("submit", (e) => {
    e.preventDefault();
    login({ code: e.target.code.value });
    e.target.reset();
  });
  $("#console").addEventListener("submit", async (e) => {
    e.preventDefault();
    const line = e.target.line.value.trim();
    const answer = await act("POST", `/machines/${e.target.machine.value}/command`, { line });
    if (answer) {
      const output = $("#console-output");
      output.textContent += `> ${line}\n< ${answer.response}\n`;
      output.scrollTop = output.scrollHeight;
      e.target.line.value = "";
    }
  });
  $("#upload").addEventListener("submit", async (e) => {
    e.preventDefault();
    const form = new FormData(e.target);
    if (!form.get("name")) form.delete("name");
    if (await act("POST", "/files", form)) e.target.reset();
  });
  start();
});
