"""Test both directions, including forms that share only a value or a spelling."""

import random
import subprocess
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

from numerals import (
    EN,
    ES,
    ES_MILLARDO,
    JA,
    Add,
    Atom,
    Mul,
    Neg,
    analyse,
    as_hundreds,
    compose,
    decompositions,
    english,
    evaluate,
    spanish,
)
from numerals.japanese import CONTEXTS, LIMIT, Context, Lexeme
from numerals.parsing import AmbiguousNumeralError, ParseError, parse, parse_all


class Structures(unittest.TestCase):
    def test_collecting_parses_loads_only_the_requested_language(self):
        script = """
import sys
import numerals
from numerals.generation import spell
assert spell(21, 'es') == 'veintiuno'
assert not any('parsing' in name for name in sys.modules if name.startswith('numerals.'))
from numerals.parsing import parse, parse_all, ParseError, AmbiguousNumeralError
assert numerals.parse is parse and numerals.parse_all is parse_all
assert numerals.ParseError is ParseError and numerals.AmbiguousNumeralError is AmbiguousNumeralError
assert parse('veintiuno', 'es') == numerals.compose(21, numerals.ES)
assert 'numerals.spanish.parsing' in sys.modules
assert 'numerals.english.parsing' not in sys.modules
assert 'numerals.japanese.parsing' not in sys.modules
"""
        proc = subprocess.run([sys.executable, "-E", "-S", "-B", "-c", script],
                              cwd=Path(__file__).resolve().parents[1], text=True, capture_output=True)
        self.assertEqual(proc.returncode, 0, proc.stderr)

    def test_english_parser_recovers_the_constituents(self):
        for n in (11, 1500, 2000, -1521):
            for phrase in english.generate(n):
                for options in ({}, {"ordinal": True}, {"inverted": True}):
                    if isinstance(phrase, english.HalfPhrase) and options.get("ordinal"):
                        with self.assertRaises(ValueError):
                            english.realise(phrase, **options)
                        continue
                    text = english.realise(phrase, **options)
                    result, = parse_all(text, "en", **options)
                    self.assertEqual(result.lexical_tree, phrase)
                    self.assertEqual(result.tree, english.interpret(phrase))
                    self.assertEqual(result.value, n)
        for text in ("nil", "nilth", "zero hundred", "one thousand zero", "one hundred hundred",
                     "ten thousand hundred"):
            self.assertFalse(parse_all(text, "en"), text)

    def test_english_dozens(self):
        for n in (6, 12, 18, 24, 30, 42, 144, 252, 258, 1200, 18000, 18006):
            for tree in decompositions(n, "en", context="things"):
                result = analyse(tree, "en", context="things")
                self.assertEqual(parse_all(result.text, "en"), (result,))
                self.assertEqual(parse(result.text, "en", context="things"), tree)
        self.assertEqual(parse("one dozen", "en"), parse("a dozen", "en"))
        self.assertNotEqual(parse("a dozen", "en"), parse("twelve", "en"))
        self.assertEqual(parse("twelve", "en", context="things"), compose(12, EN))
        self.assertFalse(parse_all("twelfth", "en", context="things"))
        self.assertFalse(parse_all("negative twelve", "en", context="things"))
        self.assertFalse(parse_all("a dozen", "en", context="number"))
        for text in ("a", "a hundred", "dozen", "two dozens", "zero dozen", "negative a dozen",
                     "a dozen and one", "a dozenth", "a dozen dozen", "twenty dozen three"):
            self.assertFalse(parse_all(text, "en"), text)

    def test_english_scores_and_myriads(self):
        for word, unit in [("score", 20), ("myriad", 10_000)]:
            self.assertEqual(parse(f"a {word}", "en"), Mul(Atom(1), Atom(unit)))
            self.assertEqual(parse(f"one {word}", "en"), parse(f"a {word}", "en"))
        for text, n in [("three score", 60), ("one myriad", 10_000), ("two myriads", 20_000),
                        ("one and twenty myriads", 210_000), ("one hundred and one myriads", 1_010_000)]:
            result, = parse_all(text, "en")
            self.assertEqual(result.value, n)
            self.assertEqual(result.tree, parse(text, "en", context="things"))
            self.assertFalse(parse_all(text, "en", context="number"))
        for text in ("score", "zero score", "two scores", "half a score", "four score seven",
                     "a score and zero", "a score and twenty", "four score and twenty-one",
                     "score and one", "a score and a half", "four score and seventh",
                     "myriad", "a myriads", "one myriads", "two myriad", "negative a myriad",
                     "half a myriad", "a myriad and a half", "a myriadth", "a score myriads"):
            self.assertFalse(parse_all(text, "en"), text)

    def test_scores_with_remainders(self):
        for remainder in range(1, 20):
            for prefix, count in [("a", 1), ("one", 1), ("four", 4), ("twenty-one", 21)]:
                text = f"{prefix} score and {english.spell(remainder)}"
                with self.subTest(text=text):
                    result, = parse_all(text, "en")
                    expected = Add(Mul(compose(count, EN), Atom(20)), compose(remainder, EN))
                    self.assertEqual(result.tree, expected)
                    self.assertEqual(english.realise(result.lexical_tree), text)
                    self.assertEqual(parse(text, "en", context="things"), expected)
                    self.assertFalse(parse_all(text, "en", context="number"))

    def test_fused_and_spaced_score_share_a_reading(self):
        for coefficient, ending, n in [
            ("one", "", 20), ("four", " and seven", 87), ("twelve", "", 240),
            ("twenty-one", " and eleven", 431), ("one and twenty", " and eleven", 431),
            ("one hundred and one", " and nineteen", 2039), ("fifteen hundred", "", 30_000),
        ]:
            spaced = f"{coefficient} score{ending}"
            fused = f"{coefficient}score{ending}"
            with self.subTest(fused=fused):
                ordinary, = parse_all(spaced, "en")
                joined, = parse_all(fused, "en")
                self.assertEqual(joined.value, n)
                self.assertEqual(joined.text, fused)
                self.assertEqual(joined.lexical_tree, ordinary.lexical_tree)
                self.assertEqual(joined.lexemes, ordinary.lexemes)
                self.assertEqual(joined.tree, ordinary.tree)
                self.assertEqual(parse(fused, "en", context="things"), ordinary.tree)
                self.assertFalse(parse_all(fused, "en", context="number"))
                self.assertFalse(parse_all(fused, "en", fuse_score=False))
                self.assertFalse(parse_all(spaced, "en", fuse_score=True))
        for text in ("ascore", "zeroscore", "four-score", "fourscores", "fourscore seven",
                     "fourscore and twenty", "fourscore and seventh", "twentyonescore", "fourdozen"):
            self.assertFalse(parse_all(text, "en"), text)

    def test_english_gross(self):
        for text, count in [("a gross", 1), ("one gross", 1), ("two gross", 2),
                            ("twenty-one gross", 21), ("fifteen hundred gross", 1500)]:
            result, = parse_all(text, "en")
            self.assertEqual(result.value, count * 144)
            self.assertEqual(result.tree, parse(text, "en", context="things"))
            self.assertEqual(english.realise(result.lexical_tree), text)
            self.assertFalse(parse_all(text, "en", context="number"))
        self.assertEqual(parse("one gross", "en"), parse("a gross", "en"))
        self.assertNotEqual(parse("a gross", "en"), parse("twelve dozen", "en"))
        for text in ("gross", "zero gross", "two grosses", "a gross and one", "negative a gross",
                     "a grossth", "a dozen gross", "half a gross", "a gross and a half",
                     "two and a half gross"):
            self.assertFalse(parse_all(text, "en"), text)

    def test_dozen_and_a_half_preserves_the_position_of_half(self):
        for n, texts in [(18, ("a dozen and a half", "one and a half dozen")),
                         (30, ("two dozen and a half", "two and a half dozen")),
                         (258, ("twenty-one dozen and a half", "twenty-one and a half dozen"))]:
            phrases = []
            for text in texts:
                result, = parse_all(text, "en")
                self.assertEqual(result.value, n)
                self.assertEqual(result.tree, parse(text, "en", context="things"))
                self.assertEqual(english.realise(result.lexical_tree), text)
                self.assertFalse(parse_all(text, "en", context="number"))
                self.assertFalse(parse_all(text, "en", ordinal=True))
                phrases.append(result.lexical_tree)
            self.assertNotEqual(*phrases)
            self.assertEqual(parse(texts[0], "en"), parse(texts[1], "en"))
        for text in ("a dozen a half", "a dozen and half", "one a half dozen",
                     "a dozen and a half dozen", "negative a dozen and a half"):
            self.assertFalse(parse_all(text, "en"), text)

    def test_english_twenty_hundred(self):
        ordinary, hundreds = decompositions(2000, "en")
        self.assertEqual(parse("two thousand", "en"), ordinary)
        self.assertEqual(parse("twenty hundred", "en"), hundreds)

    def test_english_halves(self):
        for n in (6, 500, 1500, 2500, 21500, 500_000, 2_500_000):
            for inverted in (False, True):
                result = analyse(n, "en", context="things", preference=english.prefer_halves,
                                 inverted=inverted)
                self.assertIn("half", result.lexemes)
                self.assertEqual(parse_all(result.text, "en"), (result,))
                self.assertEqual(parse(result.text, "en", context="things"), result.tree)
                if n == 6:
                    self.assertFalse(parse_all(result.text, "en", context="number"))
                else:
                    self.assertEqual(parse(result.text, "en", context="number"), result.tree)
                    signed = analyse(-n, "en", preference=english.prefer_halves, inverted=inverted)
                    self.assertEqual(signed.tree, Neg(result.tree))
                    self.assertEqual(parse(signed.text, "en"), signed.tree)
        for text in ("half", "a half", "half dozen", "half a six", "half a dozens",
                     "half a dozen and one", "two a half thousand", "two and half a thousand",
                     "two and a half thousandth", "two and a half dozens", "negative half a dozen"):
            self.assertFalse(parse_all(text, "en"), text)

    def test_arithmetic_parser_excludes_sequential_year_readings(self):
        self.assertEqual(parse_all("nineteen oh one", "en"), ())
        self.assertEqual(parse_all("twenty twelve", "en"), ())

    def test_spanish_negative_suffix(self):
        result = spanish.Writer(menos_or_negativo="negativo").analyse(-221, gender="feminine")
        self.assertEqual(result.tree, parse(result.text, "es"))
        self.assertIn(result, parse_all(result.text, "es", menos_or_negativo="negativo"))
        self.assertFalse(parse_all(result.text, "es", menos_or_negativo="menos"))
        for invalid in ("menos uno negativo", "uno negativa", "una negativo", "cero negativo"):
            self.assertFalse(parse_all(invalid, "es"), invalid)

    def test_english_hundreds(self):
        a = parse("fifteen hundred", "en")
        b = parse("one thousand five hundred", "en")
        self.assertEqual(a, Mul(Add(Mul(Atom(1), Atom(10)), Atom(5)), Atom(100)))
        self.assertEqual(b, Add(Mul(Atom(1), Atom(1000)), Mul(Atom(5), Atom(100))))
        self.assertEqual(evaluate(a), evaluate(b))
        self.assertNotEqual(a, b)
        self.assertEqual(parse("negative fifteen hundred and fifth", "en"),
                         Neg(Add(a, Atom(5))))

    def test_english_word_order_and_scope(self):
        self.assertEqual(parse("one hundred and one and twenty", "en"),
                         compose(121, EN))
        self.assertEqual(parse("one and twenty hundred", "en"),
                         Mul(compose(21, EN), Atom(100)))
        self.assertEqual(parse("twenty-one thousandth", "en"), compose(21_000, EN))
        self.assertEqual(parse("  NEGATIVE  Twenty-First\n", "en"), Neg(compose(21, EN)))

    def test_english_parses_share_a_lexical_tree(self):
        expected = analyse(21, "en").lexical_tree
        for text in ("twenty-one", "one and twenty", "twenty-first"):
            result, = parse_all(text, "en")
            self.assertEqual(result.lexical_tree, expected)
            self.assertEqual(result.text, text)

    def test_spanish_parses_share_a_lexical_tree(self):
        expected = analyse(21_021, "es").lexical_tree
        for text in ("veintiún mil veintiuno", "veintiún mil veintiún", "veintiuna mil veintiuna"):
            result, = parse_all(text, "es")
            self.assertEqual(result.lexical_tree, expected)
            self.assertEqual(result.text, text)

    def test_spanish_scale_nouns(self):
        a = parse("mil millones", "es")
        b = parse("un millardo", "es")
        self.assertEqual(a, Mul(Mul(Atom(1), Atom(1000)), Atom(10**6)))
        self.assertEqual(b, Mul(Atom(1), Atom(10**9)))
        self.assertEqual(evaluate(a), evaluate(b))
        self.assertEqual(parse("un billón", "es"), compose(10**12, ES))
        self.assertEqual(parse("veintiu\u0301n millones una", "es"), compose(21_000_001, ES))
        self.assertEqual(parse("doscientas veintiuna mil quinientas veintiuna", "es"),
                         compose(221_521, ES))

    def test_shared_and_language_specific_structure(self):
        eleven = Add(Mul(Atom(1), Atom(10)), Atom(1))
        for lang, text in [("en", "eleven"), ("es", "once"), ("ja", "十一")]:
            self.assertEqual(parse(text, lang), eleven)
        x = parse("twenty-one thousand and twenty-one", "en")
        y = parse("二万千二十一", "ja")
        self.assertEqual(x, parse("veintiún mil veintiuno", "es"))
        self.assertEqual(y, parse("にまんせんにじゅういち", "ja"))
        self.assertEqual(evaluate(x), evaluate(y))
        self.assertNotEqual(x, y)

    def test_japanese_boundaries(self):
        a, = parse_all("さんぜんろっぴゃくはち", "ja")
        self.assertEqual(a.tree, compose(3608, JA))
        self.assertEqual(a.lexemes, ("さん", "せん", "ろく", "ひゃく", "はち"))
        self.assertEqual(a.kanji, "三千六百八")
        self.assertEqual(len(a.changes), 2)
        self.assertEqual(parse("いっせんまん", "ja"), compose(10**7, JA))
        self.assertEqual(parse("じゅっちょう", "ja"), compose(10**13, JA))
        self.assertEqual(parse("にじゅういっさい", "ja"), compose(21, JA))
        self.assertEqual(parse("はたち", "ja"), compose(20, JA))

    def test_japanese_counter_parses_recover_the_lexical_tree(self):
        for n, kanji, reading in [(20, "二十歳", "はたち"), (21, "二十一歳", "にじゅういっさい")]:
            expected = analyse(n, "ja", context="age")
            for text in (kanji, reading):
                result, = parse_all(text, "ja")
                self.assertEqual(result.lexical_tree, expected.lexical_tree)
                self.assertEqual(result.lexemes, expected.lexemes)
                self.assertEqual(result.changes, expected.changes)

    def test_long_objects_in_both_scripts(self):
        for n, kanji, readings in [
            (1, "一本", ("いっぽん",)), (3, "三本", ("さんぼん",)), (4, "四本", ("よんほん",)),
            (7, "七本", ("ななほん", "しちほん")), (8, "八本", ("はっぽん", "はちほん")),
            (10, "十本", ("じゅっぽん", "じっぽん")), (100, "百本", ("ひゃっぽん", "ひゃくほん")),
            (18, "十八本", ("じゅうはっぽん", "じゅうはちほん")),
            (20, "二十本", ("にじゅっぽん", "にじっぽん")), (21, "二十一本", ("にじゅういっぽん",)),
            (300, "三百本", ("さんびゃっぽん", "さんびゃくほん")),
            (600, "六百本", ("ろっぴゃっぽん", "ろっぴゃくほん")),
            (800, "八百本", ("はっぴゃっぽん", "はっぴゃくほん")),
            (3_000, "三千本", ("さんぜんぼん",)), (10_000, "一万本", ("いちまんぼん",)),
        ]:
            with self.subTest(kanji=kanji):
                tree = compose(n, JA)
                self.assertEqual(parse(kanji, "ja"), tree)
                matches = parse_all(kanji, "ja")
                self.assertEqual(tuple(a.hiragana for a in matches), readings)
                for kana in readings:
                    result, = parse_all(kana, "ja")
                    self.assertEqual((result.kanji, result.hiragana), (kanji, kana))
                    self.assertEqual(parse(kana, "ja", context="long_objects"), tree)

    def test_counter_variants_are_local(self):
        for text in ("じっ", "じっほん", "じゅうぽん", "はちぽん", "ひゃくぽん",
                     "ろくほん", "ろくひゃくほん", "ろっひゃくほん", "じっいっぽん"):
            self.assertEqual(parse_all(text, "ja"), (), text)
        self.assertFalse(parse_all("じっぽん", "ja", context="minute"))
        self.assertFalse(parse_all("はちほん", "ja", kanji=True))

    def test_reading_ambiguity_and_redundant_options(self):
        readings = parse_all("十", "ja")
        self.assertEqual({a.hiragana for a in readings}, {"じゅう", "とお"})
        self.assertEqual(len({a.lexical_tree for a in readings}), 2)
        self.assertEqual(parse("十", "ja"), Mul(Atom(1), Atom(10)))
        for context, kana in [("number", "じゅう"), ("things", "とお")]:
            a, = parse_all("十", "ja", context=context)
            self.assertEqual(a.hiragana, kana)
        # Agreement and word order can be unmarked.
        self.assertEqual(len(parse_all("dos", "es")), 1)
        self.assertEqual(len(parse_all("two", "en")), 1)

    def test_equal_values_do_not_resolve_structural_ambiguity(self):
        # The current grammars spell these trees differently. Simulate a
        # grammar that returns both for one input to test the selection rule.
        alternatives = (analyse(1500, "en"), analyse(as_hundreds(compose(1500, EN)), "en"))
        with patch("numerals.parsing.parse_all", return_value=alternatives), self.assertRaises(AmbiguousNumeralError) as caught:
            parse("ambiguous", "en")
        self.assertEqual(caught.exception.analyses, alternatives)


class JapaneseExtensions(unittest.TestCase):
    def test_register_and_remove_counter_after_import(self):
        sheets = Context(LIMIT - 1, Lexeme("枚", "まい"), {}, {})
        with patch.dict(CONTEXTS, sheets=sheets):
            self.assertEqual(parse("四", "ja"), Atom(4))
            for text, n in [("よんまい", 4), ("四枚", 4), ("ろっぴゃくまい", 600), ("六百枚", 600)]:
                with self.subTest(text=text):
                    self.assertEqual(parse(text, "ja"), compose(n, JA))
                    self.assertEqual(parse(text, "ja", context="sheets"), compose(n, JA))
        self.assertEqual(parse_all("よんまい", "ja"), ())

    def test_whole_reading_changes_after_first_parse(self):
        twenty = parse("はたち", "ja", context="age")
        with patch.dict(CONTEXTS["age"].whole, {20: "はたちあ"}):
            self.assertEqual(parse("はたちあ", "ja", context="age"), twenty)
            self.assertEqual(parse_all("はたち", "ja", context="age"), ())
        self.assertEqual(parse("はたち", "ja", context="age"), twenty)

    def test_in_place_changes_and_replacement(self):
        spec = Context(10, Lexeme("枚", "まい"), {1: "ひとつ"}, {4: "よ"})
        with patch.dict(CONTEXTS, sample=spec):
            self.assertEqual(parse("ひとつ", "ja", context="sample"), Atom(1))
            self.assertEqual(parse("よまい", "ja", context="sample"), Atom(4))
            spec.whole[1] = "ひとまい"
            spec.final[4] = "よっ"
            self.assertEqual(parse("ひとまい", "ja", context="sample"), Atom(1))
            self.assertEqual(parse("よっまい", "ja", context="sample"), Atom(4))
            self.assertEqual(parse_all("ひとつ", "ja", context="sample"), ())
            CONTEXTS["sample"] = Context(10, Lexeme("冊", "さつ"), {}, {})
            self.assertEqual(parse("にさつ", "ja", context="sample"), Atom(2))
            self.assertEqual(parse_all("ひとまい", "ja", context="sample"), ())

    def test_ambiguous_whole_words(self):
        # Two synthetic whole words sound alike but have different spellings.
        spec = Context(2, Lexeme("枚", "まい"), {1: "おなじ", 2: "おなじ"}, {})
        with patch.dict(CONTEXTS, sample=spec):
            matches = parse_all("おなじ", "ja", context="sample")
            self.assertEqual({a.kanji for a in matches}, {"一枚", "二枚"})
            with self.assertRaises(AmbiguousNumeralError) as error:
                parse("おなじ", "ja")
            self.assertEqual(error.exception.analyses, matches)
            self.assertEqual(parse("二枚", "ja", context="sample"), Atom(2))

    def test_whole_word_and_productive_reading_can_coincide(self):
        spec = Context(3, Lexeme("枚", "まい"), {1: "にまい"}, {3: "に"})
        with patch.dict(CONTEXTS, sample=spec):
            matches = parse_all("にまい", "ja", context="sample")
            self.assertEqual({a.value for a in matches}, {1, 2, 3})
            with self.assertRaises(AmbiguousNumeralError):
                parse("にまい", "ja", context="sample")
            self.assertEqual(parse("に", "ja"), Atom(2))


class RoundTrips(unittest.TestCase):
    def check(self, tree, lang, **options):
        expected = analyse(tree, lang, **options)
        self.assertEqual(parse(expected.text, lang, **options), tree, expected.text)
        self.assertIn(expected, parse_all(expected.text, lang))

    def test_every_decomposition_round_trips(self):
        for language, n in [("en", -1501), ("en", 9999), ("es", 10**9),
                            ("es", -(10**12 + 10**9 + 1)), ("ja", 21_021)]:
            for tree in decompositions(n, language):
                self.check(tree, language)

    def test_small_cardinals(self):
        for lang, units in [("en", EN), ("es", ES), ("ja", JA)]:
            for n in range(1000):
                self.check(compose(n, units), lang)

    def test_scales_and_limits(self):
        rng = random.Random(2026)
        for lang, units, limit, options in [
            ("en", EN, max(EN) * 1000, {"ordinal": True}),
            ("en", EN, max(EN) * 1000, {"inverted": True}),
            ("es", ES, max(ES) * 10**6, {"gender": "masculine"}),
            ("es", ES_MILLARDO, max(ES) * 10**6, {"gender": "feminine", "millardo": True}),
            ("ja", JA, LIMIT, {"kanji": True}),
            ("ja", JA, LIMIT, {}),
        ]:
            samples = [0, -1, limit - 1, 1 - limit]
            samples.extend(unit + d for unit in units for d in (-1, 0, 1))
            samples.extend(rng.randrange(1 - limit, limit) for _ in range(10))
            for n in samples:
                self.check(compose(n, units), lang, **options)

    def test_four_digit_hundreds(self):
        for n in (1000, -1101, 1500, 1905, 2121, -9999):
            for options in ({}, {"inverted": True}, {"ordinal": True}):
                self.check(as_hundreds(compose(n, EN)), "en", **options)

    def test_counters(self):
        for name, spec in CONTEXTS.items():
            values = set(range(1, min(100, spec.maximum) + 1))
            values.add(spec.maximum)
            for n in sorted(values):
                for kanji in (False, True):
                    self.check(compose(n, JA), "ja", context=name, kanji=kanji)


class Rejection(unittest.TestCase):
    def test_not_in_grammar(self):
        for lang, bad in [
            ("en", ["hundred", "and", "one and", "one hundred one", "first hundred",
                    "one thousand and five hundred", "one hundred hundred",
                    "fifteen hundred thousand", "one two", "twenty--one",
                    "zero hundred", "negative zero", "negative negative one",
                    "one million one million", "seven cats", "one " * 5000]),
            ("es", ["ciento", "cien uno", "un mil", "uno millón", "dos millón",
                    "un millones", "veintiuno mil", "treinta uno", "veintiun mil",
                    "doscientas veintiún", "mil mil", "menos cero", "menos menos uno"]),
            ("ja", ["一十", "万", "百百", "十百", "千万円", "一万万", "まいなすれい",
                    "さんせん", "ろくひゃく", "よんびゃく", "じゅうさい歳", "いちにん",
                    "いちほん", "よんぼん", "じゅうさんぽん", "ろっひゃっぽん",
                    "さんせんぼん", "ぴゃっぽん", "零本", "−一本",
                    "にじゅっさい", "いちふん", "十三月", "零人", "−三歳", "一" * 5000]),
        ]:
            for text in ["", "  ", "0", "123", *bad]:
                with self.subTest(lang=lang, text=text[:40]):
                    self.assertEqual(parse_all(text, lang), ())
                    with self.assertRaises(ParseError):
                        parse(text, lang)

    def test_explicit_constraints(self):
        for lang, text, constraints in [
            ("en", "first", {"ordinal": False}), ("en", "one", {"ordinal": True}),
            ("en", "one and twenty", {"inverted": False}),
            ("es", "una", {"gender": "standalone"}), ("es", "un", {"gender": "feminine"}),
            ("es", "mil millones", {"millardo": True}),
            ("es", "un millardo", {"millardo": False}),
            ("ja", "よっか", {"context": "number"}), ("ja", "十", {"context": "age"}),
            ("ja", "いっぽん", {"context": "number"}), ("ja", "三", {"context": "long_objects"}),
            ("ja", "三", {"kanji": False}), ("ja", "さん", {"kanji": True}),
        ]:
            with self.assertRaises(ParseError):
                parse(text, lang, **constraints)

    def test_bad_api_calls(self):
        with self.assertRaises(ValueError):
            parse("one", "fr")
        for value in (1, None, b"one", False):
            with self.assertRaises(TypeError):
                parse(value, "en")
        for lang, options in [("en", {"gender": "feminine"}), ("en", {"ordinal": 1}),
                              ("ja", {"kanji": 0}), ("es", {"millardo": "yes"})]:
            with self.assertRaises(TypeError):
                parse_all("", lang, **options)
        for lang, options in [("en", {"ordinal": True, "inverted": True}),
                              ("es", {"gender": "other"}), ("ja", {"context": "other"})]:
            with self.assertRaises(ValueError):
                parse_all("", lang, **options)


class CommandLine(unittest.TestCase):
    def cli(self, *args):
        return subprocess.run([sys.executable, "-m", "numerals", "--parse", *args],
                              cwd=Path(__file__).resolve().parents[1], text=True,
                              capture_output=True, check=False)

    def test_parsing(self):
        proc = self.cli("-l", "en", "fifteen hundred", "one thousand five hundred")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(proc.stdout.splitlines(), [
            "1500 = ((1 × 10) + 5) × 100", "1500 = (1 × 1000) + (5 × 100)"])
        proc = self.cli("-l", "ja", "--explain", "十")
        self.assertIn("じゅう", proc.stdout)
        self.assertIn("とお", proc.stdout)

    def test_omitted_flags_leave_parsing_alternatives_open(self):
        for code, text, value in [("en", "one and twenty", 21),
                                  ("en", "twenty-first", 21),
                                  ("es", "un millardo", 10**9),
                                  ("es", "doscientas treinta y una", 231),
                                  ("ja", "二十歳", 20)]:
            with self.subTest(text=text):
                result = self.cli("-l", code, text)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertTrue(result.stdout.startswith(f"{value} = "))

    def test_cli_errors(self):
        for args in [("one",), ("-l", "en", "--hundreds", "one"),
                     ("-l", "en", "--context", "digits", "one"),
                     ("-l", "es", "uno mil"), ("-l", "ja", "--context", "hour", "十")]:
            proc = self.cli(*args)
            self.assertEqual(proc.returncode, 2)
            self.assertNotIn("Traceback", proc.stderr)
