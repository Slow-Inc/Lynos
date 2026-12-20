"""Digital note exports (vector pen strokes + hidden OCR text) -> handwriting images.

Apple's export keeps each pen stroke as a vector path and lays invisible recognised text over
it. That gives clean ink without the ruled paper, and a draft label for every word.
"""

import re
from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np
import pymupdf
from PIL import Image

HEIGHT = 64  # image height One-DM expects
MAX_CHARS = 9  # its longest training word
# characters the upstream English model knows (third_party/One-DM/data_loader/loader.py)
LETTERS = "_Only thewigsofrcvdampbkuq.A-210xT5'MDL,RYHJ\"ISPWENj&BC93VGFKz();#:!7U64Q8?+*ZX/%"
PUNCTUATION = ".,:;!?()\"'-"
CHAR_WIDTH = 32


def is_pen_stroke(path: dict) -> bool:
    """Pen ink is opaque and 1-1.5 pt wide; grids are thinner, highlighters see-through."""
    return (
        path["type"] == "s"
        and 1.0 <= (path.get("width") or 0) <= 1.5
        and (path.get("stroke_opacity") or 1) > 0.9
        and sum(path["color"]) < 2.4  # not the grey of ruled paper
    )


@dataclass
class Word:
    label: str
    line: tuple[int, int, int]  # (page, block, line)
    strokes: list[dict]


def read_words(pdf: Path, skip_pages=frozenset()) -> list[Word]:
    """Give every pen stroke to the nearest recognised word it sits in or just beside."""
    words = []
    with pymupdf.open(pdf) as document:
        for number, page in enumerate(document, start=1):
            strokes = [p for p in page.get_drawings() if is_pen_stroke(p)]
            found = page.get_text("words")
            if not strokes or not found or number in skip_pages:
                continue
            rects = [p["rect"] for p in strokes]
            cx = np.array([(r.x0 + r.x1) / 2 for r in rects])[:, None]
            cy = np.array([(r.y0 + r.y1) / 2 for r in rects])[:, None]
            x0, y0, x1, y1 = np.array([w[:4] for w in found]).T
            dx = np.maximum(np.maximum(x0 - cx, cx - x1), 0)
            dy = np.maximum(np.maximum(y0 - cy, cy - y1), 0)
            # a last letter often overhangs the box the text recogniser drew
            near = (dx <= 0.35 * (y1 - y0)) & (dy <= 2)
            distance = np.where(near, dx + dy, np.inf)
            owner = np.where(near.any(axis=1), distance.argmin(axis=1), -1)
            for index, (*_, text, block, line, _) in enumerate(found):
                chosen = [strokes[i] for i in np.flatnonzero(owner == index)]
                if chosen:
                    words.append(Word(text, (number, block, line), chosen))
    return words


def render(strokes: list[dict], height: int = HEIGHT, margin: float = 1.5) -> Image.Image:
    """Draw only these strokes, black on white, scaled so the image is `height` tall."""
    rects = [stroke["rect"] for stroke in strokes]
    # not a Rect union: that ignores a flat rect, such as a perfectly straight crossbar
    box = pymupdf.Rect(
        min(r.x0 for r in rects) - margin,
        min(r.y0 for r in rects) - margin,
        max(r.x1 for r in rects) + margin,
        max(r.y1 for r in rects) + margin,
    )
    with pymupdf.open() as document:
        page = document.new_page(width=box.width, height=box.height)
        shape = page.new_shape()
        shift = pymupdf.Point(box.x0, box.y0)
        for stroke in strokes:
            for item in stroke["items"]:
                if item[0] == "l":
                    shape.draw_line(item[1] - shift, item[2] - shift)
                elif item[0] == "c":
                    shape.draw_bezier(*(point - shift for point in item[1:5]))
                elif item[0] == "re":
                    shape.draw_rect(item[1] - (shift.x, shift.y, shift.x, shift.y))
            shape.finish(
                width=stroke["width"], color=(0, 0, 0), lineCap=1, lineJoin=1, closePath=False
            )
        shape.commit()
        zoom = height / box.height
        pixels = page.get_pixmap(matrix=pymupdf.Matrix(zoom, zoom), colorspace=pymupdf.csGRAY)
        data = np.frombuffer(pixels.samples, np.uint8)
        image = Image.fromarray(data.reshape(pixels.height, pixels.stride)[:, : pixels.width])
    return image.resize((max(round(image.width * height / image.height), 1), height))


def clean_label(label: str) -> str | None:
    """A whole word the English model can learn, or None for maths fragments and junk."""
    core = label.strip(PUNCTUATION)
    fits = len(label) <= MAX_CHARS and all(c in LETTERS for c in label)
    return label if fits and len(core) >= 2 and re.fullmatch("[A-Za-z][A-Za-z'-]*", core) else None


def apply_review(named, rows: list[str]):
    """Drop (`<name> -`) or relabel (`<name> <label>`) words; refuse a line that cannot apply."""
    names = {name for name, _, _ in named}
    fixes = {}
    for number, row in enumerate(rows, start=1):
        if not row.strip():
            continue
        parts = row.split()
        if len(parts) != 2 or parts[0] not in names:
            raise ValueError(f"review line {number}: expected `<id on the sheet> <label or ->`")
        label = parts[1]
        if label != "-" and (len(label) > MAX_CHARS or any(c not in LETTERS for c in label)):
            raise ValueError(f"review line {number}: the model cannot learn the label {label!r}")
        fixes[parts[0]] = label
    return [
        (name, fixes.get(name, label), strokes)
        for name, label, strokes in named
        if fixes.get(name) != "-"
    ]


def edges(image: np.ndarray) -> np.ndarray:
    """The Laplacian image the style encoder reads (matches upstream samples to 99%)."""
    response = cv2.filter2D(image, cv2.CV_8U, np.array([[0, 1, 0], [1, -4, 1], [0, 1, 0]]))
    return cv2.threshold(response, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)[1]


def export_dataset(named, out: Path, writer: int = 900, test_every: int = 10) -> dict[str, int]:
    """Write (name, label, strokes) as One-DM's `data/` folder; every nth word is for test."""
    if not named:
        raise ValueError("no words to export: check the PDF folder and the review file")
    lines = {"train": [], "test": []}
    written = set()
    for number, (name, label, strokes) in enumerate(named):
        split = "test" if number % test_every == test_every - 1 else "train"
        # upstream words are all exactly 32 px wide per character
        image = np.asarray(render(strokes).resize((CHAR_WIDTH * len(label), HEIGHT)))
        for root, picture in (("IAM64-new", image), ("IAM64_laplace", edges(image))):
            folder = out / root / split / str(writer)
            folder.mkdir(parents=True, exist_ok=True)
            Image.fromarray(picture).convert("RGB").save(folder / f"{name}.png")
            written.add(folder / f"{name}.png")
        lines[split].append(f"{writer},{name} {label}")
    # upstream draws style references from the whole folder, so earlier builds must not linger
    for root in ("IAM64-new", "IAM64_laplace"):
        for split in lines:
            for old in set((out / root / split / str(writer)).glob("*.png")) - written:
                old.unlink()
    for split, rows in lines.items():
        (out / f"IAM64_{split}.txt").write_text("".join(f"{r}\n" for r in rows), encoding="utf-8")
    return {split: len(rows) for split, rows in lines.items()}
