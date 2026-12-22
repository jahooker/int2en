# Numerals in English, Spanish and Japanese

What does it mean for two numeral expressions to be equivalent? This project gives [the question in the original English notes](int2en.md) an executable answer. Each expression is an arithmetic tree. Different trees can evaluate to the same integer, and different languages can read the same tree differently.

From the repository root, with Python 3.10+ and no extra packages, try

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

## Experiment with the trees

The public functions accept integers or explicit expressions. The following examples also run with `python3 -m doctest README.md`.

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

The three languages share the same tree for eleven. A dictionary entry can cover a whole constituent. English and Spanish select a single word, while Japanese expresses the ten and the final one separately.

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

`evaluate` interprets arbitrary trees. Each grammar accepts its own canonical trees, plus the English four-digit hundreds alternative. An incompatible tree raises `ValueError`. Use `regroup(tree, JA)` to request a new Japanese factorisation explicitly. This keeps the choice of structure visible to the caller.

## Vary the grammatical context

```pycon
>>> spell(201, "en", ordinal=True)
'two hundred and first'
>>> spell(21, "en", inverted=True)
'one and twenty'
>>> spell(21, "es", gender="masculine"), spell(21, "es", gender="feminine")
('veintiún', 'veintiuna')
>>> spell(10**9, "es"), spell(10**9, "es", millardo=True)
('mil millones', 'un millardo')
>>> four = compose(4, JA)
>>> [spell(four, "ja", context=c) for c in ("number", "hour", "month", "day")]
['よん', 'よじ', 'しがつ', 'よっか']
>>> reading = analyse(3608, "ja")
>>> reading.kanji, reading.hiragana
('三千六百八', 'さんぜんろっぴゃくはち')
>>> reading.lexemes
('さん', 'せん', 'ろく', 'ひゃく', 'はち')

```

The CLI compares all three by default. Select one language for its extra options.

```sh
python3 -m numerals 11 1000 10000 -1_000_000
python3 -m numerals -l en --hundreds 1500 1905
python3 -m numerals -l en --ordinal 5 12 21 201
python3 -m numerals -l es --gender feminine 21 221 21000001
python3 -m numerals -l es --millardo 1000000000
python3 -m numerals -l ja --context age --explain 20 21
python3 -m numerals -l ja --kanji 3608
```

## Implementation and scope

- [Expressions](numerals/expressions.py) defines immutable, hashable nodes, the interpreter, recursive composition and regrouping. `Neg` scopes over the whole magnitude. Zero remainders are omitted. The coefficient one survives until lexicalisation.
- [Analysis](numerals/analysis.py) exposes the tree, its value, the selected lexical forms, changes and output. `explain()` prints these stages. Only Japanese provides both a spelling and a pronunciation.
- [English](numerals/english.py) reuses the vocabulary of [Writer](int2en.py) and its [ordinal clitic](clitics.py). The new grammar uses the short scale and inserts *and* before an additive remainder below 100. It uses *zeroth* for 0. Inverted order is a cardinal option.
- [Spanish](numerals/spanish.py) reuses the [Spanish lexicon](int2es.py). The default is a standalone cardinal. Gender selects ordinary prenominal forms, with feminine agreement through *mil* and masculine agreement before *millón*. The caller supplies any noun. Use `ES_MILLARDO` with `millardo=True` for explicit trees using that unit.
- [Japanese](numerals/japanese.py) translates arithmetic nodes directly to [Place](int2ja/int2ja.py) and reuses the existing [counter and sound rules](int2ja/README.md). The supported contexts are `number`, `things`, `people`, `age`, `hour`, `minute`, `month` and `day`.

The shared range for unrestricted cardinals is |n| < 10¹⁶, the limit of the Japanese vocabulary. English and Spanish also accept larger magnitudes up to their respective scale limits. This is a generator for signed integers. It does not parse natural-language text. Digit strings with leading zeros, telephone numbers and years still have their own methods on `Writer`. The existing converters and [decimal decomposition experiments](decompose10.py) can be used independently.

## Run the tests

```sh
python3 -m unittest discover -v
python3 -m doctest README.md
```

[The shared tests](test_numerals.py) check structural equality, meaning-preserving transformations, context-sensitive realisation and CLI behaviour. They also compare the new readings with the original converters across the first thousand integers.
