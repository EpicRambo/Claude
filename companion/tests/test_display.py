import io

from glasses_companion.display import Hud, paginate, wrap


def test_wrap_respects_width():
    lines = wrap("the quick brown fox jumps over the lazy dog " * 3, 12)
    assert lines and all(len(l) <= 12 for l in lines)


def test_paginate_splits_into_pages():
    pages = paginate("word " * 100, width=10, lines=3)
    assert len(pages) > 1
    assert all(len(p) <= 3 for p in pages)


def test_hud_draws_fixed_box_and_pages():
    out = io.StringIO()
    slept = []
    hud = Hud(width=10, lines=2, page_seconds=1, out=out, sleep=slept.append)
    hud.show("one two three four five six seven eight", status="AI")
    text = out.getvalue()
    rows = [r for r in text.splitlines() if r.startswith("│")]
    assert all(len(r) == 12 for r in rows)
    assert "AI 1/" in text and slept  # paged, waited between pages


def test_stream_returns_full_text():
    hud = Hud(width=20, lines=3, out=io.StringIO(), sleep=lambda s: None)
    assert hud.stream(iter(["Hel", "lo ", "there"])) == "Hello there"
