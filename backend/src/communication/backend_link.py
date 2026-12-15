"""Keeps the AI backend connection on its own thread, so that a slow or
missing server never blocks the camera loop."""

import json
import threading
from collections import deque

import websocket

from communication.websocket_client import WebSocketClient


RETRY_SECONDS = 3.0
POLL_SECONDS = 0.1
SUPPORTED_ACTIONS = ("SPEAK", "DISPLAY")


def parse_response(raw):
    """Return the message if it is a valid ROBOT_RESPONSE or COMMAND,
    else None."""

    try:
        message = json.loads(raw)
    except (TypeError, ValueError):
        return None

    if not isinstance(message, dict):
        return None

    event = message.get("event")

    if event not in ("ROBOT_RESPONSE", "COMMAND"):
        return None

    data = message.get("data")

    if not isinstance(message.get("event_id"), str) or not message["event_id"]:
        return None

    if not isinstance(data, dict):
        return None

    if event == "COMMAND":
        return message if isinstance(data.get("action"), str) else None

    if data.get("action") not in SUPPORTED_ACTIONS:
        return None

    if not isinstance(data.get("message"), str):
        return None

    return message


class BackendLink:

    def __init__(self, server_url="ws://localhost:8765",
                 on_response=None, on_connection_change=None):
        self.client = WebSocketClient(server_url)
        self.on_response = on_response or (lambda message: None)
        self.on_connection_change = on_connection_change or (lambda up: None)

        # Events waiting to be sent; the oldest are dropped when full
        self.outbox = deque(maxlen=20)
        self.seen_ids = deque(maxlen=200)

        self._stop_event = threading.Event()
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._connected = False

    def start(self):
        self._thread.start()

    def send_event(self, event):
        """Queue an event. Returns immediately."""

        self.outbox.append(event)

    def stop(self):
        self._stop_event.set()
        if self._thread.is_alive():
            self._thread.join(timeout=self.client.timeout + 1)

    def _set_connected(self, connected):
        if connected != self._connected:
            self._connected = connected
            self.on_connection_change(connected)

    def _run(self):
        while not self._stop_event.is_set():

            if not self.client.is_connected:
                self._set_connected(False)

                if not self.client.connect():
                    self._stop_event.wait(RETRY_SECONDS)
                    continue

            self._set_connected(True)

            try:
                self._flush()
                self._receive()
            except Exception as error:
                print("Backend connection lost:", error)
                self.client.disconnect()

        self.client.disconnect()
        self._set_connected(False)

    def _flush(self):
        connection = self.client.connection
        connection.settimeout(self.client.timeout)

        while self.outbox:
            # Remove only after a successful send
            connection.send(json.dumps(self.outbox[0]))
            print("Event sent successfully!")
            self.outbox.popleft()

    def _receive(self):
        connection = self.client.connection
        connection.settimeout(POLL_SECONDS)

        try:
            raw = connection.recv()
        except websocket.WebSocketTimeoutException:
            return

        if not raw:
            raise ConnectionError("Server closed the connection")

        message = parse_response(raw)

        if message is None or message["event_id"] in self.seen_ids:
            return

        self.seen_ids.append(message["event_id"])
        self.on_response(message)
