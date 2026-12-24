"""A writer keeps its choices across utterances, each with its own context."""

import unittest

from numerals import (
    EN,
    JA,
    analyse,
    compose,
    english,
    japanese,
    parse,
    parse_all,
    prefer_hundreds,
    prefer_largest_unit,
    prefer_sequence,
    spanish,
    spell,
)
from numerals.scales import LongScale


class WriterInterfaces(unittest.TestCase):
    def test_default_writers_match_both_public_interfaces(self):
        for language, code, source, options in [
            (english, "en", 1521, {}),
            (english, "en", 0, {"ordinal": True}),
            (english, "en", "004405", {"context": "pairs"}),
            (english, "en", 1901, {"context": "year"}),
            (spanish, "es", 10**9, {}),
            (spanish, "es", 221, {"gender": "feminine"}),
            (japanese, "ja", 20, {"context": "age"}),
            (japanese, "ja", compose(4, JA), {}),
        ]:
            with self.subTest(language=code, source=source):
                writer = language.Writer()
                result = writer.analyse(source, **options)
                self.assertEqual(result, language.analyse(source, **options))
                self.assertEqual(result, analyse(source, code, **options))
                self.assertEqual(writer.spell(source, **options), result.text)
                self.assertEqual(result.text, spell(source, code, **options))

    def test_context_belongs_to_the_utterance(self):
        for language, context, option in [
            (english, {"ordinal": True}, {"inverted": True}),
            (english, {"context": "year"}, {"reading_preference": prefer_sequence}),
            (spanish, {"gender": "feminine"}, {"millardo": True}),
            (japanese, {"context": "people"}, {"kanji": True}),
        ]:
            with self.subTest(language=language):
                with self.assertRaises(TypeError):
                    language.Writer(**context)
                writer = language.Writer(**option)
                for method in (writer.spell, writer.analyse):
                    with self.assertRaises(TypeError):
                        method(21, **option)

    def test_invalid_preferences_fail_at_construction(self):
        for language in (english, spanish, japanese):
            with self.subTest(language=language), self.assertRaises(TypeError):
                language.Writer(preference="largest")
        for language, options in [(english, {"inverted": 1}), (spanish, {"millardo": 0}),
                                  (japanese, {"kanji": "False"})]:
            with self.subTest(language=language), self.assertRaises(TypeError):
                language.Writer(**options)
        with self.assertRaises(ValueError):
            spanish.Writer(menos_or_negativo="minus")

    def test_explicit_trees_are_never_reranked(self):
        for language, source in [(english, 1500), (spanish, 10**9), (japanese, 1500)]:
            writer = language.Writer(preference=self.fail)
            for tree in language.decompositions(source):
                self.assertIs(writer.analyse(tree).tree, tree)


class EnglishWriter(unittest.TestCase):
    def test_rankings_are_independent(self):
        writer = english.Writer(preference=prefer_hundreds, reading_preference=prefer_sequence)
        self.assertEqual(writer.spell(2000), "twenty hundred")
        self.assertEqual(writer.spell(2000, context="year"), "twenty oh oh")
        self.assertEqual(writer.spell(2000, ordinal=True), "twenty hundredth")
        self.assertEqual(writer.spell("0200"), "oh two oh oh")
        self.assertEqual(writer.spell(2000), "twenty hundred")
        self.assertEqual(english.spell(2000), "two thousand")
        ordinary = compose(2000, EN)
        self.assertIs(writer.analyse(ordinary).tree, ordinary)
        reading = next(english.readings(2000, context="year"))
        self.assertIs(writer.analyse(reading).tree, reading)
        self.assertIs(writer.analyse(reading, context="year").reading, reading)
        self.assertEqual(writer.spell(reading), "two thousand")

    def test_writer_analysis_uses_its_scale_and_style(self):
        writer = english.Writer(scale=LongScale, negative_strategy=english.minus,
                                join_strategy=english.asyndeton)
        result = writer.analyse(-(10**12 + 21))
        self.assertEqual(result.text, "minus one billion twenty-one")
        self.assertEqual(result.value, -(10**12 + 21))
        self.assertEqual(result.lexical_tree, writer.lexicalise(result.value))
        self.assertEqual(result.text, writer.spell(result.tree))
        self.assertEqual(result.text, writer.cardinal(result.value))
        self.assertEqual(writer.spell(result.value, ordinal=True), writer.ordinal(result.value))
        self.assertEqual(english.Writer(inverted=True).spell(21), "one and twenty")

    def test_digit_names_are_local_to_a_writer(self):
        writer = english.Writer()
        writer.digit_names["0"] = "nought"
        result = writer.analyse(1901, context="year")
        self.assertEqual(result.text, "nineteen nought one")
        self.assertEqual(result.lexemes, ("nineteen", "nought", "one"))
        self.assertEqual(result.digits, "1901")
        self.assertEqual(writer.yearlike(1901), result.text)
        self.assertEqual(english.Writer().yearlike(1901), "nineteen oh one")


class SpanishWriter(unittest.TestCase):
    def test_gender_changes_while_the_scale_is_fixed(self):
        writer = spanish.Writer(millardo=True)
        n = 10**9 + 21
        self.assertEqual(writer.spell(n), "un millardo veintiuno")
        self.assertEqual(writer.spell(n, gender="masculine"), "un millardo veintiún")
        result = writer.analyse(n, gender="feminine")
        self.assertEqual(result.text, "un millardo veintiuna")
        self.assertEqual(result, spanish.analyse(n, gender="feminine", millardo=True))
        self.assertEqual(writer.spell(n), "un millardo veintiuno")
        self.assertEqual(spanish.spell(n), "mil millones veintiuno")
        ranked = spanish.Writer(preference=prefer_largest_unit)
        self.assertEqual(ranked.spell(n), writer.spell(n))
        fixed = spanish.Writer(millardo=False, preference=self.fail)
        self.assertEqual(fixed.spell(n), spanish.spell(n))

    def test_negative_marker_participates_in_agreement_and_parsing(self):
        writer = spanish.Writer(menos_or_negativo="negativo")
        self.assertEqual(writer.spell(-16), "dieciséis negativo")
        result = writer.analyse(-221, gender="feminine")
        self.assertEqual(result.text, "doscientas veintiuna negativa")
        self.assertEqual(result.lexemes[-1], "negativo")
        self.assertEqual(result.tree, parse(result.text, "es"))
        self.assertIn(result, parse_all(result.text, "es", menos_or_negativo="negativo"))
        self.assertFalse(parse_all(result.text, "es", menos_or_negativo="menos"))
        self.assertEqual(spanish.spell(-16), "menos dieciséis")
        for invalid in ("menos uno negativo", "uno negativa", "una negativo", "cero negativo"):
            self.assertFalse(parse_all(invalid, "es"), invalid)


class JapaneseWriter(unittest.TestCase):
    def test_script_persists_across_counter_contexts(self):
        writer = japanese.Writer(kanji=True)
        self.assertEqual(writer.spell(4), "四")
        for context, expected in [("people", "四人"), ("month", "四月"), ("day", "四日")]:
            self.assertEqual(writer.spell(4, context=context), expected)
            result = writer.analyse(4, context=context)
            self.assertEqual(result.text, result.kanji)
            self.assertEqual(result.hiragana, japanese.spell(4, context=context))
        with self.assertRaises(ValueError):
            writer.spell(13, context="month")
        self.assertEqual(writer.spell(4), "四")
        self.assertEqual(japanese.Writer().spell(4), "よん")
