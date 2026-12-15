"""Commands from the AI backend (voice). No Qt here.

Team 3 sends {"event": "COMMAND", "data": {"action": ..., ...}}; see
communication/communication_contract.md. Only the actions below exist.
"""

from datetime import date, datetime

from application.data_store import TIME_FORMAT, parse_time
from pc_control.actions import KEYS, run


PC_ACTIONS = ("open_website", "open_app", "lock", *KEYS)


def execute(data, store, robot, home):
    """Do one command. Returns (ok, message to show or say).

    robot(command, value) and home(device, on) both return (ok, message).
    """

    action = data.get("action")

    def text(name):
        value = data.get(name)
        return value.strip() if isinstance(value, str) else ""

    if action in PC_ACTIONS:
        return run(action, text("value"))

    if action == "robot":
        if not text("command"):
            return False, "Which robot command?"

        return robot(text("command"), text("value"))

    if action == "home":
        if not isinstance(data.get("on"), bool):
            return False, "Should it be on or off?"

        return home(text("device"), data["on"])

    if action == "add_task":
        title = text("title")

        if not title:
            return False, "What is the task?"

        day = text("day") or date.today().isoformat()

        try:
            day = date.fromisoformat(day)
        except ValueError:
            return False, "The day must look like 2026-12-31"

        if day < date.today():
            return False, "This day has passed"

        store.add_task(title, day.isoformat())
        return True, f"Task added: {title}"

    if action == "add_reminder":
        title = text("title")

        if not title:
            return False, "What should I remind you about?"

        try:
            when = parse_time(text("when"))
        except ValueError:
            return False, "The time must look like 2026-12-31T18:00"

        if when <= datetime.now():
            return False, "This time has passed"

        store.add_reminder(title, when.strftime(TIME_FORMAT))
        return True, f"I will remind you: {title}"

    if action == "list_tasks":
        names = [
            task["title"] for task in store.tasks_for_today()
            if task["done_on"] is None
        ]

        if not names:
            return True, "No tasks left today"

        return True, "Tasks left today: " + ", ".join(names)

    return False, f"Unknown command: {action}"
