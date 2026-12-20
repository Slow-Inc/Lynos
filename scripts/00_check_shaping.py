"""Render the brief's stacked-mark words to a PNG so a person can look at them."""

import argparse
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).parents[1]
sys.path.insert(0, str(ROOT))

from lynos.shaping import render_text

WORDS = ["ที่", "น้ำ", "กึ่ง", "ผู้หญิง", "เก้าอี้", "ปิ่น", "ฟ้า", "ญี่ปุ่น", "ฎุ"]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--font", type=Path, default=ROOT / "assets/fonts/Sarabun-Regular.ttf")
    parser.add_argument("--out", type=Path, default=ROOT / "outputs/shaping_check.png")
    args = parser.parse_args()

    images = [render_text(word, args.font, 64) for word in WORDS]
    sheet = Image.new("L", (max(i.width for i in images), sum(i.height for i in images)), 255)
    top = 0
    for image in images:
        sheet.paste(image, (0, top))
        top += image.height
    args.out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(args.out)
    print(args.out)


if __name__ == "__main__":
    main()
