import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import unittest
from io import StringIO
from unittest.mock import patch
from core.sympy_adapter import simplify_from_truth_table
from core.parser import parse
from core.display import algebra_expression
from core.truth_table import generate_truth_table
from operations.boolean_algebra import boolean_algebra_steps, run_boolean_algebra


def _simplify(expr, vars_):
    p = parse(expr, vars_)
    t = generate_truth_table(p.ast, vars_)
    return simplify_from_truth_table(t), t


class TestSimplification(unittest.TestCase):

    def _assert_steps_equivalent(self, expression, variables):
        parsed = parse(expression, variables)
        steps = boolean_algebra_steps(parsed.ast)
        for _, step in steps:
            for index in range(1 << len(variables)):
                assignment = {
                    variable: (index >> (len(variables) - position - 1)) & 1
                    for position, variable in enumerate(variables)
                }
                self.assertEqual(
                    step.evaluate(assignment),
                    parsed.evaluate(assignment),
                    f"{expression}: {step}",
                )
        return steps

    def test_a_and_a_equals_a(self):
        result, table = _simplify("A AND A", ["A"])
        orig = table.output_values()
        p2 = parse(result.sop_expr if result.sop_expr not in ("0","1") else "A", ["A"])
        t2 = generate_truth_table(p2.ast, ["A"])
        self.assertEqual(orig, t2.output_values())

    def test_a_or_zero(self):
        p = parse("A OR 0", ["A"])
        t = generate_truth_table(p.ast, ["A"])
        self.assertEqual(t.output_values(), [0, 1])

    def test_a_and_not_a(self):
        p = parse("A AND NOT A", ["A"])
        t = generate_truth_table(p.ast, ["A"])
        self.assertEqual(t.output_values(), [0, 0])
        result = simplify_from_truth_table(t)
        self.assertEqual(result.sop_expr, "0")

    def test_consensus(self):
        p = parse("(A AND B) OR (A AND NOT B)", ["A", "B"])
        t = generate_truth_table(p.ast, ["A", "B"])
        result = simplify_from_truth_table(t)
        p2 = parse("A", ["A", "B"])
        t2 = generate_truth_table(p2.ast, ["A", "B"])
        self.assertEqual(t.output_values(), t2.output_values())

    def test_constant_false(self):
        p = parse("A AND NOT A", ["A", "B"])
        t = generate_truth_table(p.ast, ["A", "B"])
        result = simplify_from_truth_table(t)
        self.assertTrue(result.is_constant_false)

    def test_constant_true(self):
        p = parse("A OR NOT A", ["A", "B"])
        t = generate_truth_table(p.ast, ["A", "B"])
        result = simplify_from_truth_table(t)
        self.assertTrue(result.is_constant_true)

    def test_reference_function_equivalence(self):
        result, table = _simplify("(A AND B) OR NOT C", ["A", "B", "C"])
        from sympy import symbols
        from sympy.logic.boolalg import SOPform
        vars_ = table.variables
        sym_vars = symbols(" ".join(vars_))
        sop = SOPform(sym_vars, table.minterms)
        for assignment, expected in table.rows:
            sym_assign = {sym: assignment[name]
                          for sym, name in zip(sym_vars, vars_)}
            got = int(bool(sop.subs(sym_assign)))
            self.assertEqual(got, expected)

    def test_sop_and_pos_returned(self):
        result, _ = _simplify("A AND B", ["A", "B"])
        self.assertIsInstance(result.sop_expr, str)
        self.assertIsInstance(result.pos_expr, str)

    def test_boolean_algebra_steps_include_named_laws(self):
        parsed = parse("NOT (A AND B)", ["A", "B"])
        steps = boolean_algebra_steps(parsed.ast)
        self.assertTrue(any(law == "De Morgan's law" for law, _ in steps))

        parsed = parse("(A AND B) OR (A AND C)", ["A", "B", "C"])
        steps = boolean_algebra_steps(parsed.ast)
        self.assertTrue(any(law == "Distributive law" for law, _ in steps))

    def test_absorption_returns_absorbing_term(self):
        cases = [
            ("AB + ABC", ["A", "B", "C"], "AB"),
            ("ABC + AB", ["A", "B", "C"], "AB"),
            ("A + AB", ["A", "B"], "A"),
            ("(A OR B) AND ((A OR B) OR C)", ["A", "B", "C"], "(A OR B)"),
            ("A AND (A OR B)", ["A", "B"], "A"),
        ]
        for expression, variables, expected in cases:
            steps = self._assert_steps_equivalent(expression, variables)
            self.assertEqual(steps[0][0], "Absorption law")
            self.assertEqual(str(steps[0][1]), str(parse(expected, variables).ast))

    def test_rewrite_steps_preserve_truth_table(self):
        cases = [
            ("A + AB", ["A", "B"]),
            ("AB + ABC", ["A", "B", "C"]),
            ("(A OR B) AND ((A OR B) OR C)", ["A", "B", "C"]),
            ("(A AND B) OR (A AND C)", ["A", "B", "C"]),
            ("NOT NOT A", ["A"]),
        ]
        for expression, variables in cases:
            self._assert_steps_equivalent(expression, variables)

    def test_boolean_algebra_operation_prints_steps(self):
        _, table = _simplify("A OR B", ["A", "B"])
        output = StringIO()
        with patch("sys.stdout", output):
            run_boolean_algebra(table, "NOT (A AND B)")
        self.assertIn("Boolean algebra steps", output.getvalue())
        self.assertIn("De Morgan's law", output.getvalue())

    def test_boolean_algebra_steps_respect_hard_limit(self):
        parsed = parse("NOT NOT NOT NOT NOT A", ["A"])
        steps = boolean_algebra_steps(parsed.ast, max_steps=2)
        self.assertLessEqual(len(steps), 2)

    def test_display_uses_normalized_original_and_boolean_notation(self):
        _, table = _simplify("a and b", ["A", "B", "C"])
        output = StringIO()
        with patch("sys.stdout", output):
            run_boolean_algebra(table, "a and b")
        text = output.getvalue()
        self.assertIn("Original function:  F = A AND B", text)
        self.assertIn("Simplified (simplify_logic):   F = AB", text)
        self.assertIn("Already in simplest form.", text)

    def test_algebra_expression_parenthesizes_or_operand(self):
        self.assertEqual(
            algebra_expression(parse("(A OR B) AND C", ["A", "B", "C"]).ast),
            "(A + B)C",
        )

    def test_no_direct_law_message_is_explicit(self):
        _, table = _simplify("(A OR B) AND (C XOR D)", ["A", "B", "C", "D"])
        output = StringIO()
        with patch("sys.stdout", output):
            run_boolean_algebra(table, "(A OR B) AND (C XOR D)")
        self.assertIn(
            "No standard law applies directly; result from SymPy.",
            output.getvalue(),
        )


if __name__ == "__main__":
    unittest.main()
