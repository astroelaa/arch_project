import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import unittest
from unittest.mock import patch
from io import StringIO

from core.parser import parse
from core.truth_table import generate_truth_table
from ui.menu_controller import run_menu_loop


def _setup(expr="A AND B", vars_=None):
    if vars_ is None:
        vars_ = ["A", "B"]
    p = parse(expr, vars_)
    t = generate_truth_table(p.ast, vars_)
    return p, t


class TestMenuIntegration(unittest.TestCase):

    def _run_with_inputs(self, inputs):
        p, t = _setup()
        buf = StringIO()
        with patch("builtins.input", side_effect=inputs):
            with patch("sys.stdout", buf):
                run_menu_loop(p, t)
        return buf.getvalue()

    def test_exit_immediately(self):
        out = self._run_with_inputs(["5"])
        self.assertIn("Goodbye", out)

    def test_kmap_then_exit(self):
        out = self._run_with_inputs(["1", "", "5"])
        self.assertIn("KARNAUGH MAP", out)
        self.assertIn("Goodbye", out)

    def test_boolean_algebra_then_exit(self):
        out = self._run_with_inputs(["2", "", "5"])
        self.assertIn("BOOLEAN ALGEBRA", out)
        self.assertIn("Goodbye", out)

    def test_circuit_then_exit(self):
        out = self._run_with_inputs(["3", "", "5"])
        self.assertIn("LOGIC CIRCUIT", out)
        self.assertIn("Goodbye", out)

    def test_decoder_then_exit(self):
        out = self._run_with_inputs(["4", "", "5"])
        self.assertIn("DECODER", out)
        self.assertIn("Goodbye", out)

    def test_invalid_choice_then_exit(self):
        out = self._run_with_inputs(["7", "abc", "5"])
        self.assertIn("ERROR", out)
        self.assertIn("Goodbye", out)

    def test_new_function_returns_true(self):
        p, t = _setup()
        with patch("builtins.input", side_effect=["6"]):
            with patch("sys.stdout", new_callable=StringIO):
                self.assertTrue(run_menu_loop(p, t))

    def test_exit_returns_false(self):
        p, t = _setup()
        with patch("builtins.input", side_effect=["5"]):
            with patch("sys.stdout", new_callable=StringIO):
                self.assertFalse(run_menu_loop(p, t))

    def test_menu_returns_after_each_operation(self):
        out = self._run_with_inputs(["1", "", "2", "", "3", "", "4", "", "5"])
        self.assertIn("KARNAUGH MAP", out)
        self.assertIn("BOOLEAN ALGEBRA", out)
        self.assertIn("LOGIC CIRCUIT", out)
        self.assertIn("DECODER", out)
        self.assertIn("Goodbye", out)

    def test_same_table_preserved(self):
        p, t = _setup("(A AND B) OR NOT C", ["A", "B", "C"])
        original_minterms = list(t.minterms)
        buf = StringIO()
        with patch("builtins.input", side_effect=["1", "", "2", "", "5"]):
            with patch("sys.stdout", buf):
                run_menu_loop(p, t)
        self.assertEqual(t.minterms, original_minterms)

    def test_does_not_exit_on_recoverable_error(self):
        out = self._run_with_inputs(["0", "7", "abc", "5"])
        self.assertIn("Goodbye", out)

    @patch("ui.menu_controller.run_kmap", side_effect=RuntimeError("test failure"))
    def test_operation_error_returns_to_menu(self, _mock_run_kmap):
        out = self._run_with_inputs(["1", "", "5"])
        self.assertIn("Operation failed", out)
        self.assertIn("Goodbye", out)

if __name__ == "__main__":
    unittest.main()
