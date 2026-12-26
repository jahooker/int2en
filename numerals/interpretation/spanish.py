"""Interpret a Spanish constituent under the same scale used to generate it."""

from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING

from ..analysis import SpanishAnalysis
from ..expressions import Add, Atom, Expr, Mul, Neg, compose, evaluate
from ..spanish.lexicon import CARDINALS, HUNDREDS, Lexeme
from ..spanish.scales import ES, SCALE, Scale, inventory
from ..spanish.syntax import LexicalTree, NegativePhrase, NumeralPhrase, TensCompound

if TYPE_CHECKING:
    from ..parsing.recognition import Match

# A decimal expression for veintiuno does not give it two Spanish constituents.
_MEANINGS = {word: compose(n, ES) for n, word in CARDINALS.items()}
LEXICON = {tree: word for word, tree in _MEANINGS.items()}
_UNITS = {word: unit for unit, word in SCALE.items()}


def interpret(phrase: LexicalTree, *, scale: type[Scale] | Mapping[int, Lexeme] = Scale) -> Expr:
    heads = inventory(scale)
    units = _UNITS if heads is SCALE else {word: unit for unit, word in heads.items()}

    def read(part: LexicalTree) -> Expr:
        match part:
            case Lexeme():
                if part not in _MEANINGS:
                    raise ValueError(f"no independent cardinal meaning for {part.lemma!r}")
                return _MEANINGS[part]
            case TensCompound(tens, ones):
                return Add(read(tens), read(ones))
            case NumeralPhrase(pre_head, head, post_head):
                if head in HUNDREDS:
                    base = read(head)
                else:
                    if head not in units:
                        raise ValueError(f"unknown scale head {head.lemma!r}")
                    count = Atom(1) if pre_head is None else read(pre_head)
                    base = Mul(count, Atom(units[head]))
                return base if post_head is None else Add(base, read(post_head))
            case NegativePhrase(_, complement):
                return Neg(read(complement))
            case _:
                raise TypeError("expected a Spanish cardinal phrase")

    return read(phrase)


def denote(phrase: LexicalTree, *, scale: type[Scale] | Mapping[int, Lexeme] = Scale) -> int:
    return evaluate(interpret(phrase, scale=scale))


def analyse_match(match: Match[LexicalTree]) -> SpanishAnalysis:
    return SpanishAnalysis(interpret(match.phrase), match.lexemes, match.text, match.changes,
                           lexical_tree=match.phrase)
