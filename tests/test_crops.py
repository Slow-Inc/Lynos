"""PDF pages of handwriting become one crop per written line. Fixtures are synthetic."""

import json
from pathlib import Path

import numpy as np
import pymupdf
import pytest
from PIL import Image

from lynos.crops import find_lines, process_pdf
from lynos.shaping import render_text

FONT = Path(__file__).parents[1] / "assets" / "fonts" / "Sarabun-Regular.ttf"
DPI = 200
# "ท่าน" has a blank row between the tone mark and its base: it must not become its own line
LINES = ["ท่าน ก่อน", "ผู้หญิง เก้าอี้"]


def make_pdf(
    path: Path, lines: list[str], scanned: bool = False, gap: int | None = None
) -> list[int]:
    """Write a one-page PDF and return the ink height of each line in pixels."""
    page = np.full((900, 1400), 255, np.uint8)
    heights = []
    for index, text in enumerate(lines):
        line = np.asarray(render_text(text, FONT, 64, margin=0))
        top = 150 + index * 260 if gap is None else 150 + sum(heights) + index * gap
        region = page[top : top + line.shape[0], 120 : 120 + line.shape[1]]
        np.minimum(region, line, out=region)
        heights.append(line.shape[0])
    if scanned:
        for y in range(130, 900, 130):
            page[y : y + 2] = np.minimum(page[y : y + 2], 110)
        light = np.linspace(1.0, 0.6, page.shape[1])
        page = (page * light).astype(np.uint8)
    png = path.with_suffix(".png")
    Image.fromarray(page).save(png)
    document = pymupdf.open()
    sheet = document.new_page(width=page.shape[1] * 72 / DPI, height=page.shape[0] * 72 / DPI)
    sheet.insert_image(sheet.rect, filename=str(png))
    document.save(path)
    return heights


@pytest.mark.parametrize(("mode", "scanned"), [("tablet", False), ("scan", True)])
def test_one_clean_crop_per_written_line(tmp_path, mode, scanned):
    pdf = tmp_path / "notes.pdf"
    heights = make_pdf(pdf, LINES, scanned)

    records = process_pdf(pdf, tmp_path / "crops", mode=mode, dpi=DPI)

    assert len(records) == 2
    for record, height in zip(records, heights, strict=True):
        crop = np.asarray(Image.open(record["image_path"]))
        assert (crop.shape[1], crop.shape[0]) == (record["width"], record["height"])
        assert record["height"] >= height - 3, "marks were cut off"
        assert record["width"] < 1400 * 0.6, "ruled lines or shading leaked into the crop"
        assert (crop < 128).mean(axis=1).max() < 0.9, "a ruled line survived"


def test_manifest_lists_every_crop(tmp_path):
    pdf = tmp_path / "notes.pdf"
    make_pdf(pdf, LINES)

    records = process_pdf(pdf, tmp_path / "crops", mode="tablet", dpi=DPI)

    rows = (tmp_path / "crops" / "manifest.jsonl").read_text(encoding="utf-8").splitlines()
    assert [json.loads(row) for row in rows] == records
    assert set(records[0]) == {"image_path", "source_pdf", "page", "bbox", "width", "height"}


def test_rerunning_a_pdf_does_not_duplicate_manifest_rows(tmp_path):
    pdf = tmp_path / "notes.pdf"
    make_pdf(pdf, LINES)

    for _ in range(2):
        process_pdf(pdf, tmp_path / "crops", mode="tablet", dpi=DPI)

    assert len((tmp_path / "crops" / "manifest.jsonl").read_text("utf-8").splitlines()) == 2


def test_blank_page_yields_nothing(tmp_path):
    pdf = tmp_path / "blank.pdf"
    make_pdf(pdf, [])

    assert process_pdf(pdf, tmp_path / "crops", mode="scan", dpi=DPI) == []


def test_closely_spaced_lines_stay_separate(tmp_path):
    pdf = tmp_path / "tight.pdf"
    make_pdf(pdf, ["กาบาน", "ตามมา"], gap=6)

    assert len(process_pdf(pdf, tmp_path / "crops", mode="tablet", dpi=DPI)) == 2


def test_rerun_with_fewer_lines_leaves_no_stale_crops(tmp_path):
    pdf = tmp_path / "notes.pdf"
    make_pdf(pdf, LINES)
    process_pdf(pdf, tmp_path / "crops", mode="tablet", dpi=DPI)
    make_pdf(pdf, LINES[:1])

    process_pdf(pdf, tmp_path / "crops", mode="tablet", dpi=DPI)

    assert len(list((tmp_path / "crops").glob("*.png"))) == 1


def test_a_large_drawing_does_not_swallow_the_text_lines():
    ink = np.zeros((900, 1400), np.uint8)
    for top in (100, 180):  # two lines of writing: wide and short
        ink[top : top + 40, 100:900:2] = 1
    ink[260:610, 200:500] = 1  # a filled drawing with far more ink than the writing

    assert find_lines(ink) == [(100, 140), (180, 220), (260, 610)]


def test_short_lines_next_to_a_tall_line_stay_separate(tmp_path):
    pdf = tmp_path / "mixed.pdf"
    make_pdf(pdf, ["ผู้หญิง เก้าอี้ ที่นี่ น้ำ กึ่ง ปู่ย่า", "กาบาน", "ตามมา"], gap=25)

    assert len(process_pdf(pdf, tmp_path / "crops", mode="tablet", dpi=DPI)) == 3


def test_a_failed_rerun_keeps_the_earlier_crops(tmp_path):
    pdf = tmp_path / "notes.pdf"
    make_pdf(pdf, LINES)
    process_pdf(pdf, tmp_path / "crops", mode="tablet", dpi=DPI)
    pdf.write_bytes(b"not a pdf")

    with pytest.raises(pymupdf.FileDataError):
        process_pdf(pdf, tmp_path / "crops", mode="tablet", dpi=DPI)

    assert len(list((tmp_path / "crops").glob("*.png"))) == 2
