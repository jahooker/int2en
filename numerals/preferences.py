"""Rank alternatives without changing which ones a grammar licenses."""

from collections.abc import Callable, Iterable
from itertools import chain
from typing import Optional, TypeVar

from .expressions import Add, Atom, Expr, Mul, Neg

Preference = Callable[[Expr], int]
T = TypeVar("T")


def select(alternatives: Iterable[T], preference: Optional[Callable[[T], int]] = None) -> T:
    """Rank genuine choices only. Higher scores win, with ties in grammar order."""
    if preference is not None and not callable(preference):
        raise TypeError("preference must be callable")
    choices = iter(alternatives)
    try:
        first = next(choices)
    except StopIteration:
        raise ValueError("no decompositions to choose from") from None
    if preference is None:
        return first
    try:
        second = next(choices)
    except StopIteration:
        return first
    return max(chain((first, second), choices), key=preference)


def prefer_largest_unit(tree: Expr) -> int:
    """Rank by the leading unit, ignoring the sign and any remainder."""
    if isinstance(tree, Neg):
        tree = tree.operand
    if isinstance(tree, Add):
        tree = tree.left
    if isinstance(tree, Mul) and isinstance(tree.right, Atom):
        return tree.right.value
    return 1


def prefer_hundreds(tree: Expr) -> int:
    """Favour a leading unit of one hundred whenever the grammar offers it."""
    return int(prefer_largest_unit(tree) == 100)
