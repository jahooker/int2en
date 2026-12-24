"""Recognise English signs, ordinal endings and alternative word orders."""

from collections.abc import Iterator
from typing import Optional

from ..analysis import Analysis
from ..expressions import Add, Atom, Expr, Neg
from ..parsing.recognition import Token, build, flags, match_text
from . import grammar
from .writer import analyse

_FORMS: dict[str, Token] = {lexeme.lemma: t for t, lexeme in grammar.LEXICON.items()}
_FORMS.update({head.lemma: unit for unit, head in grammar.SCALE.items()})
_ORDINALS = {grammar.ordinal_form(word): word for word in _FORMS}


def _compound(parts: list[Expr]) -> Optional[Expr]:
    match parts:
        case [word]:
            return word
        case [tens, units]:
            return Add(tens, units)
        case _:
            return None


def _inverted(parts: list[Expr]) -> Optional[Expr]:
    if len(parts) == 2 and isinstance(parts[0], Atom):
        return Add(parts[1], parts[0])
    return _compound(parts)


def candidates(text: str, *, ordinal: Optional[bool] = None,
               inverted: Optional[bool] = None) -> Iterator[Analysis]:
    ordinals = flags(ordinal, "ordinal")
    orders = flags(inverted, "inverted")
    if ordinal and inverted:
        raise ValueError("inverted order is supported for cardinals only")
    prefix = grammar.MINUS.lemma + " "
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
        tokens = [_FORMS[w] for w in words if w != grammar.AND.lemma]
    except KeyError:
        return
    for order in orders:
        if order and is_ordinal:
            continue
        tree = build(tokens, combine=_inverted if order else _compound)
        if tree is not None:
            yield from match_text(text, analyse, Neg(tree) if negative else tree,
                                  ordinal=is_ordinal, inverted=order)
