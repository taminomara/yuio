# Yuio project, MIT license.
#
# https://github.com/taminomara/yuio/
#
# You're free to copy this file to your project and edit it for your needs,
# just keep this copyright line please :3

"""
.. autofunction:: to_dash_case

.. autofunction:: dedent

.. autofunction:: line_width

.. autofunction:: find_docs

.. autofunction:: commonprefix

.. autofunction:: merge_dicts

.. autofunction:: merge_dicts_opt

.. autoclass:: UserString

    .. automethod:: _wrap

.. autoclass:: ClosedIO

"""

from __future__ import annotations

import io as _io
import re as _re
import textwrap as _textwrap
import unicodedata as _unicodedata
import weakref

import yuio._typing_ext as _tx
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import typing_extensions as _t
else:
    from yuio import _typing as _t

__all__ = [
    "ClosedIO",
    "UserString",
    "commonprefix",
    "dedent",
    "find_docs",
    "line_width",
    "merge_dicts",
    "merge_dicts_opt",
    "to_dash_case",
]

_UNPRINTABLE = "".join([chr(i) for i in range(32)]) + "\x7f"
_UNPRINTABLE_TRANS = str.maketrans(_UNPRINTABLE, " " * len(_UNPRINTABLE))
_UNPRINTABLE_RE = r"[" + _re.escape(_UNPRINTABLE) + "]"
_UNPRINTABLE_RE_WITHOUT_NL = r"[" + _re.escape(_UNPRINTABLE.replace("\n", "")) + "]"

_TO_DASH_CASE_RE = _re.compile(
    r"""
      # We will add a dash (bear with me here):
      [_\s]                             # 1. instead of underscore or space,
      | (                               # 2. OR in the following case:
        (?<!^)                          #   - not at the beginning of the string,
        (                               #   - AND EITHER:
            (?<=[A-Z])(?=[A-Z][a-z])    #     - before case gets lower (`XMLTag` -> `XML-Tag`),
          | (?<=[a-zA-Z])(?![a-zA-Z_])  #     - between a letter and a non-letter (`HTTP20` -> `HTTP-20`),
          | (?<![A-Z_])(?=[A-Z])        #     - between non-uppercase and uppercase letter (`TagXML` -> `Tag-XML`),
        )                               #   - AND ALSO:
        (?!$)                           #     - not at the end of the string.
      )
    """,
    _re.VERBOSE | _re.MULTILINE,
)


def to_dash_case(msg: str, /) -> str:
    """
    Convert ``CamelCase`` or ``snake_case`` identifier to a ``dash-case`` one.

    This function assumes ASCII input, and will not work correctly
    with non-ASCII characters.

    :param msg:
        identifier to convert.
    :returns:
        identifier in ``dash-case``.
    :example:
        ::

            >>> to_dash_case("SomeClass")
            'some-class'
            >>> to_dash_case("HTTP20XMLUberParser")
            'http-20-xml-uber-parser'

    """

    return _TO_DASH_CASE_RE.sub("-", msg).lower()


def dedent(msg: str, /) -> str:
    """
    Remove leading indentation from a message and normalize trailing newlines.

    This function is intended to be used with triple-quote string literals,
    such as docstrings. It will remove common indentation from second
    and subsequent lines, then it will strip any leading and trailing whitespaces
    and add a new line at the end.

    :param msg:
        message to dedent.
    :returns:
        normalized message.
    :example:
        ::

            >>> def foo():
            ...     \"""Documentation for function ``foo``.
            ...
            ...     Leading indent is stripped.
            ...     \"""
            ...
            ...     ...

            >>> dedent(foo.__doc__)
            'Documentation for function ``foo``.\\n\\nLeading indent is stripped.\\n'

    """

    if not msg:
        return msg

    first, *rest = msg.splitlines(keepends=True)
    return (first.rstrip() + "\n" + _textwrap.dedent("".join(rest))).strip() + "\n"


def line_width(s: str, /) -> int:
    """
    Calculates string width when the string is displayed
    in a terminal.

    This function makes effort to detect wide characters
    such as emojis. It does not, however, work correctly
    with extended grapheme clusters, and so it may fail
    for emojis with modifiers, or other complex characters.

    Example where it fails is ``👩🏽‍💻``. It consists
    of four code points:

    - Unicode Character `WOMAN` (``U+1F469``, ``👩``),
    - Unicode Character `EMOJI MODIFIER FITZPATRICK TYPE-4` (``U+1F3FD``),
    - Unicode Character `ZERO WIDTH JOINER` (``U+200D``),
    - Unicode Character `PERSONAL COMPUTER` (``U+1F4BB``, ``💻``).

    Since :func:`line_width` can't understand that these code points
    are combined into a single emoji, it treats them separately,
    resulting in answer `6` (`2` for every code point except `ZERO WIDTH JOINER`)::

        >>> line_width("\U0001f469\U0001f3fd\U0000200d\U0001f4bb")
        6

    In all fairness, detecting how much space such an emoji will take
    is not so straight forward, as that will depend on unicode capabilities
    of a specific terminal. Since a lot of terminals will not handle such emojis
    correctly, I've decided to go with this simplistic implementation.

    """

    # Note: it may be better to bundle `wcwidth` and use it instead of the code below.
    # However, there is an issue that `wcwidth`'s results are not additive.
    # In the above example, `wcswidth('👩🏽‍💻')` will see that it is two-spaces wide,
    # while `sum(wcwidth(c) for c in '👩🏽‍💻')` will report that it is four-spaces wide.
    # To render it properly, the widget will have to be aware of extended grapheme
    # clusters, and generally this will be a lot of headache. Since most terminals
    # won't handle these edge cases correctly, I don't want to bother.

    if s.isascii():
        # Fast path. Note that our renderer replaces unprintable characters
        # with spaces, so ascii strings always have width equal to their length.
        return len(s)
    else:
        # Long path. It kinda works, but not always, but most of the times...
        return sum(
            (_unicodedata.east_asian_width(c) in "WF") + 1
            for c in s
            if _unicodedata.category(c)[0] not in "MC"
        )


_COMMENT_RE = _re.compile(r"^\s*#:(.*)\r?\n?$")
_DOCS_CACHE: weakref.WeakKeyDictionary[_t.Any, dict[str, str]] = (
    weakref.WeakKeyDictionary()
)


def find_docs(obj: _t.Any, /) -> dict[str, str]:
    """
    Find documentation for fields of a class.

    Inspects source code of a class and finds docstrings and doc comments (``#:``)
    for variables in its body. Doesn't inspect ``__init__``, doesn't return documentation
    for class methods.

    """

    # Based on code from Sphinx, two clause BSD license.
    # See https://github.com/sphinx-doc/sphinx/blob/master/LICENSE.rst.

    try:
        return _DOCS_CACHE[obj]
    except KeyError:
        pass
    except TypeError:
        return {}

    import ast
    import inspect
    import itertools

    if (qualname := getattr(obj, "__qualname__", None)) is None:
        # Not a known object.
        _DOCS_CACHE[obj] = {}
        return {}

    if "<locals>" in qualname:
        # This will not work as expected!
        _DOCS_CACHE[obj] = {}
        return {}

    try:
        sourcelines, _ = inspect.getsourcelines(obj)
    except TypeError:
        _DOCS_CACHE[obj] = {}
        return {}

    docs: dict[str, str] = {}

    node = ast.parse(_textwrap.dedent("".join(sourcelines)))
    assert isinstance(node, ast.Module)
    assert len(node.body) == 1
    cdef = node.body[0]

    if isinstance(cdef, ast.ClassDef):
        fields: list[tuple[int, str]] = []
        last_field: str | None = None
        for stmt in cdef.body:
            if (
                last_field
                and isinstance(stmt, ast.Expr)
                and isinstance(stmt.value, ast.Constant)
                and isinstance(stmt.value.value, str)
            ):
                docs[last_field] = dedent(stmt.value.value).removesuffix("\n")
            last_field = None
            if isinstance(stmt, ast.AnnAssign):
                target = stmt.target
            elif isinstance(stmt, ast.Assign) and len(stmt.targets) == 1:
                target = stmt.targets[0]
            else:
                continue
            if isinstance(target, ast.Name) and not target.id.startswith("_"):
                fields.append((stmt.lineno, target.id))
                last_field = target.id
    elif isinstance(cdef, ast.FunctionDef):
        fields = [
            (field.lineno, field.arg)
            for field in itertools.chain(
                cdef.args.posonlyargs,
                cdef.args.args,
                [cdef.args.vararg] if cdef.args.vararg else [],
                cdef.args.kwonlyargs,
            )
        ]
    else:  # pragma: no cover
        _DOCS_CACHE[obj] = {}
        return {}

    for pos, name in fields:
        if name in docs:
            continue

        comment_lines: list[str] = []
        for before_line in sourcelines[pos - 2 :: -1]:
            if match := _COMMENT_RE.match(before_line):
                comment_lines.append(match.group(1))
            else:
                break

        if comment_lines:
            docs[name] = dedent("\n".join(reversed(comment_lines))).removesuffix("\n")

    _DOCS_CACHE[obj] = docs
    return docs


def commonprefix(m: _t.Collection[str]) -> str:
    if not m:
        return ""
    s1 = min(m)
    s2 = max(m)
    for i, c in enumerate(s1):
        if c != s2[i]:
            return s1[:i]
    return s1


K = _t.TypeVar("K")
V = _t.TypeVar("V")


def merge_dicts(
    merge_values: _t.Callable[[V, V], V], /
) -> _t.Callable[[dict[K, V], dict[K, V]], dict[K, V]]:
    """
    Create a function that merges two :class:`dict`\\ s, using the given
    callable to merge values that appear in both dicts.

    :param merge_values:
        function that will be used to merge values that appear in both dicts.
    :returns:
        function that merges dicts.
    :example:
        This is useful for merging dicts of configs, other dicts, and so on:

        .. code-block:: python

            merge_dicts_of_configs = merge_dicts(lambda l, r: l | r)

    """

    def merge(lhs: dict[K, V], rhs: dict[K, V]) -> dict[K, V]:
        # Handle `None` in case we're joining `dict[K, V] | None`.
        if lhs is None and rhs is None:  # pyright: ignore[reportUnnecessaryComparison]
            return None  # pyrefly: ignore[bad-return] # ty: ignore[invalid-explicit-return]
        elif lhs is None:  # pyright: ignore[reportUnnecessaryComparison]
            return rhs.copy()
        elif rhs is None:  # pyright: ignore[reportUnnecessaryComparison]
            return lhs.copy()

        res = lhs.copy()
        for k, v in rhs.items():
            if k in res:
                res[k] = merge_values(res[k], v)
            else:
                res[k] = v
        return res

    return merge


def merge_dicts_opt(
    merge_values: _t.Callable[[V, V], V], /
) -> _t.Callable[[dict[K, V] | None, dict[K, V] | None], dict[K, V] | None]:
    """
    Like :func:`merge_dicts`, but also handles :data:`None`\\ s.

    """

    # `merge_dicts` actually handles `None`, we need `merge_dicts_opt`
    # only for correct type hints.
    return merge_dicts(merge_values)  # pyright: ignore[reportReturnType]  # ty: ignore[invalid-explicit-return] # pyrefly: ignore[bad-return]


if TYPE_CHECKING:

    class _FormatMapMapping(_t.Protocol):
        def __getitem__(self, key: str, /) -> _t.Any: ...

    class _TranslateTable(_t.Protocol):
        def __getitem__(self, key: int, /) -> str | int | None: ...


@_tx.open
class UserString(str):
    """
    Base class for user string.

    This class is similar to :class:`collections.UserString`, but actually derived
    from string, with customizable wrapping semantics, and returns custom string
    instances from all string methods (:class:`collections.UserString` doesn't
    wrap strings returned from :meth:`str.split` and similar).

    .. tip::

        When deriving from this class, add ``__slots__`` to avoid making a string
        with a ``__dict__`` property.

    """

    __slots__ = ()

    def _wrap(self, data: str) -> _t.Self:
        """
        Wrap raw string that resulted from an operation on this instance into another
        instance of :class:`UserString`.

        Override this method if you need to preserve some internal state during
        operations.

        By default, this simply creates an instance of ``self.__class__`` with the
        given string.

        """

        return self.__class__(data)

    @_t.override
    def __add__(self, value: str, /) -> _t.Self:
        return self._wrap(super().__add__(value))

    @_t.override
    def __format__(self, format_spec: str, /) -> _t.Self:
        return self._wrap(super().__format__(format_spec))

    @_t.override
    def __getitem__(self, key: _t.SupportsIndex | slice, /) -> _t.Self:
        return self._wrap(super().__getitem__(key))

    @_t.override
    def __mod__(self, value: _t.Any, /) -> _t.Self:
        return self._wrap(super().__mod__(value))

    @_t.override
    def __mul__(self, value: _t.SupportsIndex, /) -> _t.Self:
        return self._wrap(super().__mul__(value))

    @_t.override
    def __rmul__(self, value: _t.SupportsIndex, /) -> _t.Self:
        return self._wrap(super().__rmul__(value))

    @_t.override
    def capitalize(self) -> _t.Self:
        return self._wrap(super().capitalize())

    @_t.override
    def casefold(self) -> _t.Self:
        return self._wrap(super().casefold())

    @_t.override
    def center(self, width: _t.SupportsIndex, fillchar: str = " ", /) -> _t.Self:
        return self._wrap(super().center(width))

    @_t.override
    def expandtabs(self, tabsize: _t.SupportsIndex = 8) -> _t.Self:
        return self._wrap(super().expandtabs(tabsize))

    @_t.override
    def format_map(self, mapping: _FormatMapMapping, /) -> _t.Self:
        return self._wrap(super().format_map(mapping))

    @_t.override
    def format(self, *args: object, **kwargs: object) -> _t.Self:
        return self._wrap(super().format(*args, **kwargs))

    @_t.override
    def join(self, iterable: _t.Iterable[str], /) -> _t.Self:
        return self._wrap(super().join(iterable))

    @_t.override
    def ljust(self, width: _t.SupportsIndex, fillchar: str = " ", /) -> _t.Self:
        return self._wrap(super().ljust(width, fillchar))

    @_t.override
    def lower(self) -> _t.Self:
        return self._wrap(super().lower())

    @_t.override
    def lstrip(self, chars: str | None = None, /) -> _t.Self:
        return self._wrap(super().lstrip(chars))

    @_t.override
    def partition(self, sep: str, /) -> tuple[_t.Self, _t.Self, _t.Self]:
        l, c, r = super().partition(sep)
        return self._wrap(l), self._wrap(c), self._wrap(r)

    @_t.override
    def removeprefix(self, prefix: str, /) -> _t.Self:
        return self._wrap(super().removeprefix(prefix))

    @_t.override
    def removesuffix(self, suffix: str, /) -> _t.Self:
        return self._wrap(super().removesuffix(suffix))

    @_t.override
    def replace(self, old: str, new: str, count: _t.SupportsIndex = -1, /) -> _t.Self:
        return self._wrap(super().replace(old, new, count))

    @_t.override
    def rjust(self, width: _t.SupportsIndex, fillchar: str = " ", /) -> _t.Self:
        return self._wrap(super().rjust(width, fillchar))

    @_t.override
    def rpartition(self, sep: str, /) -> tuple[_t.Self, _t.Self, _t.Self]:
        l, c, r = super().rpartition(sep)
        return self._wrap(l), self._wrap(c), self._wrap(r)

    @_t.override
    def rsplit(  # pyright: ignore[reportIncompatibleMethodOverride]
        self, sep: str | None = None, maxsplit: _t.SupportsIndex = -1
    ) -> list[_t.Self]:
        return [self._wrap(part) for part in super().rsplit(sep, maxsplit)]

    @_t.override
    def rstrip(self, chars: str | None = None, /) -> _t.Self:
        return self._wrap(super().rstrip(chars))

    @_t.override
    def split(  # pyright: ignore[reportIncompatibleMethodOverride]
        self, sep: str | None = None, maxsplit: _t.SupportsIndex = -1
    ) -> list[_t.Self]:
        return [self._wrap(part) for part in super().split(sep, maxsplit)]

    @_t.override
    def splitlines(  # pyright: ignore[reportIncompatibleMethodOverride]
        self, keepends: bool = False
    ) -> list[_t.Self]:
        return [self._wrap(part) for part in super().splitlines(keepends)]

    @_t.override
    def strip(self, chars: str | None = None, /) -> _t.Self:
        return self._wrap(super().strip(chars))

    @_t.override
    def swapcase(self) -> _t.Self:
        return self._wrap(super().swapcase())

    @_t.override
    def title(self) -> _t.Self:
        return self._wrap(super().title())

    @_t.override
    def translate(self, table: _TranslateTable, /) -> _t.Self:
        return self._wrap(super().translate(table))

    @_t.override
    def upper(self) -> _t.Self:
        return self._wrap(super().upper())

    @_t.override
    def zfill(self, width: _t.SupportsIndex, /) -> _t.Self:
        return self._wrap(super().zfill(width))


@_t.final
class ClosedIO(_io.TextIOBase, _t.TextIO):  # type: ignore
    """
    Dummy stream that's always closed.

    """

    def __init__(self) -> None:
        super().__init__()
        self.close()
