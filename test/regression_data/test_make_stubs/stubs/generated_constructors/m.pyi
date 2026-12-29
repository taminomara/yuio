# Generated from pkg/m.py.

import typing as _t
from yuio.config import field

__all__ = ["Config", "Included", "Nested", "Pair"]

@_t.dataclass_transform(field_specifiers=(field,))
class Config:
    level: int = 1

class Included(Config):
    include: list[str] | None = field(default=None, env=...)
    kind: _t.ClassVar[str]

@_t.final
class Nested(Included):
    depth: int = ...

@_t.final
class Pair(_t.NamedTuple):
    left: int
    right: int = 0
