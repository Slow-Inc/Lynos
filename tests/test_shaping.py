"""Stacked Thai marks must not collide: the brief's Phase 0 gate."""

from itertools import combinations
from pathlib import Path

import numpy as np
import pytest

from lynos.shaping import place_glyphs, render_text

FONT = Path(__file__).parents[1] / "assets" / "fonts" / "Sarabun-Regular.ttf"


def ink_pixels(glyph):
    rows, cols = np.nonzero(glyph.bitmap > 127)
    return {(int(r) + glyph.y, int(c) + glyph.x) for r, c in zip(rows, cols, strict=True)}


@pytest.mark.parametrize("word", ["ที่", "น้ำ", "กึ่ง", "ผู้หญิง", "เก้าอี้", "ปิ่น", "ฟ้า"])
def test_no_two_glyphs_share_ink(word):
    glyphs = place_glyphs(word, FONT, 64)
    for a, b in combinations(glyphs, 2):
        assert not ink_pixels(a) & ink_pixels(b), f"glyphs collide in {word}"


def test_tone_mark_sits_above_upper_vowel():
    _, vowel, tone = place_glyphs("ที่", FONT, 64)
    assert max(r for r, _ in ink_pixels(tone)) < min(r for r, _ in ink_pixels(vowel))


def test_render_is_black_on_white_and_keeps_all_ink():
    image = render_text("ผู้หญิง", FONT, 64)
    assert image.mode == "L"
    pixels = np.asarray(image)
    assert pixels.min() < 64
    for edge in (pixels[0], pixels[-1], pixels[:, 0], pixels[:, -1]):
        assert edge.min() == 255
