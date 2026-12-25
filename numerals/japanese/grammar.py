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
    orthography,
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
    composition = Composition(evaluate(tree), _place(magnitude(tree)))
    return realisation.lexicalise(composition, context=context)


def lexeme_count(phrase: LexicalTree) -> int:
    """Count the expressed lexemes before sound changes."""
    return len(linearise(phrase))


def syllable_count(phrase: LexicalTree) -> int:
    """Estimate syllables within each realised numeral or counter part."""
    # Group non-initial い, う and お with the preceding syllable, including
    # both long vowels (きゅう) and sequences such as つい in ついたち.
    # A part boundary always starts a syllable, as in ひゃく + いち.
    return sum(1 + sum(kana not in "ゃゅょんっいうお" for kana in part[1:])
               for part in realise(phrase).parts)


def mora_count(phrase: LexicalTree) -> int:
    """Count morae in the realised hiragana of this grammar."""
    # Only small ゃ, ゅ and ょ share a mora with the preceding kana.
    return sum(kana not in "ゃゅょ" for kana in realise(phrase).hiragana)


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
