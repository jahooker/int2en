import unittest

from numerals.spanish import Scale, cardinal, spell


class SpanishNumbers(unittest.TestCase):
    def test_accents(self):
        for n, expected in [(16, 'dieciséis'), (22, 'veintidós'), (23, 'veintitrés'),
                            (26, 'veintiséis'), (116, 'ciento dieciséis'),
                            (22_023, 'veintidós mil veintitrés')]:
            with self.subTest(n=n):
                self.assertEqual(spell(n), expected)
                self.assertEqual(cardinal(n), expected)

    def test_apocopation(self):
        for n, expected in [
            (21, 'veintiuno'), (31, 'treinta y uno'), (100, 'cien'),
            (101, 'ciento uno'), (1000, 'mil'), (21_000, 'veintiún mil'),
            (31_000, 'treinta y un mil'), (101_000, 'ciento un mil'),
            (121_000, 'ciento veintiún mil'), (1_000_000, 'un millón'),
            (21_000_000, 'veintiún millones'), (31_000_001, 'treinta y un millones uno'),
        ]:
            with self.subTest(n=n):
                self.assertEqual(spell(n), expected)
                self.assertEqual(cardinal(n), expected)

    def test_scale_and_negative_form(self):
        class Millions(Scale):
            @classmethod
            def vocabulary(cls):
                units = super().vocabulary()
                del units[10**9]
                return units

        self.assertEqual(spell(10**9), "mil millones")
        self.assertEqual(spell(10**9, millardo=True), "un millardo")
        self.assertEqual(cardinal(10**9), "un millardo")
        self.assertEqual(cardinal(-10**9, scale=Millions), "menos mil millones")
        self.assertEqual(cardinal(-16, menos_or_negativo="negativo"), "dieciséis negativo")
