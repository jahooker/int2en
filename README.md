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

The generation functions accept integers or explicit expressions. The following examples also run with `python3 -m doctest README.md`.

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

## Parse words back into trees

Use `--parse` with a language and one or more complete expressions. Quote each expression containing spaces.

```sh
python3 -m numerals --parse -l en "fifteen hundred" "one thousand five hundred"
```

```text
1500 = ((1 × 10) + 5) × 100
1500 = (1 × 1000) + (5 × 100)
```

The first speaker counts hundreds. The second adds five hundreds to one thousand. Both expressions denote 1,500, so converting to an integer and calling `compose` would lose the speaker's choice. `parse` returns an immutable expression. Call `evaluate` when you want its value.

```pycon
>>> from numerals import parse, parse_all, ParseError, formula
>>> hundreds = parse("fifteen hundred", "en")
>>> thousands = parse("one thousand five hundred", "en")
>>> hundreds == as_hundreds(thousands)
True
>>> evaluate(hundreds) == evaluate(thousands) == 1500
True
>>> spell(hundreds, "en")
'fifteen hundred'
>>> formula(parse("mil millones", "es"))
'(1 × 1000) × 1000000'
>>> formula(parse("un millardo", "es"))
'1 × 1000000000'

```

The distinction between structure and pronunciation matters in the other direction too. A single spelling can have two readings. Japanese 十 can express ordinary ten or ten things. Both readings have the same arithmetic tree.

```pycon
>>> [a.hiragana for a in parse_all("十", "ja")]
['じゅう', 'とお']
>>> parse("十", "ja")
Mul(left=Atom(value=1), right=Atom(value=10))
>>> [a.hiragana for a in parse_all("十", "ja", context="things")]
['とお']
>>> a, = parse_all("さんぜんろっぴゃくはち", "ja")
>>> a.value, a.kanji, a.lexemes
(3608, '三千六百八', ('さん', 'せん', 'ろく', 'ひゃく', 'はち'))

```

- `parse_all` returns a tuple of distinct [analyses](numerals/analysis.py). Identical analyses collapse to one, as when Spanish *dos* gives no clue to gender. Use `--explain` to see every analysis on the command line.
- `parse` requires exactly one distinct tree. If the analyses disagree on structure, it raises `AmbiguousNumeralError` with the alternatives in `.analyses`. Equal values alone cannot resolve that disagreement.
- If no reading fits, `parse_all` returns `()` and `parse` raises `ParseError`, a subclass of `ValueError`. Invalid options raise errors even when using `parse_all`.

Omitted options are inferred. Supply the same options as for `spell` to narrow the search. A tree records arithmetic, so pass the grammatical options again to reproduce a particular form, or use the analysis's `.text`.

```pycon
>>> tree = parse("negative twenty-first", "en")
>>> spell(tree, "en", ordinal=True)
'negative twenty-first'
>>> parse("one and twenty", "en") == parse("twenty-one", "en")
True
>>> parse("veintiún mil veintiuno", "es") == compose(21_021, ES)
True
>>> parse_all("veintiuna", "es", gender="masculine")
()
>>> parse_all("one hundred five", "en")
()
>>> parse_all("さんせん", "ja")
()
>>> parse("uno millón", "es")
Traceback (most recent call last):
    ...
numerals.parsing.ParseError: invalid es numeral for the requested grammar: 'uno millón'

```

```sh
python3 -m numerals --parse -l es --explain "veintiún mil veintiuno"
python3 -m numerals --parse -l ja --explain 十
python3 -m numerals --parse -l ja --context age はたち 二十一歳
```

### How the inverse grammar works

[The parser](numerals/parsing.py) recognises lexical constituents and open scale words. A lexical entry such as *eleven* already supplies a subtree. An open scale such as *hundred* needs a coefficient. The largest overt scale splits the expression into a coefficient and an optional remainder. Recursion on each side builds the `Mul` and `Add` nodes directly. A leading negative applies to the entire tree.

- **English** recovers the cardinal lemma of a final ordinal using the same clitic as the generator. In *one and twenty* the units come first in speech but occupy the right branch of the addition. The parser tries both orders where appropriate.
- **Spanish** indexes the outputs of the existing inflection rules. *Cien* and *ciento* supply the same subtree. Bare *mil* supplies an implicit coefficient of one. In *mil millones* that whole thousand is the coefficient of *millones*.
- **Japanese** uses [a segmenter](numerals/_japanese_forms.py) built from the kanji, the surface parts produced by the existing sound rules and the counter lexicon. In ろっぴゃく, ろっ contributes six and ぴゃく contributes the scale hundred. Whole-word readings such as はたち have their own lexical entries. The segmenter tries all matching prefixes and bounds the search by the four available four-digit groups.

Each candidate must pass the forward grammar's structural and range checks **and** reproduce the complete input. This final check enforces *and*, hyphens, agreement, counter limits and phonological environments without duplicating those rules. Input is lowercased, normalised to Unicode NFC and stripped of excess whitespace. Accents, punctuation and word boundaries still matter. For example, the British grammar accepts *one hundred and five* and rejects *one hundred five*.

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

The shared range for unrestricted cardinals is |n| < 10¹⁶, the limit of the Japanese vocabulary. English and Spanish also accept larger magnitudes up to their respective scale limits. Generation and parsing cover complete signed integer expressions in these grammars. The parser does not extract numbers from running prose or accept arbitrary dialectal variants. Digit strings with leading zeros, telephone numbers and years still have their own methods on `Writer`. The existing converters and [decimal decomposition experiments](decompose10.py) can be used independently.

## Run the tests

```sh
python3 -m unittest discover -v
python3 -m doctest README.md
```

[The shared tests](test_numerals.py) check structural equality, meaning-preserving transformations, context-sensitive realisation and CLI behaviour. They also compare the new readings with the original converters across the first thousand integers.

[The parsing tests](test_parsing.py) check hand-built structures, invalid forms and both directions of the mapping. For a generated analysis `a`, parsing `a.text` with its grammatical options must recover `a.tree`, and parsing without those hints must include `a` among the alternatives.
