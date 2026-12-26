"""Reconstruct arithmetic trees from tokens and verify candidate readings."""

from collections.abc import Callable, Iterator
from dataclasses import dataclass
from typing import Generic, Optional, TypeVar, cast

from ..analysis import Analysis
from ..expressions import Add, Atom, Expr, Mul

Phrase = TypeVar("Phrase")


@dataclass(frozen=True)
class Match(Generic[Phrase]):
    phrase: Phrase
    lexemes: tuple[str, ...]
    text: str
    changes: tuple[str, ...]


# A token is either a complete subtree or a unit awaiting its coefficient.
Token = Expr | int


def _single(parts: list[Expr]) -> Optional[Expr]:
    return parts[0] if len(parts) == 1 else None


def build(tokens: list[Token], *, implicit: tuple[int, ...] = (),
          combine: Callable[[list[Expr]], Optional[Expr]] = _single) -> Optional[Expr]:
    """Split at the largest scale. The grammar combines adjacent subtrees."""
    if not tokens:
        return None
    unit = max((t for t in tokens if isinstance(t, int)), default=None)
    if unit is None:
        return combine(cast(list[Expr], tokens))

    if tokens.count(unit) != 1:
        return None
    i = tokens.index(unit)
    if i == 0 and unit in implicit:
        coefficient = Atom(1)
    else:
        coefficient = build(tokens[:i], implicit=implicit, combine=combine)
    if coefficient is None:
        return None
    product = Mul(coefficient, Atom(unit))
    if i + 1 == len(tokens):
        return product
    rest = build(tokens[i + 1:], implicit=implicit, combine=combine)
    return Add(product, rest) if rest is not None else None


def match_text(text: str, analyse: Callable[..., Analysis], tree: Expr, **options) -> Iterator[Analysis]:
    # prepare() checks shape and range. Spelling checks all the information
    # lost in tokenisation, from conjunctions to context-sensitive sound rules.
    try:
        result = analyse(tree, **options)
    except ValueError:
        return
    if result.text == text:
        yield result


def flags(value: Optional[bool], name: str) -> tuple[bool, ...]:
    if value is None:
        return False, True
    if not isinstance(value, bool):
        raise TypeError(f"{name} must be a boolean")
    return (value,)
