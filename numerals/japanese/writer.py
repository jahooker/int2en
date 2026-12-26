"""Japanese script preferences and per-utterance counter contexts."""

from dataclasses import dataclass
from typing import Optional

from ..analysis import prepare
from ..expressions import Expr
from ..preferences import Preference
from .grammar import JapaneseAnalysis, analyse_tree, analyses, decompositions


@dataclass(frozen=True, kw_only=True)
class Writer:
    """Choose a script once and supply the counter context for each numeral."""

    kanji: bool = False
    preference: Optional[Preference] = None

    def __post_init__(self):
        if not isinstance(self.kanji, bool):
            raise TypeError("kanji must be a boolean")
        if self.preference is not None and not callable(self.preference):
            raise TypeError("preference must be callable")

    def analyse(self, source: int | Expr, *, context: str = "number") -> JapaneseAnalysis:
        tree = prepare(source, decompositions, self.preference)
        return analyse_tree(tree, context=context, kanji=self.kanji)

    def analyse_all(self, source: int | Expr, *, context: str = "number") -> tuple[JapaneseAnalysis, ...]:
        tree = prepare(source, decompositions, self.preference)
        return tuple(analyses(tree, context=context, kanji=self.kanji))

    def spell(self, source: int | Expr, *, context: str = "number") -> str:
        return self.analyse(source, context=context).text


def analyse(source: int | Expr, *, context: str = "number", kanji: bool = False,
            preference: Optional[Preference] = None) -> JapaneseAnalysis:
    """Analyse one numeral with the requested script and counter context."""
    return Writer(kanji=kanji, preference=preference).analyse(source, context=context)


def analyse_all(source: int | Expr, *, context: str = "number", kanji: bool = False,
                preference: Optional[Preference] = None) -> tuple[JapaneseAnalysis, ...]:
    """Return every pronunciation of one numeral, default first."""
    return Writer(kanji=kanji, preference=preference).analyse_all(source, context=context)


def spell(source: int | Expr, *, context: str = "number", kanji: bool = False,
          preference: Optional[Preference] = None) -> str:
    """Return the Japanese reading in hiragana, or its spelling with kanji=True."""
    return analyse(source, context=context, kanji=kanji, preference=preference).text
