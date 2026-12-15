// Connection to the AI backend. Messages are the ones described in the
// laptop project's communication/communication_contract.md.

import { CONFIG } from "./config.js";

let socket = null;
const seen = new Set();

function message(event, data) {
  return JSON.stringify({
    event_id: crypto.randomUUID(),
    event,
    source: "web_app",
    timestamp: new Date().toISOString(),
    data,
  });
}

export function send(event, data) {
  if (socket?.readyState === WebSocket.OPEN) socket.send(message(event, data));
}

// onText(text): show a reply. onCommand(data): returns [ok, message].
export function connect(onText, onCommand, onState) {
  if (!CONFIG.SERVER_URL) return;

  const retry = () => setTimeout(() => connect(onText, onCommand, onState), 3000);
  try {
    socket = new WebSocket(CONFIG.SERVER_URL);
  } catch (error) {
    console.warn("Bad SERVER_URL:", error.message);
    return;
  }

  socket.onopen = () => onState(true);
  socket.onclose = () => { onState(false); retry(); };
  socket.onmessage = event => {
    let received;
    try {
      received = JSON.parse(event.data);
    } catch {
      return;
    }
    const { event_id: id, event: name, data } = received ?? {};
    if (typeof id !== "string" || !data || seen.has(id)) return;
    seen.add(id);

    if (name === "ROBOT_RESPONSE" && typeof data.message === "string") {
      onText(`Robot: ${data.message}`);
    } else if (name === "COMMAND" && typeof data.action === "string") {
      // A device answers later, so the result may be a promise
      Promise.resolve(CONFIG.ALLOW_VOICE_COMMANDS
        ? onCommand(data) : [false, "Voice commands are turned off"])
        .then(([ok, text]) => {
          onText(`Voice command: ${text}`);
          send("COMMAND_RESULT", { command_id: id, ok, message: text });
        });
    }
  };
}
