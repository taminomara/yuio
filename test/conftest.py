from __future__ import annotations

import contextlib
import dataclasses
import enum
import io
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import textwrap
import traceback
from dataclasses import dataclass

import pytest

import yuio
import yuio.color
import yuio.io
import yuio.string
import yuio.term
import yuio.theme
import yuio.widget

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import typing_extensions as _t
else:
    from yuio import _typing as _t


T = _t.TypeVar("T")
W = _t.TypeVar("W", bound=yuio.widget.Widget[object])


def _slot_rules(
    rules: _t.Mapping[str, object], /
) -> dict[str, list[yuio.theme.SlotValue[_t.Any, _t.Any]]]:
    slot_rules: dict[str, list[yuio.theme.SlotValue[_t.Any, _t.Any]]] = {}
    for selector, value in rules.items():
        declarations = value if isinstance(value, (list, tuple)) else (value,)
        slots = [
            declaration
            for declaration in declarations
            if isinstance(declaration, yuio.theme.SlotValue)
        ]
        if slots:
            slot_rules[selector] = slots
    return slot_rules


def _merge_rules(*tables: _t.Mapping[str, object]) -> dict[str, list[object]]:
    merged: dict[str, list[object]] = {}
    for table in tables:
        for selector, value in table.items():
            declarations = value if isinstance(value, (list, tuple)) else (value,)
            slots = [
                declaration.slot
                for declaration in declarations
                if isinstance(declaration, yuio.theme.SlotValue)
            ]
            # Yuio warns about a rule that sets a slot twice.
            kept = [
                declaration
                for declaration in merged.get(selector, [])
                if not isinstance(declaration, yuio.theme.SlotValue)
                or declaration.slot not in slots
            ]
            merged[selector] = [*kept, *declarations]
    return merged


class TestTheme(yuio.theme.Theme):
    rules = _merge_rules(
        _slot_rules(yuio.theme.DefaultTheme.rules),
        {
            "hr": "magenta",
            "doc marker": "magenta",
            "doc heading": "bold",
            "doc heading > marker": yuio.color.Color(bold=False),
            "doc break": "magenta",
            "cli-error help heading": "bold",
            "msg[tag=info]": "cyan",
            "msg[tag=warning]": "yellow",
            "msg[tag=error]": "red",
            "msg[tag=success]": "green",
            "msg[tag=failure]": "bold red",
            "msg > marker": "magenta",
            "msg[tag=failure] > marker": yuio.color.Color(bold=False),
            "question": "blue",
            **{f"heading[level={level}]": "bold" for level in range(1, 7)},
            "heading > marker": [yuio.color.Color(bold=False), "magenta"],
            "question > marker": "magenta",
            "question > msg[tag=error]": "regular red",
            "question > msg[tag=error] > marker": "magenta",
            "question details": "regular muted",
            "question default": "code",
            "question answer": "code",
            "input error": "bold red",
            "task[status=running]": yuio.theme.SPINNER("⣿", ascii="#"),
        },
    )
    progress_bar_width = 5
    colors = {
        "code": "magenta",
        "note": "cyan",
        "path": "code",
        "flag": "note",
        "bold": yuio.color.Color.STYLE_BOLD,
        "b": "bold",
        "dim": yuio.color.Color.STYLE_DIM,
        "d": "dim",
        "italic": yuio.color.Color.STYLE_ITALIC,
        "i": "italic",
        "underline": yuio.color.Color.STYLE_UNDERLINE,
        "u": "underline",
        "inverse": yuio.color.Color.STYLE_INVERSE,
        "regular": yuio.color.Color.STYLE_NORMAL,
        "normal": yuio.color.Color.FORE_NORMAL,
        "muted": yuio.color.Color.FORE_NORMAL_DIM,
        "black": yuio.color.Color.FORE_BLACK,
        "red": yuio.color.Color.FORE_RED,
        "green": yuio.color.Color.FORE_GREEN,
        "yellow": yuio.color.Color.FORE_YELLOW,
        "blue": yuio.color.Color.FORE_BLUE,
        "magenta": yuio.color.Color.FORE_MAGENTA,
        "cyan": yuio.color.Color.FORE_CYAN,
        "white": yuio.color.Color.FORE_WHITE,
    }


# Arguments that no way to open a scope accepts.
BAD_SCOPES = [
    pytest.param(scopes, attrs, error, id=repr((*scopes, attrs)))
    for scopes, attrs, error in [
        (["Box"], {}, ValueError),
        ([""], {}, ValueError),
        (["a box"], {}, ValueError),
        (["menu/question"], {}, ValueError),
        (["box[kind=a]"], {}, ValueError),
        (["box"], {"Kind": "a"}, ValueError),
        ([("box", {"Kind": "a"})], {}, ValueError),
        (["box"], {"kind": True}, TypeError),
        ([("box", {"kind": True})], {}, TypeError),
        ([None], {}, TypeError),
        ([], {"kind": "a"}, TypeError),
        ([yuio.color.Color.FORE_RED], {"kind": "a"}, TypeError),
        ([("box", {})], {"kind": "a"}, TypeError),
    ]
]


_WIDTH = 20
_HEIGHT = 5


@pytest.fixture
def width() -> int:
    return _WIDTH


@pytest.fixture
def height() -> int:
    return _HEIGHT


@pytest.fixture
def term_device() -> _t.Iterator[int]:
    # One descriptor for both sides of the mocked terminal, so `same_device` can
    # stat them. A file, not a pipe: Windows zeroes a pipe's device and inode.
    with tempfile.TemporaryFile() as file:
        yield file.fileno()


@pytest.fixture
def ostream(term_device: int) -> io.StringIO:
    return _MockedOStream(device=term_device)


@pytest.fixture
def stderr() -> io.StringIO:
    return _MockedOStream()


@pytest.fixture
def stdout() -> io.StringIO:
    return _MockedOStream()


@pytest.fixture
def istream(term_device: int) -> _t.TextIO:
    return _MockedIStream(device=term_device)


@pytest.fixture
def merged_ostreams(tmp_path: pathlib.Path) -> _t.Iterator[MergedOStreams]:
    merged_path = tmp_path / "merged"
    # Line-buffered: the handles share an offset but buffer separately.
    with (
        open(merged_path, "w", encoding="utf-8", buffering=1) as first,
        os.fdopen(os.dup(first.fileno()), "w", encoding="utf-8", buffering=1) as second,
        open(tmp_path / "other", "w", encoding="utf-8", buffering=1) as other,
    ):
        yield MergedOStreams(first, second, other, merged_path)


@pytest.fixture
def theme() -> yuio.theme.Theme:
    return TestTheme()


def make_term(
    ostream: _t.TextIO, istream: _t.TextIO, **overrides: _t.Any
) -> yuio.term.InteractiveTerm:
    # A full-featured terminal unless `overrides` says otherwise.
    kwargs: dict[str, _t.Any] = {
        "color_support": yuio.term.ColorSupport.ANSI_TRUE,
        "ostream_is_tty": True,
        "istream_is_tty": True,
        "is_same_device": True,
        "is_unicode": True,
    }
    kwargs.update(overrides)
    return yuio.term.InteractiveTerm(ostream, istream, **kwargs)


@pytest.fixture
def term(ostream: io.StringIO, istream: _t.TextIO) -> yuio.term.InteractiveTerm:
    return make_term(ostream, istream)


def make_palette(
    lightness: yuio.term.Lightness = yuio.term.Lightness.DARK,
) -> yuio.term.TerminalPalette:
    return yuio.term.TerminalPalette(
        background=yuio.color.ColorValue.from_hex("#00240A"),
        foreground=yuio.color.ColorValue.from_hex("#FFCFCF"),
        black=yuio.color.ColorValue.from_hex("#000000"),
        bright_black=yuio.color.ColorValue.from_hex("#000000"),
        red=yuio.color.ColorValue.from_hex("#FF0000"),
        bright_red=yuio.color.ColorValue.from_hex("#FF0000"),
        green=yuio.color.ColorValue.from_hex("#00FF00"),
        bright_green=yuio.color.ColorValue.from_hex("#00FF00"),
        yellow=yuio.color.ColorValue.from_hex("#FFFF00"),
        bright_yellow=yuio.color.ColorValue.from_hex("#FFFF00"),
        blue=yuio.color.ColorValue.from_hex("#0000FF"),
        bright_blue=yuio.color.ColorValue.from_hex("#0000FF"),
        magenta=yuio.color.ColorValue.from_hex("#FF00FF"),
        bright_magenta=yuio.color.ColorValue.from_hex("#FF00FF"),
        cyan=yuio.color.ColorValue.from_hex("#00FFFF"),
        bright_cyan=yuio.color.ColorValue.from_hex("#00FFFF"),
        white=yuio.color.ColorValue.from_hex("#FFFFFF"),
        bright_white=yuio.color.ColorValue.from_hex("#FFFFFF"),
        lightness=lightness,
    )


def terminal_kinds() -> dict[
    str, tuple[yuio.term.ColorSupport, yuio.term.TerminalPalette | None]
]:
    dark = make_palette()
    light = dataclasses.replace(
        dark,
        background=yuio.color.ColorValue.from_hex("#FFCFCF"),
        foreground=yuio.color.ColorValue.from_hex("#00240A"),
        lightness=yuio.term.Lightness.LIGHT,
    )
    unknown = make_palette(lightness=yuio.term.Lightness.UNKNOWN)
    c256 = yuio.term.ColorSupport.ANSI_256
    true = yuio.term.ColorSupport.ANSI_TRUE
    return {
        "no-palette": (true, None),
        "256-dark": (c256, dark),
        "256-light": (c256, light),
        "256-unknown": (c256, unknown),
        "true-dark": (true, dark),
        "true-light": (true, light),
        "true-unknown": (true, unknown),
    }


def color_at(text: yuio.string.ColorizedString, needle: str, nth: int = 0) -> str:
    plain = ""
    colors: list[yuio.color.Color] = []
    color = yuio.color.Color.NONE
    for part in text:
        if isinstance(part, yuio.color.Color):
            color = part
        elif isinstance(part, str):
            plain += part
            colors += [color] * len(part)
    pos = -1
    for _ in range(nth + 1):
        pos = plain.index(needle, pos + 1)
    return colors[pos].as_code(yuio.color.ColorSupport.ANSI_TRUE)


def colored_ctx(theme: yuio.theme.Theme | None = None) -> yuio.string.ReprContext:
    ctx = yuio.string.ReprContext.make_dummy(
        theme=yuio.theme.DefaultTheme() if theme is None else theme,
        color_support=yuio.term.ColorSupport.ANSI_TRUE,
    )
    ctx.width = 80
    return ctx


@pytest.fixture
def rc(
    term: yuio.term.InteractiveTerm, theme: yuio.theme.Theme, width: int, height: int
) -> yuio.widget.RenderContext:
    rc = yuio.widget.RenderContext(term, theme)
    rc._override_wh = (width, height)
    rc.prepare()
    return rc


@pytest.fixture
def ctx(
    term: yuio.term.InteractiveTerm, theme: yuio.theme.Theme, width: int
) -> yuio.string.ReprContext:
    return yuio.string.ReprContext(
        term=term,
        theme=theme,
        width=width,
    )


@pytest.fixture
def io_mocker_factory(
    term: yuio.term.InteractiveTerm,
    theme: yuio.theme.Theme,
    width: int,
    height: int,
) -> _t.Callable[[], IOMocker]:
    def factory():
        return IOMocker(term, theme, width, height)

    return factory


@pytest.fixture
def io_mocker(io_mocker_factory) -> IOMocker:
    return io_mocker_factory()


@pytest.fixture
def widget_checker_factory(
    term: yuio.term.InteractiveTerm,
    theme: yuio.theme.Theme,
    width: int,
    height: int,
) -> _t.Callable[[], WidgetChecker[yuio.widget.Widget[object]]]:
    def factory():
        return WidgetChecker[yuio.widget.Widget[object]](term, theme, width, height)

    return factory


@pytest.fixture
def widget_checker(
    widget_checker_factory,
) -> WidgetChecker[yuio.widget.Widget[object]]:
    return widget_checker_factory()


@pytest.fixture
def enable_bg_updates() -> bool:
    return False


class PromptState(enum.Enum):
    # What a test pins in place of the io state's own detection: an
    # `interactive` setting, or the first check the terminal fails.
    OK = enum.auto()
    FORCED = enum.auto()
    DISABLED = "interactive mode is turned off"
    NO_CONSOLE = "no console is attached"
    IN_CI = "a continuous integration environment was detected"
    INPUT_NOT_A_TERMINAL = "the input stream is not a terminal"
    OUTPUT_NOT_A_TERMINAL = "the output stream is not a terminal"
    SPLIT_DEVICE = "the input and the output streams are different devices"


def pin_prompt_state(
    state: yuio.io._IoState,
    prompt_state: PromptState,
    setattr: _t.Callable[[object, str, object], None] = setattr,
):
    interactive = prompt_state in (PromptState.OK, PromptState.FORCED)
    if prompt_state in (PromptState.FORCED, PromptState.DISABLED):
        setattr(state, "interactive", interactive)
    setattr(
        state,
        "_policy",
        yuio.io._TerminalPolicy(
            interactive=interactive,
            skip_reason=None if interactive else prompt_state.value,
            may_query_palette=False,
        ),
    )


@pytest.fixture
def prompt_state() -> PromptState | None:
    # `None` leaves it unresolved, so `yuio.io.interactive` detects it from the
    # installed streams.
    return PromptState.OK


@pytest.fixture
def fresh_output_layer(monkeypatch: pytest.MonkeyPatch, restore_wrapped_streams: None):
    # No io state: the test builds one itself, from cold.
    monkeypatch.setattr("yuio.io._STATE", None)


@pytest.fixture
def restore_wrapped_streams() -> _t.Iterator[None]:
    yield

    yuio.io.restore_streams()
    state = yuio.io._STATE
    if state is not None and state.display is not None:
        state.display.stop()


@pytest.fixture
def install_output(
    theme: yuio.theme.Theme,
    stdout: io.StringIO,
    stderr: io.StringIO,
    enable_bg_updates: bool,
    prompt_state: PromptState | None,
    monkeypatch: pytest.MonkeyPatch,
) -> _t.Iterator[_t.Callable[..., yuio.io._IoState]]:
    # Replaces the io state for the rest of the test; stops what it built.
    built: list[yuio.io._IoState] = []

    def install(
        term: yuio.term.InteractiveTerm | None = None,
        *,
        theme: yuio.theme.Theme | None = theme,
        stdout: _t.TextIO = stdout,
        stderr: _t.TextIO = stderr,
        enable_bg_updates: bool = enable_bg_updates,
        color: yuio.term.ColorSupport | bool | None = None,
        interactive: bool | None = None,
        tty_color: yuio.term.ColorSupport | bool | None | yuio.Missing = yuio.MISSING,
    ) -> yuio.io._IoState:
        state = _install_io_state(
            monkeypatch,
            term,
            theme,
            stdout=stdout,
            stderr=stderr,
            enable_bg_updates=enable_bg_updates,
            color=color,
            interactive=interactive,
            tty_color=tty_color,
        )
        if prompt_state is not None:
            pin_prompt_state(state, prompt_state)
        built.append(state)
        return state

    yield install

    for state in built:
        state.display.stop()


@pytest.fixture(autouse=True)
def no_ci_markers():
    # Clears CI markers from the developer's shell. A separate `MonkeyPatch`
    # keeps this out of the shared `monkeypatch`'s teardown order.
    with pytest.MonkeyPatch.context() as mp:
        for name in ("CI", *yuio.term._CI_ENV_VARS):
            mp.delenv(name, raising=False)
        yield


def _reset_terminal_resolution():
    yuio.term._TTY_SETUP_PERFORMED = False
    yuio.term._TTY_OSTREAM = None
    yuio.term._TTY_ISTREAM = None
    yuio.term._IN_CI = None


def _install_io_state(
    monkeypatch: pytest.MonkeyPatch,
    term: yuio.term.InteractiveTerm | None,
    theme: yuio.theme.Theme | None,
    *,
    stdout: _t.TextIO,
    stderr: _t.TextIO,
    enable_bg_updates: bool,
    color: yuio.term.ColorSupport | bool | None = None,
    interactive: bool | None = None,
    tty_color: yuio.term.ColorSupport | bool | None | yuio.Missing = yuio.MISSING,
) -> yuio.io._IoState:
    # `color` resolves the fixture's two default streams. `tty_color` overrides
    # what the state records, which is what a forced prompt resolves the mocked
    # controlling terminal with.
    err_term, out_term = yuio.io._make_terms(color, stderr, stdout)
    if term is not None:
        err_term = term
    state = yuio.io._IoState(
        err_term,
        out_term,
        theme=theme if theme is not None else yuio.theme.load(),
        color=color if tty_color is yuio.MISSING else tty_color,
        interactive=interactive,
    )
    # The mocked terminal is never asked for its palette.
    state._palette = None
    # Built eagerly so tasks render into the mocked terminal.
    state.display = yuio.io._Display(
        err_term, state.theme, enable_bg_updates=enable_bg_updates
    )
    monkeypatch.setattr("yuio.io._STATE", state)
    return state


@pytest.fixture(autouse=True)
def setup_io(
    request: pytest.FixtureRequest,
    term: yuio.term.InteractiveTerm,
    theme: yuio.theme.Theme,
    enable_bg_updates: bool,
    width: int,
    height: int,
    stderr: io.StringIO,
    stdout: io.StringIO,
    prompt_state: PromptState | None,
):
    if request.node.get_closest_marker("no_io_setup") is not None:
        yield
        _reset_terminal_resolution()
        return

    assert yuio.term._TTY_SETUP_PERFORMED is False, "previous test didn't clean up"
    assert yuio.term._TTY_OSTREAM is None, "previous test didn't clean up"
    assert yuio.term._TTY_ISTREAM is None, "previous test didn't clean up"
    assert yuio.io._STATE is None, "previous test didn't clean up"

    # A `MonkeyPatch` of its own, so the shared `monkeypatch` fixture is not a
    # dependency of this one and unwinds before the teardown below.
    with pytest.MonkeyPatch.context() as mp:
        mp.setattr("sys.argv", ["prog"])
        mp.setattr(
            "yuio.term.get_tty_size",
            lambda *_, **__: os.terminal_size((width, height)),
        )
        mp.setattr("yuio.term.is_foreground", lambda *_, **__: True)
        # The developer's shell must not colour the redirected standard streams.
        for name in (
            "NO_COLOR",
            "FORCE_NO_COLOR",
            "FORCE_COLOR",
            "YUIO_FORCE_FULL_TERM_SUPPORT",
            "TERM",
            "COLORTERM",
        ):
            mp.delenv(name, raising=False)
        yuio.term._TTY_OSTREAM = term.ostream
        yuio.term._TTY_ISTREAM = term.istream
        yuio.term._TTY_SETUP_PERFORMED = True

        state = _install_io_state(
            mp,
            term,
            theme,
            stdout=stdout,
            stderr=stderr,
            enable_bg_updates=enable_bg_updates,
        )
        if prompt_state is not None:
            pin_prompt_state(state, prompt_state)

        yuio.term._IN_CI = None

        yield

        try:
            assert state.display.streams_wrapped is False, "this test didn't clean up"
        finally:
            # Also puts back any streams the test left wrapped.
            state.display.stop()
            _reset_terminal_resolution()


@pytest.fixture(scope="module")
def original_datadir(request: pytest.FixtureRequest):
    root = request.config.rootpath / "test"
    return root / "regression_data" / request.path.relative_to(root).with_suffix("")


_REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
_TYPE_CHECK_PY = "3.14"


def clean_child_env(extra: dict[str, str] | None = None) -> dict[str, str]:
    """
    Environment for a child process running yuio from this checkout, with the
    developer's own color and CI settings removed.

    """

    env = {**os.environ, "PYTHONPATH": str(_REPO_ROOT)}
    for name in ("FORCE_COLOR", "YUIO_FORCE_FULL_TERM_SUPPORT", "CI"):
        env.pop(name, None)
    for name in yuio.term._CI_ENV_VARS:
        env.pop(name, None)
    env.update(extra or {})
    return env


def run_isolated_snippet(
    snippet: str,
    tmp_path: pathlib.Path,
    extra_env: dict[str, str] | None = None,
) -> str:
    """
    Run `snippet` in a fresh interpreter with yuio from this checkout
    and return its stdout.

    """

    script = tmp_path / "snippet.py"
    script.write_text(textwrap.dedent(snippet), encoding="utf-8")
    proc = subprocess.run(
        [sys.executable, str(script)],
        check=False,
        env=clean_child_env(extra_env),
        cwd=tmp_path,
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=60,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    return proc.stdout


# Runs a script with a pseudo-terminal as its controlling terminal and all three
# standard streams, answers the colour query the way a terminal would, and
# prints what the terminal was sent.
_TERMINAL_EMULATOR = r"""
import os
import pty
import sys

script, stdin_path = sys.argv[1:]

reply = (
    "\x1b]10;rgb:bfbf/bfbf/bfbf\x1b\\"
    + "\x1b]11;rgb:0000/0000/0000\x1b\\"
    + "".join(f"\x1b]4;{i};rgb:8080/8080/8080\x1b\\" for i in range(16))
    + "\x1b[?c"
).encode()

pid, terminal = pty.fork()
if pid == 0:
    if stdin_path != "-":
        os.dup2(os.open(stdin_path, os.O_RDONLY), 0)
    os.execv(sys.executable, [sys.executable, script])

shown = b""
answered = False
while True:
    try:
        chunk = os.read(terminal, 4096)
    except OSError:
        break
    if not chunk:
        break
    shown += chunk
    if not answered and b"\x1b[c" in shown:
        os.write(terminal, reply)
        answered = True
os.waitpid(pid, 0)
sys.stdout.buffer.write(shown)
"""


def run_on_a_terminal(
    script: str,
    tmp_path: pathlib.Path,
    *,
    stdin: str = "-",
    extra_env: dict[str, str] | None = None,
) -> tuple[str, bytes]:
    """
    Run `script` with a pseudo-terminal as its controlling terminal and all
    three standard streams. `stdin` names a file to redirect standard input
    from. Returns what the script wrote to the file ``result`` and what the
    terminal was sent.

    """

    (tmp_path / "emulator.py").write_text(_TERMINAL_EMULATOR, encoding="utf-8")
    (tmp_path / "script.py").write_text(textwrap.dedent(script), encoding="utf-8")
    env = clean_child_env()
    for name in (
        "NO_COLOR",
        "FORCE_NO_COLOR",
        "FORCE_COLOR",
        "COLORTERM",
        "YUIO_DISABLE_OSC_QUERIES",
    ):
        env.pop(name, None)
    env.update({"TERM": "xterm-256color", **(extra_env or {})})
    proc = subprocess.run(
        [sys.executable, "emulator.py", "script.py", stdin],
        check=False,
        cwd=tmp_path,
        env=env,
        capture_output=True,
        timeout=60,
    )
    assert proc.returncode == 0, proc.stderr
    return (tmp_path / "result").read_text(encoding="utf-8"), proc.stdout


# A diagnostic pinned as `(line, rule-code)`: the line the error is reported on
# and the checker's own rule name (e.g. "reportArgumentType" / "invalid-argument-type").
Diagnostic = tuple[int, str]


def _pyright_diagnostics(workdir: pathlib.Path, root: pathlib.Path) -> set[Diagnostic]:
    exe = shutil.which("pyright")
    if exe is None:
        pytest.skip("pyright is not installed")
    # A local pyrightconfig makes pyright check the snippet with defaults and
    # resolve `yuio` from `root`, ignoring the repo's own `[tool.pyright]`.
    (workdir / "pyrightconfig.json").write_text(
        json.dumps({"extraPaths": [str(root)], "pythonVersion": _TYPE_CHECK_PY})
    )
    proc = subprocess.run(
        [exe, "--outputjson", "snippet.py"],
        check=False,
        cwd=workdir,
        capture_output=True,
        text=True,
        timeout=180,
    )
    data = json.loads(proc.stdout)
    return {
        (d["range"]["start"]["line"] + 1, d.get("rule") or "error")
        for d in data["generalDiagnostics"]
        if d["severity"] == "error"
    }


def _ty_diagnostics(workdir: pathlib.Path, root: pathlib.Path) -> set[Diagnostic]:
    exe = shutil.which("ty")
    if exe is None:
        pytest.skip("ty is not installed")
    proc = subprocess.run(
        [
            exe,
            "check",
            "--python-version",
            _TYPE_CHECK_PY,
            "--extra-search-path",
            str(root),
            "--output-format",
            "concise",
            "snippet.py",
        ],
        check=False,
        cwd=workdir,
        capture_output=True,
        text=True,
        timeout=180,
    )
    out = proc.stdout + proc.stderr
    return {
        (int(m.group(1)), m.group(2))
        for m in re.finditer(r":(\d+):\d+: error\[([a-z-]+)\]", out)
    }


def _pyrefly_diagnostics(workdir: pathlib.Path, root: pathlib.Path) -> set[Diagnostic]:
    exe = shutil.which("pyrefly")
    if exe is None:
        pytest.skip("pyrefly is not installed")
    # Without a config pyrefly falls back to the lax `basic` preset (which does
    # not report `bad-index` / `no-matching-overload`); an empty config selects
    # the `default` preset the project uses.
    (workdir / "pyrefly.toml").write_text("")
    proc = subprocess.run(
        [
            exe,
            "check",
            "--python-version",
            _TYPE_CHECK_PY + ".0",
            "--search-path",
            str(root),
            "--output-format",
            "json",
            "snippet.py",
        ],
        check=False,
        cwd=workdir,
        capture_output=True,
        text=True,
        timeout=180,
    )
    data = json.loads(proc.stdout)
    return {(e["line"], e["name"]) for e in data.get("errors", [])}


_TYPE_CHECKERS = {
    "pyright": _pyright_diagnostics,
    "ty": _ty_diagnostics,
    "pyrefly": _pyrefly_diagnostics,
}


# The snippets pin `--python-version 3.14`, so a checker's verdict is the same
# whatever host runs it; run these once, on 3.14, rather than under every tox env.
_needs_314 = pytest.mark.skipif(
    sys.version_info < (3, 14), reason="type-check snippets run once, on 3.14"
)


@pytest.fixture(
    params=[
        # ty and pyrefly are sub-second, so they run in the quick `poe test`;
        # pyright cold-starts a node process, so gate it behind `full` (CI only).
        pytest.param("ty", marks=[_needs_314]),
        pytest.param("pyrefly", marks=[_needs_314]),
        pytest.param("pyright", marks=[_needs_314, pytest.mark.full]),
    ]
)
def assert_types(request: pytest.FixtureRequest, tmp_path: pathlib.Path):
    """
    Type-check a code snippet with a single type checker (pyright, ty, or
    pyrefly). The fixture is parametrized over the three, so a test that uses it
    runs once per checker; the marks that gate them (``full`` for pyright,
    skip-off-3.14 for all) live on the fixture params, not on the tests.

    Write positive expectations as ``assert_type(...)`` calls inside the snippet
    and call ``assert_types(code)``; the checker must then report no errors.

    For code that is expected to be a type error (e.g. the documented
    non-inferring ``ask[...]`` forms, which diverge across checkers), pass
    ``expect`` a mapping of checker name to the exact diagnostics it must
    produce, as ``(line, rule_code)`` pairs — a checker omitted from the mapping
    must be clean. The match is exact on both line and code, so a test fails if
    the expected error moves, changes code, disappears, or is joined by an
    unrelated one (which a looser "any error" check would mask).

    Snippets are self-contained (include their own imports); ``yuio`` resolves
    from source, so tests run against the working tree, not an installed build.
    Pass ``root`` to use ``yuio`` from another folder.

    """

    name = request.param
    run = _TYPE_CHECKERS[name]

    def check(
        code: str,
        *,
        expect: _t.Mapping[str, _t.Iterable[Diagnostic]] | None = None,
        root: pathlib.Path = _REPO_ROOT,
    ):
        expect = expect or {}
        unknown = expect.keys() - _TYPE_CHECKERS.keys()
        assert not unknown, f"unknown checkers in expect=: {sorted(unknown)}"

        source = textwrap.dedent(code).strip("\n") + "\n"
        (tmp_path / "snippet.py").write_text(source)

        expected = {(int(line), rule) for line, rule in expect.get(name, ())}
        actual = run(tmp_path, root)
        if actual != expected:
            detail = []
            if missing := expected - actual:
                detail.append(f"missing {sorted(missing)}")
            if extra := actual - expected:
                detail.append(f"unexpected {sorted(extra)}")
            numbered = "\n".join(
                f"    {i + 1:>2} {line}" for i, line in enumerate(source.splitlines())
            )
            raise AssertionError(
                f"{name}: type-check expectations not met: "
                + "; ".join(detail)
                + f"\n\nsnippet:\n{numbered}"
            )

    return check


@dataclass
class _KeyboardEventStreamDone(BaseException):
    def __str__(self):
        return self.__class__.__name__


_KeyboardEventStreamDone.__name__ = """<finish event stream>"""


@dataclass
class _ExpectStdinRead:
    result: str

    def __str__(self):
        return self.__class__.__name__


_ExpectStdinRead.__name__ = """<call to stdin.read>"""


@dataclass
class _ExpectStdinReadline:
    result: str
    echo: bool = True

    def __str__(self):
        return self.__class__.__name__


_ExpectStdinReadline.__name__ = """<call to stdin.readline>"""


@dataclass
class _ExpectStdinReadlines:
    result: list[str]

    def __str__(self):
        return self.__class__.__name__


_ExpectStdinReadlines.__name__ = """<call to stdin.readlines>"""


@dataclass
class _WidgetAssert:
    fn: _t.Callable[[], None]

    def __str__(self):
        return self.__class__.__name__


_WidgetAssert.__name__ = """<assert widget state>"""


@dataclass
class _ExpectMark:
    mark: str | None

    def __str__(self):
        return f"<mark: {self.mark}>"


_ExpectMark.__name__ = """<mark>"""


class _KeyboardEventStream:
    def __init__(
        self,
        term: yuio.term.InteractiveTerm,
        theme: yuio.theme.Theme,
        events: list[
            tuple[
                traceback.StackSummary,
                yuio.widget.KeyboardEvent
                | RcCompare
                | _WidgetAssert
                | _KeyboardEventStreamDone
                | _ExpectStdinRead
                | _ExpectStdinReadline
                | _ExpectStdinReadlines
                | _ExpectMark,
            ]
        ],
        width: int,
    ):
        self.term = term
        self.theme = theme
        self.events = events
        self.index = 0
        self.width = width

    def __iter__(self):
        return self

    def __next__(self):
        return self._next()[1]

    def _next(
        self, expected_event_kind: type[T] = yuio.widget.KeyboardEvent
    ) -> tuple[traceback.StackSummary, T]:
        stack_summary, event = self._next_any()
        if not isinstance(event, expected_event_kind):
            raise AssertionError(  # noqa: TRY004
                f"expected {expected_event_kind.__name__}, got {event}"
            )
        return stack_summary, event

    def _next_any(self):
        while self.index < len(self.events):
            (stack_summary, event) = self.events[self.index]
            self.index += 1
            with self._patch_stack_summary(stack_summary):
                if isinstance(event, _KeyboardEventStreamDone):
                    raise event
                elif isinstance(event, RcCompare):
                    self.term.ostream.seek(0)
                    commands = self.term.ostream.read()
                    self.term.ostream.seek(0, io.SEEK_END)
                    assert RcCompare.from_commands(commands, self.width) == event
                elif isinstance(event, _WidgetAssert):
                    event.fn()
                else:
                    return stack_summary, event
        raise StopIteration

    def finish(self):
        try:
            # Process all asserts at the end of the stream.
            self._next_any()
        except StopIteration:
            pass
        else:
            # There are some unconsumed events.
            self.index -= 1  # Adjust for event that we've got from `_next_any`.
            raise AssertionError(
                "some events haven't been queried:\n\n"
                + "\n".join(f"{event[1]}" for event in self.events[self.index :])
            )

    def read(self, n: int = -1) -> str:
        try:
            _, event = self._next(expected_event_kind=_ExpectStdinRead)
        except StopIteration:
            raise AssertionError("unexpected call to istream.read()") from None
        self.term.ostream.write(event.result)
        return event.result

    def readline(self, limit: int = -1) -> str:
        try:
            _, event = self._next(expected_event_kind=_ExpectStdinReadline)
        except StopIteration:
            raise AssertionError("unexpected call to istream.readline()") from None
        if event.echo:
            self.term.ostream.write(event.result)
        return event.result

    def readlines(self, hint: int = -1) -> list[str]:
        try:
            _, event = self._next(expected_event_kind=_ExpectStdinReadlines)
        except StopIteration:
            raise AssertionError("unexpected call to istream.read()") from None
        self.term.ostream.writelines(event.result)
        return event.result

    def mark(self, mark: str | None):
        try:
            stack_summary, event = self._next(expected_event_kind=_ExpectMark)
        except StopIteration:
            raise AssertionError("unexpected call to io_mocker.mark()") from None
        if event.mark != mark:
            with self._patch_stack_summary(stack_summary):
                raise AssertionError(f"expected {event}, got {_ExpectMark(mark)}")

    @contextlib.contextmanager
    def _patch_stack_summary(self, stack_summary: traceback.StackSummary):
        try:
            yield
        except Exception as e:
            stack_summary_text = "".join(stack_summary.format())
            e.args = (f"{e}\n\nAssertion origin:\n\n{stack_summary_text}",)
            raise


_CURRENT_IOSTREAM_MOCK: _KeyboardEventStream | None = None


class IOMocker:
    """
    A class for mocking contents of input/output streams and keyboard event stream.

    All tests use a separate terminal (an instance of
    :class:`yuio.term.InteractiveTerm`), that's been initialized with mock streams
    (specifically, :class:`io.StringIO` as output, and :class:`_MockedIStream` as
    input). This class can manipulate these streams, as well as
    :func:`yuio.widget._event_stream`, so that they yield what we expect.

    See fixtures for more details.

    """

    def __init__(
        self,
        term: yuio.term.InteractiveTerm | None = None,
        theme: yuio.theme.Theme | None = None,
        width: int | None = None,
        height: int | None = None,
        wrap_streams: bool = False,
    ):
        self._events: list[
            tuple[
                traceback.StackSummary,
                yuio.widget.KeyboardEvent
                | RcCompare
                | _WidgetAssert
                | _KeyboardEventStreamDone
                | _ExpectStdinRead
                | _ExpectStdinReadline
                | _ExpectStdinReadlines
                | _ExpectMark,
            ]
        ] = []

        self._term = term
        self._theme = theme
        self._width = width
        self._height = height
        self._wrap_streams = wrap_streams

    def refresh(self) -> _t.Self:
        """
        Refresh screen.

        """
        return self.key("l", ctrl=True)

    def key(
        self,
        key: str | yuio.widget.Key,
        ctrl: bool = False,
        alt: bool = False,
        shift: bool = False,
    ) -> _t.Self:
        """
        Yield a key from the mocked keyboard event stream.

        """
        self._events.append(
            (
                self._get_stack_summary(),
                yuio.widget.KeyboardEvent(key, ctrl, alt, shift),
            )
        )
        return self

    def keyboard_event(self, keyboard_event: yuio.widget.KeyboardEvent) -> _t.Self:
        """
        Yield a keyboard event from the mocked keyboard event stream.

        """
        self._events.append((self._get_stack_summary(), keyboard_event))
        return self

    def text(self, text: str) -> _t.Self:
        """
        Yield a text, one letter at a time, from the mocked keyboard event stream.

        """
        stack_summary = self._get_stack_summary()
        self._events.extend((stack_summary, yuio.widget.KeyboardEvent(c)) for c in text)
        return self

    def paste(self, text: str) -> _t.Self:
        """
        Yield a text as a single paste event, from the mocked keyboard event stream.

        """
        stack_summary = self._get_stack_summary()
        self._events.append(
            (
                stack_summary,
                yuio.widget.KeyboardEvent(yuio.widget.Key.PASTE, paste_str=text),
            )
        )
        return self

    def expect_screen(
        self,
        screen: list[str] | None = None,
        colors: list[str] | None = None,
        urls: list[str] | None = None,
        cursor_x: int | None = None,
        cursor_y: int | None = None,
    ) -> _t.Self:
        """
        Check that the current contents of the output stream,
        when rendered onto a terminal, produce the given screen contents.

        """
        self._events.append(
            (
                self._get_stack_summary(),
                RcCompare(screen, colors, urls, cursor_x, cursor_y),
            )
        )
        return self

    def expect(self, fn: _t.Callable[[], bool]) -> _t.Self:
        """
        Run a lambda function and assert that it returns :data:`True`.

        """

        def cb():
            assert fn()

        self._events.append((self._get_stack_summary(), _WidgetAssert(cb)))
        return self

    def expect_eq(self, fn: _t.Callable[[], T], expected: T) -> _t.Self:
        """
        Run a lambda function and assert that it returns a value
        equal to the `expected`.

        """

        def cb():
            assert fn() == expected

        self._events.append((self._get_stack_summary(), _WidgetAssert(cb)))
        return self

    def expect_ne(self, fn: _t.Callable[[], T], expected: T) -> _t.Self:
        """
        Run a lambda function and assert that it returns a value
        not equal to the `expected`.

        """

        def cb():
            assert fn() != expected

        self._events.append((self._get_stack_summary(), _WidgetAssert(cb)))
        return self

    def expect_widget_to_continue(self) -> _t.Self:
        """
        Expect that a widget requests another event from
        the mocked keyboard event stream.

        This function will terminate mocked block early by raising an exception.
        The :meth:`KeyboardEventStream.mock` will catch it.

        """
        self._events.append((self._get_stack_summary(), _KeyboardEventStreamDone()))
        return self

    def expect_istream_read(self, result: str) -> _t.Self:
        """
        Expect a call to `istream.read()` and return the given result from it.

        """
        self._events.append((self._get_stack_summary(), _ExpectStdinRead(result)))
        return self

    def expect_istream_readline(self, result: str, echo: bool = True) -> _t.Self:
        """
        Expect a call to `istream.readline()` and return the given result from it.

        """
        self._events.append(
            (self._get_stack_summary(), _ExpectStdinReadline(result, echo))
        )
        return self

    def expect_istream_readlines(self, result: list[str]) -> _t.Self:
        """
        Expect a call to `istream.readlines()` and return the given result from it.

        """
        self._events.append((self._get_stack_summary(), _ExpectStdinReadlines(result)))
        return self

    def expect_mark(self, mark: str | None = None) -> _t.Self:
        """
        Expect a call to :meth:`IoMocker.mark`.

        This method allows adding custom checkpoints to the test code.
        This is useful when testing code that renders something but doesn't request
        any input from a user. Without a mark, all asserts will be checked at the end
        of the test, when :meth:`IoMocker.mock` exits. With a mark, you can manually
        trigger assert checks between redraws.

        :example:

            .. code-block:: python

                def test_something(io_mocker):
                    # First assert will be checked upon a call to `mark`.
                    io_mocker.expect_screen(...)
                    io_mocker.expect_mark()

                    # Second assert will be checked at the end of the test.
                    io_mocker.expect_screen(...)

                    with io_mocker.mock():
                        # Render things
                        ...

                        # Emit a mark event; this will check what we've rendered so far.
                        io_mocker.mark()

                        # Render some more things
                        ...

        """
        self._events.append((self._get_stack_summary(), _ExpectMark(mark)))
        return self

    def mark(self, mark: str | None = None):
        """
        Trigger a mark event.

        See :meth:`IoMocker.expect_mark` for details.

        """
        if _CURRENT_IOSTREAM_MOCK is None:
            raise RuntimeError(
                "you need to mock io streams before using this function; "
                "call KeyboardEventStream.mock or WidgetChecker.check to do so"
            )

        _CURRENT_IOSTREAM_MOCK.mark(mark)

    @staticmethod
    def _get_stack_summary() -> traceback.StackSummary:
        base_path = str(pathlib.Path(__file__).parent.parent.absolute())
        stack_summary = traceback.extract_stack()
        stack_summary.pop()
        stack_summary.pop()
        while stack_summary and base_path not in stack_summary[0].filename:
            stack_summary.pop(0)
        return stack_summary

    @contextlib.contextmanager
    def mock(
        self,
        term: yuio.term.InteractiveTerm | None = None,
        theme: yuio.theme.Theme | None = None,
        width: int | None = None,
        height: int | None = None,
        wrap_streams: bool | None = None,
    ):
        """
        Bind :func:`yuio.widget._event_stream` and all mocked input streams
        to events from this mocker.

        """

        term = term or self._term
        if term is None:
            raise RuntimeError(
                "this mocker is not bound to any term; "
                "pass term to its constructor or its `mock`/`check` method"
            )

        theme = theme or self._theme
        if theme is None:
            raise RuntimeError(
                "this mocker is not bound to any theme; "
                "pass theme to its constructor or its `mock`/`check` method"
            )

        width = width or self._width
        if width is None:
            raise RuntimeError(
                "this mocker is not bound to any width; "
                "pass width to its constructor or its `mock`/`check` method"
            )

        height = height or self._height
        if height is None:
            raise RuntimeError(
                "this mocker is not bound to any height; "
                "pass height to its constructor or its `mock`/`check` method"
            )

        wrap_streams = wrap_streams if wrap_streams is not None else self._wrap_streams

        global _CURRENT_IOSTREAM_MOCK
        if _CURRENT_IOSTREAM_MOCK is not None:
            raise RuntimeError("can't have more than one mock at a time")
        _CURRENT_IOSTREAM_MOCK = _KeyboardEventStream(term, theme, self._events, width)

        old_event_stream, yuio.widget._event_stream = (
            yuio.widget._event_stream,
            lambda *_, **__: _CURRENT_IOSTREAM_MOCK,
        )
        old_enter_raw_mode, yuio.term._enter_raw_mode = (
            yuio.term._enter_raw_mode,
            lambda *_, **__: contextlib.nullcontext(),
        )
        old_stderr, sys.stderr = sys.stderr, term.ostream
        old_stdout, sys.stdout = sys.stdout, term.ostream
        old_stdin, sys.stdin = sys.stdin, term.istream

        yuio.widget.RenderContext._override_wh = (width, height)

        try:
            if wrap_streams:
                assert not yuio.io.streams_wrapped(), "previous test didn't clean up?"
                yuio.io.wrap_streams()

            try:
                yield
            except _KeyboardEventStreamDone:
                _CURRENT_IOSTREAM_MOCK.finish()
            else:
                _CURRENT_IOSTREAM_MOCK.finish()
        finally:
            if wrap_streams:
                yuio.io.restore_streams()
            yuio.widget.RenderContext._override_wh = None
            sys.stdin = old_stdin
            sys.stdout = old_stdout
            sys.stderr = old_stderr
            yuio.term._enter_raw_mode = old_enter_raw_mode
            yuio.widget._event_stream = old_event_stream
            _CURRENT_IOSTREAM_MOCK = None


class WidgetChecker(IOMocker, _t.Generic[W]):
    """
    A keyboard event stream mocker that checks a specific widget.

    This class works like `KeyboardEventStream`, but it also knows that we're testing
    a specific widget. Because of that, we're able to write asserts
    on widget properties. For example:

    .. code-block:: python

       def test_something(term, theme, width, height):
           # We know that we're testing an `Input` widget...
           checker = (
               WidgetChecker[yuio.widget.Input](term, theme, width, height)
               # ...therefore we can write asserts that check specific properties
               # of the `Input` widget.
               .expect_widget_eq(lambda widget: widget.text, "foo bar!")
               .expect_widget_to_continue()
           )

           # Now we can run tests for a widget.
           checker.check(yuio.widget.Input(text="foo bar!"))

    .. invisible-code-block: python

       _ostream = io.StringIO()
       _istream = _MockedIStream()
       _term = yuio.term.InteractiveTerm(
           _ostream,
           _istream,
           color_support=yuio.term.ColorSupport.ANSI_TRUE,
           ostream_is_tty=True,
           istream_is_tty=True,
           is_same_device=True,
       )
       _theme = yuio.theme.Theme()
       test_something(_term, _theme, 20, 5)

    """

    _widget: W | None = None

    def call(self, fn: _t.Callable[[W], None]) -> _t.Self:
        """
        Run a function with widget as an input.

        """

        def widget_fn():
            assert self._widget is not None, "widget is required"
            fn(self._widget)

        self._events.append((self._get_stack_summary(), _WidgetAssert(widget_fn)))
        return self

    def expect_widget(self, fn: _t.Callable[[W], bool]) -> _t.Self:
        """
        Assert some property of a widget.

        """

        def widget_fn():
            assert self._widget is not None, "widget is required"
            assert fn(self._widget)

        self._events.append((self._get_stack_summary(), _WidgetAssert(widget_fn)))
        return self

    def expect_widget_eq(self, fn: _t.Callable[[W], T], expected: T) -> _t.Self:
        """
        Assert that some property of a widget equals to the given value.

        """

        def widget_fn():
            assert self._widget is not None, "widget is required"
            assert fn(self._widget) == expected

        self._events.append((self._get_stack_summary(), _WidgetAssert(widget_fn)))
        return self

    def expect_widget_ne(self, fn: _t.Callable[[W], T], expected: T) -> _t.Self:
        """
        Assert that some property of a widget is not equal to the given value.

        """

        def widget_fn():
            assert self._widget is not None, "widget is required"
            assert fn(self._widget) != expected

        self._events.append((self._get_stack_summary(), _WidgetAssert(widget_fn)))
        return self

    @contextlib.contextmanager
    def mock(
        self,
        term: yuio.term.InteractiveTerm | None = None,
        theme: yuio.theme.Theme | None = None,
        width: int | None = None,
        height: int | None = None,
        wrap_streams: bool | None = None,
    ):
        raise RuntimeError("use WidgetChecker.check() instead")

    def check(
        self,
        widget: W,
        term: yuio.term.InteractiveTerm | None = None,
        theme: yuio.theme.Theme | None = None,
        width: int | None = None,
        height: int | None = None,
        wrap_streams: bool | None = None,
    ):
        """
        Run tests on the given widget, and return widget's result.

        """

        assert self._widget is None, "can't have more than one widget check at a time"
        self._widget = widget
        with super().mock(term, theme, width, height, wrap_streams):
            if _CURRENT_IOSTREAM_MOCK is None:
                raise RuntimeError(
                    "mock() should've set _CURRENT_IOSTREAM_MOCK, but it didn't?"
                )

            try:
                return widget.run(
                    _CURRENT_IOSTREAM_MOCK.term, _CURRENT_IOSTREAM_MOCK.theme
                )
            finally:
                self._widget = None


class _MockedIStream(_t.TextIO):
    _closed: bool = False

    def __init__(self, *, device: int | None = None):
        self._device = device

    def close(self):
        self._closed = True

    def _assert_not_closed(self):
        if self._closed:
            raise ValueError("I/O operation on closed file")

    @property
    def closed(self) -> bool:
        return self._closed

    def fileno(self) -> int:
        if self._device is None:
            raise io.UnsupportedOperation("fileno")
        return self._device

    def flush(self):
        self._assert_not_closed()

    def isatty(self) -> bool:
        return True

    def writable(self) -> bool:
        return False

    def write(self, s: str, /) -> int:
        raise io.UnsupportedOperation("write")

    def writelines(self, lines: _t.Iterable[str], /):
        raise io.UnsupportedOperation("writelines")

    def readable(self) -> bool:
        return True

    def read(self, n: int = -1) -> str:
        self._assert_not_closed()
        if _CURRENT_IOSTREAM_MOCK is None:
            raise RuntimeError(
                "you need to mock io streams before using this function; "
                "call KeyboardEventStream.mock or WidgetChecker.check to do so"
            )
        return _CURRENT_IOSTREAM_MOCK.read(n)

    def readline(self, limit: int = -1) -> str:
        self._assert_not_closed()
        if _CURRENT_IOSTREAM_MOCK is None:
            raise RuntimeError(
                "you need to mock io streams before using this function; "
                "call KeyboardEventStream.mock or WidgetChecker.check to do so"
            )
        return _CURRENT_IOSTREAM_MOCK.readline(limit)

    def readlines(self, hint: int = -1) -> list[str]:
        self._assert_not_closed()
        if _CURRENT_IOSTREAM_MOCK is None:
            raise RuntimeError(
                "you need to mock io streams before using this function; "
                "call KeyboardEventStream.mock or WidgetChecker.check to do so"
            )
        return _CURRENT_IOSTREAM_MOCK.readlines(hint)

    def seek(self, offset: int, whence: int = 0) -> int:
        raise io.UnsupportedOperation("underlying stream is not seekable")

    def seekable(self) -> bool:
        return False

    def tell(self) -> int:
        raise io.UnsupportedOperation("underlying stream is not seekable")

    def truncate(self, size: int | None = None) -> int:
        raise io.UnsupportedOperation("truncate")

    def __enter__(self) -> _t.TextIO:
        self._assert_not_closed()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()

    @property
    def encoding(self) -> str:
        return "utf-8"

    @property
    def errors(self) -> str | None:
        return None


class _MockedOStream(io.StringIO):
    encoding = "utf-8"

    def __init__(self, initial_value: str = "", *, device: int | None = None):
        super().__init__(initial_value)
        self._device = device

    def isatty(self) -> bool:
        return True

    def fileno(self) -> int:
        if self._device is None:
            return super().fileno()
        return self._device


class _TtyStream(io.TextIOWrapper):
    # A real file that reports itself as a terminal.
    def isatty(self) -> bool:
        return True


@dataclass
class MergedOStreams:
    """
    ``first`` and ``second`` are two stream objects on one open file, as
    ``prog > log 2>&1`` gives; ``merged_path`` is that file. ``other`` is on
    a different file.

    """

    first: _t.TextIO
    second: _t.TextIO
    other: _t.TextIO
    merged_path: pathlib.Path


def pytest_assertrepr_compare(op, left, right):
    if op == "==" and (isinstance(left, RcCompare) or isinstance(right, RcCompare)):
        if isinstance(left, str):
            left = RcCompare.from_commands(left)
        elif not isinstance(left, RcCompare):
            return None
        if isinstance(right, str):
            right = RcCompare.from_commands(right)
        elif not isinstance(right, RcCompare):
            return None
        return _rc_diff(left, right)
    return None


@dataclass
class RcCompare:
    screen: list[str] | None = None
    colors: list[str] | None = None
    urls: list[str] | None = None
    cursor_x: int | None = None
    cursor_y: int | None = None

    commands: str = dataclasses.field(default="", compare=False, hash=False)

    def __post_init__(self, *args, **kwargs):
        prev_height, prev_name = None, ""
        for screen, name in [
            (self.screen, "screen"),
            (self.colors, "colors"),
            (self.colors, "colors"),
        ]:
            if screen is None:
                continue
            height = len(screen)
            if prev_height is None:
                prev_height = height
            elif height != prev_height:
                raise RuntimeError(
                    f"{prev_name} height does not match {name} height "
                    f"({prev_height} != {height})"
                )

        screen_width = None
        if self.screen:
            screen_width = yuio.string.line_width(self.screen[0])
            for i, line in enumerate(self.screen):
                if yuio.string.line_width(line) != screen_width:
                    raise RuntimeError(
                        f"width of screen line {i + 1} is not equal to the width of screen line 1: "
                        f"({yuio.string.line_width(self.screen[i])} != {screen_width})\n"
                        f"line: {line!r}"
                    )

        colors_width = None
        if self.colors:
            colors_width = yuio.string.line_width(self.colors[0])
            for i, line in enumerate(self.colors):
                if yuio.string.line_width(line) != colors_width:
                    raise RuntimeError(
                        f"width of colors line {i + 1} is not equal to the width of colors line 1: "
                        f"({yuio.string.line_width(self.colors[i])} != {colors_width})"
                    )

        urls_width = None
        if self.urls:
            urls_width = yuio.string.line_width(self.urls[0])
            for i, line in enumerate(self.urls):
                if yuio.string.line_width(line) != urls_width:
                    raise RuntimeError(
                        f"width of urls line {i + 1} is not equal to the width of urls line 1: "
                        f"({yuio.string.line_width(self.urls[i])} != {urls_width})"
                    )

        prev_width, prev_name = None, ""
        for width, name in [
            (screen_width, "screen"),
            (colors_width, "colors"),
            (urls_width, "colors"),
        ]:
            if width is None:
                continue
            if prev_width is None:
                prev_width = width
            elif width != prev_width:
                raise RuntimeError(
                    f"{prev_name} width does not match {name} width "
                    f"({prev_width} != {width})"
                )

        while self.screen or self.colors or self.urls:
            screen_is_space = self.screen is None or self.screen[-1].isspace()
            colors_is_space = self.colors is None or self.colors[-1].isspace()
            urls_is_space = self.urls is None or self.urls[-1].isspace()
            if screen_is_space and colors_is_space and urls_is_space:
                if self.screen:
                    self.screen.pop()
                if self.colors:
                    self.colors.pop()
                if self.urls:
                    self.urls.pop()
            elif not screen_is_space or not colors_is_space or not colors_is_space:
                break

    @classmethod
    def from_commands(cls, commands: str, width: int = _WIDTH):
        return cls(*_render_screen(commands, width), commands)

    def __eq__(self, rhs: object) -> bool:
        if not isinstance(rhs, RcCompare):
            return NotImplemented

        if None not in [self.screen, rhs.screen] and self.screen != rhs.screen:
            return False
        if None not in [self.colors, rhs.colors] and self.colors != rhs.colors:
            return False
        if None not in [self.urls, rhs.urls] and self.urls != rhs.urls:
            return False
        if None not in [self.cursor_x, rhs.cursor_x] and self.cursor_x != rhs.cursor_x:
            return False
        if None not in [self.cursor_y, rhs.cursor_y] and self.cursor_y != rhs.cursor_y:
            return False

        return True

    def __str__(self):
        return "<assert rendered screen>"


_CSI_RE = re.compile(
    r"""
      \x1b\[
      (?P<csi>.*?(?:[umhlJHABCDG]))
    | (?P<bell>\a)
    | (?:\x1b]8;;(?P<url>.*?)\x1b\\)
    """,
    re.VERBOSE,
)
_COLOR_NAMES = "krgybmcw"


def _rc_diff(a: RcCompare, b: RcCompare):
    out = ["Comparing rendering results"]
    if a.screen is not None and b.screen is not None:
        out += _show_diff(a.screen, b.screen, "Text:")
    if a.colors is not None and b.colors is not None:
        out += _show_diff(a.colors, b.colors, "Colors:")
    if a.urls is not None and b.urls is not None:
        out += _show_diff(a.urls, b.urls, "Urls:")
    out.append("")
    if None not in [a.cursor_x, a.cursor_y]:
        out.append(f"Left cursor: ({a.cursor_x}, {a.cursor_y})")
    if None not in [b.cursor_x, b.cursor_y]:
        out.append(f"Right cursor: ({b.cursor_x}, {b.cursor_y})")
    if a.commands:
        out.append(f"Left commands: {_sanitize_commands(a.commands)}")
    if b.commands:
        out.append(f"Left commands: {_sanitize_commands(b.commands)}")
    return out


def _show_diff(a_screen: list[str], b_screen: list[str], what: str) -> list[str]:
    if a_screen == b_screen:
        return []

    a_height = len(a_screen)
    b_height = len(b_screen)

    if not a_height and not b_height:
        return []

    a_width = len(a_screen[0]) if a_screen else 0
    b_width = len(b_screen[0]) if b_screen else 0
    if not a_screen:
        a_width = b_width
    elif not b_screen:
        b_width = a_width
    if a_width != b_width:
        return [f"Screen widths differ: {a_width} != {b_width}"]
    width = max(a_width, b_width)

    if not width:
        return []

    out_h = "   expected"
    out_expected = [
        out_h + " " * (width + 5 - len(out_h)),
        "   ┌" + "─" * width + "┐",
        *[f"{i + 1: >2} │{line}│" for i, line in enumerate(b_screen)],
        "   └" + "─" * width + "┘",
    ]

    got_h = "   actual"
    out_got = [
        got_h + " " * (width + 5 - len(got_h)),
        "   ┌" + "─" * width + "┐",
        *[f"{i + 1: >2} │{line}│" for i, line in enumerate(a_screen)],
        "   └" + "─" * width + "┘",
    ]

    diff_h = "   diff"
    out_diff = [
        diff_h + " " * (width + 5 - len(diff_h)),
        "   ┌" + "─" * width + "┐",
    ]

    for i in range(max(a_height, b_height)):
        line = f"{i + 1: >2} │"
        a_line = a_screen[i] if i < a_height else "\0" * width
        b_line = b_screen[i] if i < b_height else "\0" * width
        for a, b in zip(a_line, b_line):
            line += " " if a == b else "!"
        out_diff.append(line + "│")

    out_diff.append("   └" + "─" * width + "┘")

    height = max(len(out_got), len(out_expected), len(out_diff))

    out_got += ["     " + " " * width for _ in range(height - len(out_got))]
    out_expected += ["     " + " " * width for _ in range(height - len(out_expected))]
    out_diff += ["     " + " " * width for _ in range(height - len(out_diff))]

    return [what] + [
        f"{expected_line} {got_line} {diff_line}"
        for expected_line, got_line, diff_line in zip(out_expected, out_got, out_diff)
    ]


def _render_screen(
    commands: str, width: int
) -> tuple[list[str], list[str], list[str], int, int]:
    height = 0
    x, y = 0, 0
    text = []
    colors = []
    urls = []
    color = " "
    url = " "

    def render_text(s: str):
        nonlocal height, x, y, text, colors, urls

        for c in s:
            assert c != "\r"
            if c == "\n":
                x = 0
                y += 1
            else:
                cw = yuio.string.line_width(c)
                if cw == 0:
                    raise RuntimeError("this checker can't handle zero-width chars")

                if x < 0 or y < 0:
                    raise RuntimeError(f"printing at negative coordinates: ({x}, {y})")
                if x + cw > width:
                    x = 0
                    y += 1
                if y >= height:
                    text += [[" "] * width for _ in range(y - height + 1)]
                    colors += [[" "] * width for _ in range(y - height + 1)]
                    urls += [[" "] * width for _ in range(y - height + 1)]
                    height = y + 1
                for _ in range(cw):
                    text[y][x] = c
                    colors[y][x] = color
                    urls[y][x] = url
                    c = ""
                    x += 1

    i = 0
    for match in _CSI_RE.finditer(commands):
        render_text(commands[i : match.start()])
        i = match.end()

        match match.lastgroup:
            case "csi":
                part = match.group("csi")

                fn = part[-1]
                args = part[:-1].split(";")

                if fn == "m":
                    # Color.
                    for code in part[:-1].split(";"):
                        bold = False
                        if not code or code in ["0", "39"]:
                            color = " "
                        else:
                            int_code = int(code)
                            if int_code == 1:
                                bold = True
                            elif int_code < 10:
                                pass  # dim, italic, etc.
                            elif 30 <= int_code <= 37:
                                color = _COLOR_NAMES[int_code - 30]
                            else:
                                assert False, (
                                    f"don't use non-standard colors with this assertion: {int_code}"
                                )
                        if bold:
                            color = "#" if color == " " else color.upper()
                elif fn == "J":
                    # Clear screen.
                    assert len(args) <= 1, f"invalid OSC: {part!r}"
                    if not args or args[0] in ("", "0"):
                        del text[y:]
                        del colors[y:]
                        height = y
                    elif args[0] == "2":
                        text = []
                        colors = []
                        height = 0
                    else:
                        assert False, f"invalid OSC: {part!r}"
                elif fn == "H":
                    # Absolute cursor position.
                    if len(args) == 0:
                        y, x = 0, 0
                    elif len(args) == 1:
                        y, x = int(args[0] or "1") - 1, 0
                    elif len(args) == 2:
                        y, x = int(args[0] or "1") - 1, int(args[1] or "1") - 1
                    else:
                        assert False, f"invalid OSC: {part!r}"
                elif fn == "A":
                    # Cursor up.
                    assert len(args) <= 1, f"invalid OSC: {part!r}"
                    y -= int(args[0] or "1") if args else 1
                elif fn == "B":
                    # Cursor down.
                    assert len(args) <= 1, f"invalid OSC: {part!r}"
                    y += int(args[0] or "1") if args else 1
                elif fn == "C":
                    # Cursor forward.
                    assert len(args) <= 1, f"invalid OSC: {part!r}"
                    x += int(args[0] or "1") if args else 1
                elif fn == "D":
                    # Cursor back.
                    assert len(args) <= 1, f"invalid OSC: {part!r}"
                    x -= int(args[0] or "1") if args else 1
                elif fn == "G":
                    # Absolute horizontal cursor position.
                    assert len(args) <= 1, f"invalid OSC: {part!r}"
                    x = int(args[0] or "1") - 1 if args else 1
            case "bell":
                pass
            case "url":
                url = (match.group("url") or " ")[0]
            case _:
                assert False

    render_text(commands[i:])

    return (
        ["".join(line) for line in text],
        ["".join(line) for line in colors],
        ["".join(line) for line in urls],
        x,
        y,
    )


def _sanitize_commands(commands: str) -> str:
    return (
        commands.replace("\x1b", "ESC")
        .replace("\a", "BEL")
        .replace("\r", "CR")
        .replace("\n", "LF")
    )
