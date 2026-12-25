import re
import unittest
from pathlib import Path

from experiments.decompose10 import (
    Recursion,
    decompose_to_list,
    present_list,
    present_list_v2,
)


class Decomposition(unittest.TestCase):
    def test_tuple_round_trips(self):
        for model in (Recursion.LTR.InitLast, Recursion.LTR.HeadTail):
            for n in (0, 1, 10, 123, 1004, 9876543210):
                with self.subTest(model=model.__name__, n=n):
                    digits = decompose_to_list(n)
                    tree = model.decompose(n)
                    self.assertEqual(tree, model.from_list(digits))
                    self.assertTrue(model.isvalid(tree))
                    self.assertEqual(model.to_list(tree), digits)
                    self.assertEqual(model.present(tree), present_list(digits))
                    self.assertEqual(model.present_v2(tree), present_list_v2(digits))

    def test_malformed_tuples(self):
        for model in (Recursion.LTR.InitLast, Recursion.LTR.HeadTail):
            self.assertIs(model.isvalid((1, 2)), False)

    def test_documented_decompositions(self):
        text = (Path(__file__).resolve().parents[1] / 'docs' / 'english.md').read_text(encoding='utf-8')
        examples = re.findall(r'^```python\n(.*?)^```', text, re.MULTILINE | re.DOTALL)
        self.assertEqual(len(examples), 2)
        for index, source in enumerate(examples):
            namespace = {}
            # Execute the examples directly from the documentation.
            exec(source, namespace)  # noqa: S102
            decompose = namespace['decompose']
            for base in (0, 1):
                with self.assertRaises(ValueError):
                    decompose(0, base)
            for base in (2, 3, 10, 16):
                for n in (0, 10, -10, 255, -256):
                    with self.subTest(example=index, base=base, n=n):
                        digits = decompose(n, base)
                        self.assertTrue(all(abs(d) < base for d in digits))
                        self.assertEqual(sum(d * base**i for i, d in enumerate(digits)), n)
