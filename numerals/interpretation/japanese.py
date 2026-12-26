"""Interpret Japanese numerals, including implicit ones and whole words."""

from __future__ import annotations

from typing import TYPE_CHECKING, Optional

from ..analysis import JapaneseAnalysis, analyse_japanese
from ..expressions import Add, Atom, Expr, Mul, Neg, compose, evaluate
from ..japanese.realisation import (
    CONTEXTS,
    LEXICON,
    UNITS,
    CounterPhrase,
    Lexeme,
    LexicalTree,
    NegativePhrase,
    NumeralPhrase,
    whole_word,
)

if TYPE_CHECKING:
    from ..japanese.parsing import JapaneseMatch

JA = tuple(sorted(UNITS))
_VALUES = {word.kanji: n for n, word in LEXICON.items()}


def interpret(phrase: LexicalTree) -> Expr:
    """A counter selects a reading while preserving the numeral's value."""
    match phrase:
        case NegativePhrase(_, complement):
            return Neg(interpret(complement))
        case CounterPhrase(numeral, _):
            return interpret(numeral)
        case NumeralPhrase(pre_head, head, post_head):
            unit = _VALUES.get(head.kanji)
            if unit not in UNITS:
                raise ValueError(f"unknown Japanese scale head {head.kanji!r}")
            count = Atom(1) if pre_head is None else interpret(pre_head)
            product = Mul(count, Atom(unit))
            return product if post_head is None else Add(product, interpret(post_head))
        case Lexeme(kanji, kana):
            if kanji in _VALUES and _VALUES[kanji] < 10:
                return Atom(_VALUES[kanji])
            # Whole words are lexical entries. Match both scripts, since
            # two entries can sound alike and counters can change at runtime.
            for name, spec in CONTEXTS.items():
                for n, reading in spec.whole.items():
                    if reading == kana and whole_word(n, name) == phrase:
                        return compose(n, JA)
            raise ValueError(f"unknown Japanese cardinal {phrase!r}")
        case _:
            raise TypeError("expected a Japanese numeral")


def denote(phrase: LexicalTree) -> int:
    return evaluate(interpret(phrase))


def analyse_match(match: JapaneseMatch) -> Optional[JapaneseAnalysis]:
    tree = interpret(match.phrase)
    if isinstance(match.phrase, CounterPhrase):
        spec = CONTEXTS[match.context]
        if not 1 <= evaluate(tree) <= spec.maximum:
            return None
    return analyse_japanese(match.phrase, tree, kanji=match.kanji)
