from __future__ import annotations

import dataclasses
import enum
import typing as _t
from yuio.config import Config, inline
from ._shapes import Item as _Item, Runner

__all__ = ["Color", "Job", "Key", "Named", "Nested", "Row", "Size"]

T = _t.TypeVar("T")


class _Items(_t.Generic[T]): ...


class Color(enum.Enum):
    _value_: str
    RED = "red"

    def _paint(self) -> None: ...


@_t.final
class Job(Runner):
    def _run(self): ...

    def _stop(self): ...


@_t.final
class Key(_t.Generic[T], _Items[T], _t.Dict["_Item", T]): ...


@_t.final
class Named(_t.Protocol):
    _name: str

    def _rename(self, name: str) -> None: ...


@_t.final
class Nested(Config):
    size: Size = inline(help="Size.")


@_t.final
class Row(_t.TypedDict):
    _id: int


@_t.final
@dataclasses.dataclass
class Size:
    width: _t.Final[int] = 80
    LIMIT: _t.ClassVar[int] = 100
