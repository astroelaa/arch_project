from __future__ import annotations

from core.ast_nodes import ASTNode, BinaryNode, ConstantNode, NotNode
from core.display import algebra_expression, minterm_list, normalized_expression
from core.parser import parse
from core.truth_table import TruthTable
from core.sympy_adapter import simplify_from_truth_table
from errors import DigitalLogicError, SimplificationError


def _same(left: ASTNode, right: ASTNode) -> bool:
    return left == right


def _negates(left: ASTNode, right: ASTNode) -> bool:
    return (
        isinstance(left, NotNode) and _same(left.operand, right)
    ) or (
        isinstance(right, NotNode) and _same(right.operand, left)
    )


def _absorbing_term(node: BinaryNode, inner_op: str) -> ASTNode | None:
    for term, other in ((node.left, node.right), (node.right, node.left)):
        if (
            isinstance(other, BinaryNode)
            and other.op == inner_op
            and (_same(term, other.left) or _same(term, other.right))
        ):
            return term
    return None


def _rewrite_once(node: ASTNode) -> tuple[ASTNode, str | None]:
    if isinstance(node, NotNode):
        operand, law = _rewrite_once(node.operand)
        if law:
            return NotNode(operand), law
        if isinstance(operand, NotNode):
            return operand.operand, "Double negation"
        if isinstance(operand, BinaryNode) and operand.op in ("AND", "OR"):
            opposite = "OR" if operand.op == "AND" else "AND"
            return (
                BinaryNode(
                    opposite,
                    NotNode(operand.left),
                    NotNode(operand.right),
                ),
                "De Morgan's law",
            )
        return NotNode(operand), None

    if isinstance(node, BinaryNode):
        left, law = _rewrite_once(node.left)
        if law:
            return BinaryNode(node.op, left, node.right), law
        right, law = _rewrite_once(node.right)
        if law:
            return BinaryNode(node.op, node.left, right), law

        if node.op not in ("AND", "OR"):
            return node, None

        if node.op == "AND":
            if isinstance(node.left, ConstantNode):
                return (node.right, "Identity law") if node.left.value else (
                    ConstantNode(0), "Domination law"
                )
            if isinstance(node.right, ConstantNode):
                return (node.left, "Identity law") if node.right.value else (
                    ConstantNode(0), "Domination law"
                )
        else:
            if isinstance(node.left, ConstantNode):
                return (node.right, "Identity law") if not node.left.value else (
                    ConstantNode(1), "Domination law"
                )
            if isinstance(node.right, ConstantNode):
                return (node.left, "Identity law") if not node.right.value else (
                    ConstantNode(1), "Domination law"
                )

        if _same(node.left, node.right):
            return node.left, "Idempotent law"
        if _negates(node.left, node.right):
            return ConstantNode(0 if node.op == "AND" else 1), "Complement law"

        absorbed = _absorbing_term(
            node,
            "AND" if node.op == "OR" else "OR",
        )
        if absorbed is not None:
            return absorbed, "Absorption law"

        if (
            isinstance(node.left, BinaryNode)
            and isinstance(node.right, BinaryNode)
        ):
            if node.op == "OR" and node.left.op == node.right.op == "AND":
                left_factors = (node.left.left, node.left.right)
                right_factors = (node.right.left, node.right.right)
                for shared in left_factors:
                    if any(_same(shared, factor) for factor in right_factors):
                        other_left = next(
                            factor for factor in left_factors
                            if not _same(factor, shared)
                        )
                        other_right = next(
                            factor for factor in right_factors
                            if not _same(factor, shared)
                        )
                        return BinaryNode(
                            "AND",
                            shared,
                            BinaryNode("OR", other_left, other_right),
                        ), "Distributive law"

            if node.op == "AND" and node.left.op == node.right.op == "OR":
                left_factors = (node.left.left, node.left.right)
                right_factors = (node.right.left, node.right.right)
                for shared in left_factors:
                    if any(_same(shared, factor) for factor in right_factors):
                        other_left = next(
                            factor for factor in left_factors
                            if not _same(factor, shared)
                        )
                        other_right = next(
                            factor for factor in right_factors
                            if not _same(factor, shared)
                        )
                        return BinaryNode(
                            "OR",
                            shared,
                            BinaryNode("AND", other_left, other_right),
                        ), "Distributive law"

    return node, None


def boolean_algebra_steps(ast: ASTNode, max_steps: int = 32) -> list[tuple[str, ASTNode]]:
    steps: list[tuple[str, ASTNode]] = []
    current = ast
    for _ in range(max_steps):
        updated, law = _rewrite_once(current)
        if law is None or updated == current:
            break
        steps.append((law, updated))
        current = updated
    return steps


def run_boolean_algebra(table: TruthTable, original_expr: str) -> None:
    print()
    print("=" * 55)
    print("  BOOLEAN ALGEBRA SIMPLIFICATION  (powered by SymPy)")
    print("=" * 55)
    try:
        display_original = normalized_expression(parse(original_expr, table.variables).ast)
    except DigitalLogicError:
        display_original = original_expr.upper()
    print(f"\n  Original function:  F = {display_original}")
    print(f"  Variables:          {', '.join(table.variables)}")
    print(f"  Minterms:           {minterm_list(table.minterms)}")
    print()

    try:
        parsed = parse(original_expr, table.variables)
        steps = boolean_algebra_steps(parsed.ast)
    except DigitalLogicError as exc:
        steps = []
        print(f"  [WARNING] Algebra steps unavailable: {exc}")

    if steps:
        print("  Boolean algebra steps:")
        print(f"    Start: {algebra_expression(parsed.ast)}")
        for index, (law, expression) in enumerate(steps, start=1):
            print(f"    {index}. {law}: {algebra_expression(expression)}")
        print()

    if not table.minterms:
        print("  F = 0  (function is always FALSE)\n")
        return
    if not table.maxterms:
        print("  F = 1  (function is always TRUE)\n")
        return

    try:
        result = simplify_from_truth_table(table)
    except SimplificationError as exc:
        print(f"\n  [ERROR] Simplification failed: {exc}\n")
        return

    print(f"  SOP form  (Sum of Products):   F = {result.sop_expr}")
    print(f"  POS form  (Product of Sums):   F = {result.pos_expr}")
    print(f"  Simplified (simplify_logic):   F = {result.simplified_expr}")
    if not steps:
        if algebra_expression(parsed.ast) == result.simplified_expr:
            print("  Already in simplest form.")
        else:
            print("  No standard law applies directly; result from SymPy.")
    print()

    verified = _verify_against_table(table) and _steps_match(table, steps)
    if verified:
        print("  Verification: all rows match — logically equivalent.")
    else:
        print("  Verification: MISMATCH detected.")
    print()


def _verify_against_table(table: TruthTable) -> bool:
    try:
        from sympy import symbols
        from sympy.logic.boolalg import SOPform
        vars_ = table.variables
        n = len(vars_)
        sym_vars = symbols(" ".join(vars_))
        if n == 1:
            sym_vars = (sym_vars,)
        sop = SOPform(sym_vars, table.minterms)
        for assignment, expected_out in table.rows:
            sym_assign = {sym: assignment[name]
                          for sym, name in zip(sym_vars, vars_)}
            result_val = int(bool(sop.subs(sym_assign)))
            if result_val != expected_out:
                return False
        return True
    except Exception:
        return False


def _steps_match(table: TruthTable, steps: list[tuple[str, ASTNode]]) -> bool:
    return all(
        node.evaluate(assignment) == output
        for _, node in steps
        for assignment, output in table.rows
    )
