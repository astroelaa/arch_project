from __future__ import annotations
from core.ast_nodes import ASTNode, VariableNode, ConstantNode, NotNode, BinaryNode
from core.truth_table import TruthTable
from core.display import sympy_expression
from errors import SimplificationError


class SimplificationResult:
    def __init__(
        self,
        sop_expr: str,
        pos_expr: str,
        simplified_expr: str,
        is_constant_true: bool,
        is_constant_false: bool,
    ) -> None:
        self.sop_expr = sop_expr
        self.pos_expr = pos_expr
        self.simplified_expr = simplified_expr
        self.is_constant_true = is_constant_true
        self.is_constant_false = is_constant_false


def simplify_from_truth_table(table: TruthTable) -> SimplificationResult:
    try:
        from sympy.logic.boolalg import SOPform, POSform, simplify_logic
        from sympy import symbols
    except ImportError as exc:
        raise SimplificationError("SymPy is not installed. Run: pip install sympy") from exc

    vars_ = table.variables
    minterms = table.minterms
    maxterms = table.maxterms
    n = table.num_vars

    if not minterms:
        return SimplificationResult("0", "0", "0", False, True)
    if not maxterms:
        return SimplificationResult("1", "1", "1", True, False)

    sym_vars = symbols(" ".join(vars_))
    if n == 1:
        sym_vars = (sym_vars,)

    try:
        sop = SOPform(sym_vars, minterms)
        pos = POSform(sym_vars, minterms)
        simplified = simplify_logic(sop, form="dnf")

        sop_str = sympy_expression(sop)
        pos_str = sympy_expression(pos)
        simp_str = sympy_expression(simplified)
    except Exception as exc:
        raise SimplificationError(f"SymPy simplification failed: {exc}") from exc

    return SimplificationResult(sop_str, pos_str, simp_str, False, False)


def ast_to_sympy(node: ASTNode, var_map: dict):
    try:
        from sympy.logic.boolalg import And, Or, Not, Xor, Equivalent
        from sympy import true as sym_true, false as sym_false
    except ImportError as exc:
        raise SimplificationError("SymPy is not installed.") from exc

    if isinstance(node, ConstantNode):
        return sym_true if node.value == 1 else sym_false
    if isinstance(node, VariableNode):
        return var_map[node.name]
    if isinstance(node, NotNode):
        return Not(ast_to_sympy(node.operand, var_map))
    if isinstance(node, BinaryNode):
        lv = ast_to_sympy(node.left, var_map)
        rv = ast_to_sympy(node.right, var_map)
        if node.op == "AND":
            return And(lv, rv)
        if node.op == "OR":
            return Or(lv, rv)
        if node.op == "XOR":
            return Xor(lv, rv)
        if node.op == "XNOR":
            return Equivalent(lv, rv)
        if node.op == "NAND":
            return Not(And(lv, rv))
        if node.op == "NOR":
            return Not(Or(lv, rv))
    raise SimplificationError(f"Cannot convert node type: {type(node)}")


def _sympy_to_readable(expr) -> str:
    from sympy import true as sym_true, false as sym_false
    if expr == sym_true:
        return "1"
    if expr == sym_false:
        return "0"
    return str(expr)
