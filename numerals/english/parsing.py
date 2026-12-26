"""Recognise English signs, ordinal endings, spellings and alternative word orders."""

import re
from collections.abc import Iterator
from typing import Optional

from ..parsing.recognition import Match, flags
from .lexicon import (
    AND,
    CARDINAL_WORDS,
    COUNTING_HEADS,
    DIGIT_WORDS,
    DOZEN,
    HALF,
    HUNDRED,
    NEGATIVE,
    ONE,
    PLURALS,
    SCORE,
    A,
    Lexeme,
)
from .realisation import ordinal_form, render
from .scales import SCALE
from .syntax import (
    Cardinal,
    HalfPhrase,
    NegativePhrase,
    NumeralPhrase,
    PostposedHalfPhrase,
    TensCompound,
    UnsignedNumeral,
)

_CARDINALS = (*CARDINAL_WORDS, *SCALE.values())
_FORMS = {word.lemma: word for word in (*_CARDINALS, A, *COUNTING_HEADS, HALF)}
_FORMS.update({form: head for head, form in PLURALS.items()})
_ORDINALS = {ordinal_form(word.lemma): word.lemma for word in _CARDINALS}
_HEADS = {word: unit for unit, word in SCALE.items()}
_FUSED_SCORE = re.compile(r"(?<=\w)score\b")


def _phrase(words: list[Lexeme], inverted: bool, *, independent: bool = True) -> UnsignedNumeral:
    """A complete count can use 'fifteen hundred'. A block within a count cannot."""
    head = max((word for word in words if word in _HEADS), key=_HEADS.__getitem__, default=None)
    if head is None:
        if len(words) == 1 and words[0] in CARDINAL_WORDS:
            return words[0]
        if len(words) == 2:
            a, b = words
            return TensCompound(b, a) if inverted else TensCompound(a, b)
        raise ValueError("expected a cardinal constituent")
    if words.count(head) != 1:
        raise ValueError("repeated scale head")
    i = words.index(head)
    pre_head = _block(words[:i], inverted)
    if head == HUNDRED and not independent and pre_head not in DIGIT_WORDS:
        raise ValueError("a nested hundred requires a single digit")
    post_head = _phrase(words[i + 1:], inverted, independent=False) if i + 1 < len(words) else None
    return NumeralPhrase(pre_head, head, post_head)


def _block(words: list[Lexeme], inverted: bool) -> UnsignedNumeral:
    """The pre-head dependent of a short-scale head is at most a hundreds phrase."""
    if any(word in _HEADS and word != HUNDRED for word in words):
        raise ValueError("expected a single short-scale block")
    return _phrase(words, inverted, independent=False)


def _count(words: list[Lexeme], inverted: bool) -> UnsignedNumeral:
    return A if words == [A] else _phrase(words, inverted)


def _magnitude(words: list[Lexeme], inverted: bool) -> UnsignedNumeral:
    """Recognise grouping only around a complete count."""
    match words:
        case [half, article, head] if (half, article) == (HALF, A):
            if head == DOZEN or (head in _HEADS and head != HUNDRED):
                return HalfPhrase(head)
        case [*pre_head, head, article, half] if (head, article, half) == (DOZEN, A, HALF):
            count = _count(pre_head, inverted)
            if count != ONE:
                return PostposedHalfPhrase(NumeralPhrase(count, head))
        case [*whole, article, half, head] if (article, half) == (A, HALF):
            if head == DOZEN:
                return HalfPhrase(head, _phrase(whole, inverted))
            if head in _HEADS and head != HUNDRED:
                return HalfPhrase(head, _block(whole, inverted))
        case [*pre_head, head, post_head] if head == SCORE:
            return NumeralPhrase(_count(pre_head, inverted), head, post_head)
        case [*pre_head, head] if head in COUNTING_HEADS:
            return NumeralPhrase(_count(pre_head, inverted), head)
    return _phrase(words, inverted)


def candidates(text: str, *, ordinal: Optional[bool] = None,
               inverted: Optional[bool] = None, fuse_score: Optional[bool] = None,
               context: Optional[str] = None) -> Iterator[Match[Cardinal]]:
    ordinals = flags(ordinal, "ordinal")
    orders = flags(inverted, "inverted")
    if ordinal and inverted:
        raise ValueError("inverted order is supported for cardinals only")
    if context not in (None, "number", "things"):
        raise ValueError(f"unknown English cardinal context {context!r}")
    if context == "things" and ordinal:
        raise ValueError("counting things requires a cardinal count")
    prefix = NEGATIVE.lemma + " "
    negative = text.startswith(prefix)
    # Recover the word boundary before parsing. Rendering checks the original spelling.
    spaced, joins = _FUSED_SCORE.subn(" score", text.removeprefix(prefix))
    if fuse_score is None:
        fuse_score = bool(joins)
    elif not isinstance(fuse_score, bool):
        raise TypeError("fuse_score must be a boolean")
    words = spaced.replace("-", " ").split()
    if not words:
        return
    is_ordinal = words[-1] in _ORDINALS
    if is_ordinal not in ordinals:
        return
    if is_ordinal:
        words[-1] = _ORDINALS[words[-1]]
    try:
        tokens = [_FORMS[w] for w in words if w != AND.lemma]
    except KeyError:
        return
    grouped = any(word in COUNTING_HEADS for word in tokens)
    if context is None:
        context = "things" if grouped else "number"
    if (grouped and context != "things") or (negative and context == "things"):
        return
    if is_ordinal and (context == "things" or HALF in tokens):
        return
    for order in orders:
        if order and is_ordinal:
            continue
        try:
            phrase = _magnitude(tokens, order)
            if negative:
                phrase = NegativePhrase(NEGATIVE, phrase)
            lemmas, surface, changes = render(phrase, ordinal=is_ordinal, inverted=order, fuse_score=fuse_score)
        except ValueError:
            continue
        if surface == text:
            yield Match(phrase, lemmas, surface, changes)
