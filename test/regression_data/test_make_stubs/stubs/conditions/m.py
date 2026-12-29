import sys
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import typing_extensions as _t
else:
    from pkg import _typing as _t

if sys.platform == "linux":
    import termios

    def _read() -> bytes:
        return termios.tcgetattr(0)

try:
    import json
except ImportError:
    raise RuntimeError("no json")

__all__ = ["load", "stream"]

if TYPE_CHECKING:
    stream: _t.Final[int] = ...  # type: ignore

if not TYPE_CHECKING:
    stream = 1


def load(x: json.JSONDecoder) -> None: ...
