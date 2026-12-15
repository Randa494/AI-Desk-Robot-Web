"""A pretend robot on this laptop, to try the Robot Control page.

1. Run:  .\\.venv\\Scripts\\python.exe -m tests.fake_robot
2. In connections.py write ROBOT_URL = "127.0.0.1", then start the application.
3. Press any button in Robot Control.
4. Afterwards put "ws://deskrobot.local:81" back, so the real robot is found.

Stop it with Ctrl+C.
"""

import json

from websockets.sync.server import serve


PORT = 81
mode = "Study"


def handle(connection):
    global mode

    message = json.loads(connection.recv())     # 1. receive the command
    print("Received:", message, flush=True)     # 2. show it

    if message.get("command") == "mode":
        mode = message["value"]

    # 3. reply; the battery number is made up
    connection.send(json.dumps({"ok": True, "battery": 80, "mode": mode}))


with serve(handle, "127.0.0.1", PORT) as server:
    print(f"Fake robot is waiting on port {PORT}", flush=True)

    try:
        server.serve_forever()                  # 4. wait for commands
    except KeyboardInterrupt:
        print("Stopped")
