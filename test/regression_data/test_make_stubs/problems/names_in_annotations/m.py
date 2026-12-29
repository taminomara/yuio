from __future__ import annotations

import enum
import typing as _t
from datetime import date

__all__ = ["Event", "Task", "load"]

_Key = str | int
_PREFIX = "a"


def load(x: _Key, y: "_PREFIX") -> None: ...


@_t.final
class Event:
    def __init__(self) -> None: ...

    @property
    def date(self) -> date: ...


@_t.final
class Task:
    class _State(enum.Enum): ...

    class _Base: ...

    def _go(self) -> None: ...

    go = _go

    @_t.final
    class Item(_Base): ...

    def state(self) -> _State: ...


def wait(x: Task._State) -> None: ...


__all__ += ["wait"]
