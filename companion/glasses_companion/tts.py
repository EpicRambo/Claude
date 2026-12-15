"""Optional text to speech using the Piper command-line tool."""
from __future__ import annotations

import platform
import shutil
import subprocess
import tempfile
from pathlib import Path

from .config import TtsConfig


def default_player() -> list[str] | None:
    # GUESS: these are the players most laptops already have.
    candidates = {
        "Darwin": [["afplay"]],
        "Linux": [["aplay", "-q"], ["paplay"], ["ffplay", "-nodisp", "-autoexit", "-loglevel", "quiet"]],
        "Windows": [["powershell", "-c", "(New-Object Media.SoundPlayer $args[0]).PlaySync()"]],
    }.get(platform.system(), [])
    for cmd in candidates:
        if shutil.which(cmd[0]):
            return cmd
    return None


class Speaker:
    def __init__(self, cfg: TtsConfig):
        self.cfg = cfg
        self.player = cfg.player.split() if cfg.player else default_player()
        # binary may be a full command, e.g. "python3 -m piper_tts"
        self.command = cfg.binary.split() or ["piper"]
        self.problem = self._check()

    def _check(self) -> str | None:
        if not self.cfg.enabled:
            return "disabled"
        if shutil.which(self.command[0]) is None:
            return f"Piper command `{self.cfg.binary}` not found"
        if not Path(self.cfg.voice).exists():
            return f"Piper voice not found at {self.cfg.voice}"
        if not self.player:
            return "no audio player found (set tts.player)"
        return None

    @property
    def ready(self) -> bool:
        return self.problem is None

    def say(self, text: str) -> None:
        if not self.ready or not text.strip():
            return
        out = Path(tempfile.mkstemp(suffix=".wav", prefix="glasses-tts-")[1])
        try:
            # Current Piper (OHF-Voice/piper1-gpl) CLI: -m voice -f out.wav -- 'text'
            subprocess.run(
                [*self.command, "-m", self.cfg.voice, "-f", str(out), "--", text],
                text=True, capture_output=True, check=True,
            )
            subprocess.run([*self.player, str(out)], check=False)
        except subprocess.CalledProcessError as e:
            print(f"[tts] Piper failed: {e.stderr.strip()[-300:]}")
        finally:
            out.unlink(missing_ok=True)
