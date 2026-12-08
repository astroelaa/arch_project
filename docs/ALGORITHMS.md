# Algorithms

## Tokenization
The tokenizer scans the source string left-to-right character by character.
- Alphabetic sequences are read as words; matched against a keyword table (AND, OR, NOT, XOR, XNOR, NAND, NOR). Unmatched words become IDENT tokens.
- Single-character symbols (+, *, &, ^, ~, !, ', (, )) produce their token types directly.
- Digits 0 and 1 produce CONST tokens; any other digit raises TokenizerError.
- Whitespace is skipped.
- A sentinel EOF token is appended.

## Expression Parsing
A recursive-descent parser implements this precedence grammar (lowest to highest):

```
expr     → or_expr
or_expr  → xor_expr  ( (OR | NOR)  xor_expr  )*
xor_expr → and_expr  ( (XOR | XNOR) and_expr )*
and_expr → unary     ( (AND | NAND | implicit) unary )*
unary    → NOT unary | postfix
postfix  → primary prime*
primary  → IDENT | CONST | '(' expr ')'
```

Implicit AND is detected in `_parse_and`: if the next token can start a primary (IDENT, CONST, LPAREN) but no explicit operator has been consumed, an AND node is inserted.

## AST Evaluation
Each node recursively calls `evaluate(assignment)`:
- VariableNode: looks up its name in the assignment dict.
- ConstantNode: returns 0 or 1 directly.
- NotNode: returns `1 - operand.evaluate(...)`.
- BinaryNode: evaluates both children, then applies bitwise logic.

## Truth Table Generation
For n variables, iterate i from 0 to 2^n − 1. For each i, extract bit j (from MSB to LSB) as `(i >> (n-1-j)) & 1` to produce the assignment. Evaluate the AST. Store (assignment, output) pairs. Collect minterms (output=1) and maxterms (output=0).

## Gray-Code K-Map Representation
The standard reflected Gray code for k bits is:
- 1 bit: [0, 1]
- 2 bits: [0, 1, 3, 2] (binary: 00, 01, 11, 10)

Adjacent cells differ by exactly one bit, making groups of 1s correspond to simplified Boolean terms. For 3-variable maps: rows use 2-bit Gray code, columns use 1-bit. For 4-variable: both axes use 2-bit Gray code. A minterm index is reconstructed as `(row_gray << n_col_bits) | col_gray`.

## Boolean Minimisation (SymPy)
`SOPform(vars, minterms)` returns a minimal sum-of-products.
`POSform(vars, minterms)` returns a minimal product-of-sums.
`simplify_logic(expr, form="dnf")` applies Boolean algebra identities.

The results are verified by substituting each truth-table row's assignment into the SymPy SOP expression and comparing with the stored output.

## Logic Circuit Construction
The AST is mapped to a tree of `_Node` objects (one per AST node). Leaf nodes (variables, constants) have no inputs. Gate nodes reference their child `_Node` objects as inputs. A depth-first traversal assigns y positions to leaves (using a shared counter) and x positions to inner nodes (rightmost child's output x + gap). The SVG is generated using `xml.etree.ElementTree`, drawing rectangles for gates, text for labels, and lines for wires.

## Decoder Implementation
A k-to-2^k decoder has 2^k outputs, one per minterm. For each minterm m where F=1:
- Extract the k-bit binary pattern of m.
- Connect that decoder output (D_m) to an OR gate.
The OR gate output equals F. The minterm indices are read directly from the stored TruthTable — never hardcoded or estimated.

