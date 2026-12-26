"""English phrases have independent numerical and written interpretations."""

import subprocess
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

from numerals import Atom, Mul, english, evaluate, prefer_hundreds, prefer_largest_unit
from numerals.english import (
    MINUS,
    NEGATIVE,
    Lexeme,
    LongScale,
    NegativePhrase,
    NumeralPhrase,
    SequencePhrase,
    TensCompound,
    Writer,
    denote,
    generate,
    interpret,
    realise,
)
from numerals.english.lexicon import ELEVEN, FIVE, HUNDRED, NIL, OH, ONE, THOUSAND, ZERO


class Independence(unittest.TestCase):
    def check_imports(self, script):
        proc = subprocess.run([sys.executable, "-E", "-S", "-B", "-c", script],
                              cwd=Path(__file__).resolve().parents[2], text=True, capture_output=True)
        self.assertEqual(proc.returncode, 0, proc.stderr)

    def test_writing_a_phrase_needs_no_arithmetic_or_parser(self):
        self.check_imports("""
import sys
from numerals.english import HalfPhrase, Lexeme, NumeralPhrase, realise
phrase = NumeralPhrase(Lexeme('fifteen'), Lexeme('hundred'))
assert realise(phrase) == 'fifteen hundred'
assert realise(HalfPhrase(Lexeme('score'))) == 'half a score'
for name in ('expressions', 'analysis', 'reading', 'generation', 'english.generation',
             'interpretation.english', 'writers.english', 'parsing', 'english.parsing'):
    assert 'numerals.' + name not in sys.modules, name
""")

    def test_interpretation_needs_no_spelling_or_parser(self):
        self.check_imports("""
import sys
from numerals.english import NumeralPhrase, denote
from numerals.english.lexicon import ELEVEN, HUNDRED
assert denote(NumeralPhrase(ELEVEN, HUNDRED)) == 1100
for name in ('english.realisation', 'english.generation', 'writers.english', 'parsing', 'english.parsing'):
    assert 'numerals.' + name not in sys.modules, name
""")

    def test_default_generation_and_spelling_do_not_build_expressions(self):
        with patch("numerals.interpretation.english._interpret", side_effect=AssertionError):
            self.assertEqual(next(generate(11)), ELEVEN)
            self.assertEqual(english.spell(1500), "one thousand five hundred")
            self.assertEqual(Writer(inverted=True).spell(121), "one hundred and one and twenty")


class Constituents(unittest.TestCase):
    def test_nil_shares_a_value_with_zero_but_has_its_own_pronunciation(self):
        self.assertNotEqual(NIL, ZERO)
        self.assertEqual(denote(NIL), 0)
        self.assertEqual(realise(NIL), "nil")
        self.assertEqual(english.syllable_count(NIL), 1)
        self.assertEqual(english.syllable_count(Lexeme("nil")), 1)
        self.assertEqual(english.syllable_count(NIL, overrides={"nil": 2}), 2)
        self.assertEqual(english.syllable_count(ZERO), 2)
        self.assertEqual(english.lexicalise(interpret(NIL)), ZERO)
        self.assertEqual(list(generate(0)), [ZERO])
        self.assertEqual(english.spell("0"), "oh")
        with self.assertRaises(ValueError):
            NumeralPhrase(ONE, NIL)
        with self.assertRaises(ValueError):
            realise(NIL, ordinal=True)

    def test_myriad_inflects_without_changing_the_lexeme(self):
        writer = Writer(preference=english.prefer_myriad, two_part_strategy=Writer.tens_first)
        result = writer.analyse(20_000, context="things")
        self.assertEqual(result.lexemes, ("two", "myriad"))
        self.assertEqual(result.text, "two myriads")
        self.assertEqual(result.changes, ("myriad → myriads (plural)",))
        self.assertEqual(english.syllable_count(result.lexical_tree), 4)
        self.assertEqual(realise(result.lexical_tree), result.text)
        with self.assertRaises(ValueError):
            realise(result.lexical_tree, ordinal=True)

    def test_score_takes_a_cardinal_remainder_with_and(self):
        phrase = NumeralPhrase(english.A, english.SCORE, ELEVEN)
        self.assertEqual(denote(phrase), 31)
        self.assertEqual(english.linearise(phrase), (english.A, english.SCORE, english.AND, ELEVEN))
        self.assertEqual(Writer(join_strategy=english.asyndeton).realise(phrase), "a score and eleven")
        with self.assertRaises(ValueError):
            realise(phrase, ordinal=True)
        for post_head in (ZERO, Lexeme("twenty"), NumeralPhrase(ONE, HUNDRED)):
            with self.assertRaises(ValueError):
                NumeralPhrase(english.A, english.SCORE, post_head)

    def test_a_gross_and_one_gross_share_an_interpretation(self):
        article, numeral = (p for p in generate(144, context="things") if p.head == english.GROSS)
        self.assertEqual(article, NumeralPhrase(english.A, english.GROSS))
        self.assertEqual(numeral, NumeralPhrase(ONE, english.GROSS))
        self.assertEqual([realise(article), realise(numeral)], ["a gross", "one gross"])
        self.assertEqual(interpret(article), Mul(Atom(1), Atom(144)))
        self.assertEqual(interpret(numeral), interpret(article))
        self.assertEqual(english.syllable_count(article), 2)
        with self.assertRaises(ValueError):
            NumeralPhrase(english.A, english.GROSS, ONE)
        with self.assertRaises(ValueError):
            realise(article, ordinal=True)

    def test_a_dozen_and_one_dozen_share_an_interpretation(self):
        ordinary, article, numeral = generate(12, context="things")
        self.assertEqual(ordinary, Lexeme("twelve"))
        self.assertEqual(article, NumeralPhrase(english.A, english.DOZEN))
        self.assertEqual(numeral, NumeralPhrase(ONE, english.DOZEN))
        self.assertEqual([realise(article), realise(numeral)], ["a dozen", "one dozen"])
        self.assertEqual(interpret(article), Mul(Atom(1), Atom(12)))
        self.assertEqual(interpret(article), interpret(numeral))
        self.assertEqual(english.lexicalise(interpret(article)), article)
        self.assertEqual(denote(article), 12)
        with self.assertRaises(ValueError):
            denote(english.A)
        with self.assertRaises(ValueError):
            NumeralPhrase(english.A, HUNDRED)
        with self.assertRaises(ValueError):
            realise(article, ordinal=True)

    def test_same_value_different_structures(self):
        ordinary = NumeralPhrase(ONE, THOUSAND, NumeralPhrase(FIVE, HUNDRED))
        hundreds = NumeralPhrase(Lexeme("fifteen"), HUNDRED)
        half = english.HalfPhrase(THOUSAND, ONE)
        self.assertEqual(list(generate(1500)), [ordinary, hundreds, half])
        self.assertEqual(denote(half), 1500)
        self.assertNotEqual(interpret(ordinary), interpret(hundreds))
        self.assertEqual(denote(ordinary), 1500)
        self.assertEqual(denote(hundreds), 1500)
        self.assertEqual(realise(ordinary), "one thousand five hundred")
        self.assertEqual(realise(hundreds), "fifteen hundred")
        writer = Writer(preference=prefer_hundreds)
        self.assertEqual(writer.analyse(1500).lexical_tree, hundreds)
        self.assertEqual(writer.realise(ordinary), "one thousand five hundred")

    def test_scale_is_an_interpretation_of_the_same_head(self):
        phrase = NumeralPhrase(ONE, Lexeme("billion"))
        self.assertEqual(denote(phrase), 10**9)
        self.assertEqual(denote(phrase, scale=LongScale), 10**12)
        self.assertEqual(next(generate(10**12, scale=LongScale)), phrase)
        self.assertEqual(realise(phrase), "one billion")

    def test_custom_scale_assigns_a_unique_meaning_to_a_head(self):
        class Custom(english.Scale):
            @classmethod
            def vocabulary(cls):
                return {100: "hundred", 1000: "grand"}

        class Ambiguous(english.Scale):
            @classmethod
            def vocabulary(cls):
                return {100: "grand", 1000: "grand"}

        phrase = next(generate(1000, scale=Custom))
        self.assertEqual(realise(phrase), "one grand")
        self.assertEqual(denote(phrase, scale=Custom), 1000)
        with self.assertRaisesRegex(ValueError, "ambiguous scale head"):
            denote(phrase, scale=Ambiguous)
        with self.assertRaisesRegex(ValueError, "ambiguous scale head"):
            list(generate(1000, scale=Ambiguous))
        with self.assertRaisesRegex(ValueError, "ambiguous scale head"):
            Writer(scale=Ambiguous).analyse(1000)
        with self.assertRaises(TypeError):
            denote(phrase, scale=Custom())
        with self.assertRaises(TypeError):
            list(generate(1, scale=Custom()))

    def test_generation_and_interpretation_share_one_scale_vocabulary(self):
        class Renamed(english.Scale):
            @classmethod
            def relevant_vocabulary(cls, n):
                if n >= 1000:
                    return {1000: "K"}
                return {100: "H" if n < 500 else "hundred"}

        for n, text in [(100, "one hundred"), (1100, "one thousand one hundred"),
                        (1500, "one thousand five hundred")]:
            phrase, *others = generate(n, scale=Renamed)
            self.assertEqual(others, [english.HalfPhrase(THOUSAND, ONE)] if n == 1500 else [])
            self.assertEqual(realise(phrase), text)
            self.assertEqual(denote(phrase, scale=Renamed), n)
            result = Writer(scale=Renamed).analyse(n)
            self.assertEqual(result.lexical_tree, phrase)
            self.assertEqual(result.tree, interpret(phrase, scale=Renamed))

    def test_hundred_remains_available_in_a_remainder_and_on_its_own(self):
        class Restricted(english.Scale):
            @classmethod
            def relevant_vocabulary(cls, n):
                return {} if n < 1000 else super().relevant_vocabulary(n)

        five_hundred, half_thousand = generate(500, scale=Restricted)
        ordinary, hundreds, mixed = generate(1500, scale=Restricted)
        self.assertEqual(half_thousand, english.HalfPhrase(THOUSAND))
        self.assertEqual(mixed, english.HalfPhrase(THOUSAND, ONE))
        self.assertEqual(ordinary.post_head, five_hundred)
        self.assertEqual(realise(ordinary), "one thousand five hundred")
        self.assertEqual(realise(hundreds), "fifteen hundred")
        for phrase in (ordinary, hundreds, mixed):
            self.assertEqual(denote(phrase, scale=Restricted), 1500)
        self.assertEqual(Writer(scale=Restricted).yearlike(1500), "fifteen hundred")

    def test_formatting_retains_an_explicit_sign_word(self):
        self.assertEqual(realise(NegativePhrase(NEGATIVE, ELEVEN)), "negative eleven")
        self.assertNotEqual(NEGATIVE, MINUS)
        phrase = NegativePhrase(MINUS, ELEVEN)
        for writer in (Writer(), Writer(two_part_strategy=Writer.tens_first)):
            self.assertEqual(writer.realise(phrase), "minus eleven")
            self.assertEqual(writer.spell(-11), "negative eleven")
        self.assertEqual(denote(phrase), -11)

    def test_word_order_and_inflection_preserve_structure(self):
        compound = TensCompound(Lexeme("twenty"), ONE)
        phrase = NegativePhrase(NEGATIVE, NumeralPhrase(ONE, HUNDRED, compound))
        self.assertEqual(realise(phrase), "negative one hundred and twenty-one")
        self.assertEqual(realise(phrase, inverted=True), "negative one hundred and one and twenty")
        self.assertEqual(realise(phrase, ordinal=True), "negative one hundred and twenty-first")
        self.assertEqual(denote(phrase), -121)
        with self.assertRaises(ValueError):
            realise(phrase, ordinal=True, inverted=True)

    def test_sequences_keep_group_boundaries_and_have_no_cardinal_denotation(self):
        phrase = SequencePhrase((Lexeme("nineteen"), SequencePhrase((OH, ONE))))
        self.assertEqual(realise(phrase), "nineteen oh one")
        self.assertEqual(realise(SequencePhrase((Lexeme("twenty"), ONE))), "twenty one")
        with self.assertRaises(ValueError):
            denote(phrase)
        with self.assertRaises(ValueError):
            realise(phrase, ordinal=True)

    def test_structural_and_semantic_errors_are_separate(self):
        with self.assertRaises(ValueError):
            TensCompound(ELEVEN, FIVE)
        with self.assertRaises(ValueError):
            NumeralPhrase(ZERO, HUNDRED)
        with self.assertRaises(ValueError):
            NumeralPhrase(ONE, FIVE)
        with self.assertRaises(ValueError):
            NegativePhrase(NEGATIVE, ZERO)
        phrase = NumeralPhrase(ONE, Lexeme("grand"))
        self.assertEqual(realise(phrase), "one grand")
        with self.assertRaisesRegex(ValueError, "unknown scale head"):
            denote(phrase)

    def test_writer_calls_the_supplied_lexeme_counter(self):
        seen = []

        def read(tree):
            seen.append(tree)
            if prefer_largest_unit(tree) == 1000:
                return Lexeme("short")
            return english.lexicalise(tree)

        writer = Writer(preference=english.FewestLexemes(read))
        self.assertEqual(writer.spell(1500), "one thousand five hundred")
        self.assertEqual(seen, list(english.decompositions(1500)))

    def test_default_choice_override_applies_to_spelling_and_analysis(self):
        class SmallFirst(Writer):
            @staticmethod
            def default_choice_function(scale, i):
                return min(scale.relevant_vocabulary(i).items())

        for scale in (english.Scale, english.ShortScale):
            writer = SmallFirst(scale=scale)
            self.assertEqual(writer.spell(1500), "fifteen hundred")
            self.assertEqual(writer.analyse(1500).text, "fifteen hundred")
            self.assertEqual(writer.lexicalise(1500).head, HUNDRED)
            self.assertEqual(writer.bunched("15001500", step=4), "fifteen hundred fifteen hundred")
            phrase = writer.lexicalise(1500, vocabulary_item_choice_function=Writer.default_choice_function)
            self.assertEqual(realise(phrase), "one thousand five hundred")

    def test_arithmetic_interface_projects_licensed_phrases(self):
        for n in (*range(101), -9999, -1501, 999, 1000, 2000, 2012, 9999, 10000, 21021, 10**42 - 1):
            with self.subTest(n=n):
                phrases = list(generate(n))
                self.assertEqual(len(phrases), 2 if 1000 <= abs(n) < 10000 else 1)
                trees = list(english.decompositions(n))
                self.assertEqual(list(map(interpret, phrases)), trees)
                for phrase, tree in zip(phrases, trees):
                    self.assertEqual(evaluate(tree), n)
                    self.assertEqual(english.lexicalise(tree), phrase)
                    self.assertEqual(english.spell(tree), realise(phrase))
