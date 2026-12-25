"""English readings of decimal notation and years."""

import unittest
from itertools import product

from numerals import (
    EN,
    Add,
    Atom,
    CardinalReading,
    DigitReading,
    Mul,
    Neg,
    ReadingAnalysis,
    SequenceReading,
    analyse,
    compose,
    decompositions,
    digits,
    english,
    prefer_dozens,
    prefer_gross,
    prefer_hundreds,
    prefer_myriad,
    prefer_score,
    prefer_sequence,
    prefer_year,
    readings,
    select,
    spell,
)
from numerals.english import Scale, Writer, minus


class DecimalReadings(unittest.TestCase):
    def test_cardinal_and_digit_zero(self):
        self.assertEqual(spell(0, "en"), "zero")
        self.assertEqual(spell("0", "en"), "oh")
        self.assertEqual(spell("2012", "en"), "two oh one two")
        self.assertEqual(spell(2012, "en", context="digits"), "two oh one two")
        self.assertEqual(analyse("01", "en").reading,
                         SequenceReading((DigitReading("0"), DigitReading("1"))))
        self.assertEqual(spell(CardinalReading(Atom(0)), "en"), "zero")
        self.assertEqual(spell(DigitReading("0"), "en"), "oh")

    def test_nineteen_oh_one(self):
        result = analyse("1901", "en", context="pairs")
        self.assertIsInstance(result, ReadingAnalysis)
        self.assertEqual(result.reading, SequenceReading((
            CardinalReading(compose(19, EN)),
            SequenceReading((DigitReading("0"), CardinalReading(Atom(1)))),
        )))
        self.assertEqual(result.lexical_tree, english.SequencePhrase((
            english.Lexeme("nineteen"),
            english.SequencePhrase((english.Lexeme("oh"), english.Lexeme("one"))),
        )))
        self.assertEqual(result.lexemes, ("nineteen", "oh", "one"))
        self.assertEqual(result.text, "nineteen oh one")
        self.assertEqual(result.digits, "1901")
        self.assertIn("('0' ⧺ 1)", result.explain())

    def test_group_boundaries(self):
        self.assertEqual(spell("004405", "en", context="pairs"), "oh oh forty-four oh five")
        self.assertEqual(spell("201", "en", context="pairs"), "twenty one")
        self.assertEqual(spell("21", "en", context="pairs"), "twenty-one")
        reading = SequenceReading((CardinalReading(compose(101, EN)), DigitReading("2")))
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
                        self.assertEqual(analyse(choice, "en").reading, choice)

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

    def test_unavailable_structured_readings(self):
        for code in ("es", "ja"):
            with self.subTest(language=code), self.assertRaises(ValueError):
                readings("0012", code, context="digits")

    def test_invalid_readings(self):
        for digit in ("", "10", "a", "０"):
            with self.assertRaises(ValueError):
                DigitReading(digit)
        with self.assertRaises(TypeError):
            CardinalReading(1)
        with self.assertRaises(TypeError):
            DigitReading(1)
        with self.assertRaises(TypeError):
            SequenceReading((Atom(1),))
        with self.assertRaises(ValueError):
            SequenceReading(())
        with self.assertRaises(ValueError):
            SequenceReading((CardinalReading(Neg(Atom(1))),))
        with self.assertRaises(ValueError):
            spell(SequenceReading((CardinalReading(Add(Atom(7), Atom(4))),)), "en")


class CountingGroups(unittest.TestCase):
    def test_whole_scores_and_myriads(self):
        for unit, preference, examples in [
            (20, prefer_score, [(1, "a score"), (3, "three score"), (21, "twenty-one score")]),
            (10_000, prefer_myriad, [(1, "a myriad"), (2, "two myriads"), (21, "twenty-one myriads")]),
        ]:
            writer = Writer(preference=preference)
            for count, words in examples:
                n = count * unit
                with self.subTest(n=n):
                    result = writer.analyse(n, context="things")
                    self.assertEqual(result.text, words)
                    self.assertEqual(result.tree, Mul(compose(count, EN), Atom(unit)))
                    self.assertEqual(english.lexicalise(result.tree), result.lexical_tree)
                    self.assertEqual(spell(CardinalReading(result.tree), "en"), words)
                    self.assertEqual(writer.spell(n), spell(n, "en"))
                    self.assertEqual(spell(n, "en", context="things"), spell(n, "en"))
                    with self.assertRaises(ValueError):
                        spell(result.tree, "en", context="number")
            for n in (0, unit // 2, unit - 1):
                self.assertEqual(writer.spell(n, context="things"), spell(n, "en"))
                self.assertFalse(any(map(preference, decompositions(n, "en", context="things"))))
        self.assertEqual(spell(10_001, "en", context="things", preference=prefer_myriad), "ten thousand and one")

    def test_scores_with_a_remainder(self):
        writer = Writer(preference=prefer_score)
        for n, words in [(21, "a score and one"), (39, "a score and nineteen"),
                         (42, "two score and two"), (87, "four score and seven"),
                         (99, "four score and nineteen"), (100, "five score"),
                         (431, "twenty-one score and eleven")]:
            with self.subTest(n=n):
                result = writer.analyse(n, context="things")
                self.assertEqual(result.text, words)
                self.assertEqual(result.value, n)
                self.assertEqual(english.lexicalise(result.tree), result.lexical_tree)
                self.assertEqual(spell(CardinalReading(result.tree), "en"), words)
                self.assertEqual(writer.spell(n), spell(n, "en"))
                self.assertEqual(spell(n, "en", context="things"), spell(n, "en"))
                with self.assertRaises(ValueError):
                    spell(result.tree, "en", context="number")
        self.assertEqual(writer.analyse(87, context="things").tree,
                         Add(Mul(Atom(4), Atom(20)), Atom(7)))

    def test_fusing_score_changes_only_the_spelling(self):
        writer = Writer(preference=prefer_score, fuse_score=True)
        for n, text in [(20, "a score"), (21, "a score and one"), (80, "fourscore"),
                        (87, "fourscore and seven"), (240, "twelvescore"), (431, "twenty-onescore and eleven"),
                        (2000, "one hundredscore")]:
            with self.subTest(n=n):
                spaced = analyse(n, "en", context="things", preference=prefer_score)
                joined = writer.analyse(n, context="things")
                self.assertEqual(joined.text, text)
                self.assertEqual(joined.lexemes, spaced.lexemes)
                self.assertEqual(joined.tree, spaced.tree)
                self.assertEqual(joined.lexical_tree, spaced.lexical_tree)
                self.assertEqual(spell(spaced.tree, "en", fuse_score=True), text)
                self.assertEqual(english.realise(joined.lexical_tree), spaced.text)
                self.assertEqual(english.realise(joined.lexical_tree, fuse_score=True), text)
        self.assertEqual(spell(87, "en", context="things", fuse_score=True), "eighty-seven")
        self.assertEqual(writer.spell(87), "eighty-seven")
        custom = Writer(preference=prefer_score, fuse_score=True, two_part_strategy=Writer.tens_last)
        self.assertEqual(custom.spell(431, context="things"), "one and twentyscore and eleven")
        with self.assertRaises(TypeError):
            Writer(fuse_score="yes")

    def test_overlapping_counting_units(self):
        self.assertEqual(spell(60, "en", context="things", preference=prefer_dozens), "five dozen")
        self.assertEqual(spell(60, "en", context="things", preference=prefer_score), "three score")
        self.assertEqual(spell(10_000, "en", context="things", preference=prefer_score), "five hundred score")
        self.assertEqual(spell(10_000, "en", context="things", preference=prefer_myriad), "a myriad")

    def test_a_gross_and_twelve_dozen_are_distinct_readings(self):
        ordinary, dozens, scores, gross = decompositions(144, "en", context="things")
        self.assertEqual(ordinary, compose(144, EN))
        self.assertEqual(dozens, Mul(compose(12, EN), Atom(12)))
        self.assertEqual(scores, Add(Mul(Atom(7), Atom(20)), Atom(4)))
        self.assertEqual(gross, Mul(Atom(1), Atom(144)))
        self.assertEqual(spell(144, "en", context="things"), "one hundred and forty-four")
        self.assertEqual(spell(144, "en", context="things", preference=prefer_dozens), "twelve dozen")
        self.assertEqual(spell(144, "en", context="things", preference=prefer_gross), "a gross")
        self.assertEqual(spell(dozens, "en", preference=prefer_gross), "twelve dozen")
        self.assertEqual(spell(CardinalReading(gross), "en"), "a gross")
        with self.assertRaises(ValueError):
            spell(gross, "en", context="number")

    def test_gross_groups_only_the_entire_count_in_whole_units(self):
        writer = Writer(preference=prefer_gross)
        for count, words in [(1, "a gross"), (2, "two gross"), (12, "twelve gross"),
                             (21, "twenty-one gross"), (144, "one hundred and forty-four gross")]:
            n = count * 144
            with self.subTest(n=n):
                result = writer.analyse(n, context="things")
                self.assertEqual(result.text, words)
                self.assertEqual(result.tree, Mul(compose(count, EN), Atom(144)))
                self.assertEqual(english.lexicalise(result.tree), result.lexical_tree)
                self.assertEqual(spell(result.tree, "en"), words)
                self.assertEqual(writer.spell(n), spell(n, "en"))
        for n in (0, 12, 72, 143, 145, 216, 1144):
            self.assertEqual(writer.spell(n, context="things"), spell(n, "en"))
            self.assertFalse(any(map(prefer_gross, decompositions(n, "en", context="things"))))

    def test_speakers_can_rank_the_same_count_differently(self):
        ordinary, grouped = decompositions(12, "en", context="things")
        self.assertEqual(ordinary, compose(12, EN))
        self.assertEqual(list(readings(12, "en", context="things")),
                         [CardinalReading(ordinary), CardinalReading(grouped)])
        self.assertEqual(spell(12, "en", context="things"), "twelve")
        self.assertEqual(spell(12, "en", context="things", preference=lambda tree: 0), "twelve")
        self.assertEqual(spell(12, "en", context="things", preference=prefer_dozens), "a dozen")
        self.assertEqual(spell(12, "en", preference=prefer_dozens), "twelve")
        self.assertEqual(spell(ordinary, "en", context="things", preference=prefer_dozens), "twelve")
        self.assertEqual(spell(grouped, "en", context="things", preference=self.fail), "a dozen")
        with self.assertRaises(ValueError):
            spell(grouped, "en", context="number")

    def test_grouping_is_local_to_the_count(self):
        writer = Writer(preference=prefer_dozens)
        for total, words in [(6, "half a dozen"), (12, "a dozen"), (18, "a dozen and a half"),
                             (24, "two dozen"), (30, "two and a half dozen"),
                             (42, "three and a half dozen"), (144, "twelve dozen"),
                             (150, "twelve and a half dozen"), (252, "twenty-one dozen"),
                             (258, "twenty-one and a half dozen"), (1200, "one hundred dozen")]:
            result = writer.analyse(total, context="things")
            self.assertEqual(result.text, words)
            self.assertEqual(result.value, total)
            self.assertEqual(result.lexical_tree.head, english.DOZEN)
            self.assertEqual(english.interpret(result.lexical_tree), result.tree)
            reading = CardinalReading(result.tree)
            self.assertIn(reading, readings(total, "en", context="things"))
            self.assertEqual(spell(reading, "en"), words)
            self.assertEqual(spell(result.tree, "en"), words)
        self.assertEqual(writer.spell(12), "twelve")
        self.assertEqual(writer.spell(12, ordinal=True), "twelfth")
        self.assertEqual(writer.spell(112), "one hundred and twelve")
        self.assertEqual(writer.spell(1200), "one thousand two hundred")
        self.assertEqual(writer.spell("12", context="pairs"), "twelve")
        self.assertEqual(writer.spell(2012, context="year"), "twenty twelve")

    def test_other_counts_retain_the_ordinary_choices_with_prefer_dozens(self):
        for n in (0, 13, 25, 29, 31, 106, 112, 118, 1213):
            with self.subTest(n=n):
                choices = decompositions(n, "en", context="things")
                self.assertEqual([t for t in choices if not prefer_score(t)], list(decompositions(n, "en")))
                self.assertEqual(spell(n, "en", context="things", preference=prefer_dozens),
                                 spell(n, "en"))
        with self.assertRaises(ValueError):
            spell(12, "en", context="things", ordinal=True)
        with self.assertRaises(ValueError):
            spell(-12, "en", context="things")


class Years(unittest.TestCase):
    def test_same_year_different_readings(self):
        ordinary, hundreds, pairs = readings(2012, "en", context="year")
        self.assertEqual([ordinary.expression, hundreds.expression], list(decompositions(2012, "en")))
        self.assertEqual(pairs, SequenceReading((CardinalReading(compose(20, EN)),
                                                CardinalReading(compose(12, EN)))))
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
            return isinstance(reading, CardinalReading) and prefer_hundreds(reading.expression)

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

    def test_writer_uses_the_same_scale_names_for_years_and_groups(self):
        class Custom(Scale):
            @classmethod
            def relevant_vocabulary(cls, n):
                if n >= 1000:
                    return {1000: "K"}
                return {100: "H" if n < 500 else "hundred"}

        writer = Writer(two_part_strategy=Writer.tens_first, scale=Custom)
        self.assertEqual(writer.yearlike(1900), "one thousand and nine hundred")
        self.assertEqual(writer.bunched("100500", step=3), "one hundred five hundred")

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
