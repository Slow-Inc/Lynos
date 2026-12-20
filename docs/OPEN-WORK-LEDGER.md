# Open Work Ledger (2026-12-20)

**Legend:** ✅ done, pending merge · 🟢 buildable now · 🟡 gated · 🔴 untracked

| Item | Status | Gate | Next action |
|---|---|---|---|
| Phase 0: Thai shaping check | 🟢 | — | issue, TDD |
| Phase 0: One-DM import/GPU check | 🟡 | CUDA torch | upstream pins py3.8 / torch 1.13 / cu117; port |
| Phase 1: PDF → line crops | 🟢 | — | issue, TDD |
| Phase 1: TrOCR draft labels | 🟡 | crops | |
| Phase 2: iapp + synthetic data | 🟡 | disk: D: had 4 GB free, dataset download is 9.1 GB | put data on a drive with room |
| Phase 3: adapt One-DM for Thai | 🟡 | cluster-token design | see `Obsidian-Lynos/one-dm-content-is-per-character.md` |
| Phase 4: staged training | 🟡 | Phases 2–3 | |
| Phase 5: page stitching CLI | 🟡 | a trained model | |

The dataset has columns `image`, `text`, `label_file` and no writer id.
