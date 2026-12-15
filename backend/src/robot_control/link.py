"""The connection to the robot (ESP32) over WiFi.

The robot runs a WebSocket server. The laptop sends one command and waits
for one reply:

    sent:  {"command": "led_on", "value": ""}
    reply: {"ok": true, "battery": 80, "mode": "Study"}

"battery" and "mode" are optional. Commands: wake, sleep, led_on, led_off,
test_speaker, show_focus, show_text (value: the text), mode (value: one of
MODES).
"""

import json
from urllib.parse import urlsplit

import websocket

# The address is written in connections.py
from connections import ROBOT_URL


DEFAULT_PORT = 81

MODES = ("Study", "Break", "Sleep")

# The window waits this long for the robot at most
TIMEOUT_SECONDS = 2


def full_address(text):
    """A short address ("192.168.1.50") as a complete one."""

    text = text.strip() or ROBOT_URL

    if "://" not in text:
        text = "ws://" + text

    parts = urlsplit(text)

    if parts.port is None:
        parts = parts._replace(netloc=f"{parts.netloc}:{DEFAULT_PORT}")

    return parts.geturl()


class RobotLink:

    def __init__(self, address=ROBOT_URL):
        self.address = address
        self.connected = False
        self.battery = None     # percent, None while unknown
        self.mode = None        # one of MODES, None while unknown

    def send(self, command, value=""):
        """Returns (ok, message)."""

        try:
            robot = websocket.create_connection(
                full_address(self.address), timeout=TIMEOUT_SECONDS
            )

            try:
                robot.send(json.dumps({"command": command, "value": value}))
                reply = json.loads(robot.recv())
            finally:
                robot.close()

            if not isinstance(reply, dict):
                raise ValueError("unexpected reply")

        except (OSError, ValueError, websocket.WebSocketException) as error:
            self.connected = False
            return False, f"Robot not reachable: {error}"

        self.connected = True

        battery = reply.get("battery")

        if isinstance(battery, (int, float)) and 0 <= battery <= 100:
            self.battery = int(battery)

        if reply.get("mode") in MODES:
            self.mode = reply["mode"]

        if reply.get("ok") is True:
            return True, "Done"

        return False, "The robot refused this command"
