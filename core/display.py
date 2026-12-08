from __future__ import annotations

import sys

from core.ast_nodes import ASTNode, BinaryNode, ConstantNode, NotNode, VariableNode


def normalized_expression(node: ASTNode, parent_precedence: int = 0) -> str:
    if isinstance(node, VariableNode):
        return node.name.upper()
    if isinstance(node, ConstantNode):
        return str(node.value)
    if isinstance(node, NotNode):
        operand = normalized_expression(node.operand)
        return f"{operand}'" if isinstance(node.operand, (VariableNode, ConstantNode)) else f"({operand})'"
    if isinstance(node, BinaryNode):
        precedence = {
            "OR": 1,
            "NOR": 1,
            "XOR": 2,
            "XNOR": 2,
            "AND": 3,
            "NAND": 3,
        }.get(node.op, 1)
        left = normalized_expression(node.left, precedence)
        right = normalized_expression(node.right, precedence + 1)
        if node.op == "AND":
            expression = f"{left} AND {right}"
        if node.op == "OR":
            expression = f"{left} OR {right}"
        if node.op not in ("AND", "OR"):
            expression = f"{left} {node.op} {right}"
        return f"({expression})" if precedence < parent_precedence else expression
    return str(node)


def _operand(node: ASTNode, parent_op: str) -> str:
    text = algebra_expression(node)
    if isinstance(node, BinaryNode) and node.op == "OR" and parent_op != "OR":
        return f"({text})"
    return text


def algebra_expression(node: ASTNode) -> str:
    if isinstance(node, VariableNode):
        return node.name.upper()
    if isinstance(node, ConstantNode):
        return str(node.value)
    if isinstance(node, NotNode):
        operand = algebra_expression(node.operand)
        return f"{operand}'" if isinstance(node.operand, (VariableNode, ConstantNode)) else f"({operand})'"
    if isinstance(node, BinaryNode):
        left = _operand(node.left, node.op)
        right = _operand(node.right, node.op)
        if node.op == "AND":
            return f"{left}{right}"
        if node.op == "OR":
            return f"{left} + {right}"
        return f"({left} {node.op} {right})"
    return str(node)


def sympy_expression(expr) -> str:
    from sympy import false, true
    from sympy.logic.boolalg import And, Not, Or

    if expr == true:
        return "1"
    if expr == false:
        return "0"
    if getattr(expr, "is_Symbol", False):
        return str(expr).upper()
    if isinstance(expr, Not):
        operand = sympy_expression(expr.args[0])
        return f"{operand}'" if len(expr.args[0].args) == 0 else f"({operand})'"
    if isinstance(expr, And):
        return "".join(
            f"({sympy_expression(arg)})" if isinstance(arg, Or)
            else sympy_expression(arg)
            for arg in expr.args
        )
    if isinstance(expr, Or):
        return " + ".join(
            f"({sympy_expression(arg)})" if isinstance(arg, And)
            else sympy_expression(arg)
            for arg in expr.args
        )
    return str(expr).replace("&", "").replace("|", " + ").replace("~", "'")


def sigma_m() -> str:
    marker = "Σm"
    encoding = getattr(sys.stdout, "encoding", None)
    if not encoding:
        encoding = getattr(sys.__stdout__, "encoding", None)
    try:
        marker.encode(encoding or "utf-8")
    except UnicodeEncodeError:
        return "Sum m"
    return marker


def minterm_list(minterms: list[int]) -> str:
    return f"{sigma_m()}({', '.join(str(m) for m in minterms)})"
