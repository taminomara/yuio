# Generated from pkg/m.py.

import typing as _t

__all__ = ["get"]

@_t.overload
def get(x: int) -> int:
    """
    Get it.

    """

@_t.overload
def get(x: str) -> str: ...
