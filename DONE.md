# DONE — ship log

Newest on top.

## `lynos` command: write Thai in your own handwriting (2026-12-20)

**Shipped:** `lynos/hand.py`, `lynos/page.py`, `lynos/cli.py` (#12). No model: samples from a filled
template are composed with HarfBuzz layout.
**Validation:** `uv run pytest -q` 45 passed; pages from a simulated writer looked at. No real
filled template yet.

## Thai shaping check and PDF line crops (2026-12-20)

**Shipped:** `lynos/shaping.py`, `lynos/crops.py`, `scripts/00_*`, `scripts/01_*` (#2, #3).
**Validation:** `uv run pytest -q` 23 passed; sample images looked at. Synthetic pages only, no real
handwriting yet.

## Repository bootstrap (2026-12-20)

**Shipped:** One-DM vendored at `dde2205`; T4 Seed layer (hooks, guards, CI, docs, memory).
**Validation:** `uv run pytest -q`, `uv run ruff check .`
