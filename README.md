# Boolean Logic Analyzer

A Python console application for entering Boolean expressions and exploring their truth tables, minimized forms, Karnaugh maps, decoder implementations, and logic circuit diagrams.

## Features

- Parse Boolean expressions with variables, constants, parentheses, and operator aliases.
- Generate truth tables with minterms and maxterms.
- Display Karnaugh maps for up to eight variables.
- Simplify expressions into sum-of-products, product-of-sums, and equivalent forms using SymPy.
- Build and display logic circuit diagrams as SVG, with an optional Tkinter viewer.
- Generate decoder circuit diagrams from truth table minterms.

## Requirements

- Python 3.10 or newer
- SymPy 1.12 or newer (installed from `requirements.txt`)
- Tkinter for the optional graphical circuit viewer (often included with desktop Python distributions)

## Setup and run

```bash
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# macOS/Linux: source .venv/bin/activate
python -m pip install -r requirements.txt
python main.py
```

The app prompts for a variable count and a Boolean expression, prints its truth table, then offers analysis and circuit operations through a menu.

## Expression operators

The parser accepts word and symbolic forms. Supported word operators include `AND`, `OR`, `NOT`, `XOR`, `XNOR`, `NAND`, and `NOR`. Common symbols include `+` (OR), `*` or `&` (AND), `^` (XOR), `~` or `!` (NOT), and postfix prime (`'`) (NOT). Adjacent terms imply AND, so `AB` means `A AND B`. Parentheses control grouping. Operator precedence is OR, XOR, AND, unary NOT, then postfix prime.

Use the variables offered by the application (up to eight), and constants `0` and `1`.

## Project layout

- `main.py` — application entry point and interaction flow.
- `core/` — tokenizer, parser, expression tree, truth table, and SymPy adapter.
- `operations/` — Boolean simplification, Karnaugh maps, decoder and logic circuit generation/viewing.
- `ui/` — console prompts and menu dispatch.
- `tests/` — automated unit tests for parsing, truth tables, operations, and menus.
- `docs/ARCHITECTURE.md` — module responsibilities and data flow.
- `docs/ALGORITHMS.md` — parsing, minimization, and circuit algorithm notes.

Circuit diagrams are written under `output/` when generated; see `config.py` for configured output paths.

## Tests

Run the suite from the project root with:

```bash
python -m pytest
```

## Documentation

See [Architecture](docs/ARCHITECTURE.md) and [Algorithms](docs/ALGORITHMS.md) for implementation details.
