"""Exact halving, English constituent structure and the choice of counting units."""

import unittest

from numerals import (
    EN,
    Add,
    Atom,
    CardinalReading,
    Half,
    Mul,
    Neg,
    analyse,
    compose,
    decompositions,
    english,
    evaluate,
    formula,
    prefer_dozens,
    prefer_halves,
    prefer_hundreds,
    prefer_score,
    readings,
    regroup,
    spell,
)
from numerals.english import (
    HalfPhrase,
    Lexeme,
    NumeralPhrase,
    PostposedHalfPhrase,
    Writer,
    denote,
    interpret,
    realise,
)
from numerals.english.lexicon import (
    AND,
    DOZEN,
    HALF,
    HUNDRED,
    ONE,
    SIX,
    THOUSAND,
    TWO,
    ZERO,
    A,
)


class Halving(unittest.TestCase):
    def test_exact_integer_arithmetic(self):
        for n in (0, 2, 12, 10**100 + 2):
            self.assertEqual(evaluate(Half(Atom(n))), n // 2)
            self.assertEqual(evaluate(Half(Neg(Atom(n)))), -(n // 2))
        self.assertEqual(evaluate(Half(Half(Atom(12)))), 3)
        self.assertEqual(evaluate(Half(Add(Atom(1), Atom(3)))), 2)
        self.assertEqual(formula(Half(Add(Atom(1), Atom(3)))), "(1 + 3) ÷ 2")
        self.assertEqual(regroup(Half(Atom(12)), EN), Atom(6))
        for odd in (Atom(1), Add(Atom(1), Atom(2)), Neg(Atom(7))):
            with self.assertRaises(ValueError):
                evaluate(Half(odd))

    def test_syntax_does_not_consult_the_scale_or_generation_rules(self):
        class Groups(english.Scale):
            @classmethod
            def vocabulary(cls):
                return {7: "septet", 10: "decade"}

        decade = HalfPhrase(Lexeme("decade"))
        self.assertEqual(realise(decade), "half a decade")
        with self.assertRaisesRegex(ValueError, "unknown scale head"):
            denote(decade)
        self.assertEqual(denote(decade, scale=Groups), 5)
        self.assertEqual(denote(HalfPhrase(english.SCORE)), 10)
        self.assertNotIn(HalfPhrase(english.SCORE), english.generate(10, context="things"))
        odd = HalfPhrase(Lexeme("septet"))
        self.assertEqual(realise(odd), "half a septet")
        self.assertEqual(interpret(odd, scale=Groups), Half(Atom(7)))
        with self.assertRaises(ValueError):
            denote(odd, scale=Groups)
        self.assertEqual(denote(HalfPhrase(HUNDRED)), 50)
        self.assertNotIn(HalfPhrase(HUNDRED), english.generate(50, context="things"))
        for invalid in (SIX, A, AND, HALF, "dozen"):
            with self.assertRaises(ValueError):
                HalfPhrase(invalid)
        with self.assertRaises(ValueError):
            HalfPhrase(THOUSAND, ZERO)

    def test_half_a_dozen_is_a_counting_alternative(self):
        ordinary, grouped = decompositions(6, "en", context="things")
        self.assertEqual((ordinary, grouped), (Atom(6), Half(Atom(12))))
        self.assertEqual(spell(6, "en", context="things"), "six")
        self.assertEqual(spell(6, "en", preference=prefer_dozens), "six")
        self.assertEqual(spell(6, "en", preference=prefer_halves), "six")
        with self.assertRaises(ValueError):
            spell(grouped, "en", context="number")
        result = analyse(6, "en", context="things", preference=prefer_dozens)
        self.assertEqual(result.lexical_tree, HalfPhrase(DOZEN))
        self.assertEqual(result.lexemes, ("half", "a", "dozen"))
        self.assertEqual(result.tree, grouped)
        self.assertEqual(formula(result.tree), "12 ÷ 2")
        self.assertEqual(english.lexicalise(grouped), result.lexical_tree)
        self.assertEqual(spell(6, "en", ordinal=True), "sixth")
        with self.assertRaises(ValueError):
            realise(result.lexical_tree, ordinal=True)

    def test_two_phrases_for_one_and_a_half_dozen(self):
        ordinary, postposed, mixed = english.generate(18, context="things")
        self.assertEqual(ordinary, Lexeme("eighteen"))
        self.assertEqual(postposed, PostposedHalfPhrase(NumeralPhrase(A, DOZEN)))
        self.assertEqual(mixed, HalfPhrase(DOZEN, ONE))
        self.assertEqual(english.linearise(postposed), (A, DOZEN, AND, A, HALF))
        self.assertEqual(english.linearise(mixed), (ONE, AND, A, HALF, DOZEN))
        tree = Add(Mul(Atom(1), Atom(12)), Half(Atom(12)))
        self.assertEqual(interpret(postposed), tree)
        self.assertEqual(interpret(mixed), tree)
        self.assertEqual(english.lexicalise(tree), postposed)
        self.assertEqual(list(decompositions(18, "en", context="things")), [compose(18, EN), tree])
        self.assertEqual(spell(18, "en", context="things"), "eighteen")
        self.assertEqual(spell(18, "en", preference=prefer_dozens), "eighteen")
        writer = Writer(preference=prefer_dozens, two_part_strategy=Writer.tens_first)
        self.assertEqual(writer.analyse(18, context="things").lexical_tree, postposed)
        self.assertEqual(writer.realise(postposed), "a dozen and a half")
        self.assertEqual(writer.realise(mixed), "one and a half dozen")
        with self.assertRaises(ValueError):
            writer.spell(tree, context="number")
        with self.assertRaises(ValueError):
            PostposedHalfPhrase(NumeralPhrase(ONE, HUNDRED, TWO))

    def test_mixed_dozens_have_one_grouped_reading(self):
        for whole in (2, 3, 6, 12, 21, 100, 10**6):
            n = 12 * whole + 6
            with self.subTest(n=n):
                tree = Add(Mul(compose(whole, EN), Atom(12)), Half(Atom(12)))
                phrases = english.generate(n, context="things")
                *ordinary, mixed, postposed = (p for p in phrases if not prefer_score(interpret(p)))
                self.assertEqual(ordinary, list(english.generate(n)))
                self.assertEqual(realise(ordinary[0]), spell(n, "en", context="things"))
                self.assertEqual(realise(ordinary[0]), spell(n, "en", preference=prefer_dozens))
                self.assertIsInstance(mixed, HalfPhrase)
                self.assertIsInstance(postposed, PostposedHalfPhrase)
                self.assertEqual(interpret(mixed), tree)
                self.assertEqual(interpret(postposed), tree)
                self.assertEqual(english.lexicalise(tree), mixed)
                choices = decompositions(n, "en", context="things")
                self.assertEqual([t for t in choices if not prefer_score(t)],
                                 [*decompositions(n, "en"), tree])

    def test_whole_and_half_share_the_head(self):
        phrase = HalfPhrase(THOUSAND, TWO)
        tree = Add(Mul(Atom(2), Atom(1000)), Half(Atom(1000)))
        self.assertEqual(interpret(phrase), tree)
        self.assertEqual(denote(phrase), 2500)
        self.assertEqual(english.lexicalise(tree), phrase)
        self.assertEqual(english.linearise(phrase), (TWO, AND, A, HALF, THOUSAND))
        self.assertEqual(spell(tree, "en"), "two and a half thousand")
        self.assertEqual(spell(2500, "en", context="things"), "two thousand five hundred")
        self.assertEqual(spell(2500, "en", context="things", preference=prefer_hundreds),
                         "twenty-five hundred")
        self.assertEqual(spell(2500, "en", context="things", preference=prefer_halves),
                         "two and a half thousand")
        self.assertEqual(spell(2501, "en", context="things", preference=prefer_halves),
                         spell(2501, "en"))
        self.assertEqual(spell(compose(2500, EN), "en", context="things", preference=prefer_halves),
                         "two thousand five hundred")

    def test_scale_halves_are_cardinal_alternatives(self):
        for n, text in [(2500, "two and a half thousand"), (500_000, "half a million"),
                        (-2_500_000, "negative two and a half million")]:
            result = analyse(n, "en", preference=prefer_halves)
            self.assertEqual(result.text, text)
            self.assertEqual(spell(n, "en", context="number", preference=prefer_halves), text)
            self.assertEqual(spell(result.tree, "en", context="number"), text)
            self.assertEqual(english.lexicalise(result.tree), result.lexical_tree)
            self.assertIn(CardinalReading(result.tree), readings(n, "en"))
            self.assertEqual(list(english.alternatives(compose(n, EN))), list(decompositions(n, "en")))
        self.assertEqual(spell(2500, "en"), "two thousand five hundred")

    def test_halves_stay_out_of_ordinals_and_positional_readings(self):
        writer = Writer(preference=prefer_halves)
        self.assertEqual(writer.cardinal(2500), "two and a half thousand")
        self.assertEqual(writer.ordinal(2500), "two thousand five hundredth")
        self.assertEqual(writer.ordinal(1500, omit_initial_one=True), "thousand five hundredth")
        self.assertEqual(writer.bunched("2500", step=4), "two thousand five hundred")
        self.assertEqual(writer.digitwise(2500, step=4), "two thousand five hundred")
        mixed = writer.analyse(2500).tree
        self.assertNotIn(CardinalReading(mixed), readings(2500, "en", context="year"))
        with self.assertRaises(ValueError):
            writer.spell(mixed, ordinal=True)
        with self.assertRaises(ValueError):
            writer.spell(CardinalReading(mixed), context="year")

    def test_writer_keeps_word_order_and_scale(self):
        writer = Writer(scale=english.LongScale, preference=prefer_halves,
                        two_part_strategy=Writer.tens_last)
        self.assertEqual(writer.spell(21_500, context="things"), "one and twenty and a half thousand")
        self.assertEqual(writer.spell(5 * 10**11, context="things"), "half a billion")
        self.assertEqual(writer.spell(25 * 10**11, context="things"), "two and a half billion")
        self.assertEqual(writer.spell(2500, context="year"), "five and twenty hundred")
        self.assertEqual(writer.spell(2500), writer.cardinal(2500))
