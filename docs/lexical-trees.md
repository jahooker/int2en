# Generic grammatical trees

All three grammars use `Tree[T]`. The type parameter tells us what each
leaf contains. The constructor tells us how the children are related.
A tree for *twenty-one* distinguishes tens and units. A tree for *two
hundred* distinguishes a coefficient and a head. Mapping both to strings
preserves that difference.

```pycon
>>> from numerals import english as en, spanish as es, japanese as ja, map_tree
>>> def lemma(word):
...     return word.lemma
>>> map_tree(lemma, en.analyse(21).lexical_tree)
TensCompound(tens='twenty', units='one')
>>> map_tree(lemma, en.analyse(200).lexical_tree)
NumeralPhrase(coefficient='two', head='hundred', tail=None)

```

The [arithmetic expression](../numerals/expressions.py) has a different
job. Lexicalisation may collapse several arithmetic nodes into one leaf,
as in English *eleven* or Japanese 二十歳. Only after lexicalisation do
we have a grammatical tree to map.

## What each grammar admits

The [shared module](../numerals/trees.py) defines frozen grammatical
constructors and a single traversal. Each grammar specialises the child
types and exposes its own `Unsigned[T]`, `Tree[T]` and `map_tree`. Use the
language-specific versions for precise argument and return annotations.
Use `numerals.map_tree` for code that handles all three grammars.

| Role | English | Spanish | Japanese |
| --- | --- | --- | --- |
| Coefficient of a numeral phrase | Required | May be absent, as in *mil* | May be absent, as in 十 |
| Tail | Optional unsigned numeral | Optional unsigned numeral | Optional unsigned numeral |
| Tens compound | Tens and units | Tens and units | Uses a numeral phrase |
| Negative complement | Unsigned numeral | Unsigned numeral | Unsigned numeral |
| Additional construction | Nested, unsigned groups in a sequence | — | Counter attached to an unsigned numeral |

The concrete constructors check the permitted branches at runtime.
A negative cannot contain another negative. A counter cannot attach to
a counter phrase. The lexicaliser decides which particular heads permit
a silent coefficient. For example, the Japanese grammar distinguishes
千 from the explicit 一千 in 一千万.

`LexicalTree` and `UnsignedNumeral` specialise the leaf type to `Lexeme`.
Their runtime unions still support existing `isinstance` checks on branch
shape. Python erases the leaf type of generic branches. Use annotations
to describe the payload at each stage.

The mapper visits each occurrence once, even when several positions
share a lexeme. It preserves concrete branch classes, absent children
and branch metadata such as Japanese selection notes. A leaf may be
any value except a grammatical branch or `None`, which marks an absent
child. Use immutable, hashable leaves when the tree must be hashable.

## Where each grammar linearises

| Grammar | Before linearisation | After linearisation |
| --- | --- | --- |
| [Spanish](../numerals/spanish/grammar.py) | Select lexemes, resolve agreement, inflect | Join the ordered forms |
| [English](../numerals/english/grammar.py) | Select lexemes and groups | Inflect the final lexeme of an ordinal, then apply orthography |
| [Japanese](../numerals/japanese/realisation.py) | Select lexemes and counter readings | Read adjacent pairs for sound changes and join kanji from the same lexical order |

### Spanish agreement

The lexical tree alone gives the same input to a leaf function twice in
21,021. Agreement therefore needs a contextual walk before we can map
`inflect_one` independently over each occurrence.

```pycon
>>> phrase = es.lexicalise(next(es.decompositions(21_021)))
>>> phrase.coefficient == phrase.tail
True
>>> items = es.agree(phrase)
>>> items.coefficient.gender, items.tail.gender
('masculine', 'standalone')
>>> forms = es.inflect_tree(items)
>>> forms == es.map_tree(es.inflect_one, items)
True
>>> es.orthography(es.linearise_forms(forms))
'veintiún mil veintiuno'
>>> feminine = es.agree(phrase, gender="feminine")
>>> feminine.coefficient == feminine.tail
True
>>> es.orthography(es.linearise_forms(es.inflect_tree(feminine)))
'veintiuna mil veintiuna'

```

In the feminine example only the paths distinguish the two occurrences.
Now put the entire phrase on both sides of *millón*. Its coefficient
takes masculine agreement. Its tail inherits the outer feminine context.
Each *mil* sits inside one of those two domains.

```pycon
>>> phrase = es.lexicalise(next(es.decompositions(21_021_021_021)))
>>> phrase.coefficient == phrase.tail
True
>>> items = es.agree(phrase, gender="feminine")
>>> items.coefficient.tail.gender, items.tail.tail.gender
('masculine', 'feminine')
>>> forms = es.inflect_tree(items)
>>> forms.head.form, forms.head.reason
('millones', 'plural scale noun')
>>> es.orthography(es.linearise_forms(forms.coefficient))
'veintiún mil veintiún'
>>> es.orthography(es.linearise_forms(forms.tail))
'veintiuna mil veintiuna'

```

Extracting the inflected coefficient preserves the effect of *millón*.
Spelling 21,021 afresh would lose that information. The two extra trees
cost one new branch per original branch at each stage. The writer uses
them transiently. Call the stages directly to inspect or reuse a subtree.

The tuple API still works. `linearise` projects the agreement tree into
ordered occurrences. The writer waits until it has a tree of word forms.
Both projections use the same rules to insert *y* and position *menos*
or *negativo*.

```pycon
>>> es.inflect(es.linearise(phrase, gender="feminine")) == es.linearise_forms(forms)
True

```

### English grouping and ordinal position

The mapper preserves nested groups. The writer chooses word order and
inserts conjunctions separately. Its ordinal rule can then find the
final word whether that word is a head or a unit.

```pycon
>>> groups = en.analyse("1901", context="pairs").lexical_tree
>>> en.map_tree(lemma, groups)
SequencePhrase(parts=('nineteen', SequencePhrase(parts=('oh', 'one'))))
>>> en.spell(21_000, ordinal=True), en.spell(21_021, ordinal=True)
('twenty-one thousandth', 'twenty-one thousand and twenty-first')
>>> en.spell(21, inverted=True)
'one and twenty'

```

Inversion is available for cardinals only.

### Japanese counter boundaries

An age of 20 selects a whole word. At 21 the numeral's tail and the
counter become adjacent during linearisation. Their pronunciation
depends on that boundary.

```pycon
>>> ja.map_tree(lambda w: w.kana, ja.analyse(20, context="age").lexical_tree)
'はたち'
>>> age = ja.analyse(21, context="age").lexical_tree
>>> ja.map_tree(lambda w: w.kanji, age)
CounterPhrase(numeral=NumeralPhrase(coefficient='二', head='十', tail='一'), counter='歳')
>>> words = ja.linearise(age)
>>> words[-2:] == (age.numeral.tail, age.counter)
True
>>> ja.realise(words[:-1]).hiragana, ja.realise(words).hiragana
('にじゅういち', 'にじゅういっさい')

```

Japanese order depends only on roles, so `ja.linearise` can also order
mapped leaves. Pass the original lexemes to `realise` because the sound
rules consult their lexical identities.

Run `python -m doctest docs/lexical-trees.md` and
`python -m unittest tests.test_trees` from the repository root.
