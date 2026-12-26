"""Configurable English number writing using the shared numeral grammar."""

from collections.abc import Callable, Generator, Iterable, Iterator
from dataclasses import replace
from operator import index
from typing import ClassVar, Optional

import numerals.english.generation as generation
import numerals.english.realisation as realisation

from .._validation import check_integer
from ..analysis import EnglishAnalysis, prepare
from ..english.lexicon import DIGIT_NAMES, DIGITS, MINUS, NEGATIVE, TEENS, TENS, Lexeme
from ..english.scales import Scale, ShortScale, check_scale
from ..english.syntax import Cardinal as CardinalPhrase
from ..english.syntax import (
    HalfPhrase,
    LexicalTree,
    NegativePhrase,
    PostposedHalfPhrase,
    SequencePhrase,
    UnsignedNumeral,
)
from ..expressions import Expr
from ..interpretation.english import counting_unit
from ..preferences import Preference, select
from ..reading import (
    CardinalReading,
    DigitReading,
    Reading,
    ReadingPreference,
    S,
    SequenceReading,
    digit_reading,
    grouped_reading,
)
from ..reading import bunches as _bunches
from . import english_readings as readings

ReadingSource = int | str | Reading
Source = Expr | ReadingSource
Result = EnglishAnalysis | readings.ReadingAnalysis
Phrases = dict[Expr, CardinalPhrase]
TwoPartStrategy = Callable[[str, Optional[str]], Iterable[str]]
JoinStrategy = Callable[[tuple[str, ...]], Iterable[str]]

Cardinal, Ordinal = 0, 1


def syndeton(parts: Iterable[str], *,
             comma: bool = True, oxford: bool = False) -> Generator[str, None, None]:
    parts = list(parts)
    assert all(isinstance(part, str) for part in parts), parts

    if len(parts) > 2:
        sep = ',' if comma else ''
        *init, last = parts
        if oxford:
            yield from (*(part + sep for part in init), 'and', last)
            return
        *init, erelast = init
        yield from (*(part + sep for part in init), erelast, 'and', last)
        return

    if len(parts) == 2:
        *init, last = parts
        yield from (*init, 'and', last)
        return

    yield from parts


def asyndeton(parts: Iterable[str], *, comma: bool = False) -> Generator[str, None, None]:
    if comma:
        *init, last = parts
        yield from (*(part + ',' for part in init), last)
        return
    yield from parts


def polysyndeton(parts: Iterable[str]) -> Generator[str, None, None]:
    head, *tail = parts
    yield head
    for part in tail:
        yield 'and'
        yield part


def negative(x: str) -> str:
    ''' -1 -> 'negative one'
    '''
    return f'negative {x}'


def minus(x: str) -> str:
    ''' -1 -> 'minus one'
    '''
    return f'minus {x}'


def nwise_from_back(xs: S, *, step: int) -> Generator[S, None, None]:
    if step <= 0:
        raise ValueError('step must be positive')
    yield from _bunches(xs, step=step, start=len(xs) % step)


class Writer:
    """Keep English preferences across calls with different numeral contexts."""

    # Whether to issue a warning when trying to say things like "thousand thousand"
    do_warn: bool = True

    def __init__(self, *,
                 scale: type[Scale] = ShortScale,
                 inverted: bool = False,
                 fuse_score: bool = False,
                 two_part_strategy: Optional[TwoPartStrategy] = None,
                 join_strategy: Optional[JoinStrategy] = None,
                 negative_strategy: Callable[[str], str] = negative,
                 preference: Optional[Preference] = None,
                 reading_preference: Optional[ReadingPreference] = None):
        '''
        `inverted`: Use "one and twenty" for ordinary cardinals.
        With no explicit formatting strategies, use the British grammar.

        `fuse_score`: Write "fourscore" for "four score" when counting in twenties.

        `two_part_strategy`: How does this `Writer` express integers
            in terms of a 'tens' component and a 'ones' component?
            e.g. "twenty one" vs "one and twenty"
            Shall return an iterable of strings.

        `join_strategy`: How does this `Writer` join the parts of an expression?
            e.g. "one hundred and eighteen" vs "one hundred eighteen"
            Shall return an iterable of strings.

        `negative_strategy`: How to handle negative numbers.

        `preference`: Rank phrases by their arithmetic interpretations.

        `reading_preference`: Rank cardinal and sequential year readings.
        '''
        check_scale(scale)
        if not isinstance(inverted, bool):
            raise TypeError("inverted must be a boolean")
        if not isinstance(fuse_score, bool):
            raise TypeError("fuse_score must be a boolean")
        if inverted and two_part_strategy is not None:
            raise ValueError("choose either inverted order or a two_part_strategy")
        if preference is not None and not callable(preference):
            raise TypeError("preference must be callable")
        if reading_preference is not None and not callable(reading_preference):
            raise TypeError("reading_preference must be callable")
        self.reading_preference = reading_preference
        self.scale = scale
        self.inverted = inverted
        self.fuse_score = fuse_score
        self.digit_names = self.digit_names.copy()
        self._grouped = two_part_strategy is not None or join_strategy is not None
        if two_part_strategy is None:
            two_part_strategy = Writer.tens_last if inverted else Writer.tens_first
        self.two_part_strategy = two_part_strategy
        self.join_strategy = syndeton if join_strategy is None else join_strategy
        self.negative_strategy = negative_strategy
        self.preference = preference

    def spell(self, source: Source, *, ordinal: bool = False, context: Optional[str] = None) -> str:
        """Write one numeral, choosing its grammatical use at the point of utterance."""
        if type(source) is int and context in (None, "number") and self.preference is None:
            return self.realise(self.lexicalise(source), ordinal=ordinal)
        return self.analyse(source, ordinal=ordinal, context=context).text

    def realise(self, phrase: LexicalTree, *, ordinal: bool = False) -> str:
        """Apply this writer's formatting to an already selected phrase."""
        if not isinstance(ordinal, bool):
            raise TypeError("ordinal must be a boolean")
        if ordinal and (self.inverted or isinstance(phrase, SequencePhrase)):
            raise ValueError("ordinal requires an ordinary English numeral")
        return " ".join(self._realise(part, ordinal=ordinal)[1] for part in realisation.segments(phrase))

    def analyse(self, source: Source, *, ordinal: bool = False, context: Optional[str] = None) -> Result:
        """Choose once, retaining the selected tree and its written realisation."""
        if not isinstance(ordinal, bool):
            raise TypeError("ordinal must be a boolean")
        if ordinal and self.inverted:
            raise ValueError("inverted order is supported for cardinals only")
        if context == "things" and ordinal:
            raise ValueError("counting things requires a cardinal count")
        if isinstance(source, str | Reading) or context not in (None, "number", "things"):
            if ordinal:
                raise ValueError("ordinal requires an ordinary English numeral")
            if not isinstance(source, str | Reading):
                source = check_integer(source)
            return self.analyse_reading(source, context=context)

        phrases: Phrases = {}
        tree = self._choose(source, phrases, context=context, allow_halves=not ordinal)
        phrase = phrases[tree]
        lexemes, text, changes = self._realise(phrase, ordinal=ordinal)
        return EnglishAnalysis(tree, lexemes, text, changes, lexical_tree=phrase)

    def _realise(self, phrase: LexicalTree, *, ordinal: bool = False,
                 omit_initial_one: bool = False) -> tuple[tuple[str, ...], str, tuple[str, ...]]:
        """Linearise a single phrase, keeping punctuation local to that phrase."""
        inverted = self.two_part_strategy is Writer.tens_last
        lexemes, text, changes = realisation.render(
            phrase, inverted=inverted, ordinal=ordinal, omit_initial_one=omit_initial_one,
            fuse_score=self.fuse_score)
        if self._grouped:
            parts = tuple(self._parts(phrase, omit_initial_one=omit_initial_one))
            if ordinal:
                parts = (*parts[:-1], realisation.ordinal_form(parts[-1], zero="zeroeth"))
            formatted = ' '.join(self.join_strategy(parts))
        elif isinstance(phrase, NegativePhrase) and self.negative_strategy not in (negative, minus):
            formatted = self.negative_strategy(text.removeprefix(phrase.marker.lemma + " "))
        else:
            formatted = text
        if formatted != text:
            changes += (f"{text} → {formatted} (writer formatting)",)
        return lexemes, formatted, changes

    def cardinal(self, i: int, *, omit_initial_one: bool = False) -> str:
        """Write an integer, optionally omitting the initial one in 'one hundred'."""
        if not omit_initial_one:
            return self.spell(index(i))
        return self._realise(self.lexicalise(i), omit_initial_one=True)[1]

    def ordinal(self, i: int, *, omit_initial_one: bool = False) -> str:
        """Write an ordinal, optionally omitting the initial one in 'one hundredth'."""
        if not omit_initial_one:
            return self.spell(index(i), ordinal=True)
        phrases: Phrases = {}
        tree = self._choose(index(i), phrases, allow_halves=False)
        return self._realise(phrases[tree], ordinal=True, omit_initial_one=True)[1]

    def bunched(self, i: int | str, *, start: int = 0, step: int = 1) -> str:
        ''' Read an integer or digit string in groups, preserving leading zeros.

            A positive `start` sets the size of the first group. Subsequent
            groups have up to `step` digits. To align from the right, use
            `start = len(digits) % step`, excluding the sign.
        '''
        text = str(i)
        digits = text.removeprefix('-')
        if not digits.isascii() or not digits.isdecimal():
            raise ValueError('expected decimal digits with an optional minus sign')
        phrases: Phrases = {}
        reading = grouped_reading(digits, lambda n: self._choose(n, phrases, allow_halves=False),
                                  step=step, start=start)
        words = self._write_reading(reading, phrases)
        return self.negative_strategy(words) if text.startswith('-') else words

    def digitwise(self, i: int, step: int = 1) -> str:
        ''' Retain the original positional step and cardinal readings of groups. '''
        groups = _bunches(str(abs(i)), step=step)
        phrases: Phrases = {}
        reading = SequenceReading(tuple(
            CardinalReading(self._choose(int(g), phrases, allow_halves=False)) for g in groups))
        words = self._write_reading(reading, phrases)
        return self.negative_strategy(words) if i < 0 else words

    default_choice_function = staticmethod(generation.largest_unit)

    @staticmethod
    def prefer_hundreds(scale: type[Scale], i: int):
        '''
        On occasion, one may choose to write
        e.g. 'fifteen hundred' rather than 'one thousand five hundred'.
        '''
        k = 100
        return k, scale.vocabulary()[k]

    @property
    def _marker(self) -> Lexeme:
        return MINUS if self.negative_strategy is minus else NEGATIVE

    def _choices(self, value: int, phrases: Phrases, *, context: str = "number") -> Iterable[Expr]:
        """Keep the actual constituent tree for each arithmetic projection."""
        for phrase, tree in readings.analyses(
                value, scale=self.scale, marker=self._marker, divide=self.divmod,
                choose=self.default_choice_function, context=context):
            phrases[tree] = phrase
            yield tree

    def _choose(self, value: int | Expr, phrases: Phrases, *, context: Optional[str] = None,
                allow_halves: bool = True) -> Expr:
        if context is None:
            unit = counting_unit(value)
            grouped = unit is not None and unit not in self.scale.vocabulary()
            context = "things" if grouped else "number"

        def choices(n: int):
            for tree in self._choices(n, phrases, context=context):
                phrase = phrases[tree]
                if isinstance(phrase, NegativePhrase):
                    phrase = phrase.complement
                if allow_halves or not isinstance(phrase, (HalfPhrase, PostposedHalfPhrase)):
                    yield tree

        preference = self.preference
        if isinstance(preference, readings.LengthPreference) and preference.read is readings.lexicalise:
            preference = replace(preference, read=phrases.__getitem__,
                                 inverted=self.two_part_strategy is Writer.tens_last)
        return prepare(value, choices, preference)

    def lexicalise(self, i: int, *,
                   vocabulary_item_choice_function: Optional[generation.ChooseUnit] = None) -> CardinalPhrase:
        """Select a lexical tree using this writer's scale and optional initial unit."""
        i = index(i)
        magnitude = abs(i)
        initial = None
        if magnitude >= 100 and vocabulary_item_choice_function is not None:
            # An explicit initial unit takes precedence over speaker preferences.
            initial = vocabulary_item_choice_function(self.scale, magnitude)
        if initial is not None or self.preference is None:
            return generation.first_phrase(
                i, scale=self.scale, marker=self._marker, divide=self.divmod,
                choose=self.default_choice_function, initial=initial)

        phrases: Phrases = {}
        tree = self._choose(i, phrases)
        return phrases[tree]

    def parts(self, i: int, *,
              omit_initial_one: bool = False,
              vocabulary_item_choice_function: Optional[generation.ChooseUnit] = None,
              ) -> Generator[str, None, None]:
        """Yield the groups passed to the joining strategy, e.g. 'one hundred', 'two'."""
        tree = self.lexicalise(i, vocabulary_item_choice_function=vocabulary_item_choice_function)

        yield from self._parts(tree, omit_initial_one=omit_initial_one)

    def _parts(self, tree: LexicalTree, *, omit_initial_one: bool = False) -> Iterator[str]:
        def compound(tens: Lexeme, units: Optional[Lexeme]) -> tuple[str, ...]:
            return tuple(self.two_part_strategy(tens.lemma, units.lemma if units else None))

        def headed(pre_head: tuple[str, ...], head: Lexeme,
                   _post_head: Optional[UnsignedNumeral]) -> tuple[str, ...]:
            if not pre_head:
                return (head.lemma,)
            prefix = ' '.join(self.join_strategy(pre_head))
            sep = realisation.head_separator(prefix, head, fuse_score=self.fuse_score)
            return (f'{prefix}{sep}{realisation.head_form(head, pre_head)}',)

        def group(whole: tuple[str, ...], ending: tuple[str, ...]) -> tuple[str, ...]:
            # Apply the writer's joins inside the whole part. The ending has its own 'and'.
            prefix = self.join_strategy(whole) if whole else ()
            return (' '.join((*prefix, *ending)),)

        def signed(marker: Lexeme, complement: tuple[str, ...]) -> tuple[str, ...]:
            words = ' '.join(self.join_strategy(complement))
            if self.negative_strategy in (negative, minus):
                return (f"{marker.lemma} {words}",)
            return (self.negative_strategy(words),)

        order = realisation.Lineariser[str](
            word=lambda word: (word.lemma,),
            compound=compound,
            negative=signed,
            headed=headed,
            group=group,
        )
        yield from order(tree, omit_initial_one=omit_initial_one)

    def write_digit(self, digit: str) -> str:
        return self.digit_names[digit]

    def _reading_tree(self, reading: Reading, phrases: Phrases, *,
                      explicit: bool = False, context: Optional[str] = None) -> LexicalTree:
        match reading:
            case DigitReading(digit):
                return Lexeme(self.write_digit(digit))
            case CardinalReading(expression):
                if explicit:
                    positional = context in readings.DIGIT_CONTEXTS
                    self._choose(expression, phrases, context="number" if positional else context,
                                 allow_halves=not positional)
                return phrases[expression] if expression in phrases else readings.lexicalise(expression)
            case SequenceReading(parts):
                return SequencePhrase(tuple(
                    self._reading_tree(part, phrases, explicit=explicit, context="digits") for part in parts))

    def analyse_reading(self, source: ReadingSource, *, context: Optional[str] = None) -> readings.ReadingAnalysis:
        """Select a reading even when an integer also has a cardinal analysis."""
        if context == "things" and isinstance(source, (str, DigitReading, SequenceReading)):
            raise ValueError("counting things requires a cardinal count")
        phrases: Phrases = {}
        cardinal_context = "things" if context == "things" else "number"

        def trees(n: int) -> Iterator[Expr]:
            # Whole thousands traditionally follow the writer's cardinal preference.
            if (context == "year" and n % 1000 == 0 and self.preference is not None
                    and self.reading_preference is None):
                yield self._choose(n, phrases)
            else:
                yield from self._choices(n, phrases, context=cardinal_context)

        if isinstance(source, Reading):
            reading = source
            phrase = self._reading_tree(source, phrases, explicit=True, context=context)
        else:
            ranking = self.reading_preference
            if ranking is None and context == "year":
                ranking = readings.prefer_year
            reading = select(readings.readings(source, context=context, decompose=trees), ranking)
            phrase = self._reading_tree(reading, phrases)
        groups = [self._realise(part) for part in realisation.segments(phrase)]
        lexemes = tuple(word for words, _, _ in groups for word in words)
        text = " ".join(text for _, text, _ in groups)
        return readings.ReadingAnalysis(reading, phrase, lexemes, text)

    def _write_reading(self, reading: Reading, phrases: Phrases) -> str:
        phrase = self._reading_tree(reading, phrases)
        return self.realise(phrase)

    def phonenumberlike(self, digits: str) -> str:
        return self._write_reading(digit_reading(digits), {}) if digits else ''

    def writeslice(self, digits: str) -> str:
        """Read leading zeros individually, then the remaining cardinal."""
        return self.bunched(digits, step=len(digits)) if digits else ''

    def yearlike(self, i: int) -> str:
        """Rank cardinal and paired readings of a year, e.g. 1901 → nineteen oh one."""
        return self.spell(index(i), context="year")

    def divmod(self, dividend: int, divisor: int) -> tuple[int, int]:
        quotient, remainder = divmod(dividend, divisor)
        if self.do_warn and quotient >= divisor >= 100:
            # We shall then be saying things like "thousand thousand"
            print(f'Overflow: {dividend} = {quotient} × {divisor} + {remainder}')
        return quotient, remainder

    def ordinal_indicator(self, i: int) -> str:
        ''' Given an ordinal numeral `i`, return its ordinal indicator —
            a suffix that indicates that the numeral is to be read as ordinal.
            Numbers ending in 11, 12 or 13 always take `th` (e.g. 112th).
            Otherwise the last digit determines the indicator.

            - `'st'` for numerals whose last digit is `1` (e.g. `'1st'`)
            - `'nd'` for numerals whose last digit is `2` (e.g. `'2nd'`)
            - `'rd'` for numerals whose last digit is `3` (e.g. `'3rd'`)
            - `'th'` for everything else (e.g. `'4th'`)

            https://en.wikipedia.org/wiki/Ordinal_indicator
        '''
        ending = abs(i) % 100
        if 11 <= ending <= 13:
            return 'th'
        match ending % 10:
            case 1: return 'st'
            case 2: return 'nd'
            case 3: return 'rd'
        return 'th'

    # Retain the vocabulary tables for clients that inspect the Writer API.
    _0_to_9: ClassVar = {
        n: {Cardinal: word.lemma, Ordinal: realisation.ordinal_form(word.lemma, zero="zeroeth")}
        for n, word in DIGITS.items()
    }
    _10_to_19: ClassVar = {
        n: {Cardinal: word.lemma, Ordinal: realisation.ordinal_form(word.lemma)}
        for n, word in TEENS.items()
    }
    tens = {1: TEENS[0].lemma, **{n: word.lemma for n, word in TENS.items()}}
    digit_names = {digit: word.lemma for digit, word in DIGIT_NAMES.items()}

    @staticmethod
    def tens_first(tens_part: str, ones_part: Optional[str], *,
                   linker: str = '-') -> Generator[str, None, None]:
        ''' Given an integer `i = 10 * q + r`,
            and with `tens_part` and `ones_part` the written forms of `q` and `r` respectively,
            represent `i` with `tens_part` first.
            e.g. 21 -> 'twenty one' / 'twenty-one'
            Returns an iterable of strings.

            `linker`: We may choose to write either e.g. "twenty one" or "twenty-one".

        https://proofed.co.uk/writing-tips/when-to-hyphenate-numbers/

        '''
        if ones_part is None:
            yield tens_part
            return
        yield linker.join((tens_part, ones_part))

    @staticmethod
    def tens_last(tens_part: str, ones_part: Optional[str]) -> Generator[str, None, None]:
        ''' Given an integer `i = 10 * q + r`,
            and with `tens_part` and `ones_part` the written forms of `q` and `r`, respectively,
            represent `i` with `tens_part` last.
            e.g. 21 -> 'one and twenty'
            Returns an iterable of strings.
        '''
        if ones_part is not None:
            yield ones_part
        yield tens_part


def analyse(source: Source, *, ordinal: bool = False, inverted: bool = False,
            fuse_score: bool = False,
            preference: Optional[Preference] = None, context: Optional[str] = None,
            reading_preference: Optional[ReadingPreference] = None) -> Result:
    """Configure a writer for one English utterance."""
    writer = Writer(inverted=inverted, fuse_score=fuse_score, preference=preference,
                    reading_preference=reading_preference)
    if not isinstance(ordinal, bool):
        raise TypeError("ordinal must be a boolean")
    reading = isinstance(source, str | Reading) or context not in (None, "number", "things")
    if reading or reading_preference is not None:
        if ordinal or inverted:
            raise ValueError("ordinal and inverted require an ordinary English numeral")
        if preference is not None and not isinstance(source, Reading):
            raise ValueError("use reading_preference to rank readings across constructions")
        if not reading:
            # A one-off reading preference explicitly requests a reading analysis.
            return writer.analyse_reading(check_integer(source), context=context)
    return writer.analyse(source, ordinal=ordinal, context=context)


def spell(source: Source, *, ordinal: bool = False, inverted: bool = False,
          fuse_score: bool = False,
          preference: Optional[Preference] = None, context: Optional[str] = None,
          reading_preference: Optional[ReadingPreference] = None) -> str:
    """Write an English numeral, digit string or explicit reading."""
    if (type(source) is int and context in (None, "number")
            and preference is None and reading_preference is None):
        return Writer(inverted=inverted, fuse_score=fuse_score).spell(source, ordinal=ordinal)
    return analyse(source, ordinal=ordinal, inverted=inverted, fuse_score=fuse_score, preference=preference,
                   context=context, reading_preference=reading_preference).text
