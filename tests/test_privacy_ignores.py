"""This repo is public: private handwriting and model weights must stay ignored."""

import subprocess

import pytest

PRIVATE = [
    "data/raw_pdfs/notes.pdf",
    "data/user_crops/p1_l1.png",
    "data/user_crops/labels_reviewed.jsonl",
    "outputs/page.png",
    "model_zoo/one_dm.pt",
    "my-notes.pdf",
    "data/my_handwriting.npz",
    "my_handwriting.npz",
    "data/template.json",
]


@pytest.mark.parametrize("path", PRIVATE)
def test_private_path_is_ignored(path):
    assert subprocess.run(["git", "check-ignore", "-q", path], check=False).returncode == 0
