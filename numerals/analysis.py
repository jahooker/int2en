"""The common interface between arithmetic and language-specific realisation."""

from __future__ import annotations

from collections.abc import Callable, Iterator
from dataclasses import dataclass
from typing import TYPE_CHECKING, Optional

from .expressions import Expr, evaluate, formula
from .preferences import Preference, select

if TYPE_CHECKING:
    from . import english, japanese, spanish


@dataclass(frozen=True)
class Analysis:
    tree: Expr
    lexemes: tuple[str, ...]
    text: str
    changes: tuple[str, ...] = ()

    @property
    def value(self) -> int:
        return evaluate(self.tree)

    def explain(self) -> str:
        lines = [f"{self.value:,} = {formula(self.tree)}",
                 "Lexemes  " + " + ".join(self.lexemes)]
        lines.extend("Rule     " + change for change in self.changes)
        lines.extend(self._result_lines())
        return "\n".join(lines)

    def _result_lines(self) -> tuple[str, ...]:
        return ("Result   " + self.text,)


@dataclass(frozen=True, kw_only=True)
class EnglishAnalysis(Analysis):
    lexical_tree: english.LexicalTree


@dataclass(frozen=True, kw_only=True)
class SpanishAnalysis(Analysis):
    lexical_tree: spanish.LexicalTree


@dataclass(frozen=True, kw_only=True)
class JapaneseAnalysis(Analysis):
    kanji: str
    hiragana: str
    lexical_tree: japanese.LexicalTree

    def _result_lines(self) -> tuple[str, ...]:
        return "Kanji    " + self.kanji, "Reading  " + self.hiragana


def prepare(source: int | Expr, decompositions: Callable[[int], Iterator[Expr]],
            preference: Optional[Preference]) -> Expr:
    """Choose for an integer, or validate an explicit tree without reselecting it."""
    if isinstance(source, int):
        return select(decompositions(source), preference)
    if source in decompositions(evaluate(source)):
        return source
    raise ValueError("incompatible tree for this grammar, use regroup(tree, units) first")
