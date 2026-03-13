# Nora — Voice for Claude Code

A free, local TTS system that gives Claude Code a voice. Every response is automatically spoken aloud using Kokoro TTS with the **af_bella** voice, named **Nora**.

## How It Works

```
Claude responds → Stop hook fires → text cleaned → sent to daemon → Kokoro synthesizes → ffplay speaks
User sends message → UserPromptSubmit hook fires → daemon kills playback instantly
```

### Architecture

A persistent background daemon (`server.py`) keeps the Kokoro-82M model loaded in memory, eliminating the 2-5 second model load on every response. The hook scripts are lightweight TCP clients that fire and forget.

```
voice-test/
├── tts/
│   ├── tts.py              # Stop hook — cleans text, sends SPEAK to daemon
│   ├── stop_audio.py       # UserPromptSubmit hook — sends STOP to daemon
│   ├── server.py           # Persistent daemon on localhost:19854
│   ├── audio.py            # Kokoro synthesis + ffplay playback
│   ├── text_cleaner.py     # Strips markdown, code, paths → prose only
│   ├── requirements.txt    # kokoro-onnx, soundfile, huggingface_hub
│   └── tmp/                # Temporary WAV files (gitignored)
└── tests/
    ├── test_text_cleaner.py # 19 tests for cleaning rules
    ├── test_audio.py        # 4 tests for synthesis/playback
    └── test_tts.py          # 3 integration tests
```

## Setup

### Prerequisites

- Python 3.10+
- ffmpeg (for `ffplay`) or PowerShell (Windows fallback)

### Install

```bash
pip install kokoro-onnx soundfile huggingface_hub
```

The Kokoro model files (~82MB) are downloaded automatically from HuggingFace on first run and cached at `~/.cache/huggingface/`.

### Configure Hooks

**Global** (all projects) — add to `~/.claude/settings.json`:

```json
{
  "hooks": {
    "Stop": [
      {
        "hooks": [
          {
            "type": "command",
            "command": "python \"<path-to-voice-test>/tts/tts.py\"",
            "async": true
          }
        ]
      }
    ],
    "UserPromptSubmit": [
      {
        "hooks": [
          {
            "type": "command",
            "command": "python \"<path-to-voice-test>/tts/stop_audio.py\""
          }
        ]
      }
    ]
  }
}
```

**Project-scoped** — add to `.claude/settings.json` in any project (use `$CLAUDE_PROJECT_DIR` instead of absolute paths).

## Components

### Daemon (`server.py`)

TCP server on `127.0.0.1:19854`. Keeps Kokoro loaded in memory for fast synthesis.

| Command | Response | Effect |
|---------|----------|--------|
| `PING` | `PONG` | Health check |
| `SPEAK <text>` | `OK` | Synthesize and play in background |
| `STOP` | `OK` | Kill current playback immediately |

The daemon auto-starts when the first response triggers `tts.py`. To start manually:

```bash
python tts/server.py
```

### Text Cleaner (`text_cleaner.py`)

Strips everything that shouldn't be spoken:

- Fenced and inline code blocks
- File paths (Windows and Unix)
- Markdown formatting (headers, bold, italic, links, bullets, tables, horizontal rules)
- HTML tags
- Unicode punctuation → ASCII (em dashes → commas, smart quotes → straight quotes)
- Paragraph breaks → `...` (natural pause)

### Audio (`audio.py`)

- **Voice:** `af_bella` (Kokoro American female — natural, calm)
- **Format:** WAV via `soundfile`
- **Playback:** `ffplay` (primary), PowerShell MediaPlayer (fallback)
- **Process management:** `taskkill /F /T` on Windows for reliable cleanup

## Available Voices

Kokoro-82M includes 54 voices. Female voices:

| Prefix | Language | Voices |
|--------|----------|--------|
| `af_` | American English | alloy, aoede, bella, heart, jessica, kore, nicole, nova, river, sarah, sky |
| `bf_` | British English | alice, emma, isabella, lily |
| `ef_` | Spanish | dora |
| `ff_` | French | siwis |
| `hf_` | Hindi | alpha, beta |
| `if_` | Italian | sara |
| `jf_` | Japanese | alpha, gongitsune, nezumi, tebukuro |
| `pf_` | Portuguese | dora |
| `zf_` | Chinese | xiaobei, xiaoni, xiaoxiao, xiaoyi |

To change the voice, edit `VOICE` in `tts/audio.py` and restart the daemon.

## Error Handling

- All errors are silently caught — the hook never blocks Claude Code
- Always exits with code 0
- If the daemon isn't running, it auto-starts
- If ffplay isn't found, falls back to PowerShell
- Stale PID files are cleaned up gracefully

## Running Tests

```bash
pip install pytest
python -m pytest tests/ -v
```

All 26 tests pass. The `test_synthesize_creates_wav` and `test_tts_with_text_response` tests require the Kokoro model (downloaded on first run).
