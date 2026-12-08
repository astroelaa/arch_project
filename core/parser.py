from __future__ import annotations
from typing import List

from core.tokenizer import Token, TT, tokenize
from core.ast_nodes import ASTNode, VariableNode, ConstantNode, NotNode, BinaryNode
from errors import (
    ParseError,
    UnknownVariableError,
    UnmatchedParenthesisError,
    MissingOperandError,
)


class ParsedExpression:
    def __init__(self, source: str, ast: ASTNode, declared: list[str]) -> None:
        self.source = source
        self.ast = ast
        self.declared: list[str] = declared

    def evaluate(self, assignment: dict[str, int]) -> int:
        return self.ast.evaluate(assignment)

    def __str__(self) -> str:
        return self.source


def parse(source: str, declared_vars: list[str]) -> ParsedExpression:
    tokens = tokenize(source)
    parser = _Parser(tokens, declared_vars)
    ast = parser.parse_expression()

    for var in ast.variables():
        if var.upper() not in [v.upper() for v in declared_vars]:
            raise UnknownVariableError(
                f"Variable '{var}' is not in the declared input list: "
                f"{', '.join(declared_vars)}."
            )

    return ParsedExpression(source, ast, declared_vars)


class _Parser:
    def __init__(self, tokens: List[Token], declared_vars: list[str]) -> None:
        self._tokens = tokens
        self._pos = 0
        self._declared = {v.upper(): v for v in declared_vars}

    def _peek(self) -> Token:
        return self._tokens[self._pos]

    def _advance(self) -> Token:
        tok = self._tokens[self._pos]
        if tok.type != TT.EOF:
            self._pos += 1
        return tok

    def _at_end(self) -> bool:
        return self._peek().type == TT.EOF

    def _can_start_primary(self, tt: str) -> bool:
        return tt in (TT.IDENT, TT.CONST, TT.LPAREN)

    def parse_expression(self) -> ASTNode:
        node = self._parse_or()
        if not self._at_end():
            tok = self._peek()
            raise ParseError(
                f"Unexpected token '{tok.value}' at position {tok.pos}. "
                "Check for mismatched parentheses or extra tokens."
            )
        return node

    def _parse_or(self) -> ASTNode:
        left = self._parse_xor()
        while self._peek().type in (TT.OR, TT.NOR):
            op_token = self._advance()
            op = "OR" if op_token.type == TT.OR else "NOR"
            right = self._parse_xor()
            left = BinaryNode(op, left, right)
        return left

    def _parse_xor(self) -> ASTNode:
        left = self._parse_and()
        while self._peek().type in (TT.XOR, TT.XNOR):
            op_token = self._advance()
            op = "XOR" if op_token.type == TT.XOR else "XNOR"
            right = self._parse_and()
            left = BinaryNode(op, left, right)
        return left

    def _parse_and(self) -> ASTNode:
        left = self._parse_unary()
        while True:
            tok = self._peek()
            if tok.type in (TT.AND, TT.NAND):
                op_token = self._advance()
                op = "AND" if op_token.type == TT.AND else "NAND"
                right = self._parse_unary()
                left = BinaryNode(op, left, right)
            elif self._can_start_primary(tok.type) or tok.type == TT.NOT:
                right = self._parse_unary()
                left = BinaryNode("AND", left, right)
            else:
                break
        return left

    def _parse_unary(self) -> ASTNode:
        tok = self._peek()
        if tok.type == TT.NOT:
            self._advance()
            operand = self._parse_unary()
            if operand is None:
                raise MissingOperandError("Missing operand after NOT.")
            return NotNode(operand)
        return self._parse_postfix()

    def _parse_postfix(self) -> ASTNode:
        node = self._parse_primary()
        while self._peek().type == TT.PRIME:
            self._advance()
            node = NotNode(node)
        return node

    def _parse_primary(self) -> ASTNode:
        tok = self._peek()

        if tok.type == TT.IDENT:
            self._advance()
            upper = tok.value.upper()
            if upper in self._declared:
                return VariableNode(self._declared[upper])

            if len(upper) > 1 and all(char in self._declared for char in upper):
                primes = 0
                while self._peek().type == TT.PRIME:
                    self._advance()
                    primes += 1
                node: ASTNode = VariableNode(self._declared[upper[0]])
                factors: list[ASTNode] = [node]
                factors.extend(VariableNode(self._declared[char]) for char in upper[1:-1])
                last_factor: ASTNode = VariableNode(self._declared[upper[-1]])
                for _ in range(primes):
                    last_factor = NotNode(last_factor)
                factors.append(last_factor)
                node = factors[0]
                for factor in factors[1:]:
                    node = BinaryNode(
                        "AND",
                        node,
                        factor,
                    )
                return node

            if upper not in self._declared:
                raise UnknownVariableError(
                    f"Variable '{tok.value}' at position {tok.pos} is not in the declared "
                    f"input list: {', '.join(self._declared.values())}."
                )

        if tok.type == TT.CONST:
            self._advance()
            return ConstantNode(int(tok.value))

        if tok.type == TT.LPAREN:
            self._advance()
            inner = self._parse_or()
            close = self._peek()
            if close.type != TT.RPAREN:
                raise UnmatchedParenthesisError(
                    f"Expected ')' but found '{close.value}' at position {close.pos}."
                )
            self._advance()
            return inner

        if tok.type == TT.RPAREN:
            raise UnmatchedParenthesisError(
                f"Unexpected ')' at position {tok.pos} — no matching '('."
            )

        if tok.type == TT.EOF:
            raise MissingOperandError("Unexpected end of expression — operand expected.")

        raise ParseError(
            f"Unexpected token '{tok.value}' ({tok.type}) at position {tok.pos}."
        )
