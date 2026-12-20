"""Render Thai text with HarfBuzz shaping (Pillow on Windows ships without raqm)."""

from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import freetype
import numpy as np
import uharfbuzz as hb
from PIL import Image


@dataclass
class Glyph:
    x: int
    y: int
    bitmap: np.ndarray


@lru_cache(maxsize=8)
def load_font(font_path: str, size: int) -> tuple[hb.Font, freetype.Face]:
    font = hb.Font(hb.Face(hb.Blob.from_file_path(font_path)))
    font.scale = (size * 64, size * 64)
    face = freetype.Face(font_path)
    face.set_pixel_sizes(0, size)
    return font, face


@dataclass
class ShapedGlyph:
    glyph_id: int
    x_offset: float
    y_offset: float  # upwards
    x_advance: float


def shape(text: str, font_path: Path, size: int) -> list[ShapedGlyph]:
    """Run HarfBuzz over `text`; positions are in pixels at `size`."""
    font, _ = load_font(str(font_path), size)
    buffer = hb.Buffer()
    buffer.add_str(text)
    buffer.guess_segment_properties()
    hb.shape(font, buffer)
    return [
        ShapedGlyph(info.codepoint, pos.x_offset / 64, pos.y_offset / 64, pos.x_advance / 64)
        for info, pos in zip(buffer.glyph_infos, buffer.glyph_positions, strict=True)
    ]


def place_glyphs(text: str, font_path: Path, size: int) -> list[Glyph]:
    """Shape `text` and rasterise each glyph at `size` px, baseline at y=0."""
    _, face = load_font(str(font_path), size)
    glyphs, pen = [], 0.0
    for shaped in shape(text, font_path, size):
        face.load_glyph(shaped.glyph_id, freetype.FT_LOAD_RENDER)
        slot = face.glyph
        bitmap = np.array(slot.bitmap.buffer, dtype=np.uint8).reshape(
            slot.bitmap.rows, slot.bitmap.width
        )
        x = round(pen + shaped.x_offset) + slot.bitmap_left
        y = -round(shaped.y_offset) - slot.bitmap_top
        glyphs.append(Glyph(x, y, bitmap))
        pen += shaped.x_advance
    return glyphs


def render_text(text: str, font_path: Path, size: int, margin: int = 8) -> Image.Image:
    glyphs = place_glyphs(text, font_path, size)
    left = min(g.x for g in glyphs)
    top = min(g.y for g in glyphs)
    width = max(g.x + g.bitmap.shape[1] for g in glyphs) - left
    height = max(g.y + g.bitmap.shape[0] for g in glyphs) - top
    ink = np.zeros((height + 2 * margin, width + 2 * margin), dtype=np.uint8)
    for g in glyphs:
        y, x = g.y - top + margin, g.x - left + margin
        region = ink[y : y + g.bitmap.shape[0], x : x + g.bitmap.shape[1]]
        np.maximum(region, g.bitmap, out=region)
    return Image.fromarray(255 - ink)
