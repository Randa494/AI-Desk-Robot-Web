
import json
import websocket


class WebSocketClient:

    def __init__(self, server_url="ws://localhost:8765"):
        self.server_url = server_url
        self.connection = None
        self.is_connected = False
        self.timeout = 5
        # A missing server is reported once, not at every retry
        self.failure_reported = False

    def connect(self):
        """Connect to the WebSocket server."""

        if self.is_connected and self.connection is not None:
            return True

        try:
            self.connection = websocket.create_connection(
                self.server_url,
                timeout=self.timeout
            )

            self.is_connected = True
            self.failure_reported = False
            print("WebSocket connected successfully!")

            return True

        except Exception as error:
            self._close_connection()

            if not self.failure_reported:
                print("WebSocket connection failed:", error)
                self.failure_reported = True
            return False

    def _close_connection(self):
        """Safely close the current connection."""

        if self.connection is not None:
            try:
                self.connection.close()
            except Exception:
                pass

        self.connection = None
        self.is_connected = False

    def send_event(self, event):
        """Send an event, reconnecting if necessary."""

        message = json.dumps(event)

        # Connect if currently disconnected
        if not self.is_connected:
            if not self.connect():
                print("Event not sent: Server unavailable.")
                return False

        try:
            self.connection.send(message)

            print("Event sent successfully!")
            return True

        except Exception as error:
            print("Send failed:", error)

            # Close the broken connection
            self._close_connection()

            print("Attempting to reconnect...")

            # Try reconnecting once
            if not self.connect():
                print("Reconnection failed. Event not sent.")
                return False

            # Retry sending the event once
            try:
                self.connection.send(message)

                print("Event sent successfully after reconnection!")
                return True

            except Exception as retry_error:
                print("Retry failed:", retry_error)
                self._close_connection()
                return False

    def disconnect(self):
        """Close the WebSocket connection."""

        self._close_connection()
        print("WebSocket disconnected.")
