import json
import subprocess
import sys
import os

SCRIPT = os.path.join(os.path.dirname(__file__), "..", "tts", "tts.py")


def test_tts_with_text_response():
    """Integration test — feeds a mock Stop hook payload to tts.py."""
    payload = json.dumps({
        "session_id": "test",
        "cwd": os.getcwd(),
        "hook_event_name": "Stop",
        "stop_hook_active": False,
        "last_assistant_message": "Hello, this is a test."
    })
    result = subprocess.run(
        [sys.executable, SCRIPT],
        input=payload,
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert result.returncode == 0


def test_tts_with_code_only_response():
    """Response with only code should exit 0 and not crash."""
    payload = json.dumps({
        "session_id": "test",
        "cwd": os.getcwd(),
        "hook_event_name": "Stop",
        "stop_hook_active": False,
        "last_assistant_message": "```python\nprint('hi')\n```"
    })
    result = subprocess.run(
        [sys.executable, SCRIPT],
        input=payload,
        capture_output=True,
        text=True,
        timeout=10,
    )
    assert result.returncode == 0


def test_tts_with_invalid_json():
    """Invalid JSON should exit 0 silently."""
    result = subprocess.run(
        [sys.executable, SCRIPT],
        input="not json",
        capture_output=True,
        text=True,
        timeout=10,
    )
    assert result.returncode == 0
