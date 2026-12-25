"""Spanish scale and sign preferences with per-utterance agreement."""

from dataclasses import dataclass
from functools import partial
from typing import Optional

from ..analysis import prepare
from ..expressions import Expr
from ..preferences import Preference
from .grammar import (
    GENDERS,
    MINUS,
    NEGATIVO,
    SCALE,
    SpanishAnalysis,
    analyse_tree,
    decompositions,
    fewest_lexemes,
    fewest_syllables,
    scale_lexemes,
)
from .scales import Scale


@dataclass(frozen=True, kw_only=True)
class Writer:
    """Keep scale and sign choices while the noun determines agreement."""

    scale: type[Scale] = Scale
    millardo: Optional[bool] = None
    preference: Optional[Preference] = None
    menos_or_negativo: str = "menos"

    def __post_init__(self):
        if not isinstance(self.scale, type) or not issubclass(self.scale, Scale):
            raise TypeError("scale must be a Spanish scale class")
        if self.millardo is not None and not isinstance(self.millardo, bool):
            raise TypeError("millardo must be a boolean")
        if self.preference is not None and not callable(self.preference):
            raise TypeError("preference must be callable")
        if self.menos_or_negativo not in ("menos", "negativo"):
            raise ValueError("menos_or_negativo must be menos or negativo")

    def analyse(self, source: int | Expr, *, gender: str = "standalone") -> SpanishAnalysis:
        if gender not in GENDERS:
            raise ValueError("gender must be standalone, masculine or feminine")
        heads = SCALE if self.scale is Scale else scale_lexemes(self.scale)
        trees = partial(decompositions, millardo=self.millardo, scale=heads)
        marker = MINUS if self.menos_or_negativo == "menos" else NEGATIVO
        preference = self.preference
        if preference is fewest_lexemes:
            preference = partial(fewest_lexemes, scale=heads)
        elif preference is fewest_syllables:
            preference = partial(fewest_syllables, scale=heads, gender=gender, negative=marker)
        tree = prepare(source, trees, preference)
        return analyse_tree(tree, gender=gender, negative=marker, scale=heads)

    def spell(self, source: int | Expr, *, gender: str = "standalone") -> str:
        return self.analyse(source, gender=gender).text


def analyse(source: int | Expr, *, gender: str = "standalone", millardo: Optional[bool] = None,
            preference: Optional[Preference] = None, menos_or_negativo: str = "menos") -> SpanishAnalysis:
    """Analyse one cardinal with the requested agreement, scale and sign."""
    writer = Writer(millardo=millardo, preference=preference, menos_or_negativo=menos_or_negativo)
    return writer.analyse(source, gender=gender)


def spell(source: int | Expr, *, gender: str = "standalone", millardo: Optional[bool] = None,
          preference: Optional[Preference] = None, menos_or_negativo: str = "menos") -> str:
    """Write a Spanish cardinal with the requested agreement, scale and sign."""
    return analyse(source, gender=gender, millardo=millardo, preference=preference,
                   menos_or_negativo=menos_or_negativo).text
