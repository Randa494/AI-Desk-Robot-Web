// Saved data and the rules around it, like application/data_store.py.
// Everything stays in this browser.

import { CONFIG } from "./config.js";

const KEY = "ai-desk-robot";
export const STATES = ["FOCUSED", "DISTRACTED", "AWAY"];
const LIMITS = ["YAW_LIMIT", "PITCH_DOWN_LIMIT", "GAZE_LIMIT", "DISTRACTION_SECONDS", "AWAY_SECONDS"];

export const DEFAULT_SETTINGS = {
  mirror: true, alerts: true, sound: true, distraction: true,
  taskReminder: true, taskTime: "18:00",
  ...Object.fromEntries(LIMITS.map(key => [key, CONFIG[key]])),
};

function load() {
  const empty = { tasks: [], appointments: [], reminders: [], periods: [], settings: {},
    taskRemindedOn: "", taskSnooze: "" };
  try {
    return { ...empty, ...JSON.parse(localStorage.getItem(KEY)) };
  } catch {
    return empty;
  }
}

export const data = load();
for (const r of data.reminders) {
  if ("rung" in r) { r.notified = r.rung; delete r.rung; }
}
export const settings = { ...DEFAULT_SETTINGS, ...data.settings };

const applyLimits = () => { for (const key of LIMITS) CONFIG[key] = settings[key]; };
applyLimits();

export function save() {
  const oldest = Date.now() - 30 * 24 * 3600 * 1000;
  data.periods = data.periods.filter(p => p.end > oldest);
  localStorage.setItem(KEY, JSON.stringify(data));
}

export function saveSettings(values) {
  if (values.taskTime !== settings.taskTime || values.taskReminder !== settings.taskReminder) {
    data.taskRemindedOn = "";
    data.taskSnooze = "";
  }
  Object.assign(settings, values);
  data.settings = { ...settings };
  applyLimits();
  save();
}

// ---------- dates: "2026-12-31" and "2026-12-31T18:00", local time ----------

const pad = n => String(n).padStart(2, "0");
export const dayOf = d => `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
export const localTime = d => `${dayOf(d)}T${pad(d.getHours())}:${pad(d.getMinutes())}`;
export const today = () => dayOf(new Date());
export const now = () => localTime(new Date());
export const minutesLater = minutes => localTime(new Date(Date.now() + minutes * 60000 + 59000));
export const newId = () => crypto.randomUUID();

export function niceDay(text, year = false) {
  return new Date(`${text.slice(0, 10)}T00:00`).toLocaleDateString("en-GB",
    { weekday: "short", day: "2-digit", month: "short", ...(year && { year: "numeric" }) })
    .replace(",", "");
}

export function duration(seconds) {
  const minutes = Math.floor(seconds / 60);
  if (minutes >= 60) return `${Math.floor(minutes / 60)} h ${minutes % 60} min`;
  return minutes ? `${minutes} min` : `${Math.floor(seconds)} s`;
}

// ---------- tasks ----------

export const openToday = () => tasksForToday().filter(t => !t.doneOn);

export function tasksForToday() {
  const day = today();
  return data.tasks.filter(t => t.day === day || (t.day < day && (!t.doneOn || t.doneOn === day)));
}

export const taskReminder = id => data.reminders.find(r => r.taskId === id);

export function setTaskReminder(task, when) {
  data.reminders = data.reminders.filter(r => r.taskId !== task.id);
  if (when) {
    addReminder({ title: task.title, when, taskId: task.id, stopped: Boolean(task.doneOn) });
  }
}

export function setTaskDone(task, done) {
  task.doneOn = done ? today() : null;
  for (const r of data.reminders) if (r.taskId === task.id) r.stopped = done;
}

export function deleteTask(id) {
  data.tasks = data.tasks.filter(t => t.id !== id);
  data.reminders = data.reminders.filter(r => r.taskId !== id);
}

// ---------- appointments and reminders ----------

export const beforeStart = (start, minutes) =>
  localTime(new Date(new Date(start).getTime() - minutes * 60000));

export function addReminder(values) {
  const reminder = { id: newId(), description: "", appointmentId: "", minutesBefore: 0,
    taskId: "", notified: false, stopped: false, ...values };
  data.reminders.push(reminder);
  return reminder;
}

export function updateAppointment(item, values) {
  const moved = item.start !== values.start;
  Object.assign(item, values);
  if (!moved) return;
  for (const r of data.reminders) {
    if (r.appointmentId === item.id) {
      Object.assign(r, { when: beforeStart(item.start, r.minutesBefore), notified: false });
    }
  }
}

export function deleteAppointment(id) {
  data.appointments = data.appointments.filter(a => a.id !== id);
  data.reminders = data.reminders.filter(r => r.appointmentId !== id);
}

// Reminders that are due now; they are marked as shown
export function takeDueReminders() {
  const due = data.reminders.filter(r => !r.notified && !r.stopped && r.when <= now());
  for (const r of due) r.notified = true;
  return due;
}

// Unfinished tasks to remind about: once a day at the chosen time, or after a snooze
export function takeDueTasks() {
  if (!settings.taskReminder) return [];
  const snoozeOver = data.taskSnooze && data.taskSnooze <= now();
  const first = data.taskRemindedOn !== today() && now().slice(11) >= settings.taskTime;
  if (!first && !snoozeOver) return [];
  data.taskSnooze = "";
  if (first) data.taskRemindedOn = today();
  save();
  return openToday();
}

// ---------- focus history ----------

// Seconds per status on one day, the periods, distractions and focus share
export function summary(date) {
  const start = new Date(date.getFullYear(), date.getMonth(), date.getDate()).getTime();
  const end = new Date(date.getFullYear(), date.getMonth(), date.getDate() + 1).getTime();
  const seconds = { FOCUSED: 0, DISTRACTED: 0, AWAY: 0 };
  const periods = [];

  for (const p of data.periods) {
    const from = Math.max(p.start, start);
    const to = Math.min(p.end, end);
    if (to <= from) continue;
    seconds[p.status] += (to - from) / 1000;
    periods.push({ status: p.status, from, to, session: p.session });
  }
  const desk = seconds.FOCUSED + seconds.DISTRACTED;
  return {
    seconds, periods,
    distractions: periods.filter(p => p.status === "DISTRACTED").length,
    percent: desk ? Math.round(100 * seconds.FOCUSED / desk) : null,
    sessions: new Set(periods.map(p => p.session)).size,
  };
}
