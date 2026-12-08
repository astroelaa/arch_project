from __future__ import annotations

from core.truth_table import TruthTable
from core.parser import ParsedExpression
from ui.console import print_menu, get_menu_choice, press_enter_to_continue
from operations.kmap import run_kmap
from operations.boolean_algebra import run_boolean_algebra
from operations.logic_circuit import run_logic_circuit
from operations.circuit_viewer import close_circuit_viewer
from operations.decoder import run_decoder


def _run_operation(operation, *args) -> None:
    try:
        operation(*args)
    except Exception as exc:
        print(f"\n  [ERROR] Operation failed: {exc}\n")


def run_menu_loop(parsed: ParsedExpression, table: TruthTable) -> bool:
    while True:
        print_menu()
        choice = get_menu_choice()

        if choice == 1:
            _run_operation(run_kmap, table)
            press_enter_to_continue()

        elif choice == 2:
            _run_operation(run_boolean_algebra, table, parsed.source)
            press_enter_to_continue()

        elif choice == 3:
            _run_operation(run_logic_circuit, parsed.ast, parsed.source)
            press_enter_to_continue()

        elif choice == 4:
            _run_operation(run_decoder, table)
            press_enter_to_continue()

        elif choice == 5:
            close_circuit_viewer()
            print("\n  Goodbye!\n")
            return False

        elif choice == 6:
            return True
