"""Spanish agreement before linearisation. Run python -m experiments.spanish_trees."""

from __future__ import annotations

import argparse
from collections.abc import Callable, Iterator
from typing import TypeVar

from numerals.spanish.grammar import (
    AND, GENDERS, MIL, MINUS, NEGATIVO, PLURALS,
    Lexeme, NegativePhrase, NumeralPhrase, Occurrence, TensCompound, Tree, Unsigned, WordForm,
    coefficient_gender, decompositions, head_occurrence, inflect_one, lexicalise, orthography,
)

T = TypeVar("T")
U = TypeVar("U")
W = TypeVar("W", Occurrence, WordForm)
_Y = inflect_one(Occurrence(AND))


def map_tree(f: Callable[[T], U], tree: Tree[T]) -> Tree[U]:
    """Replace leaves, preserving roles and absent children. Leaves must be distinct from branches."""
    if isinstance(tree, NegativePhrase):
        return NegativePhrase(f(tree.marker), _map_unsigned(f, tree.complement))
    return _map_unsigned(f, tree)


def _map_unsigned(f: Callable[[T], U], node: Unsigned[T]) -> Unsigned[U]:
    match node:
        case TensCompound(tens, units):
            return TensCompound(f(tens), f(units))
        case NumeralPhrase(coefficient, head, tail):
            return NumeralPhrase(
                None if coefficient is None else _map_unsigned(f, coefficient),
                f(head),
                None if tail is None else _map_unsigned(f, tail),
            )
        case _:
            return f(node)


def agree(tree: Tree[Lexeme], *, gender: str = "standalone") -> Tree[Occurrence]:
    """Descend with the enclosing gender. A coefficient gets its own local context."""
    if gender not in GENDERS:
        raise ValueError("gender must be standalone, masculine or feminine")

    if isinstance(tree, NegativePhrase):
        marker = Occurrence(tree.marker, gender) if tree.marker == NEGATIVO else Occurrence(tree.marker)
        return NegativePhrase(marker, _agree_unsigned(tree.complement, gender))
    return _agree_unsigned(tree, gender)


def _agree_unsigned(node: Unsigned[Lexeme], context: str) -> Unsigned[Occurrence]:
    match node:
        case Lexeme():
            return Occurrence(node, context)
        case TensCompound(tens, units):
            return TensCompound(Occurrence(tens), Occurrence(units, context))
        case NumeralPhrase(coefficient, head, tail):
            return NumeralPhrase(
                None if coefficient is None else _agree_unsigned(
                    coefficient, coefficient_gender(head, context)),
                head_occurrence(node, context),
                None if tail is None else _agree_unsigned(tail, context),
            )
        case _:
            raise TypeError("expected an unsigned Spanish lexical tree")


def inflect(tree: Tree[Occurrence]) -> Tree[WordForm]:
    return map_tree(inflect_one, tree)


def ordered(tree: Tree[W], conjunction: W) -> Iterator[W]:
    """Supply y and position the sign only here. Also project occurrences for comparison."""
    match tree:
        case NegativePhrase(marker, complement):
            if marker.lexeme == NEGATIVO:
                yield from ordered(complement, conjunction)
                yield marker
            else:
                yield marker
                yield from ordered(complement, conjunction)
        case NumeralPhrase(coefficient, head, tail):
            if coefficient is not None:
                yield from ordered(coefficient, conjunction)
            yield head
            if tail is not None:
                yield from ordered(tail, conjunction)
        case TensCompound(tens, units):
            yield tens
            yield conjunction
            yield units
        case _:
            yield tree


def linearise(tree: Tree[WordForm]) -> tuple[WordForm, ...]:
    return tuple(ordered(tree, _Y))


def explain(tree: Tree[Occurrence]) -> Iterator[str]:
    """Trace structural dependencies, including unchanged forms, without consulting word order."""
    def show(item: Occurrence, path: str, source: str) -> str:
        if item.lexeme.lemma == "ciento":
            source = "local tail" if item.continuing else "no local tail"
        return f"{path or 'root'}  {item.lexeme.lemma}  {item.gender}  ({source})"

    def visit(node: Tree[Occurrence], path: str, source: str) -> Iterator[str]:
        prefix = path + "." if path else ""
        match node:
            case NegativePhrase(marker, complement):
                yield show(marker, prefix + "marker", source if marker.lexeme == NEGATIVO else "fixed")
                yield from visit(complement, prefix + "complement", source)
            case NumeralPhrase(coefficient, head, tail):
                if coefficient is not None:
                    controller = f"{prefix}head {head.lexeme.lemma}"
                    if head.lexeme == MIL:
                        controller = f"{controller} within {source}"
                    yield from visit(coefficient, prefix + "coefficient", controller)
                if head.lexeme in PLURALS:
                    number = "plural" if head.plural else "singular"
                    yield f"{prefix}head  {head.lexeme.lemma}  {number}  (from {prefix}coefficient)"
                elif head.lexeme == MIL:
                    yield f"{prefix}head  mil  invariant"
                else:
                    yield show(head, prefix + "head", source)
                if tail is not None:
                    yield from visit(tail, prefix + "tail", source)
            case TensCompound(tens, units):
                yield show(tens, prefix + "tens", "fixed")
                yield show(units, prefix + "units", source)
            case Occurrence():
                yield show(node, path, source)

    yield from visit(tree, "", "outer context")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("n", type=int, nargs="?", default=21_021)
    parser.add_argument("--gender", choices=GENDERS, default="standalone")
    parser.add_argument("--millardo", action="store_true")
    parser.add_argument("--negativo", action="store_true")
    args = parser.parse_args()
    expression = next(decompositions(args.n, millardo=args.millardo))
    tree = lexicalise(expression, negative=NEGATIVO if args.negativo else MINUS)
    occurrences = agree(tree, gender=args.gender)
    print(*explain(occurrences), sep="\n")
    print(orthography(linearise(inflect(occurrences))))


if __name__ == "__main__":
    main()
