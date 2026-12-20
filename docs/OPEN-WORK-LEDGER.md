# Open Work Ledger (2026-12-20)

**Legend:** ✅ done · 🟢 buildable now · 🟡 gated · 🔴 untracked

| Item | Status | Gate | Next action |
|---|---|---|---|
| One-DM training data from digital note exports (#14) | ✅ | — | English only; fine-tuning not tried |
| Handwriting from a filled template: `lynos template/learn/write` (#12) | ✅ | — | try with a real filled template; paper scans unsupported |
| Phase 0: Thai shaping check (#2) | ✅ | merged (#10) | |
| Phase 0: One-DM import/GPU check (#4) | 🟢 | — | torch 2.11+cu128 verified on both GPUs; port upstream (pins torch 1.13) |
| Phase 1: PDF → line crops (#3) | ✅ | merged (#10) | tune on real scans: tilted rules, fixed pixel sizes vs DPI, vertical-grid crossings, long underlines erased as rules |
| Phase 1: TrOCR draft labels (#6) | 🟡 | crops | |
| Phase 2: iapp + synthetic data (#7) | 🟡 | disk: D: had 4 GB free, dataset download is 9.1 GB | put data on a drive with room |
| Phase 3: adapt One-DM for Thai (#8) | 🟡 | cluster-token design | see `Obsidian-Lynos/one-dm-content-is-per-character.md` |
| Phase 4: staged training (#9) | 🟡 | Phases 2–3 | |
| Phase 5: page stitching CLI (#9) | 🟡 | a trained model | |
| Real-handwriting check and known crop gaps (#11) | 🟡 | a sample PDF | |

The dataset has columns `image`, `text`, `label_file` and no writer id.
