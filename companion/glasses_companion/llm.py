"""Minimal Ollama chat client using only the standard library."""
from __future__ import annotations

import json
import urllib.error
import urllib.request
from typing import Iterator

from .config import LlmConfig


class LlmError(RuntimeError):
    pass


class OllamaChat:
    def __init__(self, cfg: LlmConfig, timeout: float = 120.0):
        self.cfg = cfg
        self.timeout = timeout
        self.history: list[dict] = []

    def _messages(self, user_text: str) -> list[dict]:
        keep = self.history[-2 * self.cfg.history_turns :] if self.cfg.history_turns else []
        return [
            {"role": "system", "content": self.cfg.system_prompt},
            *keep,
            {"role": "user", "content": user_text},
        ]

    def ask(self, user_text: str) -> Iterator[str]:
        """Stream the reply piece by piece, and remember the turn."""
        body = json.dumps({
            "model": self.cfg.model,
            "messages": self._messages(user_text),
            "stream": True,
        }).encode()
        req = urllib.request.Request(
            self.cfg.host.rstrip("/") + "/api/chat",
            data=body,
            headers={"Content-Type": "application/json"},
        )
        reply: list[str] = []
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                for raw in resp:
                    raw = raw.strip()
                    if not raw:
                        continue
                    msg = json.loads(raw)
                    if "error" in msg:
                        raise LlmError(msg["error"])
                    piece = msg.get("message", {}).get("content", "")
                    if piece:
                        reply.append(piece)
                        yield piece
                    if msg.get("done"):
                        break
        except urllib.error.HTTPError as e:
            detail = e.read().decode(errors="replace")
            raise LlmError(f"Ollama returned {e.code}: {detail}") from e
        except urllib.error.URLError as e:
            raise LlmError(
                f"Can't reach Ollama at {self.cfg.host}. Is `ollama serve` running? ({e.reason})"
            ) from e
        self.history += [
            {"role": "user", "content": user_text},
            {"role": "assistant", "content": "".join(reply)},
        ]

    def reset(self) -> None:
        self.history.clear()


class EchoChat:
    """Stand-in model for testing the loop without Ollama."""

    def __init__(self, *_, **__):
        self.history: list[dict] = []

    def ask(self, user_text: str) -> Iterator[str]:
        for word in f"You said: {user_text}".split(" "):
            yield word + " "

    def reset(self) -> None:
        self.history.clear()
