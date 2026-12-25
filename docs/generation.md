# Generating numerals

[Quick start](../README.md) · [English](english.md) · [Spanish](spanish.md) · [Japanese](japanese.md) · [Parsing](parsing.md)

Use `spell` for a string and `analyse` to inspect the choices behind it.
The language codes are `en`, `es` and `ja`.

- [Compare languages](#compare-the-three-languages) or [use one converter](#individual-converters)
- [Configure a writer](#writers-and-utterances) and [choose a scale](#choosing-a-scale)
- [Inspect arithmetic trees](#experiment-with-the-trees) and [choose a decomposition](#choose-a-decomposition)
- [Count lexemes and syllables](#count-lexemes-and-syllables)

```pycon
>>> from numerals import analyse, spell
>>> result = analyse(21_021, "es")
>>> result.value, result.text
(21021, 'veintiún mil veintiuno')
>>> result.lexemes
('veintiuno', 'mil', 'veintiuno')
>>> result.text == spell(21_021, "es")
True

```

The analysis records the arithmetic in `.tree` and the language's
constituents in `.lexical_tree`. Use `.explain()` for a readable summary.

## Compare the three languages

To see how each language groups the same digits, run

```sh
python3 -m numerals --explain 21_021
```

```text
en  21,021 = (((2 × 10) + 1) × 1000) + ((2 × 10) + 1)
Lexemes  twenty + one + thousand + and + twenty + one
Result   twenty-one thousand and twenty-one

es  21,021 = (((2 × 10) + 1) × 1000) + ((2 × 10) + 1)
Lexemes  veintiuno + mil + veintiuno
Rule     veintiuno → veintiún (apocope before a masculine noun or mil)
Result   veintiún mil veintiuno

ja  21,021 = (2 × 10000) + ((1 × 1000) + ((2 × 10) + 1))
Lexemes  に + まん + せん + に + じゅう + いち
Kanji    二万千二十一
Reading  にまんせんにじゅういち
```

English and Spanish both use 21 twice. In Spanish only the first occurrence precedes *mil*, so only that one loses its final vowel. Japanese splits off two ten-thousands, leaving 1,021. The thousand is still present in 千.

## Individual converters

Use `spell()` on a language package when the language is fixed. Use
`numerals.spell(source, language)` when the language is an input. Both
accept the same options and return the text of the corresponding
`analyse()` result.

```pycon
>>> from numerals import english, spanish, japanese
>>> [language.spell(306) for language in (english, spanish, japanese)]
['three hundred and six', 'trescientos seis', 'さんびゃくろく']

```

Each package also exposes `decompositions()` for inspecting the arithmetic
trees available to its grammar. Pass a chosen tree directly to `spell()`
or `analyse()` to preserve it.

```pycon
>>> ordinary, hundreds, mixed = english.decompositions(1500)
>>> english.spell(ordinary), english.spell(hundreds), english.spell(mixed)
('one thousand five hundred', 'fifteen hundred', 'one and a half thousand')

```

## Writers and utterances

Each language has a `Writer`. Give it the preferences you want to keep.
Pass the grammatical context of each utterance to `writer.spell()` or
`writer.analyse()`. Both methods accept the same inputs. The first returns
the text and the second shows how the writer chose it.

| Language | Preferences on the writer | Context on each call |
| --- | --- | --- |
| [English](../numerals/english/writer.py) | Arithmetic and reading preferences, scale, word order and punctuation | `ordinal` and `context` (number, things, digits, pairs or year) |
| [Spanish](../numerals/spanish/writer.py) | Scale inventory, arithmetic preference and negative marking | `gender` (standalone, masculine or feminine) |
| [Japanese](../numerals/japanese/writer.py) | Script (`kanji`) | `context` (number, people, month, day and other counters) |

The module functions configure a writer for one call. A writer instance
keeps its preferences across calls. Try [English years](english.md#read-english-digit-strings-and-years),
[Spanish agreement](spanish.md#gender-and-negative-numbers) or
[Japanese counters](japanese.md#one-value-several-readings).

## Experiment with the trees

Different arithmetic trees can represent the same integer. The generation
functions accept integers or explicit expressions.

```pycon
>>> from numerals import EN, ES, JA, Atom, Add, Mul, Neg
>>> from numerals import compose, evaluate, regroup, as_hundreds, analyse, spell
>>> x = compose(21_021, EN)
>>> x == compose(21_021, ES)
True
>>> y = regroup(x, JA)
>>> x == y
False
>>> evaluate(x) == evaluate(y) == 21_021
True
>>> spell(x, "es")
'veintiún mil veintiuno'
>>> spell(y, "ja", kanji=True)
'二万千二十一'
>>> spell(Neg(y), "ja")
'まいなすにまんせんにじゅういち'

```

The three languages share the same arithmetic representation for eleven. A dictionary entry can cover a whole constituent. English and Spanish select a single word, while Japanese expresses the ten and the final one separately.

```pycon
>>> eleven = Add(Mul(Atom(1), Atom(10)), Atom(1))
>>> [analyse(eleven, lang).lexemes for lang in ("en", "es", "ja")]
[('eleven',), ('once',), ('じゅう', 'いち')]

```

Even within one language, a change of factorisation can produce a paraphrase.

```pycon
>>> a = compose(1500, EN)
>>> b = as_hundreds(a)
>>> evaluate(a) == evaluate(b) and a != b
True
>>> spell(a, "en"), spell(b, "en")
('one thousand five hundred', 'fifteen hundred')

```

## Choose a decomposition

The grammar defines the possibilities. A speaker can rank them.
`compose(n, units)` builds one arithmetic tree using the largest available
unit at each step. `decompositions(n, language)` yields the distinct trees
the grammar accepts, starting with its usual reading.

```pycon
>>> from numerals import decompositions, formula, select, spell
>>> for tree in decompositions(1500, "en"):
...     print(formula(tree), "→", spell(tree, "en"))
(1 × 1000) + (5 × 100) → one thousand five hundred
((1 × 10) + 5) × 100 → fifteen hundred
(1 × 1000) + (1000 ÷ 2) → one and a half thousand
>>> [spell(t, "es") for t in decompositions(10**9, "es")]
['mil millones', 'un millardo']
>>> [spell(t, "ja", kanji=True) for t in decompositions(1500, "ja")]
['千五百']

```

English also offers [halves of scale units](english.md#express-halves-of-scale-units).
Spanish can use [two scale inventories](spanish.md#choose-a-scale).
Japanese has one decomposition per integer and selects the counter reading
during lexicalisation.

`select` takes the first tree by default. If there are alternatives and
you supply a scoring function, the highest score wins. Ties go to the
first tree with that score. You can pass the same function to `analyse`
or `spell` when starting from an integer.

```pycon
>>> from numerals import prefer_hundreds, prefer_largest_unit, prefer_fewest_lexemes
>>> chosen = select(decompositions(1500, "en"), prefer_hundreds)
>>> spell(chosen, "en")
'fifteen hundred'
>>> spell(-1501, "en", preference=prefer_hundreds, ordinal=True)
'negative fifteen hundred and first'
>>> spell(10**9, "es", preference=prefer_largest_unit)
'un millardo'
>>> spell(1521, "en", preference=prefer_fewest_lexemes("en"))
'fifteen hundred and twenty-one'
>>> brief = prefer_fewest_lexemes("en")
>>> [spell(n, "en", preference=brief) for n in (1900, 2000, 2100)]
['nineteen hundred', 'two thousand', 'twenty-one hundred']

```

`prefer_largest_unit` scores the leading unit. `prefer_fewest_lexemes`
counts the ordered lexemes in the ordinary cardinal reading, including
conjunctions. In the last example, *twenty-one hundred* has three lexemes
and *two thousand one hundred* has four. At 2,000 both readings have two
lexemes, so *two thousand* wins the tie by coming first.

You can pass a custom score to `spell` too. For example, this speaker
counts in hundreds for years before 2000.

```pycon
>>> from numerals import evaluate
>>> def year_preference(tree):
...     return prefer_hundreds(tree) if evaluate(tree) < 2000 else prefer_largest_unit(tree)
>>> [spell(n, "en", preference=year_preference) for n in (1900, 2000)]
['nineteen hundred', 'two thousand']
>>> spell(chosen, "en", preference=prefer_largest_unit)
'fifteen hundred'

```

An explicit tree bypasses scoring. The grammar checks that it is one of
the admissible decompositions and preserves it. An incompatible tree raises `ValueError`. Use
`regroup(tree, JA)` to request a new Japanese factorisation explicitly.

## Count lexemes and syllables

`lexeme_count` and `syllable_count` return positive counts. Pass an
integer for its default cardinal, or pass an expression, a phrase or an
English reading to measure a particular choice.

```pycon
>>> from numerals import decompositions, lexeme_count, spell, syllable_count
>>> from numerals import prefer_fewest_lexemes, prefer_fewest_syllables
>>> for n in (2000, 2100):
...     for tree in decompositions(n, "en"):
...         print(spell(tree, "en"), lexeme_count(tree, "en"), syllable_count(tree, "en"))
two thousand 2 3
twenty hundred 2 4
two thousand one hundred 4 6
twenty-one hundred 3 5

```

Consider three separate questions about 500,000.

- **Grammaticality.** Which phrases does the grammar allow? Both *half a
  million* and *five hundred thousand* express the same number.
- **Description.** How long is each phrase? Both contain three lexemes.
  *Half a million* has four syllables and *five hundred thousand* has five.
- **Speaker preference.** What does the speaker want to convey? Someone
  reporting progress towards a target of a million signatures might say
  *half a million* to emphasise the halfway point. Someone comparing
  successive totals might say *four hundred thousand*, *five hundred
  thousand* and *six hundred thousand* to keep the unit constant.

The two built-in length preferences illustrate ways to rank phrases.
Whether either count influences a speaker's choice in fluent speech is
an empirical question. Each function negates its count because higher
scores win. Here the lexeme counts tie, so the first phrase in grammar
order wins. The syllable counts favour *half a million*.

```pycon
>>> spell(500_000, "en", preference=prefer_fewest_lexemes("en"))
'five hundred thousand'
>>> spell(500_000, "en", preference=prefer_fewest_syllables("en"))
'half a million'

```

You can also rank phrases directly. For example, to fit a line of verse,
choose the phrase closest to four syllables, breaking ties in favour of
fewer lexemes. The language-specific functions take a lexical tree.

```pycon
>>> from numerals import english
>>> def fit_line(phrase):
...     return (abs(english.syllable_count(phrase) - 4), english.lexeme_count(phrase))
>>> english.realise(min(english.generate(2000), key=fit_line))
'twenty hundred'

```

Counts follow the grammar's pronunciation conventions. English counts
full cardinal forms, including *and* and both parts of *twenty-one*.
Spanish counts inflected words separately, so *cien* has one syllable
and *ciento* has two. Japanese estimates syllables after sound changes.

### Japanese syllables and morae

Compare 3 as a number with 3 in the native counting series. A syllable
can carry one or two morae in these examples. The nasal ん in さん and
the first half of the long consonant in みっつ each add a mora without
starting a syllable.

```pycon
>>> from numerals import japanese
>>> for n, context in [(3, "number"), (3, "things"), (9, "number"), (600, "number")]:
...     result = japanese.analyse(n, context=context)
...     phrase = result.lexical_tree
...     print(result.hiragana, japanese.syllable_count(phrase), japanese.mora_count(phrase))
さん 1 2
みっつ 2 3
きゅう 1 2
ろっぴゃく 3 4

```

For the hiragana this grammar produces, count one mora per character
except small ゃ, ゅ and ょ. Each combines with the preceding character.
Thus きゅ・う [kʲɯː] has two morae, with the second prolonging the vowel.

For 600, the grammar selects ろく + ひゃく and realises ろっ + ぴゃく.
The vowel of く disappears and the closure of the following consonant
occupies its mora. The result still has four morae (ろ・っ・ぴゃ・く)
but only three syllables (ろっ・ぴゃ・く, broadly [ɾop.pʲa.kɯ]).

The syllable heuristic groups any non-initial い, う or お with the
preceding syllable within each realised part. This covers long vowels
such as とお and also groups distinct vowels such as つい in ついたち.
A new part always starts a syllable. Compare the same vowel sequence
across the boundary in ひゃく + いち.

```pycon
>>> for n, context in [(1, "day"), (101, "number")]:
...     phrase = japanese.analyse(n, context=context).lexical_tree
...     print(japanese.realise(phrase).parts, japanese.syllable_count(phrase), japanese.mora_count(phrase))
('ついたち',) 3 4
('ひゃく', 'いち') 4 4

```

Both readings have four morae. Counting them requires no decision about
whether adjacent vowels belong to the same syllable.

## Choosing a scale

Choose a scale from the language package when you create a writer.
English and Spanish share the arithmetic of the long scale. They give
the unit at 10¹² different names.

```pycon
>>> from numerals import english, spanish
>>> short = english.Writer(scale=english.ShortScale)
>>> long = english.Writer(scale=english.LongScale)
>>> es = spanish.Writer(scale=spanish.Scale)
>>> short.spell(10**12), long.spell(10**12), es.spell(10**12)
('one trillion', 'one billion', 'un billón')

```

See the [English scale example](english.md#customise-the-scale) and
[Spanish scale example](spanish.md#choose-a-scale) for custom vocabularies.

## Repository layout

[Generation](../numerals/generation.py) exposes `spell`, `analyse`, `decompositions`,
`readings`, `lexeme_count`, `syllable_count`, `prefer_fewest_lexemes` and
`prefer_fewest_syllables`. These functions are also available
directly from `numerals`. The [language registry](../numerals/_languages.py)
connects them to the [English](../numerals/english/), [Spanish](../numerals/spanish/)
and [Japanese](../numerals/japanese/) grammars and writers.

[Parsing](../numerals/parsing/) checks candidate trees with the forward
grammar. Generation works independently. Each language’s `parsing.py`
loads only when you request a parse in that language.

Run `python3 -m numerals` with integers to compare languages or
`python3 -m numerals.japanese` for the Japanese CLI.

The [tests](../tests/) cover the Python interfaces and both command-line tools.
The [guides and design notes](./) include the [style guide](style.md).
The [experiments](../experiments/) explore alternative representations of integers.

- [Expressions](../numerals/expressions.py) defines immutable, hashable nodes, the interpreter, recursive composition and regrouping. `Neg` scopes over the whole magnitude. Zero remainders are omitted. The coefficient one survives until lexicalisation.
- [Analysis](../numerals/analysis.py) exposes the tree, its value, the selected lexical forms, changes and output. `explain()` prints these stages. The [Japanese analysis](../numerals/japanese/grammar.py) also exposes `.kanji` and `.hiragana`.
- [Scales](../numerals/scales.py) computes short- and long-scale exponents and selects units by magnitude. [English](../numerals/english/scales.py) supplies scale names and [Spanish](../numerals/spanish/scales.py) supplies singular and plural forms.

The shared range for unrestricted cardinals is |n| < 10¹⁶, the limit of the Japanese vocabulary. English and Spanish also accept larger magnitudes up to their respective scale limits. The existing converters and [decimal decomposition experiments](../experiments/decompose10.py) can be used independently.

## Test generation

Run the [generation tests](../tests/generation/) from the repository root.
Select individual modules for a narrower check.

```sh
python3 -m unittest discover -s tests/generation -v
python3 -m unittest -v tests.generation.test_english
python3 -m unittest -v tests.generation.test_spanish
python3 -m unittest -v tests.generation.test_japanese
python3 -m unittest -v tests.generation.test_numerals
python3 -m unittest -v tests.generation.test_decompositions
python3 -m unittest -v tests.generation.test_readings
python3 -m unittest -v tests.generation.test_writers
python3 -m unittest -v tests.generation.test_scales
```

The [full test commands](../README.md#running-the-tests) also cover parsing,
the decimal experiments and documentation examples.
