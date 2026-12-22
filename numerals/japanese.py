"""Reuse the Japanese counter lexicon and phonological rules on shared trees."""

from __future__ import annotations

from int2ja import LIMIT, Composition, Place, lexicalise, realise
from int2ja.int2ja import UNITS

from .analysis import Analysis, magnitude, prepare
from .expressions import Add, Atom, Expr, Mul, evaluate

JA = tuple(sorted(UNITS))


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


def analyse(source: int | Expr, *, context: str = "number", kanji: bool = False) -> Analysis:
    if not isinstance(kanji, bool):
        raise TypeError("kanji must be a boolean")
    tree = prepare(source, JA, LIMIT)
    composition = Composition(evaluate(tree), _place(magnitude(tree)))
    selection = lexicalise(composition, context=context)
    surface = realise(selection)
    notes = (selection.note,) if selection.note else ()
    changes = notes + tuple(map(str, surface.changes))
    return Analysis(tree, tuple(w.kana for w in selection.words),
                    selection.kanji if kanji else surface.hiragana,
                    changes, kanji=selection.kanji, hiragana=surface.hiragana)
