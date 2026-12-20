# Open Work Ledger (2026-12-20)

**Legend:** ✅ done, pending merge · 🟢 buildable now · 🟡 gated · 🔴 untracked

| Item | Status | Gate | Next action |
|---|---|---|---|
| Phase 0: Thai shaping check (#2) | ✅ | PR | |
| Phase 0: One-DM import/GPU check (#4) | 🟢 | — | torch 2.11+cu128 verified on both GPUs; port upstream (pins torch 1.13) |
| Phase 1: PDF → line crops (#3) | ✅ | PR | tune on real scans: tilted rules, fixed pixel sizes vs DPI, vertical-grid crossings, long underlines erased as rules |
| Phase 1: TrOCR draft labels | 🟡 | crops | |
| Phase 2: iapp + synthetic data | 🟡 | disk: D: had 4 GB free, dataset download is 9.1 GB | put data on a drive with room |
| Phase 3: adapt One-DM for Thai | 🟡 | cluster-token design | see `Obsidian-Lynos/one-dm-content-is-per-character.md` |
| Phase 4: staged training | 🟡 | Phases 2–3 | |
| Phase 5: page stitching CLI | 🟡 | a trained model | |

The dataset has columns `image`, `text`, `label_file` and no writer id.
