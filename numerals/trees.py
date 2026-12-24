"""Shared grammatical roles. Each grammar supplies its own recursive child types."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, replace
from typing import Generic, Optional, TypeAlias, TypeVar, Union

T = TypeVar("T")
U = TypeVar("U")
C = TypeVar("C")  # Coefficient, optionally absent in some grammars.
N = TypeVar("N")  # Permitted subtree in this position.


class Branch(Generic[T]):
    """Distinguish grammatical constructors from arbitrary leaf payloads."""


Tree: TypeAlias = Union[T, Branch[T]]


def require_child(role: str, child: object, *permitted: type) -> None:
    """A required slot accepts a leaf or one of its grammar's permitted branches."""
    if child is None:
        raise TypeError(f"{role} is required")
    if isinstance(child, Branch) and not isinstance(child, permitted):
        raise TypeError(f"{type(child).__name__} cannot occupy the {role} slot")


@dataclass(frozen=True)
class Compound(Branch[T]):
    tens: T
    units: T

    def __post_init__(self) -> None:
        require_child("tens", self.tens)
        require_child("units", self.units)


@dataclass(frozen=True)
class Headed(Branch[T], Generic[T, C, N]):
    coefficient: C
    head: T
    tail: Optional[N] = None

    def __post_init__(self) -> None:
        require_child("head", self.head)


@dataclass(frozen=True)
class Signed(Branch[T], Generic[T, N]):
    marker: T
    complement: N

    def __post_init__(self) -> None:
        require_child("marker", self.marker)


@dataclass(frozen=True)
class Counted(Branch[T], Generic[T, N]):
    numeral: N
    counter: T

    def __post_init__(self) -> None:
        require_child("counter", self.counter)


@dataclass(frozen=True)
class Grouped(Branch[T], Generic[T, N]):
    parts: tuple[N, ...]


def map_tree(f: Callable[[T], U], tree: Tree[T]) -> Tree[U]:
    """Map each leaf occurrence once, preserving the concrete classes and metadata.

    Structural order need not be spoken order. None denotes an absent child.
    """
    match tree:
        case Headed(coefficient, head, tail):
            return replace(tree,
                           coefficient=None if coefficient is None else map_tree(f, coefficient),
                           head=map_tree(f, head),
                           tail=None if tail is None else map_tree(f, tail))
        case Compound(tens, units):
            return replace(tree, tens=map_tree(f, tens), units=map_tree(f, units))
        case Signed(marker, complement):
            return replace(tree, marker=map_tree(f, marker), complement=map_tree(f, complement))
        case Counted(numeral, counter):
            return replace(tree, numeral=map_tree(f, numeral), counter=map_tree(f, counter))
        case Grouped(parts):
            return replace(tree, parts=tuple(map_tree(f, part) for part in parts))
        case Branch():
            raise TypeError("unknown grammatical branch")
        case _:
            require_child("leaf", tree)
            result = f(tree)
            require_child("mapped leaf", result)
            return result
