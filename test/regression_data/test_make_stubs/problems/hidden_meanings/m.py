import typing as _t
from pkg._base import Posix, Renamed, Replaced, Windows

__all__ = ["Box", "Direct", "Last", "Menu", "Other"]


@_t.final
class Last(Replaced): ...


@_t.final
class Direct(Posix): ...


@_t.final
class Menu(Windows): ...


@_t.final
class Other(Renamed): ...


@_t.final
class Box:
    def __init__(self, x: list[int]) -> None:
        self.list: list[int] = x
        self.size: int = 1

    def all(self) -> list[int]: ...

    def int(self) -> None: ...
