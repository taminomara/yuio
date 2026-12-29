# Generated from pkg/m.py.

import contextlib
import functools
import typing as _t

__all__ = ["Menu", "session"]

@contextlib.contextmanager
def session() -> _t.Iterator[None]: ...

@_t.final
class Menu:
    def __init__(self) -> None: ...

    @property
    def size(self) -> int: ...

    @size.setter
    def size(self, value: int) -> None: ...

    @functools.cached_property
    def items(self) -> list[int]: ...

    @classmethod
    def make(cls) -> _t.Self: ...

    @staticmethod
    def check(x: int) -> bool: ...

    @_t.deprecated(
        "use close",
        category=None,
    )
    def quit(self) -> None: ...
