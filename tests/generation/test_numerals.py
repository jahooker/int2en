"""Algebraic invariants, independent examples and agreement across interfaces."""

import random
import shutil
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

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
    english,
    evaluate,
    formula,
    japanese,
    prefer_hundreds,
    prefer_sequence,
    regroup,
    spanish,
    spell,
)
from numerals.english import Writer
from numerals.japanese.realisation import analyse as analyse_japanese


class PackageLayout(unittest.TestCase):
    def test_generation_runs_without_the_inverse_grammars(self):
        root = Path(__file__).resolve().parents[2]
        with TemporaryDirectory() as directory:
            shutil.copytree(root / "numerals", Path(directory) / "numerals",
                            ignore=shutil.ignore_patterns("__pycache__", "parsing", "parsing.py"))
            proc = subprocess.run([sys.executable, "-E", "-S", "-B", "-m", "numerals", "306"],
                                  cwd=directory, text=True, capture_output=True)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(proc.stdout.splitlines(), [
            "306  en  three hundred and six",
            "306  es  trescientos seis",
            "306  ja  さんびゃくろく",
        ])


class LanguageInterfaces(unittest.TestCase):
    def test_spelling_matches_analysis_and_shared_interface(self):
        pairs = next(english.readings("1901", context="pairs"))
        for language, grammar, source, options, expected in [
            ("en", english, 21, {"ordinal": True}, "twenty-first"),
            ("en", english, 21, {"inverted": True}, "one and twenty"),
            ("en", english, 1500, {"preference": prefer_hundreds}, "fifteen hundred"),
            ("en", english, "0044", {"context": "pairs"}, "oh oh forty-four"),
            ("en", english, pairs, {}, "nineteen oh one"),
            ("en", english, 2000, {"context": "year", "reading_preference": prefer_sequence},
             "twenty oh oh"),
            ("es", spanish, 221, {"gender": "feminine"}, "doscientas veintiuna"),
            ("es", spanish, compose(10**9, ES_MILLARDO), {}, "un millardo"),
            ("ja", japanese, 20, {"context": "age"}, "はたち"),
            ("ja", japanese, compose(20, JA), {"context": "age", "kanji": True}, "二十歳"),
        ]:
            with self.subTest(language=language, source=source, options=options):
                self.assertEqual(grammar.spell(source, **options), expected)
                self.assertEqual(grammar.analyse(source, **options).text, expected)
                self.assertEqual(spell(source, language, **options), expected)

    def test_script_fields_and_explanations_belong_to_japanese(self):
        for language in ("en", "es"):
            result = analyse(21, language)
            self.assertFalse(hasattr(result, "kanji"))
            self.assertFalse(hasattr(result, "hiragana"))
            self.assertEqual(result.explain().splitlines()[-1], "Result   " + result.text)
        for kanji in (False, True):
            result = analyse(21, "ja", kanji=kanji)
            self.assertEqual(result.explain().splitlines()[-2:],
                             ["Kanji    二十一", "Reading  にじゅういち"])

    def test_invalid_options_are_rejected_by_each_grammar(self):
        for grammar, options in [(english, {"gender": "feminine"}),
                                 (spanish, {"kanji": True}), (japanese, {"ordinal": True})]:
            with self.subTest(grammar=grammar), self.assertRaises(TypeError):
                grammar.spell(1, **options)


class Arithmetic(unittest.TestCase):
    def test_bracketing_changes_the_value(self):
        a, b, c = Atom(2), Atom(3), Atom(4)
        first = Neg(Mul(Add(a, b), c))
        second = Neg(Add(a, Mul(b, c)))
        self.assertEqual(formula(first), "−((2 + 3) × 4)")
        self.assertEqual(formula(second), "−(2 + (3 × 4))")
        self.assertEqual(evaluate(first), -20)
        self.assertEqual(evaluate(second), -14)

    def test_regroup_preserves_negative_value_and_omits_zero_remainders(self):
        tree = compose(-10_000, EN)
        self.assertEqual(tree, Neg(Mul(Mul(Atom(1), Atom(10)), Atom(1000))))
        japanese = regroup(tree, JA)
        self.assertEqual(japanese, Neg(Mul(Atom(1), Atom(10_000))))
        self.assertEqual(evaluate(japanese), -10_000)
        self.assertEqual(regroup(japanese, EN), tree)

    def test_largest_supported_cardinals(self):
        for lang, units, limit in (("en", EN, 10**42), ("es", ES, 10**78),
                                   ("ja", JA, 10**16)):
            for sign in (-1, 1):
                with self.subTest(lang=lang, sign=sign):
                    n = sign * (limit - 1)
                    self.assertEqual(analyse(compose(n, units), lang).value, n)
                    with self.assertRaises(ValueError):
                        spell(sign * limit, lang)

    def test_structural_equality_ignores_sharing(self):
        pair = Mul(Atom(2), Atom(3))
        shared = Add(pair, pair)
        separate = Add(Mul(Atom(2), Atom(3)), Mul(Atom(2), Atom(3)))
        self.assertEqual(evaluate(shared), 12)
        self.assertEqual(evaluate(separate), 12)
        self.assertEqual({shared: 12}[separate], 12)
        self.assertNotEqual(shared, Mul(pair, pair))
        self.assertEqual(formula(shared), "(2 × 3) + (2 × 3)")

    def test_zero_one_and_sign(self):
        self.assertEqual(compose(0, EN), Atom(0))
        self.assertEqual(compose(10, JA), Mul(Atom(1), Atom(10)))
        self.assertEqual(compose(-10, ES), Neg(Mul(Atom(1), Atom(10))))
        self.assertEqual(formula(compose(-12, EN)), "−((1 × 10) + 2)")

    def test_subtrees_are_lexicon_keys(self):
        eleven = Add(Mul(Atom(1), Atom(10)), Atom(1))
        self.assertEqual({eleven: "eleven"}[compose(11, EN)], "eleven")
        for lang, lexemes in [("en", ("eleven",)), ("es", ("once",)),
                              ("ja", ("じゅう", "いち"))]:
            result = analyse(eleven, lang)
            self.assertIs(result.tree, eleven)
            self.assertEqual(result.lexemes, lexemes)

    def test_distinct_factorisations(self):
        x = compose(21, EN)
        western = Add(Mul(x, Atom(1000)), x)
        eastern = Add(Mul(Atom(2), Atom(10_000)), Add(Mul(Atom(1), Atom(1000)), x))
        self.assertEqual(compose(21_021, EN), western)
        self.assertEqual(compose(21_021, ES), western)
        self.assertNotEqual(western, eastern)
        self.assertEqual(regroup(western, JA), eastern)
        self.assertEqual(evaluate(eastern), 21_021)
        self.assertEqual(spell(western, "en"), "twenty-one thousand and twenty-one")
        self.assertEqual(spell(western, "es"), "veintiún mil veintiuno")
        self.assertEqual(spell(eastern, "ja"), "にまんせんにじゅういち")
        self.assertEqual(spell(eastern, "ja", kanji=True), "二万千二十一")

    def test_explicit_regrouping_required(self):
        with self.assertRaisesRegex(ValueError, "regroup"):
            spell(compose(21_021, EN), "ja")
        other = Add(Atom(7), Atom(4))
        self.assertEqual(evaluate(other), 11)
        self.assertEqual(spell(regroup(other, ES), "es"), "once")
        with self.assertRaises(ValueError):
            spell(other, "en")

    def test_semantics_at_boundaries_and_random_values(self):
        rng = random.Random(2026)
        samples = [rng.randrange(1 - 10**16, 10**16) for _ in range(250)]
        samples.extend(10**i + d for i in range(16) for d in (-1, 0, 1))
        for n in samples:
            tree = compose(n, EN)
            for inventory in (EN, ES, ES_MILLARDO, JA):
                converted = regroup(tree, inventory)
                self.assertEqual(evaluate(converted), n)
                self.assertEqual(regroup(converted, EN), tree)

    def test_invalid_inputs(self):
        for x in (1.5, False, True, None, "12"):
            with self.assertRaises(TypeError):
                compose(x, EN)
            with self.assertRaises(TypeError):
                spell(x, "es")
        for units in ((), (100,), (0, 10), (10, 99), (10, -1)):
            with self.assertRaises(ValueError):
                compose(12, units)
        with self.assertRaises(ValueError):
            Atom(-2)
        with self.assertRaises(ValueError):
            spell(1, "unknown")
        with self.assertRaises(TypeError):
            spell(1, "es", ordinal=True)
        for n in (10**16, -10**16):
            with self.assertRaises(ValueError):
                spell(n, "ja")


class EnglishLexicalisation(unittest.TestCase):
    def test_select_whole_lexemes_before_their_parts(self):
        for n, lemma in [(0, "zero"), (11, "eleven"), (15, "fifteen"), (20, "twenty")]:
            self.assertEqual(english.lexicalise(compose(n, EN)), english.Lexeme(lemma))

    def test_phrase_structure_and_sign(self):
        lex = english.Lexeme
        expected = english.NegativePhrase(
            lex("negative"),
            english.NumeralPhrase(
                pre_head=lex("one"),
                head=lex("thousand"),
                post_head=english.NumeralPhrase(
                    pre_head=lex("five"),
                    head=lex("hundred"),
                    post_head=english.TensCompound(lex("twenty"), lex("one")),
                ),
            ),
        )
        result = analyse(-1521, "en", ordinal=True)
        self.assertEqual(result.lexical_tree, expected)
        self.assertEqual(result.tree, compose(-1521, EN))
        self.assertEqual(result.text, "negative one thousand five hundred and twenty-first")

    def test_factorisation_changes_the_head(self):
        tree = compose(1500, EN)
        thousands = english.lexicalise(tree)
        hundreds = english.lexicalise(as_hundreds(tree))
        self.assertEqual(thousands.head, english.Lexeme("thousand"))
        self.assertEqual(thousands.post_head.head, english.Lexeme("hundred"))
        self.assertEqual(hundreds, english.NumeralPhrase(
            english.Lexeme("fifteen"), english.Lexeme("hundred")))

    def test_one_tree_supports_both_orders_and_the_ordinal(self):
        tree = english.lexicalise(compose(21, EN))
        twenty, one = english.Lexeme("twenty"), english.Lexeme("one")
        self.assertEqual(tree, english.TensCompound(twenty, one))
        self.assertEqual(english.linearise(tree), (twenty, one))
        self.assertEqual(english.linearise(tree, inverted=True),
                         (one, english.Lexeme("and"), twenty))
        for options in ({}, {"inverted": True}, {"ordinal": True}):
            self.assertEqual(analyse(21, "en", **options).lexical_tree, tree)

    def test_inflection_precedes_orthography(self):
        tree = english.lexicalise(compose(21_021, EN))
        lexemes = english.linearise(tree)
        forms = english.inflect(lexemes, ordinal=True)
        self.assertEqual(tuple(w.lexeme for w in forms), lexemes)
        self.assertEqual(tuple(w.form for w in forms),
                         ("twenty", "one", "thousand", "and", "twenty", "first"))
        self.assertEqual(english.orthography(forms), "twenty-one thousand and twenty-first")
        self.assertEqual(english.orthography(english.inflect(lexemes)),
                         "twenty-one thousand and twenty-one")


class English(unittest.TestCase):
    def test_hundreds_rewrite_changes_the_reading(self):
        first = compose(1500, EN)
        second = as_hundreds(first)
        self.assertEqual(second, Mul(compose(15, EN), Atom(100)))
        self.assertNotEqual(first, second)
        self.assertEqual(evaluate(first), evaluate(second))
        self.assertEqual(spell(first, "en"), "one thousand five hundred")
        self.assertEqual(spell(second, "en"), "fifteen hundred")
        self.assertEqual(spell(as_hundreds(compose(-1905, EN)), "en"),
                         "negative nineteen hundred and five")
        for n in (999, 10_000):
            with self.assertRaises(ValueError):
                as_hundreds(compose(n, EN))

    def test_ordinals(self):
        for n, expected in [(0, "zeroth"), (5, "fifth"), (12, "twelfth"),
                            (21, "twenty-first"), (80, "eightieth"),
                            (200, "two hundredth"), (201, "two hundred and first"),
                            (21_000, "twenty-one thousandth"),
                            (-102, "negative one hundred and second")]:
            self.assertEqual(spell(n, "en", ordinal=True), expected)
        self.assertIn("one → first", analyse(21, "en", ordinal=True).explain())

    def test_linearisation(self):
        self.assertEqual(spell(21, "en", inverted=True), "one and twenty")
        self.assertEqual(spell(1_000_001, "en"), "one million and one")
        self.assertEqual(spell(1_234, "en"), "one thousand two hundred and thirty-four")
        with self.assertRaises(ValueError):
            spell(21, "en", inverted=True, ordinal=True)

    def test_writer_agrees_with_english_grammar(self):
        writer = Writer(two_part_strategy=Writer.tens_first)
        for n in range(1000):
            self.assertEqual(spell(n, "en"), writer.cardinal(n), n)


class SpanishLexicalisation(unittest.TestCase):
    def test_match_whole_lexemes_before_their_parts(self):
        for n, lemma in [(11, "once"), (21, "veintiuno"), (100, "ciento"), (500, "quinientos")]:
            self.assertEqual(spanish.lexicalise(compose(n, ES)), spanish.Lexeme(lemma))

    def test_bare_mil_and_lexical_hundreds(self):
        lex = spanish.Lexeme
        expected = spanish.NegativePhrase(
            lex("menos"),
            spanish.NumeralPhrase(
                pre_head=None,
                head=lex("mil"),
                post_head=spanish.NumeralPhrase(
                    pre_head=None,
                    head=lex("quinientos"),
                    post_head=spanish.TensCompound(lex("treinta"), lex("uno")),
                ),
            ),
        )
        result = analyse(-1531, "es", gender="feminine")
        self.assertEqual(result.tree, compose(-1531, ES))
        self.assertEqual(result.lexical_tree, expected)
        self.assertEqual(result.lexemes, ("menos", "mil", "quinientos", "treinta", "y", "uno"))
        self.assertEqual(result.text, "menos mil quinientas treinta y una")

    def test_agreement_is_local_to_each_occurrence(self):
        tree = spanish.lexicalise(compose(21_021, ES))
        self.assertEqual(tree.pre_head, tree.post_head)
        self.assertEqual(tree.head, spanish.Lexeme("mil"))
        for gender, expected in [("standalone", "veintiún mil veintiuno"),
                                 ("masculine", "veintiún mil veintiún"),
                                 ("feminine", "veintiuna mil veintiuna")]:
            result = analyse(21_021, "es", gender=gender)
            self.assertEqual(result.lexical_tree, tree)
            items = spanish.linearise(tree, gender=gender)
            forms = spanish.inflect(items)
            self.assertEqual(tuple(w.lexeme for w in forms), tuple(i.lexeme for i in items))
            self.assertEqual(spanish.orthography(forms), expected)
            self.assertEqual(result.text, expected)

    def test_exact_hundred_depends_on_its_own_post_head(self):
        tree = spanish.lexicalise(compose(100_101, ES))
        self.assertEqual(tree.pre_head, tree.post_head.head)
        forms = spanish.inflect(spanish.linearise(tree))
        self.assertEqual(tuple(w.form for w in forms), ("cien", "mil", "ciento", "uno"))

    def test_scale_noun_number_is_selected_after_lexicalisation(self):
        lex = spanish.Lexeme
        phrase = spanish.NumeralPhrase
        millions = analyse(10**9, "es")
        millardo = analyse(10**9, "es", millardo=True)
        self.assertEqual(millions.lexical_tree, phrase(phrase(None, lex("mil")), lex("millón")))
        self.assertEqual(millardo.lexical_tree, phrase(lex("uno"), lex("millardo")))
        self.assertEqual(millions.changes, ("millón → millones (plural scale noun)",))
        self.assertEqual(millardo.text, "un millardo")


class Spanish(unittest.TestCase):
    def test_apocope_does_not_leak(self):
        a = analyse(21_021, "es")
        self.assertEqual(a.lexemes, ("veintiuno", "mil", "veintiuno"))
        self.assertEqual(len(a.changes), 1)
        self.assertIn("veintiuno → veintiún", a.explain())
        self.assertEqual(spell(101_101, "es"), "ciento un mil ciento uno")
        self.assertEqual(spell(100_100, "es"), "cien mil cien")

    def test_agreement(self):
        self.assertEqual(spell(21, "es", gender="masculine"), "veintiún")
        self.assertEqual(spell(31, "es", gender="feminine"), "treinta y una")
        self.assertEqual(spell(221_521, "es", gender="feminine"),
                         "doscientas veintiuna mil quinientas veintiuna")
        self.assertEqual(spell(21_000_001, "es", gender="feminine"),
                         "veintiún millones una")
        with self.assertRaises(ValueError):
            spell(1, "es", gender="other")

    def test_scale_choice(self):
        x = compose(10**9, ES)
        y = regroup(x, ES_MILLARDO)
        self.assertNotEqual(x, y)
        self.assertEqual(spell(x, "es"), "mil millones")
        self.assertEqual(spell(y, "es", millardo=True), "un millardo")
        self.assertEqual(spell(2 * 10**9, "es", millardo=True), "dos millardos")
        self.assertEqual(spell(10**12, "es"), "un billón")
        self.assertEqual(spell(10**12, "en"), "one trillion")

    def test_spanish_converter_agrees_with_grammar(self):
        for n in [*range(1000), -21, 1000, 21000, 31001, 121000, 21000001, 123456789]:
            self.assertEqual(spell(n, "es"), spanish.cardinal(n), n)


class Japanese(unittest.TestCase):
    def test_shared_and_standalone_lexical_trees(self):
        for n, context in [(-3608, "number"), (10_001_000, "number"),
                           (20, "age"), (21, "age"), (14, "people")]:
            arithmetic = compose(n, JA)
            tree = japanese.lexicalise(arithmetic, context=context)
            standalone = analyse_japanese(n, context=context)
            self.assertEqual(tree, standalone.lexical_tree)
            self.assertEqual(japanese.linearise(tree), standalone.selection.words)
            for kanji in (False, True):
                result = analyse(arithmetic, "ja", context=context, kanji=kanji)
                self.assertIs(result.tree, arithmetic)
                self.assertEqual(result.lexical_tree, tree)
                self.assertEqual(result.text, standalone.kanji if kanji else standalone.hiragana)

    def test_underlying_and_surface_forms(self):
        a = analyse(3608, "ja")
        self.assertEqual(a.lexemes, ("さん", "せん", "ろく", "ひゃく", "はち"))
        self.assertEqual(a.kanji, "三千六百八")
        written = analyse(a.tree, "ja", kanji=True)
        self.assertEqual(written.hiragana, a.text)
        self.assertIn(a.text, written.explain())
        self.assertEqual(a.text, "さんぜんろっぴゃくはち")
        self.assertEqual(len(a.changes), 2)
        self.assertIn("ろく + ひゃく → ろっぴゃく", a.explain())

    def test_lexical_context(self):
        four = compose(4, JA)
        for name, expected in [("number", "よん"), ("things", "よっつ"),
                               ("people", "よにん"), ("age", "よんさい"),
                               ("hour", "よじ"), ("minute", "よんぷん"),
                               ("month", "しがつ"), ("day", "よっか")]:
            self.assertEqual(spell(four, "ja", context=name), expected)
        self.assertEqual(spell(20, "ja", context="age"), "はたち")
        self.assertEqual(spell(21, "ja", context="age"), "にじゅういっさい")
        with self.assertRaises(ValueError):
            spell(13, "ja", context="month")

    def test_japanese_converter_agrees_with_grammar(self):
        for n in [*range(1000), -1000, 88008800, 10**7, 10**12 + 8, 10**16 - 1]:
            a = analyse(n, "ja")
            standalone = analyse_japanese(n)
            self.assertEqual(a.text, standalone.hiragana)
            self.assertEqual(a.kanji, standalone.kanji)


class CommandLine(unittest.TestCase):
    def cli(self, *args):
        return subprocess.run([sys.executable, "-m", "numerals", *args],
                              cwd=Path(__file__).resolve().parents[2], text=True,
                              capture_output=True, check=False)

    def test_compare_and_explain(self):
        proc = self.cli("--explain", "21021")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        for form in ("twenty-one thousand and twenty-one", "veintiún mil veintiuno",
                     "二万千二十一", "にまんせんにじゅういち"):
            self.assertIn(form, proc.stdout)

    def test_single_language(self):
        for args, expected in [
            (("en", "--hundreds", "1500"), "fifteen hundred"),
            (("en", "--ordinal", "--hundreds", "1501"), "fifteen hundred and first"),
            (("en", "--inverted", "21"), "one and twenty"),
            (("es", "--millardo", "1000000000"), "un millardo"),
            (("ja", "--context", "age", "--kanji", "20"), "二十歳"),
            (("en", "--context", "pairs", "004405"), "oh oh forty-four oh five"),
            (("en", "--context", "year", "1901"), "nineteen oh one"),
            (("en", "--context", "digits", "01"), "oh one"),
            (("en", "--context", "things", "12"), "twelve"),
            (("en", "--context", "things", "--prefer-dozens", "6", "12", "13", "18", "24", "30"),
             "half a dozen\na dozen\nthirteen\na dozen and a half\ntwo dozen\ntwo and a half dozen"),
            (("en", "--context", "things", "--prefer-gross", "72", "144", "288"),
             "seventy-two\na gross\ntwo gross"),
            (("en", "--context", "things", "--prefer-score", "20", "60", "87"),
             "a score\nthree score\nfour score and seven"),
            (("en", "--context", "things", "--prefer-score", "--fuse-score", "87", "240"),
             "fourscore and seven\ntwelvescore"),
            (("en", "--context", "things", "--prefer-myriad", "10000", "20000"),
             "a myriad\ntwo myriads"),
            (("en", "--context", "things", "--prefer-halves", "2500"), "two and a half thousand"),
            (("en", "--prefer-halves", "6", "2500", "500000"),
             "six\ntwo and a half thousand\nhalf a million"),
            (("en", "--parse", "--context", "number", "two and a half thousand"),
             "2500 = (2 × 1000) + (1000 ÷ 2)"),
            (("en", "--parse", "--context", "things", "two dozen"), "24 = 2 × 12"),
            (("en", "--parse", "--context", "things", "a gross"), "144 = 1 × 144"),
            (("en", "--parse", "--context", "things", "four score and seven"), "87 = (4 × 20) + 7"),
            (("en", "--parse", "fourscore and seven"), "87 = (4 × 20) + 7"),
            (("es", "--gender", "feminine", "21"), "veintiuna"),
            (("ja", "--kanji", "-1_000"), "−千"),
        ]:
            proc = self.cli("-l", *args)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertEqual(proc.stdout.strip(), expected)

    def test_errors(self):
        for args in [("--kanji", "4"), ("-l", "en", "--gender", "feminine", "1"),
                     ("-l", "ja", "--context", "month", "30"), ("-1__000",),
                     ("-l", "ja", "--context", "pairs", "12"),
                     ("-l", "es", "--context", "number", "21"),
                     ("-l", "ja", "--hundreds", "1500"),
                     ("-l", "en", "--context", "year", "--prefer-dozens", "12"),
                     ("-l", "en", "--prefer-gross", "144"),
                     ("-l", "en", "--prefer-score", "20"),
                     ("-l", "en", "--context", "number", "--prefer-myriad", "10000"),
                     ("-l", "en", "--context", "things", "--prefer-gross", "--prefer-dozens", "144"),
                     ("-l", "en", "--context", "year", "--prefer-halves", "2500"),
                     ("-l", "en", "--millardo", "1000"),
                     ("--context", "number", "1"),
                     ("-l", "en", "--context", "year", "--hundreds", "1900")]:
            proc = self.cli(*args)
            self.assertEqual(proc.returncode, 2)
            self.assertNotIn("Traceback", proc.stderr)
