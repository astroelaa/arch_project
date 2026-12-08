from __future__ import annotations
from core.ast_nodes import ASTNode
from core.display import normalized_expression
from core.parser import parse
from operations.circuit_layout import build_layout
from operations.circuit_viewer import show_circuit


def run_logic_circuit(ast: ASTNode, expr_source: str) -> None:
    print()
    print("=" * 50)
    print("  LOGIC CIRCUIT DRAWING")
    print("=" * 50)
    try:
        layout = build_layout(ast)
        display_expr = normalized_expression(
            parse(expr_source, sorted(ast.variables())).ast
        )
        print(f"\n  Expression: F = {display_expr}\n")
        show_circuit(layout, f"Logic Circuit - F = {display_expr}")
        print("  Circuit viewer opened or updated in the circuit window.")
    except Exception as exc:
        print(f"\n  [ERROR] Circuit generation failed: {exc}\n")

    print()
