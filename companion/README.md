# Glasses companion (laptop prototype)

This runs the whole glasses voice loop on a laptop before any hardware exists:

```
mic ──► whisper.cpp (speech to text) ──► Ollama (local model) ──► HUD box in the terminal
                                                         └──────► Piper (spoken reply, optional)
```

Everything stays on your machine. The terminal box stands in for the lens
display, sized to what a small monocular HUD can probably show (30 chars x 6 lines
by default). Long answers page through automatically.

## Quick start (no models needed)

```sh
cd companion
python3 -m glasses_companion --text --echo
```

`--text` lets you type instead of talk, and `--echo` uses a fake model that repeats
you back. This checks the display and loop work.

## Full setup

Needs Python 3.11+.

1. **Install the app** (with microphone support):
   ```sh
   cd companion
   python3 -m venv .venv && source .venv/bin/activate
   pip install -e ".[mic,dev]"
   cp config.example.toml config.toml
   ```

2. **Ollama** (the local AI). Install from <https://ollama.com>, then:
   ```sh
   ollama pull llama3.2:3b
   ```
   Try it with typing first: `glasses --text`.

3. **whisper.cpp** (speech to text). Build it and grab a model:
   ```sh
   git clone https://github.com/ggml-org/whisper.cpp
   cd whisper.cpp
   cmake -B build && cmake --build build -j --config Release
   sh ./models/download-ggml-model.sh base.en
   ```
   Then set `stt.binary` in `config.toml` to `.../whisper.cpp/build/bin/whisper-cli`
   and `stt.model` to `.../whisper.cpp/models/ggml-base.en.bin`.
   On macOS `brew install whisper-cpp` also works.

4. **Talk to it:** run `glasses`. Press Enter, speak, press Enter again.

5. **Piper voice (optional):**
   ```sh
   pip install piper-tts
   python3 -m piper_tts.download_voices en_US-lessac-medium --data-dir models
   glasses --tts
   ```

## Options

| Flag | What it does |
| --- | --- |
| `--text` | Type instead of speaking |
| `--echo` | Fake model, no Ollama needed |
| `--wav file.wav` | Transcribe one recording and answer it |
| `--tts` | Speak replies with Piper |
| `--model NAME` | Pick an Ollama model |
| `--config PATH` | Use a different config file |

In the loop, `/reset` clears the conversation and `/quit` exits.

## Guesses to revisit

These are placeholders until we know more about the hardware:

- **Display size** of 30 x 6 characters. Change once we pick a display.
- **Model** `llama3.2:3b`, picked to be quick on a laptop. Bigger models answer
  better but slower.
- **Push-to-talk with Enter.** The glasses will likely need a button or a
  wake word instead.
- **Short-answer system prompt** in `config.example.toml`, tuned for a tiny screen.
- **Audio players** for Piper output: `afplay` (macOS), `aplay`/`paplay`/`ffplay` (Linux).
- **Piper is called once per reply**, which is slow since it loads the voice each
  time. Piper's HTTP server would be faster later.

## Tests

```sh
pytest
```

The tests use a fake Ollama server, so they need nothing else installed.
