"""Recognise English signs, ordinal endings and alternative word orders."""

from collections.abc import Iterator
from typing import Optional

from ..analysis import Analysis
from ..expressions import evaluate
from ..parsing.recognition import flags
from .generation import generate
from .grammar import EnglishAnalysis
from .lexicon import AND, CARDINAL_WORDS, NEGATIVE, Lexeme
from .realisation import ordinal_form, render
from .semantics import SCALE, interpret
from .syntax import NegativePhrase, NumeralPhrase, TensCompound, UnsignedNumeral

_FORMS = {word.lemma: word for word in (*CARDINAL_WORDS, *SCALE.values())}
_ORDINALS = {ordinal_form(word): word for word in _FORMS}
_HEADS = {word: unit for unit, word in SCALE.items()}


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


def candidates(text: str, *, ordinal: Optional[bool] = None,
               inverted: Optional[bool] = None) -> Iterator[Analysis]:
    ordinals = flags(ordinal, "ordinal")
    orders = flags(inverted, "inverted")
    if ordinal and inverted:
        raise ValueError("inverted order is supported for cardinals only")
    prefix = NEGATIVE.lemma + " "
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
        tokens = [_FORMS[w] for w in words if w != AND.lemma]
    except KeyError:
        return
    for order in orders:
        if order and is_ordinal:
            continue
        try:
            phrase = _phrase(tokens, order)
            if negative:
                phrase = NegativePhrase(NEGATIVE, phrase)
            tree = interpret(phrase)
            # Local constituents can be well formed without forming a licensed
            # whole numeral. Check the actual structure before checking spelling.
            if phrase not in generate(evaluate(tree)):
                continue
        except ValueError:
            continue
        lemmas, surface, changes = render(phrase, ordinal=is_ordinal, inverted=order)
        if surface == text:
            yield EnglishAnalysis(tree, lemmas, surface, changes, lexical_tree=phrase)
