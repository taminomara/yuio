# Yuio project, MIT license.
#
# https://github.com/taminomara/yuio/
#
# You're free to copy this file to your project and edit it for your needs,
# just keep this copyright line please :3

"""
This module implements user-friendly console input and output.

Configuration
-------------

Yuio configures itself on first use. :mod:`yuio.app` configures it before
running the main function, applying :flag:`--color` and :flag:`--interactive`
from the command line.

To control the process yourself, call :func:`setup`:

.. autofunction:: setup

To introspect the current state of Yuio's initialization, use the following functions:

.. autofunction:: get_theme

.. autofunction:: get_term

.. autofunction:: get_color_setting

.. autofunction:: wrap_streams

.. autofunction:: restore_streams

.. autofunction:: streams_wrapped

.. autofunction:: orig_stderr

.. autofunction:: orig_stdout


Printing messages
-----------------

To print messages for the user, there are functions with an interface similar
to the one from :mod:`logging`. Messages are highlighted using
:ref:`color tags <color-tags>` and formatted using either
:ref:`%-formatting or template strings <percent-format>`.

.. autofunction:: info

.. autofunction:: warning

.. autofunction:: success

.. autofunction:: failure

.. autofunction:: failure_with_tb

.. autofunction:: error

.. autofunction:: error_with_tb

.. autofunction:: heading

.. autofunction:: md

.. autofunction:: rst

.. autofunction:: hl

.. autofunction:: br

.. autofunction:: hr

.. autofunction:: raw


.. _percent-format:

Formatting the output
---------------------

Yuio supports `printf-style formatting`__, similar to :mod:`logging`. If you're using
Python 3.14 or later, you can also use `template strings`__.

__ https://docs.python.org/3/library/stdtypes.html#printf-style-string-formatting
__ https://docs.python.org/3/library/string.html#template-strings

.. invisible-code-block: python

    config = ...

.. tab-set::
    :sync-group: formatting-method

    .. tab-item:: Printf-style formatting
        :sync: printf

        ``%s`` and ``%r`` specifiers are handled to respect colors and `rich repr protocol`__.
        Additionally, they allow specifying flags to control whether rendered values should
        be highlighted, and should they be rendered in multiple lines:

        __ https://rich.readthedocs.io/en/stable/pretty.html#rich-repr-protocol

        -   ``#`` enables colors in repr (i.e. ``%#r``);
        -   ``+`` splits repr into multiple lines (i.e. ``%+r``, ``%#+r``).

        .. code-block:: python

            yuio.io.info("Loaded config: %#+r", config)

    .. tab-item:: Template strings
        :sync: template

        When formatting template strings, default format specification is extended
        to respect colors and `rich repr protocol`__. Additionally, it allows
        specifying flags to control whether rendered values should be highlighted,
        and should they be rendered in multiple lines:

        __ https://rich.readthedocs.io/en/stable/pretty.html#rich-repr-protocol

        -   ``#`` enables colors in repr (i.e. ``{var:#}``);
        -   ``+`` splits repr into multiple lines (i.e. ``{var:+}``, ``{var:#+}``);
        -   unless explicit conversion is given (i.e. ``!s``, ``!r``, or ``!a``),
            this format specification applies to objects that don't define
            custom ``__format__`` method;
        -   full format specification is available :ref:`here <t-string-spec>`.

        .. code-block:: python

            yuio.io.info(t"Loaded config: {config!r:#+}")

        .. note::

            The formatting algorithm is as follows:

            1.  if formatting conversion is specified (i.e. ``!s``, ``!r``, or ``!a``),
                the object is passed to
                :meth:`ReprContext.convert() <yuio.string.ReprContext.convert>`;
            2.  otherwise, if object defines custom ``__format__`` method,
                this method is used;
            3.  otherwise, we fall back to
                :meth:`ReprContext.convert() <yuio.string.ReprContext.convert>`
                with assumed conversion flag ``"s"``.

To support highlighted formatting, define ``__colorized_str__``
or ``__colorized_repr__`` on your class. See :ref:`pretty-protocol` for implementation
details.

To support rich repr protocol, define function ``__rich_repr__`` on your class.
This method should return an iterable of tuples, as described in Rich__ documentation.

__ https://rich.readthedocs.io/en/stable/pretty.html#rich-repr-protocol


.. _color-tags:

Coloring the output
-------------------

By default, all messages are colored according to their level (i.e. which function
you use to print them).

If you need inline colors, you can use special tags in your log messages:

.. code-block:: python

    yuio.io.info("Using the <c code>code</c> tag.")

You can combine multiple colors in the same tag:

.. code-block:: python

    yuio.io.info("<c bold green>Success!</c>")

Only tags that appear in the message itself are processed:

.. tab-set::
    :sync-group: formatting-method

    .. tab-item:: Printf-style formatting
        :sync: printf

        .. code-block:: python

            yuio.io.info("Tags in this message --> %s are printed as-is", "<c color>")

    .. tab-item:: Template strings
        :sync: template

        .. code-block:: python

            value = "<c color>"
            yuio.io.info(t"Tags in this message --> {value} are printed as-is")

For highlighting inline code, Yuio supports parsing CommonMark's backticks:

.. code-block:: python

    yuio.io.info("Using the `backticks`.")
    yuio.io.info("Using the `` nested `backticks` ``")

Any punctuation symbol can be escaped with backslash:

.. code-block:: python

    yuio.io.info(r"\\`\\<c red> this is normal text \\</c>\\`.")

See full list of tags in :ref:`yuio.theme <common-tags>`.


Message channels
----------------

.. autoclass:: MessageChannelBase

.. autoclass:: MessageChannel
    :members:
    :inherited-members:

Channels for the standard streams are available as module attributes.
They are built the first time you read them:

.. py:data:: stderr
    :type: MessageChannelBase

    The default channel. The module-level message functions print through it.

.. py:data:: stdout
    :type: MessageChannelBase

    Channel over the standard output stream. The stream is captured on the
    first use of :mod:`yuio.io`, so reassigning :data:`sys.stdout` afterwards
    doesn't move this channel.


Formatting utilities
--------------------

There are several :ref:`formatting utilities <formatting-utilities>` defined
in :mod:`yuio.string` and re-exported in :mod:`yuio.io`. These utilities
perform various formatting tasks when converted to strings, allowing you to lazily
build more complex messages.


Indicating progress
-------------------

You can use the :class:`Task` class to indicate status and progress
of some task.

.. autoclass:: TaskBase
    :members:

.. autoclass:: Task
    :members:

.. autoclass:: LogTask
    :members:

.. autofunction:: current_task

.. autofunction:: copy_current_context

.. autofunction:: wait

.. autofunction:: async_wait


Querying user input
-------------------

If you need to get something from the user, :func:`ask` is the way to do it.

.. autofunction:: ask

.. autofunction:: wait_for_user

To find out whether there is anyone there to ask, use :func:`interactive`:

.. autofunction:: interactive

You can also prompt the user to edit something with the :func:`edit` function:

.. autofunction:: edit

.. autofunction:: detect_editor

If you need to spawn a sub-shell for user to interact with, you can use :func:`shell`:

.. autofunction:: shell

.. autofunction:: detect_shell

All of these functions throw an error if something goes wrong:

.. autoclass:: UserIoError


Suspending the output
---------------------

You can temporarily pause tasks and the output that goes through Yuio's output
layer using the :class:`SuspendOutput` context manager. Its docs say which
output that is.

.. autoclass:: SuspendOutput
    :members:


Python's `logging` and yuio
---------------------------

If you want to direct messages from the :mod:`logging` to Yuio,
you can add a :class:`Handler`:

.. autoclass:: Handler

.. autoclass:: Formatter


Helpers
-------

.. type:: ExcInfo
    :canonical: tuple[type[BaseException] | None, BaseException | None, types.TracebackType | None]

    Exception information as returned by :func:`sys.exc_info`.


Re-imports
----------

.. type:: And
    :no-index:

    Alias of :obj:`yuio.string.And`.

.. type:: Ordinal
    :no-index:

    Alias of :obj:`yuio.string.Ordinal`.

.. type:: ColorizedString
    :no-index:

    Alias of :obj:`yuio.string.ColorizedString`.

.. type:: Format
    :no-index:

    Alias of :obj:`yuio.string.Format`.

.. type:: Hl
    :no-index:

    Alias of :obj:`yuio.string.Hl`.

.. type:: Hr
    :no-index:

    Alias of :obj:`yuio.string.Hr`.

.. type:: Indent
    :no-index:

    Alias of :obj:`yuio.string.Indent`.

.. type:: JoinRepr
    :no-index:

    Alias of :obj:`yuio.string.JoinRepr`.

.. type:: JoinStr
    :no-index:

    Alias of :obj:`yuio.string.JoinStr`.

.. type:: Link
    :no-index:

    Alias of :obj:`yuio.string.Link`.

.. type:: Md
    :no-index:

    Alias of :obj:`yuio.string.Md`.

.. type:: Rst
    :no-index:

    Alias of :obj:`yuio.string.Rst`.

.. type:: Or
    :no-index:

    Alias of :obj:`yuio.string.Or`.

.. type:: Plural
    :no-index:

    Alias of :obj:`yuio.string.Plural`.

.. type:: Repr
    :no-index:

    Alias of :obj:`yuio.string.Repr`.

.. type:: Stack
    :no-index:

    Alias of :obj:`yuio.string.Stack`.

.. type:: TypeRepr
    :no-index:

    Alias of :obj:`yuio.string.TypeRepr`.

.. type:: WithBaseColor
    :no-index:

    Alias of :obj:`yuio.string.WithBaseColor`.

.. type:: InScope
    :no-index:

    Alias of :obj:`yuio.string.InScope`.

.. type:: Wrap
    :no-index:

    Alias of :obj:`yuio.string.Wrap`.


"""

from __future__ import annotations

import abc
import asyncio
import atexit
import contextvars
import datetime
import functools
import logging
import math
import os
import re
import shutil
import string
import subprocess
import sys
import tempfile
import textwrap
import threading
import time
import traceback
import types
from dataclasses import dataclass
from logging import LogRecord

import yuio.desc
import yuio.hl
import yuio.parse
import yuio.string
import yuio.term
import yuio.theme
import yuio.util
import yuio.widget
from yuio._dist.dsu import DisjointSet as _DisjointSet
from yuio.string import (
    And,
    ColorizedString,
    Format,
    Hl,
    Hr,
    Indent,
    InScope,
    JoinRepr,
    JoinStr,
    Link,
    Md,
    Or,
    Ordinal,
    Plural,
    Repr,
    Rst,
    Stack,
    TypeRepr,
    WithBaseColor,
    Wrap,
)
from yuio.util import dedent as _dedent

import yuio._typing_ext as _tx
from typing import TYPE_CHECKING
from typing import ClassVar as _ClassVar

if TYPE_CHECKING:
    import typing_extensions as _t
else:
    from yuio import _typing as _t

__all__ = [
    "And",
    "ColorizedString",
    "ExcInfo",
    "Format",
    "Formatter",
    "Handler",
    "Hl",
    "Hr",
    "InScope",
    "Indent",
    "JoinRepr",
    "JoinStr",
    "Link",
    "LogTask",
    "Md",
    "MessageChannel",
    "MessageChannelBase",
    "Or",
    "Ordinal",
    "Plural",
    "Repr",
    "Rst",
    "Stack",
    "SuspendOutput",
    "Task",
    "TaskBase",
    "TypeRepr",
    "UserIoError",
    "WithBaseColor",
    "Wrap",
    "ask",
    "async_wait",
    "br",
    "copy_current_context",
    "current_task",
    "detect_editor",
    "detect_shell",
    "edit",
    "error",
    "error_with_tb",
    "failure",
    "failure_with_tb",
    "get_color_setting",
    "get_term",
    "get_theme",
    "heading",
    "hl",
    "hr",
    "info",
    "interactive",
    "md",
    "orig_stderr",
    "orig_stdout",
    "raw",
    "restore_streams",
    "rst",
    "setup",
    "shell",
    "stderr",
    "stdout",
    "streams_wrapped",
    "success",
    "wait",
    "wait_for_user",
    "warning",
    "wrap_streams",
]

T = _t.TypeVar("T")
M = _t.TypeVar("M", default=_t.Never)
S = _t.TypeVar("S", default=str)

ExcInfo: _t.TypeAlias = tuple[
    type[BaseException] | None,
    BaseException | None,
    types.TracebackType | None,
]
"""
Exception information as returned by :func:`sys.exc_info`.

"""


_IO_LOCK = threading.RLock()


_STATE: _IoState | None = None


@dataclass(frozen=True, slots=True)
class _TerminalPolicy:
    interactive: bool
    skip_reason: str | None
    may_query_palette: bool

    @classmethod
    def resolve(
        cls, term: yuio.term.InteractiveTerm, interactive: bool | None
    ) -> _TerminalPolicy:
        # A skipped question names the first check that fails.
        if not yuio.term._has_console_window():
            problem = "no console is attached"
        elif yuio.term.detect_ci():
            problem = "a continuous integration environment was detected"
        elif not term.istream_is_tty:
            problem = "the input stream is not a terminal"
        elif not term.ostream_is_tty:
            problem = "the output stream is not a terminal"
        elif not term.is_same_device:
            problem = "the input and the output streams are different devices"
        else:
            problem = None

        owns_terminal = problem is None
        if interactive is None:
            interactive = owns_terminal
        elif not interactive:
            problem = "interactive mode is turned off"
        return cls(
            interactive=interactive,
            skip_reason=None if interactive else problem,
            may_query_palette=(interactive and owns_terminal and term.can_run_widgets),
        )


class _IoState:
    def __init__(
        self,
        stderr_term: yuio.term.InteractiveTerm,
        stdout_term: yuio.term.InteractiveTerm,
        *,
        theme: yuio.theme.Theme,
        color: yuio.term.ColorSupport | bool | None,
        interactive: bool | None,
    ):
        self.stderr_term: yuio.term.InteractiveTerm = stderr_term
        self.stdout_term: yuio.term.InteractiveTerm = stdout_term
        self.theme: yuio.theme.Theme = theme
        self.color: yuio.term.ColorSupport | bool | None = color
        self.interactive: bool | None = interactive

        task_ostream = stderr_term.ostream
        self.stderr_channel: _StdChannel
        self.stderr_bypass_channel: _StdChannel
        self.stderr_channel, self.stderr_bypass_channel = _make_std_channels(
            stderr_term, task_ostream, for_stdout=False
        )
        self.stdout_channel: _StdChannel
        self.stdout_bypass_channel: _StdChannel
        self.stdout_channel, self.stdout_bypass_channel = _make_std_channels(
            stdout_term, task_ostream, for_stdout=True
        )
        self.display: _Display | None = None

        # Resolved on first read and dropped when a setting they depend on changes.
        self._policy: _TerminalPolicy | None = None
        self._palette: yuio.term.TerminalPalette | None | yuio.Missing = yuio.MISSING
        self._themes: tuple[yuio.theme.Theme, yuio.theme.Theme] | None = None
        self._tty_channel: _StdChannel | None | yuio.Missing = yuio.MISSING
        self._adapting = False

    @classmethod
    def from_std_streams(
        cls,
        *,
        theme: yuio.theme.Theme | None,
        color: yuio.term.ColorSupport | bool | None,
        interactive: bool | None,
    ) -> _IoState:
        if theme is None:
            try:
                theme = yuio.theme.load()
            except Exception:
                theme = yuio.theme.DefaultTheme()
        stderr_term, stdout_term = _make_terms(color, orig_stderr(), orig_stdout())
        return cls(
            stderr_term, stdout_term, theme=theme, color=color, interactive=interactive
        )

    def configure(
        self,
        *,
        theme: yuio.theme.Theme | None,
        color: yuio.term.ColorSupport | bool | None | yuio.Missing,
        interactive: bool | None | yuio.Missing,
    ):
        with _IO_LOCK:
            policy_changed = False
            if color is not yuio.MISSING and not _same_setting(color, self.color):
                self.color = color
                # Over the streams captured when the state was built, not whatever
                # `sys.stderr` and `sys.stdout` hold now.
                self.stderr_term, self.stdout_term = _make_terms(
                    color, self.stderr_term.ostream, self.stdout_term.ostream
                )
                for channel in (self.stderr_channel, self.stderr_bypass_channel):
                    channel.term = self.stderr_term
                for channel in (self.stdout_channel, self.stdout_bypass_channel):
                    channel.term = self.stdout_term
                self._tty_channel = yuio.MISSING
                policy_changed = True
            if interactive is not yuio.MISSING and not _same_setting(
                interactive, self.interactive
            ):
                self.interactive = interactive
                policy_changed = True
            if policy_changed:
                # The palette is asked for under the policy, and themes adapt to it.
                self._policy = None
                self._palette = yuio.MISSING
                self._themes = None
            if theme is not None and theme is not self.theme:
                self.theme = theme
                self._themes = None

    @property
    def policy(self) -> _TerminalPolicy:
        policy = self._policy
        if policy is None:
            with _IO_LOCK:
                policy = self._policy
                if policy is None:
                    policy = _TerminalPolicy.resolve(self.stderr_term, self.interactive)
                    self._policy = policy
        return policy

    def tty_channel(self) -> _StdChannel | None:
        # The controlling terminal, for prompts that `--interactive` moves there.
        channel = self._tty_channel
        if channel is yuio.MISSING:
            with _IO_LOCK:
                channel = self._tty_channel
                if channel is yuio.MISSING:
                    tty = yuio.term.get_tty(color_support=self.color)
                    channel = (
                        _StdChannel(tty, on_display=True, bypass_suspension=True)
                        if tty is not None
                        else None
                    )
                    self._tty_channel = channel
        return channel

    def palette(self) -> yuio.term.TerminalPalette | None:
        with _IO_LOCK:
            palette = self._palette
            if palette is yuio.MISSING:
                # Stored before the query: a failure is logged, and a `Handler`
                # that prints the record reads the palette again.
                palette = self._palette = None
                term = self.stderr_term
                if (
                    self.policy.may_query_palette
                    and yuio.term.is_foreground(term.ostream)
                    and yuio.term.is_foreground(term.istream)
                ):
                    try:
                        palette = yuio.term.query_terminal_palette(term)
                        self._palette = palette
                    except Exception:
                        try:
                            yuio._logger.warning(
                                "terminal palette query error", exc_info=True
                            )
                        except Exception:
                            # A failed warning must not raise.
                            pass
            return palette

    @property
    def stderr_theme(self) -> yuio.theme.Theme:
        return self.adapted_themes()[0]

    @property
    def stdout_theme(self) -> yuio.theme.Theme:
        return self.adapted_themes()[1]

    def adapted_themes(self) -> tuple[yuio.theme.Theme, yuio.theme.Theme]:
        themes = self._themes
        if themes is None:
            with _IO_LOCK:
                themes = self._themes
                if themes is None:
                    if self._adapting:
                        # A `for_term` that reads the theme back gets the base one.
                        return self.theme, self.theme
                    self._adapting = True
                    try:
                        stderr_theme = self.theme.for_term(
                            self.stderr_term, self.palette()
                        )
                        if yuio.term.same_device(
                            self.stdout_term.ostream, self.stderr_term.ostream
                        ):
                            stdout_theme = stderr_theme
                        else:
                            stdout_theme = self.theme.for_term(self.stdout_term, None)
                    finally:
                        self._adapting = False
                    themes = self._themes = stderr_theme, stdout_theme
                    if self.display is not None:
                        self.display.reconfigure(self.stderr_term, stderr_theme)
        return themes


def _make_terms(
    color: yuio.term.ColorSupport | bool | None,
    stderr_stream: _t.TextIO,
    stdout_stream: _t.TextIO,
) -> tuple[yuio.term.InteractiveTerm, yuio.term.InteractiveTerm]:
    # A windowed program has no standard input.
    istream = sys.stdin if sys.stdin is not None else yuio.util.ClosedIO()
    stderr_term = yuio.term.get_interactive_term_from_streams(
        stderr_stream, istream, color_support=color
    )
    stdout_term = yuio.term.get_interactive_term_from_streams(
        stdout_stream, istream, color_support=color
    )
    return stderr_term, stdout_term


def _same_setting(a: object, b: object) -> bool:
    # `True == ColorSupport.ANSI` under IntEnum; a bool and a level are
    # different settings.
    return type(a) is type(b) and a == b


def _state() -> _IoState:
    global _STATE

    state = _STATE
    if state is None:
        with _IO_LOCK:
            state = _STATE
            if state is None:
                state = _IoState.from_std_streams(
                    theme=None, color=None, interactive=None
                )
                # Assigned last: other threads check `_STATE` without the lock.
                _STATE = state
    return state


def _display(*, wrap_stdio: bool = True) -> _Display:
    state = _state()
    # Adapting the theme runs user code in `Theme.for_term`. If that code logs,
    # it re-enters this function and builds the display with the base theme;
    # `adapted_themes` then reconfigures the display with the adapted one.
    theme = state.stderr_theme
    display = state.display
    if display is None:
        with _IO_LOCK:
            display = state.display
            if display is None:
                display = state.display = _Display(state.stderr_term, theme)
                if wrap_stdio:
                    display.wrap_streams()
    return display


def setup(
    *,
    theme: yuio.theme.Theme | None = None,
    color: yuio.term.ColorSupport | bool | None | yuio.Missing = yuio.MISSING,
    interactive: bool | None | yuio.Missing = yuio.MISSING,
    wrap_stdio: bool | yuio.Missing = yuio.MISSING,
):
    """
    Configure :mod:`yuio.io`.

    Each argument overrides the value configured before it; an argument that
    is not given keeps that value.

    :param theme:
        theme used for output. The default is :class:`yuio.theme.DefaultTheme`.
    :param color:
        the program's color setting:

        -   a :class:`~yuio.color.ColorSupport` level is used as given;
        -   :data:`False` disables color;
        -   :data:`None` auto-detects. It honors :cli:env:`NO_COLOR`,
            :cli:env:`FORCE_NO_COLOR`, :cli:env:`FORCE_COLOR`,
            ``TERM``, and ``COLORTERM`` environment variables;
        -   :data:`True` auto-detects, but forces color on any stream to be at least
            :attr:`ColorSupport.ANSI <yuio.color.ColorSupport.ANSI>`.

        The default is :data:`None`.

        .. seealso::

            :func:`yuio.term.get_term_from_stream`
    :param interactive:
        whether interactive features, such as :func:`ask`, are enabled:

        -   :data:`False` disables them; useful for flags such as ``--yes``;
        -   :data:`True` force-enables them. If :data:`~sys.stdin`
            or :data:`~sys.stderr` is redirected, Yuio talks to the user
            on ``/dev/tty`` instead;
        -   :data:`None` auto-detects, see :func:`interactive`.

        The default is :data:`None`.
    :param wrap_stdio:
        if set to :data:`True`, wraps the standard streams that go to the
        terminal that tasks are drawn on, so that they don't interfere with
        Yuio's progress bars and widgets.

        The default is :data:`True`.

        .. note::

           If you're working with some other library that wraps :data:`sys.stdout`
           and :data:`sys.stderr`, such as colorama_, initialize it before the
           first call into :mod:`yuio.io`.

    .. _colorama: https://github.com/tartley/colorama

    """

    global _STATE

    with _IO_LOCK:
        state = _STATE
        if state is None:
            _STATE = _IoState.from_std_streams(
                theme=theme,
                color=None if color is yuio.MISSING else color,
                interactive=None if interactive is yuio.MISSING else interactive,
            )
        else:
            state.configure(theme=theme, color=color, interactive=interactive)

    display = _display(wrap_stdio=wrap_stdio is not False)

    # Setup usually runs in the main thread, so it's a perfect opportunity
    # to start background thread and register signal handlers.
    display.ensure_bg_updates()

    if wrap_stdio is True:
        display.wrap_streams()
    elif wrap_stdio is False:
        display.restore_streams()


def get_theme() -> yuio.theme.Theme:
    """
    Get the theme Yuio formats with: the one :func:`setup` was configured with,
    adapted for the standard error stream by
    :meth:`yuio.theme.Theme.for_term`.

    If global setup wasn't performed, this function implicitly performs it.

    :returns:
        Instance of :class:`~yuio.theme.Theme` that's used to format messages and tasks.

    """

    return _state().stderr_theme


def get_term() -> yuio.term.InteractiveTerm:
    """
    Get the terminal Yuio prints to: :data:`sys.stderr` paired with
    :data:`sys.stdin`, with the program's color setting applied.

    Unlike :func:`get_theme`, this doesn't query the terminal.

    """

    return _state().stderr_term


def get_color_setting() -> yuio.term.ColorSupport | bool | None:
    """
    Get the program's color setting: the `color` given to :func:`setup`,
    or :data:`None` if colors are auto-detected.

    Pass it to :meth:`MessageChannel.from_stream` or
    :func:`yuio.term.get_term_from_stream` to color a stream of your own
    the same way the standard streams are colored.

    """

    return _state().color


def wrap_streams():
    """
    Wrap :data:`sys.stdout` and :data:`sys.stderr` so that printing to them
    doesn't interfere with Yuio's progress bars and widgets. Only streams that
    go to the terminal that tasks are drawn on are wrapped.

    Yuio does this on its own, see :func:`setup`. Call this function to wrap
    the streams again after :func:`restore_streams`.

    .. note::

        If you're working with some other library that wraps :data:`sys.stdout`
        and :data:`sys.stderr`, such as colorama_, initialize it before the first
        call into :mod:`yuio.io`.

    .. _colorama: https://github.com/tartley/colorama

    """

    _display().wrap_streams()


def restore_streams():
    """
    Restore wrapped streams. If streams weren't wrapped, this function
    has no effect.

    .. seealso::

        :func:`wrap_streams`, :func:`setup`

    """

    state = _STATE
    if state is not None and state.display is not None:
        state.display.restore_streams()


def streams_wrapped() -> bool:
    """
    Check if :func:`wrap_streams` has run. See :func:`setup`.

    :func:`wrap_streams` leaves alone a stream that doesn't go to the terminal
    that tasks are drawn on, so this can be :data:`True` even if only one stream,
    or neither, is wrapped. To check a particular stream, compare it with
    :func:`orig_stdout` or :func:`orig_stderr`.

    :returns:
        :data:`True` between :func:`wrap_streams` and :func:`restore_streams`,
        :data:`False` otherwise.

    """

    state = _STATE
    display = state.display if state is not None else None
    return display is not None and display.streams_wrapped


def orig_stderr() -> _t.TextIO:
    """
    Return the original :data:`sys.stderr` before wrapping.

    """

    state = _STATE
    display = state.display if state is not None else None
    orig = display._orig_stderr if display is not None else None
    return sys.stderr if orig is None else orig


def orig_stdout() -> _t.TextIO:
    """
    Return the original :data:`sys.stdout` before wrapping.

    """

    state = _STATE
    display = state.display if state is not None else None
    orig = display._orig_stdout if display is not None else None
    return sys.stdout if orig is None else orig


@_t.overload
def info(msg: _t.LiteralString, /, *args: _t.Any, **kwargs: _t.Any): ...


@_t.overload
def info(msg: yuio.string.ToColorable, /, **kwargs: _t.Any): ...


def info(msg: yuio.string.ToColorable, /, *args, **kwargs):
    """info(msg: typing.LiteralString, /, *args, **kwargs)
    info(msg: ~string.templatelib.Template, /, **kwargs) ->
    info(msg: ~yuio.string.ToColorable, /, **kwargs) ->

    Print an info message.

    :param msg:
        message to print.
    :param args:
        arguments for ``%``\\ -formatting the message.
    :param kwargs:
        any additional keyword arguments will be passed to :func:`raw`.

    """

    _state().stderr_channel.info(msg, *args, **kwargs)


@_t.overload
def warning(msg: _t.LiteralString, /, *args: _t.Any, **kwargs: _t.Any): ...


@_t.overload
def warning(msg: yuio.string.ToColorable, /, **kwargs: _t.Any): ...


def warning(msg: yuio.string.ToColorable, /, *args, **kwargs):
    """warning(msg: typing.LiteralString, /, *args, **kwargs)
    warning(msg: ~string.templatelib.Template, /, **kwargs) ->
    warning(msg: ~yuio.string.ToColorable, /, **kwargs) ->

    Print a warning message.

    :param msg:
        message to print.
    :param args:
        arguments for ``%``\\ -formatting the message.
    :param kwargs:
        any additional keyword arguments will be passed to :func:`raw`.

    """

    _state().stderr_channel.warning(msg, *args, **kwargs)


@_t.overload
def success(msg: _t.LiteralString, /, *args: _t.Any, **kwargs: _t.Any): ...


@_t.overload
def success(msg: yuio.string.ToColorable, /, **kwargs: _t.Any): ...


def success(msg: yuio.string.ToColorable, /, *args, **kwargs):
    """success(msg: typing.LiteralString, /, *args, **kwargs)
    success(msg: ~string.templatelib.Template, /, **kwargs) ->
    success(msg: ~yuio.string.ToColorable, /, **kwargs) ->

    Print a success message.

    :param msg:
        message to print.
    :param args:
        arguments for ``%``\\ -formatting the message.
    :param kwargs:
        any additional keyword arguments will be passed to :func:`raw`.

    """

    _state().stderr_channel.success(msg, *args, **kwargs)


@_t.overload
def error(msg: _t.LiteralString, /, *args: _t.Any, **kwargs: _t.Any): ...


@_t.overload
def error(msg: yuio.string.ToColorable, /, **kwargs: _t.Any): ...


def error(msg: yuio.string.ToColorable, /, *args, **kwargs):
    """error(msg: typing.LiteralString, /, *args, **kwargs)
    error(msg: ~string.templatelib.Template, /, **kwargs) ->
    error(msg: ~yuio.string.ToColorable, /, **kwargs) ->

    Print an error message.

    :param msg:
        message to print.
    :param args:
        arguments for ``%``\\ -formatting the message.
    :param kwargs:
        any additional keyword arguments will be passed to :func:`raw`.

    """

    _state().stderr_channel.error(msg, *args, **kwargs)


@_t.overload
def error_with_tb(
    msg: _t.LiteralString,
    /,
    *args: _t.Any,
    exc_info: ExcInfo | bool | None = True,
    **kwargs: _t.Any,
): ...


@_t.overload
def error_with_tb(
    msg: yuio.string.ToColorable,
    /,
    *,
    exc_info: ExcInfo | bool | None = True,
    **kwargs: _t.Any,
): ...


def error_with_tb(
    msg: yuio.string.ToColorable,
    /,
    *args,
    exc_info: ExcInfo | bool | None = True,
    **kwargs,
):
    """error_with_tb(msg: typing.LiteralString, /, *args, **kwargs)
    error_with_tb(msg: ~string.templatelib.Template, /, **kwargs) ->
    error_with_tb(msg: ~yuio.string.ToColorable, /, **kwargs) ->

    Print an error message and capture the current exception.

    Call this function in the ``except`` clause of a ``try`` block
    or in an ``__exit__`` function of a context manager to attach
    current exception details to the log message.

    :param msg:
        message to print.
    :param args:
        arguments for ``%``\\ -formatting the message.
    :param kwargs:
        any additional keyword arguments will be passed to :func:`raw`.

    """

    _state().stderr_channel.error_with_tb(msg, *args, exc_info=exc_info, **kwargs)


@_t.overload
def failure(msg: _t.LiteralString, /, *args: _t.Any, **kwargs: _t.Any): ...


@_t.overload
def failure(msg: yuio.string.ToColorable, /, **kwargs: _t.Any): ...


def failure(msg: yuio.string.ToColorable, /, *args, **kwargs):
    """failure(msg: typing.LiteralString, /, *args, **kwargs)
    failure(msg: ~string.templatelib.Template, /, **kwargs) ->
    failure(msg: ~yuio.string.ToColorable, /, **kwargs) ->

    Print a failure message.

    :param msg:
        message to print.
    :param args:
        arguments for ``%``\\ -formatting the message.
    :param kwargs:
        any additional keyword arguments will be passed to :func:`raw`.

    """

    _state().stderr_channel.failure(msg, *args, **kwargs)


@_t.overload
def failure_with_tb(
    msg: _t.LiteralString,
    /,
    *args: _t.Any,
    exc_info: ExcInfo | bool | None = True,
    **kwargs: _t.Any,
): ...


@_t.overload
def failure_with_tb(
    msg: yuio.string.ToColorable,
    /,
    *,
    exc_info: ExcInfo | bool | None = True,
    **kwargs: _t.Any,
): ...


def failure_with_tb(
    msg: yuio.string.ToColorable,
    /,
    *args,
    exc_info: ExcInfo | bool | None = True,
    **kwargs,
):
    """failure_with_tb(msg: typing.LiteralString, /, *args, **kwargs)
    failure_with_tb(msg: ~string.templatelib.Template, /, **kwargs) ->
    failure_with_tb(msg: ~yuio.string.ToColorable, /, **kwargs) ->

    Print a failure message and capture the current exception.

    Call this function in the ``except`` clause of a ``try`` block
    or in an ``__exit__`` function of a context manager to attach
    current exception details to the log message.

    :param msg:
        message to print.
    :param args:
        arguments for ``%``\\ -formatting the message.
    :param kwargs:
        any additional keyword arguments will be passed to :func:`raw`.

    """

    _state().stderr_channel.failure_with_tb(msg, *args, exc_info=exc_info, **kwargs)


@_t.overload
def heading(
    msg: _t.LiteralString, /, *args: _t.Any, level: int = 1, **kwargs: _t.Any
): ...


@_t.overload
def heading(msg: yuio.string.ToColorable, /, *, level: int = 1, **kwargs: _t.Any): ...


def heading(msg: yuio.string.ToColorable, /, *args, level: int = 1, **kwargs):
    """heading(msg: typing.LiteralString, /, *args, level: int = 1, **kwargs)
    heading(msg: ~string.templatelib.Template, /, *, level: int = 1, **kwargs) ->
    heading(msg: ~yuio.string.ToColorable, /, *, level: int = 1, **kwargs) ->

    Print a heading message.

    :param msg:
        message to print.
    :param args:
        arguments for ``%``\\ -formatting the message.
    :param level:
        level of the heading.
    :param kwargs:
        any additional keyword arguments will be passed to :func:`raw`.

    """

    _state().stderr_channel.heading(msg, *args, level=level, **kwargs)


def md(
    msg: str, /, *, dedent: bool = True, allow_headings: bool = True, **kwargs: _t.Any
):
    """
    Print a markdown-formatted text.

    Yuio supports most CommonMark block markup; tables and raw HTML blocks are
    not supported. See :mod:`yuio.md` for more info.

    :param msg:
        message to print.
    :param dedent:
        whether to remove leading indent from `msg`.
    :param allow_headings:
        whether to render headings as actual headings or as paragraphs.
    :param kwargs:
        any additional keyword arguments will be passed to :func:`raw`.

    """

    _state().stderr_channel.md(
        msg, dedent=dedent, allow_headings=allow_headings, **kwargs
    )


def rst(
    msg: str, /, *, dedent: bool = True, allow_headings: bool = True, **kwargs: _t.Any
):
    """
    Print a RST-formatted text.

    Yuio supports most RST block markup; tables and option lists are not
    supported. See :mod:`yuio.rst` for more info.

    :param msg:
        message to print.
    :param dedent:
        whether to remove leading indent from `msg`.
    :param allow_headings:
        whether to render headings as actual headings or as paragraphs.
    :param kwargs:
        any additional keyword arguments will be passed to :func:`raw`.

    """

    _state().stderr_channel.rst(
        msg, dedent=dedent, allow_headings=allow_headings, **kwargs
    )


def br(**kwargs: _t.Any):
    """
    Print an empty string.

    :param kwargs:
        any additional keyword arguments will be passed to :func:`raw`.

    """

    _state().stderr_channel.br(**kwargs)


@_t.overload
def hr(
    msg: _t.LiteralString = "",
    /,
    *args: _t.Any,
    weight: int | str = 1,
    **kwargs: _t.Any,
): ...


@_t.overload
def hr(msg: yuio.string.ToColorable, /, *, weight: int | str = 1, **kwargs: _t.Any): ...


def hr(msg: yuio.string.ToColorable = "", /, *args, weight: int | str = 1, **kwargs):
    """hr(msg: typing.LiteralString = "", /, *args, weight: int | str = 1, **kwargs)
    hr(msg: ~string.templatelib.Template, /, *, weight: int | str = 1, **kwargs) ->
    hr(msg: ~yuio.string.ToColorable, /, *, weight: int | str = 1, **kwargs) ->

    Print a horizontal ruler.

    :param msg:
        message to print in the middle of the ruler.
    :param args:
        arguments for ``%``\\ -formatting the message.
    :param weight:
        weight or style of the ruler:

        -   ``0`` prints no ruler (but still prints centered text),
        -   ``1`` prints normal ruler,
        -   ``2`` prints bold ruler.

        More weights come from theme rules that set :data:`yuio.theme.RULER`
        on ``hr[weight=…]``.
    :param kwargs:
        any additional keyword arguments will be passed to :func:`raw`.

    """

    _state().stderr_channel.hr(msg, *args, weight=weight, **kwargs)


@_t.overload
def hl(
    msg: _t.LiteralString,
    /,
    *args: _t.Any,
    syntax: str,
    dedent: bool = True,
    **kwargs: _t.Any,
): ...


@_t.overload
def hl(
    msg: str,
    /,
    *,
    syntax: str,
    dedent: bool = True,
    **kwargs: _t.Any,
): ...


def hl(
    msg: str,
    /,
    *args,
    syntax: str,
    dedent: bool = True,
    **kwargs,
):
    """hl(msg: typing.LiteralString, /, *args, syntax: str, dedent: bool = True, **kwargs)
    hl(msg: str, /, *, syntax: str, dedent: bool = True, **kwargs) ->

    Print highlighted code. See :mod:`yuio.hl` for more info.

    :param msg:
        code to highlight.
    :param args:
        arguments for ``%``-formatting the highlighted code.
    :param syntax:
        name of syntax. To use a custom highlighter, register it via
        :func:`yuio.hl.register_highlighter` and pass its name.
    :param dedent:
        whether to remove leading indent from `msg`.
    :param kwargs:
        any additional keyword arguments will be passed to :func:`raw`.

    """

    _state().stderr_channel.hl(msg, *args, syntax=syntax, dedent=dedent, **kwargs)


def raw(
    msg: yuio.string.Colorable,
    /,
    *,
    tag: str | None = None,
    exc_info: ExcInfo | bool | None = None,
    add_newline: bool = False,
    wrap: bool = False,
):
    """
    Print any :class:`~yuio.string.ToColorable`.

    This is a bridge between :mod:`yuio.io` and lower-level
    modules like :mod:`yuio.string`.

    :param msg:
        message to print.
    :param tag:
        tag that will be used to add color and decoration to the message.

        The message renders inside the scope :samp:`msg[tag={tag}]`.
        The scope's color is the message's color, and its
        :data:`~yuio.theme.MARKER`, drawn in the color of its ``marker`` leaf,
        goes before the first line. A selector can test a tag made
        of characters ``[A-Za-z0-9_:-]``; any other tag still opens ``msg``,
        but only rules that don't test the tag reach it.
    :param exc_info:
        either a boolean indicating that the current exception
        should be captured, or a tuple of three elements, as returned
        by :func:`sys.exc_info`.
    :param add_newline:
        adds newline after the message.
    :param wrap:
        whether to wrap message before printing it.

    """

    _state().stderr_channel.raw(
        msg,
        tag=tag,
        exc_info=exc_info,
        add_newline=add_newline,
        wrap=wrap,
    )


@_tx.open
class UserIoError(yuio.PrettyException, IOError):
    """
    Raised when interaction with user fails.

    """


def _place_notice(channel: MessageChannelBase, msg: _t.LiteralString, *args) -> None:
    try:
        channel.warning(msg, *args)
    except Exception:
        # A failed notice must not raise.
        pass


def _wait_for_foreground(channel: _StdChannel):
    # If the program is in the background, stop until `fg` brings it back.
    # Only makes sense when the question is on a terminal.
    term = channel.interactive_term
    if not term.is_tty:
        return

    # Stopping with nothing that can resume the program is a hang.
    if not yuio.term._may_stop_on(term.ostream):
        return

    _place_notice(
        channel,
        "User input is requested in background process, use `fg %s` to resume",
        os.getpid(),
    )
    yuio.term._pause()


def _prompt_channel() -> _StdChannel:
    # A prompt prints past a pause: a queued prompt can't be answered.
    # `--interactive` moves it to the tty when there is one.
    state = _state()
    if state.interactive:
        channel = state.tty_channel()
        if channel is not None:
            return channel
    return state.stderr_bypass_channel


def _child_descriptors(term: yuio.term.InteractiveTerm, what: str) -> tuple[int, int]:
    # Descriptors a child process inherits. An unoverridden `TextIO.fileno`
    # returns `None` instead of raising.
    try:
        tty_in, tty_out = term.istream.fileno(), term.ostream.fileno()
    except (AttributeError, OSError, ValueError):
        tty_in = tty_out = None
    if isinstance(tty_in, int) and isinstance(tty_out, int):
        return tty_in, tty_out
    raise UserIoError("%s: terminal streams don't have file descriptors", what)


def _describe_value(parser: yuio.parse.Parser[_t.Any], value: _t.Any) -> str:
    # A default may not be of the parser's type.
    try:
        return parser.describe_value(value)
    except TypeError:
        return str(value)


def _report_skipped_question(
    channel: MessageChannelBase,
    msg: str,
    args: tuple[_t.Any, ...],
    /,
    *,
    parser: yuio.parse.Parser[_t.Any],
    value: _t.Any,
    reason: str,
):
    # A secret value never goes into the output.
    question = yuio.string.colorize(msg, *args, ctx=channel.make_repr_context())
    if parser.is_secret():
        _place_notice(
            channel,
            "Not asking `%s` because %s, using the default",
            question,
            reason,
        )
    else:
        _place_notice(
            channel,
            "Not asking `%s` because %s, using `%s`",
            question,
            reason,
            _describe_value(parser, value),
        )


def _readline(channel: _StdChannel) -> str:
    # Empty string means EOF; a blank line still has its line ending.
    istream = channel.interactive_term.istream
    line = "" if istream.closed else istream.readline()
    if not line:
        raise EOFError("end of input")
    return line.rstrip("\r\n")


if os.name == "posix":
    # Getpass implementation is based on the standard `getpass` module, with a few
    # Yuio-specific modifications.

    def _getpass_fallback(
        channel: _StdChannel, prompt: yuio.string.ColorizedString
    ) -> str:
        channel.warning("Warning: Password input may be echoed.")
        return _read(channel, prompt)

    def _read(channel: _StdChannel, prompt: yuio.string.ColorizedString) -> str:
        channel.raw(prompt, add_newline=False)
        return _readline(channel)

    def _getpass(channel: _StdChannel, prompt: yuio.string.ColorizedString) -> str:
        import termios

        term = channel.interactive_term

        try:
            fd = term.istream.fileno()
        except (AttributeError, ValueError):
            # We can't control the tty or stdin. Give up and use normal IO.
            return _getpass_fallback(channel, prompt)

        result: str | None = None

        try:
            prev_mode = termios.tcgetattr(fd)
            new_mode = prev_mode.copy()
            new_mode[3] &= ~termios.ECHO
            tcsetattr_flags = termios.TCSAFLUSH | getattr(termios, "TCSASOFT", 0)
            try:
                termios.tcsetattr(fd, tcsetattr_flags, new_mode)
                channel.raw(prompt, add_newline=False)
                result = _readline(channel)
                term.ostream.write("\n")
                term.ostream.flush()
            finally:
                termios.tcsetattr(fd, tcsetattr_flags, prev_mode)
        except termios.error:
            if result is not None:
                # `readline` succeeded, the final `tcsetattr` failed. Reraise instead
                # of leaving the terminal in an unknown state.
                raise
            else:
                # We can't control the tty or stdin. Give up and use normal IO.
                return _getpass_fallback(channel, prompt)

        assert result is not None
        return result

elif os.name == "nt":

    def _do_read(
        channel: _StdChannel, prompt: yuio.string.ColorizedString, echo: bool
    ) -> str:
        import msvcrt

        if channel.term.ostream_is_tty:
            channel.raw(prompt, add_newline=False)
        else:
            for c in str(prompt):
                msvcrt.putwch(c)

        if channel.term.ostream_is_tty and echo:
            return _readline(channel)
        else:
            result = ""
            while True:
                c = msvcrt.getwch()
                if c == "\0" or c == "\xe0":
                    # Read key scan code and ignore it.
                    msvcrt.getwch()
                    continue
                if c == "\r" or c == "\n":
                    break
                if c == "\x03":
                    raise KeyboardInterrupt
                if c == "\b":
                    if result:
                        msvcrt.putwch("\b")
                        msvcrt.putwch(" ")
                        msvcrt.putwch("\b")
                        result = result[:-1]
                else:
                    result = result + c
                    if echo:
                        msvcrt.putwch(c)
                    else:
                        msvcrt.putwch("*")
            msvcrt.putwch("\r")
            msvcrt.putwch("\n")

        return result

    def _read(channel: _StdChannel, prompt: yuio.string.ColorizedString):
        return _do_read(channel, prompt, echo=True)

    def _getpass(channel: _StdChannel, prompt: yuio.string.ColorizedString):
        return _do_read(channel, prompt, echo=False)

else:

    def _getpass(channel: _StdChannel, prompt: yuio.string.ColorizedString) -> str:
        channel.warning("Warning: Password input may be echoed.")
        return _read(channel, prompt)

    def _read(channel: _StdChannel, prompt: yuio.string.ColorizedString) -> str:
        channel.raw(prompt, add_newline=False)
        return _readline(channel)


@dataclass(frozen=True)
class _QuestionBlock:
    # Every method is called with `question` open.
    msg: str
    args: tuple[_t.Any, ...]
    needs_colon: bool
    details: str | None
    hint: yuio.desc.Desc | None
    default_description: str | None

    def render(
        self,
        ctx: yuio.string.ReprContext,
        width: int | None,
        indent: yuio.string.AnyString,
        continuation_indent: yuio.string.AnyString,
        question: yuio.string.ColorizedString | None = None,
    ) -> tuple[list[yuio.string.ColorizedString], bool]:
        # Lines without newlines, and whether the block is compact. A compact
        # block carries the hint, the default and the colon on its last line;
        # an expanded one leaves the input line to the caller. `question`, if
        # given, is the question already formatted in this scope; the widget
        # gives none, so its text takes the rules of its own scope.
        color = ctx.get(yuio.theme.COLOR)
        if question is None:
            question = yuio.string.colorize(self.msg, *self.args, ctx=ctx)
        lines = question.wrap(
            width,
            indent=indent,
            continuation_indent=continuation_indent,
            break_long_nowrap_words=True,
        )
        if not lines:
            lines = [yuio.string.ColorizedString(indent)]

        if not self.details:
            tail = yuio.string.ColorizedString(color)
            if self.hint is not None:
                tail += " ("
                with ctx.scope("hint"):
                    tail += ctx.str(self.hint)
                tail += color
                tail += ")"
            if (default_text := self.default_text(ctx)) is not None:
                tail += " "
                tail += default_text
                tail += color
            if self.needs_colon:
                tail += ":"
            # One more column for the space before the cursor.
            if width is None or lines[-1].width + tail.width + 1 <= width:
                lines[-1] += tail
                return lines, True
        else:
            with ctx.scope("details"):
                details = yuio.string.colorize(self.details, ctx=ctx)
            lines += details.wrap(
                width,
                indent=continuation_indent,
                continuation_indent=continuation_indent,
                break_long_nowrap_words=True,
            )

        if self.hint is not None:
            with ctx.scope("hint"):
                hint_color = ctx.get(yuio.theme.COLOR)
                listing = self.hint.listing(ctx)
                if listing is None:
                    note = ctx.str(self.hint)
                    items = []
                else:
                    note = listing.note
                    items = listing.body.with_base_color(hint_color).splitlines()
            if note:
                lines.append(
                    yuio.string.ColorizedString(
                        continuation_indent, color, "(", hint_color, note, color, ")"
                    )
                )
            lines += (
                yuio.string.ColorizedString(continuation_indent, i) for i in items
            )
        return lines, False

    def default_text(
        self, ctx: yuio.string.ReprContext
    ) -> yuio.string.ColorizedString | None:
        if not self.default_description:
            return None
        color = ctx.get(yuio.theme.COLOR)
        res = yuio.string.ColorizedString(color, "[")
        res += ctx.get_color("default")
        res += self.default_description
        res += color
        res += "]"
        return res

    def answered(
        self,
        ctx: yuio.string.ReprContext,
        question: yuio.string.ColorizedString,
        answer: str,
    ) -> yuio.string.ColorizedString:
        res = yuio.string.ColorizedString(question)
        res += ctx.get(yuio.theme.COLOR)
        if self.needs_colon:
            res += ":"
        res += " "
        res += ctx.get_color("answer")
        res += answer
        return res

    def __colorized_str__(
        self, ctx: yuio.string.ReprContext
    ) -> yuio.string.ColorizedString:
        # The widget form: it adds the decoration and indents the lines itself.
        res = yuio.string.ColorizedString()
        for i, line in enumerate(self.render(ctx, ctx.width, "", "")[0]):
            if i:
                res.append_str("\n")
            res.append_colorized_str(line)
        return res


def _question_widget(block: _QuestionBlock) -> yuio.widget.Widget[_t.Never]:
    return yuio.widget.InScope(yuio.widget.Text(block, marker=True), "question")


def _error_widget(error: Exception) -> yuio.widget.Widget[_t.Never]:
    return yuio.widget.InScope(
        yuio.widget.Text(error, marker=True), "question", "msg", tag="error"
    )


class _AskWidget(yuio.widget.Widget[T], _t.Generic[T]):
    _layout: yuio.widget.VerticalLayout[T]

    def __init__(self, block: _QuestionBlock, widget: yuio.widget.Widget[T]):
        self._question = _question_widget(block)
        self._error: yuio.widget.Widget[_t.Never] | None = None
        self._inner = widget

    @_t.override
    def event(self, e: yuio.widget.KeyboardEvent, /) -> yuio.widget.Result[T] | None:
        try:
            result = self._inner.event(e)
        except yuio.parse.ParsingError as err:
            self._error = _error_widget(err)
        else:
            self._error = None
            return result

    @_t.override
    def layout(self, rc: yuio.widget.RenderContext, /) -> tuple[int, int]:
        builder = (
            yuio.widget.VerticalLayoutBuilder()
            .add(self._question)
            .add(self._inner, receive_events=True)
        )
        if self._error is not None:
            rc.bell()
            builder = builder.add(self._error)

        self._layout = builder.build()
        return self._layout.layout(rc)

    @_t.override
    def draw(self, rc: yuio.widget.RenderContext, /):
        self._layout.draw(rc)

    @property
    @_t.override
    def help_data(self) -> yuio.widget.WidgetHelp:
        return self._inner.help_data


def _ask(
    msg: _t.LiteralString,
    /,
    *args,
    parser: yuio.parse.Parser[_t.Any],
    default: _t.Any = yuio.MISSING,
    default_interactive: _t.Any = yuio.MISSING,
    input_description: str | None = None,
    default_description: str | None = None,
    details: str | None = None,
) -> _t.Any:
    if default_interactive is yuio.MISSING:
        default_interactive = default

    # Normalized before the skip report, which names the question too.
    msg = msg.rstrip()
    if msg.endswith(":"):
        needs_colon = True
        msg = msg[:-1]  # pyrefly: ignore[bad-assignment]
    else:
        needs_colon = bool(msg) and msg[-1] not in string.punctuation

    if reason := _state().policy.skip_reason:
        if default is yuio.MISSING:
            raise UserIoError("Can't ask a question because %s", reason)
        _report_skipped_question(
            _state().stderr_channel,
            msg,
            args,
            parser=parser,
            value=default,
            reason=reason,
        )
        return default

    channel = _prompt_channel()
    term = channel.interactive_term
    ctx = channel.make_repr_context()

    # Formatted before anything is shown, so a bad format raises here even
    # though a widget would draw it as an error message. The plain prompt
    # renders this text, and the widget's record repeats it.
    with ctx.scope("question"):
        question = yuio.string.colorize(msg, *args, ctx=ctx)

    if default_interactive is None and not yuio.parse._is_optional_parser(parser):
        parser = yuio.parse.Optional(parser)

    use_widget = term.can_run_widgets

    hint: yuio.desc.Desc | None
    if input_description:
        hint = yuio.desc.Desc.of(input_description)
    else:
        hint = yuio.desc.Desc.of(parser.describe())
        if hint.is_discardable():
            hint = None

    if default_interactive is not yuio.MISSING and default_description is None:
        default_description = _describe_value(parser, default_interactive)

    _wait_for_foreground(channel)

    if use_widget:
        # Use widget.

        block = _QuestionBlock(msg, args, needs_colon, details, None, None)

        if parser.is_secret():
            inner_widget = yuio.parse._secret_widget(
                parser, default_interactive, hint, default_description
            )
        else:
            inner_widget = parser.widget(default_interactive, hint, default_description)

        widget = _AskWidget(block, inner_widget)
        with SuspendOutput():
            try:
                result = widget.run(term, ctx.theme)
            except EOFError as e:  # pragma: no cover
                raise UserIoError("Unexpected end of input") from e
            except OSError as e:  # pragma: no cover
                raise UserIoError("Can't read user input") from e

            if result is yuio.MISSING:
                result = default_interactive

            with ctx.scope("question"):
                record = block.answered(ctx, question, _describe_value(parser, result))
            channel._yuio_internal__raw_in_scope(
                record, ("question", {}), wrap=True, add_newline=True
            )

            return result
    else:
        # Use raw input.

        block = _QuestionBlock(
            msg, args, needs_colon, details, hint, default_description
        )
        indent, continuation_indent = channel._get_indent(ctx)
        with ctx.scope("question"):
            indent, continuation_indent = _with_marker(ctx, indent, continuation_indent)
            lines, compact = block.render(
                ctx, ctx.width, indent, continuation_indent, question
            )
            if compact:
                # The whole question is the prompt, so a retry shows all of it.
                head = []
                prompt = yuio.string.ColorizedString()
                for i, line in enumerate(lines):
                    if i:
                        prompt += "\n"
                    prompt += line
                prompt += yuio.string.Esc(" ")
            else:
                head = lines
                prompt = yuio.string.ColorizedString(indent)
                if (default_text := block.default_text(ctx)) is not None:
                    prompt += default_text
                    prompt += yuio.string.Esc(" ")
        if parser.is_secret():
            do_input = _getpass
        else:
            do_input = _read
        with SuspendOutput():
            for line in head:
                channel.raw(line, add_newline=True)
            while True:
                try:
                    answer = do_input(channel, prompt)
                except EOFError as e:
                    if default is yuio.MISSING:
                        raise UserIoError("Unexpected end of input") from e
                    _report_skipped_question(
                        channel,
                        msg,
                        args,
                        parser=parser,
                        value=default,
                        reason="the input stream ran out",
                    )
                    return default
                except OSError as e:
                    raise UserIoError("Can't read user input") from e
                if not answer and default_interactive is not yuio.MISSING:
                    return default_interactive
                elif not answer:
                    channel.error("Input is required.")
                else:
                    try:
                        return parser.parse(answer)
                    except yuio.parse.ParsingError as e:
                        channel.error(e)


def _eval_hint(
    hint: _t.Any,
    globalns: dict[str, _t.Any] | None,
    localns: _t.Mapping[str, _t.Any] | None,
) -> _t.Any:
    # Resolves strings nested anywhere in the hint, the way an annotation is.
    holder = type("_Hint", (), {"__annotations__": {"hint": hint}})
    return _t.get_type_hints(holder, globalns, localns, include_extras=True)["hint"]


class _Asker:
    # Result of subscripting `ask` at runtime; holds the type hint from the
    # subscript and builds the parser from it on call.
    def __init__(
        self,
        hint: _t.Any,
        /,
        globalns: dict[str, _t.Any] | None = None,
        localns: _t.Mapping[str, _t.Any] | None = None,
    ):
        self._hint = hint
        self._globalns = globalns
        self._localns = localns

    def __call__(self, *args: _t.Any, **kwargs: _t.Any) -> _t.Any:
        if "parser" not in kwargs:
            hint = self._hint if self._hint is not None else str
            hint = _eval_hint(hint, self._globalns, self._localns)
            kwargs["parser"] = yuio.parse.from_type_hint(hint)
        return _ask(*args, **kwargs)

    @_t.override
    def __repr__(self) -> str:
        return f"ask[{_tx.type_repr(self._hint)}]"


class _AskMeta(type):
    # Type checkers see `ask` as a generic class whose `__new__` returns the
    # answer, so a subscript is a type argument and takes any type expression.
    if not TYPE_CHECKING:

        def __getitem__(cls, ty, /):
            frame = sys._getframe(1)
            return _Asker(ty, frame.f_globals, frame.f_locals)

        def __call__(cls, *args, **kwargs):
            if "parser" not in kwargs:
                kwargs["parser"] = yuio.parse.from_type_hint(str)
            return _ask(*args, **kwargs)

        def __repr__(cls) -> str:
            return "ask"


@_t.final
class ask(_t.Generic[S], metaclass=_AskMeta):
    """ask[T](msg: typing.LiteralString, /, *args, parser: ~yuio.parse.Parser[T] | None = None, default: U, default_interactive: typing.Any, input_description: str | None = None, default_description: str | None = None, details: str | None = None) -> T | U
    ask[T](msg: str, /, *, parser: ~yuio.parse.Parser[T] | None = None, default: U, default_interactive: typing.Any, input_description: str | None = None, default_description: str | None = None, details: str | None = None) -> T | U

    Ask user to provide an input, parse it and return a value.

    A question is only asked when the run is :func:`interactive`. Otherwise,
    `default` is returned, or :class:`UserIoError` is raised if there is none.

    :flag:`--interactive` forces the question. If :data:`sys.stderr`
    or :data:`sys.stdin` is redirected, the question goes to the controlling
    terminal instead.

    .. vhs:: /_tapes/questions.tape
        :alt: Demonstration of the `ask` function.
        :width: 480
        :height: 240

    :func:`ask` accepts generic parameters, which determine how input is parsed.
    For example, if you're asking for an enum element,
    Yuio will show user a choice widget.

    You can also supply a custom :class:`~yuio.parse.Parser`,
    which will determine the widget that is displayed to the user,
    the way autocompletion works, etc.

    If the terminal can't run widgets, for example when colors are disabled,
    the question is a plain line prompt.

    .. note::

        :func:`ask` is designed to interact with users, not to read data. If
        :data:`sys.stdin` is a file or a pipe, the run is not interactive, so
        the question isn't asked and the stream is never read. There is no way
        to feed answers in.

        When designing your program, make sure that users have alternative means
        to provide values: use configs or CLI arguments, allow passing passwords
        via environment variables, etc.

    :param msg:
        prompt to display to user.
    :param args:
        arguments for ``%``\\ - formatting the prompt.
    :param parser:
        parser to use to parse user input. See :mod:`yuio.parse` for more info.
    :param default:
        default value returned when the run is not interactive, so the question
        can't be asked. It is also returned when input runs out, for example
        when the user presses :kbd:`Ctrl+D` at a plain line prompt (a widget
        binds :kbd:`Ctrl+D` to accepting the answer, so it never gets there).

        When this default is used, a line with the question, the value, and
        the reason the question wasn't asked is printed where the prompt would
        have gone. For a secret answer, the line says a default was applied
        without naming it.
    :param default_interactive:
        default value to return if user input is empty. The prompt shows it,
        and :kbd:`enter` accepts it. If not given, `default` is used.

        Pass both when they differ: ``ask("Continue?", default_interactive=False,
        default=True)`` lets a user decide, but continues when there is nobody
        to ask.
    :param input_description:
        description of the expected input, like ``"yes/no"`` for boolean
        inputs.
    :param default_description:
        description of the `default_interactive` value.
    :param details:
        a longer explanation printed under the question, in both the plain
        prompt and the widget. Color tags work; ``%``-formatting doesn't,
        since `args` belong to `msg`. It is never truncated.
    :returns:
        parsed user input.
    :raises:
        raises :class:`UserIoError` if the question can't be asked, or input
        runs out, and there is no `default`. Also raises it if reading the
        answer fails, with or without a `default`.
    :example:
        .. invisible-code-block: python

            import enum

        .. code-block:: python

            class Level(enum.Enum):
                WARNING = "Warning"
                INFO = "Info"
                DEBUG = "Debug"


            answer = yuio.io.ask[Level](
                "Choose a logging level",
                default=Level.INFO,
            )

    """

    # With an annotated `cls`, pyright reads a bare `ask` as `ask[str]` before
    # `parser` can set `S`.
    if TYPE_CHECKING:

        @_t.overload
        def __new__(
            cls,
            msg: _t.LiteralString,
            /,
            *args: _t.Any,
            default: M | yuio.Missing = yuio.MISSING,
            default_interactive: _t.Any = yuio.MISSING,
            parser: yuio.parse.Parser[S] | None = None,
            input_description: str | None = None,
            default_description: str | None = None,
            details: str | None = None,
        ) -> S | M: ...
        @_t.overload
        def __new__(
            cls,
            msg: str,
            /,
            *,
            default: M | yuio.Missing = yuio.MISSING,
            default_interactive: _t.Any = yuio.MISSING,
            parser: yuio.parse.Parser[S] | None = None,
            input_description: str | None = None,
            default_description: str | None = None,
            details: str | None = None,
        ) -> S | M: ...
        def __new__(cls, *args, **kwargs) -> _t.Any: ...


class _WaitForUserWidget(yuio.widget.Widget[None]):
    def __init__(self, block: _QuestionBlock):
        self._prompt = _question_widget(block)

    @_t.override
    def layout(self, rc: yuio.widget.RenderContext, /) -> tuple[int, int]:
        return self._prompt.layout(rc)

    @_t.override
    def draw(self, rc: yuio.widget.RenderContext, /) -> None:
        self._prompt.draw(rc)

    @yuio.widget.bind(yuio.widget.Key.ENTER)
    @yuio.widget.bind(yuio.widget.Key.ESCAPE)
    @yuio.widget.bind("d", ctrl=True)
    @yuio.widget.bind(" ")
    def exit(self) -> yuio.widget.Result[None]:
        return yuio.widget.Result(None)


def wait_for_user(
    msg: _t.LiteralString = "Press <c note>enter</c> to continue",
    /,
    *args: _t.Any,
):
    """
    A simple function to wait for user to press enter.

    If the run is not :func:`interactive`, this function returns at once.
    It also returns if the input runs out or can't be read.

    :param msg:
        prompt to display to user.
    :param args:
        arguments for ``%``\\ - formatting the prompt.

    """

    if not interactive():
        return

    channel = _prompt_channel()
    term = channel.interactive_term
    ctx = channel.make_repr_context()

    _wait_for_foreground(channel)

    block = _QuestionBlock(msg.rstrip(), args, False, None, None, None)
    # Formatted before the prompt is shown, so a bad format raises here even
    # though a widget would draw it as an error message.
    with ctx.scope("question"):
        question = yuio.string.colorize(block.msg, *args, ctx=ctx)

    with SuspendOutput():
        try:
            if term.can_run_widgets:
                _WaitForUserWidget(block).run(term, ctx.theme)
            else:
                indent, continuation_indent = channel._get_indent(ctx)
                with ctx.scope("question"):
                    indent, continuation_indent = _with_marker(
                        ctx, indent, continuation_indent
                    )
                    *head, prompt = block.render(
                        ctx, ctx.width, indent, continuation_indent, question
                    )[0]
                for line in head:
                    channel.raw(line, add_newline=True)
                prompt += yuio.string.Esc(" ")
                _read(channel, prompt)
        except (OSError, EOFError):
            return


def interactive() -> bool:
    """
    Check whether this run is interactive, that is, whether there is a user
    who can answer a question.

    A run is interactive when no continuous integration environment is detected,
    a console is attached, and :data:`~sys.stdin` and :data:`~sys.stderr` are
    the same terminal. :data:`sys.stdout` is not checked, so a program that writes
    its result to a pipe or a file can still ask questions.

    """

    return _state().policy.interactive


def edit(
    text: str,
    /,
    *,
    comment_marker: str | None = None,
    editor: str | None = None,
    file_ext: str = ".txt",
    fallbacks: list[str] | None = None,
    dedent: bool = False,
) -> str:
    """
    Ask user to edit some text.

    This function creates a temporary file with the given text
    and opens it in an editor. After editing is done, it strips away
    all lines that start with `comment_marker`, if one is given.

    The editor is only launched when the run is :func:`interactive`. It runs
    on the terminal that :func:`ask` uses for questions.

    :param text:
        text to edit.
    :param comment_marker:
        lines starting with this marker will be removed from the output after edit.
    :param editor:
        overrides editor.

        On Unix, this should be a shell command, file path will be appended to it;
        on Windows, this should be an executable path.
    :param file_ext:
        extension for the temporary file, can be used to enable syntax highlighting
        in editors that support it.
    :param fallbacks:
        list of fallback editors to try, see :func:`detect_editor` for details.
    :param dedent:
        remove leading indentation from text before opening an editor.
    :returns:
        an edited string with comments removed.
    :raises:
        If editor is not available, returns a non-zero exit code, or launched in
        a non-interactive environment, a :class:`UserIoError` is raised.
    :example:
        .. skip: next

        .. code-block:: python

            message = yuio.io.edit(
                \"""
                    # Please enter the commit message for your changes. Lines starting
                    # with '#' will be ignored, and an empty message aborts the commit.
                \""",
                comment_marker="#",
                dedent=True,
            )

    """

    if not interactive():
        raise UserIoError("Can't run editor in non-interactive environment")

    channel = _prompt_channel()
    term = channel.interactive_term

    if editor is None:
        editor = detect_editor(fallbacks)

    if editor is None:
        if os.name == "nt":
            raise UserIoError("Can't find a usable editor")
        else:
            raise UserIoError(
                "Can't find a usable editor. Ensure that `$VISUAL` and `$EDITOR` "
                "environment variables contain correct path to an editor executable"
            )

    tty_in, tty_out = _child_descriptors(term, "Can't run editor")

    if dedent:
        text = _dedent(text)

    _wait_for_foreground(channel)

    fd, filepath = tempfile.mkstemp(text=True, suffix=file_ext)
    try:
        with open(fd, "w") as file:
            file.write(text)

        if os.name == "nt":
            # Windows doesn't use $VISUAL/$EDITOR, so shell execution is not needed.
            # Plus, quoting arguments for CMD.exe is hard af.
            args = [editor, filepath]
            shell = False
        else:
            # $VISUAL/$EDITOR can include flags, so we need to use shell instead.
            from shlex import quote

            args = f"{editor} {quote(filepath)}"
            shell = True

        try:
            with SuspendOutput():
                res = subprocess.run(
                    args,
                    check=False,
                    shell=shell,
                    stdin=tty_in,
                    stdout=tty_out,
                    stderr=tty_out,
                )
        except FileNotFoundError:
            raise UserIoError(
                "Can't use editor `%r`: no such file or directory",
                editor,
            )

        if res.returncode != 0:
            if res.returncode < 0:
                import signal

                try:
                    action = "died with"
                    code = signal.Signals(-res.returncode).name
                except ValueError:
                    action = "died with unknown signal"
                    code = res.returncode
            else:
                action = "returned exit code"
                code = res.returncode
            raise UserIoError(
                "Editing failed: editor `%r` %s `%s`",
                editor,
                action,
                code,
            )

        if not os.path.exists(filepath):
            raise UserIoError("Editing failed: can't read back edited file")
        else:
            with open(filepath) as file:
                text = file.read()
    finally:
        try:
            os.remove(filepath)
        except OSError:
            pass

    if comment_marker is not None:
        text = re.sub(
            r"^\s*" + re.escape(comment_marker) + r".*(\n|$)",
            "",
            text,
            flags=re.MULTILINE,
        )

    return text


def detect_editor(fallbacks: list[str] | None = None) -> str | None:
    """
    Detect the user's preferred editor.

    This function checks the ``VISUAL`` and ``EDITOR`` environment variables.
    If they're not set, it checks if any of the fallback editors are available.
    If none can be found, it returns :data:`None`.

    :param fallbacks:
        list of fallback editors to try. By default, we try "nano", "vim", "vi",
        "msedit", "edit", "notepad", "gedit".
    :returns:
        on Windows, returns an executable name; on Unix, may return a shell command
        or an executable name.

    """

    if os.name != "nt":
        if editor := os.environ.get("VISUAL"):
            return editor
        if editor := os.environ.get("EDITOR"):
            return editor

    if fallbacks is None:
        fallbacks = ["nano", "vim", "vi", "msedit", "edit", "notepad", "gedit"]
    for fallback in fallbacks:
        if shutil.which(fallback):
            return fallback
    return None


def shell(
    *,
    shell: str | None = None,
    fallbacks: list[str] | None = None,
    prompt_marker: str = "",
):
    """
    Launch an interactive shell and give user control over it.

    This function is useful in interactive scripts. For example, if the script is
    creating a release commit, it might be desired to give user a chance to inspect
    repository status before proceeding.

    The shell is only launched when the run is :func:`interactive`. It runs
    on the terminal that :func:`ask` uses for questions.

    :param shell:
        overrides shell executable.
    :param fallbacks:
        list of fallback shells to try, see :func:`detect_shell` for details.
    :param prompt_marker:
        if given, Yuio will try to add this marker to the shell's prompt
        to remind users that this shell is a sub-process of some script.

        This only works with Bash, Zsh, Fish, and PowerShell.

    :raises:
        If a shell is not available, or is launched in a non-interactive
        environment, a :class:`UserIoError` is raised.

    """

    if not interactive():
        raise UserIoError("Can't run shell in non-interactive environment")

    channel = _prompt_channel()
    term = channel.interactive_term

    if shell is None:
        shell = detect_shell(fallbacks=fallbacks)

    if shell is None:
        if os.name == "nt":
            raise UserIoError("Can't find a usable shell")
        else:
            raise UserIoError(
                "Can't find a usable shell. Ensure that `$SHELL`"
                "environment variable contain correct path to a shell executable"
            )

    tty_in, tty_out = _child_descriptors(term, "Can't run shell")

    _wait_for_foreground(channel)

    args = [shell]
    env = os.environ.copy()

    rcpath = None
    rcpath_is_dir = False
    if prompt_marker:
        env["__YUIO_PROMPT_MARKER"] = prompt_marker

        if shell == "bash" or shell.endswith(os.path.sep + "bash"):
            fd, rcpath = tempfile.mkstemp(text=True, suffix=".bash")

            rc = textwrap.dedent(
                """
                [ -f ~/.bashrc ] && source ~/.bashrc;
                PS1='\\e[33m$__YUIO_PROMPT_MARKER\\e[m'\" $PS1\"
                """
            )

            with open(fd, "w") as file:
                file.write(rc)

            args += ["--rcfile", rcpath, "-i"]
        elif shell == "zsh" or shell.endswith(os.path.sep + "zsh"):
            rcpath = tempfile.mkdtemp()
            rcpath_is_dir = True

            rc = textwrap.dedent(
                """
                ZDOTDIR=$ZDOTDIR_ORIG
                [ -f $ZDOTDIR/.zprofile ] && source $ZDOTDIR/.zprofile
                [ -f $ZDOTDIR/.zshrc ] && source $ZDOTDIR/.zshrc
                autoload -U colors && colors
                PS1='%F{yellow}$__YUIO_PROMPT_MARKER%f'" $PS1"
                """
            )

            with open(os.path.join(rcpath, ".zshrc"), "w") as file:
                file.write(rc)

            if "ZDOTDIR" in env:
                zdotdir = env["ZDOTDIR"]
            else:
                zdotdir = os.path.expanduser("~")

            env["ZDOTDIR"] = rcpath
            env["ZDOTDIR_ORIG"] = zdotdir

            args += ["-i"]
        elif shell == "fish" or shell.endswith(os.path.sep + "fish"):
            rc = textwrap.dedent(
                """
                functions -c fish_prompt _yuio_old_fish_prompt
                function fish_prompt
                    set -l old_status $status
                    printf "%s%s%s " (set_color yellow) $__YUIO_PROMPT_MARKER (set_color normal)
                    echo "exit $old_status" | .
                    _yuio_old_fish_prompt
                end
                """
            )

            args += ["--init-command", rc, "-i"]
        elif shell in ["powershell", "pwsh"] or shell.endswith(
            (os.path.sep + "powershell", os.path.sep + "pwsh")
        ):
            fd, rcpath = tempfile.mkstemp(text=True, suffix=".ps1")

            rc = textwrap.dedent(
                """
                function global:_yuio_old_pwsh_prompt { "" }
                Copy-Item -Path function:prompt -Destination function:_yuio_old_pwsh_prompt

                function global:prompt {
                    Write-Host -NoNewline -ForegroundColor Yellow "$env:__YUIO_PROMPT_MARKER "
                    _yuio_old_pwsh_prompt
                }
                """
            )

            with open(fd, "w") as file:
                file.write(rc)

            args += ["-NoExit", "-File", rcpath]

    try:
        with SuspendOutput():
            subprocess.run(
                args,
                check=False,
                env=env,
                stdin=tty_in,
                stdout=tty_out,
                stderr=tty_out,
            )
    except FileNotFoundError:
        raise UserIoError(
            "Can't use shell `%r`: no such file or directory",
            shell,
        )
    finally:
        if rcpath:
            try:
                if rcpath_is_dir:
                    shutil.rmtree(rcpath)
                else:
                    os.remove(rcpath)
            except OSError:
                pass


def detect_shell(fallbacks: list[str] | None = None) -> str | None:
    """
    Detect the user's preferred shell.

    This function checks the ``SHELL`` environment variable.
    If it's not set, it checks if any of the fallback shells are available.
    If none can be found, it returns :data:`None`.

    :param fallbacks:
        list of fallback shells to try. By default, we try "pwsh" and "powershell"
        on Windows, and "bash", "sh", "/bin/sh" on Linux/MacOS.
    :returns:
        returns an executable name.

    """

    if os.name != "nt" and (shell := os.environ.get("SHELL")):
        return shell

    if fallbacks is None:
        if os.name != "nt":
            fallbacks = ["bash", "sh", "/bin/sh"]
        else:
            fallbacks = ["pwsh", "powershell"]
    for fallback in fallbacks:
        if shutil.which(fallback):
            return fallback
    return None


def _with_marker(
    ctx: yuio.string.ReprContext,
    indent: yuio.string.AnyString,
    continuation_indent: yuio.string.AnyString,
) -> tuple[yuio.string.AnyString, yuio.string.AnyString]:
    # Called with the message's scope open.
    if not (marker := ctx.get(yuio.theme.MARKER)):
        return indent, continuation_indent
    first = yuio.string.ColorizedString(indent)
    first += ctx.get_color("marker")
    first += marker
    rest = yuio.string.ColorizedString(continuation_indent)
    rest += " " * yuio.string.line_width(marker)
    return first, rest


@_tx.open
class MessageChannelBase:
    """
    Common interface of all message channels. It formats a message and passes
    the result to :meth:`_print`, which a derived class implements to write it
    to the destination.

    Use this class to annotate code that accepts any channel,
    and :class:`MessageChannel` to make one.

    :param term:
        terminal that this channel's messages are written through.
    :param theme:
        theme to format with. The default is the theme configured
        via :func:`setup`.

    .. autoattribute:: term

    .. autoattribute:: theme

    .. automethod:: make_repr_context

    .. dropdown:: Protected members

        .. automethod:: _is_enabled

        .. automethod:: _print

        .. automethod:: _get_indent

        .. automethod:: _default_width

    """

    enabled: bool
    """
    Message channel can be disabled, in which case messages are not printed.

    """

    term: yuio.term.Term
    """
    Terminal that this channel's messages are written through.

    Assign to it to re-target the channel. Channels that print through another
    channel, such as :attr:`LogTask.channel`, ignore it.

    """

    _yuio_internal__theme: yuio.theme.Theme | None

    def __init__(self, term: yuio.term.Term, *, theme: yuio.theme.Theme | None = None):
        if not isinstance(term, yuio.term.Term):
            raise TypeError(
                f"expected a Term, got {type(term).__name__}; "
                f"use MessageChannel.from_stream to make a channel over a stream"
            )
        self.enabled = True
        self.term = term
        self._yuio_internal__theme = theme

    @property
    def theme(self) -> yuio.theme.Theme:
        """
        Theme this channel formats with. If the channel wasn't given one,
        this is the theme configured via :func:`setup`, not adapted for
        the channel's destination.

        """

        theme = self._yuio_internal__theme
        return theme if theme is not None else _state().theme

    def _is_enabled(self) -> bool:
        """
        A hook that checks if the message should be printed. By default, returns
        value of ``enabled``.

        """

        return self.enabled

    @_t.overload
    def info(self, msg: _t.LiteralString, /, *args: _t.Any, **kwargs: _t.Any): ...
    @_t.overload
    def info(self, err: yuio.string.ToColorable, /, **kwargs: _t.Any): ...
    def info(self, msg: yuio.string.ToColorable, /, *args, **kwargs):
        """info(msg: typing.LiteralString, /, *args, **kwargs)
        info(msg: ~string.templatelib.Template, /, **kwargs) ->
        info(msg: ~yuio.string.ToColorable, /, **kwargs) ->

        Print an :func:`info` message.

        """

        if not self._is_enabled():
            return

        msg_colorable = yuio.string._to_colorable(msg, args)
        kwargs.setdefault("tag", "info")
        kwargs.setdefault("wrap", True)
        kwargs.setdefault("add_newline", True)
        self.raw(msg_colorable, **kwargs)

    @_t.overload
    def warning(self, msg: _t.LiteralString, /, *args: _t.Any, **kwargs: _t.Any): ...
    @_t.overload
    def warning(self, err: yuio.string.ToColorable, /, **kwargs: _t.Any): ...
    def warning(self, msg: yuio.string.ToColorable, /, *args, **kwargs):
        """warning(msg: typing.LiteralString, /, *args, **kwargs)
        warning(msg: ~string.templatelib.Template, /, **kwargs) ->
        warning(msg: ~yuio.string.ToColorable, /, **kwargs) ->

        Print a :func:`warning` message.

        """

        if not self._is_enabled():
            return

        msg_colorable = yuio.string._to_colorable(msg, args)
        kwargs.setdefault("tag", "warning")
        kwargs.setdefault("wrap", True)
        kwargs.setdefault("add_newline", True)
        self.raw(msg_colorable, **kwargs)

    @_t.overload
    def success(self, msg: _t.LiteralString, /, *args: _t.Any, **kwargs: _t.Any): ...
    @_t.overload
    def success(self, err: yuio.string.ToColorable, /, **kwargs: _t.Any): ...
    def success(self, msg: yuio.string.ToColorable, /, *args, **kwargs):
        """success(msg: typing.LiteralString, /, *args, **kwargs)
        success(msg: ~string.templatelib.Template, /, **kwargs) ->
        success(msg: ~yuio.string.ToColorable, /, **kwargs) ->

        Print a :func:`success` message.

        """

        if not self._is_enabled():
            return

        msg_colorable = yuio.string._to_colorable(msg, args)
        kwargs.setdefault("tag", "success")
        kwargs.setdefault("wrap", True)
        kwargs.setdefault("add_newline", True)
        self.raw(msg_colorable, **kwargs)

    @_t.overload
    def error(self, msg: _t.LiteralString, /, *args: _t.Any, **kwargs: _t.Any): ...
    @_t.overload
    def error(self, err: yuio.string.ToColorable, /, **kwargs: _t.Any): ...
    def error(self, msg: yuio.string.ToColorable, /, *args, **kwargs):
        """error(msg: typing.LiteralString, /, *args, **kwargs)
        error(msg: ~string.templatelib.Template, /, **kwargs) ->
        error(msg: ~yuio.string.ToColorable, /, **kwargs) ->

        Print an :func:`error` message.

        """

        if not self._is_enabled():
            return

        msg_colorable = yuio.string._to_colorable(msg, args)
        kwargs.setdefault("tag", "error")
        kwargs.setdefault("wrap", True)
        kwargs.setdefault("add_newline", True)
        self.raw(msg_colorable, **kwargs)

    @_t.overload
    def error_with_tb(
        self,
        msg: _t.LiteralString,
        /,
        *args: _t.Any,
        exc_info: ExcInfo | bool | None = True,
        **kwargs: _t.Any,
    ): ...
    @_t.overload
    def error_with_tb(
        self,
        msg: yuio.string.ToColorable,
        /,
        *,
        exc_info: ExcInfo | bool | None = True,
        **kwargs: _t.Any,
    ): ...
    def error_with_tb(
        self,
        msg: yuio.string.ToColorable,
        /,
        *args,
        exc_info: ExcInfo | bool | None = True,
        **kwargs,
    ):
        """error_with_tb(msg: typing.LiteralString, /, *args, **kwargs)
        error_with_tb(msg: ~string.templatelib.Template, /, **kwargs) ->
        error_with_tb(msg: ~yuio.string.ToColorable, /, **kwargs) ->

        Print an :func:`error_with_tb` message.

        """

        if not self._is_enabled():
            return

        msg_colorable = yuio.string._to_colorable(msg, args)
        kwargs.setdefault("tag", "error")
        kwargs.setdefault("wrap", True)
        kwargs.setdefault("add_newline", True)
        kwargs["exc_info"] = exc_info
        self.raw(msg_colorable, **kwargs)

    @_t.overload
    def failure(self, msg: _t.LiteralString, /, *args: _t.Any, **kwargs: _t.Any): ...
    @_t.overload
    def failure(self, err: yuio.string.ToColorable, /, **kwargs: _t.Any): ...
    def failure(self, msg: yuio.string.ToColorable, /, *args, **kwargs):
        """failure(msg: typing.LiteralString, /, *args, **kwargs)
        failure(msg: ~string.templatelib.Template, /, **kwargs) ->
        failure(msg: ~yuio.string.ToColorable, /, **kwargs) ->

        Print a :func:`failure` message.

        """

        if not self._is_enabled():
            return

        msg_colorable = yuio.string._to_colorable(msg, args)
        kwargs.setdefault("tag", "failure")
        kwargs.setdefault("wrap", True)
        kwargs.setdefault("add_newline", True)
        self.raw(msg_colorable, **kwargs)

    @_t.overload
    def failure_with_tb(
        self,
        msg: _t.LiteralString,
        /,
        *args: _t.Any,
        exc_info: ExcInfo | bool | None = True,
        **kwargs: _t.Any,
    ): ...
    @_t.overload
    def failure_with_tb(
        self,
        msg: yuio.string.ToColorable,
        /,
        *,
        exc_info: ExcInfo | bool | None = True,
        **kwargs: _t.Any,
    ): ...
    def failure_with_tb(
        self,
        msg: yuio.string.ToColorable,
        /,
        *args,
        exc_info: ExcInfo | bool | None = True,
        **kwargs,
    ):
        """failure_with_tb(msg: typing.LiteralString, /, *args, **kwargs)
        failure_with_tb(msg: ~string.templatelib.Template, /, **kwargs) ->
        failure_with_tb(msg: ~yuio.string.ToColorable, /, **kwargs) ->

        Print a :func:`failure_with_tb` message.

        """

        if not self._is_enabled():
            return

        msg_colorable = yuio.string._to_colorable(msg, args)
        kwargs.setdefault("tag", "failure")
        kwargs.setdefault("wrap", True)
        kwargs.setdefault("add_newline", True)
        kwargs["exc_info"] = exc_info
        self.raw(msg_colorable, **kwargs)

    @_t.overload
    def heading(self, msg: _t.LiteralString, /, *args: _t.Any, **kwargs: _t.Any): ...
    @_t.overload
    def heading(self, msg: yuio.string.ToColorable, /, **kwargs: _t.Any): ...
    def heading(self, msg: yuio.string.ToColorable, /, *args, **kwargs):
        """heading(msg: typing.LiteralString, /, *args, **kwargs)
        heading(msg: ~string.templatelib.Template, /, **kwargs)
        heading(msg: ~yuio.string.ToColorable, /, **kwargs)

        Print a :func:`heading` message.

        """

        if not self._is_enabled():
            return

        msg_colorable = yuio.string._to_colorable(msg, args)
        level = kwargs.pop("level", 1)
        kwargs.setdefault("wrap", True)
        kwargs.setdefault("add_newline", True)
        if "tag" in kwargs:
            self.raw(msg_colorable, **kwargs)
        else:
            self._yuio_internal__raw_in_scope(
                msg_colorable, ("heading", {"level": level}), **kwargs
            )

    def md(self, msg: str, /, **kwargs: _t.Any):
        """
        Print an :func:`md` message.

        """

        if not self._is_enabled():
            return

        dedent = kwargs.pop("dedent", True)
        allow_headings = kwargs.pop("allow_headings", True)
        self.info(
            yuio.string.Md(msg, dedent=dedent, allow_headings=allow_headings),
            **kwargs,
        )

    def rst(self, msg: str, /, **kwargs: _t.Any):
        """
        Print an :func:`rst` message.

        """

        if not self._is_enabled():
            return

        dedent = kwargs.pop("dedent", True)
        allow_headings = kwargs.pop("allow_headings", True)
        self.info(
            yuio.string.Rst(msg, dedent=dedent, allow_headings=allow_headings),
            **kwargs,
        )

    def br(self, **kwargs: _t.Any):
        """br()

        Print a :func:`br` message.

        """

        if not self._is_enabled():
            return

        self.raw("\n", **kwargs)

    @_t.overload
    def hl(self, msg: _t.LiteralString, /, *args: _t.Any, **kwargs: _t.Any): ...
    @_t.overload
    def hl(self, msg: str, /, **kwargs: _t.Any): ...
    def hl(self, msg: str, /, *args, **kwargs):
        """hl(msg: typing.LiteralString, /, *args, syntax: str, dedent: bool = True, **kwargs)
        hl(msg: str, /, *, syntax: str, dedent: bool = True, **kwargs)

        Print an :func:`hl` message.

        """

        if not self._is_enabled():
            return

        syntax = kwargs.pop("syntax")
        dedent = kwargs.pop("dedent", True)
        self.info(yuio.string.Hl(msg, *args, syntax=syntax, dedent=dedent), **kwargs)

    @_t.overload
    def hr(self, msg: _t.LiteralString = "", /, *args: _t.Any, **kwargs: _t.Any): ...
    @_t.overload
    def hr(self, msg: yuio.string.ToColorable, /, **kwargs: _t.Any): ...
    def hr(self, msg: yuio.string.ToColorable = "", /, *args, **kwargs):
        """hr(msg: typing.LiteralString = "", /, *args, weight: int | str = 1, **kwargs)
        hr(msg: ~string.templatelib.Template, /, *, weight: int | str = 1, **kwargs) ->
        hr(msg: ~yuio.string.ToColorable, /, *, weight: int | str = 1, **kwargs) ->

        Print an :func:`hr` message.

        """

        if not self._is_enabled():
            return

        weight = kwargs.pop("weight", 1)
        self.info(
            yuio.string.Hr(yuio.string._to_colorable(msg, args), weight=weight),
            **kwargs,
        )

    def raw(
        self,
        msg: yuio.string.Colorable,
        /,
        *,
        tag: str | None = None,
        exc_info: ExcInfo | bool | None = None,
        add_newline: bool = False,
        wrap: bool = False,
    ):
        """
        Print a :func:`raw` message.

        """

        self._yuio_internal__raw_in_scope(
            msg,
            ("msg", {"tag": tag}) if tag else None,
            exc_info=exc_info,
            add_newline=add_newline,
            wrap=wrap,
        )

    # TODO: this being separate from `raw` is a code smell. Headings and answers
    # to questions are printed from here, so an overridden `raw` doesn't get them.
    def _yuio_internal__raw_in_scope(
        self,
        msg: yuio.string.Colorable,
        scope: tuple[str, dict[str, str | int]] | None,
        /,
        *,
        exc_info: ExcInfo | bool | None = None,
        add_newline: bool = False,
        wrap: bool = False,
    ) -> None:
        if not self._is_enabled():
            return

        ctx = self.make_repr_context()

        indent, continuation_indent = self._get_indent(ctx)

        if scope is not None:
            with ctx.scope(scope):
                indent, continuation_indent = _with_marker(
                    ctx, indent, continuation_indent
                )
            # Only the body renders inside the scope, so line ends and
            # the indent keep their own colors.
            msg = yuio.string.InScope(msg, scope)

        if wrap:
            msg = yuio.string.Wrap(
                msg,
                indent=indent,
                continuation_indent=continuation_indent,
            )
        elif indent or continuation_indent:
            msg = yuio.string.Indent(
                msg,
                indent=indent,
                continuation_indent=continuation_indent,
            )

        msg = ctx.str(msg)

        # `ctx.str` lays the color of the channel's own scopes, such as a task's
        # pane, under what it returns; the newline and the traceback take it here.
        color = ctx.get(yuio.theme.COLOR)

        if add_newline:
            msg.append_color(color)
            msg.append_str("\n")

        if exc_info is True:
            exc_info = sys.exc_info()
        elif exc_info is False or exc_info is None:
            exc_info = None
        elif isinstance(exc_info, BaseException):
            exc_info = (type(exc_info), exc_info, exc_info.__traceback__)
        elif not isinstance(exc_info, tuple) or len(exc_info) != 3:
            raise ValueError(f"invalid exc_info {exc_info!r}")
        if exc_info is not None and exc_info != (None, None, None):
            tb = "".join(traceback.format_exception(*exc_info))
            highlighter, syntax_name = yuio.hl.get_highlighter("python-traceback")
            highlighted = highlighter.highlight(tb, ctx, syntax=syntax_name).indent()
            msg += highlighted.with_base_color(color)

        self._print(msg, ctx)

    def _print(
        self,
        msg: yuio.string.ColorizedString,
        ctx: yuio.string.ReprContext,
    ) -> None:
        """
        Emit the fully rendered :class:`~yuio.string.ColorizedString` produced
        by :meth:`raw`. Implement to write it to this channel's destination.

        .. warning::

            Override hook -- do not call directly.

        """

        raise NotImplementedError()

    def _get_indent(
        self,
        ctx: yuio.string.ReprContext,
        /,
    ) -> tuple[yuio.string.AnyString, yuio.string.AnyString]:
        """
        Compute the ``(indent, continuation_indent)`` this channel puts before
        the first line of a message's text and before each following line
        of it; a traceback printed after the text gets neither. By default,
        returns ``("", "")``. Override to add a channel-specific prefix,
        such as a pane decoration.

        The prefix is read in `ctx` before the message's scope opens;
        :meth:`raw` adds the message's :data:`~yuio.theme.MARKER` after it.

        .. warning::

            Override hook -- do not call directly.

        """

        return "", ""

    def make_repr_context(self) -> yuio.string.ReprContext:
        """
        Make a :class:`~yuio.string.ReprContext` for formatting messages sent
        to this channel. Override it to change how the channel formats,
        for example to narrow the width.

        By default, the context's width comes
        from :meth:`~MessageChannelBase._default_width`.

        """

        return yuio.string.ReprContext(
            term=self.term,
            theme=self.theme,
            width=self._default_width(),
        )

    def _default_width(self) -> int | None:
        """
        Compute the width of messages for a channel that wasn't given one.
        By default, returns the width of the terminal, or :data:`None` for
        unlimited width if the destination is not a terminal.

        .. warning::

            Override hook -- do not call directly.

        """

        term = self.term
        if term.ostream_is_tty:
            return yuio.term.get_tty_size(term.ostream, fallback=(80, 24)).columns
        return None


@_tx.open
class MessageChannel(MessageChannelBase):
    """
    Message channels are similar to logging adapters: they have a destination
    and formatting settings that apply to every message sent through them.

    Make a channel to send messages somewhere other than stderr. One example is
    described in :ref:`cookbook-print-to-file`.

    A channel writes to its destination one whole message at a time, so
    messages sent through it from several threads don't interleave. Each channel
    has its own lock, so two channels over one file can still interleave with
    each other.

    A channel you make yourself is not paused by :class:`SuspendOutput`
    and doesn't hide progress bars before writing, unless it writes
    to :data:`sys.stdout` or :data:`sys.stderr` while they're wrapped
    (see :func:`wrap_streams`).

    :param term:
        terminal to write to. Use :meth:`from_stream` to make a channel
        over a stream.
    :param theme:
        theme to format with. The default is the theme configured
        via :func:`setup`.
    :param multiline:
        sets initial value for
        :attr:`ReprContext.multiline <yuio.string.ReprContext.multiline>`.
    :param highlighted:
        sets initial value for
        :attr:`ReprContext.highlighted <yuio.string.ReprContext.highlighted>`.
    :param max_depth:
        sets initial value for
        :attr:`ReprContext.max_depth <yuio.string.ReprContext.max_depth>`.
    :param width:
        sets initial value for
        :attr:`ReprContext.width <yuio.string.ReprContext.width>`.
        If not given, uses the terminal's width, or doesn't wrap if the
        destination is not a terminal. :data:`None` disables wrapping.

    .. dropdown:: Protected members

        .. autoattribute:: _repr_ctx_kwargs

        .. autoattribute:: _write_lock

    """

    _repr_ctx_kwargs: dict[str, _t.Any]
    """
    Formatting settings applied to every message, as keyword arguments for
    building a :class:`~yuio.string.ReprContext`.

    """

    _write_lock: threading.RLock
    """
    Held while a message is written, so that concurrent messages don't
    interleave.

    """

    def __init__(
        self,
        term: yuio.term.Term,
        *,
        theme: yuio.theme.Theme | None = None,
        multiline: bool | None = None,
        highlighted: bool | None = None,
        max_depth: int | None = None,
        width: int | None | yuio.Missing = yuio.MISSING,
    ):
        super().__init__(term, theme=theme)

        self._repr_ctx_kwargs = {
            "multiline": multiline,
            "highlighted": highlighted,
            "max_depth": max_depth,
            "width": width,
        }
        # Reentrant: a destination's write may call back into this channel.
        self._write_lock = threading.RLock()

    @classmethod
    def from_stream(
        cls,
        ostream: _t.TextIO,
        /,
        *,
        color_support: (
            yuio.term.ColorSupport | bool | None
        ) = yuio.term.ColorSupport.NONE,
        **kwargs: _t.Any,
    ) -> _t.Self:
        """
        Make a channel over an output stream.

        :param ostream:
            stream to write to.
        :param color_support:
            same as in :func:`yuio.term.get_term_from_stream`.
            Pass :func:`get_color_setting` to use the program's setting.
        :param kwargs:
            passed to the constructor.

        """

        return cls(
            yuio.term.get_term_from_stream(ostream, color_support=color_support),
            **kwargs,
        )

    @_t.override
    def make_repr_context(self) -> yuio.string.ReprContext:
        """
        Make a :class:`~yuio.string.ReprContext` for this channel's destination,
        using settings from :attr:`~MessageChannel._repr_ctx_kwargs`. If the
        channel wasn't given a width, it comes
        from :meth:`~MessageChannelBase._default_width`.

        """

        kwargs = dict(self._repr_ctx_kwargs)
        if kwargs["width"] is yuio.MISSING:
            kwargs["width"] = self._default_width()
        return yuio.string.ReprContext(term=self.term, theme=self.theme, **kwargs)

    @_t.override
    def _print(
        self,
        msg: yuio.string.ColorizedString,
        ctx: yuio.string.ReprContext,
    ) -> None:
        term = self.term
        stream = term.ostream
        with self._write_lock:
            stream.writelines(msg.as_code(term.color_support))
            stream.flush()


class _StdChannel(MessageChannel):
    # A channel the io state owns. Its theme is the state's, adapted for
    # stderr or for stdout on first read.

    def __init__(
        self,
        term: yuio.term.InteractiveTerm,
        *,
        for_stdout: bool = False,
        on_display: bool,
        bypass_suspension: bool = False,
    ):
        super().__init__(term)
        self._for_stdout = for_stdout
        self._on_display = on_display
        self._bypass_suspension = bypass_suspension

    @property
    def interactive_term(self) -> yuio.term.InteractiveTerm:
        # `term`, as the type this channel is built and re-targeted with.
        return _t.cast(yuio.term.InteractiveTerm, self.term)

    @property
    @_t.override
    def theme(self) -> yuio.theme.Theme:
        state = _state()
        return state.stdout_theme if self._for_stdout else state.stderr_theme

    @_t.override
    def _print(
        self,
        msg: yuio.string.ColorizedString,
        ctx: yuio.string.ReprContext,
    ) -> None:
        if not self._on_display:
            super()._print(msg, ctx)
            return
        # The display sequences the write against the tasks and holds it
        # while output is suspended.
        term = ctx.term
        _display().print(
            msg.as_code(term.color_support),
            term.ostream,
            bypass_suspension=self._bypass_suspension,
        )


def _is_task_terminal(term: yuio.term.Term) -> bool:
    # Tasks are never drawn in CI.
    return term.ostream_is_tty and not yuio.term.detect_ci()


def _make_std_channels(
    term: yuio.term.InteractiveTerm, task_ostream: _t.TextIO, *, for_stdout: bool
) -> tuple[_StdChannel, _StdChannel]:
    # A channel and the one that prints past a pause. Only writes to the task
    # terminal go through the display; the rest are never paused.
    if _is_task_terminal(term) and yuio.term.same_device(term.ostream, task_ostream):
        return (
            _StdChannel(term, for_stdout=for_stdout, on_display=True),
            _StdChannel(
                term, for_stdout=for_stdout, on_display=True, bypass_suspension=True
            ),
        )
    channel = _StdChannel(term, for_stdout=for_stdout, on_display=False)
    return channel, channel


if TYPE_CHECKING:
    # A module-level `__getattr__` would make type checkers accept any
    # attribute name.
    stderr: _t.Final[MessageChannelBase] = ...  # type: ignore
    stdout: _t.Final[MessageChannelBase] = ...  # type: ignore
else:

    def __getattr__(name: str) -> MessageChannelBase:
        if name == "stderr":
            return _state().stderr_channel
        if name == "stdout":
            return _state().stdout_channel
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")

    def __dir__() -> list[str]:
        return [*globals(), "stderr", "stdout"]


@_t.final
class SuspendOutput:
    """
    A context manager for pausing output.

    This is handy for when you need to take control over the output stream.
    For example, the :func:`ask` function uses this class internally.

    Only output to the terminal is paused: messages sent through
    :data:`stderr` and :data:`stdout`, and anything printed to
    :data:`sys.stdout` or :data:`sys.stderr` while they're wrapped
    (see :func:`wrap_streams`). Output to files and pipes is not paused.

    To print past the pause, use :attr:`stderr` and :attr:`stdout`:

    .. code-block:: python

        with SuspendOutput() as o:
            print("Suspended")  # [1]_
            o.stderr.info("Not suspended")  # [2]_

    .. code-annotations::

        1. This message is suspended if :data:`sys.stdout` is wrapped; it
           will be printed when output is resumed. If that stream is not
           wrapped, it is printed immediately.
        2. This message bypasses suspension; it will be printed immediately.

    Paused output is printed when the pause ends.

    """

    def __init__(self):
        self._resumed = False
        _display().suspend()

    @property
    def stderr(self) -> MessageChannelBase:
        """
        The :data:`stderr` channel, printing past the pause.

        """

        return _state().stderr_bypass_channel

    @property
    def stdout(self) -> MessageChannelBase:
        """
        The :data:`stdout` channel, printing past the pause.

        """

        return _state().stdout_bypass_channel

    def resume(self):
        """
        Manually resume the logging process.

        """

        with _IO_LOCK:
            if not self._resumed:
                self._resumed = True
                _display().resume()

    def __enter__(self) -> SuspendOutput:
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: types.TracebackType | None,
    ):
        self.resume()


class _IterTask(_t.Generic[T]):
    def __init__(
        self,
        collection: _t.Iterable[T],
        task: Task,
        unit: str,
        ndigits: int,
        total: int | None,
    ):
        self._iter = iter(collection)
        self._task = task
        self._unit = unit
        self._ndigits = ndigits

        self._i = 0
        if total is None:
            if not isinstance(collection, _t.Sized):
                raise TypeError(
                    "passing iterator to yuio.Task.iter requires explicit length"
                )
            self._len = len(collection)
        else:
            self._len = total

    def __next__(self) -> T:
        self._task.progress(self._i, self._len, unit=self._unit, ndigits=self._ndigits)
        if self._i < self._len:
            self._i += 1
        return self._iter.__next__()

    def __iter__(self) -> _IterTask[T]:
        return self


def _to_seconds(value: float | datetime.timedelta) -> float:
    if isinstance(value, datetime.timedelta):
        return value.total_seconds()
    return float(value)


def _iter_time(
    task: Task,
    duration: float | datetime.timedelta,
    interval: float | datetime.timedelta,
    unit: str,
    ndigits: int,
) -> _t.Iterator[datetime.timedelta]:
    duration_s = _to_seconds(duration)
    interval_s = _to_seconds(interval)
    if interval_s <= 0:
        raise ValueError("interval must be positive")
    if duration_s <= 0:
        return

    start = time.monotonic()
    tick = 0
    while True:
        elapsed_now = time.monotonic() - start
        tick = max(tick + 1, math.ceil(elapsed_now / interval_s))

        target_elapsed = min(tick * interval_s, duration_s)
        target_wall = start + target_elapsed
        remaining = target_wall - time.monotonic()
        if remaining > 0:
            time.sleep(remaining)

        task.progress(target_elapsed, duration_s, unit=unit, ndigits=ndigits)
        yield datetime.timedelta(seconds=target_elapsed)

        if target_elapsed >= duration_s:
            return


async def _async_iter_time(
    task: Task,
    duration: float | datetime.timedelta,
    interval: float | datetime.timedelta,
    unit: str,
    ndigits: int,
) -> _t.AsyncIterator[datetime.timedelta]:
    duration_s = _to_seconds(duration)
    interval_s = _to_seconds(interval)
    if interval_s <= 0:
        raise ValueError("interval must be positive")
    if duration_s <= 0:
        return

    start = time.monotonic()
    tick = 0
    while True:
        elapsed_now = time.monotonic() - start
        tick = max(tick + 1, math.ceil(elapsed_now / interval_s))

        target_elapsed = min(tick * interval_s, duration_s)
        target_wall = start + target_elapsed
        remaining = target_wall - time.monotonic()
        if remaining > 0:
            await asyncio.sleep(remaining)

        task.progress(target_elapsed, duration_s, unit=unit, ndigits=ndigits)
        yield datetime.timedelta(seconds=target_elapsed)

        if target_elapsed >= duration_s:
            return


_CURRENT_TASK: contextvars.ContextVar[TaskBase | None] = contextvars.ContextVar(
    "yuio.io._CURRENT_TASK", default=None
)


def current_task() -> TaskBase | None:
    """
    Return the innermost :class:`Task` (or other :class:`TaskBase` instance)
    that is currently active as a context manager in the current thread or
    asyncio task, or :data:`None` if no task is active.

    A task becomes "current" while inside its ``with`` block:

    .. code-block:: python

        with yuio.io.Task("Outer") as outer:
            assert yuio.io.current_task() is outer
            with yuio.io.Task("Inner") as inner:
                assert yuio.io.current_task() is inner
            assert yuio.io.current_task() is outer
        assert yuio.io.current_task() is None

    This is backed by a :class:`contextvars.ContextVar`, so it cooperates with
    :mod:`asyncio` automatically: each :func:`asyncio.create_task` (and therefore
    :func:`asyncio.gather`) gets its own copy of the context. For thread pools
    use :func:`copy_current_context` to propagate the active task across the
    submission boundary.

    """

    return _CURRENT_TASK.get()


def copy_current_context(fn: _t.Callable[..., T]) -> _t.Callable[..., T]:
    """
    Wrap `fn` so that it runs with a copy of the *current* :mod:`contextvars`
    context, captured at the moment :func:`copy_current_context` is called.

    This is the Flask-style helper for propagating the active task (and any
    other context variables) across a thread-pool submission boundary, since
    :mod:`concurrent.futures` does not copy contextvars on its own:

    .. code-block:: python

        from concurrent.futures import ThreadPoolExecutor

        with yuio.io.Task("Outer") as outer, ThreadPoolExecutor() as pool:

            def worker():
                # Without the wrapper, this would be None.
                assert yuio.io.current_task() is outer

            pool.submit(yuio.io.copy_current_context(worker))

    .. note::

        The context is captured **at the time** :func:`copy_current_context`
        is called, not when the wrapped function is invoked. Always call it
        on the submitting side, immediately before handing the callable off
        to the worker.

    :param fn:
        a callable to wrap.
    :returns:
        a wrapper that, when called, runs `fn` inside the captured context.

    """

    ctx = contextvars.copy_context()

    @functools.wraps(fn)
    def wrapper(*args, **kwargs):
        return ctx.run(fn, *args, **kwargs)

    return wrapper


@_tx.open
class TaskBase:
    """
    Base class for tasks and other objects that you might show to the user.

    Example of a custom task can be found in :ref:`cookbook <cookbook-custom-tasks>`.

    .. dropdown:: Protected members

        .. autoproperty:: _lock

        .. automethod:: _get_widget

        .. automethod:: _get_priority

        .. automethod:: _request_update

        .. automethod:: _widgets_are_displayed

        .. automethod:: _get_parent

        .. automethod:: _is_toplevel

        .. automethod:: _get_children

    """

    def __init__(self):
        self._yuio_internal__parent: TaskBase | None = None
        self._yuio_internal__children: list[TaskBase] = []

    def attach(self, parent: TaskBase | None):
        """
        Attach this task and all of its children to the task tree.

        :param parent:
            parent task in the tree. Pass :data:`None` to attach to root.

        """

        with self._lock:
            if parent is None:
                parent = _display().tasks_root
            if self._yuio_internal__parent is not None:
                self._yuio_internal__parent._yuio_internal__children.remove(self)
            self._yuio_internal__parent = parent
            parent._yuio_internal__children.append(self)
            self._request_update()

    def detach(self):
        """
        Remove this task and all of its children from the task tree.

        """

        with self._lock:
            if self._yuio_internal__parent is not None:
                self._yuio_internal__parent._yuio_internal__children.remove(self)
                self._yuio_internal__parent = None
                self._request_update()

    @property
    def _lock(self) -> threading.RLock:
        """
        Global IO lock.

        All protected methods, as well as state mutations, should happen
        under this lock.

        """

        return _IO_LOCK

    @abc.abstractmethod
    def _get_widget(self) -> yuio.widget.Widget[_t.Never]:
        """
        This method should return widget that renders the task.

        .. warning::

            This method should be called under :attr:`~TaskBase._lock`.

        """

        raise NotImplementedError()

    @abc.abstractmethod
    def _get_priority(self) -> int:
        """
        This method should return priority that will be used to hide non-important
        tasks when there is not enough space to show all of them.

        Default priority is ``1``, priority for finished tasks is ``0``.

        .. warning::

            This method should be called under :attr:`~TaskBase._lock`.

        """

        raise NotImplementedError()

    def _request_update(self, *, immediate_render: bool = False):
        """
        Indicate that task's state has changed, and update is necessary.

        .. warning::

            This method should be called under :attr:`~TaskBase._lock`.

        :param immediate_render:
            by default, tasks are updated lazily from a background thread; set this
            parameter to :data:`True` to redraw them immediately from this thread.

        """

        _display()._update_tasks(immediate_render or not streams_wrapped())

    def _widgets_are_displayed(self) -> bool:
        """
        Return :data:`True` if we're in an interactive foreground process which
        renders tasks.

        If this function returns :data:`False`, you should print log messages about
        task status instead of relying on task's widget being presented to the user.

        .. warning::

            This method should be called under :attr:`~TaskBase._lock`.

        """

        return _display()._should_draw_interactive_tasks()

    def _get_parent(self) -> TaskBase | None:
        """
        Get parent task.

        .. warning::

            This method should be called under :attr:`~TaskBase._lock`.

        """

        return self._yuio_internal__parent

    def _is_toplevel(self) -> bool:
        """
        Check if this task is attached to the first level of the tree.

        .. warning::

            This method should be called under :attr:`~TaskBase._lock`.

        """

        return self._get_parent() is _display().tasks_root

    def _get_children(self) -> _t.Sequence[TaskBase]:
        """
        Get child tasks.

        .. warning::

            This method should be called under :attr:`~TaskBase._lock`.

        """

        return self._yuio_internal__children


class _TasksRoot(TaskBase):
    _widget = yuio.widget.Empty()

    @_t.override
    def _get_widget(self) -> yuio.widget.Widget[_t.Never]:
        return self._widget

    @_t.override
    def _get_priority(self) -> int:
        return 0


@_tx.open
class Task(TaskBase):
    """Task(msg: typing.LiteralString, /, *args, comment: str | None = None, parent: Task | None = None)
    Task(msg: str, /, *, comment: str | None = None, parent: Task | None = None)

    A class for indicating progress of some task.

    :param msg:
        task heading.
    :param args:
        arguments for ``%``\\ -formatting the task heading.
    :param comment:
        comment for the task. Can be specified after creation
        via the :meth:`~Task.comment` method.
    :param persistent:
        whether to keep showing this task after it finishes.
        Default is :data:`False`.

        To manually hide the task, call :meth:`~TaskBase.detach`.
    :param initial_status:
        initial status of the task.
    :param parent:
        parent task. If omitted, the new task auto-attaches to whatever
        :func:`current_task` returns at construction time (a root task
        if no task is currently active). Pass ``parent=None`` explicitly
        to force a root task, or pass another :class:`Task` to attach
        as its child.

    You can have multiple tasks at the same time,
    create subtasks, set task's progress or add a comment about
    what's currently being done within a task.

    .. vhs:: /_tapes/tasks_multithreaded.tape
       :alt: Demonstration of the `Task` class.
       :width: 480
       :height: 240

    This class can be used as a context manager:

    .. code-block:: python

        with yuio.io.Task("Processing input") as t:
            ...
            t.progress(0.3)
            ...

    .. dropdown:: Protected members

        .. autoattribute:: _widget_class

    """

    Status = yuio.widget.Task.Status

    _widget_class: _ClassVar[type[yuio.widget.Task]] = yuio.widget.Task
    """
    Class of the widget that will be used to draw this task, can be overridden
    in subclasses.

    """

    @_t.overload
    def __init__(
        self,
        msg: _t.LiteralString,
        /,
        *args: _t.Any,
        comment: str | None = None,
        persistent: bool = False,
        initial_status: Task.Status = yuio.widget.Task.Status.RUNNING,
        parent: TaskBase | None | yuio.Missing = yuio.MISSING,
    ): ...
    @_t.overload
    def __init__(
        self,
        msg: str,
        /,
        *,
        comment: str | None = None,
        persistent: bool = False,
        initial_status: Task.Status = yuio.widget.Task.Status.RUNNING,
        parent: TaskBase | None | yuio.Missing = yuio.MISSING,
    ): ...
    def __init__(
        self,
        msg: str,
        /,
        *args,
        comment: str | None = None,
        persistent: bool = False,
        initial_status: Task.Status = yuio.widget.Task.Status.RUNNING,
        parent: TaskBase | None | yuio.Missing = yuio.MISSING,
    ):
        super().__init__()

        if parent is yuio.MISSING:
            parent = _CURRENT_TASK.get()

        self._yuio_internal__widget = self._make_widget(msg, *args, comment=comment)
        self._yuio_internal__persistent = persistent
        self._yuio_internal__current_task_tokens: list[
            contextvars.Token[TaskBase | None]
        ] = []
        with self._lock:
            self.set_status(initial_status)
            self.attach(parent)

    def _make_widget(
        self,
        msg: str,
        /,
        *args: _t.Any,
        comment: str | None,
    ) -> yuio.widget.Task:
        """
        Construct this task's widget. Override to forward additional
        constructor arguments to a custom widget class.

        .. warning::

            Override hook -- do not call directly.

        """

        return self._widget_class(msg, *args, comment=comment)

    @_t.overload
    def progress(self, progress: float | None, /, *, ndigits: int = 2): ...

    @_t.overload
    def progress(
        self,
        done: float,
        total: float,
        /,
        *,
        unit: str = "",
        ndigits: int = 0,
    ): ...

    def progress(
        self,
        *args: float | None,
        unit: str = "",
        ndigits: int | None = None,
    ):
        """progress(progress: float | None, /, *, ndigits: int = 2)
        progress(done: float | int, total: float | int, /, *, unit: str = "", ndigits: int = 0) ->

        Indicate progress of this task.

        If given one argument, it is treated as percentage between ``0`` and ``1``.

        If given two arguments, they are treated as amount of finished work,
        and a total amount of work. In this case, optional argument `unit`
        can be used to indicate units for the progress.

        If given a single :data:`None`, reset task progress.

        .. note::

            Tasks are updated asynchronously once every ~100ms, so calling this method
            is relatively cheap. It still requires acquiring a global lock, though:
            contention could be an issue in multi-threaded applications.

        :param progress:
            a percentage between ``0`` and ``1``, or :data:`None`
            to reset task progress.
        :param done:
            amount of finished work, should be less than or equal to `total`.
        :param total:
            total amount of work.
        :param unit:
            unit for measuring progress. Only displayed when progress is given
            as `done` and `total`.
        :param ndigits:
            number of digits to display after a decimal point.
        :example:
            .. code-block:: python

                with yuio.io.Task("Loading cargo") as task:
                    task.progress(110, 150, unit="Kg")

            This will print the following:

            .. code-block:: text

                ■■■■■■■■■■■□□□□ Loading cargo - 110/150Kg

        """

        with self._lock:
            self._yuio_internal__widget.progress(*args, unit=unit, ndigits=ndigits)  # type: ignore
            self._request_update()

    def progress_size(
        self,
        done: float,
        total: float,
        /,
        *,
        ndigits: int = 2,
    ):
        """
        Indicate progress of this task using human-readable 1024-based size units.

        :param done:
            amount of processed data.
        :param total:
            total amount of data.
        :param ndigits:
            number of digits to display after a decimal point.
        :example:
            .. code-block:: python

                with yuio.io.Task("Downloading a file") as task:
                    task.progress_size(31.05 * 2**20, 150 * 2**20)

            This will print:

            .. code-block:: text

                ■■■□□□□□□□□□□□□ Downloading a file - 31.05/150.00M

        """

        with self._lock:
            self._yuio_internal__widget.progress_size(done, total, ndigits=ndigits)
            self._request_update()

    def progress_scale(
        self,
        done: float,
        total: float,
        /,
        *,
        unit: str = "",
        ndigits: int = 2,
    ):
        """
        Indicate progress of this task while scaling numbers in accordance
        with SI system.

        :param done:
            amount of finished work, should be less than or equal to `total`.
        :param total:
            total amount of work.
        :param unit:
            unit for measuring progress.
        :param ndigits:
            number of digits to display after a decimal point.
        :example:
            .. code-block:: python

                with yuio.io.Task("Charging a capacitor") as task:
                    task.progress_scale(889.25e-3, 1, unit="V")

            This will print:

            .. code-block:: text

                ■■■■■■■■■■■■■□□ Charging a capacitor - 889.25mV/1.00V

        """

        with self._lock:
            self._yuio_internal__widget.progress_scale(
                done, total, unit=unit, ndigits=ndigits
            )
            self._request_update()

    @_t.overload
    def iter(
        self,
        collection: _t.Iterable[T],
        /,
        *,
        total: int,
        unit: str = "",
        ndigits: int = 0,
    ) -> _t.Iterable[T]: ...

    @_t.overload
    def iter(
        self,
        collection: _t.Collection[T],
        /,
        *,
        total: int | None = None,
        unit: str = "",
        ndigits: int = 0,
    ) -> _t.Iterable[T]: ...

    def iter(
        self,
        collection: _t.Iterable[T],
        /,
        *,
        total: int | None = None,
        unit: str = "",
        ndigits: int = 0,
    ) -> _t.Iterable[T]:
        """
        Helper for updating progress automatically
        while iterating over a collection.

        :param collection:
            an iterable collection or an iterator.
        :param total:
            explicitly passed length of the `collection`.
            Required if `collection` is an iterator that doesn't implement :func:`__len__`.
        :param unit:
            unit for measuring progress.
        :param ndigits:
            number of digits to display after a decimal point.
        :example:
            .. invisible-code-block: python

                urls = []

            .. code-block:: python

                with yuio.io.Task("Fetching data") as t:
                    for url in t.iter(urls):
                        ...

            This will output the following:

            .. code-block:: text

                ■■■■■□□□□□□□□□□ Fetching data - 1/3

        .. tip::

            Use ``task.iter(as_completed(futures), total=len(futures))``
            to keep track of concurrent tasks.

        """

        return _IterTask(collection, self, unit, ndigits, total)

    def iter_time(
        self,
        duration: float | datetime.timedelta,
        /,
        *,
        interval: float | datetime.timedelta = 0.1,
        unit: str = "s",
        ndigits: int = 0,
    ) -> _t.Iterable[datetime.timedelta]:
        """
        Iterate while updating the task's progress on a fixed time interval.

        On each iteration, sleeps until the next ``interval``-aligned tick
        relative to the start of the loop, reports progress as the elapsed
        time toward `duration`, and yields the elapsed
        :class:`~datetime.timedelta`. The loop exits once `duration` has
        elapsed; the final yielded value is exactly `duration` (the last
        tick is clamped to the requested duration).

        :param duration:
            total time to iterate for, either as seconds (:class:`float`)
            or as a :class:`~datetime.timedelta`.
        :param interval:
            time between ticks, either as seconds (:class:`float`) or
            as a :class:`~datetime.timedelta`. Must be positive.
        :param unit:
            unit of measurement for progress display. Default is ``"s"``.
        :param ndigits:
            number of digits to display after the decimal point in the
            progress readout. Default is ``0``.
        :returns:
            an iterable of elapsed :class:`~datetime.timedelta` values.
        :raises ValueError:
            if `interval` is not positive.
        :example:
            .. skip: next

            .. code-block:: python

                with yuio.io.Task("Waiting for service") as task:
                    for _ in task.iter_time(30, interval=0.5):
                        if service_is_ready():
                            break

        Ticks are aligned to wall-clock time relative to the loop's start:
        if the body of one iteration runs longer than `interval`, the next
        tick fires at the next wall-clock-aligned moment rather than
        immediately, and intermediate ticks are skipped (no rapid catch-up
        yields). This keeps progress meaningful even when the loop body
        is slow or jitters.

        """

        return _iter_time(self, duration, interval, unit, ndigits)

    def async_iter_time(
        self,
        duration: float | datetime.timedelta,
        /,
        *,
        interval: float | datetime.timedelta = 0.1,
        unit: str = "s",
        ndigits: int = 0,
    ) -> _t.AsyncIterable[datetime.timedelta]:
        """
        Asynchronous version of :meth:`~Task.iter_time`.

        Like :meth:`~Task.iter_time`, but uses :func:`asyncio.sleep` so the
        event loop can run other tasks between ticks. Iterate with
        ``async for``:

        .. skip: next

        .. code-block:: python

            async def main():
                with yuio.io.Task("Polling") as task:
                    async for _ in task.async_iter_time(30, interval=0.5):
                        if await poll():
                            break

        :param duration:
            total time to iterate for.
        :param interval:
            time between ticks. Must be positive.
        :param unit:
            unit of measurement for progress display.
        :param ndigits:
            number of digits to display after the decimal point in the
            progress readout. Default is ``0``.
        :returns:
            an async iterable of elapsed :class:`~datetime.timedelta` values.
        :raises ValueError:
            if `interval` is not positive.

        """

        return _async_iter_time(self, duration, interval, unit, ndigits)

    def comment(self, comment: str | None, /, *args: _t.Any):
        """
        Set a comment for a task.

        Comment is displayed after the progress.

        :param comment:
            comment to display beside task progress.
        :param args:
            arguments for ``%``\\ -formatting comment.
        :example:
            .. invisible-code-block: python

                urls = []

            .. code-block:: python

                with yuio.io.Task("Fetching data") as t:
                    for url in urls:
                        t.comment("%s", url)
                        ...

            This will output the following:

            .. code-block:: text

                ⣿ Fetching data - https://google.com

        """

        with self._lock:
            self._yuio_internal__widget.comment(comment, *args)
            self._request_update()

    def set_status(self, status: Task.Status):
        """
        Set task status.

        :param status:
            New status.

        """

        with self._lock:
            if self._yuio_internal__widget.status == status:
                return

            self._yuio_internal__widget.status = status
            if (
                status in [Task.Status.DONE, Task.Status.ERROR]
                and not self._yuio_internal__persistent
            ):
                self.detach()
            if self._widgets_are_displayed():
                self._request_update()
            else:
                raw(self._yuio_internal__widget, add_newline=True)

    def running(self):
        """
        Indicate that this task is running.

        """

        self.set_status(Task.Status.RUNNING)

    def pending(self):
        """
        Indicate that this task is pending.

        """

        self.set_status(Task.Status.PENDING)

    def done(self):
        """
        Indicate that this task has finished successfully.

        """

        self.set_status(Task.Status.DONE)

    def error(self):
        """
        Indicate that this task has finished with an error.

        """

        self.set_status(Task.Status.ERROR)

    @_t.overload
    def subtask(
        self,
        msg: _t.LiteralString,
        /,
        *args: _t.Any,
        comment: str | None = None,
        persistent: bool = False,
        initial_status: Task.Status = yuio.widget.Task.Status.RUNNING,
    ) -> Task: ...
    @_t.overload
    def subtask(
        self,
        msg: str,
        /,
        *,
        comment: str | None = None,
        persistent: bool = False,
        initial_status: Task.Status = yuio.widget.Task.Status.RUNNING,
    ) -> Task: ...
    def subtask(
        self,
        msg: str,
        /,
        *args,
        comment: str | None = None,
        persistent: bool = False,
        initial_status: Task.Status = yuio.widget.Task.Status.RUNNING,
    ) -> Task:
        """
        Create a subtask within this task.

        :param msg:
            subtask heading.
        :param args:
            arguments for ``%``\\ -formatting the subtask heading.
        :param comment:
            comment for the task. Can be specified after creation
            via the :meth:`~Task.comment` method.
        :param persistent:
            whether to keep showing this subtask after it finishes. Default
            is :data:`False`.
        :param initial_status:
            initial status of the task.
        :returns:
            a new :class:`Task` that will be displayed as a sub-task of this task.

        """

        return Task(
            msg,
            *args,
            comment=comment,
            persistent=persistent,
            initial_status=initial_status,
            parent=self,
        )

    def __enter__(self) -> _t.Self:
        self.running()
        self._yuio_internal__current_task_tokens.append(_CURRENT_TASK.set(self))
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: types.TracebackType | None,
    ):
        try:
            if exc_type is None:
                self.done()
            else:
                self.error()
        finally:
            if self._yuio_internal__current_task_tokens:
                _CURRENT_TASK.reset(self._yuio_internal__current_task_tokens.pop())

    @_t.override
    def _get_widget(self) -> yuio.widget.Widget[_t.Never]:
        return self._yuio_internal__widget

    @_t.override
    def _get_priority(self) -> int:
        return (
            1
            if self._yuio_internal__widget.status is yuio.widget.Task.Status.RUNNING
            else 0
        )


class _LogTaskChannel(MessageChannelBase):
    def __init__(self, owner: LogTask):
        channel = _state().stderr_channel
        super().__init__(channel.term)
        self._channel: MessageChannelBase = channel
        self._owner = owner

    @_t.override
    def make_repr_context(self) -> yuio.string.ReprContext:
        ctx = self._channel.make_repr_context()
        if ctx.width is not None:
            tree_indent = (self._owner._yuio_internal__tree_level() - 1) * 2
            ctx.width = max(1, ctx.width - tree_indent)
        ctx._scope = ctx.scope("task", "pane")._scope
        return ctx

    @_t.override
    def _get_indent(
        self,
        ctx: yuio.string.ReprContext,
        /,
    ) -> tuple[yuio.string.AnyString, yuio.string.AnyString]:
        if not (marker := ctx.get(yuio.theme.MARKER)):
            return "", ""
        indent = yuio.string.ColorizedString([ctx.get_color("marker"), marker])
        return indent, indent

    @_t.override
    def _print(
        self,
        msg: yuio.string.ColorizedString,
        ctx: yuio.string.ReprContext,
    ) -> None:
        owner = self._owner
        with owner._lock:
            in_pane = owner._widgets_are_displayed()
            if in_pane:
                lines = msg.splitlines()
                while lines and not lines[-1]:
                    lines.pop()
                for line in lines:
                    owner._yuio_internal__widget.append_log_line(line)
                owner._request_update()

        # Outside `owner._lock` (the global output lock), so the channel's
        # write lock isn't taken under it.
        if not in_pane:
            self._channel._print(msg, ctx)


@_tx.open
class LogTask(Task):
    """LogTask(msg: typing.LiteralString, /, *args, comment: str | None = None, max_lines: int = 5, persistent: bool = False, initial_status: Task.Status = Task.Status.RUNNING, parent: Task | None = None)
    LogTask(msg: str, /, *, comment: str | None = None, max_lines: int = 5, persistent: bool = False, initial_status: Task.Status = Task.Status.RUNNING, parent: Task | None = None)

    A :class:`Task` with a rolling pane of recent log lines.

    Use the :attr:`channel` property (an instance of
    :class:`MessageChannelBase`) to feed messages into the pane:

    .. code-block:: python

        with yuio.io.LogTask("Deploying") as t:
            t.channel.info("connecting to %s", "host")
            t.channel.warning("retry %d", 1)
            t.channel.error("upload failed")

    Messages routed through the channel are processed via the standard ``raw``
    pipeline (so colors, decorations, wrapping and ``%``-formatting all work as
    usual). When the widget is being
    drawn (interactive output), rendered lines are captured into a ring
    buffer of size ``max_lines`` and shown as a pane. Otherwise, output falls
    back to the regular message pipeline so messages are still visible
    in non-interactive shells. Either way, messages render inside the scope
    ``task pane``, whose :data:`~yuio.theme.MARKER` starts each line of
    a message's text; a traceback below the text is only indented.

    :param max_lines:
        maximum number of log lines kept visible in the pane.
        Defaults to ``5``.

    Inherits all other constructor arguments from :class:`Task`.

    .. dropdown:: Protected members

        .. autoattribute:: _widget_class

    """

    _widget_class: _ClassVar[type[yuio.widget.LogTask]] = yuio.widget.LogTask  # type: ignore[assignment]  # ty: ignore[incompatible-mutable-override]
    """
    Class of the widget that will be used to draw this task, can be overridden
    in subclasses.

    """

    _yuio_internal__widget: yuio.widget.LogTask

    @_t.overload
    def __init__(
        self,
        msg: _t.LiteralString,
        /,
        *args: _t.Any,
        comment: str | None = None,
        max_lines: int = 5,
        persistent: bool = False,
        initial_status: Task.Status = yuio.widget.Task.Status.RUNNING,
        parent: TaskBase | None | yuio.Missing = yuio.MISSING,
    ): ...
    @_t.overload
    def __init__(
        self,
        msg: str,
        /,
        *,
        comment: str | None = None,
        max_lines: int = 5,
        persistent: bool = False,
        initial_status: Task.Status = yuio.widget.Task.Status.RUNNING,
        parent: TaskBase | None | yuio.Missing = yuio.MISSING,
    ): ...
    def __init__(
        self,
        msg: str,
        /,
        *args,
        comment: str | None = None,
        max_lines: int = 5,
        persistent: bool = False,
        initial_status: Task.Status = yuio.widget.Task.Status.RUNNING,
        parent: TaskBase | None | yuio.Missing = yuio.MISSING,
    ):
        self._yuio_internal__max_lines: int = max_lines
        super().__init__(
            msg,
            *args,
            comment=comment,
            persistent=persistent,
            initial_status=initial_status,
            parent=parent,
        )
        self._yuio_internal__channel: MessageChannelBase = _LogTaskChannel(self)

    @property
    def channel(self) -> MessageChannelBase:
        """
        :class:`MessageChannelBase` that routes messages into this task's pane.

        """

        return self._yuio_internal__channel

    @_t.override
    def _make_widget(
        self,
        msg: str,
        /,
        *args: _t.Any,
        comment: str | None,
    ) -> yuio.widget.LogTask:
        return self._widget_class(
            msg, *args, comment=comment, max_lines=self._yuio_internal__max_lines
        )

    def _yuio_internal__tree_level(self) -> int:
        """
        Return this task's depth in the task tree.

        Top-level tasks return ``1``. Used to compute the horizontal
        indent budget for the log pane.

        """

        with self._lock:
            level = 0
            node: TaskBase | None = self
            while node is not None and not isinstance(node, _TasksRoot):
                level += 1
                node = node._get_parent()
            return max(level, 1)


@_t.overload
def wait(
    duration: float | datetime.timedelta,
    /,
    msg: _t.LiteralString = "Waiting",
    *args: _t.Any,
    interval: float | datetime.timedelta = 0.1,
    unit: str = "s",
    ndigits: int = 0,
    comment: str | None = None,
    persistent: bool = False,
    initial_status: Task.Status = yuio.widget.Task.Status.RUNNING,
    parent: TaskBase | None | yuio.Missing = yuio.MISSING,
) -> None: ...


@_t.overload
def wait(
    duration: float | datetime.timedelta,
    /,
    msg: str = "Waiting",
    *,
    interval: float | datetime.timedelta = 0.1,
    unit: str = "s",
    ndigits: int = 0,
    comment: str | None = None,
    persistent: bool = False,
    initial_status: Task.Status = yuio.widget.Task.Status.RUNNING,
    parent: TaskBase | None | yuio.Missing = yuio.MISSING,
) -> None: ...


def wait(
    duration: float | datetime.timedelta,
    /,
    msg: str = "Waiting",
    *args,
    interval: float | datetime.timedelta = 0.1,
    unit: str = "s",
    ndigits: int = 0,
    comment: str | None = None,
    persistent: bool = False,
    initial_status: Task.Status = yuio.widget.Task.Status.RUNNING,
    parent: TaskBase | None | yuio.Missing = yuio.MISSING,
) -> None:
    """wait(duration: float | datetime.timedelta, /, msg: typing.LiteralString = "Waiting", *args, interval: float | datetime.timedelta = 0.1, unit: str = "s", ndigits: int = 0, comment: str | None = None, persistent: bool = False, initial_status: Task.Status = Task.Status.RUNNING, parent: Task | None = None)
    wait(duration: float | datetime.timedelta, /, msg: str = "Waiting", *, interval: float | datetime.timedelta = 0.1, unit: str = "s", ndigits: int = 0, comment: str | None = None, persistent: bool = False, initial_status: Task.Status = Task.Status.RUNNING, parent: Task | None = None)

    Show a :class:`Task` and block for `duration`, updating the progress
    bar every `interval` seconds.

    Equivalent to:

    .. skip: next

    .. code-block:: python

        with yuio.io.Task(msg, *args, ...) as task:
            for _ in task.iter_time(duration, interval=interval, unit=unit):
                pass

    :param duration:
        total time to wait, either as seconds (:class:`float`) or as a
        :class:`~datetime.timedelta`.
    :param msg:
        task heading. Defaults to ``"Waiting"``.
    :param args:
        arguments for ``%``\\ -formatting the task heading.
    :param interval:
        time between progress updates. Must be positive.
    :param unit:
        unit of measurement for progress display.
    :param ndigits:
        number of digits to display after the decimal point in the
        progress readout. Default is ``0``.
    :param comment:
        initial comment for the task.
    :param persistent:
        whether to keep showing this task after it finishes.
    :param initial_status:
        initial status of the task.
    :param parent:
        parent task. If omitted, auto-attaches to whatever
        :func:`current_task` returns at construction time.
    :example:
        .. skip: next

        .. code-block:: python

            yuio.io.wait(5)
            yuio.io.wait(5, "Cooling down")

    """

    with Task(
        msg,
        *args,
        comment=comment,
        persistent=persistent,
        initial_status=initial_status,
        parent=parent,
    ) as task:
        for _ in task.iter_time(
            duration, interval=interval, unit=unit, ndigits=ndigits
        ):
            pass


@_t.overload
async def async_wait(
    duration: float | datetime.timedelta,
    /,
    msg: _t.LiteralString = "Waiting",
    *args: _t.Any,
    interval: float | datetime.timedelta = 0.1,
    unit: str = "s",
    ndigits: int = 0,
    comment: str | None = None,
    persistent: bool = False,
    initial_status: Task.Status = yuio.widget.Task.Status.RUNNING,
    parent: TaskBase | None | yuio.Missing = yuio.MISSING,
) -> None: ...


@_t.overload
async def async_wait(
    duration: float | datetime.timedelta,
    /,
    msg: str = "Waiting",
    *,
    interval: float | datetime.timedelta = 0.1,
    unit: str = "s",
    ndigits: int = 0,
    comment: str | None = None,
    persistent: bool = False,
    initial_status: Task.Status = yuio.widget.Task.Status.RUNNING,
    parent: TaskBase | None | yuio.Missing = yuio.MISSING,
) -> None: ...


async def async_wait(
    duration: float | datetime.timedelta,
    /,
    msg: str = "Waiting",
    *args,
    interval: float | datetime.timedelta = 0.1,
    unit: str = "s",
    ndigits: int = 0,
    comment: str | None = None,
    persistent: bool = False,
    initial_status: Task.Status = yuio.widget.Task.Status.RUNNING,
    parent: TaskBase | None | yuio.Missing = yuio.MISSING,
) -> None:
    """async_wait(duration: float | datetime.timedelta, /, msg: typing.LiteralString = "Waiting", *args, interval: float | datetime.timedelta = 0.1, unit: str = "s", ndigits: int = 0, comment: str | None = None, persistent: bool = False, initial_status: Task.Status = Task.Status.RUNNING, parent: Task | None = None)
    async_wait(duration: float | datetime.timedelta, /, msg: str = "Waiting", *, interval: float | datetime.timedelta = 0.1, unit: str = "s", ndigits: int = 0, comment: str | None = None, persistent: bool = False, initial_status: Task.Status = Task.Status.RUNNING, parent: Task | None = None)

    Asynchronous version of :func:`wait`.

    Equivalent to:

    .. skip: next

    .. code-block:: python

        with yuio.io.Task(msg, *args, ...) as task:
            async for _ in task.async_iter_time(duration, interval=interval, unit=unit):
                pass

    Accepts the same arguments as :func:`wait`.

    """

    with Task(
        msg,
        *args,
        comment=comment,
        persistent=persistent,
        initial_status=initial_status,
        parent=parent,
    ) as task:
        async for _ in task.async_iter_time(
            duration, interval=interval, unit=unit, ndigits=ndigits
        ):
            pass


class _TaskTree(yuio.widget.Widget[_t.Never]):
    def __init__(self, root: TaskBase):
        super().__init__()

        self._root = root

    @_t.override
    def layout(self, rc: yuio.widget.RenderContext) -> tuple[int, int]:
        widgets: list[yuio.widget.Widget[_t.Never]] = []  # widget
        tree: dict[
            int, tuple[int | None, int, int]
        ] = {}  # index -> parent, level, priority

        # Build widgets tree.
        to_visit: list[tuple[TaskBase, int, int | None]] = [(self._root, 0, None)]
        while to_visit:
            node, level, parent = to_visit.pop()
            widget = node._get_widget()
            tree[len(widgets)] = parent, level, node._get_priority()
            to_visit.extend(
                (child, level + 1, len(widgets))
                for child in reversed(node._get_children())
            )
            widgets.append(widget)

        # Prepare layouts.
        layouts: dict[yuio.widget.Widget[_t.Never], tuple[int, int, int]] = {}
        self._layouts = layouts
        total_min_h = 0
        total_max_h = 0
        for index, widget in enumerate(widgets):
            min_h, max_h = widget.layout(rc)
            assert min_h <= max_h, "incorrect layout"
            _, level, _ = tree[index]
            layouts[widget] = min_h, max_h, level
            total_min_h += min_h
            total_max_h += max_h

        if total_min_h <= rc.height:
            # All widgets fit.
            self._min_h = total_min_h
            self._max_h = total_max_h
            self._widgets = widgets
            return total_min_h, total_max_h

        # Propagate priority upwards, ensure that parents are at least as important
        # as children.
        for index, widget in enumerate(widgets):
            parent, _, priority = tree[index]
            while parent is not None:
                grandparent, parent_level, parent_priority = tree[parent]
                if parent_priority >= priority:
                    break
                tree[parent] = grandparent, parent_level, priority
                widget = parent
                parent = grandparent

        # Sort by (-priority, level, -index). Since we've propagated priorities, we can
        # be sure that parents are always included first. Hence in the loop below,
        # we will visit children before parents.
        widgets_sorted = list(enumerate(widgets))
        widgets_sorted.sort(key=lambda w: (-tree[w[0]][2], tree[w[0]][1], -w[0]))

        # Decide which widgets to hide by introducing "holes" to widgets sequence.
        total_h = total_min_h
        holes = _DisjointSet[int]()
        for index, widget in reversed(widgets_sorted):
            if total_h <= rc.height:
                break

            min_h, max_h = widget.layout(rc)

            # We need to hide this widget.
            _, level, _ = tree[index]
            holes.add(index)
            total_h -= min_h
            total_h += 1  # Size of a message.

            # Join this hole with the next one.
            if index + 1 < len(widgets) and index + 1 in holes:
                _, next_level, _ = tree[index + 1]
                if next_level >= level:
                    holes.union(index, index + 1)
                    total_h -= 1
            # Join this hole with the previous one.
            if index - 1 >= 0 and index - 1 in holes:
                _, prev_level, _ = tree[index - 1]
                if prev_level <= level:
                    holes.union(index, index - 1)
                    total_h -= 1

        # Assemble the final sequence of widgets.
        more_color = rc.get_color("task more")
        prev_hole_id: int | None = None
        prev_hole_size = 0
        prev_hole_level: int | None = None
        displayed_widgets: list[yuio.widget.Widget[_t.Never]] = []
        for index, widget in enumerate(widgets):
            if index in holes:
                hole_id = holes.find(index)
                if hole_id == prev_hole_id:
                    prev_hole_size += 1
                    if prev_hole_level is None:
                        prev_hole_level = tree[index][1]
                    else:
                        prev_hole_level = min(prev_hole_level, tree[index][1])
                else:
                    if prev_hole_id is not None:
                        hole_widget = yuio.widget.Line(
                            yuio.string.ColorizedString(
                                more_color, f"+{prev_hole_size} more"
                            )
                        )
                        displayed_widgets.append(hole_widget)
                        layouts[hole_widget] = 1, 1, prev_hole_level or 1
                    prev_hole_id = hole_id
                    prev_hole_size = 1
                    prev_hole_level = tree[index][1]
            else:
                if prev_hole_id is not None:
                    hole_widget = yuio.widget.Line(
                        yuio.string.ColorizedString(
                            more_color, f"+{prev_hole_size} more"
                        )
                    )
                    displayed_widgets.append(hole_widget)
                    layouts[hole_widget] = 1, 1, prev_hole_level or 1
                prev_hole_id = None
                prev_hole_size = 0
                prev_hole_level = None
                displayed_widgets.append(widget)

        if prev_hole_id is not None:
            hole_widget = yuio.widget.Line(
                yuio.string.ColorizedString(more_color, f"+{prev_hole_size} more")
            )
            displayed_widgets.append(hole_widget)
            layouts[hole_widget] = 1, 1, prev_hole_level or 1

        total_min_h = 0
        total_max_h = 0
        for widget in displayed_widgets:
            min_h, max_h, _ = layouts[widget]
            total_min_h += min_h
            total_max_h += max_h

        self._min_h = total_min_h
        self._max_h = total_max_h
        self._widgets = displayed_widgets
        return total_min_h, total_max_h

    @_t.override
    def draw(self, rc: yuio.widget.RenderContext):
        if rc.height <= self._min_h:
            scale = 0.0
        elif rc.height >= self._max_h:
            scale = 1.0
        else:
            scale = (rc.height - self._min_h) / (self._max_h - self._min_h)

        y1 = 0.0
        for widget in self._widgets:
            min_h, max_h, level = self._layouts[widget]
            y2 = y1 + min_h + scale * (max_h - min_h)

            iy1 = round(y1)
            iy2 = round(y2)

            with rc.frame(max((level - 1) * 2, 0), iy1, height=iy2 - iy1):
                widget.draw(rc)

            y1 = y2

        rc.set_final_pos(0, round(y1))


@_t.final
class Formatter(logging.Formatter):
    """
    Log formatter that uses ``%`` style with colorized string formatting
    and returns a string with ANSI escape characters generated for current
    output terminal.

    A record is formatted inside the scope :samp:`log[level={level}]`,
    where `level` is the record's level name in lower case, and each field
    takes the color of :samp:`field[name={name}]` inside it. For example,
    `asctime` in an info record is colored by rules such as
    ``log[level=info] field[name=asctime]`` and ``log field[name=asctime]``.
    A level name that a selector can't test, such as ``Level 15``,
    takes only the rules without a level.

    In addition to the usual `log record attributes`__, this formatter also
    adds ``%(colMessage)s``, which is similar to ``%(message)s``, but colorized.
    Its arguments render inside ``field[name=colMessage]``.

    __ https://docs.python.org/3/library/logging.html#logrecord-attributes

    """

    default_format: str = "%(asctime)s %(name)s %(levelname)s %(colMessage)s"
    default_msec_format: str | None = "%s.%03d"

    def __init__(
        self,
        fmt: str | None = None,
        datefmt: str | None = None,
        validate: bool = True,
        *,
        defaults: _t.Mapping[str, _t.Any] | None = None,
    ):
        fmt = fmt or self.default_format
        super().__init__(
            fmt,
            datefmt,
            style="%",
            validate=validate,
            defaults=defaults,
        )

    @_t.override
    def formatMessage(self, record: logging.LogRecord) -> str:
        ctx = _state().stderr_channel.make_repr_context()

        with ctx.scope("log", level=record.levelname.lower()):
            if not hasattr(record, "colMessage"):
                msg = str(record.msg)
                if record.args:
                    with ctx.scope("field", name="colMessage"):
                        msg = ColorizedString(msg).percent_format(record.args, ctx)
                record.colMessage = msg

            if defaults := self._style._defaults:  # type: ignore
                data = defaults | record.__dict__
            else:
                data = record.__dict__

            return "".join(
                yuio.string.colorize(
                    self._fmt or self.default_format,
                    ctx=ctx,
                )
                .percent_format(_LogFields(data, ctx), ctx)
                .as_code(ctx.term.color_support)
            )

    @_t.override
    def formatException(
        self,
        ei: tuple[type[BaseException], BaseException, types.TracebackType | None]
        | tuple[None, None, None],
    ) -> str:
        tb = "".join(traceback.format_exception(*ei)).rstrip()
        return self.formatStack(tb)

    @_t.override
    def formatStack(self, stack_info: str) -> str:
        ctx = _state().stderr_channel.make_repr_context()
        highlighter, syntax_name = yuio.hl.get_highlighter("python-traceback")
        return "".join(
            highlighter.highlight(stack_info, ctx, syntax=syntax_name)
            .indent()
            .as_code(ctx.term.color_support)
        )


class _LogFields(_t.Mapping[str, yuio.string.WithBaseColor]):
    # A record's fields, each under the color of its `field[name=…]` in the open scope.
    # Number formats such as `%d` unwrap a `WithBaseColor`.

    def __init__(self, data: _t.Mapping[str, _t.Any], ctx: yuio.string.ReprContext):
        self._data = data
        self._ctx = ctx

    @_t.override
    def __getitem__(self, key: str) -> yuio.string.WithBaseColor:
        value = self._data[key]
        color = self._ctx.scope("field", name=key).get(yuio.theme.COLOR)
        return yuio.string.WithBaseColor(value, base_color=color)

    @_t.override
    def __iter__(self) -> _t.Iterator[str]:
        return iter(self._data)

    @_t.override
    def __len__(self) -> int:
        return len(self._data)


@_t.final
class Handler(logging.Handler):
    """
    A handler that redirects all log messages to Yuio.

    Records are printed through :data:`stderr`.

    """

    def __init__(self, level: int | str = 0):
        super().__init__(level)
        self.setFormatter(Formatter())

    @_t.override
    def emit(self, record: LogRecord):
        channel = _state().stderr_channel
        msg = yuio.string.ColorizedString(self.format(record).rstrip() + "\n")
        channel._print(msg, channel.make_repr_context())


def _unwrapped(stream: _t.TextIO) -> _t.TextIO:
    return stream._wrapped if isinstance(stream, _YuioOutputWrapper) else stream


class _Display:
    # The task display: the task terminal, the theme, the task tree, and the
    # wrapping of the standard streams.

    # If we see that it took more than this time to render progress bars,
    # we assume that the process was suspended, meaning that we might've been moved
    # from foreground to background or back. In either way, we should assume that the
    # screen was changed, and re-render all tasks accordingly. We have to track time
    # because Python might take significant time to call `SIGCONT` handler, so we can't
    # rely on it.
    TASK_RENDER_TIMEOUT_NS: _ClassVar[int] = 250_000_000

    def __init__(
        self,
        term: yuio.term.InteractiveTerm,
        theme: yuio.theme.Theme,
        enable_bg_updates: bool = True,
    ):
        self._term: yuio.term.InteractiveTerm = term
        self.theme: yuio.theme.Theme = theme

        self.rc: yuio.widget.RenderContext = yuio.widget.RenderContext(
            self._term, self.theme
        )
        self.rc.prepare()

        self._suspended: int = 0
        self._suspended_lines: list[tuple[list[str], _t.TextIO]] = []

        self.tasks_root: _TasksRoot = _TasksRoot()
        self._tasks_widet = _TaskTree(self.tasks_root)
        self._printed_tasks: bool = False
        self._needs_update = False
        self._last_update_time_us = 0

        self._stop = False
        self._stop_condition = threading.Condition(_IO_LOCK)
        self._thread: threading.Thread | None = None

        self._enable_bg_updates = enable_bg_updates
        self._prev_sigcont_handler: (
            yuio.Missing | int | _t.Callable[[int, types.FrameType | None], None]
        ) = yuio.MISSING
        self._sigcont_hook_declined: bool = False
        self._seen_sigcont: bool = False

        self.streams_wrapped: bool = False
        self._orig_stdout: _t.TextIO | None = None
        self._orig_stderr: _t.TextIO | None = None

    @property
    def term(self) -> yuio.term.InteractiveTerm:
        return self._term

    def ensure_bg_updates(self):
        with _IO_LOCK:
            self._ensure_bg_updates()

    def reconfigure(self, term: yuio.term.InteractiveTerm, theme: yuio.theme.Theme):
        with _IO_LOCK:
            # Cleared under the old terminal: the clear is gated on its capability.
            self._clear_tasks()
            self._term = term
            self.theme = theme
            self.rc = yuio.widget.RenderContext(term, theme)
            self.__dict__.pop("_update_rate_us", None)
            self._update_tasks()

    def wrap_streams(self):
        if self.streams_wrapped:
            return

        with _IO_LOCK:
            if self.streams_wrapped:  # pragma: no cover
                return

            tasks = self._term.ostream

            def reaches_the_tasks(stream: _t.TextIO) -> bool:
                # `same_device` compares descriptors, so a wrapped stream answers
                # for the stream underneath it.
                return self._term.ostream_is_tty and yuio.term.same_device(
                    stream, tasks
                )

            # Don't nest wrappers: a caller may have reinstalled one after
            # `restore_streams`.
            if reaches_the_tasks(sys.stdout) and not isinstance(
                sys.stdout, _YuioOutputWrapper
            ):
                self._orig_stdout, sys.stdout = (
                    sys.stdout,
                    _YuioOutputWrapper(sys.stdout),
                )
            if reaches_the_tasks(sys.stderr) and not isinstance(
                sys.stderr, _YuioOutputWrapper
            ):
                self._orig_stderr, sys.stderr = (
                    sys.stderr,
                    _YuioOutputWrapper(sys.stderr),
                )
            self.streams_wrapped = True

    def restore_streams(self):
        if not self.streams_wrapped:
            return

        with _IO_LOCK:
            if not self.streams_wrapped:  # pragma: no cover
                return

            if self._orig_stdout is not None:
                sys.stdout = self._orig_stdout
                self._orig_stdout = None
            if self._orig_stderr is not None:
                sys.stderr = self._orig_stderr
                self._orig_stderr = None
            self.streams_wrapped = False

    def _setup_sigcont(self):
        import signal

        if not hasattr(signal, "SIGCONT"):
            self._sigcont_hook_declined = True
            return
        if threading.current_thread() is not threading.main_thread():
            # `signal.signal` only works on the main thread; retried next time.
            return

        prev_handler = signal.getsignal(signal.SIGCONT)
        if prev_handler is None:
            # A non-Python handler can't be chained or restored.
            self._sigcont_hook_declined = True
            return

        self._prev_sigcont_handler = prev_handler
        signal.signal(signal.SIGCONT, self._on_sigcont)

    def _reset_sigcont(self):
        if self._prev_sigcont_handler is yuio.MISSING:
            return
        if threading.current_thread() is not threading.main_thread():
            # `signal.signal` only works on the main thread; the handler stays.
            return

        import signal

        if hasattr(signal, "SIGCONT"):
            signal.signal(signal.SIGCONT, self._prev_sigcont_handler)

    def _on_sigcont(self, sig: int, frame: types.FrameType | None):
        self._seen_sigcont = True
        handler = self._prev_sigcont_handler
        if handler is not yuio.MISSING and not isinstance(handler, int):
            handler(sig, frame)

    def _bg_update(self):
        while True:
            try:
                with _IO_LOCK:
                    while True:
                        update_rate_us = self._update_rate_us
                        start_ns = time.monotonic_ns()
                        now_us = start_ns // 1_000
                        sleep_us = update_rate_us - now_us % update_rate_us
                        deadline_ns = (
                            start_ns + 2 * sleep_us * 1000 + self.TASK_RENDER_TIMEOUT_NS
                        )

                        if self._stop_condition.wait_for(
                            lambda: self._stop, timeout=sleep_us / 1_000_000
                        ):
                            return

                        self._show_tasks(deadline_ns=deadline_ns)
            except Exception:
                yuio._logger.critical("exception in bg updater", exc_info=True)

    def stop(self):
        if self._stop:
            return

        self.restore_streams()

        with _IO_LOCK:
            if self._stop:
                return

            atexit.unregister(self.stop)

            self._stop = True
            self._stop_condition.notify()

            # Lines held by a suspension nobody resumed. Tasks are already
            # cleared, so nothing gets overwritten.
            queued, self._suspended_lines = self._suspended_lines, []
            for lines, stream in queued:
                try:
                    stream.writelines(lines)
                    stream.flush()
                except Exception:
                    # A dead destination loses its lines; the rest still go out.
                    pass

            self._show_tasks(immediate_render=True)

        if self._thread:
            self._thread.join()

        self._reset_sigcont()

    def print(
        self,
        lines: list[str],
        stream: _t.TextIO | None = None,
        *,
        bypass_suspension: bool = False,
    ):
        with _IO_LOCK:
            self._emit_lines(lines, stream, bypass_suspension=bypass_suspension)

    def suspend(self):
        with _IO_LOCK:
            self._suspend()

    def resume(self):
        with _IO_LOCK:
            self._resume()

    # Implementation.
    # These functions are always called under a lock.

    @functools.cached_property
    def _update_rate_us(self) -> int:
        update_rate_ms = max(self.theme.spinner_update_rate_ms, 1)
        while update_rate_ms < 50:
            update_rate_ms *= 2
        while update_rate_ms > 250:
            update_rate_ms //= 2
        return int(update_rate_ms * 1000)

    @property
    def _spinner_update_rate_us(self) -> int:
        return self.theme.spinner_update_rate_ms * 1000

    def _ensure_bg_updates(self):
        if not self._enable_bg_updates or self._stop:
            return

        if (
            not self._sigcont_hook_declined
            and self._prev_sigcont_handler is yuio.MISSING
        ):
            self._setup_sigcont()

        if self._thread is None:
            thread = threading.Thread(
                target=self._bg_update, name="yuio_io_task_refresh", daemon=True
            )
            thread.start()
            # Assigned after start: `stop` joins it.
            self._thread = thread
            atexit.register(self.stop)

    def _emit_lines(
        self,
        lines: list[str],
        stream: _t.TextIO | None = None,
        *,
        bypass_suspension: bool = False,
    ):
        if not lines or not any(lines):
            return
        self._ensure_bg_updates()
        stream = _unwrapped(self._term.ostream if stream is None else stream)
        # Only writes to the task terminal have to step around the task display.
        on_tasks = yuio.term.same_device(stream, _unwrapped(self._term.ostream))
        if self._suspended and not bypass_suspension and on_tasks:
            self._suspended_lines.append((list(lines), stream))
        else:
            if on_tasks:
                self._clear_tasks()
            stream.writelines(lines)
            if on_tasks and lines[-1].endswith("\n"):
                self._update_tasks(immediate_render=True)
            stream.flush()

    def _suspend(self):
        self._suspended += 1

        if self._suspended == 1:
            self._clear_tasks()

    def _resume(self):
        self._suspended -= 1

        if self._suspended == 0:
            # Swapped out first, so a stream that fails partway isn't replayed
            # again on the next resume.
            queued, self._suspended_lines = self._suspended_lines, []
            for lines, stream in queued:
                try:
                    stream.writelines(lines)
                    stream.flush()
                except Exception:
                    # A dead destination loses its lines; the rest still go out.
                    pass

            self._update_tasks()

        if self._suspended < 0:
            yuio._logger.warning("unequal number of suspends and resumes")
            self._suspended = 0

    def _should_draw_interactive_tasks(self):
        should_draw_interactive_tasks = (
            self._term.supports_colors
            and _is_task_terminal(self._term)
            and yuio.term.is_foreground(self._term.ostream)
        )

        if (
            not should_draw_interactive_tasks and self._printed_tasks
        ) or self._seen_sigcont:
            # We were moved from foreground to background. There's no point in hiding
            # tasks now (shell printed something when user sent C-z), but we need
            # to make sure that we'll start rendering tasks from scratch whenever
            # user brings us to foreground again.
            self.rc.prepare(reset_term_pos=True)
            self._printed_tasks = False
            self._seen_sigcont = False

        return should_draw_interactive_tasks

    def _clear_tasks(self):
        if self._should_draw_interactive_tasks() and self._printed_tasks:
            self.rc.finalize()
            self._printed_tasks = False

    def _update_tasks(self, immediate_render: bool = False):
        self._ensure_bg_updates()
        self._needs_update = True
        if immediate_render or not self._enable_bg_updates:
            self._show_tasks(immediate_render)

    def _show_tasks(
        self, immediate_render: bool = False, deadline_ns: int | None = None
    ):
        start_ns = time.monotonic_ns()

        if deadline_ns is not None and start_ns >= deadline_ns:
            # The process was suspended while waiting for this update, so the
            # cursor may have moved: reset the render context and re-render.
            self._seen_sigcont = True
            return

        if (
            self._should_draw_interactive_tasks()
            and not self._suspended
            and (self.tasks_root._get_children() or self._printed_tasks)
        ):
            if deadline_ns is None:
                deadline_ns = start_ns + self.TASK_RENDER_TIMEOUT_NS
            now_us = start_ns // 1000
            now_us -= now_us % self._update_rate_us

            if not immediate_render and self._enable_bg_updates:
                next_update_us = self._last_update_time_us + self._update_rate_us
                if now_us < next_update_us:
                    # Hard-limit update rate by `update_rate_ms`.
                    return
                next_spinner_update_us = (
                    self._last_update_time_us + self._spinner_update_rate_us
                )
                if not self._needs_update and now_us < next_spinner_update_us:
                    # Tasks didn't change, and spinner state didn't change either,
                    # so we can skip this update.
                    return

            self._last_update_time_us = now_us
            self._printed_tasks = bool(self.tasks_root._get_children())
            self._needs_update = False

            self.rc.prepare()
            self._tasks_widet.layout(self.rc)
            self._tasks_widet.draw(self.rc)

            now_ns = time.monotonic_ns()
            if not self._seen_sigcont and now_ns < deadline_ns:
                self.rc.render()
            else:
                # As above, but the suspension happened while we were formatting
                # tasks.
                self._seen_sigcont = True


class _YuioOutputWrapper(_t.TextIO):  # pragma: no cover
    def __init__(self, wrapped: _t.TextIO):
        self._wrapped = wrapped

    @property
    @_t.override
    def mode(self) -> str:
        return self._wrapped.mode

    @property
    @_t.override
    def name(self) -> str:
        return self._wrapped.name

    @_t.override
    def close(self):
        self._wrapped.close()

    @property
    @_t.override
    def closed(self) -> bool:
        return self._wrapped.closed

    @_t.override
    def fileno(self) -> int:
        return self._wrapped.fileno()

    @_t.override
    def flush(self):
        self._wrapped.flush()

    @_t.override
    def isatty(self) -> bool:
        return self._wrapped.isatty()

    @_t.override
    def writable(self) -> bool:
        return self._wrapped.writable()

    @_t.override
    def write(self, s: str, /) -> int:
        if s:
            _display().print([s], self._wrapped)
        return len(s)

    @_t.override
    def writelines(self, lines: _t.Iterable[str], /):
        _display().print(list(lines), self._wrapped)

    @_t.override
    def readable(self) -> bool:
        return self._wrapped.readable()

    @_t.override
    def read(self, n: int = -1) -> str:
        return self._wrapped.read(n)

    @_t.override
    def readline(self, limit: int = -1) -> str:
        return self._wrapped.readline(limit)

    @_t.override
    def readlines(self, hint: int = -1) -> list[str]:
        return self._wrapped.readlines(hint)

    @_t.override
    def __iter__(self) -> _t.Iterator[str]:
        return iter(self._wrapped)

    @_t.override
    def __next__(self) -> str:
        return next(self._wrapped)

    @_t.override
    def seek(self, offset: int, whence: int = 0) -> int:
        return self._wrapped.seek(offset, whence)

    @_t.override
    def seekable(self) -> bool:
        return self._wrapped.seekable()

    @_t.override
    def tell(self) -> int:
        return self._wrapped.tell()

    @_t.override
    def truncate(self, size: int | None = None) -> int:
        return self._wrapped.truncate(size)

    @_t.override
    def __enter__(self) -> _t.TextIO:
        return self._wrapped.__enter__()

    @_t.override
    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: types.TracebackType | None,
    ):
        self._wrapped.__exit__(exc_type, exc_val, exc_tb)

    @property
    @_t.override
    def buffer(self) -> _t.BinaryIO:
        return self._wrapped.buffer

    @property
    @_t.override
    def encoding(self) -> str:
        return self._wrapped.encoding

    @property
    @_t.override
    def errors(self) -> str | None:
        return self._wrapped.errors

    @property
    @_t.override
    def line_buffering(self) -> int:
        return self._wrapped.line_buffering

    @property
    @_t.override
    def newlines(self) -> _t.Any:
        return self._wrapped.newlines

    @_t.override
    def __repr__(self) -> str:
        return f"{self.__class__.__name__}({self._wrapped!r})"
