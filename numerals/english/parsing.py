"""Recognise English signs, ordinal endings, spellings and alternative word orders."""

import re
from collections.abc import Iterator
from typing import Optional

from ..analysis import Analysis
from ..expressions import evaluate
from ..parsing.recognition import flags
from .generation import generate
from .grammar import EnglishAnalysis
from .lexicon import (
    AND,
    CARDINAL_WORDS,
    COUNTING_HEADS,
    HALF,
    NEGATIVE,
    PLURALS,
    SCORE,
    A,
    Lexeme,
)
from .realisation import ordinal_form, render
from .semantics import SCALE, interpret
from .syntax import (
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


def _phrase(words: list[Lexeme], inverted: bool) -> UnsignedNumeral:
    """Recover constituents before assigning them a numerical interpretation."""
    head = max((word for word in words if word in _HEADS), key=_HEADS.__getitem__, default=None)
    if head is not None:
        if words.count(head) != 1:
            raise ValueError("repeated scale head")
        i = words.index(head)
        coefficient = _phrase(words[:i], inverted)
        tail = _phrase(words[i + 1:], inverted) if i + 1 < len(words) else None
        return NumeralPhrase(coefficient, head, tail)
    if len(words) == 1:
        return words[0]
    if len(words) == 2:
        a, b = words
        return TensCompound(b, a) if inverted else TensCompound(a, b)
    raise ValueError("expected a cardinal constituent")


def _magnitude(words: list[Lexeme], inverted: bool) -> UnsignedNumeral:
    """Recover a grouping around the complete numeral. Rendering checks the conjunctions."""
    match words:
        case [half, article, head] if (half, article) == (HALF, A):
            return HalfPhrase(head)
        case [*coefficient, head, article, half] if (article, half) == (A, HALF):
            return PostposedHalfPhrase(NumeralPhrase(_phrase(coefficient, inverted), head))
        case [*whole, article, half, head] if (article, half) == (A, HALF):
            return HalfPhrase(head, _phrase(whole, inverted))
        case [*coefficient, head, tail] if head == SCORE:
            return NumeralPhrase(_phrase(coefficient, inverted), head, tail)
        case [*coefficient, head] if head in COUNTING_HEADS:
            return NumeralPhrase(_phrase(coefficient, inverted), head)
    return _phrase(words, inverted)


def candidates(text: str, *, ordinal: Optional[bool] = None,
               inverted: Optional[bool] = None, fuse_score: Optional[bool] = None,
               context: Optional[str] = None) -> Iterator[Analysis]:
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
    if context is None:
        context = "things" if any(head in tokens for head in COUNTING_HEADS) else "number"
    if is_ordinal and (context == "things" or HALF in tokens):
        return
    for order in orders:
        if order and is_ordinal:
            continue
        try:
            phrase = _magnitude(tokens, order)
            if negative:
                phrase = NegativePhrase(NEGATIVE, phrase)
            tree = interpret(phrase)
            # Local constituents can be well formed without forming a licensed
            # whole numeral. Check the actual structure before checking spelling.
            if phrase not in generate(evaluate(tree), context=context):
                continue
        except ValueError:
            continue
        lemmas, surface, changes = render(phrase, ordinal=is_ordinal, inverted=order, fuse_score=fuse_score)
        if surface == text:
            yield EnglishAnalysis(tree, lemmas, surface, changes, lexical_tree=phrase)
