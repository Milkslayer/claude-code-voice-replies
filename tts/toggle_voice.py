"""Toggle Nora's voice on/off. Usage: python toggle_voice.py [on|off]"""
import socket
import sys


def send(cmd: str) -> str:
    with socket.create_connection(("127.0.0.1", 19854), timeout=2) as s:
        s.sendall((cmd + "\n").encode())
        return s.recv(64).decode().strip()


try:
    if len(sys.argv) > 1:
        arg = sys.argv[1].lower()
        if arg == "on":
            send("UNMUTE")
            print("Voice enabled.")
        elif arg == "off":
            send("MUTE")
            print("Voice disabled.")
        else:
            print(f"Usage: {sys.argv[0]} [on|off]")
    else:
        # Toggle based on current state
        status = send("STATUS")
        if status == "MUTED":
            send("UNMUTE")
            print("Voice enabled.")
        else:
            send("MUTE")
            print("Voice disabled.")
except Exception as e:
    print(f"Could not reach Nora daemon: {e}")
