"""Tests for tts.audio module."""

from __future__ import annotations

import os
import shutil
import tempfile
from unittest.mock import MagicMock, patch

from tts.audio import PID_FILENAME, kill_previous_player, play_audio, synthesize

TMP_DIR = os.path.join(os.path.dirname(__file__), "..", "tts", "tmp")


# ── Integration (requires Kokoro model) ──────────────────────────────
def test_synthesize_creates_wav():
    wav = synthesize("Hello world.", TMP_DIR)
    try:
        assert wav.endswith(".wav")
        assert os.path.isfile(wav)
        assert os.path.getsize(wav) > 0
    finally:
        if os.path.exists(wav):
            os.remove(wav)


# ── Unit tests ───────────────────────────────────────────────────────
def test_kill_previous_player_no_pid_file():
    """Calling kill_previous_player when no PID file exists should not raise."""
    tmp = tempfile.mkdtemp()
    try:
        kill_previous_player(tmp)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def test_kill_previous_player_stale_pid():
    """A stale PID (999999) should be handled gracefully; PID file removed."""
    tmp = tempfile.mkdtemp()
    try:
        pid_file = os.path.join(tmp, PID_FILENAME)
        with open(pid_file, "w") as f:
            f.write("999999")
        kill_previous_player(tmp)
        assert not os.path.exists(pid_file)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def test_play_audio_creates_pid_file():
    """play_audio should write the spawned process PID to player.pid."""
    tmp = tempfile.mkdtemp()
    try:
        mock_proc = MagicMock()
        mock_proc.pid = 12345

        fake_wav = os.path.join(tmp, "test.wav")

        with patch("tts.audio.kill_previous_player"), \
             patch("shutil.which", return_value="ffplay"), \
             patch("subprocess.Popen", return_value=mock_proc):
            result = play_audio(fake_wav, tmp)

        assert result is mock_proc
        pid_path = os.path.join(tmp, PID_FILENAME)
        assert os.path.exists(pid_path)
        with open(pid_path) as f:
            assert f.read() == "12345"
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
