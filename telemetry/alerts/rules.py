from __future__ import annotations

from typing import Callable

OPS = {
    ">": lambda a, b: a > b,
    ">=": lambda a, b: a >= b,
    "<": lambda a, b: a < b,
    "<=": lambda a, b: a <= b,
    "==": lambda a, b: a == b,
    "!=": lambda a, b: a != b,
}


def get_op(op: str) -> Callable[[float, float], bool]:
    if op not in OPS:
        raise ValueError(f"Unsupported op: {op}. Supported: {', '.join(OPS.keys())}")
    return OPS[op]
