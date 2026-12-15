"""Actions on this computer (Windows).

No Qt here, so voice commands (Team 3) can call the same function:

    ok, message = run("open_website", "youtube.com")
    ok, message = run("volume_up")

Only the actions listed here can be run; text is never executed as a command.
Shutting down and restarting are left out on purpose.
"""

import ctypes
import subprocess
import sys
import webbrowser
from urllib.parse import urlparse


# name -> (label, program)
APPS = {
    "notepad": ("Notepad", "notepad.exe"),
    "calculator": ("Calculator", "calc.exe"),
    "explorer": ("File Explorer", "explorer.exe"),
    "paint": ("Paint", "mspaint.exe"),
}

# action -> (Windows media key code, times pressed, message)
KEYS = {
    "volume_up": (0xAF, 5, "Volume up"),
    "volume_down": (0xAE, 5, "Volume down"),
    "mute": (0xAD, 1, "Mute switched"),
    "play_pause": (0xB3, 1, "Play / pause"),
    "next_track": (0xB0, 1, "Next track"),
    "previous_track": (0xB1, 1, "Previous track"),
}

KEY_UP = 0x0002


def web_address(text):
    """The full http(s) address, or None if the text is not a website."""

    text = text.strip()

    if not text or any(character.isspace() for character in text):
        return None

    if "://" not in text:
        text = "https://" + text

    try:
        parts = urlparse(text)
        host = parts.hostname or ""
    except ValueError:
        return None

    if parts.scheme not in ("http", "https"):
        return None

    if "." not in host and host != "localhost":
        return None

    return text


def run(action, value=""):
    """Do one action. Returns (ok, message to show or say)."""

    try:
        if action == "open_website":
            address = web_address(value)

            if address is None:
                return False, "Write a website address, like youtube.com"

            if not webbrowser.open(address):
                return False, "No web browser could be opened"

            return True, f"Opened {address}"

        if action != "open_app" and action != "lock" and action not in KEYS:
            return False, f"Unknown action: {action}"

        if sys.platform != "win32":
            return False, "This works on Windows only"

        if action == "open_app":
            if value not in APPS:
                return False, f"Unknown program: {value}"

            label, program = APPS[value]
            subprocess.Popen([program])
            return True, f"Opened {label}"

        if action == "lock":
            if not ctypes.windll.user32.LockWorkStation():
                return False, "Could not lock the computer"

            return True, "Computer locked"

        code, times, message = KEYS[action]

        for _ in range(times):
            ctypes.windll.user32.keybd_event(code, 0, 0, 0)
            ctypes.windll.user32.keybd_event(code, 0, KEY_UP, 0)

        return True, message

    except (OSError, webbrowser.Error) as error:
        return False, f"Could not do this: {error}"
