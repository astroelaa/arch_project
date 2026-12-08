import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import unittest
from core.tokenizer import tokenize, TT
from core.parser import parse
from core.ast_nodes import VariableNode, ConstantNode, NotNode, BinaryNode
from errors import (
    TokenizerError, ParseError, UnknownVariableError,
    UnmatchedParenthesisError, MissingOperandError,
)


class TestTokenizer(unittest.TestCase):

    def _types(self, src):
        return [t.type for t in tokenize(src) if t.type != TT.EOF]

    def test_keywords_case_insensitive(self):
        self.assertEqual(self._types("a AND b"), [TT.IDENT, TT.AND, TT.IDENT])
        self.assertEqual(self._types("a and b"), [TT.IDENT, TT.AND, TT.IDENT])
        self.assertEqual(self._types("A Or B"), [TT.IDENT, TT.OR, TT.IDENT])

    def test_symbolic_operators(self):
        self.assertIn(TT.OR,  self._types("A + B"))
        self.assertIn(TT.AND, self._types("A & B"))
        self.assertIn(TT.AND, self._types("A * B"))
        self.assertIn(TT.XOR, self._types("A ^ B"))
        self.assertIn(TT.NOT, self._types("~A"))
        self.assertIn(TT.NOT, self._types("!A"))
        self.assertIn(TT.PRIME, self._types("A'"))

    def test_constants(self):
        self.assertEqual(self._types("0"), [TT.CONST])
        self.assertEqual(self._types("1"), [TT.CONST])

    def test_invalid_digit_raises(self):
        with self.assertRaises(TokenizerError):
            tokenize("A + 2")

    def test_invalid_char_raises(self):
        with self.assertRaises(TokenizerError):
            tokenize("A # B")

    def test_all_keywords(self):
        for kw in ("AND", "OR", "NOT", "XOR", "XNOR", "NAND", "NOR"):
            tokens = tokenize(kw)
            self.assertNotEqual(tokens[0].type, TT.IDENT)


class TestParser(unittest.TestCase):
    VARS = ["A", "B", "C"]

    def _parse(self, src, vars_=None):
        return parse(src, vars_ or self.VARS)

    def _eval(self, src, **kw):
        p = self._parse(src)
        return p.evaluate(kw if kw else {"A": 0, "B": 0, "C": 0})

    def test_and(self):
        self.assertEqual(self._eval("A AND B", A=1, B=1, C=0), 1)
        self.assertEqual(self._eval("A AND B", A=1, B=0, C=0), 0)

    def test_or(self):
        self.assertEqual(self._eval("A OR B", A=0, B=1, C=0), 1)
        self.assertEqual(self._eval("A OR B", A=0, B=0, C=0), 0)

    def test_not(self):
        self.assertEqual(self._eval("NOT A", A=0, B=0, C=0), 1)
        self.assertEqual(self._eval("NOT A", A=1, B=0, C=0), 0)

    def test_xor(self):
        self.assertEqual(self._eval("A XOR B", A=1, B=1, C=0), 0)
        self.assertEqual(self._eval("A XOR B", A=1, B=0, C=0), 1)

    def test_xnor(self):
        self.assertEqual(self._eval("A XNOR B", A=1, B=1, C=0), 1)
        self.assertEqual(self._eval("A XNOR B", A=1, B=0, C=0), 0)

    def test_nand(self):
        self.assertEqual(self._eval("A NAND B", A=1, B=1, C=0), 0)
        self.assertEqual(self._eval("A NAND B", A=1, B=0, C=0), 1)

    def test_nor(self):
        self.assertEqual(self._eval("A NOR B", A=0, B=0, C=0), 1)
        self.assertEqual(self._eval("A NOR B", A=0, B=1, C=0), 0)

    def test_parentheses(self):
        self.assertEqual(self._eval("(A OR B) AND C", A=1, B=0, C=1), 1)
        self.assertEqual(self._eval("(A OR B) AND C", A=0, B=0, C=1), 0)

    def test_nested_parens(self):
        self.assertEqual(self._eval("NOT (A OR (B AND C))", A=0, B=1, C=1), 0)
        self.assertEqual(self._eval("NOT (A OR (B AND C))", A=0, B=0, C=1), 1)

    def test_implicit_and(self):
        self.assertEqual(self._eval("A B", A=1, B=1, C=0), 1)
        self.assertEqual(self._eval("A B", A=1, B=0, C=0), 0)

    def test_adjacent_variables_without_spaces(self):
        self.assertEqual(self._eval("AB", A=1, B=1, C=0), 1)
        self.assertEqual(self._eval("ABC", A=1, B=1, C=1), 1)
        self.assertEqual(self._eval("ABC", A=1, B=1, C=0), 0)

    def test_postfix_prime(self):
        self.assertEqual(self._eval("A'", A=0, B=0, C=0), 1)
        self.assertEqual(self._eval("A'", A=1, B=0, C=0), 0)

    def test_double_prime(self):
        self.assertEqual(self._eval("A''", A=1, B=0, C=0), 1)

    def test_prime_on_multi_letter_product_applies_to_last_variable(self):
        cases = [
            ("AB'", ["A", "B"], [2]),
            ("A'B", ["A", "B"], [1]),
            ("ABC'", ["A", "B", "C"], [6]),
            ("A'B'C'", ["A", "B", "C"], [0]),
            ("(AB)'", ["A", "B"], [0, 1, 2]),
            ("AB'+A'B", ["A", "B"], [1, 2]),
            ("AB''", ["A", "B"], [3]),
        ]
        for expression, variables, expected in cases:
            parsed = parse(expression, variables)
            minterms = [
                index
                for index in range(1 << len(variables))
                if parsed.evaluate({
                    variable: (index >> (len(variables) - position - 1)) & 1
                    for position, variable in enumerate(variables)
                })
            ]
            self.assertEqual(minterms, expected, expression)

    def test_symbolic_or(self):
        self.assertEqual(self._eval("A + B", A=0, B=1, C=0), 1)

    def test_symbolic_and(self):
        self.assertEqual(self._eval("A & B", A=1, B=1, C=0), 1)

    def test_boolean_constant(self):
        p = parse("0", ["A"])
        self.assertEqual(p.evaluate({"A": 0}), 0)
        p = parse("1", ["A"])
        self.assertEqual(p.evaluate({"A": 1}), 1)

    def test_case_insensitive_vars(self):
        p = parse("a and b", ["A", "B"])
        self.assertEqual(p.evaluate({"A": 1, "B": 1}), 1)

    def test_precedence_not_before_and(self):
        self.assertEqual(self._eval("NOT A AND B", A=0, B=1, C=0), 1)
        self.assertEqual(self._eval("NOT A AND B", A=1, B=1, C=0), 0)

    def test_precedence_and_before_or(self):
        self.assertEqual(self._eval("A OR B AND C", A=0, B=1, C=1), 1)
        self.assertEqual(self._eval("A OR B AND C", A=0, B=1, C=0), 0)

    def test_unknown_variable_raises(self):
        with self.assertRaises(UnknownVariableError):
            parse("A AND Z", ["A", "B"])

    def test_unmatched_open_paren(self):
        with self.assertRaises((UnmatchedParenthesisError, ParseError)):
            parse("(A AND B", ["A", "B"])

    def test_unmatched_close_paren(self):
        with self.assertRaises((UnmatchedParenthesisError, ParseError)):
            parse("A AND B)", ["A", "B"])

    def test_missing_operand(self):
        with self.assertRaises((MissingOperandError, ParseError)):
            parse("A AND", ["A", "B"])

    def test_reference_expression(self):
        p = parse("(A AND B) OR NOT C", ["A", "B", "C"])
        expected = [1, 0, 1, 0, 1, 0, 1, 1]
        outputs = []
        for i in range(8):
            a = (i >> 2) & 1
            b = (i >> 1) & 1
            c = i & 1
            outputs.append(p.evaluate({"A": a, "B": b, "C": c}))
        self.assertEqual(outputs, expected)


if __name__ == "__main__":
    unittest.main()
