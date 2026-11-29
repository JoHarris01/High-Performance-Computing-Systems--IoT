import json
import socket
import selectors

def parse_live_message(message):
    #decode an incoming JSON sensor message
    try:
        reading = json.loads(message)
    except (json.JSONDecodeError, UnicodeDecodeError, TypeError) as error:
        raise ValueError(
            "Invalid JSON sensor message"
        ) from error

    #each message must represent one sensor reading
    if not isinstance(reading, dict):
        raise ValueError(
            "Sensor message must be a JSON object"
        )

    return reading

class LiveReceiver:
    MAX_MESSAGE_SIZE = 4096

    def __init__(self, host="127.0.0.1", port=5000):
        self.host = host
        self.port = port
        self._selector = selectors.DefaultSelector()
        self._server = None
        self._buffers = {}

    def start(self):
        self._server = socket.socket(
            socket.AF_INET, socket.SOCK_STREAM
        )

        try:
            self._server.setsockopt(
                socket.SOL_SOCKET,
                socket.SO_REUSEADDR,
                1
            )

            self._server.bind((self.host, self.port))
            self._server.listen()
            self._server.setblocking(False)

            self.port = self._server.getsockname()[1]

            self._selector.register(
                self._server, selectors.EVENT_READ
            )
        except Exception:
            self.close()
            raise

        print(
            f"Live receiver listening on "
            f"{self.host}:{self.port}"
        )

    def _accept_client(self):
        client, address = self._server.accept()
        client.setblocking(False)

        self._buffers[client] = b""

        self._selector.register(
            client, selectors.EVENT_READ
        )

        print("Sensor connection:", address)

    def _disconnect_client(self, client):
        self._selector.unregister(client)
        self._buffers.pop(client, None)
        client.close()

        print("Sensor connection closed.")

    def poll(self, timeout=0.5):
        messages = []

        for key, _ in self._selector.select(timeout):
            if key.fileobj is self._server:
                try:
                    self._accept_client()
                except BlockingIOError:
                    pass
                continue

            client = key.fileobj

            try:
                data = client.recv(4096)
            except BlockingIOError:
                continue
            except OSError:
                self._disconnect_client(client)
                continue

            if not data:
                self._disconnect_client(client)
                continue

            buffer = self._buffers[client] + data

            #extract complete newline-delimited messages
            while b"\n" in buffer:
                message, buffer = buffer.split(b"\n", 1)

                if len(message) > self.MAX_MESSAGE_SIZE:
                    print("DATA ERROR: Message too large.")
                    continue

                if message.strip():
                    messages.append(message)

            #prevent unbounded incomplete messages
            if len(buffer) > self.MAX_MESSAGE_SIZE:
                print("DATA ERROR: Message buffer too large.")
                self._disconnect_client(client)
                continue

            self._buffers[client] = buffer

        return messages

    def close(self):
        for client in list(self._buffers):
            self._disconnect_client(client)

        if self._server is not None:
            try:
                self._selector.unregister(self._server)
            except KeyError:
                pass

            self._server.close()
            self._server = None

        self._selector.close()

        print("Live receiver stopped.")