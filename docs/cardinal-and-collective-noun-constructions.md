# Cardinal and collective-noun constructions

**Status — open question.** How should the grammar represent the difference
between *ten hundred* and *ten hundreds*?

## What is being counted?

Consider these two exchanges in English.

| Question | Answer | What the answer counts |
| --- | --- | --- |
| How many men? | Ten hundred men. | 1,000 men |
| How many hundreds are there in a thousand? | Ten hundreds. | 10 groups of 100 |

In *ten hundred men*, the whole cardinal *ten hundred* quantifies *men*.
A writer might prefer *one thousand men*. Either way, the question asks
for a count of men.

In *ten hundreds*, *ten* quantifies the noun *hundreds*. The answer to
“How many hundreds?” can be shortened to *ten*. The plural matters here.
Only the cardinal can directly quantify *men*. The result of substituting
the collective phrase, *ten hundreds men*, is ungrammatical.

## What the arithmetic leaves open

The [English grammar](../numerals/english/generation.py) already offers two
decompositions of 1,000. The default gives *one thousand*. Choosing
`prefer_hundreds` gives *ten hundred* from `(1 × 10) × 100`.

Multiplication also tells us that ten groups of a hundred contain 1,000
items. Evaluating that product loses the distinction between the number
of groups and their combined size. A preference over arithmetic trees
cannot recover which quantity the question asked for.

One possible analysis keeps the cardinal *ten* as the quantifier in a
noun phrase headed by *hundred*. The head supplies the group size and
takes plural marking. On this account the utterance context determines
what is being counted. The writer can still rank alternative cardinal
readings within that context.

## When would you say a dozen?

Imagine two questions about the same order.

| Question | Answer |
| --- | --- |
| How many eggs did you order? | A dozen. |
| Which box are they in? | Box twelve. |

In the first answer, *twelve* would work too. *A dozen* presents the eggs
as a group of a familiar size. The second answer identifies a box. Saying
*a dozen boxes* would turn the label into a count.

Even with the same noun, the point of the count can change. *There were
twelve people on the jury* reports its membership. *There were a dozen
people at the bus stop* might be a quick estimate. Nobody need have
arranged the people into groups. Both the exact and approximate uses are
recorded in [Collins](https://www.collinsdictionary.com/dictionary/english/dozen).

The choice can be pragmatic even when everyone agrees on the exact
count. A customer ordering eggs might say *a dozen*. Checking the same
carton for breakages, the customer might report that *all twelve* are
intact. The [counting context](english.md#count-things) makes both
readings available. A speaker can favour the grouping with `prefer_dozens`.

In *two dozen eggs*, *dozen* stays singular in form. The expression
`2 × 12` records the grouping. The pre-head dependent retains its ordinary
reading even in *twelve dozen*. The grammar models exact counts and leaves
expressions such as *dozens of eggs* outside its scope.

## A Spanish comparison

In *doscientos hombres* (“two hundred men”), *doscientos* is a single
cardinal. Could *dos cientos* (“two hundreds”) answer the question
*¿Cuántos cientos hay en doscientos?* (“How many hundreds are there in
two hundred?”)? On that reading, *dos* would quantify the plural noun
*cientos*. The [Nueva gramática de la lengua española, §21.3h](https://temporalweb.asale.org/gram%C3%A1tica/sintaxis/sustantivos-numerales-colectivos-o-de-grupo)
distinguishes the noun *ciento*, meaning a group of a hundred, from the
quantifier *cien(to)*. Whether speakers accept *dos cientos* in this
context remains an open question.

Fernando Llanos discusses agreement within *doscientos* in
[“Asimetrías en la formación de numerales en español”](https://www.dialogodelalengua.com/articulo/pdf/4_llanos_dl.pdf#page=6)
(*Diálogo de la Lengua* 1, 2009, pp. 70–88, note 11 and table 3).
He analyses the plural marking on *-cientos* as agreement with *dos*
inside the cardinal. His table accepts *doscientos* but marks
*diezcientos* as ungrammatical. That restriction on forming compound
cardinals leaves open whether *dos* or *diez* can quantify *cientos*
as a separate noun.

## When to revisit

- Start with *one hundred* and *two hundreds* as answers to the question
  “How many hundreds?” Can the analysis preserve the group count and the group
  size separately, even when the singular has the same form as a cardinal?
- For parsing, should *ten hundreds* yield a count of 10 with a unit of
  100, with 1,000 available by evaluation? What information would be
  needed to write the same phrase back?
- Ask Spanish speakers the same question about groups of a hundred
  in 200 and 1,000. Do they accept *dos cientos* and *diez cientos*
  as full answers? Compare their judgements with those for *doscientos
  hombres* and *diezcientos hombres*.

The questions about plural *hundreds* and *cientos* remain open.
