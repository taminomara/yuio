# Generated from pkg/m.py.

import typing as _t

__all__ = ["f", "g", "h"]
def f(key: _t.Callable[[int], int] = ..., sep: str = ":") -> int: ...

def g(
    a: dict[str, int],  # why: because
    b: str = "):",
) -> _t.Literal["a:b"]:
    """Do: it."""

def h(x: int = ...) -> None: ...
