"""Spanish long scale, with agreement and apocope local to each constituent."""

from __future__ import annotations

from collections.abc import Iterator, Mapping
from dataclasses import dataclass, field
from typing import Optional

from ..analysis import Analysis, check_magnitude
from ..expressions import Add, Atom, Expr, Mul, Neg, compose
from .lexicon import (
    PL,
    SG,
    _0_to_9,
    _10_to_19,
    _20_to_29,
    ciento,
    cientos_compounds,
    maybe_apocopate,
    mil,
    syllables,
    tens,
)
from .scales import MILLARDO, Scale


@dataclass(frozen=True)
class Lexeme:
    lemma: str
    # A writer can supply a different plural for the same lemma.
    plural_form: Optional[str] = field(default=None, repr=False, compare=False)


@dataclass(frozen=True)
class TensCompound:
    """The two lexemes in 'treinta y uno'. 'Veintiuno' is a single lexeme."""

    tens: Lexeme
    units: Lexeme


@dataclass(frozen=True)
class NumeralPhrase:
    """Bare mil and lexical hundreds such as quinientos have no overt coefficient."""

    pre_head: Optional[UnsignedNumeral]
    head: Lexeme
    post_head: Optional[UnsignedNumeral] = None


UnsignedNumeral = Lexeme | TensCompound | NumeralPhrase


@dataclass(frozen=True)
class NegativePhrase:
    marker: Lexeme
    complement: UnsignedNumeral


LexicalTree = UnsignedNumeral | NegativePhrase


@dataclass(frozen=True, kw_only=True)
class SpanishAnalysis(Analysis):
    lexical_tree: LexicalTree


MINUS = Lexeme("menos")
NEGATIVO = Lexeme("negativo")
AND = Lexeme("y")
GENDERS = ("standalone", "masculine", "feminine")


def scale_lexemes(scale: type[Scale]) -> dict[int, Lexeme]:
    """Only nouns above mil take a plural in a cardinal."""
    vocabulary = scale.vocabulary()
    # Lexical hundreds and bare mil have fixed roles in the grammar below.
    if vocabulary.get(100) != ciento or vocabulary.get(1000) != mil:
        raise ValueError("a Spanish writer's scale must retain ciento and mil")
    return {n: Lexeme(forms[SG], forms[PL] if n > 1000 else None)
            for n, forms in vocabulary.items()}


SCALE = scale_lexemes(Scale)
PLURALS = {head: head.plural_form for head in SCALE.values() if head.plural_form is not None}
MIL = SCALE[1000]
ES_MILLARDO = (10, *sorted(SCALE))
ES = tuple(u for u in ES_MILLARDO if u != MILLARDO)

LEXICON = {
    compose(n, ES): Lexeme(word)
    for n, word in {
        **_0_to_9,
        **{10 + i: word for i, word in _10_to_19.items()},
        **{20 + i: word for i, word in _20_to_29.items()},
        **{i * 10: word for i, word in tens.items()},
        100: ciento[SG],
        **{i * 100: word for i, word in cientos_compounds.items()},
    }.items()
}
ONE = LEXICON[Atom(1)]


def decompositions(n: int, *, millardo: Optional[bool] = None,
                   scale: Mapping[int, Lexeme] = SCALE) -> Iterator[Expr]:
    """Offer mil millones first and millardo only if the scale includes it."""
    if millardo is not None and not isinstance(millardo, bool):
        raise TypeError("millardo must be a boolean")
    if millardo and MILLARDO not in scale:
        raise ValueError("the selected scale does not include millardo")
    units = ES_MILLARDO if scale is SCALE else (10, *sorted(scale))
    ordinary_units = ES if scale is SCALE else tuple(u for u in units if u != MILLARDO)
    check_magnitude(n, max(ordinary_units) * 10**6)
    ordinary = compose(n, units if millardo else ordinary_units)
    yield ordinary
    if millardo is None and MILLARDO in scale and abs(n) >= MILLARDO:
        alternative = compose(n, units)
        if alternative != ordinary:
            yield alternative


def lexicalise(tree: Expr, *, negative: Lexeme = MINUS,
               scale: Mapping[int, Lexeme] = SCALE) -> LexicalTree:
    """Select constituents before resolving agreement or choosing word forms."""
    if isinstance(tree, Neg):
        return NegativePhrase(negative, _magnitude(tree.operand, scale))
    return _magnitude(tree, scale)


def _magnitude(tree: Expr, scale: Mapping[int, Lexeme]) -> UnsignedNumeral:
    if tree in LEXICON:
        return LEXICON[tree]
    match tree:
        case Add(Mul(_, Atom(10)) as tens, ones):
            return TensCompound(LEXICON[tens], LEXICON[ones])
        case Add(Mul(_, Atom(100)) as hundreds, rest):
            return NumeralPhrase(None, LEXICON[hundreds], _magnitude(rest, scale))
        case Add(Mul(q, Atom(unit)), rest):
            tail = _magnitude(rest, scale)
        case Mul(q, Atom(unit)):
            tail = None
        case _:
            raise ValueError("unrecognised Spanish constituent")
    head = scale[unit]
    coefficient = None if head == MIL and q == Atom(1) else _magnitude(q, scale)
    return NumeralPhrase(coefficient, head, tail)


@dataclass(frozen=True)
class Occurrence:
    """A lexeme with the local context needed to inflect it."""

    lexeme: Lexeme
    gender: str = "standalone"
    continuing: bool = False
    plural: bool = False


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
            if coefficient is None:
                phrase = (Occurrence(head, gender, continuing=tail is not None),)
            else:
                # Feminine agreement passes through mil, but millón is masculine.
                agreement = "feminine" if head == MIL and gender == "feminine" else "masculine"
                prefix = linearise(coefficient, gender=agreement)
                plural = coefficient != ONE and (head.plural_form is not None or head in PLURALS)
                phrase = (*prefix, Occurrence(head, plural=plural))
            if tail is None:
                return phrase
            return (*phrase, *linearise(tail, gender=gender))
        case _:
            raise TypeError("expected a Spanish lexical tree")


def lexeme_count(phrase: LexicalTree) -> int:
    """Count ordered lexemes, including y and any sign marker."""
    return len(linearise(phrase))


def fewest_lexemes(tree: Expr | LexicalTree, *, scale: Mapping[int, Lexeme] = SCALE) -> int:
    phrase = lexicalise(tree, scale=scale) if isinstance(tree, Expr) else tree
    return -lexeme_count(phrase)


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
        return WordForm(lexeme, lexeme.plural_form or PLURALS[lexeme], "plural scale noun")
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


def syllable_count(phrase: LexicalTree, *, gender: str = "standalone") -> int:
    """Count syllables after apocope, agreement and pluralisation."""
    return sum(syllables(word.form) for word in inflect(linearise(phrase, gender=gender)))


def fewest_syllables(tree: Expr | LexicalTree, *, gender: str = "standalone",
                     negative: Lexeme = MINUS, scale: Mapping[int, Lexeme] = SCALE) -> int:
    phrase = lexicalise(tree, negative=negative, scale=scale) if isinstance(tree, Expr) else tree
    return -syllable_count(phrase, gender=gender)


def orthography(words: tuple[WordForm, ...]) -> str:
    return " ".join(word.form for word in words)


def analyse_tree(tree: Expr, *, gender: str, negative: Lexeme,
                 scale: Mapping[int, Lexeme] = SCALE) -> SpanishAnalysis:
    """Realise a selected tree with the agreement required by this utterance."""
    lexical_tree = lexicalise(tree, negative=negative, scale=scale)
    occurrences = linearise(lexical_tree, gender=gender)
    words = inflect(occurrences)
    changes = tuple(f"{w.lexeme.lemma} → {w.form} ({w.reason})" for w in words if w.reason)
    return SpanishAnalysis(tree, tuple(w.lexeme.lemma for w in words),
                           orthography(words), changes, lexical_tree=lexical_tree)
