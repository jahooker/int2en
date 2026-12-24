"""Integer semantics, independently of the words used to express them."""

from __future__ import annotations

from collections.abc import Callable, Iterable
from dataclasses import dataclass


def _integer(n: int) -> None:
    if isinstance(n, bool) or not isinstance(n, int):
        raise TypeError("expected an integer, excluding bool")


@dataclass(frozen=True)
class Atom:
    value: int

    def __post_init__(self):
        _integer(self.value)
        if self.value < 0:
            raise ValueError("use Neg for a negative expression")


@dataclass(frozen=True)
class Add:
    left: Expr
    right: Expr


@dataclass(frozen=True)
class Mul:
    left: Expr
    right: Expr


@dataclass(frozen=True)
class Neg:
    operand: Expr


@dataclass(frozen=True)
class Half:
    """Exact halving. The operand must denote an even integer when evaluated."""

    operand: Expr


Expr = Atom | Add | Mul | Neg | Half


def evaluate(expr: Expr) -> int:
    """Interpret any arithmetic tree, including non-canonical ones."""
    match expr:
        case Atom(n):
            return n
        case Add(a, b):
            return evaluate(a) + evaluate(b)
        case Mul(a, b):
            return evaluate(a) * evaluate(b)
        case Neg(x):
            return -evaluate(x)
        case Half(x):
            quotient, remainder = divmod(evaluate(x), 2)
            if remainder:
                raise ValueError("cannot halve an odd integer exactly")
            return quotient
        case _:
            raise TypeError("expected an expression")


def formula(expr: Expr) -> str:
    """Display the actual bracketing of a tree."""
    def show(x: Expr) -> str:
        match x:
            case Atom(n):
                return str(n)
            case Add(a, b):
                return f"({show(a)} + {show(b)})"
            case Mul(a, b):
                return f"({show(a)} × {show(b)})"
            case Neg(child):
                return f"−{show(child)}"
            case Half(child):
                return f"({show(child)} ÷ 2)"
            case _:
                raise TypeError("expected an expression")

    result = show(expr)
    return result[1:-1] if isinstance(expr, (Add, Mul, Half)) else result


def compose(n: int, units: Iterable[int]) -> Expr:
    """Build a tree by recursively taking the greatest available decimal unit."""
    _integer(n)
    inventory = tuple(units)
    for unit in inventory:
        _integer(unit)
        if unit < 10 or str(unit).rstrip("0") != "1":
            raise ValueError("units must be positive powers of ten, starting at 10")
    if 10 not in inventory:
        raise ValueError("units must include 10")
    descending = sorted(set(inventory), reverse=True)

    def split(value: int) -> tuple[int, int, int]:
        unit = next(u for u in descending if u <= value)
        q, r = divmod(value, unit)
        return q, unit, r

    return compose_by(n, split)


def compose_by(n: int, split: Callable[[int], tuple[int, int, int]]) -> Expr:
    """Build a decimal tree given a choice of coefficient, unit and remainder."""
    _integer(n)

    def build(value: int) -> Expr:
        if value < 10:
            return Atom(value)
        q, unit, r = split(value)
        product = Mul(build(q), Atom(unit))
        return Add(product, build(r)) if r else product

    return Neg(build(-n)) if n < 0 else build(n)


def regroup(expr: Expr, units: Iterable[int]) -> Expr:
    """Choose a new factorisation of the same integer."""
    return compose(evaluate(expr), units)
