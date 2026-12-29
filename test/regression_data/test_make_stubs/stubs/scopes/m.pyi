# Generated from pkg/m.py.

import os.path
import typing as _t
from ._shapes import Item as _Item, Node

__all__ = ["Menu", "Tree"]
class _Key: ...

class Menu:
    class Node:
        def __init_subclass__(cls, *, _yuio_sealed: _t.Literal[True]) -> None: ...

    @_t.final
    class Leaf(Node, _yuio_sealed=True): ...

    class _Unused:
        """Hides the one in the module."""

    def get(self, key: _Key, old: _Unused) -> _Item: ...
    def final(self) -> None: ...

    @_t.final
    class Last: ...

@_t.final
class Tree(Node):
    def first(self) -> Menu.Node: ...

    @property
    def path(self) -> os.PathLike[str]: ...

    def property(self) -> None: ...
