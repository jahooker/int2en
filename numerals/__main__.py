"""Compare the three languages, or select one for language-specific options."""

import argparse
import re
import sys

from int2ja import CONTEXTS

from . import EN, analyse, as_hundreds, compose


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("numbers", type=int, metavar="N", nargs="+")
    parser.add_argument("-l", "--language", choices=("en", "es", "ja"))
    parser.add_argument("-e", "--explain", action="store_true")
    en = parser.add_argument_group("English (-l en)")
    en.add_argument("--ordinal", action="store_true")
    en.add_argument("--inverted", action="store_true", help="one and twenty")
    en.add_argument("--hundreds", action="store_true", help="fifteen hundred")
    es = parser.add_argument_group("Spanish (-l es)")
    es.add_argument("--gender", choices=("masculine", "feminine"))
    es.add_argument("--millardo", action="store_true", help="use millardo for 10⁹")
    ja = parser.add_argument_group("Japanese (-l ja)")
    ja.add_argument("--kanji", action="store_true")
    ja.add_argument("--context", choices=["number", *CONTEXTS])
    args = parser.parse_args([
        arg.replace("_", "") if re.fullmatch(r"-\d+(?:_\d+)+", arg) else arg
        for arg in sys.argv[1:]
    ])

    options = {
        "en": {"ordinal": args.ordinal, "inverted": args.inverted},
        "es": {"gender": args.gender, "millardo": args.millardo},
        "ja": {"kanji": args.kanji, "context": args.context},
    }
    for lang, settings in options.items():
        if args.language != lang and (any(settings.values()) or (lang == "en" and args.hundreds)):
            parser.error(f"select -l {lang} to use its language-specific options")
    languages = [args.language] if args.language else list(options)
    for n in args.numbers:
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
