# Lynos

Thai handwritten text generation that learns a person's handwriting style from their own PDFs.
Built on [One-DM](https://github.com/dailenson/One-DM) (ECCV 2024, MIT), vendored in `third_party/One-DM/`.

ระบบสร้างภาพข้อความภาษาไทยเป็นลายมือ โดยเรียนสไตล์จาก PDF ลายมือของผู้ใช้เอง

## ใช้งาน

ต้องมี [uv](https://docs.astral.sh/uv/) และรันในโฟลเดอร์นี้

```powershell
# 1. สร้างแม่แบบ → data/template.pdf
uv run lynos template

# 2. เปิด PDF บนแท็บเล็ต (GoodNotes, Notability ฯลฯ) เขียนทับตัวสีเทาด้วยหมึกเข้ม
#    แล้ว export เป็น PDF ขนาดเดิม

# 3. ให้โปรแกรมเรียนลายมือ (ใส่หลายไฟล์ได้ ลายมือจะดูไม่ซ้ำกัน)
uv run lynos learn data/filled.pdf

# 4. เขียนข้อความ → outputs/page.pdf
uv run lynos write "สวัสดีครับ วันนี้อากาศดีมาก" --lined
uv run lynos write --file essay.txt -o outputs/essay.pdf
```

ยังไม่ได้เขียนแม่แบบก็ลองขั้นที่ 4 ได้เลย จะใช้ฟอนต์ลายมือ Mali แทน
ตัวเลือก: `--size 64` (ตัวใหญ่ขึ้น), `--ink 000000` (สีหมึก), `--seed 2` (สุ่มจังหวะใหม่)

**ข้อจำกัด:** เป็นการประกอบตัวอักษรจากลายมือจริง ยังไม่ใช่โมเดล AI: ตัวเดียวกันหน้าตาซ้ำ
เส้นไม่ต่อกัน และรองรับเฉพาะแม่แบบที่เขียนบนแท็บเล็ต (กระดาษสแกนยังไม่รองรับ)
ส่วนโมเดล One-DM ยังเป็นงานค้าง ดู [`docs/OPEN-WORK-LEDGER.md`](docs/OPEN-WORK-LEDGER.md)

## ทำ dataset ให้โมเดล One-DM จากโน้ตดิจิทัล

ใช้ PDF ที่ export จากแอปจดโน้ตซึ่งเก็บเส้นปากกาแบบ vector และมีข้อความ OCR ซ่อนอยู่ (ภาษาอังกฤษ)

```powershell
# 1. วาดแผ่นตรวจคำ
uv run python scripts/02_notes_to_dataset.py <โฟลเดอร์ PDF> --skip-first-page --sheets outputs/sheets
# 2. เขียนคำที่ผิดลง data/review.txt (`<id> -` คือทิ้ง, `<id> <คำที่ถูก>` คือแก้)
#    <id> คือรหัสใต้คำในแผ่นตรวจ เช่น d1p02w0003
# 3. สร้าง dataset → data/onedm/
uv run python scripts/02_notes_to_dataset.py <โฟลเดอร์ PDF> --skip-first-page --review data/review.txt
```

เลข `d1`, `d2` ใน id เรียงตามชื่อไฟล์ ถ้าเพิ่ม PDF ใหม่ให้ตั้งชื่อให้เรียงต่อท้าย ไม่เช่นนั้นคำแก้เดิมจะชี้ผิดคำ

One-DM ยังต้องใช้ `unifont.pickle` จาก dataset ของต้นฉบับ วางไว้ใน `data/onedm/`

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

## Use

```sh
# look at this image: stacked vowels and tone marks must not collide
uv run python scripts/00_check_shaping.py

# PDFs in data/raw_pdfs/ -> one crop per written line in data/user_crops/
uv run python scripts/01_pdf_to_crops.py --clean-mode tablet   # or: scan
```

`scan` removes straight ruled lines; lines on a tilted scan are not removed yet.

## Third-party

One-DM (MIT), Sarabun and Mali fonts (OFL, `assets/fonts/OFL*.txt`), PyMuPDF (AGPL-3.0 or commercial).

## Privacy

This repository is public. Handwriting PDFs, crops, labels, outputs and checkpoints belong in
`data/`, `outputs/` and `model_zoo/`, which are git-ignored. Do not force-add them.
