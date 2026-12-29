# License.
#
# pyright: strict

"""Módulo."""

from __future__ import annotations

import os
import typing as _t

__all__ = ["add", "wait", "pick", "Alias", "join", "LIMIT", "T"]

LIMIT: _t.Final[int] = 10
"""
Upper limit.

"""

T = _t.TypeVar("T")
_Key: _t.TypeAlias = str | int
Alias: _t.TypeAlias = dict[_Key, int]


def add(a: int, b: int = 1, *, home: str = os.sep * 2, mode: str = "fast") -> int:
    """
    Add.

    """

    # Not in the stub.
    return a + b


def wait(n: int):
    os.getpid()


def pick(x: T, /) -> T:  # type: ignore[misc]
    return x


def _hidden() -> None: ...


join = add
