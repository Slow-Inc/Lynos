"""Personal handwriting: write over a template once, then compose any Thai text from it.

Layout comes from shaping with a reference font; the ink comes from the writer's samples.
Each sample is stored relative to the pen origin of the guide glyph it was written over, so
stacked vowels and tone marks land where the shaper puts them.
"""

import json
import random
import unicodedata
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pymupdf
from PIL import Image, ImageDraw

from lynos.shaping import load_font, place_glyphs, shape

ROOT = Path(__file__).parents[1]
GUIDE_FONT = ROOT / "assets" / "fonts" / "Sarabun-Regular.ttf"
DEFAULT_FONT = ROOT / "assets" / "fonts" / "Mali-Regular.ttf"

DPI = 200
PAGE_W, PAGE_H = 1654, 2339  # A4 at DPI
EM = 128  # capture size in pixels
COLUMNS, ROWS = 5, 7
CELL_W, CELL_H = 300, 300
GRID_LEFT, GRID_TOP = (PAGE_W - COLUMNS * CELL_W) // 2, 170
BASELINE = 205  # from the top of a cell
INK_LEVEL = 160  # the writer's ink is darker than this
GUIDE_LEVEL = 200  # every printed guide is this light or lighter

CONSONANTS = [chr(c) for c in range(0x0E01, 0x0E2F)]
VOWELS_AND_MARKS = list("ะัาิีึืุูเแโใไๅๆ็่้๊๋์ํฯ")
CHARACTERS = CONSONANTS + VOWELS_AND_MARKS + list("0123456789.,!?()-:\"'/%+=")
LATIN = [chr(c) for c in [*range(ord("a"), ord("z") + 1), *range(ord("A"), ord("Z") + 1)]]


@dataclass
class Sample:
    alpha: np.ndarray  # ink coverage, 0-255
    dx: int  # from the guide glyph's pen origin to the bitmap's left edge
    dy: int  # from the baseline to the bitmap's top edge


def is_mark(char: str) -> bool:
    return unicodedata.category(char) == "Mn"


def cell_origin(index: int) -> tuple[int, int, int]:
    """Return (page number, cell left, cell top) of the `index`-th character."""
    page, cell = divmod(index, COLUMNS * ROWS)
    row, column = divmod(cell, COLUMNS)
    return page, GRID_LEFT + column * CELL_W, GRID_TOP + row * CELL_H


def guide_glyphs(char: str, font_path: Path, left: int, top: int):
    """Shape the guide for one cell.

    Yields (x, y, glyph, origin, is the one to be written); origin is where the shaper put
    that glyph's pen, which is what a sample is measured from.
    """
    text = "ก" + char if is_mark(char) else char
    shaped = shape(text, font_path, EM)
    glyphs = place_glyphs(text, font_path, EM)
    start = left + round(CELL_W - sum(g.x_advance for g in shaped)) // 2
    pen = 0.0
    for position, (position_info, glyph) in enumerate(zip(shaped, glyphs, strict=True)):
        origin = (
            start + round(pen + position_info.x_offset),
            top + BASELINE - round(position_info.y_offset),
        )
        target = not is_mark(char) or position == len(glyphs) - 1
        yield start + glyph.x, top + BASELINE + glyph.y, glyph, origin, target
        pen += position_info.x_advance


def paste(page: np.ndarray, ink: np.ndarray, x: int, y: int) -> None:
    """Add ink (0-255) onto an ink canvas, clipping at the edges."""
    top, left = max(-y, 0), max(-x, 0)
    bottom = min(ink.shape[0], page.shape[0] - y)
    right = min(ink.shape[1], page.shape[1] - x)
    if bottom > top and right > left:
        region = page[y + top : y + bottom, x + left : x + right]
        np.maximum(region, ink[top:bottom, left:right], out=region)


def blank_template(characters: list[str]) -> list[Image.Image]:
    pages = []
    for index, char in enumerate(characters):
        number, left, top = cell_origin(index)
        if number == len(pages):
            pages.append(np.full((PAGE_H, PAGE_W), 255, np.uint8))
        page = pages[number]
        page[top, left : left + CELL_W] = page[top + CELL_H, left : left + CELL_W] = 205
        page[top : top + CELL_H, left] = page[top : top + CELL_H, left + CELL_W] = 205
        page[top + BASELINE, left + 20 : left + CELL_W - 20] = 225
        ink = np.zeros_like(page)
        for x, y, glyph, _, target in guide_glyphs(char, GUIDE_FONT, left, top):
            # darker guide: write this. lighter guide: only shows where the mark sits
            level = 255 - (GUIDE_LEVEL + 10 if target else 238)
            paste(ink, (glyph.bitmap.astype(np.uint16) * level // 255).astype(np.uint8), x, y)
        np.minimum(page, 255 - ink, out=page)
    images = [Image.fromarray(page) for page in pages]
    for number, image in enumerate(images, start=1):
        ImageDraw.Draw(image).text(
            (GRID_LEFT, 90),
            f"Lynos {number}/{len(images)} - write in dark ink over the grey shape in each box. "
            "For marks, write only the darker part.",
            fill=110,
            font_size=30,
        )
    return images


def make_template(out: Path, latin: bool = False) -> int:
    """Write the template PDF and, beside it, the list of characters it holds."""
    characters = CHARACTERS + (LATIN if latin else [])
    pages = blank_template(characters)
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    pages[0].save(out, save_all=True, append_images=pages[1:], resolution=DPI)
    out.with_suffix(".json").write_text(json.dumps(characters, ensure_ascii=False), "utf-8")
    return len(pages)


def read_cells(pdf: Path, characters: list[str]) -> dict[str, Sample]:
    """Cut the written ink out of every filled cell."""
    samples: dict[str, Sample] = {}
    with pymupdf.open(pdf) as document:
        pages = []
        for page in document:
            pixels = page.get_pixmap(dpi=DPI, colorspace=pymupdf.csGRAY, alpha=False)
            if abs(pixels.width - PAGE_W) > 4 or abs(pixels.height - PAGE_H) > 4:
                raise ValueError(
                    f"{pdf}: page is {pixels.width}x{pixels.height}, not the template's "
                    "A4 size. Write on the template itself and export at its original size."
                )
            data = np.frombuffer(pixels.samples, np.uint8)
            pages.append(data.reshape(pixels.height, pixels.stride)[:, : pixels.width])
    for index, char in enumerate(characters):
        number, left, top = cell_origin(index)
        if number >= len(pages):
            break
        # step inside the cell border
        cell = pages[number][top + 3 : top + CELL_H - 3, left + 3 : left + CELL_W - 3]
        dark = cell < INK_LEVEL
        if dark.sum() < 12:
            continue
        rows, columns = np.flatnonzero(dark.any(axis=1)), np.flatnonzero(dark.any(axis=0))
        y0, y1 = max(rows[0] - 1, 0), min(rows[-1] + 2, cell.shape[0])
        x0, x1 = max(columns[0] - 1, 0), min(columns[-1] + 2, cell.shape[1])
        gray = cell[y0:y1, x0:x1].astype(np.int32)
        alpha = np.clip((GUIDE_LEVEL - gray) * 255 // GUIDE_LEVEL, 0, 255).astype(np.uint8)
        alpha = np.where(alpha > 0, np.minimum(alpha.astype(np.uint16) * 3 // 2, 255), 0)
        origin_x, origin_y = next(
            origin for *_, origin, target in guide_glyphs(char, GUIDE_FONT, left, top) if target
        )
        samples[char] = Sample(
            alpha.astype(np.uint8),
            int(left + 3 + x0 - origin_x),
            int(top + 3 + y0 - origin_y),
        )
    return samples


def learn(pdfs: list[Path], out: Path) -> dict[str, int]:
    """Store every sample from the filled templates; return the count per character."""
    arrays: dict[str, np.ndarray] = {}
    counts: dict[str, int] = {}
    for pdf in map(Path, pdfs):
        listing = pdf.with_suffix(".json")
        characters = (
            json.loads(listing.read_text("utf-8"))
            if listing.exists()
            else CHARACTERS + LATIN  # a renamed export: latin cells are simply last
        )
        for char, sample in read_cells(pdf, characters).items():
            key = f"{ord(char)}_{counts.get(char, 0)}"
            arrays[f"a{key}"] = sample.alpha
            arrays[f"o{key}"] = np.array([sample.dx, sample.dy])
            counts[char] = counts.get(char, 0) + 1
    if not counts:
        raise ValueError("no handwriting found: every box is empty or the ink is too light")
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(out, **arrays)
    return counts


def load_hand(path: Path) -> dict[str, list[Sample]]:
    hand: dict[str, list[Sample]] = {}
    with np.load(path) as data:
        for name in data.files:
            if name.startswith("a"):
                code = int(name[1:].split("_")[0])
                dx, dy = data["o" + name[1:]]
                hand.setdefault(chr(code), []).append(Sample(data[name], int(dx), int(dy)))
    return hand


def guide_glyph_id(char: str) -> int:
    return shape(("ก" + char) if is_mark(char) else char, GUIDE_FONT, EM)[-1].glyph_id


def glyph_box(glyph_id: int) -> tuple[float, float, float]:
    """(centre x, top, bottom) of a guide-font glyph, from its origin, y downwards."""
    _, face = load_font(str(GUIDE_FONT), EM)
    face.load_glyph(glyph_id)
    metrics = face.glyph.metrics
    left, top = metrics.horiBearingX / 64, -metrics.horiBearingY / 64
    return left + metrics.width / 128, top, top + metrics.height / 64


# letters the font renames when a vowel needs room above or below them
RENAMED = {
    "yoYingthai": "ญ",
    "thoThanthai": "ฐ",
    "doChadathai": "ฎ",
    "toPatakthai": "ฏ",
    "loChulathai": "ฬ",
}


def glyph_characters(name: str, names: dict[str, str]) -> list[str] | None:
    """The characters drawn by the guide-font glyph called `name`."""
    base = name.split(".")[0]
    if base in names:
        return [names[base]]
    if base in RENAMED:
        return [RENAMED[base]]
    if base.startswith("uni") and len(base) == 11:  # a ligature such as uni0E4D0E49
        return [chr(int(base[3:7], 16)), chr(int(base[7:], 16))]
    if base in ("fi", "fl"):
        return list(base)
    return None


def fit_variant(char: str, sample: Sample, glyph_id: int):
    """Adapt a sample to the variant the shaper chose: move a mark, trim a letter."""
    guide_id = guide_glyph_id(char)
    if glyph_id == guide_id:
        return sample.alpha, sample.dx, sample.dy
    x0, top0, _ = glyph_box(guide_id)
    x1, top1, bottom1 = glyph_box(glyph_id)
    if is_mark(char):
        return sample.alpha, sample.dx + round(x1 - x0), sample.dy + round(top1 - top0)
    first = max(round(top1) - 3 - sample.dy, 0)
    last = max(round(bottom1) + 3 - sample.dy, first + 1)
    return sample.alpha[first:last], sample.dx, sample.dy + first


def ligature_pieces(chars: list[str], samples: list[Sample], glyph_id: int):
    """Two samples in place of one glyph: stacked marks, or two letters side by side."""
    first, second = samples
    if not is_mark(chars[1]):  # ฤๅ, fi
        advance = round(shape(chars[0], GUIDE_FONT, EM)[0].x_advance)
        return [
            (first.alpha, first.dx, first.dy),
            (second.alpha, advance + second.dx, second.dy),
        ]
    x, top, bottom = glyph_box(glyph_id)
    x_low, _, bottom_low = glyph_box(guide_glyph_id(chars[0]))
    x_high, top_high, _ = glyph_box(guide_glyph_id(chars[1]))
    return [
        (first.alpha, first.dx + round(x - x_low), first.dy + round(bottom - bottom_low)),
        (second.alpha, second.dx + round(x - x_high), second.dy + round(top - top_high)),
    ]


def place_hand(line: str, hand: dict[str, list[Sample]], rng: random.Random):
    """Return (ink, x, y) pieces for one line, baseline at y=0, and the line's width."""
    font, face = load_font(str(GUIDE_FONT), EM)
    names = {
        font.glyph_to_string(font.get_nominal_glyph(ord(c))): c
        for c in CHARACTERS + LATIN
        if font.get_nominal_glyph(ord(c))
    }
    pieces, pen = [], 0.0
    for glyph in shape(line, GUIDE_FONT, EM):
        face.load_glyph(glyph.glyph_id)
        if face.glyph.metrics.width:  # spaces draw nothing
            name = font.glyph_to_string(glyph.glyph_id)
            chars = glyph_characters(name, names)
            if chars is None or any(c not in hand for c in chars):
                raise ValueError(f"no handwriting sample for: {' '.join(chars or [name])}")
            samples = [rng.choice(hand[c]) for c in chars]
            if len(chars) == 1:
                parts = [fit_variant(chars[0], samples[0], glyph.glyph_id)]
            else:
                parts = ligature_pieces(chars, samples, glyph.glyph_id)
            jitter = rng.randint(-2, 2) if glyph.x_advance else 0
            x, y = round(pen + glyph.x_offset), jitter - round(glyph.y_offset)
            pieces += [(alpha, x + dx, y + dy) for alpha, dx, dy in parts]
        pen += glyph.x_advance
    return pieces, round(pen)
