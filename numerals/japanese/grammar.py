"""Reuse the Japanese counter lexicon and phonological rules on shared trees."""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass

from ..analysis import Analysis, check_magnitude, magnitude
from ..expressions import Add, Atom, Expr, Mul, compose, evaluate
from . import realisation
from .realisation import (
    LIMIT,
    UNITS,
    Composition,
    LexicalTree,
    Place,
    linearise,
    realise,
)

JA = tuple(sorted(UNITS))


@dataclass(frozen=True, kw_only=True)
class JapaneseAnalysis(Analysis):
    kanji: str
    hiragana: str
    lexical_tree: LexicalTree

    def _result_lines(self) -> tuple[str, ...]:
        return "Kanji    " + self.kanji, "Reading  " + self.hiragana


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
    return realisation.lexicalise(_composition(tree), context=context)


def _composition(tree: Expr) -> Composition:
    return Composition(evaluate(tree), _place(magnitude(tree)))


def lexeme_count(phrase: LexicalTree) -> int:
    """Count the expressed lexemes before sound changes."""
    return len(linearise(phrase))


def syllable_count(phrase: LexicalTree) -> int:
    """Count syllables within each realised numeral or counter part."""
    # Within this vocabulary, small glides, ん, っ and vowel extensions
    # belong to the preceding syllable. Initial vowels start a new part,
    # e.g. the お in じゅう + おく.
    return sum(1 + sum(kana not in "ゃゅょんっいうお" for kana in part[1:])
               for part in realise(phrase).parts)


def fewest_lexemes(tree: Expr | LexicalTree) -> int:
    return -lexeme_count(lexicalise(tree) if isinstance(tree, Expr) else tree)


def fewest_syllables(tree: Expr | LexicalTree) -> int:
    return -syllable_count(lexicalise(tree) if isinstance(tree, Expr) else tree)


def analyses(tree: Expr, *, context: str, kanji: bool) -> Iterator[JapaneseAnalysis]:
    """Realise each pronunciation of a selected tree, retaining both scripts."""
    for result in realisation.analyses(_composition(tree), context=context):
        selection = result.selection
        notes = (selection.note,) if selection.note else ()
        changes = notes + tuple(map(str, result.surface.changes))
        spelling, reading = result.kanji, result.hiragana
        yield JapaneseAnalysis(tree, tuple(w.kana for w in selection.words),
                               spelling if kanji else reading, changes,
                               kanji=spelling, hiragana=reading, lexical_tree=result.lexical_tree)


def analyse_tree(tree: Expr, *, context: str, kanji: bool) -> JapaneseAnalysis:
    """Realise the default pronunciation of a selected tree."""
    return next(analyses(tree, context=context, kanji=kanji))
