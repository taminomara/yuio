import typing as _t
import yuio._typing_ext as _tx
from yuio.config import field

__all__ = ["Config", "Included", "Nested", "Pair"]


@_tx.open
@_t.dataclass_transform(field_specifiers=(field,))
class Config:
    level: int = 1


@_tx.open
class Included(Config):
    include: list[str] | None = field(default=None, env="A" + "B")
    kind: _t.ClassVar[str] = "x"


@_t.final
class Nested(Included):
    depth: int = 1 + 2


@_t.final
class Pair(_t.NamedTuple):
    left: int
    right: int = 0
