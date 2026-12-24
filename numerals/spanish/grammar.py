"""Spanish long scale, with agreement and apocope local to each constituent."""

from __future__ import annotations

from collections.abc import Callable, Iterator
from dataclasses import dataclass
from typing import TYPE_CHECKING, Optional, TypeAlias, TypeVar, Union, cast

from .converter import Scale
from .lexicon import (
    PL,
    SG,
    _0_to_9,
    _10_to_19,
    _20_to_29,
    cientos_compounds,
    maybe_apocopate,
    tens,
)

from .. import trees
from ..analysis import Analysis, check_magnitude
from ..expressions import Add, Atom, Expr, Mul, Neg, compose


@dataclass(frozen=True)
class Lexeme:
    lemma: str


T = TypeVar("T")
U = TypeVar("U")


@dataclass(frozen=True)
class TensCompound(trees.Compound[T]):
    """Tens and units, both single leaves."""


@dataclass(frozen=True)
class NumeralPhrase(trees.Headed[T, "Optional[Unsigned[T]]", "Unsigned[T]"]):
    """Bare mil and lexical hundreds such as quinientos have no overt coefficient."""

    def __post_init__(self) -> None:
        super().__post_init__()
        if self.coefficient is not None:
            trees.require_child("coefficient", self.coefficient, NumeralPhrase, TensCompound)
        if self.tail is not None:
            trees.require_child("tail", self.tail, NumeralPhrase, TensCompound)


Unsigned: TypeAlias = Union[T, TensCompound[T], NumeralPhrase[T]]


@dataclass(frozen=True)
class NegativePhrase(trees.Signed[T, "Unsigned[T]"]):
    def __post_init__(self) -> None:
        super().__post_init__()
        trees.require_child("complement", self.complement, NumeralPhrase, TensCompound)


Tree: TypeAlias = Union[Unsigned[T], NegativePhrase[T]]

if TYPE_CHECKING:
    UnsignedNumeral: TypeAlias = Unsigned[Lexeme]
    LexicalTree: TypeAlias = Tree[Lexeme]
else:
    # Keep the concrete aliases usable with isinstance on all supported Pythons.
    UnsignedNumeral = Lexeme | TensCompound | NumeralPhrase
    LexicalTree = UnsignedNumeral | NegativePhrase


def map_tree(f: Callable[[T], U], tree: Tree[T]) -> Tree[U]:
    """The shared traversal preserves every Spanish constructor."""
    trees.require_child("Spanish root", tree, NumeralPhrase, TensCompound, NegativePhrase)
    return cast(Tree[U], trees.map_tree(f, tree))


@dataclass(frozen=True, kw_only=True)
class SpanishAnalysis(Analysis):
    lexical_tree: LexicalTree


MINUS = Lexeme("menos")
NEGATIVO = Lexeme("negativo")
AND = Lexeme("y")
GENDERS = ("standalone", "masculine", "feminine")
_SCALE_FORMS = Scale.vocabulary()
SCALE = {n: Lexeme(forms[SG]) for n, forms in _SCALE_FORMS.items()}
# Only millón and higher scale nouns take a plural in a cardinal.
PLURALS = {SCALE[n]: forms[PL] for n, forms in _SCALE_FORMS.items() if n > 1000}
MIL = SCALE[1000]
# Default to mil millones. The alternative makes millardo a lexical unit.
ES = (10, *sorted(u for u in SCALE if u != 10**9))
ES_MILLARDO = (10, *sorted(SCALE))

LEXICON = {
    compose(n, ES): Lexeme(word)
    for n, word in {
        **_0_to_9,
        **{10 + i: word for i, word in _10_to_19.items()},
        **{20 + i: word for i, word in _20_to_29.items()},
        **{i * 10: word for i, word in tens.items()},
        100: "ciento",
        **{i * 100: word for i, word in cientos_compounds.items()},
    }.items()
}
ONE = LEXICON[Atom(1)]


def decompositions(n: int, *, millardo: Optional[bool] = None) -> Iterator[Expr]:
    """Offer both scale inventories unless the caller explicitly fixes one."""
    if millardo is not None and not isinstance(millardo, bool):
        raise TypeError("millardo must be a boolean")
    check_magnitude(n, max(ES) * 10**6)
    ordinary = compose(n, ES_MILLARDO if millardo else ES)
    yield ordinary
    if millardo is None and abs(n) >= 10**9:
        alternative = compose(n, ES_MILLARDO)
        if alternative != ordinary:
            yield alternative


def lexicalise(tree: Expr, *, negative: Lexeme = MINUS) -> LexicalTree:
    """Select constituents before resolving agreement or choosing word forms."""
    if isinstance(tree, Neg):
        return NegativePhrase(negative, _magnitude(tree.operand))
    return _magnitude(tree)


def _magnitude(tree: Expr) -> UnsignedNumeral:
    if tree in LEXICON:
        return LEXICON[tree]
    match tree:
        case Add(Mul(_, Atom(10)) as tens, ones):
            return TensCompound(LEXICON[tens], LEXICON[ones])
        case Add(Mul(_, Atom(100)) as hundreds, rest):
            return NumeralPhrase(None, LEXICON[hundreds], _magnitude(rest))
        case Add(Mul(q, Atom(unit)), rest):
            return _scale_phrase(q, unit, _magnitude(rest))
        case Mul(q, Atom(unit)):
            return _scale_phrase(q, unit)
        case _:
            raise ValueError("unrecognised Spanish constituent")


def _scale_phrase(q: Expr, unit: int, tail: Optional[UnsignedNumeral] = None) -> NumeralPhrase[Lexeme]:
    head = SCALE[unit]
    coefficient = None if head == MIL and q == Atom(1) else _magnitude(q)
    return NumeralPhrase(coefficient, head, tail)


@dataclass(frozen=True)
class Occurrence:
    """A lexeme with the local context needed to inflect it."""

    lexeme: Lexeme
    gender: str = "standalone"
    continuing: bool = False
    plural: bool = False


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
            if coefficient is None:
                prefix = None
                item = Occurrence(head, context, continuing=tail is not None)
            else:
                # Feminine agreement passes through mil, but millón is masculine.
                gender = "feminine" if head == MIL and context == "feminine" else "masculine"
                prefix = _agree_unsigned(coefficient, gender)
                item = Occurrence(head, plural=head in PLURALS and coefficient != ONE)
            suffix = None if tail is None else _agree_unsigned(tail, context)
            return NumeralPhrase(prefix, item, suffix)
        case _:
            raise TypeError("expected an unsigned Spanish lexical tree")


@dataclass(frozen=True)
class WordForm:
    lexeme: Lexeme
    form: str
    reason: str = ""


def inflect_one(item: Occurrence) -> WordForm:
    """Select the form licensed by this occurrence, also used to index parses."""
    lexeme = item.lexeme
    lemma = lexeme.lemma
    if item.plural:
        return WordForm(lexeme, PLURALS[lexeme], "plural scale noun")
    if lemma == "ciento" and not item.continuing:
        return WordForm(lexeme, "cien", "exact hundred")
    if item.gender == "masculine" and lemma.endswith("uno"):
        return WordForm(lexeme, maybe_apocopate(lemma), "apocope before a masculine noun or mil")
    if item.gender == "feminine":
        if lexeme == NEGATIVO:
            return WordForm(lexeme, "negativa", "feminine agreement")
        if lemma.endswith("uno"):
            return WordForm(lexeme, lemma[:-1] + "a", "feminine agreement")
        if lemma.endswith("ientos"):
            return WordForm(lexeme, lemma[:-2] + "as", "feminine agreement")
    return WordForm(lexeme, lemma)


def inflect(occurrences: tuple[Occurrence, ...]) -> tuple[WordForm, ...]:
    return tuple(inflect_one(item) for item in occurrences)


def inflect_tree(tree: Tree[Occurrence]) -> Tree[WordForm]:
    """Apply the same rule as the parser and tuple API, once per lexical position."""
    return map_tree(inflect_one, tree)


W = TypeVar("W", Occurrence, WordForm)
_Y = Occurrence(AND)
_Y_FORM = inflect_one(_Y)


def _ordered(tree: Tree[W], conjunction: W) -> Iterator[W]:
    """Supply y and position the sign only here."""
    match tree:
        case NegativePhrase(marker, complement):
            if marker.lexeme == NEGATIVO:
                yield from _ordered(complement, conjunction)
                yield marker
            else:
                yield marker
                yield from _ordered(complement, conjunction)
        case NumeralPhrase(coefficient, head, tail):
            if coefficient is not None:
                yield from _ordered(coefficient, conjunction)
            yield head
            if tail is not None:
                yield from _ordered(tail, conjunction)
        case TensCompound(tens, units):
            yield tens
            yield conjunction
            yield units
        case _:
            yield tree


def linearise(tree: LexicalTree, *, gender: str = "standalone") -> tuple[Occurrence, ...]:
    """Compatibility view for callers that want the ordered occurrences."""
    return tuple(_ordered(agree(tree, gender=gender), _Y))


def linearise_forms(tree: Tree[WordForm]) -> tuple[WordForm, ...]:
    """Order an inflected phrase or subtree without reassigning agreement."""
    return tuple(_ordered(tree, _Y_FORM))


def orthography(words: tuple[WordForm, ...]) -> str:
    return " ".join(word.form for word in words)


def analyse_tree(tree: Expr, *, gender: str, negative: Lexeme) -> SpanishAnalysis:
    """Realise a selected tree with the agreement required by this utterance."""
    lexical_tree = lexicalise(tree, negative=negative)
    occurrences = agree(lexical_tree, gender=gender)
    words = linearise_forms(inflect_tree(occurrences))
    changes = tuple(f"{w.lexeme.lemma} → {w.form} ({w.reason})" for w in words if w.reason)
    return SpanishAnalysis(tree, tuple(w.lexeme.lemma for w in words),
                           orthography(words), changes, lexical_tree=lexical_tree)
