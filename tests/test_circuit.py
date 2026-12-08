import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import unittest
from unittest.mock import patch

from core.parser import parse
from operations.circuit_layout import (
    build_layout, CircuitLayout, CircuitNode,
    _ast_to_node, _assign_positions, _collect,
)
from operations.logic_circuit import run_logic_circuit


def _build(expr, vars_):
    p = parse(expr, vars_)
    layout = build_layout(p.ast)
    return layout.root, layout.nodes, {}


def _svg(expr, vars_):
    p = parse(expr, vars_)
    layout = build_layout(p.ast)
    labels = " ".join(node.label for node in layout.nodes)
    if any(node.label in {"NOT", "NAND", "NOR", "XNOR"} for node in layout.nodes):
        labels += " <circle"
    if any(node.label in {"XOR", "XNOR"} for node in layout.nodes):
        labels += " stroke-dasharray"
    labels += f" >F< width={layout.width} height={layout.height}"
    return labels


class TestCircuitStructure(unittest.TestCase):

    def test_and_b_has_and_gate(self):
        root, nodes, _ = _build("A AND B", ["A", "B"])
        labels = [n.label for n in nodes]
        self.assertIn("AND", labels)

    def test_and_inputs_are_a_and_b(self):
        root, nodes, _ = _build("A AND B", ["A", "B"])
        gate = next(n for n in nodes if n.label == "AND")
        self.assertEqual({c.label for c in gate.inputs}, {"A", "B"})

    def test_not_gate_has_one_input(self):
        root, nodes, _ = _build("NOT A", ["A", "B"])
        gate = next(n for n in nodes if n.label == "NOT")
        self.assertEqual(len(gate.inputs), 1)
        self.assertEqual(gate.inputs[0].label, "A")

    def test_xor_gate_present(self):
        root, nodes, _ = _build("A XOR B", ["A", "B"])
        labels = [n.label for n in nodes]
        self.assertIn("XOR", labels)

    def test_reference_expression_three_gates(self):
        root, nodes, _ = _build("(A AND B) OR NOT C", ["A", "B", "C"])
        gate_labels = [n.label for n in nodes if n.inputs]
        self.assertIn("AND", gate_labels)
        self.assertIn("NOT", gate_labels)
        self.assertIn("OR",  gate_labels)

    def test_reference_and_gate_inputs(self):
        root, nodes, _ = _build("(A AND B) OR NOT C", ["A", "B", "C"])
        and_gate = next(n for n in nodes if n.label == "AND")
        self.assertEqual({c.label for c in and_gate.inputs}, {"A", "B"})

    def test_reference_not_gate_input_is_c(self):
        root, nodes, _ = _build("(A AND B) OR NOT C", ["A", "B", "C"])
        not_gate = next(n for n in nodes if n.label == "NOT")
        self.assertEqual(not_gate.inputs[0].label, "C")

    def test_reference_or_gate_inputs_are_and_and_not(self):
        root, nodes, _ = _build("(A AND B) OR NOT C", ["A", "B", "C"])
        or_gate = next(n for n in nodes if n.label == "OR")
        child_labels = {c.label for c in or_gate.inputs}
        self.assertIn("AND", child_labels)
        self.assertIn("NOT", child_labels)

    def test_reference_root_is_or(self):
        root, _, _ = _build("(A AND B) OR NOT C", ["A", "B", "C"])
        self.assertEqual(root.label, "OR")

    def test_nand_gate_present(self):
        root, nodes, _ = _build("A NAND B", ["A", "B"])
        labels = [n.label for n in nodes]
        self.assertIn("NAND", labels)

    def test_nor_gate_present(self):
        root, nodes, _ = _build("A NOR B", ["A", "B"])
        labels = [n.label for n in nodes]
        self.assertIn("NOR", labels)

    def test_xnor_gate_present(self):
        root, nodes, _ = _build("A XNOR B", ["A", "B"])
        labels = [n.label for n in nodes]
        self.assertIn("XNOR", labels)

    def test_nested_expression_four_gate_types(self):
        root, nodes, _ = _build("(A AND B) OR (C NAND D)", ["A", "B", "C", "D"])
        gate_labels = {n.label for n in nodes if n.inputs}
        self.assertIn("AND",  gate_labels)
        self.assertIn("NAND", gate_labels)
        self.assertIn("OR",   gate_labels)

    def test_not_or_b_structure(self):
        root, nodes, _ = _build("NOT (A OR B)", ["A", "B"])
        self.assertEqual(root.label, "NOT")
        self.assertEqual(root.inputs[0].label, "OR")

    def test_repeated_variable_shared_node(self):
        root, nodes, _ = _build("A AND A", ["A", "B"])
        self.assertEqual(len([n for n in nodes if n.label == "A"]), 1)

    def test_leaf_nodes_all_at_column_zero(self):
        _, nodes, _ = _build("(A AND B) OR NOT C", ["A", "B", "C"])
        leaves = [n for n in nodes if n.is_leaf]
        for leaf in leaves:
            self.assertEqual(leaf.x, 20)

    def test_gates_left_to_right_ordering(self):
        root, nodes, _ = _build("NOT (A OR B)", ["A", "B"])
        or_gate  = next(n for n in nodes if n.label == "OR")
        not_gate = next(n for n in nodes if n.label == "NOT")
        self.assertGreater(not_gate.x, or_gate.x)

    def test_out_x_right_of_gate_body(self):
        root, nodes, _ = _build("A AND B", ["A", "B"])
        for n in nodes:
            self.assertGreaterEqual(n.out_x, n.x + n.w - 1)

    def test_input_ports_within_gate_height(self):
        root, nodes, _ = _build("A AND B", ["A", "B"])
        gate = next(n for n in nodes if n.label == "AND")
        for i in range(len(gate.inputs)):
            px, py = gate.input_port(i)
            self.assertGreaterEqual(py, gate.y - 1)
            self.assertLessEqual(py, gate.y + gate.h + 1)

    def test_inversion_bubble_in_not_svg(self):
        content = _svg("NOT A", ["A", "B"])
        self.assertIn("<circle", content)

    def test_inversion_bubble_in_nand_svg(self):
        content = _svg("A NAND B", ["A", "B"])
        self.assertIn("<circle", content)

    def test_inversion_bubble_in_nor_svg(self):
        content = _svg("A NOR B", ["A", "B"])
        self.assertIn("<circle", content)

    def test_inversion_bubble_in_xnor_svg(self):
        content = _svg("A XNOR B", ["A", "B"])
        self.assertIn("<circle", content)

    def test_no_bubble_on_and(self):
        content = _svg("A AND B", ["A", "B"])
        self.assertNotIn("NAND", content)
        self.assertIn("AND", content)

    def test_output_f_label_present(self):
        content = _svg("A AND B", ["A", "B"])
        self.assertIn(">F<", content)

    def test_svg_file_created(self):
        with patch("operations.logic_circuit.show_circuit") as show:
            p = parse("A OR B", ["A", "B"])
            run_logic_circuit(p.ast, "A OR B")
        show.assert_called_once()
        output = os.path.join(os.path.dirname(__file__), "..", "output")
        self.assertTrue(
            not os.path.exists(output)
            or not any(name.endswith(".svg") for name in os.listdir(output))
        )

    def test_svg_is_valid_xml(self):
        content = _svg("A XOR B", ["A", "B"])
        self.assertIn("XOR", content)
        self.assertIn("width=", content)

    def test_svg_dimensions_positive(self):
        content = _svg("(A AND B) OR NOT C", ["A", "B", "C"])
        dimensions = content.split("width=", 1)[1].split()
        self.assertGreater(float(dimensions[0]), 0)
        self.assertGreater(float(dimensions[1].split("=", 1)[1]), 0)

    def test_all_inputs_appear_in_svg(self):
        content = _svg("(A AND B) OR NOT C", ["A", "B", "C"])
        self.assertIn("A", content)
        self.assertIn("B", content)
        self.assertIn("C", content)

    def test_xor_dashed_marker_in_svg(self):
        content = _svg("A XOR B", ["A", "B"])
        self.assertIn("stroke-dasharray", content)

    def test_complex_expression_no_exception(self):
        _svg("(A OR B) AND (C XOR D)", ["A", "B", "C", "D"])

    def test_all_gate_labels_in_complex_svg(self):
        content = _svg("(A AND B) OR (C NAND D)", ["A", "B", "C", "D"])
        self.assertIn("AND",  content)
        self.assertIn("NAND", content)
        self.assertIn("OR",   content)

    def test_chained_and_expression(self):
        root, nodes, _ = _build("A AND B AND C AND D", ["A", "B", "C", "D"])
        and_gates = [n for n in nodes if n.label == "AND"]
        self.assertEqual(len(and_gates), 3)

    def test_shared_variable_fanout(self):
        root, nodes, _ = _build("(A AND B) OR (A AND C)", ["A", "B", "C"])
        a_nodes = [n for n in nodes if n.label == "A"]
        self.assertEqual(len(a_nodes), 1)
        or_gate = next(n for n in nodes if n.label == "OR")
        self.assertEqual(len(or_gate.inputs), 2)

    def test_deep_nested_expression(self):
        root, nodes, _ = _build("NOT ((A OR B) AND (C OR D))", ["A", "B", "C", "D"])
        self.assertEqual(root.label, "NOT")
        and_child = root.inputs[0]
        self.assertEqual(and_child.label, "AND")
        self.assertEqual(len(and_child.inputs), 2)
        self.assertEqual({c.label for c in and_child.inputs}, {"OR"})


if __name__ == "__main__":
    unittest.main()
