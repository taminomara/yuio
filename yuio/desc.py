# Yuio project, MIT license.
#
# https://github.com/taminomara/yuio/
#
# You're free to copy this file to your project and edit it for your needs,
# just keep this copyright line please :3

"""
A small tree that describes what input a parser accepts.

Parsers return these nodes to describe their expected input. Converting a node
to :class:`str` gives its plain single-line form, such as ``{a|b|<int>}``.

.. autoclass:: Desc
    :members:

.. autoclass:: Metavar
    :members:

.. autoclass:: Text
    :members:

.. autoclass:: Choice
    :members:

.. autoclass:: List
    :members:

.. autoclass:: Tuple
    :members:

"""

from __future__ import annotations

import abc
import dataclasses
import re
from dataclasses import dataclass

__all__ = [
    "Choice",
    "Desc",
    "List",
    "Metavar",
    "Text",
    "Tuple",
]

_METAVAR_RE = re.compile(r"^<[^<>]+>$")


class Desc(abc.ABC):
    """
    Base class for description nodes.

    """

    __slots__ = ()

    @abc.abstractmethod
    def __str__(self) -> str:
        raise NotImplementedError()

    def is_discardable(self) -> bool:
        """
        Whether this node carries no useful information and can be dropped
        when it's a part of a bigger description.

        """

        return False

    @staticmethod
    def of(value: str | Desc, /) -> Desc:
        """
        Convert a string to a description node.

        A string like ``"<name>"`` becomes a :class:`Metavar`, any other string
        becomes a :class:`Text`. Nodes are returned as is.

        """

        if isinstance(value, Desc):
            return value
        if _METAVAR_RE.match(value):
            return Metavar(value[1:-1])
        return Text(value)


@dataclass(frozen=True, slots=True)
class Metavar(Desc):
    """
    A placeholder for a value, rendered as ``<name>``.

    """

    name: str
    """
    Placeholder name, without angle brackets.

    """

    discardable: bool = dataclasses.field(default=False, kw_only=True)
    """
    Whether this is a generic placeholder that can be dropped
    from a bigger description.

    """

    def __str__(self) -> str:
        return f"<{self.name}>"

    def is_discardable(self) -> bool:
        return self.discardable


@dataclass(frozen=True, slots=True)
class Text(Desc):
    """
    Free-form text, rendered as is.

    """

    text: str
    """
    Text contents.

    """

    def __str__(self) -> str:
        return self.text


@dataclass(frozen=True, slots=True)
class Choice(Desc):
    """
    One of several alternatives, rendered as ``{a|b}``.

    Nested choices are flattened into this one.

    """

    items: tuple[str | Desc, ...]
    """
    Alternatives. Strings are literal values.

    """

    def __post_init__(self):
        items: list[str | Desc] = []
        for item in self.items:
            if isinstance(item, Choice):
                # Nested choices are already flat.
                items.extend(item.items)
            else:
                items.append(item)
        object.__setattr__(self, "items", tuple(items))

    def __str__(self) -> str:
        if len(self.items) == 1:
            return str(self.items[0])
        return "{" + "|".join(map(str, self.items)) + "}"

    def is_discardable(self) -> bool:
        return not self.items


@dataclass(frozen=True, slots=True)
class List(Desc):
    """
    Several repetitions of an item, rendered as ``item[,...]``.

    """

    item: Desc
    """
    Description of a single item.

    """

    delimiter: str | None
    """
    Item delimiter, :data:`None` means whitespace.

    """

    def __str__(self) -> str:
        delimiter = self.delimiter if self.delimiter is not None else " "
        return f"{self.item}[{delimiter}...]"


@dataclass(frozen=True, slots=True)
class Tuple(Desc):
    """
    A fixed sequence of items, rendered as items joined by the delimiter.

    """

    items: tuple[Desc, ...]
    """
    Descriptions of tuple elements.

    """

    delimiter: str
    """
    Element delimiter.

    """

    def __str__(self) -> str:
        return self.delimiter.join(map(str, self.items))
