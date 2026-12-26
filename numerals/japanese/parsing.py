"""Recognise Japanese numeral readings across scripts and counter contexts."""

from collections.abc import Iterator
from typing import NamedTuple, Optional

from ..parsing.recognition import flags
from .realisation import (
    CONTEXTS,
    LARGE_UNITS,
    LEXICON,
    MINUS,
    UNITS,
    Context,
    Lexeme,
    LexicalTree,
    NegativePhrase,
    NumeralPhrase,
    UnsignedNumeral,
    attach_counter,
    express_one,
    has_whole_reading,
    realise,
    whole_word,
)

_HEADS = {LEXICON[unit]: unit for unit in UNITS}


def _numeral_forms():
    # Keep the two sides of a changed boundary separate. E.g. ろっ still
    # supplies 6 and ぴゃく still supplies a scale. Re-realisation will check
    # whether each variant is licensed by its actual neighbours.
    kana = {word.kana: word for word in LEXICON.values()}
    kanji = {word.kanji: word for word in LEXICON.values()}
    for left in LEXICON.values():
        for right in LEXICON.values():
            a, b = realise((left, right)).parts
            kana[a], kana[b] = left, right
    return kana, kanji


_KANA, _KANJI = _numeral_forms()
# Each four-digit block has at most three digit-unit pairs and one digit.
_MAX_PARTS = (len(LARGE_UNITS) + 1) * 7 + len(LARGE_UNITS)


def _segments(text: str, forms: dict[str, Lexeme],
              budget: int = _MAX_PARTS) -> Iterator[list[Lexeme]]:
    if not text:
        yield []
        return
    if budget:
        for form, word in forms.items():
            if text.startswith(form):
                for tail in _segments(text[len(form):], forms, budget - 1):
                    yield [word, *tail]


def _counter_readings(text: str, spec: Context) -> Iterator[list[Lexeme]]:
    if text.endswith(spec.suffix.kana):
        yield from _segments(text.removesuffix(spec.suffix.kana), _KANA)

    # Only the final numeral touches the counter. Keep alternative readings
    # here so they cannot overwrite ordinary forms or affect other contexts.
    for n, word in LEXICON.items():
        left = Lexeme(word.kanji, spec.final.get(n % 10, word.kana))
        stem, ending = realise((left, spec.suffix)).parts
        if stem == word.kana and ending == spec.suffix.kana:
            continue
        if text.endswith(stem + ending):
            prefix = text.removesuffix(stem + ending)
            for tokens in _segments(prefix, _KANA, _MAX_PARTS - 1):
                yield [*tokens, word]


def _tokens(text: str, spec: Optional[Context], kanji: bool) -> Iterator[list[Lexeme]]:
    if spec is None:
        yield from _segments(text, _KANJI if kanji else _KANA)
    elif kanji:
        if text.endswith(spec.suffix.kanji):
            yield from _segments(text.removesuffix(spec.suffix.kanji), _KANJI)
    else:
        yield from _counter_readings(text, spec)


def _phrase(words: list[Lexeme], *, high: bool = False) -> UnsignedNumeral:
    """Read one block before a large unit, or one digit before a small unit."""
    head = max((w for w in words if w in _HEADS), key=_HEADS.__getitem__, default=None)
    if head is None:
        if len(words) == 1:
            return words[0]
        raise ValueError("expected a digit")
    unit = _HEADS[head]
    if words.count(head) != 1 or (high and unit in LARGE_UNITS):
        raise ValueError("unexpected unit within a Japanese block")
    i = words.index(head)
    if i == 0:
        if express_one(unit, high):
            raise ValueError("missing 一")
        pre_head = None
    else:
        pre_head = _phrase(words[:i], high=unit in LARGE_UNITS)
        if unit not in LARGE_UNITS and isinstance(pre_head, NumeralPhrase):
            raise ValueError("expected a single digit before a small unit")
        if pre_head == LEXICON[1] and not express_one(unit, high):
            raise ValueError("unexpected 一")
    post_head = _phrase(words[i + 1:], high=high) if i + 1 < len(words) else None
    return NumeralPhrase(pre_head, head, post_head)


def _phrases(text: str, name: str, written: bool) -> Iterator[LexicalTree]:
    """Recognise complete words and productive phrases independently."""
    spec = None if name == "number" else CONTEXTS[name]
    if spec is not None:
        for n, reading in spec.whole.items():
            if not 1 <= n <= spec.maximum or (not written and text != reading):
                continue
            word = whole_word(n, name)
            if not written or text == word.kanji:
                yield word

    minus = MINUS.kanji if written else MINUS.kana
    negative = spec is None and text.startswith(minus)
    unsigned = text.removeprefix(minus) if negative else text
    for tokens in _tokens(unsigned, spec, written):
        if LEXICON[0] in tokens and (negative or len(tokens) != 1):
            continue
        try:
            numeral = _phrase(tokens)
        except ValueError:
            continue
        if spec is not None:
            # A lexicalised reading such as はたち blocks the productive form.
            if has_whole_reading(numeral, spec):
                continue
            phrase = attach_counter(numeral, spec)
        elif negative:
            phrase = NegativePhrase(MINUS, numeral)
        else:
            phrase = numeral
        if (phrase.kanji if written else realise(phrase).hiragana) == text:
            yield phrase


class JapaneseMatch(NamedTuple):
    phrase: LexicalTree
    context: str
    kanji: bool


def candidates(text: str, *, context: Optional[str] = None,
               kanji: Optional[bool] = None) -> Iterator[JapaneseMatch]:
    contexts = ("number", *CONTEXTS)
    if context is not None:
        if not isinstance(context, str):
            raise TypeError("context must be a string")
        if context not in contexts:
            raise ValueError(f"unknown context {context!r}")
        contexts = (context,)
    for written in flags(kanji, "kanji"):
        for name in contexts:
            for phrase in _phrases(text, name, written):
                yield JapaneseMatch(phrase, name, written)
