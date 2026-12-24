"""Recover trees from complete numeral expressions in the three grammars."""

from __future__ import annotations

from collections.abc import Iterator
from typing import Optional, cast
from unicodedata import normalize

from . import english, japanese, spanish
from .analysis import Analysis
from .expressions import Add, Atom, Expr, Mul, Neg
from .japanese import CONTEXTS
from .japanese.forms import readings


class ParseError(ValueError):
    """The requested grammar did not yield a unique arithmetic tree."""


class AmbiguousNumeralError(ParseError):
    """The analyses disagree about the arithmetic structure."""

    def __init__(self, analyses: tuple[Analysis, ...]):
        self.analyses = analyses
        super().__init__("multiple numeral trees, use parse_all() or specify the context")


# A lexical item denotes either a complete subtree (eleven, quinientas)
# or a scale still waiting for its coefficient (hundred, mil, 万).
Token = Expr | int


def _build(tokens: list[Token], *, implicit: tuple[int, ...] = (),
           inverted: bool = False) -> Optional[Expr]:
    """Split at the largest overt scale, recursively, without losing its scope."""
    if not tokens:
        return None
    unit = max((t for t in tokens if isinstance(t, int)), default=None)
    if unit is None:
        # At most hundreds + tens + ones. The forward grammar checks which
        # combinations are licensed, including forms that fuse several places.
        if len(tokens) > 3:
            return None
        parts = cast(list[Expr], tokens)  # no integer scales left
        if inverted and len(parts) == 2 and isinstance(parts[0], Atom):
            return Add(parts[1], parts[0])
        tree = parts[-1]
        for part in reversed(parts[:-1]):
            tree = Add(part, tree)
        return tree

    if tokens.count(unit) != 1:
        return None
    i = tokens.index(unit)
    if i == 0 and unit in implicit:
        coefficient = Atom(1)
    else:
        coefficient = _build(tokens[:i], implicit=implicit, inverted=inverted)
    if coefficient is None:
        return None
    product = Mul(coefficient, Atom(unit))
    if i + 1 == len(tokens):
        return product
    rest = _build(tokens[i + 1:], implicit=implicit, inverted=inverted)
    return Add(product, rest) if rest is not None else None


def _match(text: str, grammar, tree: Expr, **options) -> Iterator[Analysis]:
    # prepare() checks shape and range. Spelling checks all the information
    # lost in tokenisation, from conjunctions to context-sensitive sound rules.
    try:
        result = grammar.analyse(tree, **options)
    except ValueError:
        return
    if result.text == text:
        yield result


def _flags(value: Optional[bool], name: str) -> tuple[bool, ...]:
    if value is None:
        return False, True
    if not isinstance(value, bool):
        raise TypeError(f"{name} must be a boolean")
    return (value,)


_EN: dict[str, Token] = {lexeme.lemma: t for t, lexeme in english.LEXICON.items()}
_EN.update({head.lemma: unit for unit, head in english.SCALE.items()})
_ORDINALS = {english.ordinal_form(word): word for word in _EN}


def _english(text: str, *, ordinal: Optional[bool] = None,
             inverted: Optional[bool] = None) -> Iterator[Analysis]:
    ordinals = _flags(ordinal, "ordinal")
    orders = _flags(inverted, "inverted")
    if ordinal and inverted:
        raise ValueError("inverted order is supported for cardinals only")
    prefix = english.MINUS.lemma + " "
    negative = text.startswith(prefix)
    words = text.removeprefix(prefix).replace("-", " ").split()
    if not words:
        return
    is_ordinal = words[-1] in _ORDINALS
    if is_ordinal not in ordinals:
        return
    if is_ordinal:
        words[-1] = _ORDINALS[words[-1]]
    try:
        tokens = [_EN[w] for w in words if w != english.AND.lemma]
    except KeyError:
        return
    for order in orders:
        if order and is_ordinal:
            continue
        tree = _build(tokens, inverted=order)
        if tree is not None:
            yield from _match(text, english, Neg(tree) if negative else tree,
                              ordinal=is_ordinal, inverted=order)


def _spanish_forms() -> dict[str, Token]:
    forms: dict[str, Token] = {}
    for tree, lexeme in spanish.LEXICON.items():
        for gender in spanish.GENDERS:
            for continuing in (False, True):
                item = spanish.Occurrence(lexeme, gender, continuing)
                forms[spanish.inflect_one(item).form] = tree
    for unit, head in spanish.SCALE.items():
        if unit > 100:  # cien and ciento already denote 1 × 100
            forms[head.lemma] = unit
            if head in spanish.PLURALS:
                forms[spanish.PLURALS[head]] = unit
    return forms


_ES = _spanish_forms()
_NEGATIVE_SUFFIXES = {
    spanish.inflect_one(spanish.Occurrence(spanish.NEGATIVO, gender)).form
    for gender in spanish.GENDERS
}


def _spanish(text: str, *, gender: Optional[str] = None,
             millardo: Optional[bool] = None,
             menos_or_negativo: Optional[str] = None) -> Iterator[Analysis]:
    if gender is not None and gender not in spanish.GENDERS:
        raise ValueError("gender must be standalone, masculine or feminine")
    if millardo is not None and not isinstance(millardo, bool):
        raise TypeError("millardo must be a boolean")
    if menos_or_negativo not in (None, "menos", "negativo"):
        raise ValueError("menos_or_negativo must be menos or negativo")
    prefix = spanish.MINUS.lemma + " "
    negative = text.startswith(prefix)
    words = text.removeprefix(prefix).split()
    sign = "menos"
    if words and words[-1] in _NEGATIVE_SUFFIXES:
        if negative:
            return
        words.pop()
        negative = True
        sign = "negativo"
    if negative and menos_or_negativo is not None and sign != menos_or_negativo:
        return
    try:
        tokens = [_ES[w] for w in words if w != spanish.AND.lemma]
    except KeyError:
        return
    tree = _build(tokens, implicit=(1000,))
    if tree is None:
        return
    agreements = spanish.GENDERS if gender is None else (gender,)
    for agreement in agreements:
        yield from _match(text, spanish, Neg(tree) if negative else tree,
                          gender=agreement, millardo=millardo, menos_or_negativo=sign)


def _japanese(text: str, *, context: Optional[str] = None,
              kanji: Optional[bool] = None) -> Iterator[Analysis]:
    contexts = ("number", *CONTEXTS)
    if context is not None:
        if not isinstance(context, str):
            raise TypeError("context must be a string")
        if context not in contexts:
            raise ValueError(f"unknown context {context!r}")
        contexts = (context,)
    for written in _flags(kanji, "kanji"):
        for name, negative, tokens in readings(text, contexts, written):
            tree = _build(tokens, implicit=(10, 100, 1000))
            if tree is not None:
                yield from _match(text, japanese, Neg(tree) if negative else tree,
                                  context=name, kanji=written)


_PARSERS = {"en": _english, "es": _spanish, "ja": _japanese}


def parse_all(text: str, language: str, **options) -> tuple[Analysis, ...]:
    """Return all distinct complete analyses, or () for an invalid numeral.

    Omitted grammatical options are inferred. Explicit ones restrict the search.
    """
    if not isinstance(text, str):
        raise TypeError("expected a numeral string")
    if language not in _PARSERS:
        raise ValueError("language must be en, es or ja")
    text = " ".join(normalize("NFC", text.lower()).split())
    return tuple(dict.fromkeys(_PARSERS[language](text, **options)))


def parse(text: str, language: str, **options) -> Expr:
    """Require one distinct tree. Different readings can share a tree."""
    analyses = parse_all(text, language, **options)
    if not analyses:
        raise ParseError(f"invalid {language} numeral for the requested grammar: {text!r}")
    tree = analyses[0].tree
    if any(a.tree != tree for a in analyses):
        raise AmbiguousNumeralError(analyses)
    return tree
