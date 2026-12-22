"""Segment Japanese spellings and surface readings before arithmetic parsing."""

from __future__ import annotations

from functools import cache
from typing import Iterator

from int2ja import CONTEXTS, Selection, realise
from int2ja.int2ja import LARGE_UNITS, LEXICON, MINUS

from .expressions import Atom, Expr
from .japanese import analyse


def _forms():
    # Keep the two sides of a changed boundary separate. E.g. ろっ still
    # supplies 6 and ぴゃく still supplies a scale. Re-realisation will check
    # whether each variant is licensed by its actual neighbours.
    kana = {word.kana: n for n, word in LEXICON.items()}
    kanji = {word.kanji: n for n, word in LEXICON.items()}
    suffixes = {name: {spec.suffix.kana} for name, spec in CONTEXTS.items()}
    for n, left in LEXICON.items():
        for m, right in LEXICON.items():
            a, b = realise(Selection((left, right))).parts
            kana[a], kana[b] = n, m
        for name, spec in CONTEXTS.items():
            a, ending = realise(Selection((left, spec.suffix))).parts
            kana[a] = n
            suffixes[name].add(ending)
    for spec in CONTEXTS.values():
        kana.update({form: n for n, form in spec.final.items()})
    return kana, kanji, suffixes


_KANA, _KANJI, _SUFFIXES = _forms()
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


@cache
def _whole(name: str, kanji: bool) -> dict[str, Expr]:
    # Whole-word entries include exceptional spellings such as 十 for とお.
    entries = (analyse(n, context=name, kanji=kanji) for n in CONTEXTS[name].whole)
    return {entry.text: entry.tree for entry in entries}


def readings(text: str, contexts: tuple[str, ...],
             kanji: bool) -> Iterator[tuple[str, bool, list[Expr | int]]]:
    forms = _KANJI if kanji else _KANA
    minus = MINUS.kanji if kanji else MINUS.kana
    for name in contexts:
        if name == "number":
            for tokens in _segments(text.removeprefix(minus), forms):
                yield name, text.startswith(minus), tokens
            continue
        whole = _whole(name, kanji).get(text)
        if whole is not None:
            yield name, False, [whole]
            continue
        suffixes = (CONTEXTS[name].suffix.kanji,) if kanji else _SUFFIXES[name]
        for ending in suffixes:
            if text.endswith(ending):
                for tokens in _segments(text.removesuffix(ending), forms):
                    yield name, False, tokens
