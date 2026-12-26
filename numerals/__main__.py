"""Compare the three languages, or select one for language-specific options."""

import argparse
import re
import sys
from collections.abc import Mapping
from importlib import import_module

from ._cli import Arguments, Converter, Options
from ._languages import LANGUAGES
from .generation import analyse

_CLI = {code: import_module(".cli", lang.__name__) for code, lang in LANGUAGES.items()}


def _configure(args: Arguments, parser: argparse.ArgumentParser,
               actions: Mapping[str, tuple[argparse.Action, ...]]) -> tuple[Converter, Options]:
    """Check ownership of flags before interpreting the selected language's input."""
    if args.parse and not args.language:
        parser.error("--parse requires a language selected with -l")
    for code, flags in actions.items():
        if code != args.language and any(getattr(args, flag.dest) for flag in flags):
            parser.error(f"select -l {code} to use its language-specific options")
    if not args.language:
        if args.context:
            parser.error("--context requires a language selected with -l")
        return int, {}

    cli = _CLI[args.language]
    if args.context and args.context not in cli.contexts():
        parser.error(f"unsupported context {args.context!r} for {args.language}")
    try:
        convert, options = cli.configure(args)
    except ValueError as error:
        parser.error(str(error))
    # An absent switch must leave the corresponding reading available.
    return convert, {key: value for key, value in options.items() if value}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("numbers", metavar="N", nargs="+",
                        help="integers, digit strings, or quoted numeral expressions with --parse")
    parser.add_argument("--parse", action="store_true",
                        help="recover values and trees in the selected language")
    parser.add_argument("-l", "--language", choices=tuple(LANGUAGES))
    parser.add_argument("-e", "--explain", action="store_true")
    contexts = dict.fromkeys(c for cli in _CLI.values() for c in cli.contexts())
    parser.add_argument("--context", choices=tuple(contexts), help="reading context in the selected language")
    actions = {code: cli.add_arguments(parser) for code, cli in _CLI.items()}
    args = parser.parse_args([
        arg.replace("_", "") if re.fullmatch(r"-\d+(?:_\d+)+", arg) else arg
        for arg in sys.argv[1:]
    ], namespace=Arguments())

    convert, options = _configure(args, parser, actions)
    if args.parse:
        from .parsing.cli import run
        return run(args, parser, options)

    languages = [args.language] if args.language else list(LANGUAGES)
    try:
        numbers = [convert(raw) for raw in args.numbers]
    except ValueError as error:
        parser.error(str(error))
    for n in numbers:
        try:
            results = {lang: analyse(n, lang, preference=args.preference, **options) for lang in languages}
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
