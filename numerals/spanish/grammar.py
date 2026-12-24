"""Spanish long scale, with agreement and apocope local to each constituent."""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass
from typing import TYPE_CHECKING, Generic, Optional, TypeAlias, TypeVar, Union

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

from ..analysis import Analysis, check_magnitude
from ..expressions import Add, Atom, Expr, Mul, Neg, compose


@dataclass(frozen=True)
class Lexeme:
    lemma: str


T = TypeVar("T")


@dataclass(frozen=True)
class TensCompound(Generic[T]):
    """The two lexemes in 'treinta y uno'. 'Veintiuno' is a single lexeme."""

    tens: T
    units: T


@dataclass(frozen=True)
class NumeralPhrase(Generic[T]):
    """Bare mil and lexical hundreds such as quinientos have no overt coefficient."""

    coefficient: Optional[Unsigned[T]]
    head: T
    tail: Optional[Unsigned[T]] = None


Unsigned: TypeAlias = Union[T, TensCompound[T], NumeralPhrase[T]]


@dataclass(frozen=True)
class NegativePhrase(Generic[T]):
    marker: T
    complement: Unsigned[T]


Tree: TypeAlias = Union[Unsigned[T], NegativePhrase[T]]

if TYPE_CHECKING:
    UnsignedNumeral: TypeAlias = Unsigned[Lexeme]
    LexicalTree: TypeAlias = Tree[Lexeme]
else:
    # The existing public unions can also be used in isinstance checks.
    UnsignedNumeral = Lexeme | TensCompound | NumeralPhrase
    LexicalTree = UnsignedNumeral | NegativePhrase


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


def coefficient_gender(head: Lexeme, gender: str) -> str:
    """Feminine agreement passes through mil, but millón is masculine."""
    return "feminine" if head == MIL and gender == "feminine" else "masculine"


def head_occurrence(phrase: NumeralPhrase[Lexeme], gender: str) -> Occurrence:
    """Only the head's own coefficient and tail affect number and continuation."""
    if phrase.coefficient is None:
        return Occurrence(phrase.head, gender, continuing=phrase.tail is not None)
    plural = phrase.head in PLURALS and phrase.coefficient != ONE
    return Occurrence(phrase.head, plural=plural)


def linearise(tree: LexicalTree, *, gender: str = "standalone") -> tuple[Occurrence, ...]:
    """Supply y and keep the agreement of each coefficient local to its head."""
    match tree:
        case Lexeme():
            return (Occurrence(tree, gender),)
        case NegativePhrase(marker, complement):
            words = linearise(complement, gender=gender)
            if marker == NEGATIVO:
                return (*words, Occurrence(marker, gender))
            return (Occurrence(marker), *words)
        case TensCompound(tens, units):
            return (Occurrence(tens), Occurrence(AND), Occurrence(units, gender))
        case NumeralPhrase(coefficient, head, tail):
            prefix = () if coefficient is None else linearise(
                coefficient, gender=coefficient_gender(head, gender))
            phrase = (*prefix, head_occurrence(tree, gender))
            if tail is None:
                return phrase
            return (*phrase, *linearise(tail, gender=gender))
        case _:
            raise TypeError("expected a Spanish lexical tree")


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


def orthography(words: tuple[WordForm, ...]) -> str:
    return " ".join(word.form for word in words)


def analyse_tree(tree: Expr, *, gender: str, negative: Lexeme) -> SpanishAnalysis:
    """Realise a selected tree with the agreement required by this utterance."""
    lexical_tree = lexicalise(tree, negative=negative)
    occurrences = linearise(lexical_tree, gender=gender)
    words = inflect(occurrences)
    changes = tuple(f"{w.lexeme.lemma} → {w.form} ({w.reason})" for w in words if w.reason)
    return SpanishAnalysis(tree, tuple(w.lexeme.lemma for w in words),
                           orthography(words), changes, lexical_tree=lexical_tree)
