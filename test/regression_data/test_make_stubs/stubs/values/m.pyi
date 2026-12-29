# Generated from pkg/m.py.

import typing as _t
from collections.abc import Awaitable, Iterable

__all__ = ["LINES", "Long", "NAMES", "find", "run"]
_T = _t.TypeVar("_T")
_Item: _t.TypeAlias = "tuple[_T, int]"
LINES: _t.Final[int]
NAMES: _t.Final["Iterable[str]"]

def find(
    items: "list[_Item[_T]]",
    start: int = -1,
    end: int = ...,
    kind: type = ...,
) -> "_T | None": ...

def run(a: Awaitable[int]) -> None: ...

@_t.final
class Long:
    second: (
        int  # rows
        | None
    )

    first: (
        dict[str, int]
        | None
    ) = None

    def __init__(self) -> None: ...
