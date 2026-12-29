import dataclasses
import typing as _t
import yuio._typing_ext as _tx
from pkg._base import Base

__all__ = ["Box", "Built", "Child", "Config", "File", "Named", "Opts", "Settings"]


@_tx.open
@_t.dataclass_transform()
class Config: ...


@_t.final
@dataclasses.dataclass
class Opts:
    name: str

    def __post_init__(self) -> None:
        self.upper: str = self.name.upper()


@_t.final
class Settings(Config):
    def load(self) -> None:
        self.path: str = ""


@_tx.sealed
@_tx.internal_init
class Built: ...


@_t.final
class Child(Built): ...


@_tx.sealed
class Named(_t.Protocol): ...


@_t.final
class Box:
    class Item: ...


@_t.final
class File(Base):
    def __init__(self) -> None:
        self.size = 2
        with open("x") as self.file:
            pass
        for self.line in "x":
            pass
        self.first, *self.rest = "x"
