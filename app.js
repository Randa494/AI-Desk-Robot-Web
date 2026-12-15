// AI Desk Robot, web version: the pages of the laptop application.
// Text is always set with textContent, never as HTML.

import { createLandmarker, FocusDetector, headPose, gazeRatio } from "./focus.js";
import { connect, send } from "./backend.js";
import { sendToDevice } from "./devices.js";
import { CONFIG } from "./config.js";
import * as store from "./store.js";

const { data, settings, save, today, now, niceDay, duration, STATES } = store;

const COLORS = { FOCUSED: "#4ADE80", DISTRACTED: "#FB923C", AWAY: "#94A3B8",
  CHECKING: "#FACC15", CALIBRATING: "#22D3EE" };
const PASSED = "This time has passed. Choose a later time.";

const $ = selector => document.querySelector(selector);
const $$ = selector => document.querySelectorAll(selector);

function element(tag, text, className) {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  if (className) node.className = className;
  return node;
}

// ---------- icons (the shapes of application/icons.py) ----------

const SHAPES = {
  overview: '<rect x="3" y="3" width="8" height="8" rx="2"/><rect x="13" y="3" width="8" height="8" rx="2"/><rect x="3" y="13" width="8" height="8" rx="2"/><rect x="13" y="13" width="8" height="8" rx="2"/>',
  focus: '<path d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7S2 12 2 12z"/><circle cx="12" cy="12" r="3"/>',
  statistics: '<path d="M4 20V10M12 20V4M20 20v-7"/>',
  schedule: '<rect x="3" y="5" width="18" height="16" rx="2"/><path d="M3 10h18M8 3v4M16 3v4"/>',
  reminders: '<path d="M6 17V11a6 6 0 0 1 12 0v6l2 2H4z"/><path d="M10 22h4"/>',
  tasks: '<rect x="3" y="3" width="18" height="18" rx="3"/><path d="M8 12l3 3 5-6"/>',
  pc: '<rect x="3" y="4" width="18" height="12" rx="2"/><path d="M9 20h6M12 16v4"/>',
  home: '<path d="M3 11l9-7 9 7M5 10v10h14V10M10 20v-6h4v6"/>',
  robot: '<rect x="4" y="8" width="16" height="12" rx="3"/><path d="M12 8V4M2 13v3M22 13v3M9 17h6"/><circle cx="12" cy="3" r="1"/><circle cx="9" cy="13" r="1"/><circle cx="15" cy="13" r="1"/>',
  settings: '<path d="M4 6h10M18 6h2M4 12h2M10 12h10M4 18h12M20 18h0"/><circle cx="16" cy="6" r="2"/><circle cx="8" cy="12" r="2"/><circle cx="18" cy="18" r="2"/>',
};

for (const node of $$("[data-icon]")) {
  node.innerHTML = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" ' +
    `stroke-linecap="round" stroke-linejoin="round">${SHAPES[node.dataset.icon]}</svg>`;
}

// ---------- tables ----------

const selected = {};    // table name -> id of the chosen row

// rows: [{id, cells}]; a cell is text or a node
function table(container, name, headers, rows, onOpen) {
  const head = element("tr");
  head.append(...headers.map(h => element("th", h)));
  const body = element("tbody");

  for (const { id, cells } of rows) {
    const tr = element("tr");
    if (id !== undefined) {
      tr.dataset.id = id;
      tr.classList.toggle("selected", selected[name] === id);
      tr.addEventListener("click", () => {
        selected[name] = id;
        for (const other of body.children) other.classList.toggle("selected", other === tr);
      });
      if (onOpen) tr.addEventListener("dblclick", () => onOpen(id));
    }
    for (const cell of cells) {
      const td = element("td");
      td.append(cell);
      tr.append(td);
    }
    body.append(tr);
  }
  const result = element("table");
  result.append(element("thead"), body);
  result.tHead.append(head);
  container.replaceChildren(result);
}

const chosen = (name, items) => items.find(item => item.id === selected[name]);

function changed() {
  save();
  render();
}

// ---------- overview and statistics ----------

const percentText = value => value === null ? "-" : `${value}%`;

function lastDays() {
  return [...Array(7)].map((_, back) => {
    const date = new Date();
    date.setDate(date.getDate() - back);
    return [date, store.summary(date)];
  });
}

function renderOverview() {
  const date = new Date();
  const hour = date.getHours();
  $("#greeting").textContent = hour < 12 ? "Good morning" : hour < 18 ? "Good afternoon" : "Good evening";
  $("#date").textContent = date.toLocaleDateString("en-GB",
    { weekday: "long", day: "numeric", month: "long", year: "numeric" });

  const time = text => text.slice(11);
  $("#ov-schedule").textContent = data.appointments.filter(a => a.end >= now())
    .sort((a, b) => a.start.localeCompare(b.start)).slice(0, 5)
    .map(a => `${niceDay(a.start)}, ${time(a.start)}-${time(a.end)}    ${a.title}  (${a.priority})`)
    .join("\n") || "No upcoming appointments";

  $("#ov-reminders").textContent = data.reminders.filter(r => !r.notified && !r.stopped)
    .sort((a, b) => a.when.localeCompare(b.when)).slice(0, 5)
    .map(r => `${niceDay(r.when)}, ${time(r.when)}    ${r.title}`)
    .join("\n") || "No upcoming reminders";

  const tasks = store.tasksForToday();
  $("#ov-tasks").textContent = tasks.length
    ? [`${tasks.filter(t => t.doneOn).length} of ${tasks.length} done`,
       ...tasks.slice(0, 6).map(t => `${t.doneOn ? "✓" : "○"}  ${t.title}`),
       ...(tasks.length > 6 ? [`and ${tasks.length - 6} more`] : [])].join("\n")
    : "No tasks for today";

  $("#ov-history").textContent = data.periods.slice(-5).reverse().map(p => {
    const at = store.localTime(new Date(p.start));
    return `${at.startsWith(today()) ? at.slice(11) : at.replace("T", "  ")}    ${p.status}`;
  }).join("\n") || "No focus history yet";

  const s = store.summary(date);
  $("#ov-today").textContent = `Focused ${duration(s.seconds.FOCUSED)}      ` +
    `Distracted ${duration(s.seconds.DISTRACTED)}      Away ${duration(s.seconds.AWAY)}      ` +
    `Distractions ${s.distractions}`;
  $("#ov-bar").style.width = `${s.percent || 0}%`;
  $("#ov-percent").textContent = s.percent === null
    ? "No focus records yet today" : `${s.percent}% of your time at the desk was focused`;
  $("#ov-sessions").textContent = `Focus sessions today: ${s.sessions}`;

  const days = lastDays().reverse();
  const most = Math.max(60, ...days.map(([, d]) => d.seconds.FOCUSED));
  $("#chart").replaceChildren(...days.map(([day, d]) => {
    const column = element("div");
    const bar = element("i");
    const seconds = d.seconds.FOCUSED;
    const name = day.toLocaleDateString("en", { weekday: "short" });
    bar.style.height = `${Math.round(seconds / most * 85)}px`;
    column.title = `${name}: ${duration(seconds)}`;
    column.append(element("span", seconds ? duration(seconds) : ""), bar, element("span", name));
    return column;
  }));
}

function renderStatistics() {
  const s = store.summary(new Date());
  $("#figures").replaceChildren(...[
    ["Focused", duration(s.seconds.FOCUSED)], ["Distracted", duration(s.seconds.DISTRACTED)],
    ["Away", duration(s.seconds.AWAY)], ["Distractions", s.distractions], ["Focus", percentText(s.percent)],
  ].map(([name, value]) => {
    const card = element("div", undefined, "card");
    card.append(element("h2", `${name} today`), element("b", value));
    return card;
  }));

  const first = s.periods[0]?.from;
  const last = Math.max(...s.periods.map(p => p.to));
  $("#timeline").replaceChildren(...s.periods.map(p => {
    const part = element("i");
    part.style.left = `${(p.from - first) / (last - first) * 100}%`;
    part.style.width = `${(p.to - p.from) / (last - first) * 100}%`;
    part.style.background = COLORS[p.status];
    return part;
  }));
  const clock = ms => store.localTime(new Date(ms)).slice(11);
  $("#range").textContent = first
    ? `${clock(first)} to ${clock(last)}     green: focused, orange: distracted, grey: away`
    : "No records yet today";

  table($("#week"), "week", ["Day", "Focused", "Distracted", "Away", "Distractions", "Focus"],
    lastDays().map(([day, d]) => ({ cells: [niceDay(store.dayOf(day)),
      duration(d.seconds.FOCUSED), duration(d.seconds.DISTRACTED), duration(d.seconds.AWAY),
      String(d.distractions), percentText(d.percent)] })));
}

// ---------- schedule and reminders ----------

function renderSchedule() {
  const view = $("#schedule-view").value;
  const last = new Date();
  if (view === "week") last.setDate(last.getDate() + 6);
  const items = data.appointments
    .filter(a => view === "all" || (a.start.slice(0, 10) >= today() && a.start.slice(0, 10) <= store.dayOf(last)))
    .sort((a, b) => a.start.localeCompare(b.start));

  table($("#schedule-table"), "schedule", ["Title", "Description", "Date", "Time", "Priority"],
    items.map(a => ({ id: a.id, cells: [a.title, a.description, niceDay(a.start, true),
      `${a.start.slice(11)} - ${a.end.slice(11)}`, a.priority] })),
    id => openEditor("appointment", data.appointments.find(a => a.id === id)));

  const hidden = data.appointments.length - items.length;
  $("#schedule-hint").textContent = hidden ? `${hidden} more appointment(s) outside this view` : "";
}

function renderReminders() {
  const state = r => r.stopped ? "Stopped" : r.notified ? "Done" : r.when <= now() ? "Due" : "Upcoming";
  const items = [...data.reminders].sort((a, b) => a.when.localeCompare(b.when))
    .sort((a, b) => Number(a.notified || a.stopped) - Number(b.notified || b.stopped));

  table($("#reminders-table"), "reminders", ["Reminder", "Description", "Date", "Time", "Linked to", "State"],
    items.map(r => ({ id: r.id, cells: [r.title, r.description, niceDay(r.when, true), r.when.slice(11),
      data.appointments.find(a => a.id === r.appointmentId)?.title ?? "", state(r)] })),
    id => openEditor("reminder", data.reminders.find(r => r.id === id)));
}

const editor = $("#editor");
const fields = $("#editor-form").elements;
let editing = null;     // { kind, item }

function openEditor(kind, item) {
  editing = { kind, item };
  $("#editor-form").reset();
  $("#editor-title").textContent = `${item ? "Edit" : "New"} ${kind}`;
  $("#editor-problem").textContent = "";
  for (const node of $$("[data-only]")) node.hidden = node.dataset.only !== kind;
  $("[data-time-label]").textContent = kind === "appointment" ? "Starts" : "Time";

  const next = new Date(Date.now() + 3600000);
  next.setMinutes(0);
  const start = item?.start ?? item?.when ?? store.localTime(next);
  fields.title.value = item?.title ?? "";
  fields.description.value = item?.description ?? "";
  fields.date.value = start.slice(0, 10);
  fields.start.value = start.slice(11);
  fields.end.value = item?.end?.slice(11) ??
    (start.slice(11, 13) === "23" ? "23:59" : `${String(Number(start.slice(11, 13)) + 1).padStart(2, "0")}:00`);
  fields.priority.value = item?.priority ?? "Medium";

  fields.appointmentId.replaceChildren(new Option("None", ""), ...data.appointments
    .filter(a => a.end >= now() || a.id === item?.appointmentId)
    .map(a => new Option(`${a.title}  (${niceDay(a.start)} ${a.start.slice(11)})`, a.id)));
  fields.appointmentId.value = item?.appointmentId ?? "";
  fields.minutesBefore.value = String(item?.minutesBefore ?? 0);
  updateLink();
  editor.showModal();
}

// A linked reminder takes its date and time from the appointment
function updateLink() {
  const appointment = editing.kind === "reminder" &&
    data.appointments.find(a => a.id === fields.appointmentId.value);
  if (appointment) {
    const when = store.beforeStart(appointment.start, Number(fields.minutesBefore.value));
    fields.date.value = when.slice(0, 10);
    fields.start.value = when.slice(11);
  }
  fields.minutesBefore.disabled = !appointment;
  fields.date.disabled = fields.start.disabled = Boolean(appointment);
}

fields.appointmentId.addEventListener("change", updateLink);
fields.minutesBefore.addEventListener("change", updateLink);
$("#editor-cancel").addEventListener("click", () => editor.close());

$("#editor-form").addEventListener("submit", event => {
  event.preventDefault();
  const { kind, item } = editing;
  const title = fields.title.value.trim();
  const when = `${fields.date.value}T${fields.start.value}`;
  const problem = text => { $("#editor-problem").textContent = text; };
  if (!title) return problem("Enter a title.");

  if (kind === "appointment") {
    if (!fields.end.value || fields.end.value <= fields.start.value) {
      return problem("The end time must be after the start time.");
    }
    if (when !== item?.start && when < now()) return problem(PASSED);
    const values = { title, description: fields.description.value.trim(), start: when,
      end: `${fields.date.value}T${fields.end.value}`, priority: fields.priority.value };
    if (item) store.updateAppointment(item, values);
    else data.appointments.push({ id: store.newId(), ...values });
  } else {
    if (when < now()) return problem(PASSED);
    const appointmentId = fields.appointmentId.value;
    const values = { title, description: fields.description.value.trim(), when, appointmentId,
      minutesBefore: appointmentId ? Number(fields.minutesBefore.value) : 0,
      notified: false, stopped: false };
    if (item) Object.assign(item, values);
    else store.addReminder(values);
  }
  editor.close();
  changed();
});

for (const button of $$("#schedule [data-act]")) {
  button.addEventListener("click", () => {
    const item = chosen("schedule", data.appointments);
    if (button.dataset.act === "add") return openEditor("appointment");
    if (!item) return;
    if (button.dataset.act === "edit") return openEditor("appointment", item);
    if (confirm("Delete this appointment and any reminders linked to it?")) {
      store.deleteAppointment(item.id);
      changed();
    }
  });
}

for (const button of $$("#reminders [data-act]")) {
  button.addEventListener("click", () => {
    const item = chosen("reminders", data.reminders);
    const act = button.dataset.act;
    if (act === "add") return openEditor("reminder");
    if (!item) return;
    if (act === "edit") return openEditor("reminder", item);
    if (act === "delete") {
      if (!confirm("Delete this reminder?")) return;
      data.reminders = data.reminders.filter(r => r !== item);
    } else if (act === "snooze") {
      Object.assign(item, { when: store.minutesLater(10), notified: false, stopped: false });
    } else {
      if (item.stopped && !item.notified && item.when < now()) {
        return alert("Use Edit to choose a new time for this reminder.");
      }
      item.stopped = !item.stopped;
    }
    changed();
  });
}

$("#schedule-view").addEventListener("change", renderSchedule);

// ---------- tasks ----------

const taskForm = $("#task-form").elements;

function reminderTime(day, time) {
  // A late task is reminded today. null: that moment has passed.
  const when = `${day > today() ? day : today()}T${time}`;
  return time && when > now() ? when : null;
}

function renderTasks() {
  const items = ($("#task-view").value === "today" ? store.tasksForToday() : [...data.tasks])
    .sort((a, b) => a.day.localeCompare(b.day));

  table($("#tasks-table"), "tasks", ["Task", "Day", "Reminder", "State"], items.map(task => {
    const name = element("label");
    const box = element("input");
    box.type = "checkbox";
    box.checked = Boolean(task.doneOn);
    box.addEventListener("change", () => { store.setTaskDone(task, box.checked); changed(); });
    name.append(box, ` ${task.title}`);
    const reminder = store.taskReminder(task.id)?.when;
    return { id: task.id, cells: [name, task.day,
      !reminder ? "-" : reminder.startsWith(task.day) ? reminder.slice(11) : reminder.replace("T", " "),
      task.doneOn ? "Done" : task.day < today() ? "Late" : "To do"] };
  }));

  let hint = "Tick a task when you finish it. Unfinished tasks stay in Today.";
  if (settings.taskReminder) hint += ` All unfinished tasks are reminded at ${settings.taskTime}.`;
  $("#task-hint").textContent = hint;
}

taskForm.remind.addEventListener("change", () => { taskForm.time.disabled = !taskForm.remind.checked; });

$("#task-form").addEventListener("submit", event => {
  event.preventDefault();
  const title = taskForm.title.value.trim();
  const hint = text => { $("#task-hint").textContent = text; };
  if (!title) return hint("Write the task first.");
  if (taskForm.day.value < today()) return hint("This day has passed.");

  let when = null;
  if (taskForm.remind.checked) {
    when = reminderTime(taskForm.day.value, taskForm.time.value);
    if (!when) return hint(PASSED);
  }
  const task = { id: store.newId(), title, day: taskForm.day.value, doneOn: null };
  data.tasks.push(task);
  if (when) store.setTaskReminder(task, when);
  taskForm.title.value = "";
  taskForm.remind.checked = false;
  taskForm.time.disabled = true;
  changed();
});

for (const button of $$("#tasks [data-act]")) {
  button.addEventListener("click", () => {
    const task = chosen("tasks", data.tasks);
    if (!task) return $("#task-hint").textContent = "Choose a task first.";

    if (button.dataset.act === "delete") {
      if (!confirm("Delete this task?")) return;
      store.deleteTask(task.id);
    } else if (button.dataset.act === "rename") {
      const title = prompt("Rename task", task.title)?.trim();
      if (!title) return;
      task.title = title;
      for (const r of data.reminders) if (r.taskId === task.id) r.title = title;
    } else {
      if (task.doneOn) return $("#task-hint").textContent = "This task is already done.";
      const current = store.taskReminder(task.id)?.when.slice(11) ?? "";
      const answer = prompt("Remind me at (HH:MM, 24-hour). Leave empty to remove it.", current);
      if (answer === null) return;
      const time = answer.trim().padStart(5, "0");
      let when = null;
      if (answer.trim()) {
        if (!/^([01]\d|2[0-3]):[0-5]\d$/.test(time)) return alert("Write the time like 18:00");
        when = reminderTime(task.day, time);
        if (!when) return alert(PASSED);
      }
      store.setTaskReminder(task, when);
    }
    changed();
  });
}

$("#task-view").addEventListener("change", renderTasks);

// ---------- PC control, smart home, robot ----------

$("#web-form").addEventListener("submit", event => {
  event.preventDefault();
  const input = event.target.elements.address;
  const text = input.value.trim();
  let address = null;
  try {
    const url = new URL(text.includes("://") ? text : `https://${text}`);
    if (/^https?:$/.test(url.protocol) && url.hostname.includes(".") && !/\s/.test(text)) address = url.href;
  } catch { /* not an address */ }

  if (!address) return $("#pc-message").textContent = "Write a website address, like youtube.com";
  window.open(address, "_blank", "noopener");
  $("#pc-message").textContent = `Opened ${address}`;
  input.value = "";
});

async function switchDevice(device, on) {
  $("#home-message").textContent = "Sending...";
  const result = await sendToDevice(CONFIG.HOME_URL, { device, on });
  const message = result.ok ? `${device === "fan" ? "Fan" : "Light"} is ${on ? "on" : "off"}` : result.message;
  $("#home-message").textContent = message;
  return { ok: result.ok, message };
}

for (const button of $$("[data-device]")) {
  button.addEventListener("click", () => switchDevice(button.dataset.device, Boolean(button.dataset.on)));
}

const commands = [];

function renderCommands() {
  table($("#commands"), "commands", ["Command", "Time", "Result"],
    commands.map(c => ({ cells: [c.label, c.time, c.result] })));
}

async function sendRobot(label, command, value = "") {
  const entry = { label, time: new Date().toLocaleTimeString("en-GB"), result: "Sending..." };
  commands.unshift(entry);
  commands.splice(50);
  renderCommands();

  const result = await sendToDevice(CONFIG.ROBOT_URL, { command, value });
  entry.result = result.message;
  renderCommands();
  if (result.reply) {
    const { battery, mode } = result.reply;
    $("#robot-status").textContent = "Robot: Connected";
    if (typeof battery === "number" && battery >= 0 && battery <= 100) {
      $("#battery").textContent = `${Math.round(battery)}%`;
      $("#battery-bar").style.width = `${battery}%`;
    }
    if (["Study", "Break", "Sleep"].includes(mode)) $("#mode").textContent = `Mode: ${mode}`;
  } else {
    $("#robot-status").textContent = "Robot: Not connected";
  }
  return { ok: result.ok, message: result.message };
}

for (const button of $$("[data-command]")) {
  button.addEventListener("click", () => sendRobot(button.textContent, button.dataset.command));
}
$("#set-mode").addEventListener("click", () => {
  const mode = $("#mode-box").value;
  sendRobot(`Mode: ${mode}`, "mode", mode);
});
$("#screen-form").addEventListener("submit", async event => {
  event.preventDefault();
  const input = event.target.elements.text;
  const text = input.value.trim();
  if (text && (await sendRobot(`Screen: ${text}`, "show_text", text)).ok) input.value = "";
});

// ---------- settings ----------

const settingsForm = $("#settings-form").elements;

function showSettings(values) {
  for (const [key, value] of Object.entries(values)) {
    const field = settingsForm[key];
    if (field.type === "checkbox") field.checked = value;
    else field.value = value;
  }
}

function applyMirror() {
  $("#video").classList.toggle("mirror", settings.mirror);
}

$("#settings-form").addEventListener("submit", event => {
  event.preventDefault();
  const values = {};
  for (const [key, old] of Object.entries(store.DEFAULT_SETTINGS)) {
    const field = settingsForm[key];
    values[key] = field.type === "checkbox" ? field.checked
      : typeof old === "number" ? Number(field.value) : field.value;
  }
  store.saveSettings(values);
  applyMirror();
  if (values.alerts) window.Notification?.requestPermission();
  $("#settings-message").textContent = "Saved.";
});
$("#defaults").addEventListener("click", () => showSettings(store.DEFAULT_SETTINGS));

// ---------- alerts ----------

let audio = null;
let ringing = null;
let ringStop = null;
let ringIds = [];
let ringTasks = false;

// Browsers allow sound only after the first click on the page
document.addEventListener("pointerdown", () => {
  audio ??= new AudioContext();
  audio.resume();
});

function chime() {
  if (!audio) return;
  const notes = [784, 988, 1175, 988, 1568, 0, 1175, 1568];
  [...notes, ...notes].forEach((frequency, i) => {
    if (!frequency) return;
    const start = audio.currentTime + i * 0.14;
    const tone = audio.createOscillator();
    const volume = audio.createGain();
    tone.frequency.value = frequency;
    volume.gain.setValueAtTime(0.25, start);
    volume.gain.exponentialRampToValueAtTime(0.001, start + 0.45);
    tone.connect(volume).connect(audio.destination);
    tone.start(start);
    tone.stop(start + 0.5);
  });
}

$("#test-sound").addEventListener("click", () => {
  window.Notification?.requestPermission();
  chime();
});

function log(list, text, color) {
  const item = element("li", `${new Date().toLocaleTimeString("en-GB")}  ${text}`);
  item.style.color = color || "";
  $(list).prepend(item);
  while ($(list).children.length > 200) $(list).lastChild.remove();
}

function notify(title, message) {
  const line = `${title}: ${message}`;
  log("#messages", line);
  if (!settings.alerts) return;
  const box = $("#banner");
  const lines = box.hidden ? [] : $("#banner-text").textContent.split("\n");
  $("#banner-text").textContent = [...lines, line].slice(-4).join("\n");
  box.hidden = false;
}

function snoozeButtons() {
  for (const button of $$("#banner [data-snooze]")) button.hidden = !ringIds.length && !ringTasks;
}

function closeAlerts() {
  clearInterval(ringing);
  clearTimeout(ringStop);
  ringing = null;
  ringIds = [];
  ringTasks = false;
  $("#banner").hidden = true;
  $("#popup-text").textContent = "";
  if ($("#popup").open) $("#popup").close();
  snoozeButtons();
}

$("#dismiss").addEventListener("click", closeAlerts);
$("#popup-ok").addEventListener("click", closeAlerts);
$("#popup").addEventListener("cancel", closeAlerts);

for (const button of $$("[data-snooze]")) {
  button.addEventListener("click", () => {
    const later = store.minutesLater(Number(button.dataset.snooze));
    for (const r of data.reminders) {
      if (ringIds.includes(r.id)) Object.assign(r, { when: later, notified: false, stopped: false });
    }
    if (ringTasks) data.taskSnooze = later;
    closeAlerts();
    changed();
  });
}

function checkReminders() {
  const due = store.takeDueReminders();
  const tasks = store.takeDueTasks();
  const titles = due.map(r => r.title);

  for (const r of due) notify("Reminder", r.description ? `${r.title} - ${r.description}` : r.title);
  if (tasks.length) {
    const text = `Not finished yet (${tasks.length}): ${tasks.map(t => t.title).join(", ")}`;
    notify("Tasks", text);
    titles.push(text);
  }
  if (!titles.length) return;
  changed();
  if (!settings.alerts) return;

  ringIds.push(...due.map(r => r.id));
  ringTasks ||= tasks.length > 0;
  snoozeButtons();
  const earlier = $("#popup-text").textContent;
  $("#popup-text").textContent = [...(earlier ? [earlier] : []), ...titles].join("\n");
  if (!$("#popup").open && !editor.open) $("#popup").showModal();
  if (window.Notification?.permission === "granted") {
    new Notification("Reminder", { body: titles.join(", ") });
  }
  if (settings.sound && !ringing) {
    chime();
    ringing = setInterval(chime, 3000);
    ringStop = setTimeout(() => clearInterval(ringing), 60000);
  }
}

// ---------- focus monitoring ----------

const video = $("#video");
let landmarker = null;
let stream = null;
let detector = new FocusDetector();
let session = "";
let period = null;
let lastStatus = null;
let sentStatus = null;

function setStatus(status, text = status) {
  for (const node of $$("[data-status]")) {
    node.textContent = text;
    node.style.color = COLORS[status] || "";
  }
}

function record(status) {
  const time = Date.now();
  // A long gap (sleeping computer) is not counted
  if (period && time - period.end > 10000) period = null;
  if (period) period.end = time;

  if (status !== period?.status) {
    period = STATES.includes(status) ? { session, status, start: time, end: time } : null;
    if (period) {
      data.periods.push(period);
      log("#history", status, COLORS[status]);
    }
  }
  if (STATES.includes(status) && status !== sentStatus) {
    sentStatus = status;
    send("FOCUS_STATUS_CHANGED", { status });
  }
}

const label = (ratio, low, high, lowText, highText) =>
  ratio < low ? lowText : ratio > high ? highText : "CENTER";

function verticalRatio(points) {
  const ratio = (iris, top, bottom) => (points[iris].y - Math.min(points[top].y, points[bottom].y)) /
    Math.max(Math.abs(points[bottom].y - points[top].y), 1e-6);
  return (ratio(468, 159, 145) + ratio(473, 386, 374)) / 2;
}

function analyse() {
  if (!stream || video.readyState < 2) return;

  const result = landmarker.detectForVideo(video, performance.now());
  const points = result.faceLandmarks?.[0];
  const matrix = result.facialTransformationMatrixes?.[0]?.data;
  const face = points && matrix
    ? { ...headPose(matrix), gaze: gazeRatio(points, video.videoWidth, video.videoHeight) }
    : null;

  const status = detector.update(face, performance.now() / 1000);
  setStatus(status, status === "CALIBRATING" ? "CALIBRATING: look at the screen" : status);
  record(status);

  const taken = detector.calibration;
  $("#calibration").hidden = taken === null;
  $("#calibration").value = taken ?? 0;

  if (face) {
    const roll = Math.atan2(matrix[1], matrix[0]) * 180 / Math.PI;
    $("#head").textContent = `Head: pitch ${face.pitch.toFixed(0)}°, yaw ${face.yaw.toFixed(0)}°, roll ${roll.toFixed(0)}°`;
    $("#gaze").textContent = `Gaze: ${label(face.gaze, .38, .62, "IMAGE LEFT", "IMAGE RIGHT")} / ` +
      label(verticalRatio(points), .3, .7, "UP", "DOWN");
  } else {
    $("#head").textContent = "Head: face not detected";
    $("#gaze").textContent = "Gaze: not available";
  }

  if (status === "DISTRACTED" && lastStatus !== "DISTRACTED" && settings.distraction) {
    notify("Focus", "You seem distracted");
  }
  lastStatus = status;
}

async function start() {
  $("#start").disabled = true;
  $("#camera-text").textContent = "Starting camera...";
  try {
    stream = await navigator.mediaDevices.getUserMedia({ video: { width: 640, height: 480 } });
    video.srcObject = stream;
    await video.play();
    $("#camera-text").textContent = "Loading face detection...";
    landmarker ??= await createLandmarker();
  } catch (error) {
    stop();
    $("#camera-text").textContent = `Camera Error: ${error.message}`;
    return;
  }
  detector = new FocusDetector();
  session = store.newId();
  $("#camera-text").textContent = "";
  $("#stop").disabled = false;
  $("#recalibrate").disabled = false;
  $("#ov-running").textContent = "Monitoring is running";
}

function stop() {
  stream?.getTracks().forEach(track => track.stop());
  stream = null;
  video.srcObject = null;
  period = null;
  lastStatus = null;
  sentStatus = null;
  $("#start").disabled = false;
  $("#stop").disabled = true;
  $("#recalibrate").disabled = true;
  $("#calibration").hidden = true;
  $("#camera-text").textContent = "Camera stopped";
  $("#head").textContent = "Head: waiting for camera";
  $("#gaze").textContent = "Gaze: waiting for camera";
  $("#ov-running").textContent = "Monitoring is off";
  setStatus("Not Started");
  changed();
}

$("#start").addEventListener("click", start);
$("#stop").addEventListener("click", stop);
$("#recalibrate").addEventListener("click", () => {
  detector.recalibrate();
  notify("Focus", "Recalibrating: sit normally and look at the screen");
});

// ---------- AI backend and voice commands ----------

function setBackend(up) {
  const word = up ? "Connected" : "Offline";
  $("#pill").textContent = `● AI Backend ${word}`;
  $("#pill").style.color = up ? COLORS.FOCUSED : "";
  $("#ov-backend").textContent = word;
  $("#ov-backend-hint").textContent = up ? "The AI backend is receiving focus events" : "Waiting for the AI backend";
  $("#robot-backend").textContent = `AI Backend: ${word}`;
}

// Returns [ok, message], or a promise of it for devices
function runCommand(command) {
  const text = key => typeof command[key] === "string" ? command[key].trim() : "";
  const { action } = command;
  const title = text("title");

  if (action === "list_tasks") {
    const open = store.openToday().map(t => t.title);
    return [true, open.length ? `Tasks left today: ${open.join(", ")}` : "No tasks left today"];
  }
  if (action === "robot" && text("command")) {
    return sendRobot(`Voice: ${text("command")} ${text("value")}`.trim(), text("command"), text("value"))
      .then(r => [r.ok, r.message]);
  }
  if (action === "home" && ["light", "fan"].includes(command.device) && typeof command.on === "boolean") {
    return switchDevice(command.device, command.on).then(r => [r.ok, r.message]);
  }
  if (action === "add_task") {
    const day = text("day") || today();
    if (!title) return [false, "What is the task?"];
    if (!/^\d{4}-\d\d-\d\d$/.test(day) || day < today()) return [false, "This day is not valid"];
    data.tasks.push({ id: store.newId(), title, day, doneOn: null });
    changed();
    return [true, `Task added: ${title}`];
  }
  if (action === "add_reminder") {
    const when = text("when");
    if (!title) return [false, "What should I remind you about?"];
    if (!/^\d{4}-\d\d-\d\dT\d\d:\d\d$/.test(when) || when <= now()) return [false, "This time is not valid"];
    store.addReminder({ title, when });
    changed();
    return [true, `I will remind you: ${title}`];
  }
  return [false, "Not available in the web version"];
}

// ---------- pages and clock ----------

const RENDER = { overview: renderOverview, statistics: renderStatistics, schedule: renderSchedule,
  reminders: renderReminders, tasks: renderTasks, robot: renderCommands };
let page = "overview";

function render() {
  RENDER[page]?.();
}

for (const button of $$("nav button")) {
  button.addEventListener("click", () => {
    page = button.dataset.page;
    for (const section of $$("section")) section.hidden = section.id !== page;
    for (const other of $$("nav button")) other.classList.toggle("active", other === button);
    $("#title").textContent = button.textContent.trim();
    if (page === "settings") {
      showSettings(settings);
      $("#settings-message").textContent = "";
    }
    render();
  });
}

// A worker keeps ticking when the tab is in the background
const code = "setInterval(() => postMessage(0), 100)";
const clock = new Worker(URL.createObjectURL(new Blob([code], { type: "text/javascript" })));
let ticks = 0;

clock.onmessage = () => {
  if (landmarker && stream) analyse();
  ticks++;
  if (ticks % 10 === 0) checkReminders();
  // Tables are redrawn only now and then, so a selection is not disturbed
  if (ticks % 50 === 0) {
    if (stream) save();
    if (page === "overview" || page === "statistics") render();
  }
};

window.addEventListener("pagehide", save);

taskForm.day.value = taskForm.day.min = today();
taskForm.time.value = store.minutesLater(60).slice(11);
for (const p of data.periods.slice(-20)) {
  const item = element("li", `${store.localTime(new Date(p.start)).replace("T", "  ")}  ${p.status}`);
  item.style.color = COLORS[p.status];
  $("#history").prepend(item);
}
applyMirror();
render();
checkReminders();
connect(text => notify(...text.split(/: (.*)/s).slice(0, 2)), runCommand, setBackend);
