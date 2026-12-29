import functools
import typing as _t
from pkg import _tools
from pkg._tools import inject
from yuio._typing_ext import sealed as closed

__all__ = ["NotFinal", "Renamed", "size", "start", "stop", "wait"]


@functools.lru_cache(maxsize=1)
def size() -> int:
    return 1


@inject
def start(x: int) -> None: ...


@_tools.final
class NotFinal: ...


@closed
class Renamed: ...


@(lambda function: function)
def stop() -> None: ...


@missing
def wait() -> None: ...
