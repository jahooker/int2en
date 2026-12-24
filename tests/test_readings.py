"""English readings of decimal notation and years."""

import unittest
from itertools import product

from numerals import (
    EN,
    Add,
    AmbiguousNumeralError,
    Atom,
    Concat,
    Expr,
    Neg,
    ParseError,
    ReadingAnalysis,
    analyse,
    compose,
    concat,
    decompositions,
    digits,
    english,
    parse,
    parse_all,
    parse_all_readings,
    parse_reading,
    prefer_hundreds,
    prefer_sequence,
    prefer_year,
    readings,
    select,
    spell,
)
from numerals.english import Writer, minus
from numerals.scales import Scale


class DecimalReadings(unittest.TestCase):
    def test_cardinal_and_digit_zero(self):
        self.assertEqual(spell(0, "en"), "zero")
        self.assertEqual(spell("0", "en"), "oh")
        self.assertEqual(spell("2012", "en"), "two oh one two")
        self.assertEqual(spell(2012, "en", context="digits"), "two oh one two")
        self.assertEqual(analyse("01", "en").reading, Concat((Atom(0), Atom(1))))

    def test_single_zero_is_contextual(self):
        zero = Atom(0)
        self.assertEqual(spell(zero, "en"), "zero")
        for context, word in [("number", "zero"), ("year", "zero"),
                              ("digits", "oh"), ("pairs", "oh")]:
            with self.subTest(context=context):
                self.assertEqual(list(readings(0, "en", context=context)), [zero])
                self.assertEqual(spell(zero, "en", context=context), word)
                self.assertEqual(english.lexicalise(zero, context=context), english.Lexeme(word))
                result, = parse_all_readings(word, "en", context=context)
                self.assertEqual(result.reading, zero)
                self.assertEqual(result.lexemes, (word,))
                self.assertEqual(result.text, word)
                other = "oh" if word == "zero" else "zero"
                self.assertEqual(parse_all_readings(other, "en", context=context), ())

    def test_digit_names_belong_to_the_writer_and_context(self):
        writer = Writer()
        writer.digit_names.update({"0": "nought", "1": "ace"})
        self.assertEqual(writer.spell("0"), "nought")
        self.assertEqual(writer.phonenumberlike("0"), "nought")
        self.assertEqual(writer.bunched("0", step=2), "nought")
        self.assertEqual(writer.digitwise(0), "zero")
        self.assertEqual(writer.spell("01"), "nought ace")
        self.assertEqual(writer.spell("01", context="pairs"), "nought one")
        self.assertEqual(writer.spell("01", context="year"), "nought one")
        self.assertEqual(writer.spell(0, context="year"), "zero")
        self.assertEqual(writer.spell(101, context="year"), "one nought one")
        self.assertEqual(writer.spell(101), "one hundred and one")

    def test_nineteen_oh_one(self):
        result = analyse("1901", "en", context="pairs")
        self.assertIsInstance(result, ReadingAnalysis)
        self.assertEqual(result.reading, Concat((
            compose(19, EN),
            Concat((Atom(0), Atom(1))),
        )))
        self.assertEqual(result.lexical_tree, english.SequencePhrase((
            english.Lexeme("nineteen"),
            english.SequencePhrase((english.Lexeme("oh"), english.Lexeme("one"))),
        )))
        self.assertEqual(result.lexemes, ("nineteen", "oh", "one"))
        self.assertEqual(result.text, "nineteen oh one")
        self.assertEqual(result.digits, "1901")
        self.assertIn("(0 ⧺ 1)", result.explain())

    def test_group_boundaries(self):
        self.assertEqual(spell("004405", "en", context="pairs"), "oh oh forty-four oh five")
        self.assertEqual(spell("201", "en", context="pairs"), "twenty one")
        self.assertEqual(spell("21", "en", context="pairs"), "twenty-one")
        reading = Concat((compose(101, EN), Atom(2)))
        self.assertEqual(spell(reading, "en"), "one hundred and one two")

    def test_every_reading_preserves_the_input(self):
        for length in range(1, 5):
            for chars in product("012", repeat=length):
                text = "".join(chars)
                for context in ("digits", "pairs", "year"):
                    choices = list(readings(text, "en", context=context))
                    self.assertTrue(choices)
                    for choice in choices:
                        self.assertEqual(digits(choice), text)
                        result = analyse(choice, "en", context=context)
                        self.assertEqual(result.reading, choice)
                        self.assertIn(result, parse_all_readings(result.text, "en"))
                        self.assertEqual(parse_reading(result.text, "en", context=context), choice)

    def test_invalid_sources(self):
        for source in ("", " 1", "-1", "+1", "１２", "1.0", "1_2"):
            for context in ("digits", "pairs", "year"):
                with self.subTest(source=source, context=context), self.assertRaises(ValueError):
                    spell(source, "en", context=context)
        for source in (True, 1.5, None):
            with self.assertRaises(TypeError):
                spell(source, "en", context="digits")
        for source, context in [(-1, "pairs"), (10000, "year"), (1, "unknown")]:
            with self.assertRaises(ValueError):
                spell(source, "en", context=context)
        with self.assertRaises(TypeError):
            spell("001", "en", context="number")
        for option in ({"ordinal": True}, {"inverted": True}, {"preference": prefer_hundreds}):
            with self.assertRaises(ValueError):
                spell(2012, "en", context="year", **option)

    def test_concat_preserves_nesting_and_collapses_single_groups(self):
        pair = Concat((Atom(0), Atom(1)))
        self.assertIs(concat(pair), pair)
        self.assertEqual(concat(Atom(0), pair), Concat((Atom(0), pair)))
        self.assertNotEqual(concat(Atom(0), pair), concat(Atom(0), Atom(0), Atom(1)))
        for context in ("digits", "pairs", "year"):
            self.assertEqual(list(readings("01", "en", context=context)), [pair])
        self.assertEqual(list(readings("21", "en", context="pairs")), [compose(21, EN)])

    def test_invalid_readings(self):
        for parts in ((), (Atom(1),), (concat(Atom(0), Atom(1)),)):
            with self.assertRaises(ValueError):
                Concat(parts)
        with self.assertRaises(ValueError):
            concat()
        with self.assertRaises(TypeError):
            concat("1")
        with self.assertRaises(TypeError):
            Concat([Atom(1), Atom(2)])
        with self.assertRaises(TypeError):
            Concat((Atom(1), 2))
        for signed in (Neg(Atom(1)), Neg(Atom(0)), Add(Atom(2), Neg(Atom(1)))):
            with self.assertRaises(ValueError):
                Concat((Atom(1), signed))
        with self.assertRaises(ValueError):
            spell(Concat((Add(Atom(7), Atom(4)), Atom(1))), "en")
        with self.assertRaises(ValueError):
            spell(Atom(0), "en", context="unknown")

    def test_arithmetic_parser_is_unchanged(self):
        self.assertFalse(list(parse_all("nineteen oh one", "en")))
        self.assertFalse(list(parse_all("twenty twelve", "en")))
        self.assertFalse(parse_all("twenty one", "en"))
        self.assertEqual(parse("twenty-one", "en"), compose(21, EN))


class ReadingParser(unittest.TestCase):
    def test_shared_year_and_pair_trees_appear_once(self):
        for words, source in [("  NINETEEN  oh\nOne ", "1901"), ("twenty twelve", "2012")]:
            expected = analyse(source, "en", context="pairs")
            self.assertEqual(parse_all_readings(words, "en"), (expected,))
            self.assertEqual(parse_reading(words, "en"), expected.reading)
            for context in ("year", "pairs"):
                self.assertEqual(parse_reading(words, "en", context=context), expected.reading)

    def test_hyphens_and_padding(self):
        for words, source in [("twenty one", "201"), ("twenty-one", "21"),
                              ("oh oh forty-four oh five", "004405"), ("oh oh oh", "000")]:
            reading = parse_reading(words, "en", context="pairs")
            self.assertEqual(digits(reading), source)
            self.assertEqual(spell(reading, "en"), words)
        self.assertEqual(parse_reading("zero", "en"), Atom(0))
        self.assertEqual(parse_reading("oh", "en"), Atom(0))

    def test_same_digits_different_boundaries(self):
        # 0 | 0 | 1, 00 | 1 and 0 | 01 all sound alike.
        words = "oh oh one"
        choices = parse_all_readings(words, "en")
        self.assertEqual(len(choices), 3)
        self.assertEqual({a.digits for a in choices}, {"001"})
        with self.assertRaises(AmbiguousNumeralError) as caught:
            parse_reading(words, "en")
        self.assertEqual(caught.exception.analyses, choices)
        for context in ("digits", "pairs", "year"):
            expected = analyse("001", "en", context=context)
            self.assertIn(expected, choices)
            self.assertEqual(parse_reading(words, "en", context=context), expected.reading)

    def test_only_distinct_structures_count_as_ambiguity(self):
        for words, tree in [("one", Atom(1)), ("twenty-one", compose(21, EN)),
                            ("oh one", concat(Atom(0), Atom(1))),
                            ("negative one", Neg(Atom(1)))]:
            self.assertEqual(parse_reading(words, "en"), tree)
            self.assertEqual(len(parse_all_readings(words, "en")), 1)
        one, zero = Atom(1), Atom(0)
        self.assertEqual({a.reading for a in parse_all_readings("one oh one", "en")},
                         {concat(one, zero, one), concat(one, concat(zero, one))})

    def test_every_year_construction_including_non_default_choices(self):
        for source in ("0", "0012", "101", "1900", "1901", "2000", "2012", "9999"):
            for reading in readings(source, "en", context="year"):
                words = spell(reading, "en")
                self.assertEqual(parse_reading(words, "en", context="year"), reading)

    def test_reject_unlicensed_phrases_and_alignments(self):
        for context, phrases in [
            (None, ["", "  ", "2012", "oh-zero", "twenty--one", "one and twenty",
                    "twenty-first", "negative oh one", "nineteen zero one", "oh cats"]),
            ("number", ["twenty twelve", "oh"]),
            ("digits", ["zero", "twelve", "oh twenty-one"]),
            ("pairs", ["zero", "one two", "one oh one", "one hundred", "one twelve"]),
            ("year", ["oh", "twenty one", "negative one", "ten thousand",
                      "oh oh oh oh oh", "twenty twelve three"]),
        ]:
            for words in phrases:
                with self.subTest(words=words, context=context):
                    self.assertEqual(parse_all_readings(words, "en", context=context), ())
                    with self.assertRaises(ParseError):
                        parse_reading(words, "en", context=context)

    def test_invalid_arguments(self):
        with self.assertRaises(TypeError):
            parse_reading(1, "en")
        with self.assertRaises(TypeError):
            parse_all_readings("", "en", context=False)
        with self.assertRaises(ValueError):
            parse_all_readings("", "en", context="age")
        for language in ("es", "ja", "fr"):
            with self.assertRaises(ValueError):
                parse_reading("one", language)


class Years(unittest.TestCase):
    def test_same_year_different_readings(self):
        ordinary, hundreds, pairs = readings(2012, "en", context="year")
        self.assertEqual([ordinary, hundreds], list(decompositions(2012, "en")))
        self.assertEqual(pairs, Concat((compose(20, EN), compose(12, EN))))
        self.assertEqual([spell(r, "en") for r in (ordinary, hundreds, pairs)],
                         ["two thousand and twelve", "twenty hundred and twelve", "twenty twelve"])
        self.assertEqual(spell(2012, "en"), "two thousand and twelve")
        self.assertEqual(spell(2012, "en", context="year"), "twenty twelve")
        self.assertEqual(list(readings(2012, "en")), [ordinary, hundreds])

    def test_defaults_and_alignment(self):
        for year, expected in [(0, "zero"), (12, "twelve"), (101, "one oh one"),
                               (1900, "nineteen hundred"), (1901, "nineteen oh one"),
                               (2000, "two thousand"), ("0012", "oh oh twelve")]:
            self.assertEqual(spell(year, "en", context="year"), expected)
            choice = select(readings(year, "en", context="year"), prefer_year)
            self.assertEqual(spell(choice, "en"), expected)

    def test_speaker_ranks_only_available_readings(self):
        def favour_hundreds(reading):
            return isinstance(reading, Expr) and prefer_hundreds(reading)

        self.assertEqual(spell(2012, "en", context="year", reading_preference=favour_hundreds),
                         "twenty hundred and twelve")
        self.assertEqual(spell(2012, "en", context="year", reading_preference=lambda r: 0),
                         "two thousand and twelve")
        self.assertEqual(spell(2000, "en", context="year", reading_preference=prefer_sequence),
                         "twenty oh oh")
        explicit = next(readings(2012, "en", context="year"))
        for source in (explicit, 12):
            spell(source, "en", context="year", reading_preference=self.fail)

    def test_writer_strategies(self):
        writer = Writer(two_part_strategy=Writer.tens_last, reading_preference=prefer_sequence,
                        negative_strategy=minus, preference=prefer_hundreds)
        writer.digit_names = writer.digit_names | {"0": "nought"}
        self.assertEqual(writer.yearlike(2000), "twenty nought nought")
        self.assertEqual(writer.phonenumberlike("001"), "nought nought one")
        self.assertEqual(writer.digitwise(101), "one zero one")
        self.assertEqual(writer.bunched("-0021", step=2), "minus nought nought one and twenty")
        self.assertEqual(writer.bunched("15002000", step=4), "fifteen hundred twenty hundred")

    def test_writer_scale_limits_year_readings_and_is_local_to_each_group(self):
        class Custom(Scale):
            @classmethod
            def relevant_vocabulary(cls, n):
                if n >= 1000:
                    return {1000: "K"}
                return {100: "H" if n < 500 else "hundred"}

        writer = Writer(two_part_strategy=Writer.tens_first, scale=Custom)
        self.assertEqual(writer.yearlike(1900), "one K and nine hundred")
        self.assertEqual(writer.bunched("100500", step=3), "one H five hundred")

    def test_year_can_be_grouped_without_a_hundred_unit(self):
        class ThousandsOnly(Scale):
            @classmethod
            def vocabulary(cls):
                return {1000: "K"}

        writer = Writer(two_part_strategy=Writer.tens_first, scale=ThousandsOnly,
                        reading_preference=self.fail)
        self.assertEqual(writer.yearlike(1901), "nineteen oh one")
        with self.assertRaises(ValueError):
            writer.cardinal(1901)
