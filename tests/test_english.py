import unittest
from functools import partial

from int2en import (
    LongScale,
    Scale,
    ShortScale,
    Writer,
    asyndeton,
    minus,
    nwise_from_back,
    polysyndeton,
    syndeton,
)
from numerals import EN, analyse, as_hundreds, compose, english, spell


class ScaleVocabulary(unittest.TestCase):
    def test_short_and_long_scales(self):
        self.assertEqual([ShortScale.illion(n) for n in (1, 2)], [6, 9])
        self.assertEqual([LongScale.illion(n) for n in (1, 2)], [6, 12])
        short = ShortScale.vocabulary()
        self.assertEqual([short[10**power] for power in (6, 9, 12)],
                         ["million", "billion", "trillion"])
        self.assertEqual(LongScale.vocabulary()[10**9], "milliard")


class SharedEnglishGrammar(unittest.TestCase):
    def setUp(self):
        self.writer = Writer(two_part_strategy=Writer.tens_first)

    def test_same_tree_different_joining_conventions(self):
        for n in (0, 11, 20, 21, 101, 1521, -21_021, 123_456_789):
            self.assertEqual(self.writer.lexicalise(n), analyse(n, "en").lexical_tree)
        self.assertEqual(tuple(self.writer.parts(1521)),
                         ("one thousand", "five hundred", "twenty-one"))
        self.assertEqual(self.writer.cardinal(1521), "one thousand, five hundred and twenty-one")
        self.assertEqual(spell(1521, "en"), "one thousand five hundred and twenty-one")
        self.assertEqual(self.writer.cardinal(1500), "one thousand and five hundred")
        self.assertEqual(spell(1500, "en"), "one thousand five hundred")

    def test_ordinal_scope_and_spelling(self):
        self.assertEqual(self.writer.ordinal(0), "zeroeth")
        self.assertEqual(spell(0, "en", ordinal=True), "zeroth")
        for n, expected in [(12, "twelfth"), (21, "twenty-first"), (80, "eightieth"),
                            (-102, "negative one hundred and second"), (1000, "one thousandth")]:
            self.assertEqual(self.writer.ordinal(n), expected)
            self.assertEqual(spell(n, "en", ordinal=True), expected)
        inverted = Writer(two_part_strategy=Writer.tens_last)
        self.assertEqual(inverted.lexicalise(121), self.writer.lexicalise(121))
        self.assertEqual(inverted.cardinal(121), "one hundred, one and twenty")
        self.assertEqual(inverted.ordinal(121), "one hundred, one and twentieth")

    def test_scale_is_local_to_the_writer(self):
        long = Writer(scale=LongScale, two_part_strategy=Writer.tens_first)
        self.assertEqual(long.cardinal(10**9), "one milliard")
        self.assertEqual(long.ordinal(10**12), "one billionth")
        self.assertEqual(long.lexicalise(10**12), self.writer.lexicalise(10**9))
        self.assertEqual(long.cardinal(10**72), "one duodecillion")
        self.assertEqual(spell(10**12, "en"), "one trillion")

    def test_custom_scale_and_initial_unit(self):
        class CustomScale(Scale):
            @classmethod
            def vocabulary(cls):
                return {100: "hundred", 1000: "grand"}

            @classmethod
            def relevant_vocabulary(cls, x):
                if 1000 <= x < 2000:
                    return {100: "hundred"}
                return super().relevant_vocabulary(x)

        writer = Writer(scale=CustomScale, two_part_strategy=Writer.tens_first)
        self.assertEqual(writer.cardinal(2001), "two grand and one")
        self.assertEqual(writer.cardinal(1501), "fifteen hundred and one")
        tree = self.writer.lexicalise(1521, vocabulary_item_choice_function=Writer.prefer_hundreds)
        self.assertEqual(tree, english.lexicalise(as_hundreds(compose(1521, EN))))
        parts = self.writer.parts(1521, vocabulary_item_choice_function=Writer.prefer_hundreds)
        self.assertEqual(tuple(parts), ("fifteen hundred", "twenty-one"))
        parts = writer.parts(1201, vocabulary_item_choice_function=lambda s, n: (100, "C"))
        self.assertEqual(tuple(parts), ("twelve C", "one"))

    def test_omit_only_the_initial_one(self):
        self.assertEqual(self.writer.cardinal(1101, omit_initial_one=True),
                         "thousand, one hundred and one")
        self.assertEqual(self.writer.ordinal(100, omit_initial_one=True), "hundredth")
        self.assertEqual(self.writer.cardinal(101_000, omit_initial_one=True),
                         "one hundred and one thousand")

    def test_join_strategies_receive_grouped_parts(self):
        for join, expected in [
            (asyndeton, "one thousand five hundred one"),
            (partial(asyndeton, comma=True), "one thousand, five hundred, one"),
            (partial(syndeton, oxford=True), "one thousand, five hundred, and one"),
            (polysyndeton, "one thousand and five hundred and one"),
        ]:
            writer = Writer(two_part_strategy=Writer.tens_first, join_strategy=join)
            self.assertEqual(writer.cardinal(1501), expected)

    def test_custom_strategies_apply_inside_coefficients(self):
        writer = Writer(two_part_strategy=partial(Writer.tens_first, linker=" "),
                        join_strategy=asyndeton, negative_strategy=minus)
        self.assertEqual(writer.ordinal(-121_021), "minus one hundred twenty one thousand twenty first")
        self.assertEqual(writer.yearlike(1921), "nineteen twenty one")
        self.assertEqual(writer.phonenumberlike("012"), "oh one two")

    def test_tens_strategy_receives_optional_units(self):
        def tens(tens_part, ones_part):
            yield f"{tens_part}({ones_part or 'exact'})"

        writer = Writer(two_part_strategy=tens)
        self.assertEqual(writer.cardinal(20_021), "twenty(exact) thousand and twenty(one)")
        self.assertEqual(writer.cardinal(12), "twelve")


class EnglishNumbers(unittest.TestCase):
    def setUp(self):
        self.writer = Writer(two_part_strategy=Writer.tens_first)

    def test_bunches_preserve_leading_zeros(self):
        for digits, step, expected in [
            (1901, 2, 'nineteen oh one'),
            (191, 2, 'nineteen one'),
            (1000, 2, 'ten oh oh'),
            ('004405', 2, 'oh oh forty-four oh five'),
            ('004405', 1, 'oh oh four four oh five'),
            (0, 1, 'oh'),
        ]:
            with self.subTest(digits=digits, step=step):
                self.assertEqual(self.writer.bunched(digits, step=step), expected)

    def test_slice_spacing(self):
        for digits, expected in [('', ''), ('0', 'oh'), ('00', 'oh oh'),
                                 ('0044', 'oh oh forty-four')]:
            self.assertEqual(self.writer.writeslice(digits), expected)

    def test_group_alignment(self):
        self.assertEqual(self.writer.bunched(12345, start=1, step=2),
                         'one twenty-three forty-five')
        self.assertEqual(self.writer.bunched(12005, start=2, step=3),
                         'twelve oh oh five')
        self.assertEqual(list(nwise_from_back('12005', step=3)), ['12', '005'])

    def test_negative_sign_applies_once(self):
        self.assertEqual(self.writer.bunched(-123), 'negative one two three')
        self.assertEqual(self.writer.bunched(-1901, step=2), 'negative nineteen oh one')
        writer = Writer(two_part_strategy=Writer.tens_first, negative_strategy=minus)
        self.assertEqual(writer.bunched('-0012', step=2), 'minus oh oh twelve')
        self.assertEqual(writer.cardinal(-15), 'minus fifteen')

    def test_invalid_groups(self):
        for options in ({'step': 0}, {'step': -1}, {'start': -1}):
            with self.subTest(options=options), self.assertRaises(ValueError):
                self.writer.bunched(123, **options)
        for step in (0, -1):
            with self.assertRaises(ValueError):
                list(nwise_from_back('123', step=step))
        for digits in ('', '-', '12a', '1_2'):
            with self.subTest(digits=digits), self.assertRaises(ValueError):
                self.writer.bunched(digits, step=3)

    def test_digitwise_compatibility(self):
        self.assertEqual(self.writer.digitwise(101), 'one zero one')
        self.assertEqual(self.writer.digitwise(1234, 2), 'twelve thirty-four')

    def test_years(self):
        for year, expected in [
            (0, 'zero'), (99, 'ninety-nine'), (101, 'one oh one'),
            (1900, 'nineteen hundred'), (1901, 'nineteen oh one'),
            (2000, 'two thousand'), (2026, 'twenty twenty-six'),
        ]:
            self.assertEqual(self.writer.yearlike(year), expected, year)

    def test_ordinal_indicators(self):
        cases = {
            'st': [1, 21, 101, 1001],
            'nd': [2, 22, 102, 1002],
            'rd': [3, 23, 103, 1003],
            'th': [0, 4, 10, 11, 12, 13, 14, 111, 112, 113, 1011, 1012, 1013],
        }
        for suffix, numbers in cases.items():
            for n in numbers:
                self.assertEqual(self.writer.ordinal_indicator(n), suffix, n)
                self.assertEqual(self.writer.ordinal_indicator(-n), suffix, -n)
