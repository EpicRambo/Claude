"""Speech to text by calling the whisper.cpp command-line tool."""
from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

from .config import SttConfig


class SttError(RuntimeError):
    pass


def build_command(cfg: SttConfig, wav: Path) -> list[str]:
    # -nt: no timestamps, -np: no progress/log prints, so stdout is just text.
    return [cfg.binary, "-m", cfg.model, "-f", str(wav), "-l", cfg.language, "-nt", "-np"]


def clean_transcript(text: str) -> str:
    lines = [ln.strip() for ln in text.splitlines()]
    joined = " ".join(ln for ln in lines if ln)
    # whisper marks silence/noise like [BLANK_AUDIO] or (music); drop those.
    if joined.startswith(("[", "(")) and joined.endswith(("]", ")")):
        return ""
    return joined


def transcribe(cfg: SttConfig, wav: Path) -> str:
    if shutil.which(cfg.binary) is None and not Path(cfg.binary).exists():
        raise SttError(f"whisper.cpp binary `{cfg.binary}` not found. See README setup.")
    if not Path(cfg.model).exists():
        raise SttError(f"Whisper model not found at {cfg.model}. See README setup.")
    proc = subprocess.run(build_command(cfg, wav), capture_output=True, text=True)
    if proc.returncode != 0:
        raise SttError(f"whisper.cpp failed: {proc.stderr.strip()[-400:]}")
    return clean_transcript(proc.stdout)
