"""The constituents of Spanish cardinals, before agreement and inflection."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from .lexicon import CARDINALS, HUNDREDS, MIL, MINUS, NEGATIVO, ONE, ZERO, Lexeme

_TENS = {CARDINALS[n] for n in range(30, 100, 10)}
_UNITS = {CARDINALS[n] for n in range(1, 10)}


@dataclass(frozen=True)
class TensCompound:
    """The two lexemes in 'treinta y uno'. 'Veintiuno' is a single lexeme."""

    tens: Lexeme
    units: Lexeme

    def __post_init__(self):
        if self.tens not in _TENS or self.units not in _UNITS:
            raise ValueError("expected a tens word from treinta onwards and a nonzero digit")


@dataclass(frozen=True)
class NumeralPhrase:
    """Bare mil and lexical hundreds such as quinientos have no pre-head dependent."""

    pre_head: Optional[UnsignedNumeral]
    head: Lexeme
    post_head: Optional[UnsignedNumeral] = None

    def __post_init__(self):
        if self.head in HUNDREDS:
            if self.pre_head is not None or self.post_head is None:
                raise ValueError("a lexical hundred takes only a post-head dependent")
            if isinstance(self.post_head, NumeralPhrase) or self.post_head in HUNDREDS:
                raise ValueError("expected a post-head dependent below one hundred")
        elif self.head == MIL:
            if self.pre_head == ONE:
                raise ValueError("mil omits uno")
        elif self.head in CARDINALS.values() or self.pre_head is None:
            raise ValueError("expected a scale noun with a pre-head dependent")
        if self.pre_head == ZERO or self.post_head == ZERO:
            raise ValueError("zero can only stand alone")


UnsignedNumeral = Lexeme | TensCompound | NumeralPhrase


@dataclass(frozen=True)
class NegativePhrase:
    marker: Lexeme
    complement: UnsignedNumeral

    def __post_init__(self):
        if self.marker not in (MINUS, NEGATIVO) or self.complement == ZERO:
            raise ValueError("expected a negative marker and a nonzero numeral")


LexicalTree = UnsignedNumeral | NegativePhrase
