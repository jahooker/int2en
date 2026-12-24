import unittest

from int2es import int2es


class SpanishNumbers(unittest.TestCase):
    def test_accents(self):
        for n, expected in [(16, 'dieciséis'), (22, 'veintidós'), (23, 'veintitrés'),
                            (26, 'veintiséis'), (116, 'ciento dieciséis'),
                            (22_023, 'veintidós mil veintitrés')]:
            with self.subTest(n=n):
                self.assertEqual(int2es(n), expected)

    def test_apocopation(self):
        for n, expected in [
            (21, 'veintiuno'), (31, 'treinta y uno'), (100, 'cien'),
            (101, 'ciento uno'), (1000, 'mil'), (21_000, 'veintiún mil'),
            (31_000, 'treinta y un mil'), (101_000, 'ciento un mil'),
            (121_000, 'ciento veintiún mil'), (1_000_000, 'un millón'),
            (21_000_000, 'veintiún millones'), (31_000_001, 'treinta y un millones uno'),
        ]:
            with self.subTest(n=n):
                self.assertEqual(int2es(n), expected)
