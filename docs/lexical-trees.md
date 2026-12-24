# Should `LexicalTree` be `Tree[Lexeme]`?

**Status — deferred proposal.** Revisit this when we need to preserve phrase
structure through a second stage of realisation.

The [Spanish experiment](#spanish-experiment-24-december-2026) below tests
this proposal against the flat sequence and gives a recommendation.

## What would the type parameter represent?

The [English](../numerals/english/grammar.py), [Spanish](../numerals/spanish/grammar.py) and
[Japanese](../numerals/japanese/realisation.py) grammars each define a lexical tree. In all
three, the type of a constituent tells us how its parts are related, and
the leaves are lexemes. Could we vary the type of the leaves while keeping
those relationships intact?

Consider *twenty-one* and *two hundred*. Both have two leaves. A tree
whose branches record only a sequence of children would lose the
distinction between tens and units in the first expression and a
coefficient and head in the second. We could retain those roles by
parameterising the grammatical constructors themselves.

## A possible representation

Here is a sketch for English, in pseudocode. `T` is the type of the
material at each leaf.

```text
UnsignedNumeral[T] =
    T
  | TensCompound(tens: T, units: T)
  | NumeralPhrase(coefficient: UnsignedNumeral[T],
                  head: T,
                  tail: Optional[UnsignedNumeral[T]])

Tree[T] =
    UnsignedNumeral[T]
  | NegativePhrase(marker: T, complement: UnsignedNumeral[T])

LexicalTree   = Tree[Lexeme]
InflectedTree = Tree[WordForm]
```

The unsigned complement keeps a negative marker from appearing inside
another numeral. Each language could still constrain its own trees. Bare
Spanish *mil* and Japanese 千 allow an absent coefficient. Japanese also
has a `CounterPhrase`, as in 二十一歳, whereas 二十歳 is a single lexeme.

The [arithmetic expression](../numerals/expressions.py) would remain separate.
Lexicalisation can change the shape of a tree. For example, English
*eleven* realises the entire expression `(1 × 10) + 1` as one lexeme.

## Where would this help?

A function `map_tree(f, tree)` could apply `f` to every leaf and preserve
the constructors and grammatical roles. Spanish illustrates both the
appeal and the limit of this idea. In *veintiún mil veintiuno*, the
coefficient and tail start as the same lexeme. A function of the lexeme
alone cannot choose two different forms.

One experiment would be to record agreement on each occurrence before
linearisation, then apply the existing `inflect_one` rule to each leaf.

```text
Tree[Lexeme] → Tree[Occurrence] → Tree[WordForm]
```

Other operations need word order. English ordinal formation targets the
last lexeme in the chosen order. Japanese sound changes depend on which
lexemes become neighbours, as when 一 and 歳 give いっさい. Each grammar
should remain free to linearise when it needs that information.

## When to revisit

Start with Spanish 21,021. Compare the proposed trees with the current
sequence of occurrences for *veintiún mil veintiuno* and *veintiuna mil
veintiuna*. Can a caller use the preserved structure to explain which
constituent controls agreement? If the intermediate tree adds no useful
information, keep the simpler sequence.

## Spanish experiment, 24 December 2026

**Keep the flat sequence for spelling.** For a caller that needs to
inspect agreement, offer the occurrence tree on demand. The experiment
found a use for that tree alone. Building a second tree of word forms
would pay off if a caller needed to work with inflected constituents,
for instance to extract a coefficient with its context already resolved.

Run the [prototype](../experiments/spanish_trees.py) and
[tests](../tests/test_spanish_trees.py) from the repository root.

```sh
python -m experiments.spanish_trees
python -m experiments.spanish_trees 21021 --gender feminine
python -m experiments.spanish_trees 21021021021 --gender feminine
python -m experiments.spanish_trees 100101
python -m experiments.spanish_trees 1000000000 --millardo
python -m unittest tests.test_spanish_trees
```

### What can a caller explain?

In the standalone reading of 21,021, *mil* licenses the shortened
*veintiún* in its coefficient. The tail inherits the standalone context
and gives *veintiuno*. The flat sequence already distinguishes these
forms. The more revealing test is the feminine reading.

```pycon
>>> from numerals import spanish as es
>>> from experiments import spanish_trees as t
>>> tree = es.lexicalise(next(es.decompositions(21_021)))
>>> items = t.agree(tree, gender="feminine")
>>> items.coefficient == items.tail
True
>>> print(*t.explain(items), sep="\n")
coefficient  veintiuno  feminine  (head mil within outer context)
head  mil  invariant
tail  veintiuno  feminine  (outer context)
>>> es.orthography(t.linearise(t.inflect(items)))
'veintiuna mil veintiuna'

```

The two leaves are equal even as occurrences. Their **paths** distinguish
the routes by which they receive the same gender. The existing analysis
already exposes the lexical tree. A caller with that tree and the flat
sequence can reconstruct the correspondence, but must account for
inserted *y* and the position of *negativo*. Inside the experiment,
`coefficient` always identifies the same constituent at all three stages.

Now use that entire 21,021 twice in 21,021,021,021.

```pycon
>>> tree = es.lexicalise(next(es.decompositions(21_021_021_021)))
>>> tree.coefficient == tree.tail
True
>>> items = t.agree(tree, gender="feminine")
>>> words = t.inflect(items)
>>> es.orthography(t.linearise(words))
'veintiún mil veintiún millones veintiuna mil veintiuna'
>>> es.orthography(t.linearise(words.coefficient))
'veintiún mil veintiún'

```

| Path to *veintiuno* | Where the gender comes from | Form |
| --- | --- | --- |
| `coefficient.coefficient` | Masculine *millón* encloses the first *mil* phrase | *veintiún* |
| `coefficient.tail` | Still inside the coefficient of *millón* | *veintiún* |
| `tail.coefficient` | Outer feminine context passes through the second *mil* | *veintiuna* |
| `tail.tail` | Outer feminine context directly | *veintiuna* |

Re-spelling the extracted coefficient in isolation would give *veintiún
mil veintiuno*, losing the effect of *millón*. This is a concrete use of
the word-form tree. For the trace above, the occurrence tree suffices.

Two other decisions depend on the immediate phrase.

- In 100,101, *cien mil ciento uno*, the first *ciento* is a leaf with
  no local tail even though more words follow. The second heads a phrase
  with its own tail *uno*. The flat `continuing` flag already records the
  distinction needed for inflection.
- In *ciento un millones*, the **whole** coefficient is 101. Its last
  word *un* cannot select singular *millón*. For the same value of
  10⁹, bare *mil* selects plural *millones*, whereas *uno* selects
  singular *millardo* in the alternative inventory. The scale noun's
  number and its coefficient's gender flow in opposite directions.

### What does the extra structure cost?

The [Spanish grammar](../numerals/spanish/grammar.py) parameterises its
own frozen constructors. An unsigned complement excludes nested signs.
The lexicaliser and arithmetic expressions are unchanged. Both paths
share `coefficient_gender`, `head_occurrence`, `inflect_one` and
`orthography`. The normal writer still uses the flat path.

| Operation | Flat path | Experimental path |
| --- | --- | --- |
| Resolve agreement | Walk phrases and order occurrences together | Walk phrases and rebuild them with occurrences |
| Inflect | Map over a tuple | Map over the tree and rebuild its branches |
| Order | Already done | Walk the word-form tree, insert *y* and position the marker |

For a lexical tree with B branches the experiment constructs 2B extra
branch objects, six in the nested example. Both paths also construct
leaves and an ordered result. The flat implementation copies partial
tuples during recursion, so branch counts alone do not predict timings.
The tree version also has more cases to maintain when a constructor
changes. In particular, plain `map_tree` can handle inflection only
**after** a contextual walk has resolved agreement.

The parity tests exercise 5,706 cases across genders, signs, scale
boundaries, alternative decompositions and a seeded sample. Erasing
either stage's annotations recovers the input tree. Projecting each
stage into order matches the full flat records, including rule reasons.
The same cases also matched an independent run against the unmodified
[base revision](https://github.com/jahooker/numerals/tree/3020a3b491b4c4370dd7f7b14439f754980b02d3).
This tests equivalence to the existing grammar, including its choice to
pass feminine agreement through *mil*. It does not establish how often
speakers choose that variant.

These are local CPython 3.12.16 medians in microseconds per call over
seven batches of 10,000 calls. Both start from a prebuilt lexical tree
and end with ordered word forms, excluding explanation and spelling.

| Feminine context | Flat | Trees |
| --- | ---: | ---: |
| 21,021 | 5.44 | 7.05 |
| 100,101 | 6.80 | 10.71 |
| 21,021,021,021 | 12.55 | 18.45 |

To repeat the comparison, run this from the repository root.

```python
from statistics import median
from timeit import repeat
from numerals import spanish as es
from experiments import spanish_trees as t

for n in (21_021, 100_101, 21_021_021_021):
    tree = es.lexicalise(next(es.decompositions(n)))
    def flat():
        return es.inflect(es.linearise(tree, gender="feminine"))

    def nested():
        return t.linearise(t.inflect(t.agree(tree, gender="feminine")))

    assert flat() == nested()
    for fn in (flat, nested):
        times = repeat(fn, number=10_000, repeat=7)
        print(n, fn.__name__, round(median(times) * 100, 2), "µs")
```

### Where should the other grammars linearise?

The tests exercise two reasons to let each grammar choose its own order
of operations.

- [English](../numerals/english/grammar.py) inflects the last ordered
  lexeme. On the same tree for 21, the ordinary order ends in *one*
  (*first*). Feeding the inverted sequence to the low-level inflector
  instead targets *twenty* (*twentieth*). This is a diagnostic probe.
  The public writer rejects inverted ordinals. A leaf map alone has no
  way to identify that last position.
- [Japanese](../numerals/japanese/realisation.py) selects 二十歳
  (*はたち*) as one lexeme. In 二十一歳 the numeral's tail 一 and the
  counter 歳 become neighbours across a constituent boundary. Without
  the counter the numeral ends in *いち*. With it the pair gives
  *いっさい*. A pairwise pass over ordered lexemes sees both inputs.

Keep the generic constructors local to Spanish in this experiment.
Revisit shared traversal code when a second grammar needs the same
operation on the same roles. English sequences and Japanese counter
phrases already have different structural constraints.
