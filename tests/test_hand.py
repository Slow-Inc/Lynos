"""Template -> handwriting samples -> page. The "writer" is a second font drawn over the guides."""

import cv2
import numpy as np
import pytest
from PIL import Image

from lynos.hand import (
    CHARACTERS,
    DEFAULT_FONT,
    DPI,
    EM,
    GUIDE_FONT,
    blank_template,
    cell_origin,
    guide_glyphs,
    learn,
    load_hand,
    make_template,
    paste,
    place_hand,
)
from lynos.page import clusters, compose, wrap
from lynos.shaping import place_glyphs

TEXT = "ผู้หญิง น้ำ ปู่ ที่ เก้าอี้ ฐุ ฝั่ กึ่ง 2026"


def filled_template(path, font=DEFAULT_FONT):
    """Trace every guide with `font`, the way a person writes over it."""
    pages = [255 - np.asarray(page) for page in blank_template(CHARACTERS)]
    for index, char in enumerate(CHARACTERS):
        number, left, top = cell_origin(index)
        for x, y, glyph, _, target in guide_glyphs(char, font, left, top):
            if target:
                paste(pages[number], glyph.bitmap, x, y)
    images = [Image.fromarray(255 - page) for page in pages]
    images[0].save(path, save_all=True, append_images=images[1:], resolution=DPI)


def test_an_untouched_template_holds_no_handwriting(tmp_path):
    template = tmp_path / "template.pdf"
    make_template(template)

    with pytest.raises(ValueError, match="no handwriting"):
        learn([template], tmp_path / "hand.npz")


def test_learned_handwriting_writes_new_text(tmp_path):
    filled = tmp_path / "filled.pdf"
    filled_template(filled)

    counts = learn([filled], tmp_path / "hand.npz")
    pages = compose(TEXT, hand_path=tmp_path / "hand.npz")

    assert set(counts) == set(CHARACTERS)
    assert set(load_hand(tmp_path / "hand.npz")) == set(CHARACTERS)
    assert len(pages) == 1
    assert np.asarray(pages[0]).min() < 100


def test_missing_characters_are_named_not_substituted(tmp_path):
    filled = tmp_path / "filled.pdf"
    filled_template(filled)
    learn([filled], tmp_path / "hand.npz")

    with pytest.raises(ValueError, match="Q"):
        compose("กQ", hand_path=tmp_path / "hand.npz")


def test_line_breaks_never_split_a_letter_from_its_marks():
    parts = clusters("เก้าอี้น้ำผู้หญิง")

    assert "".join(parts) == "เก้าอี้น้ำผู้หญิง"
    assert all(part[0] not in "่้๊๋ิีึืุูั็์ําำ" for part in parts)
    assert all(part[-1] not in "เแโใไ" for part in parts)


def test_long_text_flows_onto_more_pages():
    pages = compose("สวัสดีครับ วันนี้อากาศดีมาก " * 200, font_path=DEFAULT_FONT)

    assert len(pages) > 1


class NoJitter:
    def randint(self, low, high):
        return 0

    def choice(self, options):
        return options[0]


def canvas(pieces):
    ink = np.zeros((600, 2400), np.uint8)
    for alpha, x, y in pieces:
        paste(ink, alpha, 100 + x, 300 + y)
    return ink > 127


@pytest.mark.parametrize(
    "word", ["ที่", "สวัสดี", "ผู้หญิง", "ปิ่น", "ฟ้า", "ฝั่ง", "น้ำ", "ป่ำ", "กตัญญู", "ฐุ", "ฤๅ"]
)
def test_tracing_the_guides_reproduces_the_layout_font(tmp_path_factory, word):
    hand = traced_hand(tmp_path_factory)

    written = canvas(place_hand(word, hand, NoJitter())[0])
    expected = canvas((g.bitmap, g.x, g.y) for g in place_glyphs(word, GUIDE_FONT, EM))

    near = np.ones((9, 9), np.uint8)
    assert (
        expected & cv2.dilate(written.astype(np.uint8), near).astype(bool)
    ).sum() > 0.9 * expected.sum()
    assert (
        written & cv2.dilate(expected.astype(np.uint8), near).astype(bool)
    ).sum() > 0.9 * written.sum()


_TRACED = {}


def traced_hand(factory):
    if not _TRACED:
        folder = factory.mktemp("traced")
        filled_template(folder / "filled.pdf", GUIDE_FONT)
        learn([folder / "filled.pdf"], folder / "hand.npz")
        _TRACED.update(load_hand(folder / "hand.npz"))
    return _TRACED


def test_an_opening_bracket_moves_to_the_next_line_with_its_word():
    lines = wrap("มานี (พ.ศ. 2569)", 6, len)

    assert not any(line.endswith("(") for line in lines)


def test_tabs_and_invisible_characters_from_pasted_text_are_not_refused(tmp_path):
    filled_template(tmp_path / "filled.pdf", GUIDE_FONT)
    learn([tmp_path / "filled.pdf"], tmp_path / "hand.npz")

    # zero-width space, left-to-right mark and soft hyphen have nothing to write
    pasted = compose("\u200eสวัส\u200bดี\u00ad\tครับ", hand_path=tmp_path / "hand.npz")
    typed = compose("สวัสดี    ครับ", hand_path=tmp_path / "hand.npz")

    assert np.array_equal(np.asarray(pasted[0]), np.asarray(typed[0]))
