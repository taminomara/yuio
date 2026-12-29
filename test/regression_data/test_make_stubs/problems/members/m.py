import typing as _t

__all__ = ["Box", "Child"]


@_t.final
class Box:
    LIMIT = 3
    MAX: _t.Final = 3
    total: _t.ClassVar = 3

    def __init__(self, size: int, flag, *rest: int) -> None:
        self.size = size
        self.flag = flag
        self.count = 1
        self._cache = {}
        self.rest = rest

    def get(self, key):
        return self.count

    @staticmethod
    def make(kind) -> None: ...

    def _hidden(self, x):
        self = x
        return x


@_t.final
class Child(Box):
    LIMIT = 4
    """
    Limit.

    """

    def all(*args, **kwargs) -> None: ...
