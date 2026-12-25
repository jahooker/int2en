"""Arithmetic scale positions and the words each writer assigns them."""

import unittest

from numerals import (
    ES_MILLARDO,
    compose,
    english,
    prefer_fewest_lexemes,
    prefer_largest_unit,
    scales,
    spanish,
)


class ScaleArithmetic(unittest.TestCase):
    def test_exponents(self):
        self.assertEqual([scales.ShortScale.illion(i) for i in (1, 2, 3)], [6, 9, 12])
        self.assertEqual([scales.LongScale.illion(i) for i in (1, 2, 3)], [6, 12, 18])
        self.assertEqual([scales.LongScale.illiard(i) for i in (1, 2, 3)], [9, 15, 21])

    def test_selection_keeps_language_specific_entries(self):
        self.assertEqual(english.Scale.relevant_vocabulary(999), {100: "hundred"})
        self.assertEqual(spanish.Scale.relevant_vocabulary(1000)[1000],
                         {spanish.SG: "mil", spanish.PL: "miles"})

    def test_same_long_scale_different_names(self):
        short = english.Writer(scale=english.ShortScale)
        long = english.Writer(scale=english.LongScale)
        es = spanish.Writer(scale=spanish.Scale)
        self.assertEqual(short.spell(10**12), "one trillion")
        self.assertEqual(long.spell(10**12), "one billion")
        self.assertEqual(es.spell(10**12), "un billón")
        self.assertEqual(long.spell(10**24), "one quadrillion")
        self.assertEqual(es.spell(2 * 10**24), "dos cuatrillones")
        self.assertEqual(long.spell(10**15), "one billiard")
        self.assertEqual(es.spell(10**15), "mil billones")

    def test_writers_require_a_scale_for_their_language(self):
        for writer, scale in [(english.Writer, spanish.Scale), (spanish.Writer, english.LongScale),
                              (english.Writer, scales.LongScale), (spanish.Writer, scales.LongScale)]:
            with self.subTest(writer=writer, scale=scale), self.assertRaises(TypeError):
                writer(scale=scale)


class SpanishScales(unittest.TestCase):
    def test_missing_unit_cannot_be_selected_or_supplied(self):
        class Millions(spanish.Scale):
            @classmethod
            def vocabulary(cls):
                units = super().vocabulary()
                del units[10**9]
                return units

        writer = spanish.Writer(scale=Millions, preference=prefer_largest_unit)
        self.assertEqual(writer.spell(10**9), "mil millones")
        with self.assertRaises(ValueError):
            writer.analyse(compose(10**9, ES_MILLARDO))
        with self.assertRaisesRegex(ValueError, "millardo"):
            spanish.Writer(scale=Millions, millardo=True).spell(10**9)
        self.assertEqual(spanish.Writer(millardo=True).spell(10**9), "un millardo")

    def test_custom_nouns_survive_ranking_and_inflection(self):
        class Extended(spanish.Scale):
            @classmethod
            def vocabulary(cls):
                return super().vocabulary() | {
                    10**15: {spanish.SG: "billardo", spanish.PL: "billardos"}
                }

        writer = spanish.Writer(scale=Extended, preference=prefer_fewest_lexemes("es"))
        self.assertEqual(writer.spell(10**15), "un billardo")
        n = 2 * 10**15 + 10**9 + 21
        result = writer.analyse(n, gender="feminine")
        self.assertEqual(result.text, "dos billardos mil millones veintiuna")
        self.assertEqual(result.value, n)
        self.assertEqual(writer.spell(result.tree, gender="feminine"), result.text)
        self.assertEqual(spanish.cardinal(2 * 10**15, scale=Extended), "dos billardos")
        self.assertEqual(spanish.spell(2 * 10**15), "dos mil billones")

    def test_required_units_cannot_disappear_from_the_grammar(self):
        class WithoutMil(spanish.Scale):
            @classmethod
            def vocabulary(cls):
                units = super().vocabulary()
                del units[1000]
                return units

        with self.assertRaisesRegex(ValueError, "mil"):
            spanish.Writer(scale=WithoutMil).spell(1001)
