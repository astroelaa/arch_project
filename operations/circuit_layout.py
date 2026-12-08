from __future__ import annotations
from dataclasses import dataclass, field
from core.ast_nodes import ASTNode, VariableNode, ConstantNode, NotNode, BinaryNode
from errors import CircuitError

LEAF_W  = 48
LEAF_H  = 28
GATE_W  = 68
GATE_H  = 44
H_GAP   = 110
V_GAP   = 68
PORT_SEP = 16
BUBBLE_R = 6

INVERTED = {"NOT", "NAND", "NOR", "XNOR"}


@dataclass
class CircuitNode:
    label: str
    inputs: list["CircuitNode"] = field(default_factory=list)
    x: float = 0.0
    y: float = 0.0

    @property
    def is_leaf(self) -> bool:
        return not self.inputs

    @property
    def w(self) -> float:
        return LEAF_W if self.is_leaf else GATE_W

    @property
    def h(self) -> float:
        return LEAF_H if self.is_leaf else GATE_H

    @property
    def out_x(self) -> float:
        base = self.x + self.w
        if not self.is_leaf and self.label in INVERTED:
            return base + BUBBLE_R * 2
        return base

    @property
    def out_y(self) -> float:
        return self.y + self.h / 2

    def input_port(self, idx: int) -> tuple[float, float]:
        n = max(len(self.inputs), 1)
        if n == 1:
            return self.x, self.y + self.h / 2
        total = (n - 1) * PORT_SEP
        top = self.y + self.h / 2 - total / 2
        return self.x, top + idx * PORT_SEP


@dataclass
class Wire:
    src_x: float
    src_y: float
    dst_x: float
    dst_y: float


@dataclass
class CircuitLayout:
    nodes: list[CircuitNode]
    wires: list[Wire]
    width: float
    height: float
    root: CircuitNode


def build_layout(ast: ASTNode) -> CircuitLayout:
    var_cache: dict[str, CircuitNode] = {}
    root = _ast_to_node(ast, var_cache)
    col_counter = [0]
    _assign_positions(root, col_counter)

    all_nodes: list[CircuitNode] = []
    _collect(root, set(), all_nodes)

    wires: list[Wire] = []
    for node in all_nodes:
        for idx, child in enumerate(node.inputs):
            px, py = node.input_port(idx)
            cx, cy = child.out_x, child.out_y
            mid_x = (cx + px) / 2
            wires.append(Wire(cx, cy, mid_x, cy))
            wires.append(Wire(mid_x, cy, mid_x, py))
            wires.append(Wire(mid_x, py, px, py))

    margin = 30
    max_x = max(n.out_x for n in all_nodes) + 80
    max_y = max(n.y + n.h for n in all_nodes)
    width  = max_x + margin
    height = max_y + margin * 2

    return CircuitLayout(
        nodes=all_nodes,
        wires=wires,
        width=width,
        height=height,
        root=root,
    )


def _ast_to_node(ast: ASTNode, var_cache: dict[str, CircuitNode]) -> CircuitNode:
    if isinstance(ast, VariableNode):
        if ast.name not in var_cache:
            var_cache[ast.name] = CircuitNode(label=ast.name)
        return var_cache[ast.name]
    if isinstance(ast, ConstantNode):
        return CircuitNode(label=str(ast.value))
    if isinstance(ast, NotNode):
        child = _ast_to_node(ast.operand, var_cache)
        return CircuitNode(label="NOT", inputs=[child])
    if isinstance(ast, BinaryNode):
        left  = _ast_to_node(ast.left,  var_cache)
        right = _ast_to_node(ast.right, var_cache)
        return CircuitNode(label=ast.op, inputs=[left, right])
    raise CircuitError(f"Unknown AST node: {type(ast)}")


def _assign_positions(node: CircuitNode, col_counter: list[int]) -> None:
    if node.is_leaf:
        node.x = 20
        node.y = col_counter[0] * V_GAP + 20
        col_counter[0] += 1
        return
    for child in node.inputs:
        _assign_positions(child, col_counter)
    mid_y = sum(c.out_y for c in node.inputs) / len(node.inputs)
    node.x = max(c.out_x for c in node.inputs) + H_GAP
    node.y = mid_y - node.h / 2


def _collect(node: CircuitNode, seen: set, result: list[CircuitNode]) -> None:
    if id(node) in seen:
        return
    seen.add(id(node))
    for c in node.inputs:
        _collect(c, seen, result)
    result.append(node)

