
import uuid
from datetime import datetime, timezone


class EventManager:

    def __init__(self):

        self.last_status = None

        self.valid_statuses = [
            "FOCUSED",
            "DISTRACTED",
            "AWAY"
        ]

    def process_result(self, result):

        status = result.get("status")

        # Ignore temporary states
        if status not in self.valid_statuses:
            return None

        # Ignore repeated status
        if status == self.last_status:
            return None

        self.last_status = status

        # Create event message
        event_message = {
            "event_id": str(uuid.uuid4()),

            "event": "FOCUS_STATUS_CHANGED",

            "source": "computer_vision",

            "timestamp": datetime.now(
                timezone.utc
            ).isoformat(timespec="seconds"),

            "data": {
                "status": status
            }
        }

        return event_message
