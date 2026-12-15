"""Push-to-talk microphone capture. Needs the optional `mic` extras."""
from __future__ import annotations

import tempfile
import threading
import wave
from pathlib import Path


def record_until_enter(sample_rate: int = 16000, max_seconds: int = 15) -> Path:
    """Record from the default mic until Enter is pressed. Returns a WAV path."""
    try:
        import numpy as np
        import sounddevice as sd
    except ImportError as e:  # pragma: no cover - depends on machine
        raise RuntimeError(
            "Microphone mode needs `pip install -e .[mic]` (sounddevice + numpy)."
        ) from e

    frames: list = []
    stop = threading.Event()

    def callback(indata, _frames, _time, status):
        if status:
            print(f"[audio] {status}")
        frames.append(indata.copy())

    with sd.InputStream(samplerate=sample_rate, channels=1, dtype="int16", callback=callback):
        waiter = threading.Thread(target=lambda: (input(), stop.set()), daemon=True)
        waiter.start()
        stop.wait(timeout=max_seconds)

    audio = np.concatenate(frames) if frames else np.zeros((0, 1), dtype="int16")
    out = Path(tempfile.mkstemp(suffix=".wav", prefix="glasses-")[1])
    write_wav(out, audio.tobytes(), sample_rate)
    return out


def write_wav(path: Path, pcm16: bytes, sample_rate: int) -> None:
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sample_rate)
        w.writeframes(pcm16)
