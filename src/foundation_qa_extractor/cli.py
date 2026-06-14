"""Command-line interface for the Foundation Q+A extractor.

Examples
--------
    foundation-qa-extract chapter.mmd
    foundation-qa-extract chapter.mmd -o out/chapter_QA.mmd
    foundation-qa-extract ./inputs -d ./outputs        # batch a directory
"""
from __future__ import annotations

import argparse
import glob
import os
import sys

from .emitter import extract


def _process(path: str, out_path: str) -> bool:
    text, stats = extract(path)
    base = os.path.basename(path)
    if text is None:
        print(f"[skip] {base}: no SOLUTIONS region found "
              f"(add an entry to SPLIT_OVERRIDE if it is laid out differently)",
              file=sys.stderr)
        return False
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as fh:
        fh.write(text)
    print(f"[ok]   {base}: questions={stats.questions} "
          f"with-solution={stats.doublets} singlet={stats.singlets} "
          f"-> {out_path}")
    return True


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(
        prog="foundation-qa-extract",
        description="Extract Question + Solution pairs from Foundation .mmd files.",
    )
    ap.add_argument("input", help="a .mmd file or a directory of .mmd files")
    ap.add_argument("-o", "--output",
                    help="output file (single-file mode only)")
    ap.add_argument("-d", "--out-dir", default="qa_output",
                    help="output directory for batch mode (default: qa_output)")
    ap.add_argument("--suffix", default="_QA_extracted",
                    help="filename suffix for generated files")
    args = ap.parse_args(argv)

    def out_name(p):
        stem = os.path.basename(p)[:-4] if p.endswith(".mmd") else os.path.basename(p)
        return f"{stem}{args.suffix}.mmd"

    if os.path.isdir(args.input):
        files = sorted(glob.glob(os.path.join(args.input, "*.mmd")))
        if not files:
            print(f"No .mmd files in {args.input}", file=sys.stderr)
            return 1
        ok = sum(_process(f, os.path.join(args.out_dir, out_name(f))) for f in files)
        print(f"\nProcessed {ok}/{len(files)} files into {args.out_dir}/")
        return 0 if ok else 1

    if not os.path.isfile(args.input):
        print(f"Not found: {args.input}", file=sys.stderr)
        return 1
    out_path = args.output or os.path.join(args.out_dir, out_name(args.input))
    return 0 if _process(args.input, out_path) else 1


if __name__ == "__main__":
    raise SystemExit(main())
