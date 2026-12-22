"""Integer semantics, independently of the words used to express them."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Iterator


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


class _Operator:
    """Compare structure without recursively comparing or hashing children."""

    def __eq__(self, other):
        if type(self) is not type(other):
            return NotImplemented
        pending = [(self, other)]
        seen = set()
        while pending:
            a, b = pending.pop()
            pair = (id(a), id(b))
            if a is b or pair in seen:
                continue
            if type(a) is not type(b):
                return False
            seen.add(pair)
            if isinstance(a, Neg):
                pending.append((a.operand, b.operand))
            elif isinstance(a, (Add, Mul)):
                pending.extend(((a.right, b.right), (a.left, b.left)))
            elif a != b:
                return False
        return True

    def __hash__(self) -> int:
        hashes: dict[int, int] = {}
        for node in _postorder(self):
            match node:
                case Atom():
                    value = hash(node)
                case Neg(x):
                    value = hash((Neg, hashes[id(x)]))
                case Add(a, b) | Mul(a, b):
                    value = hash((type(node), hashes[id(a)], hashes[id(b)]))
            hashes[id(node)] = value
        return hashes[id(self)]


@dataclass(frozen=True, eq=False)
class Add(_Operator):
    left: Expr
    right: Expr


@dataclass(frozen=True, eq=False)
class Mul(_Operator):
    left: Expr
    right: Expr


@dataclass(frozen=True, eq=False)
class Neg(_Operator):
    operand: Expr


Expr = Atom | Add | Mul | Neg


def _postorder(expr: Expr) -> Iterator[Expr]:
    """Visit each object once, after its children. The root keeps IDs live."""
    seen: set[int] = set()
    pending = [(expr, False)]
    while pending:
        node, expanded = pending.pop()
        if id(node) in seen:
            continue
        if expanded or isinstance(node, Atom):
            seen.add(id(node))
            yield node
            continue
        pending.append((node, True))
        match node:
            case Neg(x):
                pending.append((x, False))
            case Add(a, b) | Mul(a, b):
                pending.extend(((b, False), (a, False)))
            case _:
                raise TypeError("expected an expression")


def evaluate(expr: Expr) -> int:
    """Evaluate each distinct node once, including in non-canonical trees."""
    values: dict[int, int] = {}
    for node in _postorder(expr):
        match node:
            case Atom(n):
                value = n
            case Neg(x):
                value = -values[id(x)]
            case Add(a, b):
                value = values[id(a)] + values[id(b)]
            case Mul(a, b):
                value = values[id(a)] * values[id(b)]
        values[id(node)] = value
    return values[id(expr)]


def formula(expr: Expr) -> str:
    """Display the actual bracketing of a tree."""
    # Emit fragments in reading order. Only the outermost binary expression
    # omits its parentheses. Shared subexpressions appear at every occurrence.
    parts: list[str] = []
    pending: list[str | tuple[Expr, bool]] = [(expr, False)]
    while pending:
        item = pending.pop()
        if isinstance(item, str):
            parts.append(item)
            continue
        node, nested = item
        match node:
            case Atom(n):
                parts.append(str(n))
            case Neg(child):
                parts.append("−")
                pending.append((child, True))
            case Add(a, b) | Mul(a, b):
                if nested:
                    parts.append("(")
                    pending.append(")")
                operator = " + " if isinstance(node, Add) else " × "
                pending.extend(((b, True), operator, (a, True)))
            case _:
                raise TypeError("expected an expression")
    return "".join(parts)


def compose(n: int, units: Iterable[int]) -> Expr:
    """Build a tree by splitting each magnitude at its greatest available unit."""
    _integer(n)
    inventory = tuple(units)
    for unit in inventory:
        _integer(unit)
        if unit < 10 or str(unit).rstrip("0") != "1":
            raise ValueError("units must be positive powers of ten, starting at 10")
    if 10 not in inventory:
        raise ValueError("units must include 10")
    descending = sorted(set(inventory), reverse=True)

    # An integer requests a subtree. A (unit, has_remainder) pair combines
    # the completed quotient and optional remainder in their original order.
    pending: list[int | tuple[int, bool]] = [abs(n)]
    built: list[Expr] = []
    while pending:
        task = pending.pop()
        if isinstance(task, tuple):
            unit, has_remainder = task
            rest = built.pop() if has_remainder else None
            product = Mul(built.pop(), Atom(unit))
            built.append(Add(product, rest) if rest is not None else product)
        elif task < 10:
            built.append(Atom(task))
        else:
            unit = next(u for u in descending if u <= task)
            q, r = divmod(task, unit)
            pending.append((unit, bool(r)))
            if r:
                pending.append(r)
            pending.append(q)
    tree = built.pop()
    return Neg(tree) if n < 0 else tree


def regroup(expr: Expr, units: Iterable[int]) -> Expr:
    """Choose a new factorisation of the same integer."""
    return compose(evaluate(expr), units)


def as_hundreds(expr: Expr) -> Expr:
    """Rephrase a four-digit magnitude in hundreds, e.g. 1500 as 15 × 100."""
    n = evaluate(expr)
    if not 1000 <= abs(n) < 10_000:
        raise ValueError("the hundreds alternative requires a four-digit magnitude")
    return compose(n, (10, 100))
