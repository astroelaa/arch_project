from __future__ import annotations
import os
import sys

from config import APP_TITLE, APP_VERSION, MAX_INPUT_VARIABLES, MIN_INPUT_VARIABLES


def clear_screen() -> None:
    os.system("cls" if os.name == "nt" else "clear")


def print_banner() -> None:
    print()
    print("=" * 55)
    print(f"  {APP_TITLE}  v{APP_VERSION}")
    print("=" * 55)
    print()


def prompt(message: str) -> str:
    try:
        return input(message).strip()
    except (EOFError, KeyboardInterrupt):
        print("\n  Interrupted. Exiting.")
        sys.exit(0)


def get_num_variables() -> int:
    while True:
        raw = prompt(
            f"Enter the number of input variables ({MIN_INPUT_VARIABLES}–{MAX_INPUT_VARIABLES}): "
        )
        try:
            n = int(raw)
        except ValueError:
            print(f"  [ERROR] '{raw}' is not an integer. Please try again.\n")
            continue
        if n < MIN_INPUT_VARIABLES:
            print(f"  [ERROR] Must be at least {MIN_INPUT_VARIABLES}. Please try again.\n")
        elif n > MAX_INPUT_VARIABLES:
            print(f"  [ERROR] Maximum supported is {MAX_INPUT_VARIABLES}. Please try again.\n")
        else:
            return n


def get_boolean_expression(variables: list[str]) -> str:
    var_list = ", ".join(variables)
    print(f"  Variables assigned: {var_list}")
    print()
    while True:
        raw = prompt("Enter your Boolean function: ")
        if raw:
            return raw
        print("  [ERROR] Expression cannot be empty. Please try again.\n")


def print_menu() -> None:
    print()
    print("=" * 42)
    print("  DIGITAL LOGIC MENU")
    print("=" * 42)
    print("  1. Simplify using K-Map")
    print("  2. Simplify using Boolean Algebra")
    print("  3. Draw Logic Circuit")
    print("  4. Implement using a Decoder")
    print("  5. Exit")
    print("  6. Enter a new function")
    print("=" * 42)


def get_menu_choice() -> int:
    while True:
        raw = prompt("  Enter your choice (1–6): ")
        try:
            choice = int(raw)
        except ValueError:
            print(f"  [ERROR] '{raw}' is not a valid choice. Enter 1 to 6.\n")
            continue
        if 1 <= choice <= 6:
            return choice
        print(f"  [ERROR] Choice must be between 1 and 6. Got {raw}.\n")


def press_enter_to_continue() -> None:
    prompt("\n  Press Enter to return to the menu...")
