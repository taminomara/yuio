import abc
import typing as _t
import yuio._typing_ext as _tx

__all__ = ["Shape", "Square", "Info", "Ctx"]


@_tx.open
class _Drawable(abc.ABC):
    @abc.abstractmethod
    def _draw(self) -> str:
        """Draw."""


@_tx.sealed
class Shape(_Drawable):
    """
    Shape.

    """

    def __init__(self, side: int) -> None:
        self.side: int = side
        self._cache = {}

    def _draw(self) -> str:
        return ""

    def _helper(self) -> int:
        return 1

    def __init_subclass__(cls) -> None: ...


@_t.final
class Square(Shape): ...


@_tx.internal_init
@_t.final
class Info:
    """
    Info.

    """

    def __init__(self, name: str) -> None:
        self.name: str = name
        """
        Name.

        """


class _Marker(abc.ABC):
    @abc.abstractmethod
    def _mark(self) -> None: ...


@_tx.internal_init
@_t.final
class Ctx(_Marker):
    def _mark(self) -> None: ...

    def width(self) -> int:
        return 1
