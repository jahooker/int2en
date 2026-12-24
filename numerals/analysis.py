"""The common interface between arithmetic and language-specific realisation."""

from __future__ import annotations

from collections.abc import Callable, Iterator
from dataclasses import dataclass
from typing import Optional

from .expressions import Expr, Neg, _integer, evaluate, formula
from .preferences import Preference, select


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


def check_magnitude(n: int, limit: int) -> None:
    _integer(n)
    if abs(n) >= limit:
        raise ValueError(f"magnitude must be below {limit:,}")


def prepare(source: int | Expr, decompositions: Callable[[int], Iterator[Expr]],
            preference: Optional[Preference]) -> Expr:
    """Choose for an integer, or validate an explicit tree without reselecting it."""
    if isinstance(source, int):
        return select(decompositions(source), preference)
    if source in decompositions(evaluate(source)):
        return source
    raise ValueError("incompatible tree for this grammar, use regroup(tree, units) first")


def magnitude(tree: Expr) -> Expr:
    return tree.operand if isinstance(tree, Neg) else tree
