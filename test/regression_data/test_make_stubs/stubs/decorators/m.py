import contextlib
import functools
import typing as _t
from yuio.widget import bind

__all__ = ["Menu", "session"]


@contextlib.contextmanager
def session() -> _t.Iterator[None]:
    yield


@_t.final
class Menu:
    def __init__(self) -> None:
        self.size = 1

    @property
    def size(self) -> int:
        return 1

    @size.setter
    def size(self, value: int) -> None: ...

    @functools.cached_property
    def items(self) -> list[int]:
        return []

    @classmethod
    def make(cls) -> _t.Self:
        return cls()

    @staticmethod
    def check(x: int) -> bool:
        return True

    @bind("q")
    @_t.deprecated(
        "use close",
        category=None,
    )
    def quit(self) -> None: ...
