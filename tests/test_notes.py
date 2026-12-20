import numpy as np
import pymupdf
import pytest
from PIL import Image

from lynos.notes import apply_review, clean_label, export_dataset, read_words, render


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


def named_words(folder, words=("cat", "dog", "sun", "map", "pen")):
    note_pdf(folder / "note.pdf", words=words)
    found = read_words(folder / "note.pdf", skip_pages={1})
    return [(f"w{n}", word.label, word.strokes) for n, word in enumerate(found)]


def test_a_rebuild_removes_images_of_words_no_longer_listed(tmp_path):
    # upstream draws style references from everything in the writer's folder
    named = named_words(tmp_path)
    export_dataset(named, tmp_path / "out", test_every=2)

    export_dataset(named[1:], tmp_path / "out", test_every=2)

    for split in ("train", "test"):
        lines = (tmp_path / "out" / f"IAM64_{split}.txt").read_text().splitlines()
        listed = {line.split(" ")[0].split(",")[1] + ".png" for line in lines}
        for root in ("IAM64-new", "IAM64_laplace"):
            assert {p.name for p in (tmp_path / "out" / root / split / "900").iterdir()} == listed


def test_an_empty_build_leaves_the_previous_dataset_alone(tmp_path):
    export_dataset(named_words(tmp_path), tmp_path / "out")
    before = (tmp_path / "out" / "IAM64_train.txt").read_text()

    with pytest.raises(ValueError, match="no words"):
        export_dataset([], tmp_path / "out")

    assert (tmp_path / "out" / "IAM64_train.txt").read_text() == before


def test_review_drops_and_fixes_words():
    named = [("w0", "cat", []), ("w1", "dog", [])]

    assert apply_review(named, ["w0 -", "", "w1 dot"]) == [("w1", "dot", [])]


@pytest.mark.parametrize(
    "row", ["7 -", "w0", "w0 two words", "w0 thisistoolong", "w0 a[1]", "w9 cat"]
)
def test_a_review_line_that_cannot_be_applied_is_reported(row):
    # an ignored line would leave a wrong label in the training data
    with pytest.raises(ValueError, match="review line 1"):
        apply_review([("w0", "cat", [])], [row])


def test_a_perfectly_straight_stroke_is_not_clipped_off():
    def line(start, end):
        return {
            "rect": pymupdf.Rect(*start, *end),
            "width": 1.2,
            "items": [("l", pymupdf.Point(start), pymupdf.Point(end))],
        }

    # a "t" with a flat crossbar that reaches well past the stem
    image = np.asarray(render([line((10, 10), (11, 30)), line((11, 15), (40, 15))]))

    assert image.shape[1] > image.shape[0]
