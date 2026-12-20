# Lynos

Thai handwritten text generation that learns a person's handwriting style from their own PDFs.
Built on [One-DM](https://github.com/dailenson/One-DM) (ECCV 2024, MIT), vendored in `third_party/One-DM/`.

ระบบสร้างภาพข้อความภาษาไทยเป็นลายมือ โดยเรียนสไตล์จาก PDF ลายมือของผู้ใช้เอง

**Status:** early. Nothing is trained yet. See [`docs/OPEN-WORK-LEDGER.md`](docs/OPEN-WORK-LEDGER.md).

## Setup

Needs [uv](https://docs.astral.sh/uv/).

```sh
uv sync
uv run pytest -q
git config core.hooksPath .githooks
```

The virtualenv can live on another drive: set `UV_PROJECT_ENVIRONMENT` before `uv sync`.

Training needs a CUDA build of PyTorch, installed on top of the synced environment:

```sh
uv pip install torch torchvision --index-url https://download.pytorch.org/whl/cu128
uv sync --inexact
```

## Privacy

This repository is public. Handwriting PDFs, crops, labels, outputs and checkpoints belong in
`data/`, `outputs/` and `model_zoo/`, which are git-ignored. Do not force-add them.
