from __future__ import annotations

from core.truth_table import TruthTable
from core.display import minterm_list
from operations.circuit_viewer import show_decoder


def run_decoder(table: TruthTable) -> None:
    vars_ = table.variables
    n = table.num_vars
    minterms = table.minterms

    print()
    print("=" * 55)
    print("  DECODER IMPLEMENTATION")
    print("=" * 55)
    print(f"\n  Function: F({', '.join(vars_)}) = {minterm_list(minterms)}")
    print(f"  Decoder type: {2**n}-output ({n}-to-{2**n}) decoder\n")

    if not minterms:
        print("  No active minterms — F = 0.")
        print("  Connect the output directly to logic LOW (GND).\n")
        return

    if not table.maxterms:
        print("  All minterms active — F = 1.")
        print("  Connect the output directly to logic HIGH (VCC).\n")
        return

    print(f"  Inputs to decoder:  {', '.join(vars_)}")
    print("  Decoder outputs selected (one per minterm):\n")

    for m in minterms:
        bits = [(m >> (n - 1 - i)) & 1 for i in range(n)]
        bits_str = "".join(str(b) for b in bits)
        print(f"    Output D{m:0{len(str(2**n - 1))}} "
              f"(input pattern {bits_str}) = m{m}")

    print()
    print("  Implementation:")
    print(f"    1. Feed {', '.join(vars_)} into the {n}-to-{2**n} decoder inputs.")
    selected = ", ".join(f"D{m}" for m in minterms)
    print(f"    2. Connect selected outputs ({selected}) to an OR gate.")
    print("    3. OR gate output = F.")
    print()
    print("  Boolean equation:")
    terms = []
    for m in minterms:
        bits = [(m >> (n - 1 - i)) & 1 for i in range(n)]
        term_parts = [
            var if bit == 1 else f"{var}'"
            for var, bit in zip(vars_, bits)
        ]
        terms.append("(" + "".join(term_parts) + ")")
    print(f"    F = {' + '.join(terms)}")
    print()

    show_decoder(vars_, minterms, f"Decoder - F({', '.join(vars_)})")
    print("  Decoder viewer opened or updated in the circuit window.\n")
