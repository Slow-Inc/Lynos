"""Turn handwritten PDF pages into one cleaned image per written line."""

import json
from pathlib import Path

import cv2
import numpy as np
import pymupdf

MODES = ("tablet", "scan")
INK_LEVEL = 180  # darker than this is pen ink; lighter is paper or a faint template line
MIN_INK_PIXELS = 30
PADDING = 6


def render_pages(pdf_path: Path, dpi: int):
    with pymupdf.open(pdf_path) as document:
        for page in document:
            pixmap = page.get_pixmap(dpi=dpi, colorspace=pymupdf.csGRAY, alpha=False)
            samples = np.frombuffer(pixmap.samples, np.uint8)
            yield samples.reshape(pixmap.height, pixmap.stride)[:, : pixmap.width].copy()


def clean_page(gray: np.ndarray, mode: str) -> tuple[np.ndarray, np.ndarray]:
    """Return the page with everything but ink set to white, and the ink mask."""
    if mode == "scan":
        # divide out uneven lighting; the kernel must be wider than any pen stroke
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (31, 31))
        gray = cv2.divide(gray, cv2.morphologyEx(gray, cv2.MORPH_CLOSE, kernel), scale=255)
    ink = (gray < INK_LEVEL).astype(np.uint8)
    if mode == "scan":
        ink = remove_rules(ink)
    # keep one pixel around the ink so anti-aliased stroke edges survive
    near_ink = cv2.dilate(ink, np.ones((3, 3), np.uint8))
    return np.where(near_ink > 0, gray, 255).astype(np.uint8), ink


def remove_rules(ink: np.ndarray) -> np.ndarray:
    """Erase long straight horizontal and vertical lines (ruled paper, grids)."""
    height, width = ink.shape
    rules = np.zeros_like(ink)
    for size in ((max(width // 8, 1), 1), (1, max(height // 8, 1))):
        kernel = cv2.getStructuringElement(cv2.MORPH_RECT, size)
        rules |= cv2.morphologyEx(ink, cv2.MORPH_OPEN, kernel)
    rules = cv2.dilate(rules, np.ones((3, 3), np.uint8))
    kept = ink & (1 - rules)
    # rejoin strokes that crossed a removed line, using only pixels that were ink
    return cv2.morphologyEx(kept, cv2.MORPH_CLOSE, np.ones((7, 3), np.uint8)) & ink


def find_lines(ink: np.ndarray) -> list[tuple[int, int]]:
    """Return (top, bottom) rows of each written line, keeping detached marks with their line.

    Rows of ink are split into line bodies and small marks. A mark joins the nearest body;
    two bodies are never merged, however close they are.
    """
    filled = np.flatnonzero(ink.any(axis=1))
    if filled.size == 0:
        return []
    breaks = np.flatnonzero(np.diff(filled) > 1)
    tops = filled[np.r_[0, breaks + 1]]
    bottoms = filled[np.r_[breaks, filled.size - 1]] + 1
    runs = [(int(t), int(b)) for t, b in zip(tops, bottoms, strict=True)]

    # typical body height, weighted by the width a run covers: writing runs across the page,
    # while marks are sparse and a drawing, however dense, is comparatively narrow
    heights = [b - t for t, b in runs for _ in range(int(ink[t:b].any(axis=0).sum()))]
    typical = np.median(heights)
    bodies = [[t, b] for t, b in runs if b - t >= 0.5 * typical]
    marks = [(t, b) for t, b in runs if b - t < 0.5 * typical]

    def gap(mark, body):
        return max(body[0] - mark[1], mark[0] - body[1], 0)

    # nearest mark first: a body grows through stacked vowels up to the tone mark above them
    while marks and bodies:
        mark, body = min(((m, b) for m in marks for b in bodies), key=lambda pair: gap(*pair))
        if gap(mark, body) > 0.2 * typical:
            break
        body[0], body[1] = min(body[0], mark[0]), max(body[1], mark[1])
        marks.remove(mark)
    lines = sorted(bodies + [list(mark) for mark in marks])
    return [(t, b) for t, b in lines if ink[t:b].sum() >= MIN_INK_PIXELS]


def process_pdf(pdf_path: Path, out_dir: Path, mode: str = "tablet", dpi: int = 250) -> list[dict]:
    """Write line crops of `pdf_path` into `out_dir` and record them in its manifest.jsonl."""
    if mode not in MODES:
        raise ValueError(f"mode must be one of {MODES}, not {mode!r}")
    pdf_path, out_dir = Path(pdf_path), Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    manifest = out_dir / "manifest.jsonl"
    old = manifest.read_text(encoding="utf-8").splitlines() if manifest.exists() else []
    rows = [json.loads(row) for row in old]

    records = []
    for number, gray in enumerate(render_pages(pdf_path, dpi), start=1):
        page, ink = clean_page(gray, mode)
        for index, (top, bottom) in enumerate(find_lines(ink), start=1):
            left, _, ink_width, _ = cv2.boundingRect(ink[top:bottom])
            x0, x1 = max(left - PADDING, 0), min(left + ink_width + PADDING, page.shape[1])
            y0, y1 = max(top - PADDING, 0), min(bottom + PADDING, page.shape[0])
            image_path = out_dir / f"{pdf_path.stem}_p{number:03}_l{index:03}.png"
            # imencode + write_bytes: cv2.imwrite silently fails on non-ASCII Windows paths
            image_path.write_bytes(cv2.imencode(".png", page[y0:y1, x0:x1])[1].tobytes())
            width, height = int(x1 - x0), int(y1 - y0)
            records.append(
                {
                    "image_path": image_path.as_posix(),
                    "source_pdf": pdf_path.name,
                    "page": number,
                    "bbox": [int(x0), int(y0), width, height],
                    "width": width,
                    "height": height,
                }
            )
    # only now that this run succeeded: drop crops an earlier run of this PDF left behind
    written = {Path(record["image_path"]).name for record in records}
    for row in rows:
        name = Path(row["image_path"]).name
        if row["source_pdf"] == pdf_path.name and name not in written:
            (out_dir / name).unlink(missing_ok=True)
    rows = [row for row in rows if row["source_pdf"] != pdf_path.name] + records
    manifest.write_text(
        "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8"
    )
    return records
