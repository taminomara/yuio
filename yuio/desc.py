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

.. autoclass:: Concat
    :members:

.. autoclass:: Optional
    :members:

.. autoclass:: Ellipsis
    :members:

"""

from __future__ import annotations

import abc
import dataclasses
import re
from collections.abc import Iterable
from dataclasses import dataclass

import yuio.string

__all__ = [
    "Choice",
    "Concat",
    "Desc",
    "Ellipsis",
    "List",
    "Metavar",
    "Optional",
    "Text",
    "Tuple",
]

_METAVAR_RE = re.compile(r"<[^<>]+>")
_width = yuio.string.line_width


def _append_punct(
    res: yuio.string.ColorizedString, ctx: yuio.string.ReprContext, s: str
):
    res.append_color(ctx.get_color("hl/punct:sh-usage"))
    res.append_str(s)


def _append_value(
    res: yuio.string.ColorizedString, ctx: yuio.string.ReprContext, s: str
):
    res.append_color(ctx.get_color("hl/value:sh-usage"))
    res.append_str(s)


def _append_token(
    res: yuio.string.ColorizedString,
    ctx: yuio.string.ReprContext,
    s: str,
    color: str,
):
    res.append_color(ctx.get_color(color))
    res.start_no_wrap()
    res.append_str(s)
    res.end_no_wrap()


class Desc(abc.ABC):
    """
    Base class for description nodes.

    """

    __slots__ = ()

    @abc.abstractmethod
    def __str__(self) -> str:
        raise NotImplementedError()

    @abc.abstractmethod
    def __colorized_str__(
        self, ctx: yuio.string.ReprContext, /
    ) -> yuio.string.ColorizedString:
        raise NotImplementedError()

    def is_discardable(self) -> bool:
        """
        Whether this node carries no useful information. Prompts show no hint
        for such a node; CLI help still names it.

        """

        return False

    @abc.abstractmethod
    def truncate(self, width: int, /) -> Desc:
        """
        Shorten this node so that its plain form fits into ``width`` columns.

        Choices and tuples drop whole values, replacing them with
        an :class:`Ellipsis`; a :class:`Concat` is kept whole or replaced
        with an :class:`Ellipsis`. A node that fits is returned as is.

        """

        raise NotImplementedError()

    @staticmethod
    def of(value: str | Desc, /) -> Desc:
        """
        Convert a string to a description node.

        A string like ``"<name>"`` becomes a :class:`Metavar`, any other string
        becomes a :class:`Text`. Nodes are returned as is.

        """

        if isinstance(value, Desc):
            return value
        if _METAVAR_RE.fullmatch(value):
            return Metavar(value)
        return Text(value)


@dataclass(frozen=True, slots=True)
class Metavar(Desc):
    """
    Text that stands in for a value, such as ``<int>`` or ``HH``.

    """

    name: str
    """
    Placeholder text, rendered as is.

    """

    discardable: bool = dataclasses.field(default=False, kw_only=True)
    """
    Whether this is a generic placeholder. Prompts show no hint for it;
    CLI help still names it.

    """

    def __str__(self) -> str:
        return self.name

    def __colorized_str__(
        self, ctx: yuio.string.ReprContext, /
    ) -> yuio.string.ColorizedString:
        res = yuio.string.ColorizedString()
        _append_token(res, ctx, self.name, "hl/metavar:sh-usage")
        return res

    def is_discardable(self) -> bool:
        return self.discardable

    def truncate(self, width: int, /) -> Desc:
        return _truncate_token(self, width)


@dataclass(frozen=True, slots=True)
class Text(Desc):
    """
    Text the user types as written, such as a literal value or a delimiter.

    """

    text: str
    """
    Text contents.

    """

    def __str__(self) -> str:
        return self.text

    def __colorized_str__(
        self, ctx: yuio.string.ReprContext, /
    ) -> yuio.string.ColorizedString:
        res = yuio.string.ColorizedString()
        _append_token(res, ctx, self.text, "hl/value:sh-usage")
        return res

    def truncate(self, width: int, /) -> Desc:
        return _truncate_token(self, width)


@dataclass(frozen=True, slots=True, init=False)
class Choice(Desc):
    """
    Choice(items: Iterable[str | Desc], /)

    One of several alternatives, rendered as ``{a|b}``.

    Strings become :class:`Text` nodes, nested choices are flattened
    into this one.

    """

    items: tuple[Desc, ...]
    """
    Alternatives.

    """

    def __init__(self, items: Iterable[str | Desc], /):
        flat: list[Desc] = []
        for item in items:
            if isinstance(item, str):
                flat.append(Text(item))
            elif isinstance(item, Choice):
                flat.extend(item.items)
            else:
                flat.append(item)
        object.__setattr__(self, "items", tuple(flat))

    def __str__(self) -> str:
        return self._plain(braces=len(self.items) != 1)

    def __colorized_str__(
        self, ctx: yuio.string.ReprContext, /
    ) -> yuio.string.ColorizedString:
        return self._render(ctx, braces=len(self.items) != 1)

    def _plain(self, *, braces: bool) -> str:
        body = "|".join(map(str, self.items))
        return "{" + body + "}" if braces else body

    def _render(
        self, ctx: yuio.string.ReprContext, *, braces: bool
    ) -> yuio.string.ColorizedString:
        res = yuio.string.ColorizedString()
        if braces:
            _append_punct(res, ctx, "{")
        for i, item in enumerate(self.items):
            if i > 0:
                _append_punct(res, ctx, "|")
            res.append_colorized_str(ctx.str(item))
        if braces:
            _append_punct(res, ctx, "}")
        return res

    def is_discardable(self) -> bool:
        return not self.items

    def truncate(self, width: int, /) -> Desc:
        if _width(str(self)) <= width:
            return self
        for n in range(len(self.items) - 1, 0, -1):
            res = Choice(self.items[:n] + (Ellipsis(),))
            if _width(str(res)) <= width:
                return res
        if self.items:
            first = _truncate_first(self.items[0], width - _width("{|…}"))
            if first is not None:
                return Choice((first, Ellipsis()))
        return Choice((Ellipsis(),))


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
        return f"{self.item}{self._tail()}"

    def __colorized_str__(
        self, ctx: yuio.string.ReprContext, /
    ) -> yuio.string.ColorizedString:
        res = yuio.string.ColorizedString()
        res.append_colorized_str(ctx.str(self.item))
        _append_punct(res, ctx, "[")
        _append_value(res, ctx, self.delimiter if self.delimiter is not None else " ")
        _append_punct(res, ctx, "...]")
        return res

    def truncate(self, width: int, /) -> Desc:
        if _width(str(self)) <= width:
            return self
        return List(self.item.truncate(width - _width(self._tail())), self.delimiter)

    def _tail(self) -> str:
        delimiter = self.delimiter if self.delimiter is not None else " "
        return f"[{delimiter}...]"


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

    def __colorized_str__(
        self, ctx: yuio.string.ReprContext, /
    ) -> yuio.string.ColorizedString:
        res = yuio.string.ColorizedString()
        for i, item in enumerate(self.items):
            if i > 0:
                _append_value(res, ctx, self.delimiter)
            res.append_colorized_str(ctx.str(item))
        return res

    def truncate(self, width: int, /) -> Desc:
        if _width(str(self)) <= width:
            return self
        for n in range(len(self.items) - 1, 0, -1):
            res = Tuple(self.items[:n] + (Ellipsis(),), self.delimiter)
            if _width(str(res)) <= width:
                return res
        if self.items:
            first = _truncate_first(self.items[0], width - _width(self.delimiter) - 1)
            if first is not None and str(first).endswith("…"):
                # The cut item already says the rest is gone.
                return Tuple((first,), self.delimiter)
            if first is not None:
                return Tuple((first, Ellipsis()), self.delimiter)
        return Tuple((Ellipsis(),), self.delimiter)


@dataclass(frozen=True, slots=True)
class Concat(Desc):
    """
    Parts of a single value written one after another, such as ``HH:MM:SS``.

    Unlike a :class:`Tuple`, the parts never stand for separate arguments,
    and truncation keeps them whole or drops them all.

    """

    items: tuple[Desc, ...]
    """
    Parts of the value.

    """

    def __str__(self) -> str:
        return "".join(map(str, self.items))

    def __colorized_str__(
        self, ctx: yuio.string.ReprContext, /
    ) -> yuio.string.ColorizedString:
        res = yuio.string.ColorizedString()
        for item in self.items:
            res.append_colorized_str(ctx.str(item))
        return res

    def truncate(self, width: int, /) -> Desc:
        if _width(str(self)) <= width:
            return self
        return Ellipsis()


@dataclass(frozen=True, slots=True)
class Optional(Desc):
    """
    A part that can be left out, rendered as ``[item]``.

    """

    item: Desc
    """
    Description of the optional part.

    """

    def __str__(self) -> str:
        # The brackets already group a choice, so it needs no braces.
        if isinstance(self.item, Choice):
            return "[" + self.item._plain(braces=False) + "]"
        return f"[{self.item}]"

    def __colorized_str__(
        self, ctx: yuio.string.ReprContext, /
    ) -> yuio.string.ColorizedString:
        res = yuio.string.ColorizedString()
        _append_punct(res, ctx, "[")
        if isinstance(self.item, Choice):
            res.append_colorized_str(self.item._render(ctx, braces=False))
        else:
            res.append_colorized_str(ctx.str(self.item))
        _append_punct(res, ctx, "]")
        return res

    def is_discardable(self) -> bool:
        return self.item.is_discardable()

    def truncate(self, width: int, /) -> Desc:
        if _width(str(self)) <= width:
            return self
        return Optional(self.item.truncate(width - 2))


@dataclass(frozen=True, slots=True)
class Ellipsis(Desc):
    """
    Marks values dropped by :meth:`Desc.truncate`, rendered as ``…``.

    """

    def __str__(self) -> str:
        return "…"

    def __colorized_str__(
        self, ctx: yuio.string.ReprContext, /
    ) -> yuio.string.ColorizedString:
        res = yuio.string.ColorizedString()
        _append_punct(res, ctx, "…")
        return res

    def truncate(self, width: int, /) -> Desc:
        return self


def _truncate_first(node: Desc, width: int) -> Desc | None:
    # `None` when the node can't keep anything besides `…` within `width`.
    res = node.truncate(width)
    text = str(res)
    if text == "…" or _width(text) > width:
        return None
    return res


def _truncate_token(node: Metavar | Text, width: int) -> Desc:
    text = str(node)
    if _width(text) <= width:
        return node
    kept = ""
    for c in text:
        if _width(kept + c) > width - 1:
            break
        kept += c
    if not kept:
        return Ellipsis()
    head = Metavar(kept) if isinstance(node, Metavar) else Text(kept)
    return Concat((head, Ellipsis()))
