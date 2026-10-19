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

import yuio.string

__all__ = [
    "Choice",
    "Desc",
    "List",
    "Metavar",
    "Text",
    "Tuple",
]

_METAVAR_RE = re.compile(r"<[^<>]+>")
_TEXT_PUNCT_RE = re.compile(r"((?:[{}()[\]\\;!&|]|\s)+)")


def _append_punct(
    res: yuio.string.ColorizedString, ctx: yuio.string.ReprContext, s: str
):
    res.append_color(ctx.get_color("hl/punct:sh-usage"))
    res.append_str(s)


def _append_value(
    res: yuio.string.ColorizedString, ctx: yuio.string.ReprContext, s: str
):
    res.append_color(ctx.get_color("hl/metavar:sh-usage"))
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

    def __colorized_str__(
        self, ctx: yuio.string.ReprContext, /
    ) -> yuio.string.ColorizedString:
        return self._render(ctx, 0)

    @abc.abstractmethod
    def _render(
        self, ctx: yuio.string.ReprContext, indent: int
    ) -> yuio.string.ColorizedString:
        # `indent` is the indentation of the line where this node starts.
        raise NotImplementedError()

    def _breaks(self, ctx: yuio.string.ReprContext, indent: int) -> bool:
        return (
            ctx.multiline
            and ctx.width is not None
            and len(str(self)) > ctx.width - indent
        )

    def is_discardable(self) -> bool:
        """
        Whether this node carries no useful information. Prompts show no hint
        for such a node; CLI help still names it.

        """

        return False

    @abc.abstractmethod
    def truncate(self, width: int, /) -> Desc:
        """
        Shorten this node so that its plain form fits into ``width`` characters.

        Choices and tuples drop whole values, replacing them with ``…``;
        when the first value alone is too wide, it is shortened too. A node that fits is returned as is. When even the shortest form
        doesn't fit, it is returned anyway.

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
    Whether this is a generic placeholder. Prompts show no hint for it;
    CLI help still names it.

    """

    def __str__(self) -> str:
        return f"<{self.name}>"

    def _render(
        self, ctx: yuio.string.ReprContext, indent: int
    ) -> yuio.string.ColorizedString:
        res = yuio.string.ColorizedString()
        _append_value(res, ctx, str(self))
        return res

    def is_discardable(self) -> bool:
        return self.discardable

    def truncate(self, width: int, /) -> Desc:
        return _truncate_text(self, width)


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

    def _render(
        self, ctx: yuio.string.ReprContext, indent: int
    ) -> yuio.string.ColorizedString:
        punct_color = ctx.get_color("hl/punct:sh-usage")
        metavar_color = ctx.get_color("hl/metavar:sh-usage")

        res = yuio.string.ColorizedString()
        is_punctuation = False
        for part in _TEXT_PUNCT_RE.split(self.text):
            res.append_color(punct_color if is_punctuation else metavar_color)
            res.append_str(part)
            is_punctuation = not is_punctuation
        return res

    def truncate(self, width: int, /) -> Desc:
        return _truncate_text(self, width)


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

    def _render(
        self, ctx: yuio.string.ReprContext, indent: int
    ) -> yuio.string.ColorizedString:
        res = yuio.string.ColorizedString()
        braces = len(self.items) != 1
        if braces and self._breaks(ctx, indent):
            item_indent = indent + 2
            _append_punct(res, ctx, "{")
            for i, item in enumerate(self.items):
                if i > 0:
                    _append_punct(res, ctx, " |")
                res.append_str("\n" + " " * item_indent)
                self._append_item(res, ctx, item, item_indent)
            res.append_str("\n" + " " * indent)
            _append_punct(res, ctx, "}")
            return res
        if braces:
            _append_punct(res, ctx, "{")
        for i, item in enumerate(self.items):
            if i > 0:
                _append_punct(res, ctx, "|")
            self._append_item(res, ctx, item, indent)
        if braces:
            _append_punct(res, ctx, "}")
        return res

    @staticmethod
    def _append_item(
        res: yuio.string.ColorizedString,
        ctx: yuio.string.ReprContext,
        item: str | Desc,
        indent: int,
    ):
        if isinstance(item, str):
            _append_value(res, ctx, item)
        else:
            res.append_colorized_str(item._render(ctx, indent))

    def is_discardable(self) -> bool:
        return not self.items

    def truncate(self, width: int, /) -> Desc:
        if len(str(self)) <= width:
            return self
        for n in range(len(self.items) - 1, 0, -1):
            res = Choice(self.items[:n] + ("…",))
            if len(str(res)) <= width:
                return res
        if self.items:
            first = self.items[0]
            first = Text(first) if isinstance(first, str) else first
            first = _truncate_first(first, width - len("{|…}"))
            if first is not None:
                return Choice((first, "…"))
        return Choice(("…",))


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

    def _render(
        self, ctx: yuio.string.ReprContext, indent: int
    ) -> yuio.string.ColorizedString:
        delimiter = self.delimiter if self.delimiter is not None else " "
        tail = f"[{delimiter}...]"
        res = yuio.string.ColorizedString()
        if self._breaks(ctx, indent):
            assert ctx.width is not None
            # The tail goes on the item's last line, so the item must leave room.
            with ctx.with_settings(width=ctx.width - len(tail)):
                res.append_colorized_str(self.item._render(ctx, indent))
        else:
            res.append_colorized_str(self.item._render(ctx, indent))
        _append_punct(res, ctx, tail)
        return res

    def truncate(self, width: int, /) -> Desc:
        if len(str(self)) <= width:
            return self
        delimiter = self.delimiter if self.delimiter is not None else " "
        tail = f"[{delimiter}...]"
        return List(self.item.truncate(width - len(tail)), self.delimiter)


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

    def _render(
        self, ctx: yuio.string.ReprContext, indent: int
    ) -> yuio.string.ColorizedString:
        res = yuio.string.ColorizedString()
        for i, item in enumerate(self.items):
            if i > 0:
                _append_punct(res, ctx, self.delimiter)
            res.append_colorized_str(item._render(ctx, indent))
        return res

    def truncate(self, width: int, /) -> Desc:
        if len(str(self)) <= width:
            return self
        for n in range(len(self.items) - 1, 0, -1):
            res = Tuple(self.items[:n] + (Text("…"),), self.delimiter)
            if len(str(res)) <= width:
                return res
        if self.items:
            first = _truncate_first(self.items[0], width - len(self.delimiter) - 1)
            if first is not None:
                return Tuple((first, Text("…")), self.delimiter)
        return Tuple((Text("…"),), self.delimiter)


def _truncate_first(node: Desc, width: int) -> Desc | None:
    # `None` when the node can't keep anything besides `…` within `width`.
    res = node.truncate(width)
    text = str(res)
    if text == "…" or len(text) > width:
        return None
    return res


def _truncate_text(node: Desc, width: int) -> Desc:
    text = str(node)
    if len(text) <= width:
        return node
    return Text(text[: max(width - 1, 0)] + "…")
