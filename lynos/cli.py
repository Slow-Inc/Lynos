"""lynos template | learn | write"""

import argparse
import sys
from pathlib import Path

from lynos.hand import DEFAULT_FONT, ROOT, learn, make_template
from lynos.page import compose, save_pages

TEMPLATE = ROOT / "data" / "template.pdf"
HAND = ROOT / "data" / "my_handwriting.npz"


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="lynos", description="Thai text in your handwriting")
    commands = parser.add_subparsers(dest="command", required=True)

    template = commands.add_parser("template", help="make the PDF you write on")
    template.add_argument("-o", "--out", type=Path, default=TEMPLATE)
    template.add_argument("--latin", action="store_true", help="also ask for a-z and A-Z")

    study = commands.add_parser("learn", help="read filled templates")
    study.add_argument("pdfs", nargs="+", type=Path, help="more copies give more variation")
    study.add_argument("-o", "--out", type=Path, default=HAND)

    write = commands.add_parser("write", help="turn text into handwritten pages")
    write.add_argument("text", nargs="?", help="Thai text; or use --file")
    write.add_argument("--file", type=Path, help="UTF-8 text file")
    write.add_argument("-o", "--out", type=Path, default=ROOT / "outputs" / "page.pdf")
    write.add_argument("--hand", type=Path, help=f"default: {HAND} if it exists")
    write.add_argument("--font", type=Path, help="use a handwriting font instead of samples")
    write.add_argument("--size", type=int, default=56, help="letter size in pixels at 200 dpi")
    write.add_argument("--lined", action="store_true")
    write.add_argument("--ink", default="19235a", help="ink colour, RRGGBB")
    write.add_argument("--seed", type=int, default=0)

    args = parser.parse_args(argv)
    if args.command == "write" and (args.text is None) == (args.file is None):
        parser.error("give either the text or --file")
    return args


def main(argv: list[str] | None = None) -> None:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    args = parse_args(argv)
    try:
        run(args)
    except (ValueError, OSError) as error:
        sys.exit(f"lynos: {error}")


def run(args: argparse.Namespace) -> None:
    if args.command == "template":
        pages = make_template(args.out, args.latin)
        print(f"{pages} pages -> {args.out}\nWrite over it on a tablet, then: lynos learn <pdf>")
    elif args.command == "learn":
        counts = learn(args.pdfs, args.out)
        print(f"learned {len(counts)} characters -> {args.out}")
    else:
        text = args.text if args.file is None else args.file.read_text("utf-8-sig")
        hand = None if args.font else args.hand or (HAND if HAND.exists() else None)
        if hand is None and not args.font:
            print("no handwriting learned yet: using the built-in handwriting font")
        pages = compose(
            text,
            hand_path=hand,
            font_path=args.font or DEFAULT_FONT,
            size=args.size,
            lined=args.lined,
            color=tuple(bytes.fromhex(args.ink)),
            seed=args.seed,
        )
        for path in save_pages(pages, args.out):
            print(path)
