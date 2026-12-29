# Generated from pkg/m.py.

import abc
import typing as _t

__all__ = ["Shape", "Square", "Info", "Ctx"]

class _Drawable(abc.ABC):
    @abc.abstractmethod
    def _draw(self) -> str:
        """Draw."""

class Shape(_Drawable):
    """
    Shape.

    """

    def __init_subclass__(cls, *, _yuio_sealed: _t.Literal[True]) -> None: ...
    side: int
    def __init__(self, side: int) -> None: ...
    def _draw(self) -> str: ...

@_t.final
class Square(Shape, _yuio_sealed=True): ...

@_t.final
class Info:
    """
    Info.

    """

    name: str
    """
    Name.

    """

    def __init__(self, *, _yuio_internal: _t.Never) -> None: ...

class _Marker(abc.ABC): ...

@_t.final
class Ctx(_Marker):
    def __init__(self, *, _yuio_internal: _t.Never) -> None: ...
    def width(self) -> int: ...
