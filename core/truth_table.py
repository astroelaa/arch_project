from __future__ import annotations
from dataclasses import dataclass, field

from core.ast_nodes import ASTNode
from errors import TruthTableError


@dataclass
class TruthTable:
    variables: list[str]
    rows: list[tuple[dict[str, int], int]] = field(default_factory=list)
    minterms: list[int] = field(default_factory=list)
    maxterms: list[int] = field(default_factory=list)

    @property
    def num_vars(self) -> int:
        return len(self.variables)

    @property
    def num_rows(self) -> int:
        return 2 ** self.num_vars

    def output_values(self) -> list[int]:
        return [out for _, out in self.rows]


def generate_truth_table(ast: ASTNode, variables: list[str]) -> TruthTable:
    n = len(variables)
    if n == 0:
        raise TruthTableError("Cannot generate a truth table with zero variables.")

    table = TruthTable(variables=list(variables))

    for i in range(2 ** n):
        assignment: dict[str, int] = {}
        for bit, var in enumerate(variables):
            assignment[var] = (i >> (n - 1 - bit)) & 1

        try:
            output = ast.evaluate(assignment)
        except KeyError as exc:
            raise TruthTableError(
                f"Variable {exc} referenced in expression but missing from assignment."
            ) from exc
        except Exception as exc:
            raise TruthTableError(f"Evaluation error at row {i}: {exc}") from exc

        table.rows.append((assignment, output))
        if output == 1:
            table.minterms.append(i)
        else:
            table.maxterms.append(i)

    return table


def display_truth_table(table: TruthTable) -> None:
    vars_ = table.variables
    header = " ".join(vars_) + " | Out"
    sep_width = len(" ".join(vars_))
    separator = "-" * sep_width + "-+-" + "---"
    print()
    print(header)
    print(separator)
    for assignment, output in table.rows:
        row_vals = " ".join(str(assignment[v]) for v in vars_)
        print(f"{row_vals} | {output}")
    print()
    print(f"  Minterms (F=1): {table.minterms if table.minterms else 'None'}")
    print(f"  Maxterms (F=0): {table.maxterms if table.maxterms else 'None'}")
    print()
