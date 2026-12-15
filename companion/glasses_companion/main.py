"""Run the voice loop: listen -> transcribe -> ask local model -> show (-> speak)."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .config import load_config
from .display import Hud
from .llm import EchoChat, LlmError, OllamaChat
from .stt import SttError, transcribe
from .tts import Speaker


def parse_args(argv=None):
    p = argparse.ArgumentParser(prog="glasses", description=__doc__)
    p.add_argument("--config", help="path to config.toml (default ./config.toml)")
    p.add_argument("--text", action="store_true",
                   help="type instead of speaking (no mic or whisper.cpp needed)")
    p.add_argument("--wav", type=Path, help="transcribe this WAV once instead of using the mic")
    p.add_argument("--echo", action="store_true",
                   help="use a fake model that echoes you (no Ollama needed)")
    p.add_argument("--tts", action="store_true", help="speak replies with Piper")
    p.add_argument("--model", help="Ollama model name, overrides config")
    return p.parse_args(argv)


def handle(utterance: str, chat, hud: Hud, speaker: Speaker) -> None:
    hud.show(utterance, status="you")
    try:
        reply = hud.stream(chat.ask(utterance), status="AI")
    except LlmError as e:
        hud.show(str(e), status="error")
        return
    speaker.say(reply)


def main(argv=None) -> int:
    args = parse_args(argv)
    cfg = load_config(args.config)
    if args.model:
        cfg.llm.model = args.model
    if args.tts:
        cfg.tts.enabled = True

    hud = Hud(cfg.display.width, cfg.display.lines, cfg.display.page_seconds)
    chat = EchoChat() if args.echo else OllamaChat(cfg.llm)
    speaker = Speaker(cfg.tts)
    if cfg.tts.enabled and not speaker.ready:
        print(f"[tts] off: {speaker.problem}")

    if args.wav:
        try:
            text = transcribe(cfg.stt, args.wav)
        except SttError as e:
            hud.show(str(e), status="error")
            return 1
        if text:
            handle(text, chat, hud, speaker)
        return 0

    mode = "type" if args.text else "speak"
    hud.status(f"Ready. Model: {'echo' if args.echo else cfg.llm.model}. Mode: {mode}.")
    print("Commands: /reset clears memory, /quit exits."
          + ("" if args.text else " Press Enter to start talking, Enter again to stop."))

    while True:
        try:
            if args.text:
                utterance = input("you> ").strip()
            else:
                cmd = input("[Enter to talk] ").strip()
                if cmd.startswith("/"):
                    utterance = cmd
                else:
                    from .audio import record_until_enter
                    print("listening… (Enter to stop)")
                    wav = record_until_enter(cfg.audio.sample_rate, cfg.audio.max_seconds)
                    hud.status("thinking…")
                    try:
                        utterance = transcribe(cfg.stt, wav)
                    finally:
                        wav.unlink(missing_ok=True)
        except (EOFError, KeyboardInterrupt):
            print()
            return 0
        except (SttError, RuntimeError) as e:
            hud.show(str(e), status="error")
            continue

        if not utterance:
            hud.status("Didn't catch that.")
            continue
        if utterance in {"/quit", "/exit"}:
            return 0
        if utterance == "/reset":
            chat.reset()
            hud.status("Memory cleared.")
            continue
        handle(utterance, chat, hud, speaker)


if __name__ == "__main__":
    sys.exit(main())
