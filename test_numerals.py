"""Algebraic invariants, independent examples, and legacy compatibility."""

import random
import subprocess
import sys
import unittest
from pathlib import Path

from int2en import Writer
from int2es import int2es
from int2ja import int2ja
from numerals import (EN, ES, ES_MILLARDO, JA, Add, Atom, Mul, Neg, analyse,
                      as_hundreds, compose, evaluate, formula, regroup, spell)


class Arithmetic(unittest.TestCase):
    def test_shared_subtrees_are_evaluated_once_per_call(self):
        class CountedInt(int):
            additions = 0

            def __add__(self, other):
                CountedInt.additions += 1
                return CountedInt(int(self) + int(other))

            def __hash__(self):
                raise AssertionError("evaluation must not hash the tree")

        tree = Atom(CountedInt(1))
        for _ in range(12):
            tree = Add(tree, tree)
        for call in (1, 2):
            self.assertEqual(evaluate(tree), 2**12)
            self.assertEqual(CountedInt.additions, 12 * call)

    def test_deep_composition_and_regrouping(self):
        depth = sys.getrecursionlimit() + 100
        n = -(10**depth + 7)
        tree = compose(n, (10,))
        self.assertEqual(evaluate(tree), n)
        self.assertEqual(evaluate(regroup(tree, EN)), n)
        self.assertEqual(evaluate(regroup(compose(n, EN), (10,))), n)

    def test_deep_explicit_tree(self):
        depth = sys.getrecursionlimit() + 100
        tree = Atom(1)
        for _ in range(depth):
            tree = Add(tree, Atom(1))
        self.assertEqual(evaluate(tree), depth + 1)
        self.assertEqual(spell(regroup(tree, EN), "en"), spell(depth + 1, "en"))
        with self.assertRaisesRegex(ValueError, "regroup"):
            spell(tree, "en")

    def test_deep_formula(self):
        depth = sys.getrecursionlimit() + 100
        tree = Atom(2)
        for _ in range(depth):
            tree = Mul(Atom(1), tree)
        self.assertEqual(formula(Neg(tree)), "−" + "(1 × " * depth + "2" + ")" * depth)

    def test_deep_tree_as_dictionary_key(self):
        depth = sys.getrecursionlimit() + 100
        n = -(10**depth + 7)
        tree = compose(n, (10,))
        copy = regroup(tree, (10,))
        self.assertEqual({tree: n}[copy], n)
        self.assertNotEqual(tree, compose(n - 1, (10,)))

    def test_structural_equality_ignores_sharing(self):
        pair = Mul(Atom(2), Atom(3))
        shared = Add(pair, pair)
        separate = Add(Mul(Atom(2), Atom(3)), Mul(Atom(2), Atom(3)))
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

    def test_legacy_lexicon(self):
        writer = Writer(two_part_strategy=Writer.tens_first)
        for n in range(1000):
            self.assertEqual(spell(n, "en"), writer.cardinal(n), n)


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

    def test_legacy_cardinals(self):
        for n in [*range(1000), -21, 1000, 21000, 31001, 121000, 21000001, 123456789]:
            self.assertEqual(spell(n, "es"), int2es(n), n)


class Japanese(unittest.TestCase):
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

    def test_legacy_adapter(self):
        for n in [*range(1000), -1000, 88008800, 10**7, 10**12 + 8, 10**16 - 1]:
            a = analyse(n, "ja")
            self.assertEqual(a.text, int2ja(n))
            self.assertEqual(a.kanji, int2ja(n, kanji=True))


class CommandLine(unittest.TestCase):
    def cli(self, *args):
        return subprocess.run([sys.executable, "-m", "numerals", *args],
                              cwd=Path(__file__).parent, text=True, capture_output=True)

    def test_compare_and_explain(self):
        proc = self.cli("--explain", "21021")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        for form in ("twenty-one thousand and twenty-one", "veintiún mil veintiuno",
                     "二万千二十一", "にまんせんにじゅういち"):
            self.assertIn(form, proc.stdout)

    def test_single_language(self):
        for args, expected in [
            (("en", "--hundreds", "1500"), "fifteen hundred"),
            (("es", "--gender", "feminine", "21"), "veintiuna"),
            (("ja", "--kanji", "-1_000"), "−千"),
        ]:
            proc = self.cli("-l", *args)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertEqual(proc.stdout.strip(), expected)

    def test_errors(self):
        for args in [("--kanji", "4"), ("-l", "en", "--gender", "feminine", "1"),
                     ("-l", "ja", "--context", "month", "30"), ("-1__000",)]:
            proc = self.cli(*args)
            self.assertEqual(proc.returncode, 2)
            self.assertNotIn("Traceback", proc.stderr)
