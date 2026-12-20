---
name: one-dm-content-is-per-character
description: One-DM's content input is a per-character 16x16 glyph sequence, not a rendered line
type: project
---

Read at upstream `dde2205`:

- `third_party/One-DM/data_loader/loader.py`: content is looked up per character in a fixed English
  `letters` string against `data/unifont.pickle` (16×16); labels are space-split with `max_len=9`.
- `third_party/One-DM/test.py` and `trainer/trainer.py`: output latent width is
  `text_ref.shape[1] * 32 // 8`, so **every token gets a 32 px slot**.
- `train_finetune.py` loads an English OCR checkpoint (`vae_HTR138.pth`) for its CTC loss.
- `test.py` defaults to `runwayml/stable-diffusion-v1-5` for the VAE; check it still downloads.

**Why:** the brief (§2) assumes a rendered `text_ref` line, so Thai stacking would need no encoder
change. It does: one token per codepoint would give each tone mark its own width slot, and Thai
phrases contain spaces, which the label parser splits on.

**How to apply:** tokenize by Thai cluster and render each cluster's glyph with HarfBuzz; decide the
glyph size (16×16 may not hold three levels) before training. Unverified: nothing has been run.
