"""Segment Japanese spellings and surface readings before arithmetic parsing."""

from __future__ import annotations

from collections.abc import Iterator

from int2ja import CONTEXTS, Context, Lexeme, Selection, realise
from int2ja.int2ja import LARGE_UNITS, LEXICON, MINUS

from .expressions import Atom, Expr, compose
from .japanese import JA


def _numeral_forms():
    # Keep the two sides of a changed boundary separate. E.g. ろっ still
    # supplies 6 and ぴゃく still supplies a scale. Re-realisation will check
    # whether each variant is licensed by its actual neighbours.
    kana = {word.kana: n for n, word in LEXICON.items()}
    kanji = {word.kanji: n for n, word in LEXICON.items()}
    for n, left in LEXICON.items():
        for m, right in LEXICON.items():
            a, b = realise(Selection((left, right))).parts
            kana[a], kana[b] = n, m
    return kana, kanji


_KANA, _KANJI = _numeral_forms()
# Each four-digit block has at most three digit-unit pairs and one digit.
_MAX_PARTS = (len(LARGE_UNITS) + 1) * 7 + len(LARGE_UNITS)


def _segments(text: str, forms: dict[str, int],
              budget: int = _MAX_PARTS) -> Iterator[list[Expr | int]]:
    if not text:
        yield []
        return
    if budget:
        for form, n in forms.items():
            if text.startswith(form):
                for tail in _segments(text[len(form):], forms, budget - 1):
                    yield [Atom(n) if n < 10 else n, *tail]


def _counter_readings(text: str, spec: Context) -> Iterator[list[Expr | int]]:
    # Contexts can be added or edited after import. A whole word can share
    # its pronunciation with another whole word or a productive reading.
    for n, reading in spec.whole.items():
        if reading == text:
            yield [compose(n, JA)]

    if text.endswith(spec.suffix.kana):
        yield from _segments(text.removesuffix(spec.suffix.kana), _KANA)

    # Only the final numeral touches the counter. Keep alternative readings
    # here so they cannot overwrite ordinary forms or affect other contexts.
    for n, word in LEXICON.items():
        left = Lexeme(word.kanji, spec.final.get(n % 10, word.kana))
        stem, ending = realise(Selection((left, spec.suffix))).parts
        if stem == word.kana and ending == spec.suffix.kana:
            continue
        if text.endswith(stem + ending):
            prefix = text.removesuffix(stem + ending)
            for tokens in _segments(prefix, _KANA, _MAX_PARTS - 1):
                yield [*tokens, Atom(n) if n < 10 else n]


def readings(text: str, contexts: tuple[str, ...],
             kanji: bool) -> Iterator[tuple[str, bool, list[Expr | int]]]:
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
