"""Persistent TTS daemon — keeps Kokoro model loaded in memory.

Protocol (newline-delimited commands over TCP on localhost:19854):
  SPEAK <text>   — synthesize and stream-play text sentence by sentence
  STOP           — kill current playback
  MUTE           — disable voice replies
  UNMUTE         — enable voice replies
  STATUS         — returns MUTED or UNMUTED
  PING           — respond with PONG
"""

from __future__ import annotations

import os
import queue
import re
import subprocess
import sys
import uuid

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import shutil
import socket
import soundfile as sf
import threading

from tts.audio import _get_kokoro, VOICE, SPEED, LANG

HOST = "127.0.0.1"
PORT = 19854
TMP_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tmp")

# Sentence splitter — split on .!? followed by space or end
_SENTENCE_RE = re.compile(r'(?<=[.!?])\s+')

# Current player process — accessed under _lock
_lock = threading.Lock()
_current_proc: subprocess.Popen | None = None
_muted: bool = False
_cancel_event: threading.Event = threading.Event()


def _kill_current() -> None:
    """Kill the current player process if one is running."""
    global _current_proc
    _cancel_event.set()
    with _lock:
        if _current_proc and _current_proc.poll() is None:
            try:
                if sys.platform == "win32":
                    subprocess.run(
                        ["taskkill", "/F", "/T", "/PID", str(_current_proc.pid)],
                        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                    )
                else:
                    _current_proc.terminate()
                _current_proc.wait(timeout=2)
            except Exception:
                try:
                    _current_proc.kill()
                except Exception:
                    pass
            _current_proc = None


def _split_sentences(text: str) -> list[str]:
    """Split text into sentences for streaming."""
    parts = _SENTENCE_RE.split(text)
    return [s.strip() for s in parts if s.strip()]


def _play_wav(wav_path: str) -> subprocess.Popen | None:
    """Start ffplay on a WAV file."""
    if shutil.which("ffplay"):
        cmd = ["ffplay", "-nodisp", "-autoexit", "-loglevel", "quiet", wav_path]
    elif shutil.which("powershell"):
        ps_script = (
            "Add-Type -AssemblyName PresentationCore;"
            "$p = New-Object System.Windows.Media.MediaPlayer;"
            f"$p.Open([uri]'{wav_path}');"
            "$p.Play();"
            "Start-Sleep -Milliseconds 500;"
            "while($p.Position -lt $p.NaturalDuration.TimeSpan)"
            "{Start-Sleep -Milliseconds 200};"
            "$p.Close()"
        )
        cmd = ["powershell", "-NoProfile", "-Command", ps_script]
    else:
        return None
    return subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def _player_thread(wav_queue: queue.Queue, cancel: threading.Event) -> None:
    """Play WAV files from queue sequentially, cleaning up all files."""
    global _current_proc
    while True:
        item = wav_queue.get()
        if item is None:
            break
        wav_path = item
        try:
            if cancel.is_set():
                continue  # skip to finally for cleanup
            proc = _play_wav(wav_path)
            if proc:
                with _lock:
                    _current_proc = proc
                proc.wait()
                with _lock:
                    if _current_proc is proc:
                        _current_proc = None
        finally:
            try:
                os.remove(wav_path)
            except Exception:
                pass
    # Drain remaining items and clean up files
    while not wav_queue.empty():
        try:
            item = wav_queue.get_nowait()
            if item:
                try:
                    os.remove(item)
                except Exception:
                    pass
        except queue.Empty:
            break


def _handle_speak(text: str) -> None:
    """Split text into sentences, synthesize and play with overlap."""
    global _cancel_event
    wav_queue: queue.Queue = queue.Queue()
    player: threading.Thread | None = None

    try:
        _kill_current()
        cancel = threading.Event()
        _cancel_event = cancel

        kokoro = _get_kokoro()
        sentences = _split_sentences(text)
        if not sentences:
            return

        os.makedirs(TMP_DIR, exist_ok=True)

        # Start player thread (not daemon — we always join it)
        player = threading.Thread(
            target=_player_thread, args=(wav_queue, cancel)
        )
        player.start()

        # Synthesize sentences and feed to player
        for sentence in sentences:
            if cancel.is_set():
                break
            wav_path = None
            try:
                samples, sample_rate = kokoro.create(
                    sentence, voice=VOICE, speed=SPEED, lang=LANG
                )
                if cancel.is_set():
                    break
                wav_path = os.path.join(TMP_DIR, f"{uuid.uuid4().hex}.wav")
                sf.write(wav_path, samples, sample_rate)
                wav_queue.put(wav_path)
            except Exception:
                # Clean up WAV if it was written but not enqueued
                if wav_path:
                    try:
                        os.remove(wav_path)
                    except Exception:
                        pass

    except Exception:
        pass
    finally:
        wav_queue.put(None)  # Always signal end
        if player:
            player.join(timeout=10)


def _handle_client(conn: socket.socket) -> None:
    """Read one command from a client connection."""
    try:
        data = conn.recv(65536).decode("utf-8", errors="replace").strip()
        if not data:
            return

        if data == "STOP":
            _kill_current()
            conn.sendall(b"OK\n")
        elif data == "MUTE":
            global _muted
            _muted = True
            _kill_current()
            conn.sendall(b"OK\n")
        elif data == "UNMUTE":
            _muted = False
            conn.sendall(b"OK\n")
        elif data == "STATUS":
            conn.sendall(b"MUTED\n" if _muted else b"UNMUTED\n")
        elif data == "PING":
            conn.sendall(b"PONG\n")
        elif data.startswith("SPEAK "):
            if _muted:
                conn.sendall(b"OK\n")
            else:
                text = data[6:]
                conn.sendall(b"OK\n")
                threading.Thread(target=_handle_speak, args=(text,), daemon=True).start()
        else:
            conn.sendall(b"ERR unknown command\n")
    except Exception:
        pass
    finally:
        conn.close()


def main() -> None:
    print("Loading Kokoro model...", flush=True)
    _get_kokoro()
    print("Model loaded. Listening on {}:{}".format(HOST, PORT), flush=True)

    pid_path = os.path.join(TMP_DIR, "server.pid")
    os.makedirs(TMP_DIR, exist_ok=True)
    with open(pid_path, "w") as f:
        f.write(str(os.getpid()))

    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind((HOST, PORT))
    srv.listen(5)

    try:
        while True:
            conn, _ = srv.accept()
            threading.Thread(target=_handle_client, args=(conn,), daemon=True).start()
    except KeyboardInterrupt:
        pass
    finally:
        srv.close()
        try:
            os.remove(pid_path)
        except Exception:
            pass


if __name__ == "__main__":
    main()
