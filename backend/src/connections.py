"""Every address needed to connect to the other parts, in one place.

Change a value, save, then close the application and run it again.
"""

# Robot (Team 1). The name works on any network if the robot announces it
# (mDNS). An IP also works, for example "192.168.1.50".
ROBOT_URL = "ws://deskrobot.local:81"

# Video stream of the robot camera (Team 1). Empty: use the laptop camera.
# Example: "http://192.168.1.50/stream"
CAMERA_URL = ""

# Smart home controller. Empty: not connected yet.
# Example: "ws://deskhome.local:81"
HOME_URL = ""

# AI backend (Team 3). localhost is only the test server on this laptop.
SERVER_URL = "ws://localhost:8765"

# Change to True to let the AI backend run voice commands on this laptop
ALLOW_VOICE_COMMANDS = False
