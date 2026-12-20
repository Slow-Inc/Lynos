"""Wrap Thai text and compose it onto A4 pages."""

import random
import unicodedata
from pathlib import Path

import numpy as np
from PIL import Image
from pythainlp import word_tokenize

from lynos.hand import CHARACTERS, DPI, EM, LATIN, PAGE_H, PAGE_W, load_hand, paste, place_hand
from lynos.shaping import place_glyphs, shape

MARGIN = 140  # on the final page
LINE_STEP = 1.75  # in em


def clusters(word: str) -> list[str]:
    """Split a word only where a line may break: never between a letter and its marks."""
    out: list[str] = []
    for char in word:
        attaches = unicodedata.category(char) == "Mn" or char in "ะาำๅๆฯ"
        if out and (attaches or out[-1][-1] in "เแโใไ"):
            out[-1] += char
        else:
            out.append(char)
    return out


def break_units(paragraph: str) -> list[str]:
    """Thai words, with an opening bracket or quote kept on the word after it."""
    units: list[str] = []
    for word in word_tokenize(paragraph, engine="newmm", keep_whitespace=True):
        if units and units[-1] and units[-1][-1] in "([{\u201c":
            units[-1] += word
        else:
            units.append(word)
    return units


def wrap(text: str, width: float, measure) -> list[str]:
    """Greedy line breaking on Thai word boundaries."""
    lines = []
    for paragraph in text.splitlines() or [""]:
        line = ""
        for word in break_units(paragraph):
            if measure(line + word) <= width:
                line += word
                continue
            if line.strip():
                lines.append(line.rstrip())
                line = ""
            word = word.lstrip()
            if measure(word) <= width:
                line = word
                continue
            for cluster in clusters(word):  # a single word wider than the page
                if line and measure(line + cluster) > width:
                    lines.append(line)
                    line = ""
                line += cluster
        lines.append(line.rstrip())
    return lines


def printable(text: str) -> str:
    """Turn tabs into spaces and drop invisible format characters, both common in pasted text."""
    return "".join(c for c in text.replace("\t", "    ") if unicodedata.category(c) != "Cf")


def missing_characters(text: str, hand: dict) -> list[str]:
    wanted = set(text.replace("ำ", "ํา")) & set(CHARACTERS + LATIN)
    unknown = {c for c in text if not c.isspace() and c not in CHARACTERS + LATIN + ["ำ"]}
    return sorted((wanted - set(hand)) | unknown)


def compose(
    text: str,
    hand_path: Path | None = None,
    font_path: Path | None = None,
    size: int = 56,
    lined: bool = False,
    color: tuple[int, int, int] = (25, 35, 90),
    seed: int = 0,
) -> list[Image.Image]:
    """Lay `text` out in the writer's samples (`hand_path`) or in a handwriting font."""
    text = printable(text)
    rng = random.Random(seed)
    hand = load_hand(hand_path) if hand_path else None
    if hand is not None and (missing := missing_characters(text, hand)):
        raise ValueError(f"no handwriting sample for: {' '.join(missing)}")

    scale = size / EM
    canvas_w, canvas_h = round(PAGE_W / scale), round(PAGE_H / scale)
    margin, step = round(MARGIN / scale), round(LINE_STEP * EM)
    layout_font = None if hand is not None else font_path

    def measure(line: str) -> int:
        if hand is not None:
            return place_hand(line, hand, random.Random(0))[1]
        return sum(g.x_advance for g in shape(line, layout_font, EM))

    pages, baselines = [], range(margin + EM, canvas_h - margin, step)
    for number, line in enumerate(wrap(text, canvas_w - 2 * margin, measure)):
        page_index, row = divmod(number, len(baselines))
        if page_index == len(pages):
            pages.append(np.zeros((canvas_h, canvas_w), np.uint8))
        baseline = baselines[row] + rng.randint(-4, 4)
        left = margin + rng.randint(-6, 6)
        if hand is not None:
            for alpha, x, y in place_hand(line, hand, rng)[0]:
                paste(pages[page_index], alpha, left + x, baseline + y)
        elif line:
            for glyph in place_glyphs(line, layout_font, EM):
                paste(pages[page_index], glyph.bitmap, left + glyph.x, baseline + glyph.y)

    result = []
    for ink in pages:
        mask = Image.fromarray(ink).resize((PAGE_W, PAGE_H), Image.Resampling.LANCZOS)
        paper = np.full((PAGE_H, PAGE_W, 3), 255, np.uint8)
        if lined:
            for y in baselines:
                paper[round((y + 0.25 * EM) * scale), MARGIN // 2 : -MARGIN // 2] = (170, 190, 215)
        image = Image.fromarray(paper)
        image.paste(color, (0, 0), mask)
        result.append(image)
    return result


def save_pages(pages: list[Image.Image], out: Path) -> list[Path]:
    """A .pdf holds every page; image formats get one file per page."""
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.suffix.lower() == ".pdf":
        pages[0].save(out, save_all=True, append_images=pages[1:], resolution=DPI)
        return [out]
    paths = [
        out if len(pages) == 1 else out.with_stem(f"{out.stem}_{n}")
        for n in range(1, len(pages) + 1)
    ]
    for page, path in zip(pages, paths, strict=True):
        page.save(path)
    return paths
