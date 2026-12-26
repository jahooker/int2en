"""Japanese integer readings, with an inspectable derivation. Python 3.10+.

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
from dataclasses import dataclass, field
from typing import Optional

# 1. Composition. No spellings or pronunciation decisions here.

GROUP = 10**4
LARGE_UNITS = (GROUP**3, GROUP**2, GROUP)
UNITS = LARGE_UNITS + (1000, 100, 10)
LIMIT = LARGE_UNITS[0] * GROUP  # exclusive


@dataclass(frozen=True)
class Place:
    """A product plus an optional lower-order part. Leaves are single digits."""

    coefficient: int | Place
    unit: int
    remainder: int | Place

    def __str__(self) -> str:
        left = self.coefficient
        factor = f"({left})" if isinstance(left, Place) else str(left)
        product = f"{factor} × {self.unit:,}"
        return f"{product} + {self.remainder}" if self.remainder else product


@dataclass(frozen=True)
class Composition:
    value: int
    magnitude: int | Place

    def __str__(self) -> str:
        return f"−({self.magnitude})" if self.value < 0 else str(self.magnitude)


def _decompose(n: int) -> int | Place:
    if n < 10:
        return n
    unit = next(u for u in UNITS if u <= n)
    q, r = divmod(n, unit)
    return Place(_decompose(q), unit, _decompose(r))


def compose(n: int) -> Composition:
    """Split at the largest applicable Japanese unit."""
    if isinstance(n, bool) or not isinstance(n, int):
        raise TypeError("expected an integer, excluding bool")
    if abs(n) >= LIMIT:
        raise ValueError(f"magnitude must be below {LIMIT:,} (京)")
    return Composition(n, _decompose(abs(n)))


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
    """In 十二 the head is 十, the tail is 二 and the coefficient is silent."""

    coefficient: Optional[UnsignedNumeral]
    head: Lexeme
    tail: Optional[UnsignedNumeral] = None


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


def _numeral(node: int | Place, *, high: bool = False,
             final: Optional[str] = None) -> UnsignedNumeral:
    """Only the rightmost lexeme can take a counter-specific reading."""
    if isinstance(node, int):
        digit = LEXICON[node]
        return digit if final is None else Lexeme(digit.kanji, final)
    q, unit, r = node.coefficient, node.unit, node.remainder
    # The arithmetic still contains 1 × 10, 1 × 100 and 1 × 1000.
    # In a higher four-digit block we choose explicit 一千, as in 一千万.
    large = unit in LARGE_UNITS
    say_one = large or (high and unit == 1000)
    coefficient = _numeral(q, high=large) if q != 1 or say_one else None
    head = LEXICON[unit]
    tail = _numeral(r, high=high, final=final) if r else None
    if tail is None and final is not None:
        head = Lexeme(head.kanji, final)
    return NumeralPhrase(coefficient, head, tail)


# A context can select a whole word (二十歳) or just a final digit (十四人).
# Both choices precede the sound rules.
@dataclass(frozen=True)
class Context:
    maximum: int
    suffix: Lexeme
    whole: dict[int, str]
    final: dict[int, str | tuple[Optional[str], ...]]

    def final_readings(self, n: int) -> tuple[Optional[str], ...]:
        """None leaves the ordinary numeral reading in place."""
        choice = self.final.get(n % 10)
        return choice if isinstance(choice, tuple) else (choice,)


CONTEXTS = {
    "things": Context(10, Lexeme("つ", "つ"), {
        1: "ひとつ", 2: "ふたつ", 3: "みっつ", 4: "よっつ", 5: "いつつ",
        6: "むっつ", 7: "ななつ", 8: "やっつ", 9: "ここのつ", 10: "とお",
    }, {}),
    "long_objects": Context(LIMIT - 1, Lexeme("本", "ほん"), {}, {7: (None, "しち")}),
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


def lexicalise(tree: Composition, *, context: str = "number") -> LexicalTree:
    """Choose the default lexical tree for this context."""
    return next(_lexicalisations(tree, context=context))


def _lexicalisations(tree: Composition, *, context: str) -> Iterator[LexicalTree]:
    if not isinstance(context, str):
        raise TypeError("context must be a string")
    n = tree.value
    if context == "number":
        numeral = _numeral(tree.magnitude)
        yield NegativePhrase(MINUS, numeral) if n < 0 else numeral
        return
    if context not in CONTEXTS:
        raise ValueError(f"unknown context {context!r}")
    spec = CONTEXTS[context]
    if not 1 <= n <= spec.maximum:
        raise ValueError(f"{context} requires 1 to {spec.maximum:,}")
    if n in spec.whole:
        # Native ten things is 十 (とお), with no つ.
        ending = "" if (context, n) == ("things", 10) else spec.suffix.kanji
        spelling = _numeral(tree.magnitude).kanji + ending
        reading = spec.whole[n]
        yield Lexeme(spelling, reading, note=f"{spelling} has the whole-word reading {reading}.")
        return
    for final in spec.final_readings(n):
        numeral = _numeral(tree.magnitude, final=final)
        note = ""
        if final is not None:
            last = numeral
            while isinstance(last, NumeralPhrase):
                last = last.tail or last.head
            note = f"Final {last.kanji} takes {final} before {spec.suffix.kanji}."
        yield CounterPhrase(numeral, spec.suffix, note=note)


# 3. Linearisation and spelling. Sound changes leave the kanji untouched.

def linearise(tree: LexicalTree) -> tuple[Lexeme, ...]:
    """Order the selected lexemes before applying any sound rules."""
    match tree:
        case Lexeme():
            return (tree,)
        case NegativePhrase(marker, complement):
            return (marker, *linearise(complement))
        case CounterPhrase(numeral, counter):
            return (*linearise(numeral), counter)
        case NumeralPhrase(coefficient, head, tail):
            prefix = linearise(coefficient) if coefficient is not None else ()
            suffix = linearise(tail) if tail is not None else ()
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

# Store only the replacement initial kana. In ひゃく → ぴゃく this leaves
# ゃ untouched and lets the next boundary independently change く.
VOICED = {
    ("三", "百"): "び", ("三", "千"): "ぜ",
    ("三", "本"): "ぼ", ("千", "本"): "ぼ", ("万", "本"): "ぼ",
}
GEMINATING = {
    "百": (("六", "八"), "ぴ"),
    "千": (("一", "八"), ""),
    "兆": (("一", "八", "十"), ""),
    "歳": (("一", "八", "十"), ""),
    "分": (("一", "六", "八", "十"), "ぷ"),
    "本": (("一", "六", "八", "十", "百"), "ぽ"),
}


@dataclass(frozen=True)
class Change:
    """One boundary in isolation, with both words shown for context."""

    index: int  # zero-based position of the left word
    before: tuple[str, str]
    after: tuple[str, str]
    reason: str

    def __str__(self) -> str:
        return f"{' + '.join(self.before)} → {''.join(self.after)}  ({self.reason})"


@dataclass(frozen=True)
class _Edit:
    index: int
    reason: str
    geminate: int = 0  # number of final kana replaced by っ on the left
    initial: str = ""  # replacement for the first kana on the right, if any


def _boundary(i: int, left: Lexeme, right: Lexeme) -> tuple[Optional[_Edit], ...]:
    """Choose local edits from the original neighbours, default first."""
    a, b = left.kanji, right.kanji
    if (a, b) in VOICED:
        return (_Edit(i, f"voicing after {a} in {a}{b}", initial=VOICED[a, b]),)
    if b == "分" and a in ("三", "四"):
        return (_Edit(i, "分 takes ぷん after 三 or 四", initial="ぷ"),)
    triggers, initial = GEMINATING.get(b, ((), ""))
    if a not in triggers:
        return (None,)

    reason = "っ marks a long consonant"
    if initial:
        reason += f", with {right.kana[0]} → {initial} in {b}"
    default = _Edit(i, reason, geminate=1, initial=initial)
    if b == "本" and a in ("八", "百"):
        return default, None
    if b == "本" and a == "十":
        # じゅっ replaces う, whereas じっ replaces ゅう.
        return default, _Edit(i, "十 also takes じっ before 本", geminate=2, initial=initial)
    return (default,)


def _part(kana: str, initial: str = "", geminate: int = 0) -> str:
    """Join disjoint edits around the untouched middle of one lexeme."""
    start = len(initial)
    stop = len(kana) - geminate
    if start > stop:
        raise ValueError(f"overlapping boundary edits in {kana}")
    return initial + kana[start:stop] + ("っ" if geminate else "")


@dataclass(frozen=True)
class Surface:
    parts: tuple[str, ...]
    changes: tuple[Change, ...]

    @property
    def hiragana(self) -> str:
        return "".join(self.parts)


def _surface(words: tuple[Lexeme, ...], edits: tuple[_Edit, ...]) -> Surface:
    """Combine both edges of each word once, independently of edit order."""
    boundaries = {edit.index: edit for edit in edits}
    parts = []
    changes = []
    for i, word in enumerate(words):
        left, right = boundaries.get(i - 1), boundaries.get(i)
        initial = left.initial if left else ""
        geminate = right.geminate if right else 0
        parts.append(_part(word.kana, initial, geminate))
        if right:
            # Show only this boundary's contribution to the surface.
            following = words[i + 1].kana
            after = (_part(word.kana, geminate=geminate), _part(following, right.initial))
            changes.append(Change(i, (word.kana, following), after, right.reason))
    return Surface(tuple(parts), tuple(changes))


def realise_all(words: tuple[Lexeme, ...]) -> Iterator[Surface]:
    """Choose independently at each boundary, then realise each combination."""
    choices = (_boundary(i, a, b) for i, (a, b) in enumerate(itertools.pairwise(words)))
    for combination in itertools.product(*choices):
        yield _surface(words, tuple(edit for edit in combination if edit is not None))


def realise(selection: tuple[Lexeme, ...] | Selection | LexicalTree) -> Surface:
    """Return the default surface and its independent boundary changes."""
    words = selection if isinstance(selection, tuple) else selection.words
    return next(realise_all(words))


# 5. Public API.

@dataclass(frozen=True)
class Analysis:
    tree: Composition
    lexical_tree: LexicalTree
    selection: Selection
    surface: Surface

    @property
    def hiragana(self) -> str:
        return self.surface.hiragana

    @property
    def kanji(self) -> str:
        return self.selection.kanji

    def explain(self) -> str:
        words = " + ".join(w.kana for w in self.selection.words)
        lines = [f"Composition  {self.tree}", f"Spelling     {self.kanji}"]
        if self.selection.note:
            lines.append(f"Selection    {self.selection.note}")
        lines.append(f"Lexemes      {words}")
        lines.extend(f"Sound rule   {c}" for c in self.surface.changes)
        lines.append(f"Reading      {self.hiragana}")
        return "\n".join(lines)


def analyses(tree: Composition, *, context: str) -> Iterator[Analysis]:
    """Enumerate lexical choices, then the pronunciations of each choice."""
    for phrase in _lexicalisations(tree, context=context):
        selection = Selection(linearise(phrase), phrase.note)
        for surface in realise_all(selection.words):
            yield Analysis(tree, phrase, selection, surface)


def analyse(n: int, *, context: str = "number") -> Analysis:
    """Expose the composition, lexical tree, ordered lexemes and surface reading."""
    return next(analyses(compose(n), context=context))
