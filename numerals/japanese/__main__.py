"""Read Japanese numerals with python -m numerals.japanese."""

import argparse
import re
import sys
from collections.abc import Sequence
from typing import Optional

from .realisation import CONTEXTS, analyses, compose


def main(argv: Optional[Sequence[str]] = None) -> None:
    parser = argparse.ArgumentParser(description="Read integers in Japanese.")
    parser.add_argument("numbers", nargs="+", type=int, metavar="N")
    parser.add_argument("-c", "--context", choices=["number", *CONTEXTS], default="number")
    parser.add_argument("--all", action="store_true", help="show every pronunciation, default first")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("-k", "--kanji", action="store_true", help="show only the spelling")
    mode.add_argument("-b", "--both", action="store_true", help="show spelling and reading")
    mode.add_argument("-e", "--explain", action="store_true", help="show each derivation")
    # Older argparse versions mistake -1_000 for an option. Strip only valid
    # separators so malformed numbers still fail argument validation.
    if argv is None:
        argv = sys.argv[1:]
    args = parser.parse_args([
        arg.replace("_", "") if re.fullmatch(r"-\d+(?:_\d+)+", arg) else arg
        for arg in argv
    ])
    for n in args.numbers:
        try:
            for result in analyses(compose(n), context=args.context):
                if args.explain:
                    print(f"{n:,}\n{result.explain()}")
                elif args.both:
                    print(f"{result.kanji}  {result.hiragana}")
                else:
                    print(result.kanji if args.kanji else result.hiragana)
                if not args.all or args.kanji:
                    break
        except ValueError as error:
            parser.error(f"{n}: {error}")


if __name__ == "__main__":
    main()
