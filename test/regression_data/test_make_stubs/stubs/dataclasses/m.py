import dataclasses
import typing as _t
from dataclasses import dataclass
from typing import ClassVar as _ClassVar
import yuio._typing_ext as _tx

__all__ = ["Opts", "Token"]


@_t.final
@dataclass(frozen=True)
class Opts:
    name: str
    items: list[int] = dataclasses.field(default_factory=list)
    """
    Items.

    """
    size: int = 1 + 2
    ratio: float = 0.5
    strict: bool = False
    limit: _ClassVar[int] = 5

    def __post_init__(self) -> None: ...


@_tx.internal_init
@_t.final
@dataclass(frozen=True)
class Token:
    text: str = ""
