# Generated from pkg/m.py.

import dataclasses
import typing as _t
from dataclasses import dataclass
from typing import ClassVar as _ClassVar

__all__ = ["Opts", "Token"]

@_t.final
@dataclass(frozen=True)
class Opts:
    name: str

    items: list[int] = dataclasses.field(default_factory=list)
    """
    Items.

    """

    size: int = ...
    ratio: float = 0.5
    strict: bool = False
    limit: _ClassVar[int]

@_t.final
@dataclass(frozen=True)
class Token:
    def __init__(self, *, _yuio_internal: _t.Never) -> None: ...
    text: str = ""
