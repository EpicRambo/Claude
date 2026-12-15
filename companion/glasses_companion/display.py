"""Simulated glasses HUD.

The real display will be a few dozen characters wide and a handful of lines
tall, so this module wraps text to that size and pages through long answers.
The terminal draws a framed box so you can see what would fit on the lens.
"""
from __future__ import annotations

import sys
import textwrap
import time
from typing import Iterable, TextIO


def wrap(text: str, width: int) -> list[str]:
    """Wrap text to the HUD width, keeping blank-line paragraph breaks out."""
    lines: list[str] = []
    for para in text.splitlines():
        para = " ".join(para.split())
        if para:
            lines.extend(textwrap.wrap(para, width=width, break_long_words=True))
    return lines


def paginate(text: str, width: int, lines: int) -> list[list[str]]:
    wrapped = wrap(text, width)
    if not wrapped:
        return [[]]
    return [wrapped[i : i + lines] for i in range(0, len(wrapped), lines)]


class Hud:
    """Draws a fixed-size framed box in the terminal."""

    def __init__(self, width: int = 30, lines: int = 6, page_seconds: float = 3.0,
                 out: TextIO = sys.stdout, sleep=time.sleep):
        self.width = width
        self.lines = lines
        self.page_seconds = page_seconds
        self.out = out
        self.sleep = sleep

    def render_page(self, page: list[str], status: str = "") -> str:
        top = "┌" + "─" * self.width + "┐"
        if status:
            label = f" {status} "[: self.width]
            top = "┌" + label + "─" * (self.width - len(label)) + "┐"
        body = [
            "│" + (page[i] if i < len(page) else "").ljust(self.width) + "│"
            for i in range(self.lines)
        ]
        bottom = "└" + "─" * self.width + "┘"
        return "\n".join([top, *body, bottom])

    def show(self, text: str, status: str = "") -> None:
        pages = paginate(text, self.width, self.lines)
        for n, page in enumerate(pages):
            label = status
            if len(pages) > 1:
                label = f"{status} {n + 1}/{len(pages)}".strip()
            self.out.write(self.render_page(page, label) + "\n")
            self.out.flush()
            if n < len(pages) - 1:
                self.sleep(self.page_seconds)

    def status(self, message: str) -> None:
        self.show(message, status="glasses")

    def stream(self, chunks: Iterable[str], status: str = "AI") -> str:
        """Collect a streamed reply, echo it raw, then show it on the HUD."""
        parts: list[str] = []
        self.out.write("  … ")
        for chunk in chunks:
            parts.append(chunk)
            self.out.write(chunk)
            self.out.flush()
        self.out.write("\n")
        text = "".join(parts).strip()
        self.show(text, status=status)
        return text
