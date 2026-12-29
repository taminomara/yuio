# Generated from pkg/m.py.

import enum
import typing as _t

__all__ = ["Ctx", "Color", "make"]
X = _t.TypeVar("X")

class _Impl(_t.Generic[X]):
    def go(self) -> None: ...

class Color(enum.Enum):
    """
    Color.

    """

    RED = "red"
    """
    Red.

    """

@_t.final
class Ctx(_Impl[int]):
    def parts(self) -> dict[str, _Impl[int]]: ...

def make(
    a: int,  # first
    b: str,
) -> Ctx: ...
