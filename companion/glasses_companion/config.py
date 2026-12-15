"""Load settings from config.toml, then let environment variables override."""
from __future__ import annotations

import os
import tomllib
from dataclasses import dataclass, field, fields
from pathlib import Path

DEFAULT_SYSTEM_PROMPT = (
    "You are an assistant shown on a tiny heads-up display in smart glasses. "
    "Answer in one or two short sentences. No markdown, no lists, no emoji."
)


@dataclass
class DisplayConfig:
    width: int = 30
    lines: int = 6
    page_seconds: float = 3.0


@dataclass
class SttConfig:
    binary: str = "whisper-cli"
    model: str = "models/ggml-base.en.bin"
    language: str = "en"


@dataclass
class AudioConfig:
    sample_rate: int = 16000
    max_seconds: int = 15


@dataclass
class LlmConfig:
    host: str = "http://localhost:11434"
    model: str = "llama3.2:3b"
    system_prompt: str = DEFAULT_SYSTEM_PROMPT
    history_turns: int = 6


@dataclass
class TtsConfig:
    enabled: bool = False
    binary: str = "python3 -m piper_tts"
    voice: str = "models/en_US-lessac-medium.onnx"
    player: str = ""


@dataclass
class Config:
    display: DisplayConfig = field(default_factory=DisplayConfig)
    stt: SttConfig = field(default_factory=SttConfig)
    audio: AudioConfig = field(default_factory=AudioConfig)
    llm: LlmConfig = field(default_factory=LlmConfig)
    tts: TtsConfig = field(default_factory=TtsConfig)


ENV_OVERRIDES = {
    "GLASSES_DISPLAY_WIDTH": ("display", "width"),
    "GLASSES_DISPLAY_LINES": ("display", "lines"),
    "GLASSES_WHISPER_BIN": ("stt", "binary"),
    "GLASSES_WHISPER_MODEL": ("stt", "model"),
    "GLASSES_OLLAMA_HOST": ("llm", "host"),
    "GLASSES_OLLAMA_MODEL": ("llm", "model"),
    "GLASSES_TTS": ("tts", "enabled"),
    "GLASSES_PIPER_BIN": ("tts", "binary"),
    "GLASSES_PIPER_VOICE": ("tts", "voice"),
}


def _coerce(value, like):
    if isinstance(like, bool):
        if isinstance(value, str):
            return value.strip().lower() in {"1", "true", "yes", "on"}
        return bool(value)
    if isinstance(like, int):
        return int(value)
    if isinstance(like, float):
        return float(value)
    return str(value)


def _apply(section_obj, values: dict) -> None:
    known = {f.name for f in fields(section_obj)}
    for key, value in values.items():
        if key in known:
            setattr(section_obj, key, _coerce(value, getattr(section_obj, key)))


def load_config(path: str | Path | None = None, env: dict | None = None) -> Config:
    env = os.environ if env is None else env
    cfg = Config()
    path = Path(path) if path else Path("config.toml")
    if path.exists():
        data = tomllib.loads(path.read_text())
        for section in ("display", "stt", "audio", "llm", "tts"):
            if isinstance(data.get(section), dict):
                _apply(getattr(cfg, section), data[section])
    for var, (section, key) in ENV_OVERRIDES.items():
        if var in env:
            _apply(getattr(cfg, section), {key: env[var]})
    return cfg
