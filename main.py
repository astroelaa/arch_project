from __future__ import annotations
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from config import VARIABLE_NAMES
from ui.console import print_banner, get_num_variables, get_boolean_expression
from ui.menu_controller import run_menu_loop
from core.parser import parse
from core.truth_table import TruthTable, generate_truth_table, display_truth_table
from core.parser import ParsedExpression
from errors import DigitalLogicError


def read_function() -> tuple[ParsedExpression, TruthTable]:
    n = get_num_variables()
    variables = VARIABLE_NAMES[:n]

    while True:
        expr_str = get_boolean_expression(variables)
        try:
            parsed = parse(expr_str, variables)
            break
        except DigitalLogicError as exc:
            print(f"\n  [ERROR] {exc}\n  Please enter a valid expression.\n")

    print("\n  Generating truth table...\n")
    table = generate_truth_table(parsed.ast, variables)
    display_truth_table(table)
    return parsed, table


def main() -> None:
    print_banner()

    while True:
        parsed, table = read_function()
        if not run_menu_loop(parsed, table):
            break


if __name__ == "__main__":
    main()
