"""The connection to the smart home devices over WiFi.

The controller (for example another ESP32 with relays) runs a WebSocket
server. The laptop sends one command and waits for one reply:

    sent:  {"device": "light", "on": true}
    reply: {"ok": true}
"""

import json

import websocket

# The address is written in connections.py
from connections import HOME_URL

# name -> label. Add a line here for every new device.
DEVICES = {
    "light": "Light",
    "fan": "Fan",
}

TIMEOUT_SECONDS = 2


class SmartHomeLink:

    def __init__(self, url=None):
        self.url = HOME_URL if url is None else url

    def send(self, device, on):
        """Switch a device. Returns (ok, message)."""

        if device not in DEVICES:
            return False, f"Unknown device: {device}"

        if not self.url:
            return False, "Not sent: smart home is not connected yet"

        try:
            controller = websocket.create_connection(
                self.url, timeout=TIMEOUT_SECONDS
            )

            try:
                controller.send(json.dumps({"device": device, "on": on}))
                reply = json.loads(controller.recv())
            finally:
                controller.close()

        except (OSError, ValueError, websocket.WebSocketException) as error:
            return False, f"Smart home not reachable: {error}"

        if isinstance(reply, dict) and reply.get("ok") is True:
            return True, f"{DEVICES[device]} is {'on' if on else 'off'}"

        return False, "The controller refused this command"
