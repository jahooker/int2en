"""British English numeral phrases, word order, inflection and spelling."""

from __future__ import annotations

from collections.abc import Callable, Iterator, Mapping
from dataclasses import dataclass
from typing import Generic, Optional, TypeVar

from clitics import Ordinal
from scales import ShortScale
from suffixes import teen, ty

from .analysis import Analysis, check_magnitude, prepare
from .expressions import Add, Atom, Expr, Mul, Neg, as_hundreds, compose, evaluate
from .preferences import Preference


@dataclass(frozen=True)
class Lexeme:
    lemma: str


@dataclass(frozen=True)
class TensCompound:
    """The two lexemes in both 'twenty-one' and 'one and twenty'."""

    tens: Lexeme
    units: Lexeme


@dataclass(frozen=True)
class NumeralPhrase:
    """In 'five hundred and six', the head is hundred and the tail is six."""

    coefficient: UnsignedNumeral
    head: Lexeme
    tail: Optional[UnsignedNumeral] = None


UnsignedNumeral = Lexeme | TensCompound | NumeralPhrase


@dataclass(frozen=True)
class NegativePhrase:
    marker: Lexeme
    complement: UnsignedNumeral


LexicalTree = UnsignedNumeral | NegativePhrase


@dataclass(frozen=True, kw_only=True)
class EnglishAnalysis(Analysis):
    lexical_tree: LexicalTree


MINUS = Lexeme("negative")
AND = Lexeme("and")
SCALE = {n: Lexeme(name) for n, name in ShortScale.vocabulary().items()}
EN = (10, *sorted(SCALE))

# A single lexeme can cover several nodes, e.g. (1 × 10) + 1 is ELEVEN.
_DIGITS = dict(enumerate("zero one two three four five six seven eight nine".split()))
_TEEN_ROOTS = _DIGITS | {3: "thir"}
_TENS_ROOTS = _DIGITS | {2: "twen", 3: "thir", 4: "for"}
DIGITS = {n: Lexeme(word) for n, word in _DIGITS.items()}
TEENS = {
    0: Lexeme("ten"), 1: Lexeme("eleven"), 2: Lexeme("twelve"),
    **{n: Lexeme(_TEEN_ROOTS[n] + teen()) for n in range(3, 10)},
}
TENS = {n: Lexeme(_TENS_ROOTS[n] + ty()) for n in range(2, 10)}
LEXICON = {
    **{Atom(n): digit for n, digit in DIGITS.items()},
    **{compose(10 + n, EN): word for n, word in TEENS.items()},
    **{compose(n * 10, EN): tens for n, tens in TENS.items()},
}


def alternatives(ordinary: Expr) -> Iterator[Expr]:
    """Offer hundreds for a whole four-digit numeral, including a negative one."""
    yield ordinary
    if 1000 <= abs(evaluate(ordinary)) < 10_000:
        hundreds = as_hundreds(ordinary)
        if hundreds != ordinary:
            yield hundreds


def decompositions(n: int) -> Iterator[Expr]:
    """Yield the ordinary short-scale tree before any alternative."""
    check_magnitude(n, max(EN) * 1000)
    yield from alternatives(compose(n, EN))


def lexicalise(tree: Expr, *, scale: Mapping[int, Lexeme] = SCALE) -> LexicalTree:
    """Select a lexical tree before choosing word order or inflection."""
    if isinstance(tree, Neg):
        return NegativePhrase(MINUS, _magnitude(tree.operand, scale))
    return _magnitude(tree, scale)


def _magnitude(tree: Expr, scale: Mapping[int, Lexeme]) -> UnsignedNumeral:
    """Match a whole constituent before descending into its children."""
    if tree in LEXICON:
        return LEXICON[tree]
    match tree:
        case Add(Mul(_, Atom(10)) as tens, ones):
            return TensCompound(LEXICON[tens], LEXICON[ones])
        case Add(Mul(q, Atom(unit)), rest):
            return NumeralPhrase(_magnitude(q, scale), scale[unit], _magnitude(rest, scale))
        case Mul(q, Atom(unit)):
            return NumeralPhrase(_magnitude(q, scale), scale[unit])
        case _:
            raise ValueError("unrecognised English constituent")


T = TypeVar("T")


@dataclass(frozen=True)
class Lineariser(Generic[T]):
    """Walk the same phrase structure for individual lexemes or Writer's grouped parts."""

    word: Callable[[Lexeme], tuple[T, ...]]
    compound: Callable[[Lexeme, Optional[Lexeme]], tuple[T, ...]]
    negative: Callable[[Lexeme, tuple[T, ...]], tuple[T, ...]]
    headed: Callable[[tuple[T, ...], Lexeme, Optional[UnsignedNumeral]], tuple[T, ...]]

    def __call__(self, tree: LexicalTree, *, omit_initial_one: bool = False) -> tuple[T, ...]:
        match tree:
            case Lexeme() if tree in TENS.values():
                return self.compound(tree, None)
            case Lexeme():
                return self.word(tree)
            case NegativePhrase(marker, complement):
                return self.negative(marker, self(complement))
            case TensCompound(tens, units):
                return self.compound(tens, units)
            case NumeralPhrase(coefficient, head, tail):
                omit = omit_initial_one and coefficient == DIGITS[1]
                prefix = self.headed(() if omit else self(coefficient), head, tail)
                return prefix if tail is None else (*prefix, *self(tail))
            case _:
                raise TypeError("expected an English lexical tree")


def _headed(coefficient: tuple[Lexeme, ...], head: Lexeme,
            tail: Optional[UnsignedNumeral]) -> tuple[Lexeme, ...]:
    # 'one thousand and five', but 'one thousand five hundred'.
    if isinstance(tail, (Lexeme, TensCompound)):
        return (*coefficient, head, AND)
    return (*coefficient, head)


def linearise(tree: LexicalTree, *, inverted: bool = False) -> tuple[Lexeme, ...]:
    """Order the lexemes and supply conjunctions from the phrase structure."""
    def compound(tens: Lexeme, units: Optional[Lexeme]) -> tuple[Lexeme, ...]:
        if units is None:
            return (tens,)
        return (units, AND, tens) if inverted else (tens, units)

    order = Lineariser[Lexeme](
        word=lambda word: (word,),
        compound=compound,
        negative=lambda marker, complement: (marker, *complement),
        headed=_headed,
    )
    return order(tree)


@dataclass(frozen=True)
class FewestLexemes:
    """Count ordinary English lexemes using the vocabulary of the caller."""

    read: Callable[[Expr], LexicalTree] = lexicalise

    def __call__(self, tree: Expr) -> int:
        return -len(linearise(self.read(tree)))


def ordinal_form(lemma: str, *, zero: str = "zeroth") -> str:
    return zero if lemma == "zero" else ((lemma,) + Ordinal())[0]


@dataclass(frozen=True)
class WordForm:
    lexeme: Lexeme
    form: str


def inflect(lexemes: tuple[Lexeme, ...], *, ordinal: bool = False) -> tuple[WordForm, ...]:
    """Only the last lexeme of an ordinal takes ordinal morphology."""
    forms = [WordForm(item, item.lemma) for item in lexemes]
    if ordinal:
        last = lexemes[-1]
        forms[-1] = WordForm(last, ordinal_form(last.lemma))
    return tuple(forms)


def orthography(words: tuple[WordForm, ...]) -> str:
    """Hyphenate adjacent tens and units, including inflected units."""
    pieces = []
    for i, word in enumerate(words):
        if i:
            compound = words[i - 1].lexeme in TENS.values() and word.lexeme in DIGITS.values()
            pieces.append("-" if compound else " ")
        pieces.append(word.form)
    return "".join(pieces)


def analyse(source: int | Expr, *, ordinal: bool = False, inverted: bool = False,
            preference: Optional[Preference] = None) -> EnglishAnalysis:
    if not isinstance(ordinal, bool) or not isinstance(inverted, bool):
        raise TypeError("ordinal and inverted must be booleans")
    if inverted and ordinal:
        raise ValueError("inverted order is supported for cardinals only")
    tree = prepare(source, decompositions, preference)
    lexical_tree = lexicalise(tree)
    lexemes = linearise(lexical_tree, inverted=inverted)
    words = inflect(lexemes, ordinal=ordinal)
    changes = ()
    if ordinal:
        last = words[-1]
        changes = (f"{last.lexeme.lemma} → {last.form} (ordinal)",)
    return EnglishAnalysis(tree, tuple(item.lemma for item in lexemes),
                           orthography(words), changes, lexical_tree=lexical_tree)
