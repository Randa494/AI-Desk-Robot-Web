# AI Desk Robot – Communication Contract
**Version:** 1.0 – Proposed  
**Owner:** Team 2 – Computer Vision & Laptop Application  
**Status:** Draft – Pending Team 3 Agreement

## 1. Purpose

This document defines the communication protocol between:

- **Team 2:** Computer Vision & Laptop Application.
- **Team 3:** AI & Voice Backend.

The goal is to enable real-time, bidirectional communication between the laptop application and the AI backend.

## 2. Communication Protocol

| Item | Proposed Value |
|---|---|
| Protocol | WebSocket |
| Message format | JSON |
| Laptop application | WebSocket Client |
| AI Backend | WebSocket Server |
| Local testing URL | `ws://localhost:8765` |
| Production URL | To be provided by Team 3 |

The local URL is only for development and testing. It is not the final integration address.

## 3. General Message Structure

All messages should follow this structure:

```json
{
  "event_id": "unique-message-id",
  "event": "EVENT_NAME",
  "source": "computer_vision",
  "timestamp": "2026-12-10T20:00:00+02:00",
  "data": {}
}
```

### Fields

- `event_id`: Unique identifier for each message.
- `event`: Name of the event.
- `source`: Component that generated the event.
- `timestamp`: ISO 8601 timestamp.
- `data`: Event-specific information.

## 4. Team 2 → Team 3: Computer Vision Events

### 4.1 FOCUS_STATUS_CHANGED

Triggered whenever the focus status changes.

Example:

```json
{
  "event_id": "evt-001",
  "event": "FOCUS_STATUS_CHANGED",
  "source": "computer_vision",
  "timestamp": "2026-12-10T20:00:00+02:00",
  "data": {
    "status": "DISTRACTED"
  }
}
```

Supported statuses:

- `FOCUSED`
- `DISTRACTED`
- `AWAY`

**Expected AI Backend behavior:**

The AI backend may decide whether a voice response or reminder is appropriate based on the received status.

Note: Focus status is a heuristic estimate based on head pose and gaze signals, not a guaranteed measurement of attention.

## 5. Team 3 → Team 2: AI Backend Responses

### 5.1 ROBOT_RESPONSE

Proposed event for sending a response or action from the AI backend to the laptop application.

Example:

```json
{
  "event_id": "evt-002",
  "event": "ROBOT_RESPONSE",
  "source": "ai_backend",
  "timestamp": "2026-12-10T20:00:05+02:00",
  "data": {
    "action": "SPEAK",
    "message": "Let's get back to work!"
  }
}
```

Proposed actions:

- `SPEAK`: Display or forward a text response for speech.
- `DISPLAY`: Show a message on the laptop dashboard.
- `NONE`: No action required.

The final action list and responsibility for text-to-speech execution must be confirmed with Team 3.

### 5.2 COMMAND (voice commands)

Sent by the AI backend after it understands what the user asked for. The
laptop only does it if `ALLOW_VOICE_COMMANDS = True` in `connections.py`. The
connection stays open as long as the application is running, with or without monitoring.

```json
{
  "event_id": "evt-003",
  "event": "COMMAND",
  "source": "ai_backend",
  "data": { "action": "add_reminder", "title": "Drink water", "when": "2026-12-15T18:00" }
}
```

| `action` | Other fields in `data` |
|---|---|
| `add_task` | `title`, optional `day` (`YYYY-MM-DD`, default today) |
| `add_reminder` | `title`, `when` (`YYYY-MM-DDTHH:MM`, local time) |
| `list_tasks` | none |
| `open_website` | `value`: the address |
| `open_app` | `value`: `notepad`, `calculator`, `explorer` or `paint` |
| `volume_up`, `volume_down`, `mute`, `play_pause`, `next_track`, `previous_track`, `lock` | none |
| `robot` | `command` (see `robot_control/link.py`), optional `value` |
| `home` | `device` (`light` or `fan`), `on` (`true` / `false`) |

### 5.3 COMMAND_RESULT (laptop to backend)

The answer to every `COMMAND`, so it can be spoken.

```json
{
  "event_id": "evt-004",
  "event": "COMMAND_RESULT",
  "source": "laptop_app",
  "timestamp": "2026-12-15T17:00:00+02:00",
  "data": { "command_id": "evt-003", "ok": true, "message": "I will remind you: Drink water" }
}
```

## 6. Connection Management

The laptop application should:

1. Attempt to connect to the AI backend.
2. Detect connection failures.
3. Attempt reconnection when necessary.
4. Avoid crashing when the backend is unavailable.
5. Close the connection safely when the application stops.

The Team 2 client runs on its own thread, retries the connection every few seconds, and keeps up to 20 unsent events in memory while the backend is unavailable (lost when the application closes).

## 7. Duplicate Message Handling

Each event must have a unique `event_id`.

The receiver should use this identifier to recognize duplicate messages.

For reliable delivery, the teams should agree on whether messages require acknowledgements (ACKs). The current implementation does not yet implement ACK-based delivery.

## 8. Error Handling

Proposed error behavior:

- Invalid JSON: Reject the message.
- Unknown event: Ignore or return an error response.
- Missing required fields: Reject the message.
- Connection failure: Attempt reconnection.
- Processing failure: Return an error event if agreed by both teams.

## 9. Integration Responsibilities

### Team 2 – Computer Vision & Laptop Application

- Capture camera frames.
- Detect faces.
- Estimate head pose and gaze direction.
- Estimate focus status.
- Generate and send CV events.
- Receive and process AI backend responses.
- Integrate events with the desktop dashboard.

### Team 3 – AI & Voice Backend

- Implement the AI backend.
- Receive computer vision events.
- Handle AI conversation and intent processing.
- Manage speech-to-text and text-to-speech integration.
- Generate appropriate robot responses.
- Send responses to the laptop application.

## 10. Pending Decisions

The following details require agreement between Team 2 and Team 3:

1. Final WebSocket server URL and port.
2. Whether Team 3 will use WebSocket or another protocol.
3. Final list of supported events.
4. Whether the backend sends responses automatically after receiving CV events.
5. Final response and action formats.
6. Whether ACK messages are required.
7. Which component handles text-to-speech playback.
8. How the ESP32 receives commands from the laptop application or AI backend.

## 11. Current Implementation Status

| Component | Status |
|---|---|
| Camera module | Implemented and tested |
| Face detection | Implemented and tested |
| Head pose estimation | Implemented and tested |
| Gaze estimation | Implemented and tested |
| Focus detection | Implemented and tested |
| PySide6 dashboard | Implemented and tested |
| Event manager | Implemented and tested |
| WebSocket client | Implemented and tested locally |
| CV → WebSocket integration | Successfully tested locally |
| AI backend integration | Pending Team 3 |
| Backend → Laptop communication | Implemented on the laptop (`SPEAK` / `DISPLAY` shown as text); tested with the local test server only |

**Important:** The local WebSocket server is a testing server, not the actual AI backend.

---

**Document End**  
Team 2 – Computer Vision & Laptop Application  
AI Desk Robot Project