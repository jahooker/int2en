"""The common interface between arithmetic and language-specific realisation."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from .expressions import Expr, Neg, as_hundreds, compose, evaluate, formula


@dataclass(frozen=True)
class Analysis:
    tree: Expr
    lexemes: tuple[str, ...]
    text: str
    changes: tuple[str, ...] = ()
    kanji: Optional[str] = None
    hiragana: Optional[str] = None

    @property
    def value(self) -> int:
        return evaluate(self.tree)

    def explain(self) -> str:
        lines = [f"{self.value:,} = {formula(self.tree)}",
                 "Lexemes  " + " + ".join(self.lexemes)]
        lines.extend("Rule     " + change for change in self.changes)
        if self.kanji is not None and self.hiragana is not None:
            lines.append("Kanji    " + self.kanji)
            lines.append("Reading  " + self.hiragana)
        else:
            lines.append("Result   " + self.text)
        return "\n".join(lines)


def prepare(source: int | Expr, units: tuple[int, ...], limit: int, *,
            allow_hundreds: bool = False) -> Expr:
    """Validate explicit input without silently replacing its structure."""
    n = source if isinstance(source, int) else evaluate(source)
    if abs(n) >= limit:
        raise ValueError(f"magnitude must be below {limit:,}")
    canonical = compose(n, units)
    if isinstance(source, int):
        return canonical
    if source == canonical:
        return source
    if allow_hundreds and 1000 <= abs(n) < 10_000 and source == as_hundreds(canonical):
        return source
    raise ValueError("incompatible tree for this grammar, use regroup(tree, units) first")


def magnitude(tree: Expr) -> Expr:
    return tree.operand if isinstance(tree, Neg) else tree
