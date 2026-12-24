"""Compare the Spanish experiment with the flat grammar at both intermediate stages."""

import random
import unittest
from dataclasses import FrozenInstanceError

from experiments import spanish_trees as trees
from numerals import english, japanese, spanish as es


def lexical(n, *, millardo=False, negative=es.MINUS):
    return es.lexicalise(next(es.decompositions(n, millardo=millardo)), negative=negative)


class Agreement(unittest.TestCase):
    def test_same_lexeme_in_two_roles(self):
        tree = lexical(21_021)
        self.assertIs(tree.coefficient, tree.tail)
        self.assertIsInstance(tree, es.LexicalTree)
        self.assertIsInstance(tree, es.UnsignedNumeral)
        for gender, left, first, last in [
            ("standalone", "masculine", "veintiún", "veintiuno"),
            ("masculine", "masculine", "veintiún", "veintiún"),
            ("feminine", "feminine", "veintiuna", "veintiuna"),
        ]:
            with self.subTest(gender=gender):
                items = trees.agree(tree, gender=gender)
                self.assertEqual(items, es.NumeralPhrase(
                    es.Occurrence(tree.coefficient, left), es.Occurrence(es.MIL),
                    es.Occurrence(tree.tail, gender)))
                words = trees.inflect(items)
                self.assertEqual(words.coefficient.form, first)
                self.assertEqual(words.tail.form, last)
                self.assertEqual(es.orthography(trees.linearise(words)), f"{first} mil {last}")
        with self.assertRaises(FrozenInstanceError):
            items.head = None
        with self.assertRaises(ValueError):
            trees.agree(tree, gender="other")

    def test_agreement_scope_with_identical_subtrees(self):
        tree = lexical(21_021_021_021)
        self.assertEqual(tree.coefficient, tree.tail)
        items = trees.agree(tree, gender="feminine")
        self.assertEqual(items.coefficient.coefficient.gender, "masculine")
        self.assertEqual(items.coefficient.tail.gender, "masculine")
        self.assertEqual(items.tail.coefficient.gender, "feminine")
        self.assertEqual(items.tail.tail.gender, "feminine")
        self.assertTrue(items.head.plural)
        self.assertEqual(es.orthography(trees.linearise(trees.inflect(items))),
                         "veintiún mil veintiún millones veintiuna mil veintiuna")
        trace = list(trees.explain(items))
        self.assertIn("coefficient.head mil within head millón", trace[0])
        self.assertIn("tail.head mil within outer context", trace[4])
        self.assertIn("tail.tail  veintiuno  feminine  (outer context)", trace)

    def test_hundreds_inherit_the_local_gender(self):
        items = trees.agree(lexical(221_021_221_021), gender="feminine")
        forms = trees.inflect(items)
        self.assertEqual(forms.coefficient.coefficient.head.form, "doscientos")
        self.assertEqual(forms.tail.coefficient.head.form, "doscientas")
        self.assertIsNone(forms.tail.coefficient.coefficient)

    def test_only_a_local_tail_makes_ciento_continue(self):
        items = trees.agree(lexical(100_101))
        self.assertEqual(items.coefficient.lexeme, items.tail.head.lexeme)
        self.assertFalse(items.coefficient.continuing)
        self.assertTrue(items.tail.head.continuing)
        forms = trees.inflect(items)
        self.assertEqual(forms.coefficient.reason, "exact hundred")
        self.assertEqual(forms.tail.head.reason, "")
        self.assertEqual(es.orthography(trees.linearise(forms)), "cien mil ciento uno")
        for n, text in [(100, "cien"), (101_100, "ciento un mil cien"),
                        (100_000_100, "cien millones cien")]:
            words = trees.inflect(trees.agree(lexical(n)))
            self.assertEqual(es.orthography(trees.linearise(words)), text)

    def test_whole_coefficient_selects_scale_number(self):
        for n, millardo, plural, text in [
            (2_000, False, False, "dos mil"),
            (10**6, False, False, "un millón"),
            (21 * 10**6, False, True, "veintiún millones"),
            (101 * 10**6, False, True, "ciento un millones"),
            (10**9, False, True, "mil millones"),
            (10**9, True, False, "un millardo"),
            (2 * 10**9, True, True, "dos millardos"),
            (2 * 10**12, False, True, "dos billones"),
        ]:
            with self.subTest(n=n, millardo=millardo):
                items = trees.agree(lexical(n, millardo=millardo))
                self.assertEqual(items.head.plural, plural)
                forms = trees.inflect(items)
                self.assertEqual(forms.head.reason, "plural scale noun" if plural else "")
                self.assertEqual(es.orthography(trees.linearise(forms)), text)

    def test_ordering_supplies_y_and_places_the_sign(self):
        for marker, text in [(es.MINUS, "menos mil treinta y una"),
                             (es.NEGATIVO, "mil treinta y una negativa")]:
            tree = lexical(-1031, negative=marker)
            words = trees.inflect(trees.agree(tree, gender="feminine"))
            self.assertEqual(words.marker.lexeme, marker)
            self.assertIsNone(words.complement.coefficient)
            self.assertIsInstance(words.complement.tail, es.TensCompound)
            self.assertEqual(words.complement.tail.units.form, "una")
            self.assertEqual(es.orthography(trees.linearise(words)), text)


class Parity(unittest.TestCase):
    def check_tree(self, tree, gender):
        flat = es.linearise(tree, gender=gender)
        items = trees.agree(tree, gender=gender)
        forms = trees.inflect(items)
        # Removing annotations must reconstruct the precise input at both stages.
        self.assertEqual(trees.map_tree(lambda item: item.lexeme, items), tree)
        self.assertEqual(trees.map_tree(lambda word: word.lexeme, forms), tree)
        self.assertEqual(tuple(trees.ordered(items, es.Occurrence(es.AND))), flat)
        self.assertEqual(trees.linearise(forms), es.inflect(flat))

    def test_small_numbers_and_scale_boundaries(self):
        values = set(range(1000)) | {21_021, 31_031, 100_101, 221_021_221_021, max(es.ES) * 10**6 - 1}
        for scale in es.SCALE:
            for q in (1, 2, 21, 100, 101):
                values.update((q * scale - 1, q * scale, q * scale + 1))
        for n in sorted(values):
            for expression in es.decompositions(n):
                for gender in es.GENDERS:
                    with self.subTest(n=n, gender=gender, expression=expression):
                        self.check_tree(es.lexicalise(expression), gender)

    def test_seeded_sample_across_supported_magnitudes(self):
        rng = random.Random(21_021)
        for i in range(1800):
            n = rng.randrange(10**rng.randrange(1, 79))
            tree = lexical(n if i % 2 else -n, millardo=rng.choice((True, False)),
                           negative=rng.choice((es.MINUS, es.NEGATIVO)))
            gender = rng.choice(es.GENDERS)
            with self.subTest(i=i, n=n, gender=gender):
                self.check_tree(tree, gender)

    def test_both_negative_orders(self):
        for n in (-1, -31, -100_101, -21_031_021_031):
            for marker in (es.MINUS, es.NEGATIVO):
                for gender in es.GENDERS:
                    with self.subTest(n=n, marker=marker, gender=gender):
                        self.check_tree(lexical(n, negative=marker), gender)


class OrderSensitiveRules(unittest.TestCase):
    def test_english_ordinal_targets_last_ordered_lexeme(self):
        tree = english.analyse(21).lexical_tree
        for inverted, target, form in [(False, tree.units, "first"), (True, tree.tens, "twentieth")]:
            words = english.linearise(tree, inverted=inverted)
            forms = english.inflect(words, ordinal=True)
            self.assertEqual(forms[-1], english.WordForm(target, form))
            self.assertTrue(all(w.form == w.lexeme.lemma for w in forms[:-1]))
        # Inversion above is a low-level probe, not a new Writer option.
        with self.assertRaises(ValueError):
            english.spell(21, inverted=True, ordinal=True)

    def test_japanese_age_crosses_a_phrase_boundary(self):
        twenty = japanese.analyse(20, context="age")
        self.assertIsInstance(twenty.lexical_tree, japanese.Lexeme)
        self.assertEqual(twenty.hiragana, "はたち")
        tree = japanese.analyse(21, context="age").lexical_tree
        words = japanese.linearise(tree)
        self.assertEqual(words[-2:], (tree.numeral.tail, tree.counter))
        surface = japanese.realise(words)
        self.assertEqual(surface.hiragana, "にじゅういっさい")
        self.assertEqual(surface.changes[0].index, len(words) - 2)
        self.assertEqual(japanese.realise(words[:-1]).hiragana, "にじゅういち")
