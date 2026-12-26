"""Recognise Japanese numeral readings across scripts and counter contexts."""

from collections.abc import Iterator
from typing import Optional

from ..analysis import Analysis
from ..expressions import Atom, Neg, compose
from ..parsing.recognition import Token, build, flags
from .grammar import JA
from .realisation import (
    CONTEXTS,
    LARGE_UNITS,
    LEXICON,
    MINUS,
    Context,
    Lexeme,
    realise,
    realise_all,
)
from .writer import analyse_all


def _numeral_forms():
    # Keep the two sides of a changed boundary separate. E.g. ろっ still
    # supplies 6 and ぴゃく still supplies a scale. Re-realisation will check
    # whether each variant is licensed by its actual neighbours.
    kana = {word.kana: n for n, word in LEXICON.items()}
    kanji = {word.kanji: n for n, word in LEXICON.items()}
    # Index possible initials of the final numeral, e.g. ひ, び and ぴ in 百.
    # Its other edge can independently alternate at the counter boundary.
    final = kana.copy()
    for n, left in LEXICON.items():
        for m, right in LEXICON.items():
            a, b = realise((left, right)).parts
            kana[a], kana[b] = n, m
            final[b] = m
    return kana, kanji, final


_KANA, _KANJI, _FINAL_KANA = _numeral_forms()
# Each four-digit block has at most three digit-unit pairs and one digit.
_MAX_PARTS = (len(LARGE_UNITS) + 1) * 7 + len(LARGE_UNITS)


def _segments(text: str, forms: dict[str, int],
              budget: int = _MAX_PARTS) -> Iterator[list[Token]]:
    if not text:
        yield []
        return
    if budget:
        for form, n in forms.items():
            if text.startswith(form):
                for tail in _segments(text[len(form):], forms, budget - 1):
                    yield [Atom(n) if n < 10 else n, *tail]


def _counter_readings(text: str, spec: Context) -> Iterator[list[Token]]:
    # Contexts can be added or edited after import. A whole word can share
    # its pronunciation with another whole word or a productive reading.
    for n, reading in spec.whole.items():
        if reading == text:
            yield [compose(n, JA)]

    # Only the final numeral touches the counter. Keep alternative readings
    # here so they cannot overwrite ordinary forms or affect other contexts.
    for kana, n in _FINAL_KANA.items():
        for final in spec.final_readings(n):
            left = Lexeme(LEXICON[n].kanji, final if final is not None else kana)
            for surface in realise_all((left, spec.suffix)):
                ending = surface.hiragana
                if text.endswith(ending):
                    prefix = text.removesuffix(ending)
                    for tokens in _segments(prefix, _KANA, _MAX_PARTS - 1):
                        yield [*tokens, Atom(n) if n < 10 else n]


def _readings(text: str, contexts: tuple[str, ...],
              kanji: bool) -> Iterator[tuple[str, bool, list[Token]]]:
    forms = _KANJI if kanji else _KANA
    minus = MINUS.kanji if kanji else MINUS.kana
    for name in contexts:
        if name == "number":
            for tokens in _segments(text.removeprefix(minus), forms):
                yield name, text.startswith(minus), tokens
            continue
        spec = CONTEXTS[name]
        if kanji:
            # Whole words can omit the suffix (十 for ten things). The
            # forward grammar checks the exact spelling of every candidate.
            if text.endswith(spec.suffix.kanji) or spec.whole:
                for tokens in _segments(text.removesuffix(spec.suffix.kanji), forms):
                    yield name, False, tokens
        else:
            for tokens in _counter_readings(text, spec):
                yield name, False, tokens


def candidates(text: str, *, context: Optional[str] = None,
               kanji: Optional[bool] = None) -> Iterator[Analysis]:
    contexts = ("number", *CONTEXTS)
    if context is not None:
        if not isinstance(context, str):
            raise TypeError("context must be a string")
        if context not in contexts:
            raise ValueError(f"unknown context {context!r}")
        contexts = (context,)
    for written in flags(kanji, "kanji"):
        for name, negative, tokens in _readings(text, contexts, written):
            tree = build(tokens, implicit=(10, 100, 1000))
            if tree is None:
                continue
            try:
                results = analyse_all(Neg(tree) if negative else tree, context=name, kanji=written)
            except ValueError:
                continue  # The proposed tree or its value is outside this context.
            yield from (result for result in results if result.text == text)
