"""Recognise Spanish constituents, then check their inflection and spelling."""

from collections.abc import Iterator
from typing import Optional

from ..parsing.recognition import Match
from .lexicon import AND, CARDINALS, GENDERS, HUNDREDS, MIL, MINUS, NEGATIVO, Lexeme
from .realisation import Occurrence, inflect_one, render
from .scales import MILLARDO, PLURALS, SCALE
from .syntax import (
    LexicalTree,
    NegativePhrase,
    NumeralPhrase,
    TensCompound,
    UnsignedNumeral,
)

_HEADS = {head: unit for unit, head in SCALE.items() if unit >= 1000}
_FORMS = {
    inflect_one(Occurrence(word, gender, continuing)).form: word
    for word in CARDINALS.values()
    for gender in GENDERS
    for continuing in (False, True)
}
_FORMS.update({head.lemma: head for head in _HEADS})
_FORMS.update({plural: head for head, plural in PLURALS.items()})
_NEGATIVE_SUFFIXES = {inflect_one(Occurrence(NEGATIVO, gender)).form for gender in GENDERS}


def _small(words: list[Lexeme]) -> UnsignedNumeral:
    if len(words) == 1:
        return words[0]
    if len(words) in (2, 3) and words[0] in HUNDREDS:
        return NumeralPhrase(None, words[0], _small(words[1:]))
    if len(words) == 2:
        return TensCompound(*words)
    raise ValueError("expected a Spanish cardinal below a thousand")


def _phrase(words: list[Lexeme], millardo: bool) -> UnsignedNumeral:
    head = max((w for w in words if w in _HEADS), key=_HEADS.__getitem__, default=None)
    if head is None:
        return _small(words)
    if words.count(head) != 1:
        raise ValueError("repeated scale head")
    i = words.index(head)
    # A long-scale noun can take a thousands phrase before it. Inserting
    # millardo splits the millones block into two three-digit blocks.
    if head == MIL and i == 0:
        pre_head = None
    elif head == MIL or (millardo and _HEADS[head] in (10**6, MILLARDO)):
        if any(w in _HEADS for w in words[:i]):
            raise ValueError("expected a pre-head dependent below a thousand")
        pre_head = _small(words[:i])
    else:
        if any(w in _HEADS and w != MIL for w in words[:i]):
            raise ValueError("expected a pre-head dependent below a million")
        pre_head = _phrase(words[:i], millardo)
    post_head = _phrase(words[i + 1:], millardo) if i + 1 < len(words) else None
    return NumeralPhrase(pre_head, head, post_head)


def candidates(text: str, *, gender: Optional[str] = None,
               millardo: Optional[bool] = None,
               menos_or_negativo: Optional[str] = None) -> Iterator[Match[LexicalTree]]:
    if gender is not None and gender not in GENDERS:
        raise ValueError("gender must be standalone, masculine or feminine")
    if millardo is not None and not isinstance(millardo, bool):
        raise TypeError("millardo must be a boolean")
    if menos_or_negativo not in (None, "menos", "negativo"):
        raise ValueError("menos_or_negativo must be menos or negativo")
    prefix = MINUS.lemma + " "
    marker = MINUS if text.startswith(prefix) else None
    words = text.removeprefix(prefix).split()
    if words and words[-1] in _NEGATIVE_SUFFIXES:
        if marker is not None:
            return
        words.pop()
        marker = NEGATIVO
    if marker is not None and menos_or_negativo not in (None, marker.lemma):
        return
    try:
        tokens = [_FORMS[w] for w in words if w != AND.lemma]
        uses_millardo = SCALE[MILLARDO] in tokens
        if uses_millardo and millardo is False:
            return
        magnitude = _phrase(tokens, uses_millardo or bool(millardo))
        phrase = NegativePhrase(marker, magnitude) if marker else magnitude
    except (KeyError, ValueError):
        return
    for agreement in GENDERS if gender is None else (gender,):
        lemmas, surface, changes = render(phrase, gender=agreement)
        if surface == text:
            yield Match(phrase, lemmas, surface, changes)
