"""English constituent structure. Scale inventories are supplied by the caller."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from .lexicon import AND, CARDINAL_WORDS, DIGIT_WORDS, MINUS, NEGATIVE, OH, TENS_WORDS, ZERO, Lexeme


@dataclass(frozen=True)
class TensCompound:
    """e.g. "twenty one"."""

    tens: Lexeme
    units: Lexeme

    def __post_init__(self):
        if self.tens not in TENS_WORDS or self.units not in DIGIT_WORDS or self.units == ZERO:
            raise ValueError("a tens compound requires a tens word and a nonzero unit")


@dataclass(frozen=True)
class NumeralPhrase:
    """e.g. "five hundred and six", whose head is "hundred" and whose tail is "six"."""

    coefficient: UnsignedNumeral
    head: Lexeme
    tail: Optional[UnsignedNumeral] = None

    def __post_init__(self):
        if not isinstance(self.head, Lexeme) or self.head in (*CARDINAL_WORDS, AND, NEGATIVE, MINUS, OH):
            raise ValueError("expected a scale head")
        _require_positive(self.coefficient)
        if self.tail is not None:
            _require_positive(self.tail)


UnsignedNumeral = Lexeme | TensCompound | NumeralPhrase


def _require_positive(part: UnsignedNumeral) -> None:
    if isinstance(part, Lexeme) and part in CARDINAL_WORDS and part != ZERO:
        return
    if not isinstance(part, (TensCompound, NumeralPhrase)):
        raise ValueError("expected a nonzero unsigned numeral")


@dataclass(frozen=True)
class NegativePhrase:
    marker: Lexeme
    complement: UnsignedNumeral

    def __post_init__(self):
        if self.marker not in (NEGATIVE, MINUS):
            raise ValueError("expected a negative marker")
        _require_positive(self.complement)


@dataclass(frozen=True)
class SequencePhrase:
    parts: tuple[LexicalTree, ...]

    def __post_init__(self):
        if not isinstance(self.parts, tuple) or not self.parts:
            raise ValueError("a sequence needs a nonempty tuple of parts")
        if not all(isinstance(part, (UnsignedNumeral, SequencePhrase)) for part in self.parts):
            raise ValueError("expected unsigned numeral or sequence parts")


Cardinal = UnsignedNumeral | NegativePhrase
LexicalTree = Cardinal | SequencePhrase
