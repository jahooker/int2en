import unittest

from int2en import Writer, minus, nwise_from_back


class EnglishNumbers(unittest.TestCase):
    def setUp(self):
        self.writer = Writer(two_part_strategy=Writer.tens_first)

    def test_bunches_preserve_leading_zeros(self):
        for digits, step, expected in [
            (1901, 2, 'nineteen oh one'),
            (191, 2, 'nineteen one'),
            (1000, 2, 'ten oh oh'),
            ('004405', 2, 'oh oh forty-four oh five'),
            ('004405', 1, 'oh oh four four oh five'),
            (0, 1, 'oh'),
        ]:
            with self.subTest(digits=digits, step=step):
                self.assertEqual(self.writer.bunched(digits, step=step), expected)

    def test_slice_spacing(self):
        for digits, expected in [('', ''), ('0', 'oh'), ('00', 'oh oh'),
                                 ('0044', 'oh oh forty-four')]:
            self.assertEqual(self.writer.writeslice(digits), expected)

    def test_group_alignment(self):
        self.assertEqual(self.writer.bunched(12345, start=1, step=2),
                         'one twenty-three forty-five')
        self.assertEqual(self.writer.bunched(12005, start=2, step=3),
                         'twelve oh oh five')
        self.assertEqual(list(nwise_from_back('12005', step=3)), ['12', '005'])

    def test_negative_sign_applies_once(self):
        self.assertEqual(self.writer.bunched(-123), 'negative one two three')
        self.assertEqual(self.writer.bunched(-1901, step=2), 'negative nineteen oh one')
        writer = Writer(two_part_strategy=Writer.tens_first, negative_strategy=minus)
        self.assertEqual(writer.bunched('-0012', step=2), 'minus oh oh twelve')
        self.assertEqual(writer.cardinal(-15), 'minus fifteen')

    def test_invalid_groups(self):
        for options in ({'step': 0}, {'step': -1}, {'start': -1}):
            with self.subTest(options=options), self.assertRaises(ValueError):
                self.writer.bunched(123, **options)
        for step in (0, -1):
            with self.assertRaises(ValueError):
                list(nwise_from_back('123', step=step))
        for digits in ('', '-', '12a', '1_2'):
            with self.subTest(digits=digits), self.assertRaises(ValueError):
                self.writer.bunched(digits, step=3)

    def test_digitwise_compatibility(self):
        self.assertEqual(self.writer.digitwise(101), 'one zero one')
        self.assertEqual(self.writer.digitwise(1234, 2), 'twelve thirty-four')

    def test_years(self):
        for year, expected in [
            (0, 'zero'), (99, 'ninety-nine'), (101, 'one oh one'),
            (1900, 'nineteen hundred'), (1901, 'nineteen oh one'),
            (2000, 'two thousand'), (2026, 'twenty twenty-six'),
        ]:
            self.assertEqual(self.writer.yearlike(year), expected, year)

    def test_ordinal_indicators(self):
        cases = {
            'st': [1, 21, 101, 1001],
            'nd': [2, 22, 102, 1002],
            'rd': [3, 23, 103, 1003],
            'th': [0, 4, 10, 11, 12, 13, 14, 111, 112, 113, 1011, 1012, 1013],
        }
        for suffix, numbers in cases.items():
            for n in numbers:
                self.assertEqual(self.writer.ordinal_indicator(n), suffix, n)
                self.assertEqual(self.writer.ordinal_indicator(-n), suffix, -n)
