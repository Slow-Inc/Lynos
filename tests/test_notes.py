import numpy as np
import pymupdf
from PIL import Image

from lynos.notes import clean_label, export_dataset, read_words, render


def stroke(page, start, end, width=1.13, color=(0, 0.42, 0.83), opacity=1.0):
    shape = page.new_shape()
    shape.draw_line(start, end)
    shape.finish(width=width, color=color, stroke_opacity=opacity, closePath=False)
    shape.commit()


def note_pdf(path, words=("cat",)):
    """Page 1 carries a name; page 2 has ruled paper, a highlighter and the words."""
    document = pymupdf.open()
    first = document.new_page()
    first.insert_text((100, 100), "name", fontsize=14, render_mode=3)
    stroke(first, (102, 90), (110, 100))
    page = document.new_page()
    for number, word in enumerate(words):
        top = 100 + number * 40
        page.insert_text((100, top), word, fontsize=14, render_mode=3)
        right = 100 + pymupdf.get_text_length(word, fontsize=14)
        stroke(page, (101, top - 8), (106, top))
        stroke(page, (110, top - 8), (115, top))
        stroke(page, (right + 1, top - 8), (right + 3, top))  # last letter overhangs
        stroke(page, (90, top - 4), (200, top - 4), width=0.5, color=(0, 0, 0))
        stroke(page, (100, top - 5), (120, top - 5), width=6.55, color=(1, 1, 0), opacity=0.5)
    document.save(path)


def test_a_letter_overhanging_the_recognised_box_stays_with_its_word(tmp_path):
    note_pdf(tmp_path / "note.pdf")

    words = read_words(tmp_path / "note.pdf", skip_pages={1})

    assert [(w.label, len(w.strokes)) for w in words] == [("cat", 3)]


def test_rendered_word_is_64_high_and_holds_ink(tmp_path):
    note_pdf(tmp_path / "note.pdf")

    image = render(read_words(tmp_path / "note.pdf", skip_pages={1})[0].strokes)

    assert image.height == 64
    assert np.asarray(image).min() < 80


def test_only_whole_words_survive_cleaning():
    assert clean_label("equation:") == "equation:"
    assert clean_label("(sin") == "(sin"
    for junk in ["(430,", "x,", "IncxH100", "thisistoolong", "de#", "--"]:
        assert clean_label(junk) is None


def test_export_follows_the_layout_the_upstream_loader_reads(tmp_path):
    note_pdf(tmp_path / "note.pdf", words=("cat", "dog", "sun", "map", "pen"))
    words = read_words(tmp_path / "note.pdf", skip_pages={1})
    named = [(f"w{n}", word.label, word.strokes) for n, word in enumerate(words)]

    counts = export_dataset(named, tmp_path / "out", writer=900, test_every=2)

    assert counts == {"train": 3, "test": 2}
    for split, count in counts.items():
        lines = (tmp_path / "out" / f"IAM64_{split}.txt").read_text().splitlines()
        assert len(lines) == count
        for line in lines:
            identity, label = line.split(" ")
            writer, name = identity.split(",")
            image = Image.open(tmp_path / "out" / "IAM64-new" / split / writer / f"{name}.png")
            edges = Image.open(tmp_path / "out" / "IAM64_laplace" / split / writer / f"{name}.png")
            assert image.size == edges.size
            assert image.size == (32 * len(label), 64)
            assert set(np.unique(np.asarray(edges))) == {0, 255}
            assert label in {"cat", "dog", "sun", "map", "pen"}
