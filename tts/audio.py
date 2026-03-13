"""Audio synthesis and playback via Kokoro TTS (ONNX)."""

from __future__ import annotations

import os
import shutil
import signal
import subprocess
import sys
import uuid

import kokoro_onnx
import soundfile as sf
from huggingface_hub import hf_hub_download

# ── Constants ────────────────────────────────────────────────────────
VOICE = "af_bella"
LANG = "en-us"
SPEED = 1.0
PID_FILENAME = "player.pid"

# Lazy-loaded singleton
_kokoro: kokoro_onnx.Kokoro | None = None


def _get_kokoro() -> kokoro_onnx.Kokoro:
    """Return a cached Kokoro instance, downloading model files if needed."""
    global _kokoro
    if _kokoro is None:
        model_path = hf_hub_download(repo_id="fastrtc/kokoro-onnx", filename="kokoro-v1.0.onnx")
        voices_path = hf_hub_download(repo_id="fastrtc/kokoro-onnx", filename="voices-v1.0.bin")
        _kokoro = kokoro_onnx.Kokoro(model_path, voices_path)
    return _kokoro


# ── Synthesis ────────────────────────────────────────────────────────
def synthesize(text: str, tmp_dir: str) -> str:
    """Synthesize *text* to a WAV file inside *tmp_dir* and return the path."""
    os.makedirs(tmp_dir, exist_ok=True)
    filename = f"{uuid.uuid4().hex}.wav"
    filepath = os.path.join(tmp_dir, filename)

    kokoro = _get_kokoro()
    samples, sample_rate = kokoro.create(text, voice=VOICE, speed=SPEED, lang=LANG)
    sf.write(filepath, samples, sample_rate)

    return filepath


# ── Player management ────────────────────────────────────────────────
def kill_previous_player(tmp_dir: str) -> None:
    """Send SIGTERM to the player whose PID is stored on disk, then clean up."""
    pid_path = os.path.join(tmp_dir, PID_FILENAME)
    try:
        with open(pid_path) as fh:
            pid = int(fh.read().strip())
        os.kill(pid, signal.SIGTERM)
    except Exception:
        pass
    try:
        os.remove(pid_path)
    except Exception:
        pass


def play_audio(wav_path: str, tmp_dir: str) -> subprocess.Popen | None:
    """Start playback and return the *Popen* handle (or *None* on failure)."""
    kill_previous_player(tmp_dir)

    if shutil.which("ffplay"):
        cmd = ["ffplay", "-nodisp", "-autoexit", "-loglevel", "quiet", wav_path]
    else:
        # Fallback: PowerShell with PresentationCore MediaPlayer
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
        if shutil.which("powershell"):
            cmd = ["powershell", "-NoProfile", "-Command", ps_script]
        else:
            print("Warning: no audio player found (need ffplay or powershell).", file=sys.stderr)
            return None

    proc = subprocess.Popen(
        cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
    )

    pid_path = os.path.join(tmp_dir, PID_FILENAME)
    with open(pid_path, "w") as fh:
        fh.write(str(proc.pid))

    return proc


# ── Cleanup ──────────────────────────────────────────────────────────
def wait_and_cleanup(proc: subprocess.Popen, wav_path: str, tmp_dir: str) -> None:
    """Block until *proc* exits, then delete the WAV and PID file."""
    proc.wait()
    try:
        os.remove(wav_path)
    except Exception:
        pass
    try:
        os.remove(os.path.join(tmp_dir, PID_FILENAME))
    except Exception:
        pass
