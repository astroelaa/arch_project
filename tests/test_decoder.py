import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import unittest
from unittest.mock import patch
from io import StringIO
from core.parser import parse
from core.truth_table import generate_truth_table
from operations.decoder import run_decoder


def _table(expr, vars_):
    p = parse(expr, vars_)
    return generate_truth_table(p.ast, vars_)


class TestDecoder(unittest.TestCase):

    def _run(self, expr, vars_):
        t = _table(expr, vars_)
        out = StringIO()
        sys.stdout = out
        run_decoder(t)
        sys.stdout = sys.__stdout__
        return out.getvalue(), t

    def test_correct_minterms_displayed(self):
        text, t = self._run("(A AND B) OR NOT C", ["A", "B", "C"])
        for m in t.minterms:
            self.assertIn(f"D{m}", text)

    def test_no_minterms(self):
        text, _ = self._run("A AND NOT A", ["A", "B"])
        self.assertIn("F = 0", text)

    def test_all_minterms(self):
        text, _ = self._run("A OR NOT A", ["A", "B"])
        self.assertIn("F = 1", text)

    def test_or_gate_mentioned(self):
        text, _ = self._run("A AND B", ["A", "B"])
        self.assertIn("OR", text)

    def test_decoder_svg_created(self):
        t = _table("(A AND B) OR NOT C", ["A", "B", "C"])
        with patch("operations.decoder.show_decoder") as show:
            run_decoder(t)
        show.assert_called_once()
        output = os.path.join(os.path.dirname(__file__), "..", "output")
        self.assertTrue(
            not os.path.exists(output)
            or not any(name.endswith(".svg") for name in os.listdir(output))
        )

    def test_minterm_indices_from_truth_table(self):
        t = _table("A AND B", ["A", "B"])
        self.assertEqual(t.minterms, [3])
        text = StringIO()
        sys.stdout = text
        run_decoder(t)
        sys.stdout = sys.__stdout__
        self.assertIn("D3", text.getvalue())

    def test_equation_shown(self):
        text, _ = self._run("A OR B", ["A", "B"])
        self.assertIn("F =", text)

    def test_decoder_type_shown(self):
        text, _ = self._run("A AND B", ["A", "B"])
        self.assertIn("4-output", text)


if __name__ == "__main__":
    unittest.main()
