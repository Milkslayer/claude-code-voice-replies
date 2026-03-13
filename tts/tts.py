"""Claude Code Stop hook — sends cleaned text to the TTS daemon."""
import sys
import json
import os
import socket
import subprocess

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from tts.text_cleaner import clean_text

HOST = "127.0.0.1"
PORT = 19854


def _send(command: str) -> str | None:
    """Send a command to the TTS daemon. Returns response or None."""
    try:
        with socket.create_connection((HOST, PORT), timeout=2) as s:
            s.sendall((command + "\n").encode())
            return s.recv(1024).decode().strip()
    except (ConnectionRefusedError, TimeoutError, OSError):
        return None


def _ensure_server() -> None:
    """Start the TTS daemon if it isn't running."""
    if _send("PING") == "PONG":
        return
    # Launch server in background
    server_script = os.path.join(os.path.dirname(os.path.abspath(__file__)), "server.py")
    subprocess.Popen(
        [sys.executable, server_script],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        creationflags=subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0,
    )
    # Wait for it to be ready
    import time
    for _ in range(20):
        time.sleep(0.5)
        if _send("PING") == "PONG":
            return


def main() -> None:
    try:
        payload = json.loads(sys.stdin.read())
        message = payload.get("last_assistant_message", "")

        if not message:
            return

        cleaned = clean_text(message)
        if not cleaned:
            return

        _ensure_server()
        _send(f"SPEAK {cleaned}")

    except Exception:
        pass


if __name__ == "__main__":
    main()
