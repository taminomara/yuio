import typing as _t
import yuio._typing_ext as _tx

__all__ = ["Base", "Free"]


@_tx.sealed
class Base: ...


@_tx.open
class Free:
    def __init_subclass__(cls, tag: str = "") -> None: ...


class _Middle(Base): ...
