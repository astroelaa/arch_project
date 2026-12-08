import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import unittest
from io import StringIO
from core.parser import parse
from core.truth_table import generate_truth_table
from operations.kmap import run_kmap, _gray_sequence


class TestKMap(unittest.TestCase):

    def _table(self, expr, vars_):
        p = parse(expr, vars_)
        return generate_truth_table(p.ast, vars_)

    def test_gray_sequence_1bit(self):
        self.assertEqual(_gray_sequence(1), [0, 1])

    def test_gray_sequence_2bit(self):
        self.assertEqual(_gray_sequence(2), [0, 1, 3, 2])

    def test_gray_adjacent(self):
        seq = _gray_sequence(2)
        for i in range(len(seq)):
            a = seq[i]
            b = seq[(i + 1) % len(seq)]
            self.assertEqual(bin(a ^ b).count("1"), 1)

    def test_kmap_runs_2var(self):
        t = self._table("A AND B", ["A", "B"])
        out = StringIO()
        sys.stdout = out
        run_kmap(t)
        sys.stdout = sys.__stdout__
        self.assertIn("K-Map", out.getvalue())

    def test_kmap_runs_3var(self):
        t = self._table("(A AND B) OR NOT C", ["A", "B", "C"])
        out = StringIO()
        sys.stdout = out
        run_kmap(t)
        sys.stdout = sys.__stdout__
        self.assertIn("Minimised SOP", out.getvalue())

    def test_kmap_runs_4var(self):
        t = self._table("A AND B AND C AND D", ["A", "B", "C", "D"])
        out = StringIO()
        sys.stdout = out
        run_kmap(t)
        sys.stdout = sys.__stdout__
        self.assertIn("K-Map", out.getvalue())

    def test_kmap_constant_false(self):
        t = self._table("A AND NOT A", ["A", "B"])
        out = StringIO()
        sys.stdout = out
        run_kmap(t)
        sys.stdout = sys.__stdout__
        self.assertIn("always FALSE", out.getvalue())

    def test_kmap_constant_true(self):
        t = self._table("A OR NOT A", ["A", "B"])
        out = StringIO()
        sys.stdout = out
        run_kmap(t)
        sys.stdout = sys.__stdout__
        self.assertIn("always TRUE", out.getvalue())

    def test_kmap_5var_sliced(self):
        t = self._table("A AND B", ["A", "B", "C", "D", "E"])
        out = StringIO()
        sys.stdout = out
        run_kmap(t)
        sys.stdout = sys.__stdout__
        self.assertIn("slice", out.getvalue().lower())

    def test_kmap_5var_slice_uses_high_bits_for_first_four_variables(self):
        t = self._table(
            "A AND NOT B AND NOT C AND NOT D AND NOT E",
            ["A", "B", "C", "D", "E"],
        )
        out = StringIO()
        sys.stdout = out
        run_kmap(t)
        sys.stdout = sys.__stdout__
        text = out.getvalue()
        e0 = text.index("[ E = 0 ]")
        e1 = text.index("[ E = 1 ]")
        e1_map = text[e1:text.index("-" * 50, e1)]
        e0_map = text[e0:text.index("-" * 50, e0)]
        self.assertIn("AB=10 |  1", e0_map)
        self.assertIn("AB=10 |  0", e1_map)

    def test_kmap_labels_groups_and_overlaps(self):
        t = self._table("(A OR B) AND (C XOR D)", ["A", "B", "C", "D"])
        out = StringIO()
        sys.stdout = out
        run_kmap(t)
        sys.stdout = sys.__stdout__
        text = out.getvalue()
        self.assertIn("G1", text)
        self.assertIn("covers", text)
        self.assertIn("[G2,G4]", text)


if __name__ == "__main__":
    unittest.main()
