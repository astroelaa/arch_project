from __future__ import annotations
from dataclasses import dataclass
from typing import List
from errors import TokenizerError


class TT:
    IDENT   = "IDENT"
    CONST   = "CONST"
    AND     = "AND"
    OR      = "OR"
    NOT     = "NOT"
    XOR     = "XOR"
    XNOR    = "XNOR"
    NAND    = "NAND"
    NOR     = "NOR"
    LPAREN  = "LPAREN"
    RPAREN  = "RPAREN"
    PRIME   = "PRIME"
    EOF     = "EOF"


_KEYWORDS: dict[str, str] = {
    "AND":  TT.AND,
    "OR":   TT.OR,
    "NOT":  TT.NOT,
    "XOR":  TT.XOR,
    "XNOR": TT.XNOR,
    "NAND": TT.NAND,
    "NOR":  TT.NOR,
}


@dataclass(frozen=True)
class Token:
    type: str
    value: str
    pos: int


def tokenize(source: str) -> List[Token]:
    tokens: List[Token] = []
    i = 0
    n = len(source)

    while i < n:
        ch = source[i]

        if ch.isspace():
            i += 1
            continue

        if ch.isalpha():
            j = i
            while j < n and (source[j].isalpha() or source[j].isdigit()):
                j += 1
            word = source[i:j]
            upper = word.upper()
            tt = _KEYWORDS.get(upper, TT.IDENT)
            tokens.append(Token(tt, word, i))
            i = j
            continue

        if ch.isdigit():
            if ch not in ("0", "1"):
                raise TokenizerError(
                    f"Position {i}: Only constants 0 and 1 are supported, got '{ch}'."
                )
            tokens.append(Token(TT.CONST, ch, i))
            i += 1
            continue

        if ch == "+":
            tokens.append(Token(TT.OR, ch, i))
        elif ch in ("*", "&"):
            tokens.append(Token(TT.AND, ch, i))
        elif ch == "^":
            tokens.append(Token(TT.XOR, ch, i))
        elif ch in ("~", "!"):
            tokens.append(Token(TT.NOT, ch, i))
        elif ch == "'":
            tokens.append(Token(TT.PRIME, ch, i))
        elif ch == "(":
            tokens.append(Token(TT.LPAREN, ch, i))
        elif ch == ")":
            tokens.append(Token(TT.RPAREN, ch, i))
        else:
            raise TokenizerError(
                f"Position {i}: Unrecognised character '{ch}'."
            )

        i += 1

    tokens.append(Token(TT.EOF, "", n))
    return tokens
