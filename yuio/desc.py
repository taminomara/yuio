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

.. autoclass:: Listing
    :members:

"""

from __future__ import annotations

import abc
import dataclasses
import re
from collections.abc import Hashable, Iterable
from dataclasses import dataclass

import yuio._typing_ext as _tx
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import typing_extensions as _t
else:
    from yuio import _typing as _t
import yuio.color
import yuio.string
import yuio.theme

__all__ = [
    "Choice",
    "Concat",
    "Desc",
    "Ellipsis",
    "List",
    "Listing",
    "Metavar",
    "Optional",
    "Text",
    "Tuple",
]

_METAVAR_RE = re.compile(r"<[^<>]+>")
_width = yuio.string.line_width


def _append(res: yuio.string.ColorizedString, color: yuio.color.Color, s: str):
    res.append_color(color)
    res.append_str(s)


def _append_token(res: yuio.string.ColorizedString, color: yuio.color.Color, s: str):
    res.append_color(color)
    res.start_no_wrap()
    res.append_str(s)
    res.end_no_wrap()


@_t.final
@dataclass(frozen=True, slots=True)
class Listing:
    """
    What a plain prompt shows when a description doesn't fit on the question
    line, see :meth:`Desc.listing`.

    """

    note: str | None
    """
    Text added to the question in parentheses, such as ``comma-separated``.

    """

    body: yuio.string.ColorizedString
    """
    Lines printed under the question, one per value, each a dash, a space
    and the value; the prompt indents them.

    """


@_tx.open
class Desc(yuio.string._StrBase):
    """
    Base class for description nodes.

    """

    # Cached width and the key of the context it was measured in.
    __slots__ = ("_yuio_internal__width",)

    def is_discardable(self) -> bool:
        """
        Whether this node carries no useful information. Prompts show no hint
        for such a node; CLI help still names it.

        """

        return False

    def width(self, ctx: yuio.string.ReprContext, /) -> int:
        """
        Display width of this node as rendered in ``ctx``.

        """

        key = ctx.cache_key
        cached: tuple[Hashable, int] | None
        cached = getattr(self, "_yuio_internal__width", None)
        if cached is not None and cached[0] == key:
            return cached[1]
        width = _width(str(ctx.str(self)))
        object.__setattr__(self, "_yuio_internal__width", (key, width))
        return width

    def element(self) -> Desc | tuple[Desc, ...]:
        """
        Describe what one argument of a many-valued CLI option takes.

        A :class:`List` returns its item, a :class:`Tuple` returns one node
        per position, any other node returns itself.

        """

        return self

    def listing(self, ctx: yuio.string.ReprContext, /) -> Listing | None:
        """
        Render this node as a listing under a prompt's question, one value
        per line, or return :data:`None` if it has no values to list.

        A :class:`Choice` lists its alternatives, a :class:`List` of a choice
        does the same and notes its delimiter.

        """

        return None

    def grouped(self, ctx: yuio.string.ReprContext, /) -> yuio.string.ColorizedString:
        """
        Render this node where the surrounding notation already groups it,
        such as inside the brackets of an :class:`Optional`.

        A :class:`Choice` drops its braces; other nodes render as usual.

        """

        return ctx.str(self)

    def is_ellipsis(self) -> bool:
        """
        Whether this node is nothing but an :class:`Ellipsis`, possibly
        wrapped in a one-item choice or tuple, a list, or an optional.

        """

        return False

    def ends_with_ellipsis(self) -> bool:
        """
        Whether this node renders an :class:`Ellipsis` last, so that
        :meth:`~Desc.truncate` doesn't put another one after it.

        """

        return self.is_ellipsis()

    @abc.abstractmethod
    def truncate(self, ctx: yuio.string.ReprContext, width: int, /) -> Desc:
        """
        Shorten this node towards ``width`` columns as rendered in ``ctx``.

        Choices and tuples drop whole values, replacing them with
        an :class:`Ellipsis`; a :class:`Concat` is kept whole or replaced
        with an :class:`Ellipsis`. A node that fits is returned as is.
        The result fits whenever ``width`` leaves room for an ellipsis and
        the notation around it; below that, it is as short as the notation
        allows.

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


@_t.final
@dataclass(frozen=True, slots=True)
class Metavar(Desc):
    """
    Text that stands in for a value, such as ``<int>`` or ``MM:HH``.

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

    @_t.override
    def __colorized_str__(
        self, ctx: yuio.string.ReprContext
    ) -> yuio.string.ColorizedString:
        metavar = ctx.scope("hl", syntax="sh-usage").get_color("metavar")
        res = yuio.string.ColorizedString()
        _append_token(res, metavar, self.name)
        return res

    @_t.override
    def is_discardable(self) -> bool:
        return self.discardable

    @_t.override
    def truncate(self, ctx: yuio.string.ReprContext, width: int, /) -> Desc:
        return self if self.width(ctx) <= width else Ellipsis()


@_t.final
@dataclass(frozen=True, slots=True)
class Text(Desc):
    """
    Text the user types as written, such as a literal value or a delimiter.

    """

    text: str
    """
    Text contents.

    """

    @_t.override
    def __colorized_str__(
        self, ctx: yuio.string.ReprContext
    ) -> yuio.string.ColorizedString:
        value = ctx.scope("hl", syntax="sh-usage").get_color("value")
        res = yuio.string.ColorizedString()
        _append_token(res, value, self.text)
        return res

    @_t.override
    def truncate(self, ctx: yuio.string.ReprContext, width: int, /) -> Desc:
        return self if self.width(ctx) <= width else Ellipsis()


@_t.final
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

    @_t.override
    def __colorized_str__(
        self, ctx: yuio.string.ReprContext
    ) -> yuio.string.ColorizedString:
        return self._render(ctx, braces=len(self.items) != 1)

    def _render(
        self, ctx: yuio.string.ReprContext, *, braces: bool
    ) -> yuio.string.ColorizedString:
        punct = ctx.scope("hl", syntax="sh-usage").get_color("punct")
        res = yuio.string.ColorizedString()
        if braces:
            _append(res, punct, "{")
        for i, item in enumerate(self.items):
            if i > 0:
                _append(res, punct, "|")
            res.append_colorized_str(ctx.str(item))
        if braces:
            _append(res, punct, "}")
        return res

    @_t.override
    def is_discardable(self) -> bool:
        return not self.items

    @_t.override
    def grouped(self, ctx: yuio.string.ReprContext, /) -> yuio.string.ColorizedString:
        return self._render(ctx, braces=False)

    @_t.override
    def is_ellipsis(self) -> bool:
        return len(self.items) == 1 and self.items[0].is_ellipsis()

    @_t.override
    def listing(self, ctx: yuio.string.ReprContext, /) -> Listing | None:
        body = yuio.string.ColorizedString()
        sep = "- "
        for item in self.items:
            body.append_str(sep)
            body.append_colorized_str(ctx.str(item))
            sep = "\n- "
        return Listing(None, body)

    @_t.override
    def truncate(self, ctx: yuio.string.ReprContext, width: int, /) -> Desc:
        if self.width(ctx) <= width:
            return self
        for n in range(len(self.items) - 1, 0, -1):
            res = Choice(self.items[:n] + (Ellipsis(),))
            if res.width(ctx) <= width:
                return res
        if self.items:
            room = width - _width("{|}") - Ellipsis().width(ctx)
            first = _truncate_first(self.items[0], ctx, room)
            if first is not None:
                return Choice((first, Ellipsis()))
        return Choice((Ellipsis(),))


@_t.final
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

    @_t.override
    def __colorized_str__(
        self, ctx: yuio.string.ReprContext
    ) -> yuio.string.ColorizedString:
        usage = ctx.scope("hl", syntax="sh-usage")
        punct, value = usage.get_color("punct"), usage.get_color("value")
        res = yuio.string.ColorizedString()
        res.append_colorized_str(ctx.str(self.item))
        _append(res, punct, "[")
        _append(res, value, self.delimiter if self.delimiter is not None else " ")
        _append(res, punct, "...]")
        return res

    @_t.override
    def element(self) -> Desc | tuple[Desc, ...]:
        return self.item

    @_t.override
    def listing(self, ctx: yuio.string.ReprContext, /) -> Listing | None:
        listing = self.item.listing(ctx)
        if listing is None:
            return None
        note = _delimiter_note(self.delimiter)
        if listing.note:
            note = f"{note}, each {listing.note}"
        return Listing(note, listing.body)

    @_t.override
    def is_ellipsis(self) -> bool:
        return self.item.is_ellipsis()

    @_t.override
    def ends_with_ellipsis(self) -> bool:
        return False

    @_t.override
    def truncate(self, ctx: yuio.string.ReprContext, width: int, /) -> Desc:
        if self.width(ctx) <= width:
            return self
        item = self.item.truncate(ctx, width - _width(self._tail()))
        return List(item, self.delimiter)

    def _tail(self) -> str:
        delimiter = self.delimiter if self.delimiter is not None else " "
        return f"[{delimiter}...]"


@_t.final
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

    @_t.override
    def __colorized_str__(
        self, ctx: yuio.string.ReprContext
    ) -> yuio.string.ColorizedString:
        value = ctx.scope("hl", syntax="sh-usage").get_color("value")
        res = yuio.string.ColorizedString()
        for i, item in enumerate(self.items):
            if i > 0:
                _append(res, value, self.delimiter)
            res.append_colorized_str(ctx.str(item))
        return res

    @_t.override
    def element(self) -> Desc | tuple[Desc, ...]:
        return self.items

    @_t.override
    def is_ellipsis(self) -> bool:
        return len(self.items) == 1 and self.items[0].is_ellipsis()

    @_t.override
    def ends_with_ellipsis(self) -> bool:
        return bool(self.items) and self.items[-1].ends_with_ellipsis()

    @_t.override
    def truncate(self, ctx: yuio.string.ReprContext, width: int, /) -> Desc:
        if self.width(ctx) <= width:
            return self
        for n in range(len(self.items) - 1, 0, -1):
            res = Tuple(self.items[:n] + (Ellipsis(),), self.delimiter)
            if res.width(ctx) <= width:
                return res
        if self.items:
            room = width - _width(self.delimiter) - Ellipsis().width(ctx)
            first = _truncate_first(self.items[0], ctx, room)
            if first is not None and first.ends_with_ellipsis():
                # The cut item already says the rest is gone.
                return Tuple((first,), self.delimiter)
            if first is not None:
                return Tuple((first, Ellipsis()), self.delimiter)
        return Tuple((Ellipsis(),), self.delimiter)


@_t.final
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

    @_t.override
    def __colorized_str__(
        self, ctx: yuio.string.ReprContext
    ) -> yuio.string.ColorizedString:
        res = yuio.string.ColorizedString()
        for item in self.items:
            res.append_colorized_str(ctx.str(item))
        return res

    @_t.override
    def ends_with_ellipsis(self) -> bool:
        return bool(self.items) and self.items[-1].ends_with_ellipsis()

    @_t.override
    def truncate(self, ctx: yuio.string.ReprContext, width: int, /) -> Desc:
        if self.width(ctx) <= width:
            return self
        return Ellipsis()


@_t.final
@dataclass(frozen=True, slots=True)
class Optional(Desc):
    """
    A part that can be left out, rendered as ``[item]``.

    """

    item: Desc
    """
    Description of the optional part.

    """

    @_t.override
    def __colorized_str__(
        self, ctx: yuio.string.ReprContext
    ) -> yuio.string.ColorizedString:
        punct = ctx.scope("hl", syntax="sh-usage").get_color("punct")
        res = yuio.string.ColorizedString()
        _append(res, punct, "[")
        res.append_colorized_str(self.item.grouped(ctx))
        _append(res, punct, "]")
        return res

    @_t.override
    def is_discardable(self) -> bool:
        return self.item.is_discardable()

    @_t.override
    def is_ellipsis(self) -> bool:
        return self.item.is_ellipsis()

    @_t.override
    def ends_with_ellipsis(self) -> bool:
        return False

    @_t.override
    def truncate(self, ctx: yuio.string.ReprContext, width: int, /) -> Desc:
        if self.width(ctx) <= width:
            return self
        return Optional(self.item.truncate(ctx, width - 2))


@_t.final
@dataclass(frozen=True, slots=True)
class Ellipsis(Desc):
    """
    Marks values dropped by :meth:`Desc.truncate`, rendered as
    :data:`yuio.theme.OVERFLOW`, or ``…`` when the theme sets none.

    """

    @_t.override
    def __colorized_str__(
        self, ctx: yuio.string.ReprContext
    ) -> yuio.string.ColorizedString:
        usage = ctx.scope("hl", syntax="sh-usage")
        punct = usage.get_color("punct")
        mark = usage.get(yuio.theme.OVERFLOW) or "…"
        res = yuio.string.ColorizedString()
        _append(res, punct, mark)
        return res

    @_t.override
    def is_ellipsis(self) -> bool:
        return True

    @_t.override
    def truncate(self, ctx: yuio.string.ReprContext, width: int, /) -> Desc:
        return self


def _delimiter_note(delimiter: str | None) -> str:
    if delimiter is None or delimiter.isspace():
        return "space-separated"
    if delimiter == ",":
        return "comma-separated"
    return f'separated by "{delimiter}"'


def _truncate_first(
    node: Desc, ctx: yuio.string.ReprContext, width: int
) -> Desc | None:
    # `None` when the node can't keep anything besides `…` within `width`.
    res = node.truncate(ctx, width)
    if res.is_ellipsis() or res.width(ctx) > width:
        return None
    return res
