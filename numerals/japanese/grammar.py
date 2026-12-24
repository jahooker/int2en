"""Reuse the Japanese counter lexicon and phonological rules on shared trees."""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass
from typing import Optional

from ..analysis import Analysis, check_magnitude, magnitude, prepare
from ..expressions import Add, Atom, Expr, Mul, compose, evaluate
from ..preferences import Preference
from . import realisation
from .realisation import (
    LIMIT,
    UNITS,
    Composition,
    LexicalTree,
    Place,
    linearise,
    orthography,
    realise,
)

JA = tuple(sorted(UNITS))


@dataclass(frozen=True, kw_only=True)
class JapaneseAnalysis(Analysis):
    lexical_tree: LexicalTree


def decompositions(n: int) -> Iterator[Expr]:
    """Japanese groups the magnitude into blocks of four digits."""
    check_magnitude(n, LIMIT)
    yield compose(n, JA)


def _place(tree: Expr) -> int | Place:
    """Translate the syntax directly, preserving every coefficient and unit."""
    match tree:
        case Atom(n):
            return n
        case Add(Mul(q, Atom(unit)), r):
            return Place(_place(q), unit, _place(r))
        case Mul(q, Atom(unit)):
            return Place(_place(q), unit, 0)
        case _:
            raise ValueError("unrecognised Japanese constituent")


def lexicalise(tree: Expr, *, context: str = "number") -> LexicalTree:
    """Select Japanese constituents directly from the shared arithmetic tree."""
    composition = Composition(evaluate(tree), _place(magnitude(tree)))
    return realisation.lexicalise(composition, context=context)


def analyse(source: int | Expr, *, context: str = "number",
            kanji: bool = False, preference: Optional[Preference] = None) -> JapaneseAnalysis:
    if not isinstance(kanji, bool):
        raise TypeError("kanji must be a boolean")
    tree = prepare(source, decompositions, preference)
    lexical_tree = lexicalise(tree, context=context)
    words = linearise(lexical_tree)
    spelling = orthography(words)
    surface = realise(words)
    notes = (lexical_tree.note,) if lexical_tree.note else ()
    changes = notes + tuple(map(str, surface.changes))
    return JapaneseAnalysis(tree, tuple(w.kana for w in words),
                            spelling if kanji else surface.hiragana,
                            changes, kanji=spelling, hiragana=surface.hiragana,
                            lexical_tree=lexical_tree)
