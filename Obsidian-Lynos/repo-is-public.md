---
name: repo-is-public
description: Slow-Inc/Lynos is public; personal handwriting and weights never enter git
type: project
---

The developer chose a public repo on 2026-12-20.

**Why:** input data is personal handwriting, and git history cannot be quietly taken back.
**How to apply:** keep data under `data/`, `outputs/`, `model_zoo/`; `tests/test_privacy_ignores.py`
guards the ignore rules. Test fixtures are synthetic, rendered from fonts.
