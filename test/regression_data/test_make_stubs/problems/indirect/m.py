import os
import typing as _t
import pkg.shapes
import yuio._typing_ext as _tx

__all__ = ["Below", "Size", "fast", "hidden", "port"]

Size = pkg.shapes.Box

if _t.TYPE_CHECKING or "DOCS" in os.environ:
    port: int
else:
    hidden = 1

if not _t.TYPE_CHECKING:
    hidden = 2

try:
    fast = True
except ImportError:
    hidden = 3


@_tx.open
class Below(pkg.shapes.Closed[int]):
    def __init__(self) -> None:
        self._x, (self._y, self._y._w) = 1, (2, 3)
        if self._x:
            self._late = 1
