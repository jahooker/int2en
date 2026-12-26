"""Linearisation, inflection and orthography of English phrases."""

from collections.abc import Callable, Iterator, Mapping
from dataclasses import dataclass
from typing import Generic, Optional, TypeVar

from .clitics import Ordinal
from .lexicon import (
    AND,
    COUNTING_HEADS,
    DIGIT_WORDS,
    HALF,
    ONE,
    PLURALS,
    SCORE,
    STANDALONE_WORDS,
    TENS_WORDS,
    A,
    Lexeme,
    syllables,
)
from .syntax import (
    HalfPhrase,
    LexicalTree,
    NegativePhrase,
    NumeralPhrase,
    PostposedHalfPhrase,
    SequencePhrase,
    TensCompound,
    UnsignedNumeral,
)

T = TypeVar("T")


@dataclass(frozen=True)
class Lineariser(Generic[T]):
    """Walk the same phrase structure for individual lexemes or Writer's grouped parts."""

    word: Callable[[Lexeme], tuple[T, ...]]
    compound: Callable[[Lexeme, Optional[Lexeme]], tuple[T, ...]]
    negative: Callable[[Lexeme, tuple[T, ...]], tuple[T, ...]]
    headed: Callable[[tuple[T, ...], Lexeme, Optional[UnsignedNumeral]], tuple[T, ...]]
    group: Callable[[tuple[T, ...], tuple[T, ...]], tuple[T, ...]] = lambda whole, ending: whole + ending

    def __call__(self, tree: LexicalTree, *, omit_initial_one: bool = False) -> tuple[T, ...]:
        match tree:
            case Lexeme() if tree in TENS_WORDS:
                return self.compound(tree, None)
            case Lexeme():
                return self.word(tree)
            case NegativePhrase(marker, complement):
                return self.negative(marker, self(complement))
            case SequencePhrase(parts):
                return tuple(item for part in parts for item in self(part))
            case TensCompound(tens, units):
                return self.compound(tens, units)
            case PostposedHalfPhrase(whole):
                return self.group(self(whole), (*self.word(AND), *self.word(A), *self.word(HALF)))
            case HalfPhrase(head, whole):
                ending = (HALF, A, head) if whole is None else (AND, A, HALF, head)
                return self.group(() if whole is None else self(whole),
                                  tuple(item for word in ending for item in self.word(word)))
            case NumeralPhrase(pre_head, head, post_head):
                omit = omit_initial_one and pre_head == ONE
                count = () if omit else self(pre_head)
                if head == SCORE and post_head is not None:
                    return self.group(self.headed(count, head, None), (*self.word(AND), *self(post_head)))
                prefix = self.headed(count, head, post_head)
                return prefix if post_head is None else (*prefix, *self(post_head))
            case _:
                raise TypeError("expected an English lexical tree")


def _headed(pre_head: tuple[Lexeme, ...], head: Lexeme,
            post_head: Optional[UnsignedNumeral]) -> tuple[Lexeme, ...]:
    # 'one thousand and five', but 'one thousand five hundred'.
    if isinstance(post_head, (Lexeme, TensCompound)):
        return (*pre_head, head, AND)
    return (*pre_head, head)


def linearise(tree: LexicalTree, *, inverted: bool = False,
              omit_initial_one: bool = False) -> tuple[Lexeme, ...]:
    """Order the lexemes and supply conjunctions from the phrase structure."""
    def compound(tens: Lexeme, units: Optional[Lexeme]) -> tuple[Lexeme, ...]:
        if units is None:
            return (tens,)
        return (units, AND, tens) if inverted else (tens, units)

    order = Lineariser[Lexeme](
        word=lambda word: (word,),
        compound=compound,
        negative=lambda marker, complement: (marker, *complement),
        headed=_headed,
    )
    return order(tree, omit_initial_one=omit_initial_one)


def lexeme_count(phrase: LexicalTree, *, inverted: bool = False) -> int:
    """Count the lexemes supplied by linearisation, including conjunctions."""
    return len(linearise(phrase, inverted=inverted))


def syllable_count(phrase: LexicalTree, *, inverted: bool = False,
                   overrides: Optional[Mapping[str, int]] = None) -> int:
    """Count citation-form syllables, with optional counts keyed by lemma."""
    words = linearise(phrase, inverted=inverted)
    return sum(syllables(word, overrides) for word in words)


def ordinal_form(lemma: str, *, zero: str = "zeroth") -> str:
    return zero if lemma == "zero" else ((lemma,) + Ordinal())[0]


@dataclass(frozen=True)
class WordForm:
    lexeme: Lexeme
    form: str


def head_form(head: Lexeme, pre_head: tuple[str, ...]) -> str:
    """Use the head's plural form, if available, after a plural pre-head dependent."""
    if pre_head in ((), ("a",), ("one",), ("half", "a")):
        return head.lemma
    return PLURALS.get(head, head.lemma)


def inflect(lexemes: tuple[Lexeme, ...], *, ordinal: bool = False) -> tuple[WordForm, ...]:
    """Apply ordinal or plural inflection to the final lexeme."""
    forms = [WordForm(item, item.lemma) for item in lexemes]
    if ordinal:
        last = lexemes[-1]
        if any(head in lexemes for head in COUNTING_HEADS) or last in STANDALONE_WORDS or HALF in lexemes:
            raise ValueError("ordinal requires an ordinary English numeral")
        forms[-1] = WordForm(last, ordinal_form(last.lemma))
    elif lexemes and lexemes[-1] in PLURALS:
        last = lexemes[-1]
        pre_head = tuple(word.lemma for word in lexemes[:-1])
        forms[-1] = WordForm(last, head_form(last, pre_head))
    return tuple(forms)


def head_separator(prefix: str, head: Lexeme, *, fuse_score: bool) -> str:
    """Join score to the preceding numeral, keeping the article in 'a score' separate."""
    return "" if fuse_score and head == SCORE and prefix != A.lemma else " "


def orthography(words: tuple[WordForm, ...], *, fuse_score: bool = False) -> str:
    """Hyphenate tens and units and optionally join score to its pre-head dependent."""
    if not isinstance(fuse_score, bool):
        raise TypeError("fuse_score must be a boolean")
    pieces: list[str] = []
    for i, word in enumerate(words):
        if i:
            previous = words[i - 1]
            compound = previous.lexeme in TENS_WORDS and word.lexeme in DIGIT_WORDS
            pieces.append("-" if compound else head_separator(previous.form, word.lexeme, fuse_score=fuse_score))
        pieces.append(word.form)
    return "".join(pieces)


def segments(tree: LexicalTree) -> Iterator[LexicalTree]:
    """Keep word joining and hyphenation local to each sequence member."""
    if isinstance(tree, SequencePhrase):
        for part in tree.parts:
            yield from segments(part)
    else:
        yield tree


def render(phrase: LexicalTree, *, inverted: bool = False, ordinal: bool = False,
           omit_initial_one: bool = False, fuse_score: bool = False) -> tuple[tuple[str, ...], str, tuple[str, ...]]:
    """Keep the lemmas and inflection of one segment alongside the written form."""
    lexemes = linearise(phrase, inverted=inverted, omit_initial_one=omit_initial_one)
    words = inflect(lexemes, ordinal=ordinal)
    changes = ()
    if words and (ordinal or words[-1].form != words[-1].lexeme.lemma):
        last = words[-1]
        rule = "ordinal" if ordinal else "plural"
        changes = (f"{last.lexeme.lemma} → {last.form} ({rule})",)
    return tuple(word.lemma for word in lexemes), orthography(words, fuse_score=fuse_score), changes


def realise(phrase: LexicalTree, *, inverted: bool = False, ordinal: bool = False,
            fuse_score: bool = False) -> str:
    """Write a phrase directly, without computing or selecting a denotation."""
    if not isinstance(ordinal, bool) or not isinstance(inverted, bool):
        raise TypeError("ordinal and inverted must be booleans")
    if ordinal and (inverted or isinstance(phrase, SequencePhrase)):
        raise ValueError("ordinal requires an ordinary English numeral")
    return " ".join(
        render(part, inverted=inverted, ordinal=ordinal, fuse_score=fuse_score)[1]
        for part in segments(phrase)
    )
