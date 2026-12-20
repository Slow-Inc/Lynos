"""Turn digital note exports into One-DM training data.

Run once with --sheets to look at the words, list wrong ones in --review, run again.
A review line is `<id> -` to drop a word or `<id> <right label>` to fix it.
"""

import argparse
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from lynos.notes import clean_label, export_dataset, read_words, render

FONT = Path(__file__).parents[1] / "assets" / "fonts" / "Sarabun-Regular.ttf"
COLUMNS, ROWS = 6, 14


def contact_sheets(named, folder: Path) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    font = ImageFont.truetype(str(FONT), 20)
    per_sheet = COLUMNS * ROWS
    for start in range(0, len(named), per_sheet):
        sheet = Image.new("L", (COLUMNS * 300, ROWS * 100), 255)
        draw = ImageDraw.Draw(sheet)
        for k, (name, label, strokes) in enumerate(named[start : start + per_sheet]):
            x, y = (k % COLUMNS) * 300, (k // COLUMNS) * 100
            word = render(strokes)
            word.thumbnail((290, 64))
            sheet.paste(word, (x + 5, y + 4))
            draw.text((x + 5, y + 70), f"{start + k}: {label}", fill=90, font=font)
            draw.rectangle([x, y, x + 299, y + 99], outline=200)
        sheet.save(folder / f"sheet{start // per_sheet:02}.png")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdfs", type=Path, help="folder of note exports")
    parser.add_argument("--out", type=Path, default=Path("data/onedm"))
    parser.add_argument("--review", type=Path, help="corrections, one `<id> <label or ->` per line")
    parser.add_argument("--sheets", type=Path, help="only draw the words for checking")
    parser.add_argument("--skip-first-page", action="store_true", help="leave out cover pages")
    args = parser.parse_args()

    named = []
    for number, pdf in enumerate(sorted(args.pdfs.glob("*.pdf")), start=1):
        words = read_words(pdf, skip_pages={1} if args.skip_first_page else frozenset())
        for index, word in enumerate(words):
            if label := clean_label(word.label):
                named.append((f"d{number}p{word.line[0]:02}w{index:04}", label, word.strokes))
    if args.sheets:
        contact_sheets(named, args.sheets)
        (args.sheets / "ids.txt").write_text(
            "".join(f"{i} {name} {label}\n" for i, (name, label, _) in enumerate(named)),
            encoding="utf-8",
        )
        print(f"{len(named)} words -> {args.sheets}")
        return
    if args.review:
        rows = args.review.read_text(encoding="utf-8").splitlines()
        fixes = dict(row.split() for row in rows if row.strip())
        named = [
            (name, fixes.get(name, label), strokes)
            for name, label, strokes in named
            if fixes.get(name) != "-"
        ]
    print(f"{export_dataset(named, args.out)} -> {args.out}")


if __name__ == "__main__":
    main()
