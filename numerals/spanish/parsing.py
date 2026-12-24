"""Recognise Spanish inflections, bare mil and both negative markers."""

from collections.abc import Iterator
from typing import Optional

from ..analysis import Analysis
from ..expressions import Add, Expr, Neg
from ..parsing.recognition import Token, build, match_text
from . import grammar
from .writer import analyse


def _forms() -> dict[str, Token]:
    forms: dict[str, Token] = {}
    for tree, lexeme in grammar.LEXICON.items():
        for gender in grammar.GENDERS:
            for continuing in (False, True):
                item = grammar.Occurrence(lexeme, gender, continuing)
                forms[grammar.inflect_one(item).form] = tree
    for unit, head in grammar.SCALE.items():
        if unit > 100:  # cien and ciento already denote 1 × 100
            forms[head.lemma] = unit
            if head in grammar.PLURALS:
                forms[grammar.PLURALS[head]] = unit
    return forms


_FORMS = _forms()
_NEGATIVE_SUFFIXES = {
    grammar.inflect_one(grammar.Occurrence(grammar.NEGATIVO, gender)).form
    for gender in grammar.GENDERS
}


def _compound(parts: list[Expr]) -> Optional[Expr]:
    # Spanish hundreds can be a single word followed by tens and units.
    match parts:
        case [word]:
            return word
        case [first, last]:
            return Add(first, last)
        case [hundreds, tens, units]:
            return Add(hundreds, Add(tens, units))
        case _:
            return None


def candidates(text: str, *, gender: Optional[str] = None,
               millardo: Optional[bool] = None,
               menos_or_negativo: Optional[str] = None) -> Iterator[Analysis]:
    if gender is not None and gender not in grammar.GENDERS:
        raise ValueError("gender must be standalone, masculine or feminine")
    if millardo is not None and not isinstance(millardo, bool):
        raise TypeError("millardo must be a boolean")
    if menos_or_negativo not in (None, "menos", "negativo"):
        raise ValueError("menos_or_negativo must be menos or negativo")
    prefix = grammar.MINUS.lemma + " "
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
        tokens = [_FORMS[w] for w in words if w != grammar.AND.lemma]
    except KeyError:
        return
    tree = build(tokens, implicit=(1000,), combine=_compound)
    if tree is None:
        return
    agreements = grammar.GENDERS if gender is None else (gender,)
    for agreement in agreements:
        yield from match_text(text, analyse, Neg(tree) if negative else tree,
                              gender=agreement, millardo=millardo, menos_or_negativo=sign)
