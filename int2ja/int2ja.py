"""Japanese integer readings, with an inspectable derivation. Python 3.10+.

>>> int2ja(3_608)
'さんぜんろっぴゃくはち'
>>> int2ja(3_608, kanji=True)
'三千六百八'
>>> analyse(4, context="month").hiragana
'しがつ'
"""

from __future__ import annotations

import argparse
import itertools
import re
import sys
from collections.abc import Sequence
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
    """Split at the largest applicable unit, as in int2en."""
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


def lexicalise(tree: Composition, *, context: str = "number") -> LexicalTree:
    """Choose the expressed units, context-specific readings and any suffix."""
    if not isinstance(context, str):
        raise TypeError("context must be a string")
    n = tree.value
    if context == "number":
        numeral = _numeral(tree.magnitude)
        return NegativePhrase(MINUS, numeral) if n < 0 else numeral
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
        return Lexeme(spelling, reading, note=f"{spelling} has the whole-word reading {reading}.")
    final = spec.final.get(n % 10)
    numeral = _numeral(tree.magnitude, final=final)
    note = ""
    if final is not None:
        last = numeral
        while isinstance(last, NumeralPhrase):
            last = last.tail or last.head
        note = f"Final {last.kanji} takes {final} before {spec.suffix.kanji}."
    return CounterPhrase(numeral, spec.suffix, note=note)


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
    changes = []
    for i, (left, right) in enumerate(itertools.pairwise(words)):
        change = _boundary(i, left, right)
        if change:
            parts[i:i + 2] = change.after
            changes.append(change)
    return Surface(tuple(parts), tuple(changes))


# 5. Public API and command line.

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


def analyse(n: int, *, context: str = "number") -> Analysis:
    """Expose the composition, lexical tree, ordered lexemes and surface reading."""
    tree = compose(n)
    lexical_tree = lexicalise(tree, context=context)
    words = linearise(lexical_tree)
    return Analysis(tree, lexical_tree, Selection(words, lexical_tree.note), realise(words))


def int2ja(n: int, *, kanji: bool = False, context: str = "number") -> str:
    """Return hiragana by default, or the conventional spelling with kanji=True."""
    if not isinstance(kanji, bool):
        raise TypeError("kanji must be a boolean")
    tree = compose(n)
    words = linearise(lexicalise(tree, context=context))
    return orthography(words) if kanji else realise(words).hiragana


def main(argv: Optional[Sequence[str]] = None) -> None:
    parser = argparse.ArgumentParser(description="Read integers in Japanese.")
    parser.add_argument("numbers", nargs="+", type=int, metavar="N")
    parser.add_argument("-c", "--context", choices=["number", *CONTEXTS], default="number")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("-k", "--kanji", action="store_true", help="show only the spelling")
    mode.add_argument("-b", "--both", action="store_true", help="show spelling and reading")
    mode.add_argument("-e", "--explain", action="store_true", help="show each derivation")
    # Older argparse versions mistake -1_000 for an option. Strip only valid
    # separators so malformed numbers still fail argument validation.
    if argv is None:
        argv = sys.argv[1:]
    args = parser.parse_args([
        arg.replace("_", "") if re.fullmatch(r"-\d+(?:_\d+)+", arg) else arg
        for arg in argv
    ])
    for n in args.numbers:
        try:
            result = analyse(n, context=args.context)
        except ValueError as error:
            parser.error(f"{n}: {error}")
        if args.explain:
            print(f"{n:,}\n{result.explain()}")
        elif args.both:
            print(f"{result.kanji}  {result.hiragana}")
        else:
            print(result.kanji if args.kanji else result.hiragana)


if __name__ == "__main__":
    main()
