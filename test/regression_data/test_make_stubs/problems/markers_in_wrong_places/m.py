import enum
import typing as _t
import yuio._typing_ext as _tx
from pkg._base import Error

__all__ = ["Code", "Color", "LoadError", "Note", "SaveError"]


class Code(ValueError, enum.Enum): ...


@_t.final
class Color(enum.Enum): ...


@_t.final
class LoadError(Error): ...


@_tx.sealed
class Note(UserWarning): ...


@_tx.open
class SaveError(OSError): ...
