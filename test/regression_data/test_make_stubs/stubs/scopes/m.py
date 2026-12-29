import collections.abc
import os.path
import typing as _t
import yuio._typing_ext as _tx
from ._shapes import Item as _Item, Node

__all__ = ["Menu", "Tree"]


class _Key: ...


class _Unused: ...


@_tx.open
class Menu:
    @_tx.sealed
    class Node: ...

    @_t.final
    class Leaf(Node): ...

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
