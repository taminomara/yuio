# Generated from pkg/base.py.

import typing as _t

__all__ = ["Base", "Free"]

class Base:
    def __init_subclass__(cls, *, _yuio_sealed: _t.Literal[True]) -> None: ...

class Free:
    def __init_subclass__(cls, tag: str = "") -> None: ...

class _Middle(Base, _yuio_sealed=True): ...
