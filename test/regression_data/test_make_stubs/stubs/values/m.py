import typing as _t
from collections.abc import (
    Awaitable,
    Generator,
    Iterable,
)

__all__ = ["LINES", "Long", "NAMES", "find", "run"]

_T = _t.TypeVar("_T")
_ANY = 1
_Item: _t.TypeAlias = "tuple[_T, int]"
LINES: _t.Final[int] = 1
NAMES: _t.Final["Iterable[str]"] = []


def find(
    items: "list[_Item[_T]]",
    start: int = -1,
    end: int = _ANY,
    kind: type = _t.Any,
) -> "_T | None":
    return None


def run(a: Awaitable[int]) -> None: ...


@_t.final
class Long:
    first: (
        dict[str, int]
        | None
    ) = None

    def __init__(self) -> None:
        self.second: (
            int  # rows
            | None
        ) = None
