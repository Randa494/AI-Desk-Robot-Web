
from communication.websocket_client import WebSocketClient

client = WebSocketClient("ws://localhost:8765")

test_event = {
    "event": "FOCUS_STATUS_CHANGED",
    "source": "computer_vision",
    "data": {
        "status": "DISTRACTED"
    }
}

if client.connect():

    print("\nSimulating connection failure...")

    # Close the underlying socket without updating
    # the client's connection state.
    client.connection.close()

    print("Connection interrupted!")

    # This should detect the failure,
    # reconnect, and retry sending.
    client.send_event(test_event)

    client.disconnect()
