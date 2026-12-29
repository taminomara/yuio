# Generated from pkg/m.py.

import typing as _t

__all__ = ["Keys", "first"]
_Key: _t.TypeAlias = str | int
Keys: _t.TypeAlias = "list[_Key]"
class _Base: ...
_T = _t.TypeVar("_T", bound="_Base")
def first(x: _T) -> _T: ...
