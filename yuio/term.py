# Yuio project, MIT license.
#
# https://github.com/taminomara/yuio/
#
# You're free to copy this file to your project and edit it for your needs,
# just keep this copyright line please :3

"""
Querying terminal info and working with ANSI terminals.

This is a low-level module upon which :mod:`yuio.io` builds
its higher-level abstraction.


Detecting terminal capabilities
-------------------------------

Terminal capabilities are stored in a :class:`Term` object.

Usually, you don't need to query terminal capabilities yourself:
message channels from :mod:`yuio.io` expose their terminal
as :attr:`yuio.io.MessageChannelBase.term`.

However, you can get a :class:`Term` object by using :func:`get_term_from_stream`:

.. autofunction:: get_term_from_stream

.. autofunction:: get_tty

.. autofunction:: get_tty_ostream

.. autofunction:: get_tty_istream

.. autoclass:: Term
   :members:

.. autoclass:: InteractiveTerm
   :members:

.. autoclass:: TerminalTheme
   :members:

.. autoclass:: Lightness
   :members:


Utilities
---------

.. autofunction:: stream_is_unicode

.. autofunction:: get_tty_size

.. autofunction:: detect_ci

.. autofunction:: detect_ci_color_support


Re-imports
----------

.. type:: ColorSupport
    :no-index:

    Alias of :obj:`yuio.color.ColorSupport`.

"""

from __future__ import annotations

import atexit
import contextlib
import dataclasses
import enum
import io
import locale
import os
import re
import shutil
import sys
import threading
from dataclasses import dataclass

import yuio
import yuio.color
from yuio.color import ColorSupport

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import typing_extensions as _t
else:
    from yuio import _typing as _t

__all__ = [
    "ColorSupport",
    "InteractiveTerm",
    "Lightness",
    "Term",
    "TerminalTheme",
    "detect_ci",
    "detect_ci_color_support",
    "get_term_from_stream",
    "get_tty",
    "get_tty_istream",
    "get_tty_ostream",
    "get_tty_size",
    "stream_is_unicode",
]

T = _t.TypeVar("T")

# Reentrant: resolving color policy enables VT processing, which opens the tty,
# and both take this lock.
_LOCK = threading.RLock()

# Each `_*_PERFORMED` flag is set after the globals it guards are assigned.
_TTY_SETUP_PERFORMED: bool = False
_TTY_OSTREAM: _t.TextIO | None = None
_TTY_ISTREAM: _t.TextIO | None = None

_COLOR_POLICY_PERFORMED: bool = False
_EXPLICIT_COLOR_SUPPORT: ColorSupport | bool | None = None
_COLOR_SUPPORT: ColorSupport = ColorSupport.NONE

_INTERACTIVE_POLICY_PERFORMED: bool = False
_EXPLICIT_INTERACTIVE: bool | None = None

_TERMINAL_THEME_PERFORMED: bool = False
_TERMINAL_THEME: TerminalTheme | None = None

_VT_PROCESSING_PERFORMED: bool = False
_VT_PROCESSING: bool = False


# Redefine canonical streams so that we don't monkeypatch `sys.__std*__` in tests.
__stdin = sys.__stdin__
__stdout = sys.__stdout__
__stderr = sys.__stderr__


class Lightness(enum.Enum):
    """
    Overall color theme of a terminal.

    Can help with deciding which colors to use when printing output.

    """

    UNKNOWN = enum.auto()
    """
    We couldn't determine terminal background, or it wasn't dark
    or bright enough to fall in one category or another.

    """

    DARK = enum.auto()
    """
    Terminal background is dark.

    """

    LIGHT = enum.auto()
    """
    Terminal background is light.

    """


@dataclass(frozen=True, slots=True)
class TerminalTheme:
    """
    Colors and theme of the attached terminal.

    """

    background: yuio.color.ColorValue
    """
    Background color of a terminal.

    """

    foreground: yuio.color.ColorValue
    """
    Foreground color of a terminal.

    """

    black: yuio.color.ColorValue
    """
    Color value for the default "black" color.

    """

    bright_black: yuio.color.ColorValue
    """
    Color value for the default "bright black" color.

    """

    red: yuio.color.ColorValue
    """
    Color value for the default "red" color.

    """

    bright_red: yuio.color.ColorValue
    """
    Color value for the default "bright red" color.

    """

    green: yuio.color.ColorValue
    """
    Color value for the default "green" color.

    """

    bright_green: yuio.color.ColorValue
    """
    Color value for the default "bright green" color.

    """

    yellow: yuio.color.ColorValue
    """
    Color value for the default "yellow" color.

    """

    bright_yellow: yuio.color.ColorValue
    """
    Color value for the default "bright yellow" color.

    """

    blue: yuio.color.ColorValue
    """
    Color value for the default "blue" color.

    """

    bright_blue: yuio.color.ColorValue
    """
    Color value for the default "bright blue" color.

    """

    magenta: yuio.color.ColorValue
    """
    Color value for the default "magenta" color.

    """

    bright_magenta: yuio.color.ColorValue
    """
    Color value for the default "bright magenta" color.

    """

    cyan: yuio.color.ColorValue
    """
    Color value for the default "cyan" color.

    """

    bright_cyan: yuio.color.ColorValue
    """
    Color value for the default "bright cyan" color.

    """

    white: yuio.color.ColorValue
    """
    Color value for the default "white" color.

    """

    bright_white: yuio.color.ColorValue
    """
    Color value for the default "bright white" color.

    """

    lightness: Lightness
    """
    Overall color theme of a terminal, i.e. dark or light.

    """


@dataclass(frozen=True, slots=True)
class Term:
    """
    The output side of a terminal: a stream and what it supports.

    Message channels expose their terminal as
    :attr:`yuio.io.MessageChannelBase.term`. To get one over an arbitrary
    stream, use :func:`get_term_from_stream`.

    """

    ostream: _t.TextIO
    """
    Terminal's output stream.

    """

    color_support: ColorSupport = dataclasses.field(
        default=ColorSupport.NONE, kw_only=True
    )
    """
    Terminal's capability for coloring output.

    """

    ostream_is_tty: bool = dataclasses.field(default=False, kw_only=True)
    """
    Output is connected to a terminal.

    Note that output being connected to a TTY doesn't mean that it's interactive:
    this process can be in background, or in a continuous integration run.

    """

    terminal_theme: TerminalTheme | None = dataclasses.field(default=None, kw_only=True)
    """
    Terminal's default foreground, background, and text colors.

    """

    is_unicode: bool = dataclasses.field(default=False, kw_only=True)
    """
    Terminal's output supports unicode characters.

    """

    @property
    def supports_colors(self) -> bool:
        """
        Return :data:`True` if terminal supports simple 3-bit color codes.

        """

        return self.color_support >= ColorSupport.ANSI

    @property
    def supports_colors_256(self) -> bool:
        """
        Return :data:`True` if terminal supports 256-encoded colors.

        """

        return self.color_support >= ColorSupport.ANSI_256

    @property
    def supports_colors_true(self) -> bool:
        """
        Return :data:`True` if terminal supports true colors.

        """

        return self.color_support >= ColorSupport.ANSI_TRUE


@dataclass(frozen=True, slots=True)
class InteractiveTerm(Term):
    """
    A terminal with both an output and an input side. Widgets, prompts,
    editors and child processes take one.

    :attr:`~Term.color_support` and :attr:`~Term.is_unicode` describe the
    output stream.

    """

    istream: _t.TextIO
    """
    Terminal's input stream.

    """

    istream_is_tty: bool = dataclasses.field(default=False, kw_only=True)
    """
    Input is connected to a terminal.

    """

    is_same_device: bool = dataclasses.field(default=False, kw_only=True)
    """
    Output and input streams are one file: the terminal that shows a prompt
    is the one that reads the answer.

    """

    @property
    def is_tty(self) -> bool:
        """
        Return :data:`True` if input and output are one terminal. In this mode
        we can interact with the user by writing and reading lines of text.

        """

        return self.ostream_is_tty and self.istream_is_tty and self.is_same_device

    @property
    def can_run_widgets(self) -> bool:
        """
        Return :data:`True` if input and output are one terminal and colors
        are supported. In this mode we can run interactive widgets.

        """

        return self.color_support >= ColorSupport.ANSI and self.is_tty


_CI_ENV_VARS = [
    "TRAVIS",
    "CIRCLECI",
    "APPVEYOR",
    "GITLAB_CI",
    "BUILDKITE",
    "DRONE",
    "TEAMCITY_VERSION",
    "GITHUB_ACTIONS",
]


def stream_is_unicode(stream: _t.TextIO, /) -> bool:
    """
    Determine of stream's encoding is some version of unicode.

    """

    encoding = getattr(stream, "encoding", None) or locale.getpreferredencoding() or ""
    encoding = encoding.casefold()
    return "utf" in encoding or "unicode" in encoding


def get_tty_size(
    stream: _t.TextIO | None = None, /, fallback: tuple[int, int] = (80, 24)
) -> os.terminal_size:
    """
    Like :func:`shutil.get_terminal_size`, but measures the given stream.

    :param stream:
        stream to measure. If not given, the controlling terminal is measured.
        ``COLUMNS`` and ``LINES`` override the measured width and height when set.
    :param fallback:
        tuple with width and height that will be used if query fails.

    """

    _prepare_tty()

    measured = stream if stream is not None else _TTY_OSTREAM

    try:
        columns = int(os.environ["COLUMNS"])
    except (KeyError, ValueError):
        columns = 0

    try:
        lines = int(os.environ["LINES"])
    except (KeyError, ValueError):
        lines = 0

    if columns <= 0 or lines <= 0:
        try:
            size = os.get_terminal_size(measured.fileno())  # type: ignore
        except (AttributeError, ValueError, OSError):
            # stream is closed, detached, or not a terminal, or
            # os.get_tty_size() is unsupported
            size = os.terminal_size(fallback)
        if columns <= 0:
            columns = size.columns or fallback[0]
        if lines <= 0:
            lines = size.lines or fallback[1]

    return os.terminal_size((columns, lines))


_IN_CI = None

_FALSEY_ENV_VALUES = frozenset({"", "0", "false", "no", "off"})


def _env_flag_is_set(name: str) -> bool:
    value = os.environ.get(name)
    return value is not None and value.strip().lower() not in _FALSEY_ENV_VALUES


def detect_ci() -> bool:
    """
    Scan environment variables to detect if we're in a known CI environment.

    A variable set to an empty string, ``0``, ``false``, ``no``, or ``off``
    (case-insensitive, whitespace ignored) counts as not set.

    """

    global _IN_CI

    if _IN_CI is None:
        _IN_CI = _env_flag_is_set("CI") or any(
            _env_flag_is_set(ci) for ci in _CI_ENV_VARS
        )

    return _IN_CI


def detect_ci_color_support() -> ColorSupport:
    """
    Scan environment variables to detect an appropriate level of color support
    of a CI environment.

    Only vendor-specific variables are checked. A bare ``CI`` returns
    :attr:`ColorSupport.NONE <yuio.color.ColorSupport.NONE>`, same as no CI at all.

    Variables are read as in :func:`detect_ci`.

    """

    if _env_flag_is_set("GITHUB_ACTIONS"):
        return ColorSupport.ANSI_TRUE
    elif any(_env_flag_is_set(ci) for ci in _CI_ENV_VARS):
        return ColorSupport.ANSI
    else:
        return ColorSupport.NONE


def get_tty() -> InteractiveTerm | None:
    """
    Query info about TTY.

    On Unix, this returns terminal connected to ``/dev/tty``. On Windows, this returns
    terminal connected to ``CONIN$``/``CONOUT$``.

    Returns :data:`None` if either side of the TTY can't be opened, or if the two sides
    are different devices.

    .. note::

        Prefer using ``stderr`` for normal IO: your users expect to be able to redirect
        messages from your program.

        Only use ``/dev/tty`` for querying passwords or other things that must not
        be redirected.

    """

    _prepare_tty()
    if _TTY_OSTREAM is None or _TTY_ISTREAM is None:
        return None
    if not _same_device(_TTY_OSTREAM, _TTY_ISTREAM):
        return None
    return get_term_from_stream(_TTY_OSTREAM, _TTY_ISTREAM, allow_env_overrides=True)


def get_tty_ostream() -> _t.TextIO | None:
    """
    Return the output stream of the TTY.

    On Unix, this is a stream connected to ``/dev/tty``. On Windows, it is a stream
    connected to ``CONOUT$``. Returns :data:`None` if there is no such stream.

    Pass the result to :func:`get_term_from_stream` to get its capabilities.

    """

    _prepare_tty()
    return _TTY_OSTREAM


def get_tty_istream() -> _t.TextIO | None:
    """
    Return the input stream of the TTY.

    On Unix, this is a stream connected to ``/dev/tty``. On Windows, it is a stream
    connected to ``CONIN$``. Returns :data:`None` if there is no such stream.

    Pass the result to :func:`get_term_from_stream` as ``istream`` to get its
    capabilities.

    """

    _prepare_tty()
    return _TTY_ISTREAM


@_t.overload
def get_term_from_stream(
    ostream: _t.TextIO, /, *, allow_env_overrides: bool = False
) -> Term: ...
@_t.overload
def get_term_from_stream(
    ostream: _t.TextIO, istream: _t.TextIO, /, *, allow_env_overrides: bool = False
) -> InteractiveTerm: ...
def get_term_from_stream(
    ostream: _t.TextIO,
    istream: _t.TextIO | None = None,
    /,
    *,
    allow_env_overrides: bool = False,
) -> Term:
    """
    Query info about a terminal attached to the given stream.

    :param ostream:
        output stream.
    :param istream:
        input stream. If given, the result is an :class:`InteractiveTerm`.
    :param allow_env_overrides:
        honor environment variables and CLI flags when determining capabilities
        of streams.

    """

    is_unicode = stream_is_unicode(ostream)

    _prepare_color_policy()

    ostream_is_tty = _ostream_is_tty(ostream)
    if ostream_is_tty:
        _prepare_terminal_theme()

    if ostream_is_tty or (_EXPLICIT_COLOR_SUPPORT is not None and allow_env_overrides):
        color_support = _COLOR_SUPPORT
    else:
        color_support = ColorSupport.NONE

    if _env_flag_is_set("YUIO_FORCE_FULL_TERM_SUPPORT"):
        # Set when recording docs demos.
        color_support = ColorSupport.ANSI_TRUE
        is_unicode = True

    if istream is None:
        return Term(
            ostream,
            color_support=color_support,
            ostream_is_tty=ostream_is_tty,
            terminal_theme=_TERMINAL_THEME,
            is_unicode=is_unicode,
        )
    return InteractiveTerm(
        ostream,
        istream,
        color_support=color_support,
        ostream_is_tty=ostream_is_tty,
        istream_is_tty=_istream_is_tty(istream),
        is_same_device=_same_device(ostream, istream),
        terminal_theme=_TERMINAL_THEME,
        is_unicode=is_unicode,
    )


def _prepare_tty() -> None:
    global _TTY_SETUP_PERFORMED

    if not _TTY_SETUP_PERFORMED:
        with _LOCK:
            if not _TTY_SETUP_PERFORMED:
                _find_tty()
                _TTY_SETUP_PERFORMED = True


def _prepare_color_policy() -> None:
    global _COLOR_POLICY_PERFORMED, _EXPLICIT_COLOR_SUPPORT, _COLOR_SUPPORT

    if not _COLOR_POLICY_PERFORMED:
        with _LOCK:
            if not _COLOR_POLICY_PERFORMED:
                explicit = _detect_explicit_color_settings()
                _EXPLICIT_COLOR_SUPPORT = explicit
                _COLOR_SUPPORT = _resolve_color_support(explicit)
                _COLOR_POLICY_PERFORMED = True


def _resolve_color_support(explicit: ColorSupport | bool | None) -> ColorSupport:
    if explicit is False:
        return ColorSupport.NONE
    elif explicit is True:
        color_support = max(ColorSupport.ANSI, _detect_color_support_from_env())
    elif explicit is None:
        color_support = _detect_color_support_from_env()
    else:
        color_support = explicit

    # Always enable VT processing, but only raise a level we detected ourselves.
    vt_processing = os.name == "nt" and _enable_vt_processing()
    if vt_processing and (explicit is None or explicit is True):
        color_support = ColorSupport.ANSI_TRUE

    return color_support


def _explicit_interactive() -> bool | None:
    global _INTERACTIVE_POLICY_PERFORMED, _EXPLICIT_INTERACTIVE

    if not _INTERACTIVE_POLICY_PERFORMED:
        with _LOCK:
            if not _INTERACTIVE_POLICY_PERFORMED:
                _EXPLICIT_INTERACTIVE = _detect_explicit_interactive_setting()
                _INTERACTIVE_POLICY_PERFORMED = True

    return _EXPLICIT_INTERACTIVE


def _prepare_terminal_theme() -> None:
    global _TERMINAL_THEME_PERFORMED, _TERMINAL_THEME

    _prepare_tty()
    _prepare_color_policy()

    if not _TERMINAL_THEME_PERFORMED:
        error: Exception | None = None
        with _LOCK:
            if not _TERMINAL_THEME_PERFORMED:
                try:
                    _TERMINAL_THEME = _interrogate_terminal()
                except Exception as e:
                    error = e
                _TERMINAL_THEME_PERFORMED = True
        if error is not None:
            # Logging may re-enter this function, so log with `_LOCK` released.
            try:
                yuio._logger.warning("terminal interrogation error", exc_info=error)
            except Exception:
                # A failed warning must not raise.
                pass


def _interrogate_terminal() -> TerminalTheme | None:
    if _TTY_OSTREAM is None or _TTY_ISTREAM is None:
        return None
    if os.name == "nt" and not _enable_vt_processing():
        # Without VT processing, Windows prints the query as text.
        return None
    if _COLOR_SUPPORT < ColorSupport.ANSI:
        return None
    if not _is_foreground(_TTY_OSTREAM) or not _is_foreground(_TTY_ISTREAM):
        # We're not a foreground process, we won't be able to fetch colors.
        return None
    if detect_ci():
        # We're in CI, we won't be able to fetch colors.
        return None
    if not _stream_is_tty(__stdin):
        # We don't want to query colors if our stdin is redirected: this is a sign
        # that this program runs in some sort of a pipeline, and multiple instances
        # of it might run at the same time. If this happens, several processes/threads
        # can interact with the same TTY, leading to garbled output.
        return None

    return _query_standard_colors(_TTY_OSTREAM, _TTY_ISTREAM)


def _find_tty():
    global _TTY_OSTREAM, _TTY_ISTREAM

    _TTY_OSTREAM = _TTY_ISTREAM = None

    closer = contextlib.ExitStack()
    try:
        if os.name == "nt":
            file_io_in = io._WindowsConsoleIO("CONIN$", "r")  # type: ignore
            tty_in = closer.enter_context(
                io.TextIOWrapper(file_io_in, encoding="utf-8")
            )
            file_io_out = io._WindowsConsoleIO("CONOUT$", "w")  # type: ignore
            tty_out = closer.enter_context(
                io.TextIOWrapper(file_io_out, encoding="utf-8")
            )
        else:
            fd = os.open("/dev/tty", os.O_RDWR | os.O_NOCTTY)
            file_io = io.FileIO(fd, "w+")
            file_io.name = "/dev/tty"
            tty_in = tty_out = closer.enter_context(io.TextIOWrapper(file_io))
    except (OSError, AttributeError):
        closer.close()
    except:
        closer.close()
        raise
    else:
        atexit.register(closer.close)
        _TTY_ISTREAM = tty_in
        _TTY_OSTREAM = tty_out
        return

    for stream in (__stderr, __stdout):
        if stream is not None and _ostream_is_tty(stream):
            _TTY_OSTREAM = stream
            break
    if __stdin is not None and _istream_is_tty(__stdin):
        _TTY_ISTREAM = __stdin


def _query_standard_colors(
    ostream: _t.TextIO, istream: _t.TextIO
) -> TerminalTheme | None:
    if "YUIO_DISABLE_OSC_QUERIES" in os.environ:
        return None

    query = "\x1b]10;?\x1b\\\x1b]11;?\x1b\\" + "".join(
        [f"\x1b]4;{i};?\x1b\\" for i in range(16)]
    )
    response = _query_term(ostream, istream, query)
    if not response:
        return None

    # Deal with foreground color.

    match = re.match(
        r"^\x1b]10;rgb:([0-9a-f]{2,4})/([0-9a-f]{2,4})/([0-9a-f]{2,4})(?:\x1b\\|\a)",
        response,
        re.IGNORECASE,
    )
    if match is None:  # pragma: no cover
        return None

    r, g, b = (int(v, 16) // 16 ** (len(v) - 2) for v in match.groups())
    foreground = yuio.color.ColorValue.from_rgb(r, g, b)

    response = response[match.end() :]

    # Deal with background color.

    match = re.match(
        r"^\x1b]11;rgb:([0-9a-f]{2,4})/([0-9a-f]{2,4})/([0-9a-f]{2,4})(?:\x1b\\|\a)",
        response,
        re.IGNORECASE,
    )
    if match is None:  # pragma: no cover
        return None

    r, g, b = (int(v, 16) // 16 ** (len(v) - 2) for v in match.groups())
    background = yuio.color.ColorValue.from_rgb(r, g, b)
    luma = (0.2627 * r + 0.6780 * g + 0.0593 * b) / 256

    if luma <= 0.2:
        lightness = Lightness.DARK
    elif luma >= 0.85:
        lightness = Lightness.LIGHT
    else:
        lightness = Lightness.UNKNOWN

    response = response[match.end() :]

    # Deal with other colors

    colors = {}

    while response:
        match = re.match(
            r"^\x1b]4;(\d+);rgb:([0-9a-f]{2,4})/([0-9a-f]{2,4})/([0-9a-f]{2,4})(?:\x1b\\|\a)",
            response,
            re.IGNORECASE,
        )
        if match is None:  # pragma: no cover
            return None

        c = int(match.group(1))
        r, g, b = (int(v, 16) // 16 ** (len(v) - 2) for v in match.groups()[1:])
        colors[c] = yuio.color.ColorValue.from_rgb(r, g, b)

        response = response[match.end() :]

    for k in range(8):
        if k not in colors:
            return None

    # return colors
    return TerminalTheme(
        background=background,
        foreground=foreground,
        black=colors[0],
        bright_black=colors.get(8 + 0, colors[0]),
        red=colors[1],
        bright_red=colors.get(8 + 1, colors[1]),
        green=colors[2],
        bright_green=colors.get(8 + 2, colors[2]),
        yellow=colors[3],
        bright_yellow=colors.get(8 + 3, colors[3]),
        blue=colors[4],
        bright_blue=colors.get(8 + 4, colors[4]),
        magenta=colors[5],
        bright_magenta=colors.get(8 + 5, colors[5]),
        cyan=colors[6],
        bright_cyan=colors.get(8 + 6, colors[6]),
        white=colors[7],
        bright_white=colors.get(8 + 7, colors[7]),
        lightness=lightness,
    )


def _query_term(ostream: _t.TextIO, istream: _t.TextIO, query: str) -> str | None:
    try:
        # Lock the keyboard.
        ostream.write("\x1b[2h")
        ostream.flush()

        with _enter_raw_mode(ostream, istream):
            _flush_input_buffer(istream)

            # It is important that we unlock keyboard before exiting `cbreak`,
            # hence the nested `try`.
            try:
                # Append a DA1 query, as virtually all terminals support it.
                ostream.write(query + "\x1b[c")
                ostream.flush()

                buf = _read_keycode(ostream, istream, timeout=0.250)
                if not buf.startswith("\x1b"):
                    # Not a terminal reply, probably user input.
                    return None

                # Read till we find a DA1 response.
                while not re.search(r"\x1b\[\?.*?c", buf):
                    buf += _read_keycode(ostream, istream, timeout=0.250)

                return buf[: buf.index("\x1b[?")]
            finally:
                _flush_input_buffer(istream)

                # Release the keyboard.
                ostream.write("\x1b[2i")
                ostream.flush()
    finally:
        # Release the keyboard.
        ostream.write("\x1b[2i")
        ostream.flush()


_COLOR_SETTINGS: dict[str, ColorSupport | bool] = {
    "1": True,
    "y": True,
    "yes": True,
    "true": True,
    "0": False,
    "n": False,
    "no": False,
    "false": False,
    "ansi": ColorSupport.ANSI,
    "ansi-256": ColorSupport.ANSI_256,
    "ansi256": ColorSupport.ANSI_256,
    "ansi_256": ColorSupport.ANSI_256,
    "ansi-true": ColorSupport.ANSI_TRUE,
    "ansitrue": ColorSupport.ANSI_TRUE,
    "ansi_true": ColorSupport.ANSI_TRUE,
}


def _parse_color_setting(value: str) -> ColorSupport | bool | None:
    return _COLOR_SETTINGS.get(value.casefold())


# `yuio.app` registers these same flags, so both must agree.
_COLOR_FLAG = "--color"
_NO_COLOR_FLAG = "--no-color"
_INTERACTIVE_FLAG = "--interactive"
_NO_INTERACTIVE_FLAG = "--no-interactive"


def _detect_explicit_color_settings() -> ColorSupport | bool | None:
    color_support = None

    if "FORCE_COLOR" in os.environ:
        color_support = True

    if "NO_COLOR" in os.environ or "FORCE_NO_COLOR" in os.environ:
        color_support = False

    # Can't use argparse: this runs before arguments are parsed.
    for arg in sys.argv[1:]:
        if arg == "--":
            break
        elif arg == _COLOR_FLAG:
            color_support = True
        elif arg == _NO_COLOR_FLAG:
            color_support = False
        elif arg.startswith(_COLOR_FLAG + "="):
            value = _parse_color_setting(arg.split("=", maxsplit=1)[1])
            if value is not None:
                color_support = value

    return color_support


_INTERACTIVE_SETTINGS: dict[str, bool] = {
    "1": True,
    "y": True,
    "yes": True,
    "true": True,
    "0": False,
    "n": False,
    "no": False,
    "false": False,
}


def _parse_interactive_setting(value: str) -> bool | None:
    return _INTERACTIVE_SETTINGS.get(value.casefold())


def _detect_explicit_interactive_setting() -> bool | None:
    interactive = None

    # Can't use argparse: this runs before arguments are parsed.
    for arg in sys.argv[1:]:
        if arg == "--":
            break
        elif arg == _INTERACTIVE_FLAG:
            interactive = True
        elif arg == _NO_INTERACTIVE_FLAG:
            interactive = False
        elif arg.startswith(_INTERACTIVE_FLAG + "="):
            value = _parse_interactive_setting(arg.split("=", maxsplit=1)[1])
            if value is not None:
                interactive = value

    return interactive


def _detect_color_support_from_env() -> ColorSupport:
    term = os.environ.get("TERM", "").lower()
    colorterm = os.environ.get("COLORTERM", "").lower()

    if detect_ci():
        return detect_ci_color_support()
    elif os.name == "nt":
        return ColorSupport.NONE
    elif colorterm in ("truecolor", "24bit") or term == "xterm-kitty":
        return ColorSupport.ANSI_TRUE
    elif colorterm in ("yes", "true") or "256color" in term or term == "screen":
        if os.name == "posix" and term == "xterm-256color" and shutil.which("wslinfo"):
            return ColorSupport.ANSI_TRUE
        else:
            return ColorSupport.ANSI_256
    elif "linux" in term or "color" in term or "ansi" in term or "xterm" in term:
        return ColorSupport.ANSI

    return ColorSupport.NONE


def _stream_is_tty(stream: _t.TextIO | None) -> bool:
    try:
        return stream is not None and stream.isatty()
    except Exception:  # pragma: no cover
        return False


def _istream_is_tty(stream: _t.TextIO | None) -> bool:
    try:
        return stream is not None and _stream_is_tty(stream) and stream.readable()
    except Exception:  # pragma: no cover
        return False


def _ostream_is_tty(stream: _t.TextIO | None) -> bool:
    try:
        return stream is not None and _stream_is_tty(stream) and stream.writable()
    except Exception:  # pragma: no cover
        return False


def _same_device(a: _t.TextIO, b: _t.TextIO) -> bool:
    if a is b:
        return True
    try:
        a_fd, b_fd = a.fileno(), b.fileno()
        if not isinstance(a_fd, int) or not isinstance(b_fd, int):
            # `TextIO.fileno` subclasses can return `None`.
            return False
        if not os.path.sameopenfile(a_fd, b_fd):
            return False
        a_stat = os.fstat(a_fd)
        if not (a_stat.st_dev or a_stat.st_ino):
            # Windows reports zero dev/ino for non-file handles, so `sameopenfile`
            # matches any two of them. Two consoles are the same device; two pipes
            # are not.
            return a.isatty() and b.isatty()
        return True
    except Exception:
        return False


@contextlib.contextmanager
def _with_input_modes(
    ostream: _t.TextIO,
    bracketed_paste: bool = False,
    modify_keyboard: bool = False,
):
    prologue = []
    if bracketed_paste:
        prologue.append("\x1b[?2004h")
    if modify_keyboard:
        prologue.append("\x1b[>1u")
    if prologue:
        ostream.write("".join(prologue))
        ostream.flush()
    try:
        yield
    finally:
        epilog = []
        if bracketed_paste:
            epilog.append("\x1b[?2004l")
        epilog.append("\x1b[<u")
        if epilog:
            ostream.write("".join(epilog))
            ostream.flush()


# Platform-specific code for working with terminals.
if os.name == "posix":
    import select
    import signal
    import termios
    import tty

    def _is_foreground(stream: _t.TextIO | None) -> bool:
        try:
            return stream is not None and os.getpgrp() == os.tcgetpgrp(stream.fileno())
        except Exception:  # pragma: no cover
            return False

    def _parent_of(pid: int) -> int:
        # The command name in parentheses can contain spaces, so count fields
        # from the last `)`. Raises without `/proc`.
        with open(f"/proc/{pid}/stat", "rb") as stat:
            return int(stat.read().rpartition(b")")[2].split()[1])

    def _may_stop_on(ostream: _t.TextIO) -> bool:
        # True if stopping on this terminal can be undone with `fg`: the terminal
        # is our controlling terminal, another process group holds it, and our
        # process group is not orphaned (an orphaned group discards SIGTSTP).
        # `tcgetpgrp` raises `ENOTTY` for a terminal that isn't ours.
        try:
            fd = ostream.fileno()
            pgrp = os.getpgrp()
            if os.tcgetpgrp(fd) == pgrp:
                return False
            sid = os.getsid(0)
            # Walk ancestors until one is outside our process group; it decides
            # whether the group is orphaned. The bound guards against loops.
            parent = os.getppid()
            for _ in range(64):
                if parent <= 0:
                    return False
                if os.getpgid(parent) != pgrp:
                    return os.getsid(parent) == sid
                parent = _parent_of(parent)
            return False
        except Exception:
            return False

    @contextlib.contextmanager
    def _enter_raw_mode(
        ostream: _t.TextIO,
        istream: _t.TextIO,
        bracketed_paste: bool = False,
        modify_keyboard: bool = False,
    ):
        prev_mode = termios.tcgetattr(istream)
        new_mode = prev_mode.copy()
        new_mode[tty.LFLAG] &= ~(
            termios.ECHO  # Don't print back what user types.
            | termios.ICANON  # Disable line editing.
            | termios.ISIG  # Disable signals on C-c and C-z.
        )
        new_mode[tty.CC] = new_mode[tty.CC].copy()
        new_mode[tty.CC][termios.VMIN] = 1
        new_mode[tty.CC][termios.VTIME] = 0
        termios.tcsetattr(istream, termios.TCSAFLUSH, new_mode)

        try:
            with _with_input_modes(ostream, bracketed_paste, modify_keyboard):
                yield
        finally:
            termios.tcsetattr(istream, termios.TCSAFLUSH, prev_mode)

    def _read_keycode(
        ostream: _t.TextIO, istream: _t.TextIO, timeout: float = 0
    ) -> str:
        if timeout and not bool(select.select([istream], [], [], timeout)[0]):
            raise TimeoutError()
        key = os.read(istream.fileno(), 128)
        while bool(select.select([istream], [], [], 0)[0]):
            key += os.read(istream.fileno(), 128)

        return key.decode(istream.encoding, errors="replace")

    def _flush_input_buffer(istream: _t.TextIO):
        try:
            termios.tcflush(istream.fileno(), termios.TCIFLUSH)
        except (OSError, ValueError, termios.error):
            pass

    def _enable_vt_processing() -> bool:
        return False  # This is a windows functionality

    def _pause():
        os.kill(os.getpid(), signal.SIGTSTP)

elif os.name == "nt":
    import ctypes
    import ctypes.wintypes
    import msvcrt

    _FlushConsoleInputBuffer = ctypes.windll.kernel32.FlushConsoleInputBuffer
    _FlushConsoleInputBuffer.argtypes = [ctypes.wintypes.HANDLE]
    _FlushConsoleInputBuffer.restype = ctypes.wintypes.BOOL

    _GetConsoleMode = ctypes.windll.kernel32.GetConsoleMode
    _GetConsoleMode.argtypes = [ctypes.wintypes.HANDLE, ctypes.wintypes.LPDWORD]
    _GetConsoleMode.restype = ctypes.wintypes.BOOL

    _SetConsoleMode = ctypes.windll.kernel32.SetConsoleMode
    _SetConsoleMode.argtypes = [ctypes.wintypes.HANDLE, ctypes.wintypes.DWORD]
    _SetConsoleMode.restype = ctypes.wintypes.BOOL

    _GetConsoleWindow = ctypes.windll.kernel32.GetConsoleWindow
    _GetConsoleWindow.argtypes = []
    _GetConsoleWindow.restype = ctypes.wintypes.HWND

    _IsWindowVisible = ctypes.windll.user32.IsWindowVisible
    _IsWindowVisible.argtypes = [ctypes.wintypes.HWND]
    _SetConsoleMode.restype = ctypes.wintypes.BOOL

    _ReadConsoleW = ctypes.windll.kernel32.ReadConsoleW
    _ReadConsoleW.argtypes = [
        ctypes.wintypes.HANDLE,
        ctypes.wintypes.LPVOID,
        ctypes.wintypes.DWORD,
        ctypes.wintypes.LPDWORD,
        ctypes.wintypes.LPVOID,
    ]
    _ReadConsoleW.restype = ctypes.wintypes.BOOL

    _ENABLE_PROCESSED_OUTPUT = 0x0001
    _ENABLE_WRAP_AT_EOL_OUTPUT = 0x0002
    _ENABLE_VIRTUAL_TERMINAL_PROCESSING = 0x0004
    _ENABLE_VIRTUAL_TERMINAL_INPUT = 0x0200

    _ISTREAM_HANDLE = None

    def _is_foreground(stream: _t.TextIO | None) -> bool:
        window = _GetConsoleWindow()
        if not window:
            return False
        return _IsWindowVisible(window)

    def _may_stop_on(ostream: _t.TextIO) -> bool:
        # No job control on Windows.
        return False

    @contextlib.contextmanager
    def _enter_raw_mode(
        ostream: _t.TextIO,
        istream: _t.TextIO,
        bracketed_paste: bool = False,
        modify_keyboard: bool = False,
    ):
        global _ISTREAM_HANDLE

        if _ISTREAM_HANDLE is None:
            _prepare_tty()
            if _TTY_ISTREAM is None:
                raise RuntimeError(
                    "can't enter raw mode: no controlling terminal input"
                )
            _ISTREAM_HANDLE = msvcrt.get_osfhandle(_TTY_ISTREAM.fileno())

        mode = ctypes.wintypes.DWORD()
        success = _GetConsoleMode(_ISTREAM_HANDLE, ctypes.byref(mode))
        if not success:
            raise ctypes.WinError()
        success = _SetConsoleMode(_ISTREAM_HANDLE, _ENABLE_VIRTUAL_TERMINAL_INPUT)
        if not success:
            raise ctypes.WinError()

        try:
            with _with_input_modes(ostream, bracketed_paste, modify_keyboard):
                yield
        finally:
            success = _SetConsoleMode(_ISTREAM_HANDLE, mode)
            if not success:
                raise ctypes.WinError()

    def _read_keycode(
        ostream: _t.TextIO, istream: _t.TextIO, timeout: float = 0
    ) -> str:
        assert _ISTREAM_HANDLE is not None

        CHAR16 = ctypes.wintypes.WCHAR * 16

        n_read = ctypes.wintypes.DWORD()
        buffer = CHAR16()

        success = _ReadConsoleW(
            _ISTREAM_HANDLE,
            ctypes.byref(buffer),
            16,
            ctypes.byref(n_read),
            0,
        )
        if not success:
            raise ctypes.WinError()

        return buffer.value

    def _flush_input_buffer(istream: _t.TextIO):
        try:
            handle = msvcrt.get_osfhandle(istream.fileno())
            success = _FlushConsoleInputBuffer(handle)
            if not success:
                raise ctypes.WinError()
        except (OSError, ValueError):
            pass

    def _enable_vt_processing() -> bool:
        global _VT_PROCESSING_PERFORMED, _VT_PROCESSING

        if _VT_PROCESSING_PERFORMED:
            return _VT_PROCESSING

        _prepare_tty()

        with _LOCK:
            if _VT_PROCESSING_PERFORMED:
                return _VT_PROCESSING

            _VT_PROCESSING = _TTY_OSTREAM is not None and _set_console_vt_mode(
                _TTY_OSTREAM
            )
            _VT_PROCESSING_PERFORMED = True
            return _VT_PROCESSING

    def _set_console_vt_mode(ostream: _t.TextIO) -> bool:
        try:
            version = sys.getwindowsversion()
            if version.major < 10 or version.build < 14931:
                return False

            handle = msvcrt.get_osfhandle(ostream.fileno())
            return bool(
                _SetConsoleMode(
                    handle,
                    _ENABLE_PROCESSED_OUTPUT
                    | _ENABLE_WRAP_AT_EOL_OUTPUT
                    | _ENABLE_VIRTUAL_TERMINAL_PROCESSING,
                )
            )
        except Exception:  # pragma: no cover
            return False

    def _pause():
        pass

else:  # pragma: no cover

    def _is_foreground(stream: _t.TextIO | None) -> bool:
        return False

    def _may_stop_on(ostream: _t.TextIO) -> bool:
        return False

    @contextlib.contextmanager
    def _enter_raw_mode(
        ostream: _t.TextIO,
        istream: _t.TextIO,
        bracketed_paste: bool = False,
        modify_keyboard: bool = False,
    ):
        raise OSError("not supported")
        yield

    def _read_keycode(
        ostream: _t.TextIO, istream: _t.TextIO, timeout: float = 0
    ) -> str:
        raise OSError("not supported")

    def _flush_input_buffer(istream: _t.TextIO):
        raise OSError("not supported")

    def _enable_vt_processing() -> bool:
        raise OSError("not supported")

    def _pause():
        raise OSError("not supported")
