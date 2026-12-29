import abc
import typing as _t
import yuio._typing_ext as _tx

__all__ = ["Child", "Hook", "Positive", "Sealed", "SealedChild"]

_ZERO = int("0")
Positive: _t.TypeAlias = _t.Annotated[int, "more than", _ZERO]


@_tx.open
class Hook(abc.ABC):
    _limit: int = 1
    """Limit."""

    @abc.abstractmethod
    def _run(self, x: int) -> int:
        """Run."""


@_t.final
class Child(Hook):
    _limit = 2

    def __init__(self) -> None:
        self._cache = {}

    def _run(self, x):
        return x


@_tx.sealed
class Sealed:
    def _go(self, x): ...


@_t.final
class SealedChild(Sealed):
    def _go(self, x): ...
