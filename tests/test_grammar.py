"""The grammar supplies the phrases. Arithmetic interprets those phrases."""

import unittest

from numerals import parse_all, spanish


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
