import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import unittest
from io import StringIO
from unittest.mock import patch
from core.parser import parse
from core.truth_table import display_truth_table, generate_truth_table, TruthTable


def _build(expr, vars_):
    p = parse(expr, vars_)
    return generate_truth_table(p.ast, vars_)


class TestTruthTable(unittest.TestCase):

    def test_two_inputs_row_count(self):
        t = _build("A AND B", ["A", "B"])
        self.assertEqual(len(t.rows), 4)

    def test_three_inputs_row_count(self):
        t = _build("A OR B OR C", ["A", "B", "C"])
        self.assertEqual(len(t.rows), 8)

    def test_four_inputs_row_count(self):
        t = _build("A AND B AND C AND D", ["A", "B", "C", "D"])
        self.assertEqual(len(t.rows), 16)

    def test_five_inputs_row_count(self):
        t = _build("A AND B", ["A", "B", "C", "D", "E"])
        self.assertEqual(len(t.rows), 32)

    def test_binary_row_order(self):
        t = _build("A", ["A", "B"])
        assignments = [row[0] for row in t.rows]
        expected = [{"A": 0, "B": 0}, {"A": 0, "B": 1},
                    {"A": 1, "B": 0}, {"A": 1, "B": 1}]
        self.assertEqual(assignments, expected)

    def test_output_values_are_0_or_1(self):
        t = _build("A XOR B", ["A", "B"])
        for _, out in t.rows:
            self.assertIn(out, (0, 1))

    def test_and_outputs(self):
        t = _build("A AND B", ["A", "B"])
        self.assertEqual(t.output_values(), [0, 0, 0, 1])

    def test_or_outputs(self):
        t = _build("A OR B", ["A", "B"])
        self.assertEqual(t.output_values(), [0, 1, 1, 1])

    def test_not_output(self):
        t = _build("NOT A", ["A"])
        self.assertEqual(t.output_values(), [1, 0])

    def test_constant_false(self):
        t = _build("A AND NOT A", ["A", "B"])
        self.assertEqual(t.minterms, [])

    def test_constant_true(self):
        t = _build("A OR NOT A", ["A", "B"])
        self.assertEqual(t.maxterms, [])

    def test_unused_variable(self):
        t = _build("A", ["A", "B"])
        self.assertEqual(len(t.rows), 4)

    def test_reference_function(self):
        t = _build("(A AND B) OR NOT C", ["A", "B", "C"])
        self.assertEqual(t.output_values(), [1, 0, 1, 0, 1, 0, 1, 1])

    def test_minterms_reference(self):
        t = _build("(A AND B) OR NOT C", ["A", "B", "C"])
        self.assertEqual(t.minterms, [0, 2, 4, 6, 7])

    def test_maxterms_reference(self):
        t = _build("(A AND B) OR NOT C", ["A", "B", "C"])
        self.assertEqual(t.maxterms, [1, 3, 5])

    def test_xor_outputs(self):
        t = _build("A XOR B", ["A", "B"])
        self.assertEqual(t.output_values(), [0, 1, 1, 0])

    def test_nand_outputs(self):
        t = _build("A NAND B", ["A", "B"])
        self.assertEqual(t.output_values(), [1, 1, 1, 0])

    def test_nor_outputs(self):
        t = _build("A NOR B", ["A", "B"])
        self.assertEqual(t.output_values(), [1, 0, 0, 0])

    def test_output_header_does_not_collide_with_variable_f(self):
        t = _build("F", ["A", "B", "C", "D", "E", "F"])
        output = StringIO()
        with patch("sys.stdout", output):
            display_truth_table(t)
        header = output.getvalue().splitlines()[1]
        self.assertEqual(header, "A B C D E F | Out")


if __name__ == "__main__":
    unittest.main()
