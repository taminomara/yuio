import dataclasses
import os
import typing as _t

__all__ = ["Other", "Point", "SEP", "SIZE", "TOTAL", "join"]

SIZE: _t.Final[int] = 1
TOTAL = SIZE
SEP = os.sep


def _join(x: int) -> int:
    return x


join = _join


@_t.final
@dataclasses.dataclass
class Point:
    x: int
    _y: int
    _z: int = dataclasses.field(default=0, init=False)
    _w: _t.ClassVar[int] = 1


Other = Point
