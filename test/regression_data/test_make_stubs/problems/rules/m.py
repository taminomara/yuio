import enum
import typing as _t
import yuio._typing_ext as _tx

__all__: list[str] = [
    "Alias", "BARE", "Below", "Both", "Choice", "Closed", "Enum", "Kind",
    "LIMIT", "NoMarker", "Proto", "SIZE", "T", "TwoMarkers", "UserId",
]
__all__ += ["count", "join", "run"]

T = _t.TypeVar("T")
Alias: _t.TypeAlias = int
UserId = _t.NewType("UserId", int)
SIZE: _t.Final[int] = 3
BARE: _t.Final = 3
LIMIT = 10
count: int = 1
_private = 1


def run(x: int) -> int:
    return x


join = run


class Kind(enum.Enum):
    A = 1


class NoMarker: ...


@_t.final
@_tx.open
class TwoMarkers: ...


@_tx.sealed
class Closed: ...


@_tx.open
class Below(Closed): ...


@_tx.internal_init
@_tx.open
class Both: ...


@_tx.sealed
class Enum: ...


class Choice(Enum): ...


@_tx.open
class Proto:
    class Closed: ...

    def __init__(self) -> None:
        self._size: int = 1
        self._yuio_internal__cache: int = 1
        self.__old: int = 1

    def _draw(self) -> None: ...

    def _documented(self) -> None:
        """Draw."""


@_tx.open
class ProtoChild(Proto):
    def _documented(self) -> None: ...


class _Base: ...


@_tx.open
class BaseChild(_Base): ...
