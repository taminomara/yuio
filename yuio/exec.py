# Yuio project, MIT license.
#
# https://github.com/taminomara/yuio/
#
# You're free to copy this file to your project and edit it for your needs,
# just keep this copyright line please :3

"""
This module provides helpers to run subprocesses and get their output.

It handles subprocess' stderr and stdout in a way that doesn't break
loggers from :mod:`yuio.io`.

.. tip::

    When running a subprocess inside a :class:`yuio.io.LogTask`, pass the
    task's channel as a handler to stream the subprocess' output straight
    into the task's rolling log pane::

        with yuio.io.LogTask("Building") as task:
            yuio.exec.exec(
                "make",
                "build",
                stdout=task.channel.info,
                stderr=task.channel.warning,
            )

.. autofunction:: exec

.. autoclass:: ExecResult

.. autoclass:: ExecError


Helpers
-------

.. type:: Handler
    :canonical: typing.Callable[..., None] | yuio.io.MessageChannelBase | logging.Logger | logging.LoggerAdapter[typing.Any] | str

    Anything that can receive a line of subprocess output.

    Handlers are invoked with the same calling convention as :mod:`logging` and
    :class:`~yuio.io.MessageChannelBase`: ``handler(msg, *args)``, where the framework
    passes the line as a format argument so it is never interpreted as a color
    tag or ``%``-style format specifier. See :func:`exec` for resolution rules.

    A bare ``Callable[[str], None]`` does not fit this protocol; wrap it with
    :func:`as_line_handler` to forward to a simple line-consuming callable.

.. autofunction:: with_prefix

.. autofunction:: as_line_handler

"""

from __future__ import annotations

import contextlib
import dataclasses
import logging
import os
import pathlib
import select
import selectors
import subprocess
import threading

import yuio._typing_ext as _tx
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import yuio.io

    import typing_extensions as _t
else:
    from yuio import _typing as _t

import yuio

__all__ = [
    "ExecError",
    "ExecResult",
    "Handler",
    "as_line_handler",
    "exec",
    "with_prefix",
]

_logger = logging.getLogger(__name__)


T = _t.TypeVar("T", str, bytes)


Handler: _t.TypeAlias = (
    _t.Callable[..., None]
    | "yuio.io.MessageChannelBase"  # noqa: TC010
    | logging.Logger
    | "logging.LoggerAdapter[_t.Any]"  # noqa: TC010
    | str
)
"""Anything that can receive a line of subprocess output.

Handlers are invoked with the same calling convention as :mod:`logging` and
:class:`~yuio.io.MessageChannelBase`: ``handler(msg, *args)``, where the framework
passes the line as a format argument so it is never interpreted as a color
tag or ``%``-style format specifier. See :func:`exec` for resolution rules.

A bare ``Callable[[str], None]`` does not fit this protocol; wrap it with
:func:`as_line_handler` to forward to a simple line-consuming callable.

"""


def _resolve_handler(handler: Handler) -> _t.Callable[..., None]:
    """Canonicalize a :data:`Handler` to a printf-style callable.

    * :class:`str` resolves to :func:`logging.getLogger(name).debug <logging.Logger.debug>`.
    * :class:`logging.Logger` / :class:`~logging.LoggerAdapter` resolves to its ``.debug``.
    * :class:`~yuio.io.MessageChannelBase` resolves to its ``.info``.
    * Any other callable is returned as-is and must accept ``(msg, *args)``.

    """

    import yuio.io

    if isinstance(handler, str):
        handler = logging.getLogger(handler)
    if isinstance(handler, yuio.io.MessageChannelBase):
        return handler.info
    if isinstance(handler, (logging.Logger, logging.LoggerAdapter)):
        return handler.debug
    if callable(handler):
        return handler
    raise TypeError(
        f"unsupported handler type {type(handler).__name__!r}; "
        "expected callable, MessageChannelBase, Logger, LoggerAdapter, or logger name"
    )


def as_line_handler(
    sink: _t.Callable[[str], None],
) -> _t.Callable[..., None]:
    """Adapt a ``(line: str) -> None`` callable into a :data:`Handler`.

    The returned callable accepts ``(msg, *args)`` and forwards
    ``msg % args`` (or ``msg`` if there are no args) to `sink`.

    Use this to wire bare line-consuming callables such as
    :meth:`list.append` or :func:`print` into :func:`exec`::

        seen: list[str] = []
        yuio.exec.exec(
            "make",
            "build",
            stdout=yuio.exec.as_line_handler(seen.append),
        )

    """

    def wrapped(msg: str, *args: _t.Any) -> None:
        sink(msg % args if args else msg)

    return wrapped


def with_prefix(handler: Handler, prefix: str = "-> ") -> _t.Callable[..., None]:
    """Return a handler that forwards each line with a prefix.

    `handler` is canonicalized via the same rules as the `stdout`/`stderr`
    arguments of :func:`exec`. The returned handler prepends `prefix`
    to the format string before forwarding ``(prefix + msg, *args)``.

    """

    resolved = _resolve_handler(handler)

    def wrapped(msg: str, *args: _t.Any) -> None:
        resolved((prefix.replace("%", "%%") if args else prefix) + msg, *args)

    return wrapped


@_t.final
@dataclasses.dataclass
class ExecResult(_t.Generic[T]):
    """Result of a captured :func:`exec` call.

    .. py:attribute:: stdout
        :type: str | bytes

        Captured standard output.

    .. py:attribute:: stderr
        :type: str | bytes

        Captured standard error.

    """

    stdout: T
    stderr: T


@_tx.open
class ExecError(subprocess.CalledProcessError):
    """
    Raised when executed command returns a non-zero status.

    .. py:data:: returncode
        :type: int

        Return code of the called command.

    .. py:data:: cmd
        :type: tuple[str | pathlib.Path, ...]

        Initial `args` passed to the :func:`exec`.

    .. py:data:: output
                 stdout
        :type: str | bytes | None

        Captured stdout.

    .. py:data:: stderr
        :type: str | bytes | None

        Captured stderr.

    """

    @_t.override
    def __str__(self) -> str:
        res = super().__str__()
        if stderr := getattr(self, "stderr", None):
            if isinstance(stderr, bytes):
                stderr = stderr.decode(errors="replace")
            res += "\n\nStderr:\n" + stderr
        return res


class _StreamReader:
    """Accumulate raw chunks and dispatch decoded lines to handlers.

    Used by both selector- and thread-based IO loops.

    """

    def __init__(
        self,
        capture: list[_t.Any],
        handlers: list[_t.Callable[..., None]],
    ) -> None:
        self._capture = capture
        self._handlers = handlers
        self._buffer = ""

    def feed(self, chunk: str | bytes) -> None:
        self._capture.append(chunk)
        if not self._handlers:
            return
        if isinstance(chunk, bytes):
            chunk = chunk.decode(errors="replace")
        self._buffer += chunk
        while "\n" in self._buffer:
            line, self._buffer = self._buffer.split("\n", 1)
            self._dispatch(line.rstrip("\r"))

    def close(self) -> None:
        if self._buffer:
            self._dispatch(self._buffer)
            self._buffer = ""

    def _dispatch(self, line: str) -> None:
        for handler in self._handlers:
            handler("%s", line)


def _normalize_handlers(
    value: Handler | _t.Iterable[Handler] | None,
) -> list[_t.Callable[..., None]]:
    if value is None:
        return []
    # Strings and message channels are iterable-ish in spirit but should be
    # treated as a single handler. Anything callable is also a single handler.
    import yuio.io

    if isinstance(
        value, (str, yuio.io.MessageChannelBase, logging.Logger, logging.LoggerAdapter)
    ):
        return [_resolve_handler(value)]
    if callable(value):
        return [_resolve_handler(value)]  # ty: ignore[invalid-argument-type]
    return [_resolve_handler(h) for h in value]


@_t.overload
def exec(
    *args: str | pathlib.Path,
    cwd: str | pathlib.Path | None = None,
    env: dict[str, str] | None = None,
    input: str | None = None,
    capture_io: _t.Literal[True] = True,
    stdout: Handler | _t.Iterable[Handler] | None = None,
    stderr: Handler | _t.Iterable[Handler] | None | yuio.Missing = yuio.MISSING,
    text: _t.Literal[True] = True,
) -> ExecResult[str]: ...
@_t.overload
def exec(
    *args: str | pathlib.Path,
    cwd: str | pathlib.Path | None = None,
    env: dict[str, str] | None = None,
    input: bytes | None = None,
    capture_io: _t.Literal[True] = True,
    stdout: Handler | _t.Iterable[Handler] | None = None,
    stderr: Handler | _t.Iterable[Handler] | None | yuio.Missing = yuio.MISSING,
    text: _t.Literal[False],
) -> ExecResult[bytes]: ...
@_t.overload
def exec(
    *args: str | pathlib.Path,
    cwd: str | pathlib.Path | None = None,
    env: dict[str, str] | None = None,
    input: str | bytes | None = None,
    capture_io: _t.Literal[False],
    text: bool = True,
) -> None: ...
def exec(
    *args: str | pathlib.Path,
    cwd: str | pathlib.Path | None = None,
    env: dict[str, str] | None = None,
    input: str | bytes | None = None,
    capture_io: bool = True,
    stdout: Handler | _t.Iterable[Handler] | None = None,
    stderr: (Handler | _t.Iterable[Handler] | None | yuio.Missing) = yuio.MISSING,
    text: bool = True,
) -> ExecResult[str] | ExecResult[bytes] | None:
    """Run an executable and return its captured output.

    :param args:
        command arguments.
    :param cwd:
        set the current directory before the command is executed.
    :param env:
        define the environment variables for the command.
    :param input:
        data sent to the process' stdin. If `text` is :data:`False`, this
        must be :class:`bytes`; otherwise it must be a :class:`str`.
    :param capture_io:
        if :data:`False`, the child process inherits the controlling terminal
        (suspending yuio output for the duration). `stdout`/`stderr` handler
        arguments must not be passed in this mode, and this function returns
        :data:`None` instead of an :class:`ExecResult`.
    :param stdout:
        per-line handler (or list of handlers) that receives the process'
        decoded stdout in addition to capture. ``None`` means capture only,
        no forwarding. See :data:`Handler` for accepted types.
    :param stderr:
        per-line handler (or list of handlers) for stderr. Defaults to forwarding
        each line to the ``yuio.exec`` logger at :data:`logging.DEBUG`,
        prefixed with ``"-> "`` (use :func:`with_prefix` to recover this
        decoration on a custom handler).
    :param text:
        when :data:`False`, the captured stdout and stderr in the returned
        :class:`ExecResult` are :class:`bytes` rather than :class:`str`.
        Forwarding handlers always receive :class:`str`.
    :returns:
        an :class:`ExecResult` containing both captured streams, or :data:`None`
        when `capture_io` is :data:`False`.
    :raises ExecError:
        when the command exits non-zero.
    :raises OSError:
        when the command can't be started.

    """

    if not capture_io:
        for name, param in (("stdout", stdout), ("stderr", stderr)):
            if param is not None and param is not yuio.MISSING:
                raise ValueError(
                    f"{name} handler can't be specified when capture_io is False"
                )

    if stderr is yuio.MISSING:
        stderr_handlers = [with_prefix(_logger)]
    else:
        stderr_handlers = _normalize_handlers(stderr)
    stdout_handlers = _normalize_handlers(stdout)

    _logger.debug(" ".join(map(str, args)))

    with contextlib.ExitStack() as s:
        if not capture_io:
            from yuio.io import SuspendOutput as _SuspendOutput

            s.enter_context(_SuspendOutput())

        process = s.enter_context(
            subprocess.Popen(
                args,
                cwd=cwd,
                env=env,
                stdout=subprocess.PIPE if capture_io else None,
                stderr=subprocess.PIPE if capture_io else None,
                text=text,
                stdin=(
                    (subprocess.DEVNULL if input is None else subprocess.PIPE)
                    if capture_io
                    else None
                ),
            )
        )

        if not capture_io:
            _process_io_nocap(process, input)
            process.wait()
            if process.returncode != 0:
                raise ExecError(process.returncode, args)
            return None

        stdout_chunks: list[_t.Any] = []
        stderr_chunks: list[_t.Any] = []
        stdout_reader = _StreamReader(stdout_chunks, stdout_handlers)
        stderr_reader = _StreamReader(stderr_chunks, stderr_handlers)

        if os.name == "nt":
            _process_io_threads(process, input, stdout_reader, stderr_reader)
        else:
            _process_io_selectors(process, input, stdout_reader, stderr_reader)

        process.wait()

        if text:
            stdout_str: _t.Any = "".join(stdout_chunks)
            stderr_str: _t.Any = "".join(stderr_chunks)
        else:
            stdout_str = b"".join(stdout_chunks)
            stderr_str = b"".join(stderr_chunks)

        if process.returncode != 0:
            raise ExecError(
                process.returncode, args, output=stdout_str, stderr=stderr_str
            )

        return ExecResult(stdout=stdout_str, stderr=stderr_str)


def _process_io_threads(
    process: subprocess.Popen[_t.Any],
    input: str | bytes | None,
    stdout_reader: _StreamReader,
    stderr_reader: _StreamReader,
) -> None:
    def pump(fh: _t.IO[_t.Any], reader: _StreamReader) -> None:
        while True:
            text = fh.read()
            if not text:
                fh.close()
                reader.close()
                return
            reader.feed(text)

    assert process.stdout
    stdout_thread = threading.Thread(
        target=pump,
        args=(process.stdout, stdout_reader),
        name="yuio stdout handler for sub-process",
    )
    stdout_thread.daemon = True
    stdout_thread.start()

    assert process.stderr
    stderr_thread = threading.Thread(
        target=pump,
        args=(process.stderr, stderr_reader),
        name="yuio stderr handler for sub-process",
    )
    stderr_thread.daemon = True
    stderr_thread.start()

    if input is not None:
        assert process.stdin is not None
        try:
            process.stdin.write(input)
            process.stdin.flush()
        except BrokenPipeError:
            pass
        process.stdin.close()

    stdout_thread.join()
    stderr_thread.join()


# From subprocess implementation: "poll/select have the advantage of not requiring
# any extra file descriptor, contrarily to epoll/kqueue (also, they require a single
# syscall)."
if hasattr(selectors, "PollSelector"):
    _Selector = selectors.PollSelector
else:
    _Selector = selectors.SelectSelector


def _process_io_selectors(
    process: subprocess.Popen[_t.Any],
    input: str | bytes | None,
    stdout_reader: _StreamReader,
    stderr_reader: _StreamReader,
) -> None:
    assert process.stdout
    assert process.stderr

    if input is not None:
        assert process.stdin
        if process.text_mode:  # type: ignore
            input = input.encode(process.stdin.encoding, process.stdin.errors)  # type: ignore
        input_data = memoryview(input)  # type: ignore
    else:
        input_data = None

    def read_stream(
        reader: _StreamReader,
        selector: selectors.BaseSelector,
        fd: int,
        fh: _t.IO[_t.Any],
    ) -> None:
        chunk = os.read(fd, 32 * 1024)
        # subprocess.Popen with text=True returns text-mode file objects, but
        # os.read on the raw fd always returns bytes. Decode only if the
        # process is in text mode and the chunk is non-empty.
        if not chunk:
            selector.unregister(fd)
            fh.close()
            reader.close()
            return
        if process.text_mode:  # type: ignore
            decoded = (
                chunk.decode(fh.encoding, fh.errors)  # type: ignore[attr-defined]  # ty: ignore[missing-attribute]
                .replace("\r\n", "\n")
                .replace("\r", "\n")
            )
            reader.feed(decoded)
        else:
            reader.feed(chunk)

    index = 0

    def write_stdin(
        selector: selectors.BaseSelector, fd: int, fh: _t.IO[_t.Any]
    ) -> None:
        nonlocal index
        assert input_data is not None
        try:
            index += os.write(fd, input_data[index : index + select.PIPE_BUF])
        except BrokenPipeError:
            selector.unregister(fd)
            fh.close()
            return
        if index >= len(input_data):
            selector.unregister(fd)
            fh.close()

    with _Selector() as selector:
        selector.register(
            process.stderr,
            selectors.EVENT_READ,
            lambda sel, fd, fh: read_stream(stderr_reader, sel, fd, fh),
        )
        selector.register(
            process.stdout,
            selectors.EVENT_READ,
            lambda sel, fd, fh: read_stream(stdout_reader, sel, fd, fh),
        )
        if process.stdin is not None:
            selector.register(process.stdin, selectors.EVENT_WRITE, write_stdin)
            try:
                process.stdin.flush()
            except BrokenPipeError:
                pass

        while selector.get_map():
            for key, _ in selector.select():
                key.data(selector, key.fd, key.fileobj)

    if process.stdin is not None:
        assert process.stdin.closed


def _process_io_nocap(
    process: subprocess.Popen[_t.Any],
    input: str | bytes | None,
) -> None:
    if input is not None:
        assert process.stdin is not None
        try:
            process.stdin.write(input)
            process.stdin.flush()
        except BrokenPipeError:
            pass
        process.stdin.close()
