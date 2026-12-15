
from communication.event_manager import EventManager


event_manager = EventManager()

test_results = [
    {"status": "CALIBRATING"},
    {"status": "FOCUSED"},
    {"status": "FOCUSED"},
    {"status": "CHECKING"},
    {"status": "DISTRACTED"},
    {"status": "DISTRACTED"},
    {"status": "AWAY"},
    {"status": "FOCUSED"}
]

print("Testing Communication Events...\n")

for result in test_results:

    event = event_manager.process_result(result)

    if event is not None:
        print("New Event:")
        print(event)
        print("-" * 40)

    else:
        print(
            f"No event generated for: {result['status']}"
        )
