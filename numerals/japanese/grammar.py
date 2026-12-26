"""Reuse the Japanese counter lexicon and phonological rules on shared trees."""

from __future__ import annotations

from collections.abc import Iterator

from .._validation import check_magnitude
from ..analysis import JapaneseAnalysis
from ..expressions import Add, Atom, Expr, Mul, Neg, compose, evaluate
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
    composition = Composition(evaluate(tree), _place(tree.operand if isinstance(tree, Neg) else tree))
    return realisation.lexicalise(composition, context=context)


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


def analyse_tree(tree: Expr, *, context: str, kanji: bool) -> JapaneseAnalysis:
    """Realise a selected tree in its counter context, retaining both scripts."""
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
