"""The grammar supplies the phrases. Arithmetic interprets those phrases."""

import subprocess
import sys
import unittest
from pathlib import Path

from numerals import english, japanese, parse_all, recognise, spanish


class Independence(unittest.TestCase):
    def check_imports(self, script):
        proc = subprocess.run([sys.executable, "-E", "-S", "-B", "-c", script],
                              cwd=Path(__file__).resolve().parents[1], text=True, capture_output=True)
        self.assertEqual(proc.returncode, 0, proc.stderr)

    def test_generate_and_realise_without_arithmetic_or_parsing(self):
        self.check_imports("""
import sys
from numerals import english, japanese, spanish
assert english.realise(next(english.generate(21))) == "twenty-one"
word = spanish.Lexeme("veintiuno")
phrase = spanish.NumeralPhrase(word, spanish.MIL, word)
assert next(spanish.generate(21_021)) == phrase
assert spanish.realise(phrase) == "veintiún mil veintiuno"
assert spanish.realise(phrase, gender="feminine") == "veintiuna mil veintiuna"
assert japanese.realise(next(japanese.generate(21))).hiragana == "にじゅういち"
for name in sys.modules:
    if name.startswith("numerals."):
        assert name.split(".")[-1] not in ("expressions", "analysis", "interpretation", "parsing"), name
""")

    def test_recognition_needs_no_arithmetic_or_writer(self):
        self.check_imports("""
import sys
from numerals import english, japanese, recognise, spanish
phrase, = recognise("fifteen hundred", "en")
assert phrase == english.NumeralPhrase(english.Lexeme("fifteen"), english.Lexeme("hundred"))
assert english.realise(phrase) == "fifteen hundred"
assert recognise("fifteen hundred thousand", "en") == ()
phrase, = recognise("veintiún mil veintiuno", "es")
assert phrase.pre_head == phrase.post_head == spanish.Lexeme("veintiuno")
assert spanish.realise(phrase, gender="feminine") == "veintiuna mil veintiuna"
phrase, = recognise("ろっぴゃく", "ja")
assert phrase.kanji == "六百"
assert japanese.realise(phrase).hiragana == "ろっぴゃく"
for name in ("expressions", "analysis", "interpretation", "writers", "reading", "preferences"):
    assert "numerals." + name not in sys.modules, name
""")

    def test_recognition_precedes_semantic_range_checks(self):
        phrase, = recognise("十三月", "ja", context="month")
        self.assertEqual(phrase.counter.kanji, "月")
        self.assertEqual(japanese.denote(phrase.numeral), 13)
        self.assertEqual(parse_all("十三月", "ja", context="month"), ())
        self.assertEqual(recognise("いちにん", "ja", context="people"), ())

    def test_two_phrase_structures_can_have_one_interpretation(self):
        en, = recognise("twenty-one", "en")
        es, = recognise("veintiuno", "es")
        self.assertIsInstance(en, english.TensCompound)
        self.assertIsInstance(es, spanish.Lexeme)
        self.assertEqual(english.interpret(en), spanish.interpret(es))
        ordinary, counted = recognise("十", "ja")
        self.assertNotEqual(ordinary, counted)
        self.assertEqual(japanese.interpret(ordinary), japanese.interpret(counted))

    def test_spanish_denotation_needs_no_inflection_or_parser(self):
        self.check_imports("""
import sys
from numerals import spanish
phrase = spanish.NumeralPhrase(None, spanish.Lexeme("quinientos"),
                               spanish.TensCompound(spanish.Lexeme("treinta"), spanish.ONE))
assert spanish.denote(phrase) == 531
assert "numerals.writers" not in sys.modules
for module in ("generation", "realisation", "parsing"):
    assert "numerals.spanish." + module not in sys.modules
""")

    def test_parsing_cardinals_does_not_evaluate_and_regenerate_them(self):
        self.check_imports("""
from unittest.mock import patch
with patch("numerals.expressions.evaluate", side_effect=AssertionError):
    from numerals import parse
    parse("fifteen hundred", "en")
    parse("veintiún mil veintiuno", "es")
    parse("ろっぴゃく", "ja")
""")

    def test_parse_interprets_the_recovered_phrase(self):
        for code, language, text, n in [
            ("en", english, "one and twenty", 21),
            ("en", english, "fifteen hundred", 1500),
            ("es", spanish, "veintiuna mil veintiuna", 21_021),
            ("es", spanish, "mil millones", 10**9),
            ("ja", japanese, "ろっぴゃく", 600),
            ("ja", japanese, "はたち", 20),
        ]:
            with self.subTest(text=text):
                result, = parse_all(text, code)
                self.assertEqual(language.interpret(result.lexical_tree), result.tree)
                self.assertEqual(language.denote(result.lexical_tree), n)

    def test_arithmetic_equivalence_cannot_license_a_phrase(self):
        for code, texts in [
            ("en", ("fifteen hundred thousand", "one thousand twenty hundred", "half a hundred")),
            ("es", ("veinte y uno", "dos ciento", "mil millardos", "un millón millones")),
            ("ja", ("一十", "千万", "一万億", "百零一")),
        ]:
            for text in texts:
                self.assertEqual(parse_all(text, code), (), text)


class SpanishStructure(unittest.TestCase):
    def test_lexical_twenty_one_and_compound_thirty_one(self):
        self.assertEqual(next(spanish.generate(21)), spanish.Lexeme("veintiuno"))
        self.assertEqual(next(spanish.generate(31)), spanish.TensCompound(spanish.Lexeme("treinta"), spanish.ONE))
        with self.assertRaises(ValueError):
            spanish.TensCompound(spanish.Lexeme("veinte"), spanish.ONE)

    def test_scale_alternatives_are_phrases_before_they_are_expressions(self):
        class Millions(spanish.Scale):
            @classmethod
            def vocabulary(cls):
                heads = super().vocabulary()
                del heads[10**9]
                return heads

        millions, millardo = spanish.generate(10**9)
        self.assertEqual(spanish.realise(millions), "mil millones")
        self.assertEqual(spanish.realise(millardo), "un millardo")
        self.assertNotEqual(spanish.interpret(millions), spanish.interpret(millardo))
        self.assertEqual(spanish.denote(millions), spanish.denote(millardo))
        self.assertEqual(list(spanish.generate(10**9, scale=Millions)), [millions])
        self.assertEqual(spanish.denote(millions, scale=Millions), 10**9)
        with self.assertRaises(ValueError):
            spanish.denote(millardo, scale=Millions)

    def test_signed_phrases_round_trip_in_each_gender(self):
        for marker in (spanish.MINUS, spanish.NEGATIVO):
            for phrase in spanish.generate(-1_000_021_531, negative=marker):
                for gender in spanish.GENDERS:
                    text = spanish.realise(phrase, gender=gender)
                    result, = parse_all(text, "es", gender=gender)
                    self.assertEqual(result.lexical_tree, phrase)
                    self.assertEqual(result.value, -1_000_021_531)
