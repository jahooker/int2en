# Should `LexicalTree` be `Tree[Lexeme]`?

**Status — deferred proposal.** Revisit this when we need to preserve phrase
structure through a second stage of realisation.

## What would the type parameter represent?

The [English](../numerals/english/syntax.py), [Spanish](../numerals/spanish/grammar.py) and
[Japanese](../numerals/japanese/realisation.py) grammars each define a lexical tree. In all
three, the type of a constituent tells us how its parts are related, and
the leaves are lexemes. Could we vary the type of the leaves while keeping
those relationships intact?

Consider *twenty-one* and *two hundred*. Both have two leaves. A tree
whose branches record only a sequence of children would lose the
distinction between tens and units in the first expression and a
pre-head dependent and head in the second. We could retain those roles by
parameterising the grammatical constructors themselves.

## A possible representation

Here is a sketch for English, in pseudocode. `T` is the type of the
material at each leaf.

```text
UnsignedNumeral[T] =
    T
  | TensCompound(tens: T, units: T)
  | NumeralPhrase(pre_head: UnsignedNumeral[T],
                  head: T,
                  post_head: Optional[UnsignedNumeral[T]])

Tree[T] =
    UnsignedNumeral[T]
  | NegativePhrase(marker: T, complement: UnsignedNumeral[T])

LexicalTree   = Tree[Lexeme]
InflectedTree = Tree[WordForm]
```

The unsigned complement keeps a negative marker from appearing inside
another numeral. Each language could still constrain its own trees. Bare
Spanish *mil* and Japanese 千 can occur without a pre-head dependent. Japanese also
has a `CounterPhrase`, as in 二十一歳, whereas 二十歳 is a single lexeme.

The [arithmetic expression](../numerals/expressions.py) would remain separate.
Lexicalisation can change the shape of a tree. For example, English
*eleven* realises the entire expression `(1 × 10) + 1` as one lexeme.

## Where would this help?

A function `map_tree(f, tree)` could apply `f` to every leaf and preserve
the constructors and grammatical roles. Spanish illustrates both the
appeal and the limit of this idea. In *veintiún mil veintiuno*, the
pre-head and post-head dependents start as the same lexeme. A function of the lexeme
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
