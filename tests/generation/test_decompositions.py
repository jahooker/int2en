"""The grammar supplies trees. A preference can rank only the trees supplied."""

import unittest

from numerals import (
    EN,
    ES,
    ES_MILLARDO,
    JA,
    Add,
    Atom,
    Half,
    Mul,
    Neg,
    analyse,
    as_hundreds,
    compose,
    decompositions,
    evaluate,
    prefer_fewest_lexemes,
    prefer_hundreds,
    prefer_largest_unit,
    select,
    spell,
)
from numerals.english import LongScale, Scale, Writer, minus


def unexpected_score(tree):
    raise AssertionError(f"unexpected choice for {tree!r}")


class Decompositions(unittest.TestCase):
    def test_english_four_digit_magnitudes_only(self):
        for n in (0, 999, 1000, 1500, 9999, 10_000, 1_001_500):
            for sign in (1, -1):
                ordinary = compose(sign * n, EN)
                expected = [ordinary]
                if 1000 <= n < 10_000:
                    expected.append(as_hundreds(ordinary))
                if n == 1500:
                    mixed = Add(Mul(Atom(1), Atom(1000)), Half(Atom(1000)))
                    expected.append(mixed if sign == 1 else Neg(mixed))
                self.assertEqual(list(decompositions(sign * n, "en")), expected)

    def test_spanish_inventory_changes_only_when_the_unit_is_used(self):
        for n in (10**9, -(10**9 + 21), 10**12 + 2 * 10**9):
            self.assertEqual(list(decompositions(n, "es")),
                             [compose(n, ES), compose(n, ES_MILLARDO)])
        for n in (0, 1500, 10**9 - 1, 10**12, -(10**18 + 21)):
            self.assertEqual(list(decompositions(n, "es")), [compose(n, ES)])

    def test_japanese_reading_choices_share_one_tree(self):
        self.assertEqual(list(decompositions(1500, "ja")), [compose(1500, JA)])
        self.assertEqual(list(decompositions(10, "ja")), [compose(10, JA)])
        self.assertEqual(spell(10, "ja", context="things", preference=prefer_hundreds), "とお")

    def test_every_alternative_is_accepted_without_reranking(self):
        for language, n in [("en", -1501), ("en", 9999), ("es", 10**9),
                            ("es", -(10**12 + 10**9 + 1)), ("ja", 21_021)]:
            choices = decompositions(n, language)
            self.assertIs(iter(choices), choices)
            for tree in choices:
                self.assertEqual(evaluate(tree), n)
                result = analyse(tree, language, preference=unexpected_score)
                self.assertIs(result.tree, tree)

    def test_preference_cannot_license_an_incompatible_tree(self):
        hundreds = as_hundreds(compose(1500, EN))
        for language in ("es", "ja"):
            with self.assertRaisesRegex(ValueError, "regroup"):
                spell(hundreds, language, preference=prefer_hundreds)
        with self.assertRaisesRegex(ValueError, "regroup"):
            spell(Add(Atom(7), Atom(4)), "en", preference=unexpected_score)

    def test_input_validation_and_grammar_limits(self):
        with self.assertRaises(ValueError):
            list(decompositions(1, "unknown"))
        for language, limit in [("en", 10**42), ("es", 10**78), ("ja", 10**16)]:
            for invalid in (False, 1.5, "1", Atom(1)):
                with self.assertRaises(TypeError):
                    list(decompositions(invalid, language))
            for n in (-limit, limit):
                with self.assertRaises(ValueError):
                    list(decompositions(n, language))
            with self.assertRaises(TypeError):
                spell(1, language, preference="hundreds")


class Selection(unittest.TestCase):
    def test_default_is_lazy_and_ties_keep_the_first(self):
        first, second = decompositions(1501, "en")

        def lazy():
            yield first
            self.fail("the default requested another tree")

        self.assertIs(select(lazy()), first)
        self.assertIs(select((second, first), lambda tree: 1), second)
        self.assertIs(select([first], unexpected_score), first)
        for preference in (None, prefer_hundreds):
            with self.assertRaises(ValueError):
                select([], preference)

    def test_preference_ranks_signed_trees_before_realisation(self):
        self.assertEqual(spell(-1501, "en", preference=prefer_hundreds, ordinal=True),
                         "negative fifteen hundred and first")
        self.assertEqual(spell(1521, "en", preference=prefer_hundreds, inverted=True),
                         "fifteen hundred and one and twenty")
        self.assertEqual(spell(1500, "en", preference=prefer_largest_unit),
                         "one thousand five hundred")
        self.assertEqual(spell(10_500, "en", preference=prefer_hundreds),
                         "ten thousand five hundred")

    def test_custom_preference_sees_all_candidates_once(self):
        seen = []

        def score(tree):
            seen.append(tree)
            return len(seen)

        result = analyse(-1500, "en", preference=score)
        self.assertEqual(seen, list(decompositions(-1500, "en")))
        self.assertIs(result.tree, seen[-1])
        self.assertEqual(result.text, "negative one and a half thousand")

    def test_fewest_lexemes_counts_conjunctions_and_compound_parts(self):
        score = prefer_fewest_lexemes("en")
        self.assertEqual([score(t) for t in decompositions(1521, "en")], [-7, -5])
        self.assertEqual(spell(1521, "en", preference=score), "fifteen hundred and twenty-one")
        self.assertEqual(spell(10**9, "es", preference=prefer_fewest_lexemes("es")),
                         "mil millones")

    def test_each_grammar_counts_its_own_lexemes(self):
        for code in ("en", "es", "ja"):
            score = prefer_fewest_lexemes(code)
            for tree in decompositions(-21_021, code):
                self.assertEqual(score(tree), -len(analyse(tree, code).lexemes))

    def test_spanish_explicit_inventory_restricts_choices(self):
        millions, millardo = decompositions(10**9, "es")
        self.assertEqual(spell(10**9, "es"), "mil millones")
        self.assertEqual(spell(10**9, "es", preference=prefer_largest_unit), "un millardo")
        self.assertEqual(spell(10**9, "es", millardo=False, preference=prefer_largest_unit),
                         "mil millones")
        self.assertEqual(spell(10**9, "es", millardo=True, preference=unexpected_score),
                         "un millardo")
        for tree, flag in [(millions, True), (millardo, False)]:
            with self.assertRaises(ValueError):
                spell(tree, "es", millardo=flag)


class WriterPreferences(unittest.TestCase):
    def test_twenty_hundred_is_available_but_not_the_default(self):
        self.assertEqual(spell(2000, "en"), "two thousand")
        self.assertEqual(spell(2000, "en", preference=prefer_hundreds), "twenty hundred")
        writer = Writer(two_part_strategy=Writer.tens_first, preference=prefer_hundreds)
        self.assertEqual(writer.cardinal(2000), "twenty hundred")

    def test_explicit_head_precedes_preference_on_negative_numbers(self):
        writer = Writer(two_part_strategy=Writer.tens_first, negative_strategy=minus,
                        preference=unexpected_score)
        seen = []

        def choose(scale, magnitude):
            seen.append(magnitude)
            return 1000, "grand"

        parts = writer.parts(-1501, vocabulary_item_choice_function=choose)
        self.assertEqual(tuple(parts), ("minus one grand, five hundred and one",))
        self.assertEqual(seen, [1501])
        negative = writer.lexicalise(-2000, vocabulary_item_choice_function=Writer.prefer_hundreds)
        self.assertEqual(negative.complement.head.lemma, "hundred")
        self.assertEqual(negative.complement.coefficient.lemma, "twenty")

    def test_hundreds_must_be_available_for_the_current_magnitude(self):
        class Restricted(Scale):
            @classmethod
            def relevant_vocabulary(cls, x):
                if 1000 <= x < 3000:
                    return {1000: "thousand"}
                return super().relevant_vocabulary(x)

        writer = Writer(scale=Restricted, two_part_strategy=Writer.tens_first,
                        preference=prefer_hundreds)
        self.assertEqual(writer.cardinal(2000), "two thousand")
        self.assertEqual(writer.cardinal(-1500), "negative one thousand and five hundred")
        self.assertEqual(writer.cardinal(3000), "thirty hundred")

    def test_fewest_lexemes_uses_the_writers_scale(self):
        class Blocks(Scale):
            @classmethod
            def vocabulary(cls):
                return {100: "hundred", 500: "block", 1000: "thousand", 2000: "pair"}

        score = prefer_fewest_lexemes("en")
        writer = Writer(scale=Blocks, two_part_strategy=Writer.tens_first, preference=score)
        self.assertEqual(writer.cardinal(1500), "fifteen hundred")
        self.assertEqual(writer.cardinal(-1501), "negative fifteen hundred and one")
        self.assertEqual(writer.cardinal(2000), "one pair")
        self.assertEqual(spell(1500, "en", preference=score), "fifteen hundred")

    def test_preference_persists_and_explicit_head_wins(self):
        writer = Writer(two_part_strategy=Writer.tens_first, preference=prefer_hundreds)
        self.assertEqual(writer.cardinal(1500), "fifteen hundred")
        self.assertEqual(writer.ordinal(-2001), "negative twenty hundred and first")
        self.assertEqual(writer.lexicalise(1521), analyse(1521, "en", preference=prefer_hundreds).lexical_tree)
        parts = writer.parts(1500, vocabulary_item_choice_function=Writer.default_choice_function)
        self.assertEqual(tuple(parts), ("one thousand", "five hundred"))
        self.assertEqual(writer.cardinal(10_000), "ten thousand")

    def test_custom_scale_controls_available_units(self):
        class CustomScale(Scale):
            @classmethod
            def vocabulary(cls):
                return {100: "H", 1000: "K"}

        class ThousandsOnly(Scale):
            @classmethod
            def vocabulary(cls):
                return {1000: "K"}

        for scale, expected in [(CustomScale, "twenty H"), (ThousandsOnly, "two K")]:
            writer = Writer(scale=scale, two_part_strategy=Writer.tens_first,
                            preference=prefer_hundreds)
            self.assertEqual(writer.cardinal(2000), expected)
        writer = Writer(scale=LongScale, two_part_strategy=Writer.tens_first,
                        preference=prefer_fewest_lexemes("en"))
        self.assertEqual(writer.cardinal(10**72), "one duodecillion")
