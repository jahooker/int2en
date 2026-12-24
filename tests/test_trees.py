"""Grammatical constraints, structure-preserving maps and language-specific order."""

import doctest
import unittest
from dataclasses import FrozenInstanceError
from pathlib import Path
from typing import get_args

from numerals import Tree, english as en, japanese as ja, map_tree, parse, spanish as es, trees


class SharedTrees(unittest.TestCase):
    def test_recursive_mapping_preserves_language_and_roles(self):
        for grammar in (en, es, ja):
            for n in (0, 21, 100, -31_031, 21_021_021_021):
                with self.subTest(grammar=grammar.__name__, n=n):
                    original = grammar.analyse(n).lexical_tree
                    self.assertIsInstance(original, grammar.LexicalTree)
                    self.assertEqual(map_tree(lambda x: x, original), original)
                    wrapped = grammar.map_tree(lambda x: (x,), original)
                    self.assertEqual(map_tree(lambda pair: pair[0], wrapped), original)
                    self.assertEqual(map_tree(str, wrapped), map_tree(lambda x: str((x,)), original))
                    self.assertEqual(hash(original), hash(map_tree(lambda x: x, original)))

    def test_same_shared_roles_distinct_grammars(self):
        self.assertIn(str, get_args(Tree[str]))
        for grammar in (en, es, ja):
            self.assertIn(grammar.NumeralPhrase[str], get_args(grammar.Tree[str]))
            self.assertNotIn(grammar.NegativePhrase[str], get_args(grammar.Unsigned[str]))
            tree = grammar.analyse(-2_021).lexical_tree
            self.assertIsInstance(tree, trees.Signed)
            self.assertIsInstance(tree.complement, trees.Headed)
            transformed = grammar.map_tree(str, tree)
            self.assertIs(type(transformed), grammar.NegativePhrase)
            self.assertIs(type(transformed.complement), grammar.NumeralPhrase)
            with self.assertRaises(FrozenInstanceError):
                transformed.marker = "changed"
        self.assertNotEqual(en.TensCompound(2, 1), es.TensCompound(2, 1))

    def test_leaves_are_occurrences_and_absent_children_are_skipped(self):
        # Repeated lexemes still correspond to separate slots.
        tree = es.analyse(21_021).lexical_tree
        self.assertIs(tree.coefficient, tree.tail)
        positions = iter(range(3))
        self.assertEqual(map_tree(lambda _: next(positions), tree), es.NumeralPhrase(0, 1, 2))
        for grammar in (es, ja):
            bare = grammar.NumeralPhrase(None, "head")
            self.assertEqual(map_tree(str.upper, bare), grammar.NumeralPhrase(None, "HEAD"))
        for invalid in (None, tree):
            with self.assertRaises(TypeError):
                map_tree(lambda _: invalid, tree)

    def test_unsigned_slots_exclude_outer_constructions(self):
        for grammar in (en, es, ja):
            signed = grammar.NegativePhrase("-", "one")
            with self.assertRaises(TypeError):
                grammar.NegativePhrase("-", signed)
            with self.assertRaises(TypeError):
                grammar.NumeralPhrase(signed, "head")
            with self.assertRaises(TypeError):
                grammar.NumeralPhrase("one", "head", signed)
            with self.assertRaises(TypeError):
                grammar.NumeralPhrase("one", signed)
        with self.assertRaises(TypeError):
            en.NumeralPhrase(None, "hundred")
        with self.assertRaises(TypeError):
            es.NumeralPhrase(en.TensCompound(3, 1), "mil")
        with self.assertRaises(TypeError):
            ja.map_tree(str, es.NumeralPhrase(None, "mil"))
        with self.assertRaises(TypeError):
            es.TensCompound("treinta", es.NumeralPhrase(None, "mil"))

    def test_sequences_and_counters_have_different_domains(self):
        sequence = en.SequencePhrase(("oh", "one"))
        counter = ja.CounterPhrase("一", "歳")
        with self.assertRaises(ValueError):
            en.SequencePhrase(())
        with self.assertRaises(TypeError):
            en.SequencePhrase((en.NegativePhrase("negative", "one"),))
        with self.assertRaises(TypeError):
            en.NegativePhrase("negative", sequence)
        with self.assertRaises(TypeError):
            ja.CounterPhrase(ja.NegativePhrase("−", "一"), "歳")
        with self.assertRaises(TypeError):
            ja.CounterPhrase(counter, "人")
        with self.assertRaises(TypeError):
            ja.NegativePhrase("−", counter)
        with self.assertRaises(TypeError):
            ja.NumeralPhrase(counter, "十")


class RealisationOrder(unittest.TestCase):
    def test_english_groups_and_inversion(self):
        groups = en.analyse("1901", context="pairs").lexical_tree
        self.assertEqual(en.map_tree(lambda w: w.lemma, groups),
                         en.SequencePhrase(("nineteen", en.SequencePhrase(("oh", "one")))))
        tree = en.analyse(21).lexical_tree
        self.assertEqual(map_tree(lambda w: w.lemma, tree), en.TensCompound("twenty", "one"))
        self.assertEqual(en.linearise(tree, inverted=True), (tree.units, en.AND, tree.tens))
        for n, last in [(21, "first"), (21_000, "thousandth"), (21_021, "first")]:
            phrase = en.analyse(n).lexical_tree
            forms = en.inflect(en.linearise(phrase), ordinal=True)
            self.assertEqual(forms[-1].form, last)
            self.assertTrue(all(w.form == w.lexeme.lemma for w in forms[:-1]))
            self.assertEqual(en.orthography(forms), en.spell(n, ordinal=True))
        with self.assertRaises(ValueError):
            en.spell(21, inverted=True, ordinal=True)

    def test_spanish_agreement_precedes_mapping_and_order(self):
        tree = es.analyse(21_021_021_021).lexical_tree
        self.assertEqual(tree.coefficient, tree.tail)
        items = es.agree(tree, gender="feminine")
        self.assertEqual(items.coefficient.tail.gender, "masculine")
        self.assertEqual(items.tail.tail.gender, "feminine")
        self.assertTrue(items.head.plural)
        forms = es.inflect_tree(items)
        self.assertEqual(forms, map_tree(es.inflect_one, items))
        self.assertEqual(forms.head.reason, "plural scale noun")
        self.assertEqual(es.orthography(es.linearise_forms(forms.coefficient)), "veintiún mil veintiún")
        self.assertEqual(es.orthography(es.linearise_forms(forms.tail)), "veintiuna mil veintiuna")
        self.assertEqual(es.map_tree(lambda w: w.lexeme, forms), tree)
        self.assertEqual(es.spell(21_021_021_021, gender="feminine"),
                         "veintiún mil veintiún millones veintiuna mil veintiuna")

    def test_spanish_local_tail_and_ordered_views(self):
        items = es.agree(es.analyse(100_101).lexical_tree)
        self.assertFalse(items.coefficient.continuing)
        self.assertTrue(items.tail.head.continuing)
        self.assertEqual(es.inflect_tree(items).coefficient.form, "cien")
        for n in (-31_031, -1531, 100_101, 101_000_001, 10**9, 2 * 10**12):
            for expression in es.decompositions(n):
                for gender in es.GENDERS:
                    for marker in (es.MINUS, es.NEGATIVO):
                        tree = es.lexicalise(expression, negative=marker)
                        forms = es.inflect_tree(es.agree(tree, gender=gender))
                        self.assertEqual(es.linearise_forms(forms),
                                         es.inflect(es.linearise(tree, gender=gender)))
        phrase = es.analyse(-31, gender="feminine", menos_or_negativo="negativo")
        self.assertEqual(phrase.text, "treinta y una negativa")
        self.assertEqual(parse(phrase.text, "es"), phrase.tree)
        self.assertEqual(phrase.lexical_tree.complement, es.TensCompound(es.Lexeme("treinta"), es.ONE))

    def test_japanese_selection_notes_and_boundary_changes(self):
        people = ja.analyse(44, context="people").lexical_tree
        mapped = ja.map_tree(lambda w: w.kana, people)
        self.assertTrue(people.note)
        self.assertEqual(mapped.note, people.note)
        self.assertEqual(ja.linearise(mapped), ("よん", "じゅう", "よ", "にん"))
        self.assertEqual(mapped.words, ja.linearise(mapped))
        self.assertEqual(people.kanji, "四十四人")
        twenty = ja.analyse(20, context="age").lexical_tree
        self.assertEqual(map_tree(lambda w: w.kana, twenty), "はたち")
        tree = ja.analyse(21, context="age").lexical_tree
        self.assertIsInstance(tree, trees.Counted)
        self.assertEqual(ja.map_tree(lambda w: w.kanji, tree),
                         ja.CounterPhrase(ja.NumeralPhrase("二", "十", "一"), "歳"))
        words = ja.linearise(tree)
        self.assertEqual(words[-2:], (tree.numeral.tail, tree.counter))
        self.assertEqual(ja.realise(words[:-1]).hiragana, "にじゅういち")
        self.assertEqual(ja.realise(words).hiragana, "にじゅういっさい")


def load_tests(loader, tests, pattern):
    guide = Path(__file__).resolve().parents[1] / "docs" / "lexical-trees.md"
    tests.addTests(doctest.DocFileSuite(str(guide), module_relative=False, encoding="utf-8"))
    return tests
