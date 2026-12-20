"""PDF -> high-DPI pages -> one cleaned crop per written line, plus manifest.jsonl."""

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).parents[1]
sys.path.insert(0, str(ROOT))

from lynos.crops import MODES, process_pdf


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=ROOT / "data/raw_pdfs", help="PDF or folder")
    parser.add_argument("--out", type=Path, default=ROOT / "data/user_crops")
    parser.add_argument("--clean-mode", choices=MODES, default="tablet")
    parser.add_argument("--dpi", type=int, default=250)
    args = parser.parse_args()

    pdfs = sorted(args.input.glob("*.pdf")) if args.input.is_dir() else [args.input]
    if not pdfs or not pdfs[0].is_file():
        sys.exit(f"no PDF found at {args.input}")
    for pdf in pdfs:
        records = process_pdf(pdf, args.out, mode=args.clean_mode, dpi=args.dpi)
        print(f"{pdf.name}: {len(records)} line crops -> {args.out}")


if __name__ == "__main__":
    main()
