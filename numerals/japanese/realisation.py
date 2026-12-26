"""Japanese integer readings, with an inspectable derivation. Python 3.10+.

>>> from numerals.japanese.realisation import analyse
>>> analyse(3_608).hiragana
'さんぜんろっぴゃくはち'
>>> analyse(3_608).kanji
'三千六百八'
>>> analyse(4, context="month").hiragana
'しがつ'
"""

from __future__ import annotations

import itertools
from collections.abc import Iterator
from dataclasses import dataclass, field, replace
from typing import TYPE_CHECKING, Optional

if TYPE_CHECKING:
    from ..interpretation.japanese_composition import (
        Analysis,
        Composition,
        Place,
        analyse,
        compose,
        lexicalise,
    )

# 1. Japanese units and the range of the vocabulary.

GROUP = 10**4
LARGE_UNITS = (GROUP**3, GROUP**2, GROUP)
UNITS = LARGE_UNITS + (1000, 100, 10)
LIMIT = LARGE_UNITS[0] * GROUP  # exclusive


def _split(n: int) -> tuple[int, int, int]:
    unit = next(u for u in UNITS if u <= n)
    q, r = divmod(n, unit)
    return q, unit, r


def _check(n: int) -> None:
    if isinstance(n, bool) or not isinstance(n, int):
        raise TypeError("expected an integer, excluding bool")
    if abs(n) >= LIMIT:
        raise ValueError(f"magnitude must be below {LIMIT:,} (京)")


# 2. Lexical selection. Store the ordinary reading alongside its spelling.

@dataclass(frozen=True)
class _LexicalNode:
    # Selection notes explain a choice without changing lexical identity.
    note: str = field(default="", kw_only=True, compare=False, repr=False)

    @property
    def words(self) -> tuple[Lexeme, ...]:
        """The ordered lexemes, for callers inspecting the original selection."""
        return linearise(self)


@dataclass(frozen=True)
class Lexeme(_LexicalNode):
    kanji: str
    kana: str


class _Phrase(_LexicalNode):
    @property
    def kanji(self) -> str:
        return orthography(self.words)


@dataclass(frozen=True)
class NumeralPhrase(_Phrase):
    """In 十二, 十 is the head and 二 is its post-head dependent."""

    pre_head: Optional[UnsignedNumeral]
    head: Lexeme
    post_head: Optional[UnsignedNumeral] = None


UnsignedNumeral = Lexeme | NumeralPhrase


@dataclass(frozen=True)
class CounterPhrase(_Phrase):
    numeral: UnsignedNumeral
    counter: Lexeme


@dataclass(frozen=True)
class NegativePhrase(_Phrase):
    marker: Lexeme
    complement: UnsignedNumeral


LexicalTree = UnsignedNumeral | CounterPhrase | NegativePhrase


MINUS = Lexeme("−", "まいなす")
LEXICON = {
    0: Lexeme("零", "れい"),
    1: Lexeme("一", "いち"),
    2: Lexeme("二", "に"),
    3: Lexeme("三", "さん"),
    4: Lexeme("四", "よん"),
    5: Lexeme("五", "ご"),
    6: Lexeme("六", "ろく"),
    7: Lexeme("七", "なな"),
    8: Lexeme("八", "はち"),
    9: Lexeme("九", "きゅう"),
    10: Lexeme("十", "じゅう"),
    100: Lexeme("百", "ひゃく"),
    1000: Lexeme("千", "せん"),
    GROUP: Lexeme("万", "まん"),
    GROUP**2: Lexeme("億", "おく"),
    GROUP**3: Lexeme("兆", "ちょう"),
}
_FINAL_DIGITS = {word.kanji: n % 10 for n, word in LEXICON.items()}


def express_one(unit: int, high: bool) -> bool:
    """Use 一 before large units and before 千 within a higher block, as in 一千万."""
    return unit in LARGE_UNITS or (high and unit == 1000)


def _numeral(n: int, *, high: bool = False) -> UnsignedNumeral:
    if n < 10:
        return LEXICON[n]
    q, unit, r = _split(n)
    pre_head = None
    if q != 1 or express_one(unit, high):
        pre_head = _numeral(q, high=unit in LARGE_UNITS)
    post_head = _numeral(r, high=high) if r else None
    return NumeralPhrase(pre_head, LEXICON[unit], post_head)


# A context can select a whole word (二十歳) or just a final digit (十四人).
# Both choices precede the sound rules.
@dataclass(frozen=True)
class Context:
    maximum: int
    suffix: Lexeme
    whole: dict[int, str]
    final: dict[int, str]


CONTEXTS = {
    "things": Context(10, Lexeme("つ", "つ"), {
        1: "ひとつ", 2: "ふたつ", 3: "みっつ", 4: "よっつ", 5: "いつつ",
        6: "むっつ", 7: "ななつ", 8: "やっつ", 9: "ここのつ", 10: "とお",
    }, {}),
    "people": Context(LIMIT - 1, Lexeme("人", "にん"),
                      {1: "ひとり", 2: "ふたり"}, {4: "よ"}),
    "age": Context(LIMIT - 1, Lexeme("歳", "さい"), {20: "はたち"}, {}),
    "hour": Context(12, Lexeme("時", "じ"), {}, {4: "よ", 7: "しち", 9: "く"}),
    "minute": Context(59, Lexeme("分", "ふん"), {}, {}),
    "month": Context(12, Lexeme("月", "がつ"), {}, {4: "し", 7: "しち", 9: "く"}),
    "day": Context(31, Lexeme("日", "にち"), {
        1: "ついたち", 2: "ふつか", 3: "みっか", 4: "よっか", 5: "いつか",
        6: "むいか", 7: "なのか", 8: "ようか", 9: "ここのか", 10: "とおか",
        14: "じゅうよっか", 20: "はつか", 24: "にじゅうよっか",
    }, {7: "しち", 9: "く"}),
}


def _with_final(phrase: UnsignedNumeral, kana: str) -> UnsignedNumeral:
    """Only the rightmost lexeme takes the counter-specific reading."""
    if isinstance(phrase, Lexeme):
        return replace(phrase, kana=kana)
    if phrase.post_head is None:
        return replace(phrase, head=replace(phrase.head, kana=kana))
    return replace(phrase, post_head=_with_final(phrase.post_head, kana))


def has_whole_reading(numeral: UnsignedNumeral, spec: Context) -> bool:
    """A whole-word entry blocks the regular counter reading for the same numeral."""
    spelling = numeral.kanji
    return any(_numeral(n).kanji == spelling for n in spec.whole)


def whole_word(n: int, context: str) -> Lexeme:
    """Look up an indivisible counter reading, including 十 without つ."""
    spec = CONTEXTS[context]
    ending = "" if (context, n) == ("things", 10) else spec.suffix.kanji
    spelling = _numeral(n).kanji + ending
    reading = spec.whole[n]
    return Lexeme(spelling, reading, note=f"{spelling} has the whole-word reading {reading}.")


def attach_counter(numeral: UnsignedNumeral, spec: Context) -> CounterPhrase:
    """Select the final reading from the last lexeme of a productive phrase."""
    last = numeral
    while isinstance(last, NumeralPhrase):
        last = last.post_head or last.head
    final = spec.final.get(_FINAL_DIGITS[last.kanji])
    note = ""
    if final is not None:
        numeral = _with_final(numeral, final)
        note = f"Final {last.kanji} takes {final} before {spec.suffix.kanji}."
    return CounterPhrase(numeral, spec.suffix, note=note)


def generate(n: int, *, context: str = "number") -> Iterator[LexicalTree]:
    """Select a whole word or attach the counter to a numeral."""
    _check(n)
    if not isinstance(context, str):
        raise TypeError("context must be a string")
    if context == "number":
        numeral = _numeral(abs(n))
        yield NegativePhrase(MINUS, numeral) if n < 0 else numeral
        return
    if context not in CONTEXTS:
        raise ValueError(f"unknown context {context!r}")
    spec = CONTEXTS[context]
    if not 1 <= n <= spec.maximum:
        raise ValueError(f"{context} requires 1 to {spec.maximum:,}")
    if n in spec.whole:
        yield whole_word(n, context)
    else:
        yield attach_counter(_numeral(n), spec)


# 3. Linearisation and spelling. Sound changes leave the kanji untouched.

def linearise(tree: _LexicalNode) -> tuple[Lexeme, ...]:
    """Order the selected lexemes before applying any sound rules."""
    match tree:
        case Lexeme():
            return (tree,)
        case NegativePhrase(marker, complement):
            return (marker, *linearise(complement))
        case CounterPhrase(numeral, counter):
            return (*linearise(numeral), counter)
        case NumeralPhrase(pre_head, head, post_head):
            prefix = linearise(pre_head) if pre_head is not None else ()
            suffix = linearise(post_head) if post_head is not None else ()
            return (*prefix, head, *suffix)
        case _:
            raise TypeError("expected a Japanese lexical tree")


def orthography(words: tuple[Lexeme, ...]) -> str:
    return "".join(word.kanji for word in words)


@dataclass(frozen=True)
class Selection:
    """The flat view of the selected lexemes and their explanation."""

    words: tuple[Lexeme, ...]
    note: str = ""

    @property
    def kanji(self) -> str:
        return orthography(self.words)


# 4. Morphophonology. Only adjacent lexical identities license an alternation.
# For example, both さん and よん end in ん, but only 三 voices 百.

VOICED = {"百": "びゃく", "千": "ぜん"}
GEMINATING = {
    "百": (("六", "八"), "ぴゃく"),
    "千": (("一", "八"), "せん"),
    "兆": (("一", "八", "十"), "ちょう"),
    "歳": (("一", "八", "十"), "さい"),
    "分": (("一", "六", "八", "十"), "ぷん"),
}


@dataclass(frozen=True)
class Change:
    index: int  # zero-based position of the left word
    before: tuple[str, str]
    after: tuple[str, str]
    reason: str

    def __str__(self) -> str:
        return f"{' + '.join(self.before)} → {''.join(self.after)}  ({self.reason})"


def _boundary(i: int, left: Lexeme, right: Lexeme) -> Optional[Change]:
    a, b = left.kanji, right.kanji
    before = (left.kana, right.kana)
    if a == "三" and b in VOICED:
        after = (left.kana, VOICED[b])
        return Change(i, before, after, f"voicing after 三 in 三{b}")
    if b == "分" and a in ("三", "四"):
        return Change(i, before, (left.kana, "ぷん"), "分 takes ぷん after 三 or 四")
    if b in GEMINATING:
        triggers, unit_form = GEMINATING[b]
        if a in triggers:
            # For these four stems the final kana is ち, く or う.
            after = (left.kana[:-1] + "っ", unit_form)
            reason = "っ marks a long consonant"
            if unit_form != right.kana:
                reason += f", with {unit_form} as the form of {b}"
            return Change(i, before, after, reason)
    return None


@dataclass(frozen=True)
class Surface:
    parts: tuple[str, ...]
    changes: tuple[Change, ...]

    @property
    def hiragana(self) -> str:
        return "".join(self.parts)


def realise(selection: tuple[Lexeme, ...] | Selection | LexicalTree) -> Surface:
    """Return surface kana and a record of the licensed boundary changes."""
    words = selection if isinstance(selection, tuple) else selection.words
    parts = [word.kana for word in words]
    changes: list[Change] = []
    for i, (left, right) in enumerate(itertools.pairwise(words)):
        change = _boundary(i, left, right)
        if change:
            parts[i:i + 2] = change.after
            changes.append(change)
    return Surface(tuple(parts), tuple(changes))


def lexeme_count(phrase: LexicalTree) -> int:
    """Count the expressed lexemes before sound changes."""
    return len(linearise(phrase))


def syllable_count(phrase: LexicalTree) -> int:
    """Count syllables within each realised numeral or counter part."""
    # Within this vocabulary, small glides, ん, っ and vowel extensions
    # belong to the preceding syllable. Initial vowels start a new part,
    # e.g. the お in じゅう + おく.
    return sum(1 + sum(kana not in "ゃゅょんっいうお" for kana in part[1:])
               for part in realise(phrase).parts)


def __getattr__(name: str):
    """Keep the standalone explanation API available at its original import path."""
    if name in ("Place", "Composition", "compose", "lexicalise", "Analysis", "analyse"):
        from numerals.interpretation import japanese_composition
        return getattr(japanese_composition, name)
    raise AttributeError(name)
