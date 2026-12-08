# Architecture

## Module Map

```
main.py
  └─ ui/console.py          input/output helpers
  └─ ui/menu_controller.py  persistent menu loop
  └─ core/parser.py         tokenize + parse → AST
  └─ core/truth_table.py    generate and store truth table
  └─ operations/kmap.py     K-Map display
  └─ operations/boolean_algebra.py  SymPy simplification
  └─ operations/logic_circuit.py    SVG circuit diagram
  └─ operations/decoder.py  decoder implementation
```

## Modules

### main.py
Entry point. Collects number of variables and Boolean expression from the user, builds the ParsedExpression and TruthTable, then hands both to `run_menu_loop`.

### config.py
Constants: `MAX_INPUT_VARIABLES`, `VARIABLE_NAMES`, output paths. The current limit of
eight variables is intentional because a truth table has `2^n` rows and the K-Map
display is designed for up to eight variables using four-variable slices. Changing
these values affects the whole application. Generated SVG files are resolved
relative to the project directory, not the process's current working directory.

### errors.py
Custom exception hierarchy rooted at `DigitalLogicError`. Allows callers to distinguish parse errors, simplification errors, circuit errors, etc.

### core/ast_nodes.py
Immutable frozen dataclasses: `VariableNode`, `ConstantNode`, `NotNode`, `BinaryNode`. Each has `evaluate(assignment)` and `variables()` methods.

### core/tokenizer.py
Converts raw string to `Token` list. Recognises keywords (AND/OR/NOT/…), symbolic operators (+/*/&/^/~/!/'), identifiers, constants, parentheses. Raises `TokenizerError` for unknown characters.

### core/parser.py
Recursive-descent parser consuming the token list. Implements the precedence grammar (OR < XOR < AND < NOT < postfix). Returns a `ParsedExpression` containing the source string, AST root, and declared variables.

### core/truth_table.py
`generate_truth_table(ast, variables)` iterates all 2^n binary combinations in standard order, evaluates the AST for each, and returns a `TruthTable` with rows, minterms, and maxterms.

### core/sympy_adapter.py
The only file that imports SymPy. Exposes `simplify_from_truth_table(table)` returning SOP, POS, and simplify_logic forms. Also provides `ast_to_sympy` for converting our AST if needed.

### operations/kmap.py
Builds and prints Gray-code K-Map grids. For ≤4 variables, draws directly. For 5–8 variables, slices into multiple 4-variable maps. Uses SymPy SOPform for the authoritative minimised result.

### operations/boolean_algebra.py
Calls `simplify_from_truth_table`, displays SOP/POS/simplified forms, and verifies equivalence against every truth-table row.

### operations/logic_circuit.py
Converts the AST to a graph of `CircuitNode` objects, assigns x/y positions, and
renders an SVG file by writing the required SVG elements. The file is saved to
`output/logic_circuit.svg`, replacing the previous circuit so the file always
contains the latest result. The Tkinter viewer displays the same layout in one
reusable window, updating it for each new circuit.

### operations/decoder.py
Reads minterms from the TruthTable, explains the decoder wiring, prints the Boolean equation, and generates `output/decoder_circuit.svg`.

### ui/console.py
All `input()`/`print()` calls. Provides `get_num_variables()`, `get_boolean_expression()`, `get_menu_choice()`, and `press_enter_to_continue()` with validation loops.

### ui/menu_controller.py
`run_menu_loop(parsed, table)` — while loop dispatching to the four operations. Only exits on choice 5.

## Data Flow

```
User input
  → console.get_num_variables()         → n, variables
  → console.get_boolean_expression()    → expr_str
  → parser.parse(expr_str, variables)   → ParsedExpression (AST)
  → truth_table.generate(ast, vars)     → TruthTable (stored once)
  → menu_controller.run_menu_loop()
       → kmap.run_kmap(table)
       → boolean_algebra.run_boolean_algebra(table, expr)
       → logic_circuit.run_logic_circuit(ast, expr)
       → decoder.run_decoder(table)
```

## Accepted Boolean function input

The parser accepts variable names from the declared list (`A` through `H`),
constants `0` and `1`, parentheses, and case-insensitive operators:

```
AND:  AND, &, *, or implicit adjacency (AB or A B)
OR:   OR, +
NOT:  NOT, ~, !, or postfix apostrophe (A')
XOR:  XOR, ^
XNOR: XNOR
NAND: NAND
NOR:  NOR
```

The precedence from highest to lowest is parentheses, NOT/postfix apostrophe,
AND/NAND, XOR/XNOR, and OR/NOR. Characters and notation outside this list are
rejected with an error and the user is asked to enter the function again.
