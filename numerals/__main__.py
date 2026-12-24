"""Compare the three languages, or select one for language-specific options."""

import argparse
import re
import sys

from . import EN, analyse, as_hundreds, compose, evaluate, formula, parse_all, parse_all_readings
from .japanese import CONTEXTS
from .reading import describe


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("numbers", metavar="N", nargs="+",
                        help="integers, digit strings, or quoted numeral expressions with --parse")
    parser.add_argument("--parse", action="store_true",
                        help="recover values and trees in the selected language")
    parser.add_argument("-l", "--language", choices=("en", "es", "ja"))
    parser.add_argument("-e", "--explain", action="store_true")
    parser.add_argument("--context", choices=["number", "digits", "pairs", "year", *CONTEXTS],
                        help="English digits, pairs or year, or a Japanese counter context")
    en = parser.add_argument_group("English (-l en)")
    en.add_argument("--ordinal", action="store_true")
    en.add_argument("--inverted", action="store_true", help="one and twenty")
    en.add_argument("--hundreds", action="store_true", help="fifteen hundred")
    es = parser.add_argument_group("Spanish (-l es)")
    es.add_argument("--gender", choices=("standalone", "masculine", "feminine"))
    es.add_argument("--millardo", action="store_true", help="use millardo for 10⁹")
    ja = parser.add_argument_group("Japanese (-l ja)")
    ja.add_argument("--kanji", action="store_true")
    args = parser.parse_args([
        arg.replace("_", "") if re.fullmatch(r"-\d+(?:_\d+)+", arg) else arg
        for arg in sys.argv[1:]
    ])

    options = {
        "en": {"ordinal": args.ordinal, "inverted": args.inverted},
        "es": {"gender": args.gender, "millardo": args.millardo},
        "ja": {"kanji": args.kanji},
    }
    preserve_digits = args.context in ("digits", "pairs", "year")
    if preserve_digits:
        if args.language != "en" or args.hundreds or args.ordinal or args.inverted:
            parser.error("digits, pairs and year require -l en without --hundreds, --ordinal or --inverted")
        options["en"]["context"] = args.context
    elif args.context and not (args.context == "number" and args.language == "en"):
        options["ja"]["context"] = args.context
    for lang, settings in options.items():
        if args.language != lang and (any(settings.values()) or (lang == "en" and args.hundreds)):
            parser.error(f"select -l {lang} to use its language-specific options")
    if args.parse:
        if not args.language:
            parser.error("--parse requires -l en, -l es or -l ja")
        if args.hundreds:
            parser.error("--hundreds is for generation only")
        # An absent switch must leave the corresponding reading available.
        filters = {k: v for k, v in options[args.language].items() if v}
        lookup = parse_all_readings if preserve_digits else parse_all
        for text in args.numbers:
            try:
                matches = lookup(text, args.language, **filters)
            except ValueError as error:
                parser.error(str(error))
            if not matches:
                parser.error(f"invalid {args.language} numeral: {text!r}")
            if args.explain:
                for result in matches:
                    print(f"{args.language}  {result.explain()}\n")
            elif preserve_digits:
                for result in matches:
                    print(f"{result.digits} = {describe(result.reading)}")
            else:
                for tree in dict.fromkeys(a.tree for a in matches):
                    print(f"{evaluate(tree)} = {formula(tree)}")
        return

    languages = [args.language] if args.language else list(options)
    try:
        numbers = args.numbers if preserve_digits else [int(raw) for raw in args.numbers]
    except ValueError as error:
        parser.error(str(error))
    for n in numbers:
        try:
            source = as_hundreds(compose(n, EN)) if args.hundreds else n
            results = {}
            for lang in languages:
                kwargs = {k: v for k, v in options[lang].items() if v is not None}
                results[lang] = analyse(source, lang, **kwargs)
        except ValueError as error:
            parser.error(f"{n}: {error}")
        for lang, result in results.items():
            if args.explain:
                print(f"{lang}  {result.explain()}\n")
            elif args.language:
                print(result.text)
            else:
                print(f"{n:,}  {lang}  {result.text}")


if __name__ == "__main__":
    main()
