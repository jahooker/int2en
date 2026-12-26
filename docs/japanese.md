# Japanese numerals

[Quick start](../README.md) · [Shared generation API](generation.md) · [Parsing](parsing.md)

Write Japanese numerals in hiragana or kanji. The converter and tests use
only the standard library on [Python 3.10 or newer](../README.md#python-version-support).
See [supported contexts](#supported-contexts) for the range of each counter.

## From the command line

Run the Japanese converter from the repository root. Use `--both` for the
spelling and reading together or `--explain` to inspect sound changes.

```sh
python3 -m numerals.japanese 12 20 22
python3 -m numerals.japanese --both -1_000 1_2345_6789
python3 -m numerals.japanese --both 300 600 800 3000 8000
python3 -m numerals.japanese --kanji 123456789
python3 -m numerals.japanese --explain 3608
python3 -m numerals.japanese --both --context age 20 21
python3 -m numerals.japanese --context age --explain 20 21
python3 -m numerals.japanese --context long_objects --explain 6 60 600
python3 -m numerals.japanese --context long_objects --all --both 7 8 10 100 600
```

Use plain integers or underscores as digit separators, e.g. `1_2345_6789`. The default output is unspaced hiragana, one reading per line. Use `--help` for the complete command syntax.

The shared command accepts `-l ja`.

```sh
python3 -m numerals -l ja --context age --explain 20 21
python3 -m numerals -l ja --kanji 3608
```

## From Python

`japanese.spell()` returns hiragana by default. Use `kanji=True` for the written
form. The default `number` context accepts integers with an absolute value
below 10¹⁶. Other contexts select readings for things, long objects, people,
ages, hours, minutes, months and days of the month.

```pycon
>>> from numerals import japanese
>>> print(japanese.spell(4))
よん
>>> print(japanese.spell(4, context="people"))
よにん
>>> print(japanese.spell(4, context="month"))
しがつ
>>> print(japanese.spell(4, context="day"))
よっか
>>> print(japanese.spell(4, context="day", kanji=True))
四日

```

The [shared analysis](../numerals/japanese/grammar.py) keeps both scripts
and the underlying lexemes. Its `.tree` uses the same arithmetic expressions
as the English and Spanish converters.

```pycon
>>> from numerals import JA, analyse, compose, spell
>>> four = compose(4, JA)
>>> [spell(four, "ja", context=c) for c in ("number", "hour", "month", "day")]
['よん', 'よじ', 'しがつ', 'よっか']
>>> reading = analyse(3608, "ja")
>>> reading.kanji, reading.hiragana
('三千六百八', 'さんぜんろっぴゃくはち')
>>> reading.lexemes
('さん', 'せん', 'ろく', 'ひゃく', 'はち')

```

For the Japanese `Composition` and `Place` objects shown by the Japanese
command's `--explain` option, use `numerals.japanese.realisation`.

```python
from numerals import japanese
from numerals.japanese.realisation import analyse

assert japanese.spell(305) == "さんびゃくご"
assert japanese.spell(305, kanji=True) == "三百五"
assert japanese.spell(-12) == "まいなすじゅうに"
assert japanese.spell(4, context="month") == "しがつ"
print(analyse(3608).explain())
```

```text
Composition  3 × 1,000 + 6 × 100 + 8
Spelling     三千六百八
Lexemes      さん + せん + ろく + ひゃく + はち
Sound rule   さん + せん → さんぜん  (voicing after 三 in 三千)
Sound rule   ろく + ひゃく → ろっぴゃく  (っ marks a long consonant, with ひ → ぴ in 百)
Reading      さんぜんろっぴゃくはち
```

A zero in the tens place contributes no word. The two changes affect the reading independently, and the original lexical forms are available for inspection.

## One value, several readings

A [writer](generation.md#writers-and-utterances) keeps its preferred script
across calls. The counter belongs to each utterance, so the next call
without a counter returns to the ordinary number context.

```pycon
>>> from numerals import japanese
>>> ja = japanese.Writer(kanji=True)
>>> [ja.spell(4, context=c) for c in ("number", "people", "month", "day")]
['四', '四人', '四月', '四日']
>>> day = ja.analyse(4, context="day")
>>> day.text, day.hiragana
('四日', 'よっか')
>>> ja.spell(4)
'四'

```

The module functions configure a writer for one call. For instance,
`japanese.spell(4, kanji=True, context="day")` gives the same result as
`ja.spell(4, context="day")`. A new `japanese.Writer()` still uses hiragana.

Try varying a single feature while keeping the arithmetic fixed.

```python
from numerals.japanese.realisation import compose, lexicalise, linearise, orthography, realise

four = compose(4)
for context in ("number", "things", "long_objects", "people", "age", "hour", "minute", "month", "day"):
    phrase = lexicalise(four, context=context)
    words = linearise(phrase)
    print(orthography(words), realise(words).hiragana)
```

```text
四 よん
四つ よっつ
四本 よんほん
四人 よにん
四歳 よんさい
四時 よじ
四分 よんぷん
四月 しがつ
四日 よっか
```

In 四時 and 四月 the context selects a reading of 四. In 四分, 四 keeps よん and 分 takes ぷん. In 四日 the lexicon supplies the entire date word. A single rule that replaces every occurrence of よん would lose these distinctions.

### Supported contexts

- `number` accepts integers with absolute value below 10¹⁶. The first unsupported unit is 京. Zero is 零 (れい). A negative number takes the sign −, read まいなす.
- `things` covers the native series from 1 to 10. The last form is 十 (とお), without つ.
- [`long_objects`](#counting-long-objects-with-本) uses 本 for long, slender objects such as pencils. It accepts positive integers below 10¹⁶.
- `people` and `age` accept positive integers within the same numerical limit. These are grammatical forms, with no check for a plausible human lifespan.
- `hour` means a clock hour from 1 to 12. `minute` covers the minute component from 1 to 59. Omit this component for an exact hour.
- `month` means a calendar month from 1 to 12. `day` means a day of the month from 1 to 31. The two are independent. 一日 here is ついたち, the first of the month.

Each context has a default reading. Use `japanese.analyse_all()` or the Japanese command’s `--all` option for all supported pronunciations. For instance, 七人 is ななにん here, though しちにん is also common. Kanji mode includes kana where the ordinary spelling needs it, as in 四つ. Fractions, decimals, digit strings, arbitrary counters, pitch accent and phonetic transcription are outside this converter's scope.

The Python API requires an integer for `n` (excluding booleans), a boolean for `kanji` and a string for `context`. Passing the wrong type raises `TypeError`. Out-of-range values and unknown context names raise `ValueError`.

## How the four stages work

### 1. Compose the value

The starting point is the largest-unit recursion in [the English generator](../numerals/english/generation.py). Choose the largest unit that fits, call `divmod`, then recursively compose the quotient and remainder. The result is a tree of `Place(coefficient, unit, remainder)` objects and integer leaves. Each node means *coefficient × unit + remainder*.

In English the teens and tens need special treatment. Japanese lets the same recursion run down to 十. In 12, two is the remainder (十**二**). In 20, two is the coefficient (**二**十). In 22, it occupies both positions.

The large units are 万 (10⁴), 億 (10⁸) and 兆 (10¹²). Read 123,456,789 as **1 ｜ 2345 ｜ 6789** from the right.

- 1 億 gives いちおく.
- 2345 万 gives にせんさんびゃくよんじゅうごまん.
- 6789 gives ろくせんななひゃくはちじゅうきゅう.

An empty block disappears. Thus 100,000,003 is 一億三 (いちおくさん).

### 2. Build the lexical tree

`lexicalise()` returns an immutable lexical tree. A `Lexeme` pairs a spelling with an underlying reading. A `NumeralPhrase` has an optional coefficient, a head and an optional tail. A `CounterPhrase` combines a numeral and its counter. A `NegativePhrase` places the minus marker over the entire unsigned numeral.

The arithmetic contains a coefficient of one even when it goes unspoken. The lexicon produces 十, 百 and 千 for 10, 100 and 1,000, but 一万, 一億 and 一兆 for the large units. In a higher block the converter spells out an initial 一千. This gives 一千万 (いっせんまん) for ten million, as in the revision notes. 千万 (せんまん) is also possible.

A whole-word reading has priority over a final-digit choice. 一人 is ひとり, but 十一人 is じゅういちにん. By contrast, the よ of 四人 also appears in 十四人 (じゅうよにん). The `whole` and `final` mappings in each `Context` encode the difference.

### 3. Order the lexemes and spell the numeral

`linearise()` visits the coefficient, head and tail in order, placing a sign before its complement and a counter after its numeral. `orthography()` joins the spellings. Compare how the two age readings are built.

The age readings for 20 and 21 have different lexical structures.
二十歳 (*はたち*) is a single lexeme. 二十一歳 combines a numeral with
the counter 歳 in a `CounterPhrase`.

```pycon
>>> from numerals import JA, analyse, compose, japanese
>>> japanese.lexicalise(compose(20, JA), context="age")
Lexeme(kanji='二十歳', kana='はたち')
>>> phrase = analyse(21, "ja", context="age").lexical_tree
>>> phrase.numeral == japanese.lexicalise(compose(21, JA))
True
>>> phrase.numeral.tail, phrase.counter
(Lexeme(kanji='一', kana='いち'), Lexeme(kanji='歳', kana='さい'))

```

Linearisation places 一 next to 歳. The sound rule changes いち to
いっ before さい. The spelling and the reading both come from the same
ordered lexemes.

```pycon
>>> words = japanese.linearise(phrase)
>>> tuple(word.kana for word in words)
('に', 'じゅう', 'いち', 'さい')
>>> japanese.orthography(words)
'二十一歳'
>>> japanese.realise(words).hiragana
'にじゅういっさい'

```

The [Japanese realisation module](../numerals/japanese/realisation.py)
also accepts its own `Composition` objects. Its `analyse(n)` exposes
`.lexical_tree` for the structure and `.selection` for the ordered lexemes
and selection note. The result of `lexicalise()` also exposes `.words`,
`.kanji` and `.note`.

### 4. Realise the boundaries

The sound rules inspect neighbouring lexemes. They operate on kana as a compact representation of the alternations. The plus signs below separate dictionary forms.

- **Voicing.** 三百 gives さん + ひゃく → さんびゃく. 三千 gives さん + せん → さんぜん. The initial consonant of the unit changes. The final ん alone cannot predict this, since 四百 is よんひゃく and 四千 is よんせん.
- **Gemination before 百.** 六百 gives ろく + ひゃく → ろっぴゃく. 八百 gives はち + ひゃく → はっぴゃく. The unit takes its ぴゃく form. The small っ represents the first part of the long consonant, roughly [pʲː] here.
- **Gemination before 千.** 八千 gives はち + せん → はっせん, with a long [sː]. Compare 六千 (ろくせん). An explicit 一 before 千 also gives いっせん.
- **At the edge of a larger group.** 一兆, 八兆 and 十兆 give いっちょう, はっちょう and じゅっちょう. The same pattern gives 十一兆 (じゅういっちょう). Only the final 一 of 十一 is adjacent to 兆.
- **With a counter.** 二十歳 has its own reading, はたち. 二十一歳 uses the general rule for 一 + 歳, giving にじゅういっさい. In 三分 (さんぷん) the counter takes ぷん without a long consonant. In 六分 (ろっぷん) both changes occur.

These are rules for the specified numeral constructions. They do not attempt to derive the history of Japanese sound changes.

## Counting long objects with 本

Compare 6, 60 and 600 pencils. Which lexeme immediately precedes 本?

```pycon
>>> from numerals import japanese, parse
>>> [japanese.spell(n, context="long_objects") for n in (6, 60, 600)]
['ろっぽん', 'ろくじゅっぽん', 'ろっぴゃっぽん']

```

The counter has three forms. The following examples use broad IPA, with [ɴ]
for the final nasal in isolation.

- **ほん** is the default, as in にほん [ɲihoɴ].
- **ぼん** follows 三, 千 and 万. In さんぼん [samboɴ], the first ん is
  pronounced [m] before [b]. Compare よんほん. Both よん and さん end
  in ん, so the final kana alone cannot predict the form of 本.
- **ぽん** follows 一, 六, 八, 十 and 百 with gemination. In ろっぽん
  [ɾopːoɴ], っ contributes one mora to the long [pː]. In ろくじゅっぽん
  it is 十 that changes before 本, so 六 keeps its ordinary reading.

### Alternative readings

The [reading table from Tofugu](https://www.tofugu.com/japanese/japanese-counter-hon/)
lists four choices modelled here. 七 can select なな or しち. 八 and 百
can keep their final mora before ほん. 十 can give either じゅっ or じっ
before ぽん. The choice is local, so the 十 in 十八本 stays じゅう.

```pycon
>>> from numerals import parse_all
>>> for n in (7, 8, 10, 100, 18, 20, 600):
...     print(n, [a.hiragana for a in japanese.analyse_all(n, context="long_objects")])
7 ['ななほん', 'しちほん']
8 ['はっぽん', 'はちほん']
10 ['じゅっぽん', 'じっぽん']
100 ['ひゃっぽん', 'ひゃくほん']
18 ['じゅうはっぽん', 'じゅうはちほん']
20 ['にじゅっぽん', 'にじっぽん']
600 ['ろっぴゃっぽん', 'ろっぴゃくほん']

```

`spell()` and `analyse()` select the first reading. The parser checks every
licensed reading. Kanji leaves the pronunciation open, while hiragana
selects one. All these forms recover the same arithmetic tree.

```pycon
>>> [a.hiragana for a in parse_all("十本", "ja")]
['じゅっぽん', 'じっぽん']
>>> [a.hiragana for a in parse_all("じっぽん", "ja")]
['じっぽん']
>>> parse("十本", "ja") == parse("じっぽん", "ja") == parse("じゅっぽん", "ja")
True

```

### Do the changes in 六百本 need to be ordered?

In ろっぴゃっぽん, the 六–百 boundary changes ろく to ろっ and the
initial ひゃ of 百 to ぴゃ. The 百–本 boundary changes the final く of
百 to っ and ほん to ぽん. The edits to 百 affect opposite ends, and
neither creates or removes the conditions for the other.

The converter applies the rules in parallel. Each boundary reads the
original lexemes and proposes edits to the end of the word on its left
and the beginning of the word on its right. For 六百本 the edits are

| Boundary | Final kana of the left word | Initial kana of the right word |
|---|---|---|
| 六 + 百 | く → っ | ひ → ぴ |
| 百 + 本 | く → っ | ほ → ぽ |

The converter assembles each word once. In ひゃく, it takes ぴ from the
first boundary, keeps the untouched ゃ and takes っ from the second.
Omitting the optional second edit gives ぴゃく in ろっぴゃくほん.

The trace shows each boundary in isolation. Both entries start from
ひゃく. The order in which they appear follows the spelling.

```pycon
>>> a = japanese.analyse(600, context="long_objects")
>>> a.lexemes
('ろく', 'ひゃく', 'ほん')
>>> surface = japanese.realise(a.lexical_tree)
>>> [(c.before, c.after) for c in surface.changes]
[(('ろく', 'ひゃく'), ('ろっ', 'ぴゃく')), (('ひゃく', 'ほん'), ('ひゃっ', 'ぽん'))]
>>> surface.parts
('ろっ', 'ぴゃっ', 'ぽん')
>>> parse("ろっぴゃっぽん", "ja") == parse("六百本", "ja") == a.tree
True

```

The [parser](../numerals/japanese/parsing.py) already knows that ぴゃく can
express 百 after 六 or 八. Trying that form before 本 lets it recognise
ぴゃっぽん as a possible ending. It rebuilds the tree and generates the
whole reading to check the preceding context. This excludes *ろっひゃっぽん*.

## Inspect or extend the model

```python
from numerals.japanese.realisation import Lexeme, analyse

a = analyse(8_600)
assert a.lexical_tree.head == Lexeme("千", "せん")
assert [w.kana for w in a.selection.words] == ["はち", "せん", "ろく", "ひゃく"]
assert a.surface.parts == ("はっ", "せん", "ろっ", "ぴゃく")
assert [change.index for change in a.surface.changes] == [0, 2]
assert a.kanji == "八千六百"
```

A simple extension is the counter 枚 for flat objects. It takes the ordinary numeral readings, so it needs only a context entry. This experiment affects the current Python process.

```python
from numerals import japanese
from numerals.japanese import CONTEXTS, LIMIT, Context, Lexeme

CONTEXTS["sheets"] = Context(LIMIT - 1, Lexeme("枚", "まい"), {}, {})
assert japanese.spell(4, context="sheets") == "よんまい"
assert japanese.spell(600, context="sheets") == "ろっぴゃくまい"
```

For a counter with sound changes, test a productive form, a compound ending in the same digit, and a nearby form where the change must be absent. If two changes can affect the same unit, check both boundaries in the trace and parse the result in both scripts.

## Verification and reading

Run `python3 -m unittest -v tests.generation.test_japanese` from the repository root. To test the module examples, run `python3 -m doctest docs/japanese.md numerals/japanese/realisation.py` from the same location. The tests compare 0–9,999 with an independent grid of place readings. A separate left-to-right kanji reader checks numerical round trips, including 1,000 reproducible random signed integers. Selected examples check the exact spelling and pronunciation of the higher units.

The examples follow sets 1–4 and 12 of *Japanese numbers · Numerals, counters and dates*. Further references include the [University of Duisburg-Essen lesson on large numbers](https://www.uni-due.de/imperia/md/content/japan/grammar_9.pdf#page=15) for the two readings of ten million and the [Japanese–Lao dictionary numeral list](https://tetchan.net/home/lao/dic/ver2.0-web.pdf#page=321) for multiples of 兆.
