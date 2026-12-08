from __future__ import annotations
from typing import Tuple

from core.truth_table import TruthTable
from core.display import minterm_list, sympy_expression
from errors import KMapError


def _gray_sequence(n_bits: int) -> list[int]:
    if n_bits == 1:
        return [0, 1]
    if n_bits == 2:
        return [0, 1, 3, 2]
    seq = [0]
    for i in range(n_bits):
        seq = seq + [x | (1 << i) for x in reversed(seq)]
    return seq


def _bits(value: int, width: int) -> list[int]:
    return [(value >> (width - 1 - i)) & 1 for i in range(width)]


def _get_var_split(n: int) -> Tuple[int, int]:
    splits = {1: (1, 0), 2: (1, 1), 3: (2, 1), 4: (2, 2)}
    return splits[n]


def _draw_kmap_2d(
    n_row_bits: int,
    n_col_bits: int,
    cell_values: dict[int, int],
    row_label: str,
    col_label: str,
    prefix_vars: str = "",
    prefix_vals: str = "",
    group_labels: dict[int, str] | None = None,
) -> None:
    row_seq = _gray_sequence(n_row_bits)
    col_seq = _gray_sequence(n_col_bits)

    if prefix_vars:
        print(f"  [ {prefix_vars} = {prefix_vals} ]")

    cell_texts = []
    for r in row_seq:
        for c in col_seq:
            idx = (r << n_col_bits) | c
            labels = group_labels.get(idx, "") if group_labels else ""
            cell_texts.append(f"{cell_values.get(idx, 0)}{labels}")
    cell_width = max(n_col_bits, max(map(len, cell_texts), default=0))
    prefix_length = len(f"  {row_label}=") + n_row_bits + 2
    col_header = " " * prefix_length + "  ".join(
        "".join(str(b) for b in _bits(c, n_col_bits)).ljust(cell_width)
        for c in col_seq
    )
    col_axis = " " * prefix_length + col_label
    print(col_axis)
    print(col_header)
    print("  " + "-" * (len(col_header)))

    for r in row_seq:
        row_bits_str = "".join(str(b) for b in _bits(r, n_row_bits))
        row_str = f"  {row_label}={row_bits_str} |"
        for c in col_seq:
            idx = (r << n_col_bits) | c
            val = cell_values.get(idx, 0)
            labels = group_labels.get(idx, "") if group_labels else ""
            row_str += f"  {val}{labels}".ljust(cell_width + 2)
        print(row_str)
    print()


def _draw_kmap_direct(
    n: int,
    vars_: list[str],
    outputs: list[int],
    group_labels: dict[int, str] | None = None,
) -> None:
    if n == 1:
        print(f"\n  K-Map ({vars_[0]}):\n")
        print(f"  {vars_[0]}:  0  1")
        print(f"  F:   {outputs[0]}  {outputs[1]}")
        print()
        return

    n_row_bits, n_col_bits = _get_var_split(n)
    row_vars = vars_[:n_row_bits]
    col_vars = vars_[n_row_bits:]

    row_seq = _gray_sequence(n_row_bits)
    col_seq = _gray_sequence(n_col_bits) if n_col_bits > 0 else [0]
    cell_values: dict[int, int] = {}
    for r in row_seq:
        for c in col_seq:
            minterm_idx = (r << n_col_bits) | c
            cell_values[minterm_idx] = outputs[minterm_idx]

    row_label = "".join(row_vars)
    col_label = "".join(col_vars)
    print(f"\n  K-Map ({', '.join(vars_)}):\n")
    _draw_kmap_2d(n_row_bits, n_col_bits if n_col_bits > 0 else 1,
                  cell_values, row_label, col_label,
                  group_labels=group_labels)


def _draw_kmap_sliced(
    n: int,
    vars_: list[str],
    outputs: list[int],
    group_labels: dict[int, str] | None = None,
) -> None:
    map_vars = vars_[:4]
    fixed_vars = vars_[4:]
    n_fixed = len(fixed_vars)
    n_row_bits, n_col_bits = _get_var_split(4)

    print(f"\n  K-Map for {', '.join(map_vars)}"
          f" (one slice per {', '.join(fixed_vars)} combination):\n")

    for fixed_combo in range(2 ** n_fixed):
        fixed_bits = _bits(fixed_combo, n_fixed)
        prefix_vals = "".join(str(b) for b in fixed_bits)

        row_seq = _gray_sequence(n_row_bits)
        col_seq = _gray_sequence(n_col_bits)
        cell_values: dict[int, int] = {}
        for r in row_seq:
            for c in col_seq:
                local_idx = (r << n_col_bits) | c
                full_idx = (local_idx << n_fixed) | fixed_combo
                cell_values[local_idx] = outputs[full_idx]

        row_label = "".join(map_vars[:n_row_bits])
        col_label = "".join(map_vars[n_row_bits:])
        local_labels = {
            local_idx: group_labels.get((local_idx << n_fixed) | fixed_combo, "")
            for local_idx in cell_values
        } if group_labels else None
        _draw_kmap_2d(n_row_bits, n_col_bits, cell_values,
                      row_label, col_label,
                      prefix_vars=", ".join(fixed_vars),
                      prefix_vals=prefix_vals,
                      group_labels=local_labels)


def _group_labels(minterms: list[int], vars_: list[str]) -> tuple[dict[int, str], list[tuple[str, str, list[int]]]]:
    try:
        from sympy import symbols
        from sympy.logic.boolalg import Or, SOPform

        sym_vars = symbols(" ".join(vars_))
        if len(vars_) == 1:
            sym_vars = (sym_vars,)
        sop = SOPform(sym_vars, minterms)
        terms = sop.args if isinstance(sop, Or) else (sop,)
        labels: dict[int, list[str]] = {}
        groups = []
        for index, term in enumerate(terms, start=1):
            covered = []
            for m in minterms:
                assignment = {
                    v: (m >> (len(vars_) - 1 - i)) & 1
                    for i, v in enumerate(vars_)
                }
                sym_assign = {
                    sym: assignment[name]
                    for sym, name in zip(sym_vars, vars_)
                }
                if term.subs(sym_assign):
                    covered.append(m)
                    labels.setdefault(m, []).append(f"G{index}")
            groups.append((f"G{index}", sympy_expression(term), covered))
        return {m: "[" + ",".join(values) + "]" for m, values in labels.items()}, groups
    except Exception:
        return {}, []


def run_kmap(table: TruthTable) -> None:
    n = table.num_vars
    vars_ = table.variables
    outputs = table.output_values()

    print()
    print("=" * 50)
    print("  KARNAUGH MAP SIMPLIFICATION")
    print("=" * 50)

    if not table.minterms:
        print("\n  F = 0  (function is always FALSE)\n")
        return
    if not table.maxterms:
        print("\n  F = 1  (function is always TRUE)\n")
        return

    try:
        from core.sympy_adapter import simplify_from_truth_table
        result = simplify_from_truth_table(table)
        minimised_sop = result.sop_expr
    except Exception as exc:
        minimised_sop = f"(SymPy unavailable: {exc})"

    if n <= 4:
        labels, groups = _group_labels(table.minterms, vars_)
        _draw_kmap_direct(n, vars_, outputs, labels)
    else:
        labels, groups = _group_labels(table.minterms, vars_)
        _draw_kmap_sliced(n, vars_, outputs, labels)

    print("-" * 50)
    print(f"  Minterms: {minterm_list(table.minterms)}")
    print(f"\n  Minimised SOP expression:")
    print(f"    F = {minimised_sop}")
    print("-" * 50)
    if groups:
        print("\n  Prime implicant groups:")
        for label, term, covered in groups:
            print(f"    {label} = {term} covers {minterm_list(covered)}")
    print()
