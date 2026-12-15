
import asyncio
import json
import uuid
from datetime import datetime, timezone
from websockets.asyncio.server import serve


async def handle_client(websocket):

    print("\nClient connected!")

    try:
        async for message in websocket:

            print("\nReceived Event:")
            print(message)
            print("-" * 50)

            # Fake AI reply, to test the backend -> laptop direction
            status = json.loads(message).get("data", {}).get("status")

            if status == "DISTRACTED":
                await websocket.send(json.dumps({
                    "event_id": str(uuid.uuid4()),
                    "event": "ROBOT_RESPONSE",
                    "source": "ai_backend",
                    "timestamp": datetime.now(timezone.utc).isoformat(
                        timespec="seconds"
                    ),
                    "data": {
                        "action": "SPEAK",
                        "message": "Let's get back to work!"
                    }
                }))

    except Exception as error:
        print("Connection error:", error)

    finally:
        print("Client disconnected.")


async def main():

    async with serve(
        handle_client,
        "localhost",
        8765,
        ping_interval=None,
        ping_timeout=None
    ):

        print("WebSocket Server is running!")
        print("Waiting for events...\n")

        await asyncio.Future()


if __name__ == "__main__":
    asyncio.run(main())
