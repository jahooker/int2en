"""English constituent structure. Scale inventories are supplied by the caller."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from .lexicon import (
    CARDINAL_WORDS,
    COUNTING_HEADS,
    DIGIT_WORDS,
    DOZEN,
    MINUS,
    NEGATIVE,
    NON_HEADS,
    ONE,
    SCORE,
    SCORE_REMAINDERS,
    TENS_WORDS,
    ZERO,
    A,
    Lexeme,
)


@dataclass(frozen=True)
class TensCompound:
    """e.g. "twenty one"."""

    tens: Lexeme
    units: Lexeme

    def __post_init__(self):
        if self.tens not in TENS_WORDS or self.units not in DIGIT_WORDS or self.units == ZERO:
            raise ValueError("a tens compound requires a tens word and a nonzero unit")


def _require_head(head: Lexeme) -> None:
    if not isinstance(head, Lexeme) or head in NON_HEADS:
        raise ValueError("expected a scale head")


@dataclass(frozen=True)
class HalfPhrase:
    """A unit with an optional whole part, e.g. 'half a dozen' or 'two and a half thousand'."""

    head: Lexeme
    whole: Optional[UnsignedNumeral] = None

    def __post_init__(self):
        _require_head(self.head)
        if self.whole is not None:
            _require_positive(self.whole)


@dataclass(frozen=True)
class NumeralPhrase:
    """In "five hundred and six", "five" and "six" depend on the head "hundred"."""

    pre_head: UnsignedNumeral
    head: Lexeme
    post_head: Optional[UnsignedNumeral] = None

    @classmethod
    def grouped(cls, count: UnsignedNumeral, head: Lexeme,
                post_head: Optional[UnsignedNumeral] = None) -> NumeralPhrase:
        """Use the article for a single group by default."""
        if head not in COUNTING_HEADS:
            raise ValueError("expected a counting unit")
        return cls(A if count == ONE else count, head, post_head)

    @classmethod
    def dozens(cls, count: UnsignedNumeral) -> NumeralPhrase:
        return cls.grouped(count, DOZEN)

    def __post_init__(self):
        _require_head(self.head)
        if self.head in COUNTING_HEADS:
            if self.post_head is not None and (self.head != SCORE or self.post_head not in SCORE_REMAINDERS):
                raise ValueError("only score accepts a remainder from one to nineteen")
            if self.pre_head == A:
                return
        _require_positive(self.pre_head)
        if self.post_head is not None:
            _require_positive(self.post_head)


@dataclass(frozen=True)
class PostposedHalfPhrase:
    """In 'a dozen and a half', the final half takes its unit from 'a dozen'."""

    whole: NumeralPhrase

    def __post_init__(self):
        if not isinstance(self.whole, NumeralPhrase) or self.whole.post_head is not None:
            raise ValueError("expected a whole number of units before 'and a half'")

    @property
    def head(self) -> Lexeme:
        return self.whole.head


UnsignedNumeral = Lexeme | TensCompound | NumeralPhrase | HalfPhrase | PostposedHalfPhrase


def _require_positive(part: UnsignedNumeral) -> None:
    if isinstance(part, Lexeme) and part in CARDINAL_WORDS and part != ZERO:
        return
    if not isinstance(part, (TensCompound, NumeralPhrase, HalfPhrase, PostposedHalfPhrase)):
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
