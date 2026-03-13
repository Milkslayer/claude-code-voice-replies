"""Kill any playing TTS audio — used by the UserPromptSubmit hook."""
import socket

try:
    with socket.create_connection(("127.0.0.1", 19854), timeout=1) as s:
        s.sendall(b"STOP\n")
        s.recv(64)
except Exception:
    pass
