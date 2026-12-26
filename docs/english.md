# English numerals

[Quick start](../README.md) · [Shared generation API](generation.md) · [Parsing](parsing.md)

Use `english.spell` to write an integer, a digit string or a year.
The shared interface accepts the same options with the language code `"en"`.

```pycon
>>> from numerals import english, spell
>>> english.spell(1500)
'one thousand five hundred'
>>> spell(201, "en", ordinal=True)
'two hundred and first'
>>> spell(21, "en", inverted=True)
'one and twenty'

```

```sh
python3 -m numerals -l en --hundreds 1500 1905
python3 -m numerals -l en --ordinal 5 12 21 201
```

- [Years and digit strings](#read-english-digit-strings-and-years)
- [Counting in groups](#count-things) and [halves of scale units](#express-halves-of-scale-units)
- [Phrase structure and denotation](#inspect-an-english-numeral-phrase)
- [Writer settings](#configure-a-writer) and [custom scales](#customise-the-scale)
- [Adding a lexeme](#adding-a-word-to-the-english-lexicon) and [decimal decomposition](#decomposing-an-integer)

## Choose a reading

English offers the hundreds alternative for a whole four-digit magnitude,
including negative numbers. A speaker who readily says *nineteen hundred*
and *twenty-one hundred* may still prefer *two thousand* to *twenty
hundred*. The grammar allows all three hundreds readings. For 2,000,
*two thousand* is the default. Choosing the shorter pronunciation would
reproduce this pattern, but the pattern alone cannot tell us why a
speaker prefers those forms.

The design note on [cardinal and collective-noun constructions](cardinal-and-collective-noun-constructions.md)
explores why *ten hundred men* and *ten hundreds* answer different questions.

For example, a writer may favour hundreds for ordinary English numerals
and pairs for years. The same number can occur in both contexts.

```pycon
>>> from numerals import english, prefer_hundreds, prefer_sequence
>>> en = english.Writer(preference=prefer_hundreds, reading_preference=prefer_sequence)
>>> en.spell(2000)
'twenty hundred'
>>> en.spell(2000, ordinal=True)
'twenty hundredth'
>>> en.spell(2000, context="year")
'twenty oh oh'
>>> en.spell(2000)
'twenty hundred'

```

See [choosing a decomposition](generation.md#choose-a-decomposition)
for the full set of alternatives and [counting lexemes and syllables](generation.md#count-lexemes-and-syllables)
for ways to rank them.

## Read English digit strings and years

An integer supplies a value. A digit string also preserves the positions
of zeros. In English, an integer defaults to a cardinal and a string to
individual digits. Use `context="pairs"` to take groups of two from the
left. Each group keeps its leading zeros and reads any remaining digits
as a cardinal.

```pycon
>>> from numerals import analyse, digits, readings, spell
>>> spell(2012, "en")
'two thousand and twelve'
>>> spell("2012", "en", context="digits")
'two oh one two'
>>> spell("2012", "en", context="pairs")
'twenty twelve'
>>> spell("004405", "en", context="pairs")
'oh oh forty-four oh five'
>>> result = analyse("1901", "en", context="pairs")
>>> result.text, digits(result.reading)
('nineteen oh one', '1901')

```

The [reading tree](../numerals/reading.py) records how the digits are
grouped. A `CardinalReading` contains an arithmetic tree. A `DigitReading`
names a single digit, so the digit `"0"` can be *oh* while the cardinal
zero is *zero*. A `SequenceReading` concatenates its parts. In *nineteen
oh one* the first group is the cardinal 19 and the second group is
itself a sequence.

```pycon
>>> from numerals import Atom, CardinalReading, DigitReading, SequenceReading
>>> result.reading.parts[1] == SequenceReading((DigitReading("0"), CardinalReading(Atom(1))))
True
>>> result.lexemes
('nineteen', 'oh', 'one')

```

A year can be read in several ways. `readings` offers the arithmetic
decompositions first, followed by the grouping into pairs from the right.
In *twenty twelve*, 20 and 12 are adjacent cardinals. Their decimal
representations concatenate to give `"2012"`.

```pycon
>>> for reading in readings(2012, "en", context="year"):
...     print(spell(reading, "en"))
two thousand and twelve
twenty hundred and twelve
twenty twelve
>>> [spell(n, "en", context="year") for n in (101, 1900, 1901, 2000, 2012)]
['one oh one', 'nineteen hundred', 'nineteen oh one', 'two thousand', 'twenty twelve']

```

The default `prefer_year` follows `Writer.yearlike()`. Supply
`reading_preference` to rank whole readings, or select one explicitly.
Higher scores win and ties preserve the order above. The original
`preference` option still ranks arithmetic trees.

```pycon
>>> from numerals import prefer_sequence, select
>>> spell(2000, "en", context="year", reading_preference=prefer_sequence)
'twenty oh oh'
>>> def prefer_cardinals(reading):
...     return int(isinstance(reading, CardinalReading))
>>> chosen_year = select(readings(2012, "en", context="year"), prefer_cardinals)
>>> spell(chosen_year, "en")
'two thousand and twelve'

```

The three contexts accept unsigned integers or nonempty strings of ASCII
digits. Years take at most four digits. A padded year such as `"0012"`
has only a grouped reading because a single cardinal would lose the zeros.
`analyse` exposes `.reading`, `.digits` and `.lexical_tree` for these contexts.
`digits()` recovers the input from a reading tree. The original grouping is part of the reading, even when the written words leave it ambiguous.

```sh
python3 -m numerals -l en --context pairs 004405
python3 -m numerals -l en --context year --explain 1901 2012
```

Use a string with `Writer.bunched()` to preserve leading zeros. Set `step` to the
group size and `start` to the length of a shorter first group. For
compatibility, `digitwise(101)` reads each group as a cardinal, giving
*one zero one*. `phonenumberlike("101")` uses the digit names and gives
*one oh one*. Pass `reading_preference` to `Writer` to rank year readings.

## Count things

“How many eggs did you buy?” admits both *twelve* and *a dozen*.
“What comes after eleven?” calls for *twelve*. The integer alone cannot
tell the writer which question you are answering.

Use `context="things"` to count items. The grammar offers the ordinary
cardinal first. For any positive multiple of six, `prefer_dozens` selects
a count in whole or half dozens.

```pycon
>>> from numerals import decompositions, english, prefer_dozens, spell
>>> [spell(t, "en") for t in decompositions(12, "en", context="things")]
['twelve', 'a dozen']
>>> spell(12, "en", context="things")
'twelve'
>>> spell(12, "en", context="things", preference=prefer_dozens)
'a dozen'
>>> grocer = english.Writer(preference=prefer_dozens)
>>> [grocer.spell(n, context="things") for n in (6, 12, 18, 24, 30)]
['half a dozen', 'a dozen', 'a dozen and a half', 'two dozen', 'two and a half dozen']
>>> grocer.spell(12)
'twelve'

```

For 18, the writer favours *a dozen and a half*. From 30 onwards, it
puts *and a half* before *dozen*. Both word orders share an arithmetic
tree. Use `english.generate` to see the distinct phrases.

```pycon
>>> ordinary, postposed, mixed = english.generate(18, context="things")
>>> [english.realise(p) for p in (ordinary, postposed, mixed)]
['eighteen', 'a dozen and a half', 'one and a half dozen']
>>> english.interpret(postposed) == english.interpret(mixed)
True
>>> [english.realise(p) for p in english.generate(30, context="things")]
['thirty', 'two and a half dozen', 'two dozen and a half', 'a score and ten', 'one score and ten']

```

For positive multiples of 144, `prefer_gross` selects whole groups of
144. The writer uses *a gross* for a single group. The parser also
accepts *one gross*. The grouping in *twelve dozen* remains distinct.

```pycon
>>> from numerals import prefer_gross
>>> [spell(t, "en") for t in decompositions(144, "en", context="things")]
['one hundred and forty-four', 'twelve dozen', 'seven score and four', 'a gross']
>>> grocer.spell(144, context="things")
'twelve dozen'
>>> [spell(n, "en", context="things", preference=prefer_gross) for n in (72, 144, 288)]
['seventy-two', 'a gross', 'two gross']

```

For counts of twenty or more, `prefer_score` groups items in twenties.
If one to nineteen items remain, the writer adds *and* followed by the
remainder. The parser accepts both *a score* and *one score*, with or
without a remainder.

```pycon
>>> from numerals import formula, parse, prefer_score
>>> [spell(60, "en", context="things", preference=p) for p in (None, prefer_dozens, prefer_score)]
['sixty', 'five dozen', 'three score']
>>> [spell(n, "en", context="things", preference=prefer_score) for n in (20, 21, 80, 87)]
['a score', 'a score and one', 'four score', 'four score and seven']
>>> formula(parse("four score and seven", "en"))
'(4 × 20) + 7'

```

The parser accepts *four score* and *fourscore* as spellings of the
same phrase. The writer leaves a space by default. Set `fuse_score=True`
to join *score* to the last word of the preceding numeral. This keeps
the hyphen in *twenty-onescore* and the space in *a score*.

```pycon
>>> parse("fourscore and seven", "en") == parse("four score and seven", "en")
True
>>> writer = english.Writer(preference=prefer_score, fuse_score=True)
>>> [writer.spell(n, context="things") for n in (87, 240, 420)]
['fourscore and seven', 'twelvescore', 'twenty-onescore']

```

Use `prefer_myriad` for whole groups of ten thousand. Here *myriad* has
its exact numerical sense. The parser also accepts *one myriad*.

```pycon
>>> from numerals import prefer_myriad
>>> [spell(n, "en", context="things", preference=prefer_myriad) for n in (10_000, 20_000)]
['a myriad', 'two myriads']

```

The [note on counting groups](cardinal-and-collective-noun-constructions.md#when-would-you-say-a-dozen)
discusses exact counts and estimates.

```sh
python3 -m numerals -l en --context things --prefer-dozens 6 12 18 24 30
python3 -m numerals -l en --context things --prefer-gross 144 288
python3 -m numerals -l en --context things --prefer-score 20 60 80 87
python3 -m numerals -l en --context things --prefer-score --fuse-score 87
python3 -m numerals -l en --context things --prefer-myriad 10000 20000
```

## Express halves of scale units

An ordinary cardinal can express halves of thousands and larger units.
For example, *two and a half thousand* can answer “What’s half of five
thousand?” The whole part and the half share the same unit. Use
`prefer_halves` to favour this reading.

```pycon
>>> from numerals import Atom, Half, analyse, english, evaluate, formula, prefer_halves, spell
>>> spell(2500, "en")
'two thousand five hundred'
>>> result = analyse(2500, "en", preference=prefer_halves)
>>> result.text, formula(result.tree)
('two and a half thousand', '(2 × 1000) + (1000 ÷ 2)')
>>> spell(500_000, "en", preference=prefer_halves)
'half a million'
>>> [spell(6, "en", context=c, preference=prefer_halves) for c in ("number", "things")]
['six', 'half a dozen']
>>> evaluate(Half(Atom(12)))
6

```

The counting context also allows *half a dozen*. Years, digit groups
and ordinals keep their whole-unit readings.

`Half` operates on the unit, so all intermediate values remain integers.
Evaluating a half with an odd operand raises `ValueError`.

The syntax of `HalfPhrase` accepts any scale head. A scale supplies its
value and the generator decides when to offer it. For example, you can
build and interpret *half a hundred* even though the generator gives
only *fifty* for 50.

```pycon
>>> from numerals.english import HalfPhrase, Lexeme
>>> phrase = HalfPhrase(Lexeme("hundred"))
>>> english.realise(phrase), english.denote(phrase)
('half a hundred', 50)
>>> english.realise(HalfPhrase(Lexeme("thousand"), whole=Lexeme("two")))
'two and a half thousand'

```

```sh
python3 -m numerals -l en --prefer-halves --explain 2500 500000
```

## Inspect an English numeral phrase

An English phrase can stand on its own. Build one from lexemes, then ask
what integer it denotes or how to write it. A scale word such as *hundred*
heads a `NumeralPhrase`. In *fifteen hundred and five*, *fifteen* is the
pre-head dependent and *five* is the post-head dependent. Linearisation
supplies *and*.

```pycon
>>> from numerals import english
>>> from numerals.english import Lexeme, NumeralPhrase
>>> fifteen, hundred, five = Lexeme("fifteen"), Lexeme("hundred"), Lexeme("five")
>>> phrase = NumeralPhrase(pre_head=fifteen, head=hundred, post_head=five)
>>> english.realise(phrase)
'fifteen hundred and five'
>>> hundreds = NumeralPhrase(fifteen, hundred)
>>> english.denote(hundreds)
1500
>>> english.realise(hundreds)
'fifteen hundred'
>>> english.realise(hundreds, ordinal=True)
'fifteen hundredth'

```

Starting with an integer, `english.generate` yields the phrases licensed
by the grammar in default-first order. Each phrase has its own constituent
structure. Use `english.interpret` to inspect its arithmetic interpretation.

```pycon
>>> ordinary, alternative, mixed = english.generate(1500)
>>> alternative == hundreds
True
>>> [english.realise(p) for p in (ordinary, alternative, mixed)]
['one thousand five hundred', 'fifteen hundred', 'one and a half thousand']
>>> english.denote(ordinary) == english.denote(alternative) == english.denote(mixed)
True
>>> english.interpret(ordinary) == english.interpret(alternative)
False

```

Conversely, *one billion* has a single structure whose value depends on
the scale. For a sequence such as *nineteen oh one*, `realise` preserves
the groups and `denote` rejects a request for a single cardinal value.

```pycon
>>> billion = NumeralPhrase(Lexeme("one"), Lexeme("billion"))
>>> english.denote(billion)
1000000000
>>> english.denote(billion, scale=english.LongScale)
1000000000000
>>> english.realise(english.analyse("1901", context="year").lexical_tree)
'nineteen oh one'

```

An ordinary analysis records the selected phrase in `.lexical_tree` and
its arithmetic interpretation in `.tree`. The expression interface also
works in the other direction. For example, `lexicalise` maps the whole
expression for eleven to one lexeme.

```pycon
>>> from numerals import EN, analyse, compose
>>> english.lexicalise(compose(11, EN))
Lexeme(lemma='eleven')
>>> phrase = analyse(121, "en").lexical_tree
>>> phrase.pre_head, phrase.head
(Lexeme(lemma='one'), Lexeme(lemma='hundred'))
>>> phrase.post_head
TensCompound(tens=Lexeme(lemma='twenty'), units=Lexeme(lemma='one'))

```

The same tens compound can give *twenty-one*, *one and twenty* or
*twenty-first*. Linearisation chooses the order and supplies *and*.
Inflection selects the final word form. Orthography supplies spaces and
hyphens.

```pycon
>>> compound = phrase.post_head
>>> lexemes = english.linearise(compound)
>>> lexemes
(Lexeme(lemma='twenty'), Lexeme(lemma='one'))
>>> english.linearise(compound, inverted=True)
(Lexeme(lemma='one'), Lexeme(lemma='and'), Lexeme(lemma='twenty'))
>>> forms = english.inflect(lexemes, ordinal=True)
>>> forms[-1]
WordForm(lexeme=Lexeme(lemma='one'), form='first')
>>> english.orthography(forms)
'twenty-first'

```

For the complete reading, use `spell(121, "en", ordinal=True)`. The
`.lexemes` attribute of an analysis still gives the ordered lemmas as
strings. Use `.lexical_tree` to inspect their roles before ordering.

## Configure a writer

[Writer](../numerals/writers/english.py) and `numerals` use the same [English phrase generator](../numerals/english/generation.py).
Use `Writer` to customise the scale, word order, punctuation and negative
marker, or to read years and digit strings. Use `english.analyse()` to
inspect a complete analysis.

By default, `Writer()` follows the British grammar used by `english.spell()`.
Supplying a `two_part_strategy` or `join_strategy` selects grouped formatting.
Both styles can select the same lexical tree and punctuate it differently.
`Writer.parts()` groups each pre-head dependent with its head before the
joining strategy supplies punctuation and conjunctions.

```pycon
>>> from numerals.english import LongScale, Writer, asyndeton, minus
>>> from numerals import analyse
>>> writer = Writer(two_part_strategy=Writer.tens_first)
>>> result = analyse(1521, "en")
>>> writer.lexicalise(1521) == result.lexical_tree
True
>>> tuple(writer.parts(1521))
('one thousand', 'five hundred', 'twenty-one')
>>> writer.realise(result.lexical_tree)
'one thousand, five hundred and twenty-one'
>>> writer.cardinal(1521)
'one thousand, five hundred and twenty-one'
>>> result.text
'one thousand five hundred and twenty-one'
>>> custom = Writer(scale=LongScale, two_part_strategy=Writer.tens_first,
...                 join_strategy=asyndeton, negative_strategy=minus)
>>> custom.cardinal(-(10**12 + 21))
'minus one billion twenty-one'

```

Pass `Writer.tens_first` for “twenty-one” or `Writer.tens_last` for “one and
twenty”. The default scale is `ShortScale`, where a billion is 10⁹. On
`LongScale` a billion is 10¹². The default spelling of the ordinal of zero
is “zeroth”. Grouped formatting retains “zeroeth”.

```pycon
>>> from numerals.english import Writer
>>> writer = Writer(two_part_strategy=Writer.tens_first)
>>> print(writer.cardinal(121))
one hundred and twenty-one
>>> print(writer.ordinal(121))
one hundred and twenty-first
>>> print(writer.ordinal_indicator(112))
th
>>> print(writer.yearlike(1901))
nineteen oh one
>>> print(writer.digitwise(101))
one zero one
>>> print(writer.bunched("004405", step=2))
oh oh forty-four oh five

```

Pass a preference to `Writer` to reuse it across calls. An explicit
`vocabulary_item_choice_function` on `parts()` or `lexicalise()` takes
precedence over that preference. It receives the magnitude even for a
negative number. A one-off name supplied this way needs a matching
entry in the scale for `denote()` to interpret it. A writer subclass can
override `default_choice_function(scale, i)` to select the default unit
at each step.

When you pass a phrase directly to `Writer.realise()`, the built-in
formatting strategies preserve its chosen sign word. The lexemes
`english.NEGATIVE` and `english.MINUS` give *negative* and *minus*
respectively.

The [length preferences](generation.md#count-lexemes-and-syllables) use the writer's own vocabulary and word order
before any custom punctuation or formatting. Pass a custom reading function
to `english.FewestLexemes(read=...)` or `english.FewestSyllables(read=...)`.
For a new scale word or a different pronunciation, supply counts by lemma,
as in `english.FewestSyllables(overrides={"grand": 1})`. The same
`overrides` argument works with `english.syllable_count(phrase)`.
An unknown word raises `ValueError` when its syllables are counted.

```pycon
>>> from numerals import prefer_hundreds
>>> writer = Writer(two_part_strategy=Writer.tens_first, preference=prefer_hundreds)
>>> writer.cardinal(1500), writer.ordinal(1500)
('fifteen hundred', 'fifteen hundredth')
>>> writer.cardinal(2000)
'twenty hundred'
>>> tuple(writer.parts(-2000, vocabulary_item_choice_function=Writer.default_choice_function))
('negative two thousand',)

```

## Customise the scale

Subclass `english.Scale`, `english.ShortScale` or `english.LongScale` and
override `vocabulary()`.

English generation and interpretation share one vocabulary throughout a
phrase. Each scale word must have a unique value. For example, a scale
that calls 1,000 *grand* uses *grand* wherever that unit occurs.

```pycon
>>> from numerals import english
>>> class Grand(english.Scale):
...     @classmethod
...     def vocabulary(cls):
...         return {100: "hundred", 1000: "grand"}
>>> phrases = list(english.generate(1500, scale=Grand))
>>> [(english.realise(p), english.denote(p, scale=Grand)) for p in phrases]
[('one grand five hundred', 1500), ('fifteen hundred', 1500), ('one and a half grand', 1500)]

```

When several units fit, `relevant_vocabulary()` can narrow the choice of
leading unit. Only its keys participate in selection. The names come from
`vocabulary()`. If the filter leaves no eligible unit, the writer uses the
full set that fits. This keeps *hundred* available for 500 both by itself
and in *one thousand five hundred*. A scale can omit a unit entirely by
leaving it out of `vocabulary()`.

## How the grammar works

- [English syntax](../numerals/english/syntax.py) combines [lexemes](../numerals/english/lexicon.py) into phrases. [Semantics](../numerals/interpretation/english.py) assigns cardinal values. [Realisation](../numerals/english/realisation.py) orders, inflects and spells the constituents. Each can operate independently of the other.
- The [English generator](../numerals/english/generation.py) builds phrases for an integer. [Writer](../numerals/writers/english.py) supplies preferences and formatting. The [reading and expression interface](../numerals/writers/english_readings.py) connects phrases to the shared arithmetic trees and digit-string readings.

## Adding a word to the English lexicon

Declare each built-in word once in [lexicon.py](../numerals/english/lexicon.py).
Give its syllable count in isolation and its role in the grammar.

| Declaration | Use |
| --- | --- |
| `ZERO = _cardinal("zero", syllables=2, value=0)` | Generate and parse *zero* as an ordinary cardinal. |
| `NIL = _word("nil", syllables=1, value=0)` | Interpret *nil* as 0 when supplied directly. |
| `OH = _word("oh", syllables=1, digit="0")` | Read 0 as *oh* in a digit string. |
| `MYRIAD = _word("myriad", syllables=3, group=10_000, plural="myriads")` | Generate and parse *a myriad* and *two myriads* when counting things. |

The `value` of a word determines what it denotes. Both *nil* and *zero*
denote 0. Declaring *zero* with `_cardinal` also makes it available to the
ordinary cardinal grammar for generation and parsing. Constructing
`Lexeme("nil")` in a phrase refers to `NIL` and leaves the vocabulary unchanged.

## Why one integer has several readings

Let's think about the language of English cardinal numbers (integers).

Strings in this language include:

- "six"
- "one hundred"
- "three thousand and forty six"
- "seven hundred million, nine thousand, and two"
- "negative fifteen"

What is the structure of this language?
That is, what does its grammar look like?
What is its syntax?
And what are its semantics?

Each string in the language of English cardinals corresponds to an integer (an element of $\mathbb Z$).
"Six" corresponds to 6, "one hundred" to 100, "three thousand and forty six" to 3,046, "seven hundred million, nine thousand, and two" to 700,009,002, and "negative fifteen" to -15.
There is therefore a function `f` which takes strings in the language of English cardinals to elements of $\mathbb Z$.

Can a function `g` recover the original wording from the integer alone?
Both "one thousand five hundred" and "fifteen hundred" give 1,500 under `f`, so `g(1500)` cannot tell us which expression the speaker used.
A generator can offer both expressions or choose one according to a speaker's preference.

## Decomposing an integer

The following two functions recover the digits of an integer in order from
the least significant to the most significant. They illustrate the arithmetic
behind decimal decomposition.

The first version uses recursion.

```python
def decompose(x: int, base: int = 10) -> list[int]:
    ''' Return a list `l` such that `x == sum(n * base ** i for i, n in enumerate(l))`.
    '''
    if base < 2: raise ValueError("base must be at least 2")
    if x < 0: return [-a for a in decompose(-x, base)]
    if x == 0: return []
    q, r = divmod(x, base)
    return [r, *decompose(q, base)]
```

The second uses iteration.

```python
def decompose(x: int, base: int = 10) -> list[int]:
    ''' Return a list `l` such that `x == sum(n * base ** i for i, n in enumerate(l))`.
    '''
    if base < 2: raise ValueError("base must be at least 2")
    if x < 0: return [-a for a in decompose(-x, base)]
    l = []
    while x > 0:
        x, r = divmod(x, base)
        l.append(r)
    return l
```
