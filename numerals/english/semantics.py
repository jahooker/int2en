"""Interpret English cardinal constituents under a choice of scale."""

from collections.abc import Mapping

from ..expressions import Add, Atom, Expr, Half, Mul, Neg, compose, evaluate
from .lexicon import (
    CARDINAL_WORDS,
    DIGIT_WORDS,
    DOZEN,
    GROSS,
    GROUP_HEADS,
    MYRIAD,
    SCORE,
    TEEN_WORDS,
    TENS_WORDS,
    VALUES,
    A,
    Lexeme,
)
from .scales import Scale, ShortScale, check_scale
from .syntax import (
    Cardinal,
    HalfPhrase,
    NegativePhrase,
    NumeralPhrase,
    PostposedHalfPhrase,
    SequencePhrase,
    TensCompound,
)

# Keep the shared decimal notation for a lexical atom such as ELEVEN.
# This internal bracketing says nothing about its English constituents.
DIGITS = dict(enumerate(DIGIT_WORDS))
TEENS = dict(enumerate(TEEN_WORDS))
TENS = dict(enumerate(TENS_WORDS, start=2))
_MEANINGS = {word: compose(value, (10,)) for word, value in VALUES.items()}
LEXICON = {_MEANINGS[word]: word for word in CARDINAL_WORDS}
SCALE = {n: Lexeme(name) for n, name in ShortScale.vocabulary().items()}
EN = (10, *sorted(SCALE))
_GROUP_SIZES = {word: n for n, word in GROUP_HEADS.items()}
DOZEN_SIZE = _GROUP_SIZES[DOZEN]
SCORE_SIZE = _GROUP_SIZES[SCORE]
GROSS_SIZE = _GROUP_SIZES[GROSS]
MYRIAD_SIZE = _GROUP_SIZES[MYRIAD]
_UNITS = {word: n for n, word in SCALE.items()}


def scale_heads(scale: type[Scale]) -> dict[int, Lexeme]:
    """Give generation and interpretation the same unambiguous scale inventory."""
    check_scale(scale)
    if scale is ShortScale:
        return SCALE
    heads = {}
    seen = set()
    for n, name in scale.vocabulary().items():
        if type(n) is not int or n <= 1:
            raise ValueError(f"invalid scale unit {n!r}")
        head = Lexeme(name)
        if head in _GROUP_SIZES and n != _GROUP_SIZES[head]:
            raise ValueError(f"a {name} must denote {_GROUP_SIZES[head]}")
        if head in seen:
            raise ValueError(f"ambiguous scale head {name!r}")
        seen.add(head)
        heads[n] = head
    return heads


def interpret(phrase: Cardinal, *, scale: type[Scale] = ShortScale) -> Expr:
    """Project a phrase onto the arithmetic expressions shared by the languages."""
    heads = scale_heads(scale)
    units = _UNITS if scale is ShortScale else {head: n for n, head in heads.items()}
    return _interpret(phrase, units)


def _unit(head: Lexeme, units: Mapping[Lexeme, int]) -> Atom:
    if head in _GROUP_SIZES:
        return Atom(_GROUP_SIZES[head])
    if head not in units:
        raise ValueError(f"unknown scale head {head.lemma!r}")
    return Atom(units[head])


def _interpret(phrase: Cardinal, units: Mapping[Lexeme, int]) -> Expr:
    match phrase:
        case Lexeme():
            if phrase not in _MEANINGS:
                raise ValueError(f"no independent cardinal meaning for {phrase.lemma!r}")
            return _MEANINGS[phrase]
        case TensCompound(tens, ones):
            return Add(_MEANINGS[tens], _MEANINGS[ones])
        case PostposedHalfPhrase(whole):
            return Add(_interpret(whole, units), Half(_unit(whole.head, units)))
        case HalfPhrase(head, whole):
            unit = _unit(head, units)
            if whole is None:
                return Half(unit)
            return Add(Mul(_interpret(whole, units), unit), Half(unit))
        case NumeralPhrase(coefficient, head, tail):
            count = Atom(1) if coefficient == A else _interpret(coefficient, units)
            product = Mul(count, _unit(head, units))
            return product if tail is None else Add(product, _interpret(tail, units))
        case NegativePhrase(_, complement):
            return Neg(_interpret(complement, units))
        case SequencePhrase():
            raise ValueError("a sequence has no single cardinal denotation")
        case _:
            raise TypeError("expected an English cardinal phrase")


def denote(phrase: Cardinal, *, scale: type[Scale] = ShortScale) -> int:
    """Return the integer denoted by a cardinal phrase."""
    return evaluate(interpret(phrase, scale=scale))
