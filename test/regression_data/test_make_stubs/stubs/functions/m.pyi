# License.
#
# pyright: strict

# Generated from pkg/m.py.

"""Módulo."""

import typing as _t

__all__ = ["add", "wait", "pick", "Alias", "join", "LIMIT", "T"]

LIMIT: _t.Final[int]
"""
Upper limit.

"""

T = _t.TypeVar("T")
_Key: _t.TypeAlias = str | int
Alias: _t.TypeAlias = dict[_Key, int]

def add(a: int, b: int = 1, *, home: str = ..., mode: str = "fast") -> int:
    """
    Add.

    """

def wait(n: int) -> None: ...
def pick(x: T, /) -> T: ...  # type: ignore[misc]
join = add
