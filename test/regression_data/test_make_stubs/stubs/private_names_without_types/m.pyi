# Generated from pkg/m.py.

import abc
import typing as _t

__all__ = ["Child", "Hook", "Positive", "Sealed", "SealedChild"]
_ZERO = ...
Positive: _t.TypeAlias = _t.Annotated[int, "more than", _ZERO]

class Hook(abc.ABC):
    _limit: int = 1
    """Limit."""

    @abc.abstractmethod
    def _run(self, x: int) -> int:
        """Run."""

@_t.final
class Child(Hook):
    def __init__(self) -> None: ...
    def _run(self, x): ...

class Sealed:
    def __init_subclass__(cls, *, _yuio_sealed: _t.Literal[True]) -> None: ...

@_t.final
class SealedChild(Sealed, _yuio_sealed=True): ...
