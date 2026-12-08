from __future__ import annotations
from dataclasses import dataclass
from typing import FrozenSet

Assignment = dict[str, int]


@dataclass(frozen=True)
class ASTNode:
    def evaluate(self, assignment: Assignment) -> int:
        raise NotImplementedError

    def variables(self) -> FrozenSet[str]:
        raise NotImplementedError


@dataclass(frozen=True)
class VariableNode(ASTNode):
    name: str

    def evaluate(self, assignment: Assignment) -> int:
        return assignment[self.name]

    def variables(self) -> FrozenSet[str]:
        return frozenset({self.name})

    def __str__(self) -> str:
        return self.name


@dataclass(frozen=True)
class ConstantNode(ASTNode):
    value: int

    def evaluate(self, assignment: Assignment) -> int:
        return self.value

    def variables(self) -> FrozenSet[str]:
        return frozenset()

    def __str__(self) -> str:
        return str(self.value)


@dataclass(frozen=True)
class NotNode(ASTNode):
    operand: ASTNode

    def evaluate(self, assignment: Assignment) -> int:
        return 1 - self.operand.evaluate(assignment)

    def variables(self) -> FrozenSet[str]:
        return self.operand.variables()

    def __str__(self) -> str:
        return f"NOT({self.operand})"


@dataclass(frozen=True)
class BinaryNode(ASTNode):
    op: str
    left: ASTNode
    right: ASTNode

    def evaluate(self, assignment: Assignment) -> int:
        lv = self.left.evaluate(assignment)
        rv = self.right.evaluate(assignment)
        return _eval_binary(self.op, lv, rv)

    def variables(self) -> FrozenSet[str]:
        return self.left.variables() | self.right.variables()

    def __str__(self) -> str:
        return f"({self.left} {self.op} {self.right})"


def _eval_binary(op: str, lv: int, rv: int) -> int:
    if op == "AND":
        return lv & rv
    if op == "OR":
        return lv | rv
    if op == "XOR":
        return lv ^ rv
    if op == "XNOR":
        return 1 - (lv ^ rv)
    if op == "NAND":
        return 1 - (lv & rv)
    if op == "NOR":
        return 1 - (lv | rv)
    raise ValueError(f"Unknown operator: {op}")
