import ast
import contextlib
import dataclasses
import io
import os
import pathlib
import re
import sys

import pytest

import yuio
import yuio.color
import yuio.io
import yuio.term

from .conftest import _TtyStream, run_on_a_terminal


class WindowsConsoleIO(io.BytesIO):
    def __init__(self, name: str, device: int) -> None:
        super().__init__()
        self.name = name
        self.__device = device

    def isatty(self) -> bool:
        return True

    def fileno(self):
        return self.__device


class MockOStream(io.StringIO):
    def __init__(
        self,
        out: "MockIStream",
        tty: bool,
        should_query_osc: bool,
        osc_response: str | None,
    ):
        super().__init__()
        self.__out = out
        self.__tty = tty
        self.__should_query_osc = should_query_osc
        self.__osc_response = osc_response

    def isatty(self) -> bool:
        return self.__tty

    _OSC_Q = (
        "\x1b]10;?\x1b\\"
        "\x1b]11;?"
        "\x1b\\"
        "\x1b]4;0;?\x1b\\"
        "\x1b]4;1;?\x1b\\"
        "\x1b]4;2;?\x1b\\"
        "\x1b]4;3;?\x1b\\"
        "\x1b]4;4;?\x1b\\"
        "\x1b]4;5;?\x1b\\"
        "\x1b]4;6;?\x1b\\"
        "\x1b]4;7;?\x1b\\"
        "\x1b]4;8;?\x1b\\"
        "\x1b]4;9;?\x1b\\"
        "\x1b]4;10;?\x1b\\"
        "\x1b]4;11;?\x1b\\"
        "\x1b]4;12;?\x1b\\"
        "\x1b]4;13;?\x1b\\"
        "\x1b]4;14;?\x1b\\"
        "\x1b]4;15;?\x1b\\"
        "\x1b[c"
    )

    _OSC_R = (
        "\x1b]10;rgb:bfbf/bfbf/bfbf\x1b\\"
        "\x1b]11;rgb:0000/0000/0000\x1b\\"
        "\x1b]4;0;rgb:0000/0000/0000\x1b\\"
        "\x1b]4;1;rgb:d4d4/2c2c/3a3a\x1b\\"
        "\x1b]4;2;rgb:1c1c/a8a8/0000\x1b\\"
        "\x1b]4;3;rgb:c0c0/a0a0/0000\x1b\\"
        "\x1b]4;4;rgb:0000/5d5d/ffff\x1b\\"
        "\x1b]4;5;rgb:b1b1/4848/c6c6\x1b\\"
        "\x1b]4;6;rgb:0000/a8a8/9a9a\x1b\\"
        "\x1b]4;7;rgb:bfbf/bfbf/bfbf\x1b\\"
        "\x1b]4;8;rgb:0000/0000/0000\x1b\\"
        "\x1b]4;9;rgb:d4d4/2c2c/3a3a\x1b\\"
        "\x1b]4;10;rgb:1c1c/a8a8/0000\x1b\\"
        "\x1b]4;11;rgb:c0c0/a0a0/0000\x1b\\"
        "\x1b]4;12;rgb:0000/5d5d/ffff\x1b\\"
        "\x1b]4;13;rgb:b1b1/4848/c6c6\x1b\\"
        "\x1b]4;14;rgb:0000/a8a8/9a9a\x1b\\"
        "\x1b]4;15;rgb:bfbf/bfbf/bfbf\x1b\\"
        "\x1b[?c"
    )

    def write(self, s) -> int:
        if s == self._OSC_Q and self.__osc_response != "":
            if not self.__should_query_osc:
                raise RuntimeError("terminal is not supposed to query OSC")
            self._add_to_out(self.__osc_response or self._OSC_R)
        return super().write(s)

    def writelines(self, lines):
        for line in lines:
            self.write(line)

    def _add_to_out(self, s):
        pos = self.__out.tell()
        self.__out.seek(0, io.SEEK_END)
        self.__out.write(s)
        self.__out.seek(pos)
        self.__out.flush()


class MockIStream(io.StringIO):
    def __init__(
        self,
        tty: bool,
    ):
        super().__init__()
        self.__tty = tty

    def isatty(self) -> bool:
        return self.__tty

    def read(self, size=None):
        raise RuntimeError("term not supposed to use stream.read")

    def readline(self, size=None):
        raise RuntimeError("term not supposed to use stream.readline")

    def readlines(self, hint=-1):
        raise RuntimeError("term not supposed to use stream.readlines")

    def read_keycode(self, *_, **__):
        return super().read()


@contextlib.contextmanager
def mock_term_io(
    i_tty: bool = False,
    o_tty: bool = False,
    o_ctty: bool | None = None,
    should_query_osc: bool = False,
    is_foreground: bool = False,
    env: dict[str, str] | None = None,
    args: list[str] | None = None,
    osc_response: str | None = "",
    enable_vt_processing: bool = False,
):
    istream = MockIStream(i_tty)
    ostream = MockOStream(istream, o_tty, should_query_osc, osc_response)

    old_env = os.environ.copy()
    os.environ.clear()
    os.environ.update(env or {})

    old_args = sys.argv[1:]
    sys.argv[1:] = args or []

    old_read_keycode, yuio.term._read_keycode = (
        yuio.term._read_keycode,
        istream.read_keycode,
    )
    old_is_foreground, yuio.term.is_foreground = (
        yuio.term.is_foreground,
        lambda *_, **__: is_foreground,
    )
    old_istream_is_tty, yuio.term._istream_is_tty = (
        yuio.term._istream_is_tty,
        lambda *_, **__: i_tty,
    )
    old_ostream_is_tty, yuio.term._ostream_is_tty = (
        yuio.term._ostream_is_tty,
        lambda *_, **__: o_tty,
    )
    old_enter_raw_mode, yuio.term._enter_raw_mode = (
        yuio.term._enter_raw_mode,
        lambda *_, **__: contextlib.nullcontext(),
    )
    old_enable_vt_processing, yuio.term._enable_vt_processing = (
        yuio.term._enable_vt_processing,
        lambda *_, **__: enable_vt_processing,
    )
    old_flush_input_buffer, yuio.term._flush_input_buffer = (
        yuio.term._flush_input_buffer,
        lambda *_, **__: None,
    )
    # A mocked terminal is the controlling one unless a test says otherwise.
    old_is_ctty, yuio.term._is_ctty = (
        yuio.term._is_ctty,
        lambda *_, **__: o_tty if o_ctty is None else o_ctty,
    )

    try:
        yield ostream, istream
    finally:
        os.environ.clear()
        os.environ.update(old_env)

        sys.argv[1:] = old_args

        yuio.term._read_keycode = old_read_keycode
        yuio.term.is_foreground = old_is_foreground
        yuio.term._istream_is_tty = old_istream_is_tty
        yuio.term._ostream_is_tty = old_ostream_is_tty
        yuio.term._enter_raw_mode = old_enter_raw_mode
        yuio.term._enable_vt_processing = old_enable_vt_processing
        yuio.term._flush_input_buffer = old_flush_input_buffer
        yuio.term._is_ctty = old_is_ctty


palette_for_tests = yuio.term.TerminalPalette(
    background=yuio.color.ColorValue.from_hex("#000000"),
    foreground=yuio.color.ColorValue.from_hex("#BFBFBF"),
    black=yuio.color.ColorValue.from_hex("#000000"),
    bright_black=yuio.color.ColorValue.from_hex("#000000"),
    red=yuio.color.ColorValue.from_hex("#D42C3A"),
    bright_red=yuio.color.ColorValue.from_hex("#D42C3A"),
    green=yuio.color.ColorValue.from_hex("#1CA800"),
    bright_green=yuio.color.ColorValue.from_hex("#1CA800"),
    yellow=yuio.color.ColorValue.from_hex("#C0A000"),
    bright_yellow=yuio.color.ColorValue.from_hex("#C0A000"),
    blue=yuio.color.ColorValue.from_hex("#005DFF"),
    bright_blue=yuio.color.ColorValue.from_hex("#005DFF"),
    magenta=yuio.color.ColorValue.from_hex("#B148C6"),
    bright_magenta=yuio.color.ColorValue.from_hex("#B148C6"),
    cyan=yuio.color.ColorValue.from_hex("#00A89A"),
    bright_cyan=yuio.color.ColorValue.from_hex("#00A89A"),
    white=yuio.color.ColorValue.from_hex("#BFBFBF"),
    bright_white=yuio.color.ColorValue.from_hex("#BFBFBF"),
    lightness=yuio.term.Lightness.DARK,
)

# What `_query_term` hands back for the canned reply: everything before the
# device-attributes answer.
_OSC_REPLY = MockOStream._OSC_R.removesuffix("\x1b[?c")


@pytest.mark.parametrize(
    ("level", "ansi", "ansi_256", "ansi_true"),
    [
        (yuio.color.ColorSupport.ANSI, True, False, False),
        (yuio.color.ColorSupport.ANSI_256, True, True, False),
        (yuio.color.ColorSupport.ANSI_TRUE, True, True, True),
    ],
)
def test_color_support(level, ansi, ansi_256, ansi_true):
    term = yuio.term.Term(None, color_support=level)  # type: ignore
    assert term.supports_colors == ansi
    assert term.supports_colors_256 == ansi_256
    assert term.supports_colors_true == ansi_true


class TestTermSplit:
    def test_a_plain_term_has_no_input_side(self):
        term = yuio.term.Term(io.StringIO())
        for name in ("istream", "istream_is_tty", "is_tty", "can_run_widgets"):
            assert not hasattr(term, name), name

    def test_make_dummy_is_gone(self):
        assert not hasattr(yuio.term.Term, "make_dummy")

    def test_an_interactive_term_derives_is_tty_from_three_facts(self):
        out, inp = io.StringIO(), io.StringIO()
        kwargs = {
            "ostream_is_tty": True,
            "istream_is_tty": True,
            "is_same_device": True,
        }
        assert yuio.term.InteractiveTerm(out, inp, **kwargs).is_tty
        for missing in kwargs:
            assert not yuio.term.InteractiveTerm(
                out, inp, **{**kwargs, missing: False}
            ).is_tty, missing

    def test_two_different_terminals_cannot_run_widgets(self):
        out, inp = io.StringIO(), io.StringIO()
        term = yuio.term.InteractiveTerm(
            out,
            inp,
            color_support=yuio.color.ColorSupport.ANSI_TRUE,
            ostream_is_tty=True,
            istream_is_tty=True,
            is_same_device=False,
        )
        assert not term.can_run_widgets

    def test_the_stream_constructor_fills_is_same_device(self, tmp_path):
        a_path, b_path = tmp_path / "a", tmp_path / "b"
        a_path.write_text("")
        b_path.write_text("")
        with (
            open(a_path, "r+") as a,
            os.fdopen(os.dup(a.fileno()), "r+") as a_again,
            open(b_path, "r+") as b,
        ):
            same = yuio.term.get_interactive_term_from_streams(a, a_again)
            different = yuio.term.get_interactive_term_from_streams(a, b)
        assert same.is_same_device
        assert not different.is_same_device

    def test_the_tty_flag_is_a_device_fact_even_in_ci(
        self, monkeypatch: pytest.MonkeyPatch
    ):
        monkeypatch.setattr(yuio.term, "_IN_CI", None)

        with mock_term_io(o_tty=True, env={"GITHUB_ACTIONS": "true"}) as (
            ostream,
            istream,
        ):
            term = yuio.term.get_interactive_term_from_streams(ostream, istream)

        assert term.ostream_is_tty is True


@pytest.mark.parametrize(
    ("env", "os_name", "has_wsl", "expected"),
    [
        ({"GITHUB_ACTIONS": "true"}, "posix", False, yuio.color.ColorSupport.ANSI_TRUE),
        ({"TRAVIS": "true"}, "posix", False, yuio.color.ColorSupport.ANSI),
        ({}, "nt", False, yuio.color.ColorSupport.NONE),
        ({"COLORTERM": "truecolor"}, "posix", False, yuio.color.ColorSupport.ANSI_TRUE),
        ({"COLORTERM": "24bit"}, "posix", False, yuio.color.ColorSupport.ANSI_TRUE),
        ({"TERM": "xterm-kitty"}, "posix", False, yuio.color.ColorSupport.ANSI_TRUE),
        ({"TERM": "xterm-ghostty"}, "posix", False, yuio.color.ColorSupport.ANSI_TRUE),
        ({"COLORTERM": "yes"}, "posix", False, yuio.color.ColorSupport.ANSI_256),
        ({"TERM": "xterm-256color"}, "posix", False, yuio.color.ColorSupport.ANSI_256),
        ({"TERM": "screen"}, "posix", False, yuio.color.ColorSupport.ANSI_256),
        ({"TERM": "xterm-256color"}, "posix", True, yuio.color.ColorSupport.ANSI_TRUE),
        ({"TERM": "linux"}, "posix", False, yuio.color.ColorSupport.ANSI),
        ({"TERM": "xterm"}, "posix", False, yuio.color.ColorSupport.ANSI),
        ({"TERM": "vt100-color"}, "posix", False, yuio.color.ColorSupport.ANSI),
        ({"TERM": "unknown"}, "posix", False, yuio.color.ColorSupport.NONE),
        (
            {"TERM": "dumb", "COLORTERM": "truecolor"},
            "posix",
            False,
            yuio.color.ColorSupport.NONE,
        ),
        (
            {"TERM": "dumb", "COLORTERM": "yes"},
            "posix",
            False,
            yuio.color.ColorSupport.NONE,
        ),
        (
            {"TERM": "unknown", "COLORTERM": "truecolor"},
            "posix",
            False,
            yuio.color.ColorSupport.NONE,
        ),
        ({"TERM": "alacritty"}, "posix", False, yuio.color.ColorSupport.ANSI_TRUE),
        ({"TERM": "foot"}, "posix", False, yuio.color.ColorSupport.ANSI_TRUE),
        ({"TERM": "wezterm"}, "posix", False, yuio.color.ColorSupport.ANSI_TRUE),
        ({"TERM": "rio"}, "posix", False, yuio.color.ColorSupport.ANSI_TRUE),
        ({"TERM": "contour"}, "posix", False, yuio.color.ColorSupport.ANSI_TRUE),
        ({"TERM": "xterm-direct"}, "posix", False, yuio.color.ColorSupport.ANSI_TRUE),
        ({"TERM": "tmux-direct256"}, "posix", False, yuio.color.ColorSupport.ANSI_TRUE),
        ({"TERM": "eat-truecolor"}, "posix", False, yuio.color.ColorSupport.ANSI_TRUE),
        ({"TERM": "xterm-24bit"}, "posix", False, yuio.color.ColorSupport.ANSI_TRUE),
        ({"TERM": "putty"}, "posix", False, yuio.color.ColorSupport.ANSI),
        ({}, "posix", False, yuio.color.ColorSupport.NONE),
    ],
)
def test_detect_color_support_from_env(monkeypatch, env, os_name, has_wsl, expected):
    for var in ["TERM", "COLORTERM"]:
        monkeypatch.delenv(var, raising=False)

    for k, v in env.items():
        monkeypatch.setenv(k, v)

    monkeypatch.setattr("os.name", os_name)
    monkeypatch.setattr(
        "shutil.which",
        lambda x: "/usr/bin/wslinfo" if x == "wslinfo" and has_wsl else None,
    )

    assert yuio.term._detect_color_support_from_env() == expected


@pytest.mark.no_io_setup
class TestFindTty:
    @pytest.mark.parametrize("can_open_tty", [True, False])
    def test_the_controlling_terminal_or_nothing(
        self, can_open_tty, term_device: int, monkeypatch: pytest.MonkeyPatch
    ):
        tty_fd = None

        if os.name != "nt":
            _open = os.open

            def open(path, flags):
                nonlocal tty_fd
                assert tty_fd is None
                if path == "/dev/tty":
                    if can_open_tty:
                        tty_fd = _open(__file__, os.O_RDONLY)
                        return tty_fd
                    else:
                        raise OSError()
                else:
                    assert False

            monkeypatch.setattr("os.open", open)
        else:

            def windows_console_io(path, mode):
                nonlocal tty_fd
                if path in ["CONIN$", "CONOUT$"]:
                    if can_open_tty:
                        tty_fd = term_device
                        return WindowsConsoleIO(path, term_device)
                    else:
                        raise OSError()
                else:
                    assert False

            monkeypatch.setattr("io._WindowsConsoleIO", windows_console_io)

        term = yuio.term.get_tty()

        if not can_open_tty:
            assert term is None
            return
        assert term is not None
        assert term.ostream.name == ("/dev/tty" if os.name != "nt" else "CONOUT$")
        assert term.ostream.fileno() == tty_fd
        assert term.istream.name == ("/dev/tty" if os.name != "nt" else "CONIN$")
        assert term.istream.fileno() == tty_fd

    def test_a_missing_side_answers_with_nothing(
        self, monkeypatch: pytest.MonkeyPatch, ostream
    ):
        monkeypatch.setattr(yuio.term, "_TTY_SETUP_PERFORMED", True)
        monkeypatch.setattr(yuio.term, "_TTY_OSTREAM", ostream)
        monkeypatch.setattr(yuio.term, "_TTY_ISTREAM", None)

        assert yuio.term.get_tty() is None

    def test_the_sides_are_not_public(self):
        assert not hasattr(yuio.term, "get_tty_ostream")
        assert not hasattr(yuio.term, "get_tty_istream")
        assert "get_tty_ostream" not in yuio.term.__all__
        assert "get_tty_istream" not in yuio.term.__all__


def _fake_indistinguishable_non_disk_handles(monkeypatch: pytest.MonkeyPatch):
    # Windows zeroes device and inode for non-disk handles, so `sameopenfile`
    # says "same" for any two of them.
    real_fstat = os.fstat

    def fstat(fd: int) -> os.stat_result:
        return os.stat_result((real_fstat(fd).st_mode,) + (0,) * 9)

    monkeypatch.setattr(os, "fstat", fstat)


class TestSameDevice:
    def test_two_handles_on_one_file_are_one_device(self, tmp_path):
        path = tmp_path / "out.log"
        with open(path, "w") as a, open(path, "w") as b:
            assert yuio.term.same_device(a, b) is True

    def test_two_different_files_are_two_devices(self, tmp_path):
        with open(tmp_path / "a", "w") as a, open(tmp_path / "b", "w") as b:
            assert yuio.term.same_device(a, b) is False

    def test_a_stream_with_no_descriptor_is_not_the_same_device(self):
        assert yuio.term.same_device(io.StringIO(), io.StringIO()) is False

    def test_indistinguishable_non_terminals_are_two_devices(
        self, monkeypatch: pytest.MonkeyPatch, tmp_path
    ):
        _fake_indistinguishable_non_disk_handles(monkeypatch)

        with open(tmp_path / "a", "w") as a, open(tmp_path / "b", "w") as b:
            assert yuio.term.same_device(a, b) is False

    def test_indistinguishable_terminals_are_one_device(
        self, monkeypatch: pytest.MonkeyPatch, tmp_path
    ):
        _fake_indistinguishable_non_disk_handles(monkeypatch)

        with (
            _TtyStream(open(tmp_path / "a", "wb"), encoding="utf-8") as a,
            _TtyStream(open(tmp_path / "b", "wb"), encoding="utf-8") as b,
        ):
            assert yuio.term.same_device(a, b) is True

    def test_an_indistinguishable_terminal_and_non_terminal_are_two_devices(
        self, monkeypatch: pytest.MonkeyPatch, tmp_path
    ):
        _fake_indistinguishable_non_disk_handles(monkeypatch)

        with (
            open(tmp_path / "a", "w") as a,
            _TtyStream(open(tmp_path / "b", "wb"), encoding="utf-8") as b,
        ):
            assert yuio.term.same_device(a, b) is False


class TestPublicDeviceFacts:
    def test_same_device_and_is_foreground_are_public(self):
        assert "same_device" in yuio.term.__all__
        assert "is_foreground" in yuio.term.__all__
        assert not hasattr(yuio.term, "_same_device")
        assert not hasattr(yuio.term, "_is_foreground")

    def test_io_reads_no_private_device_fact(self):
        source = pathlib.Path(yuio.io.__file__).read_text(encoding="utf-8")
        private = set(re.findall(r"yuio\.term\._(\w+)", source))
        assert private == {"may_stop_on", "pause", "has_console_window"}


_COLOR_ENV = (
    "FORCE_COLOR",
    "NO_COLOR",
    "FORCE_NO_COLOR",
    "TERM",
    "COLORTERM",
    "YUIO_FORCE_FULL_TERM_SUPPORT",
)


@pytest.fixture
def clean_color_env(monkeypatch: pytest.MonkeyPatch):
    for name in _COLOR_ENV:
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setattr(yuio.term, "_IN_CI", False)


@pytest.mark.usefixtures("clean_color_env")
class TestColorDetection:
    # Each row: the argument, the level on the controlling terminal, the level
    # anywhere else. The environment describes a truecolor terminal.
    @pytest.mark.linux
    @pytest.mark.darwin
    @pytest.mark.parametrize("points_to", ["ctty", "other tty", "pipe"])
    @pytest.mark.parametrize(
        ("color_support", "on_ctty", "elsewhere"),
        [
            (
                yuio.color.ColorSupport.ANSI_256,
                yuio.color.ColorSupport.ANSI_256,
                yuio.color.ColorSupport.ANSI_256,
            ),
            (None, yuio.color.ColorSupport.ANSI_TRUE, yuio.color.ColorSupport.NONE),
            (
                True,
                yuio.color.ColorSupport.ANSI_TRUE,
                yuio.color.ColorSupport.ANSI_TRUE,
            ),
            (False, yuio.color.ColorSupport.NONE, yuio.color.ColorSupport.NONE),
            (yuio.MISSING, yuio.color.ColorSupport.NONE, yuio.color.ColorSupport.NONE),
        ],
        ids=["explicit", "none", "true", "false", "not-passed"],
    )
    def test_the_table(self, points_to, color_support, on_ctty, elsewhere):
        kwargs = (
            {} if color_support is yuio.MISSING else {"color_support": color_support}
        )
        with mock_term_io(
            o_tty=points_to != "pipe",
            o_ctty=points_to == "ctty",
            env={"COLORTERM": "truecolor"},
        ) as (ostream, istream):
            term = yuio.term.get_term_from_stream(ostream, **kwargs)
            iterm = yuio.term.get_interactive_term_from_streams(
                ostream, istream, **kwargs
            )

        expected = on_ctty if points_to == "ctty" else elsewhere
        assert term.color_support is expected
        assert iterm.color_support is expected

    def test_forcing_with_nothing_to_detect_is_plain_ansi(self):
        with mock_term_io(o_tty=True) as (ostream, _):
            detected = yuio.term.get_term_from_stream(ostream, color_support=None)
            forced = yuio.term.get_term_from_stream(ostream, color_support=True)
        with mock_term_io(o_tty=False) as (ostream, _):
            forced_pipe = yuio.term.get_term_from_stream(ostream, color_support=True)

        assert detected.color_support is yuio.color.ColorSupport.NONE
        assert forced.color_support is yuio.color.ColorSupport.ANSI
        assert forced_pipe.color_support is yuio.color.ColorSupport.ANSI

    @pytest.mark.linux
    @pytest.mark.darwin
    @pytest.mark.parametrize(
        ("env", "points_to", "expected"),
        [
            (
                {"NO_COLOR": "1", "COLORTERM": "truecolor"},
                "ctty",
                yuio.color.ColorSupport.NONE,
            ),
            (
                {"FORCE_NO_COLOR": "1", "COLORTERM": "truecolor"},
                "ctty",
                yuio.color.ColorSupport.NONE,
            ),
            ({"FORCE_COLOR": "1"}, "pipe", yuio.color.ColorSupport.ANSI),
            (
                {"FORCE_COLOR": "1", "COLORTERM": "truecolor"},
                "pipe",
                yuio.color.ColorSupport.ANSI_TRUE,
            ),
            (
                {"FORCE_COLOR": "1", "COLORTERM": "truecolor"},
                "other tty",
                yuio.color.ColorSupport.ANSI_TRUE,
            ),
            (
                {"NO_COLOR": "1", "FORCE_COLOR": "1"},
                "ctty",
                yuio.color.ColorSupport.NONE,
            ),
        ],
    )
    def test_none_follows_the_programs_color_variables(self, env, points_to, expected):
        with mock_term_io(
            o_tty=points_to != "pipe", o_ctty=points_to == "ctty", env=env
        ) as (ostream, _):
            term = yuio.term.get_term_from_stream(ostream, color_support=None)

        assert term.color_support is expected

    @pytest.mark.parametrize(
        ("env", "color_support", "expected"),
        [
            ({"NO_COLOR": "1"}, True, yuio.color.ColorSupport.ANSI),
            ({"FORCE_COLOR": "1"}, False, yuio.color.ColorSupport.NONE),
            (
                {"NO_COLOR": "1"},
                yuio.color.ColorSupport.ANSI_TRUE,
                yuio.color.ColorSupport.ANSI_TRUE,
            ),
            ({"FORCE_COLOR": "1"}, yuio.MISSING, yuio.color.ColorSupport.NONE),
        ],
        ids=["true", "false", "level", "not-passed"],
    )
    def test_the_other_arguments_ignore_the_programs_color_variables(
        self, env, color_support, expected
    ):
        kwargs = (
            {} if color_support is yuio.MISSING else {"color_support": color_support}
        )
        with mock_term_io(o_tty=True, env=env) as (ostream, _):
            term = yuio.term.get_term_from_stream(ostream, **kwargs)

        assert term.color_support is expected

    def test_full_term_support_forces_colors_and_unicode_under_none(self):
        env = {"YUIO_FORCE_FULL_TERM_SUPPORT": "1", "NO_COLOR": "1"}
        with mock_term_io(o_tty=False, env=env):
            stream = io.TextIOWrapper(io.BytesIO(), encoding="ascii")
            term = yuio.term.get_term_from_stream(stream, color_support=None)

        assert term.color_support is yuio.color.ColorSupport.ANSI_TRUE
        assert term.is_unicode is True

    @pytest.mark.parametrize(
        "color_support", [True, False, yuio.color.ColorSupport.ANSI, yuio.MISSING]
    )
    def test_full_term_support_does_not_reach_the_other_arguments(self, color_support):
        kwargs = (
            {} if color_support is yuio.MISSING else {"color_support": color_support}
        )
        env = {"YUIO_FORCE_FULL_TERM_SUPPORT": "1"}
        with mock_term_io(o_tty=False, env=env):
            stream = io.TextIOWrapper(io.BytesIO(), encoding="ascii")
            term = yuio.term.get_term_from_stream(stream, **kwargs)

        assert term.color_support is not yuio.color.ColorSupport.ANSI_TRUE
        assert term.is_unicode is False

    def test_a_falsy_full_term_support_is_not_set(self):
        env = {"YUIO_FORCE_FULL_TERM_SUPPORT": "0"}
        with mock_term_io(o_tty=False, env=env) as (ostream, _):
            term = yuio.term.get_term_from_stream(ostream, color_support=None)

        assert term.color_support is yuio.color.ColorSupport.NONE

    def test_forced_color_in_ci_takes_the_vendors_level(self, monkeypatch):
        monkeypatch.setattr(yuio.term, "_IN_CI", None)
        env = {"GITHUB_ACTIONS": "true"}
        with mock_term_io(o_tty=False, env=env) as (ostream, _):
            forced = yuio.term.get_term_from_stream(ostream, color_support=True)
            detected = yuio.term.get_term_from_stream(ostream, color_support=None)

        assert forced.color_support is yuio.color.ColorSupport.ANSI_TRUE
        assert detected.color_support is yuio.color.ColorSupport.NONE

    @pytest.mark.linux
    @pytest.mark.darwin
    def test_nothing_is_cached_between_calls(self, monkeypatch: pytest.MonkeyPatch):
        with mock_term_io(o_tty=True) as (ostream, _):
            first = yuio.term.get_term_from_stream(ostream, color_support=None)
            monkeypatch.setenv("COLORTERM", "truecolor")
            second = yuio.term.get_term_from_stream(ostream, color_support=None)

        assert first.color_support is yuio.color.ColorSupport.NONE
        assert second.color_support is yuio.color.ColorSupport.ANSI_TRUE

    def test_detecting_on_a_stream_with_no_descriptor_is_plain(self):
        term = yuio.term.get_term_from_stream(io.StringIO(), color_support=None)

        assert term.color_support is yuio.color.ColorSupport.NONE

    def test_a_stream_that_is_not_the_console_is_not_switched(self, monkeypatch):
        switched = []
        monkeypatch.setattr(yuio.term, "_is_ctty", lambda stream: False)
        monkeypatch.setattr(
            yuio.term, "_enable_vt_processing", lambda stream: switched.append(stream)
        )

        yuio.term.get_term_from_stream(io.StringIO(), color_support=True)

        assert switched == []

    def test_a_console_with_vt_processing_is_truecolor(self, monkeypatch):
        monkeypatch.setattr(yuio.term, "_is_ctty", lambda stream: True)
        monkeypatch.setattr(yuio.term, "_enable_vt_processing", lambda stream: True)

        term = yuio.term.get_term_from_stream(io.StringIO(), color_support=None)
        pinned = yuio.term.get_term_from_stream(
            io.StringIO(), color_support=yuio.color.ColorSupport.ANSI
        )

        assert term.color_support is yuio.color.ColorSupport.ANSI_TRUE
        assert pinned.color_support is yuio.color.ColorSupport.ANSI

    def test_unicode_is_read_from_the_encoding(self):
        ascii_stream = io.TextIOWrapper(io.BytesIO(), encoding="ascii")
        utf8_stream = io.TextIOWrapper(io.BytesIO(), encoding="utf-8")

        assert yuio.term.get_term_from_stream(ascii_stream).is_unicode is False
        assert yuio.term.get_term_from_stream(utf8_stream).is_unicode is True

    def test_unicode_cannot_be_stated(self):
        with pytest.raises(TypeError):
            yuio.term.get_term_from_stream(io.StringIO(), is_unicode=True)  # type: ignore
        with pytest.raises(TypeError):
            yuio.term.get_interactive_term_from_streams(
                io.StringIO(),
                io.StringIO(),
                is_unicode=True,  # type: ignore
            )

    def test_something_that_is_not_a_color_level_is_rejected(self):
        with pytest.raises(ValueError):
            yuio.term.get_term_from_stream(io.StringIO(), color_support="ansi")  # type: ignore

    def test_the_encoding_check_is_not_public(self):
        assert not hasattr(yuio.term, "stream_is_unicode")
        assert "stream_is_unicode" not in yuio.term.__all__


_COLOR_PROBE = """
    import os
    import pty
    import subprocess
    import sys

    import yuio.term


    def levels(stream):
        return [
            yuio.term.get_term_from_stream(stream).color_support.name,
            yuio.term.get_term_from_stream(stream, color_support=None).color_support.name,
            yuio.term.get_term_from_stream(stream, color_support=True).color_support.name,
        ]


    facts = {"stderr": levels(sys.stderr)}
    primary, secondary = pty.openpty()
    with open(secondary, "w") as other:
        facts["other terminal"] = levels(other)
    os.close(primary)
    read_end, write_end = os.pipe()
    with open(write_end, "w") as pipe:
        facts["pipe"] = levels(pipe)
    os.close(read_end)
    detached = subprocess.run(
        [
            sys.executable,
            "-c",
            "import sys, yuio.term;"
            "print(yuio.term.get_term_from_stream("
            "sys.stderr, color_support=None).color_support.name,"
            " yuio.term.get_tty())",
        ],
        start_new_session=True,
        stdout=subprocess.PIPE,
        text=True,
    )
    facts["new session"] = detached.stdout.split()
    tty = yuio.term.get_tty()
    facts["get_tty"] = tty.color_support.name
    with open("result", "w") as result:
        result.write(repr(facts))
"""


@pytest.mark.linux
@pytest.mark.darwin
def test_term_detects_only_on_the_controlling_terminal(tmp_path):
    # The harness sets `TERM=xterm-256color`.
    result, _ = run_on_a_terminal(_COLOR_PROBE, tmp_path)

    assert ast.literal_eval(result) == {
        "stderr": ["NONE", "ANSI_256", "ANSI_256"],
        "other terminal": ["NONE", "NONE", "ANSI_256"],
        "pipe": ["NONE", "NONE", "ANSI_256"],
        "new session": ["NONE", "None"],
        "get_tty": "ANSI_256",
    }


@pytest.mark.linux
@pytest.mark.darwin
@pytest.mark.usefixtures("clean_color_env")
class TestGetTtyColor:
    @pytest.fixture(autouse=True)
    def a_tty(self, monkeypatch: pytest.MonkeyPatch, tmp_path):
        path = tmp_path / "tty"
        path.write_text("")
        with open(path, "r+") as handle:
            monkeypatch.setattr(yuio.term, "_TTY_SETUP_PERFORMED", True)
            monkeypatch.setattr(yuio.term, "_TTY_OSTREAM", handle)
            monkeypatch.setattr(yuio.term, "_TTY_ISTREAM", handle)
            monkeypatch.setattr(yuio.term, "_ostream_is_tty", lambda *_: True)
            monkeypatch.setattr(yuio.term, "_istream_is_tty", lambda *_: True)
            monkeypatch.setattr(yuio.term, "_is_ctty", lambda *_: True)
            yield

    def test_a_bare_get_tty_reads_the_environment(
        self, monkeypatch: pytest.MonkeyPatch
    ):
        monkeypatch.setenv("COLORTERM", "truecolor")
        tty = yuio.term.get_tty()
        assert tty is not None
        assert tty.color_support is yuio.color.ColorSupport.ANSI_TRUE
        assert tty.is_same_device is True

    def test_the_flag_reaches_get_tty_only_as_an_argument(
        self, monkeypatch: pytest.MonkeyPatch
    ):
        monkeypatch.setenv("COLORTERM", "truecolor")
        monkeypatch.setattr("sys.argv", ["prog", "--no-color"])
        assert yuio.term.get_tty().color_support is yuio.color.ColorSupport.ANSI_TRUE  # type: ignore
        assert (
            yuio.term.get_tty(color_support=False).color_support  # type: ignore
            is yuio.color.ColorSupport.NONE
        )

    def test_a_bare_get_tty_honors_no_color(self, monkeypatch: pytest.MonkeyPatch):
        monkeypatch.setenv("COLORTERM", "truecolor")
        monkeypatch.setenv("NO_COLOR", "1")
        assert yuio.term.get_tty().color_support is yuio.color.ColorSupport.NONE  # type: ignore
        assert (
            yuio.term.get_tty(color_support=True).color_support  # type: ignore
            is yuio.color.ColorSupport.ANSI_TRUE
        )


@pytest.mark.parametrize(
    ("env_vars", "expected"),
    [
        ({"GITHUB_ACTIONS": "true"}, yuio.color.ColorSupport.ANSI_TRUE),
        ({"TRAVIS": "true"}, yuio.color.ColorSupport.ANSI),
        ({"CIRCLECI": "true"}, yuio.color.ColorSupport.ANSI),
        ({"APPVEYOR": "True"}, yuio.color.ColorSupport.ANSI),
        ({"GITLAB_CI": "true"}, yuio.color.ColorSupport.ANSI),
        ({"BUILDKITE": "true"}, yuio.color.ColorSupport.ANSI),
        ({"DRONE": "true"}, yuio.color.ColorSupport.ANSI),
        ({"TEAMCITY_VERSION": "2023.1"}, yuio.color.ColorSupport.ANSI),
        ({}, yuio.color.ColorSupport.NONE),
        ({"PATH": "/usr/bin", "HOME": "/home/user"}, yuio.color.ColorSupport.NONE),
        (
            {"GITHUB_ACTIONS": "true", "TRAVIS": "true"},
            yuio.color.ColorSupport.ANSI_TRUE,
        ),
        ({"TRAVIS": "true", "CIRCLECI": "true"}, yuio.color.ColorSupport.ANSI),
        ({"CI": "true"}, yuio.color.ColorSupport.NONE),
    ],
)
def test_detect_ci_color_support(env_vars, expected, monkeypatch: pytest.MonkeyPatch):
    for k, v in env_vars.items():
        monkeypatch.setenv(k, v)
    assert yuio.term.detect_ci_color_support() == expected


_CTTY_PROBE = """
    import io
    import os
    import pty
    import subprocess
    import sys

    import yuio.term

    facts = {"stderr": yuio.term._is_ctty(sys.stderr)}
    with open("/dev/tty", "w") as tty:
        facts["dev tty"] = yuio.term._is_ctty(tty)
    primary, secondary = pty.openpty()
    with open(secondary, "w") as other:
        facts["other terminal"] = yuio.term._is_ctty(other)
    os.close(primary)
    read_end, write_end = os.pipe()
    with open(write_end, "w") as pipe:
        facts["pipe"] = yuio.term._is_ctty(pipe)
    os.close(read_end)
    with open("plain.txt", "w") as file:
        facts["file"] = yuio.term._is_ctty(file)
    detached = subprocess.run(
        [
            sys.executable,
            "-c",
            "import sys, yuio.term; print(yuio.term._is_ctty(sys.stderr))",
        ],
        start_new_session=True,
        stdout=subprocess.PIPE,
        text=True,
    )
    facts["new session"] = detached.stdout.strip() == "True"
    with open("result", "w") as result:
        result.write(repr(facts))
"""


class TestIsCtty:
    @pytest.mark.linux
    @pytest.mark.darwin
    def test_only_the_controlling_terminal_is_ours(self, tmp_path):
        result, _ = run_on_a_terminal(_CTTY_PROBE, tmp_path)

        assert ast.literal_eval(result) == {
            "stderr": True,
            "dev tty": True,
            "other terminal": False,
            "pipe": False,
            "file": False,
            "new session": False,
        }

    def test_a_stream_with_no_descriptor_is_not_ours(self):
        assert yuio.term._is_ctty(io.StringIO()) is False

    def test_a_stream_whose_descriptor_is_not_a_number_is_not_ours(self):
        class Odd(io.StringIO):
            def fileno(self):
                return None

        assert yuio.term._is_ctty(Odd()) is False

    def test_a_file_is_not_ours(self, tmp_path):
        with open(tmp_path / "plain.txt", "w") as file:
            assert yuio.term._is_ctty(file) is False

    @pytest.mark.windows
    def test_the_null_device_is_not_the_console(self):
        with open(os.devnull, "w") as null:
            assert yuio.term._is_ctty(null) is False


class TestVtProcessing:
    def test_the_stream_given_is_the_one_switched(self, monkeypatch):
        switched = []
        monkeypatch.setattr(yuio.term, "_is_ctty", lambda stream: True)
        monkeypatch.setattr(
            yuio.term,
            "_enable_vt_processing",
            lambda stream: switched.append(stream) or True,
        )
        stream = io.StringIO()

        yuio.term.get_term_from_stream(stream)

        assert switched == [stream]


class TestCiDetectionReadsValues:
    @pytest.fixture(autouse=True)
    def reset_cache(self, monkeypatch: pytest.MonkeyPatch):
        monkeypatch.setattr(yuio.term, "_IN_CI", None)

    @pytest.mark.parametrize("value", ["false", "0", "", "False", "no", "off", " no "])
    def test_a_negative_value_is_not_a_continuous_integration_run(
        self, monkeypatch: pytest.MonkeyPatch, value
    ):
        monkeypatch.setenv("CI", value)

        assert yuio.term.detect_ci() is False

    @pytest.mark.parametrize("value", ["true", "1", "yes", "True"])
    def test_a_positive_value_is_a_continuous_integration_run(
        self, monkeypatch: pytest.MonkeyPatch, value
    ):
        monkeypatch.setenv("CI", value)

        assert yuio.term.detect_ci() is True

    def test_a_vendor_marker_with_a_negative_value_is_not_one_either(
        self, monkeypatch: pytest.MonkeyPatch
    ):
        monkeypatch.setenv("GITHUB_ACTIONS", "false")

        assert yuio.term.detect_ci() is False

    def test_a_vendor_marker_with_a_negative_value_offers_no_colors(
        self, monkeypatch: pytest.MonkeyPatch
    ):
        monkeypatch.setenv("GITHUB_ACTIONS", "false")
        monkeypatch.setenv("TRAVIS", "0")

        assert yuio.term.detect_ci_color_support() is yuio.color.ColorSupport.NONE

    def test_a_negative_vendor_marker_does_not_outrank_a_positive_one(
        self, monkeypatch: pytest.MonkeyPatch
    ):
        monkeypatch.setenv("GITHUB_ACTIONS", "false")
        monkeypatch.setenv("TRAVIS", "true")

        assert yuio.term.detect_ci_color_support() is yuio.color.ColorSupport.ANSI


class TestQueryTerminalPalette:
    @pytest.fixture
    def answering_terminal(self, monkeypatch):
        monkeypatch.setattr(
            yuio.term, "_enter_raw_mode", lambda *_, **__: contextlib.nullcontext()
        )
        monkeypatch.setattr(yuio.term, "_flush_input_buffer", lambda *_, **__: None)
        monkeypatch.delenv("YUIO_DISABLE_OSC_QUERIES", raising=False)
        return yuio.term.InteractiveTerm(
            io.StringIO(),
            io.StringIO(),
            color_support=yuio.color.ColorSupport.ANSI,
            ostream_is_tty=True,
            istream_is_tty=True,
            is_same_device=True,
        )

    @pytest.mark.parametrize(
        "change",
        [
            {"is_same_device": False},
            {"color_support": yuio.color.ColorSupport.NONE},
        ],
        ids=["split", "colorless"],
    )
    def test_a_terminal_that_cannot_run_widgets_is_not_asked(
        self, change, answering_terminal, monkeypatch
    ):
        called = []
        monkeypatch.setattr(yuio.term, "_query_term", lambda *a: called.append(a))
        term = dataclasses.replace(answering_terminal, **change)
        assert yuio.term.query_terminal_palette(term) is None
        assert called == []

    def test_disabled_queries_are_not_sent(self, answering_terminal, monkeypatch):
        called = []
        monkeypatch.setattr(yuio.term, "_query_term", lambda *a: called.append(a))
        monkeypatch.setenv("YUIO_DISABLE_OSC_QUERIES", "1")
        assert yuio.term.query_terminal_palette(answering_terminal) is None
        assert called == []

    def test_a_reply_is_parsed_into_a_palette(self):
        with mock_term_io(
            i_tty=True,
            o_tty=True,
            should_query_osc=True,
            is_foreground=True,
            osc_response=None,
        ) as (ostream, istream):
            term = yuio.term.InteractiveTerm(
                ostream,
                istream,
                color_support=yuio.color.ColorSupport.ANSI,
                ostream_is_tty=True,
                istream_is_tty=True,
                is_same_device=True,
            )
            assert yuio.term.query_terminal_palette(term) == palette_for_tests

    def test_a_query_error_propagates(self, answering_terminal, monkeypatch):
        def refuse(*_, **__):
            raise TimeoutError()

        monkeypatch.setattr(yuio.term, "_read_keycode", refuse)
        with pytest.raises(TimeoutError):
            yuio.term.query_terminal_palette(answering_terminal)

    def test_nothing_is_cached(self, answering_terminal, monkeypatch):
        answers = iter([None, _OSC_REPLY])
        monkeypatch.setattr(yuio.term, "_query_term", lambda *_: next(answers))
        assert yuio.term.query_terminal_palette(answering_terminal) is None
        assert yuio.term.query_terminal_palette(answering_terminal) == palette_for_tests

    def test_the_old_name_is_gone(self):
        assert not hasattr(yuio.term, "TerminalTheme")
        assert not hasattr(yuio.term.Term(io.StringIO()), "terminal_theme")


@pytest.mark.no_io_setup
class TestTtySize:
    @pytest.mark.linux
    @pytest.mark.darwin
    def test_the_stream_given_is_the_one_measured(
        self, monkeypatch: pytest.MonkeyPatch
    ):
        import fcntl
        import pty
        import struct
        import termios

        closer = contextlib.ExitStack()

        def sized_pty(columns: int, lines: int) -> io.TextIOWrapper:
            primary, secondary = pty.openpty()
            # The primary must stay open or the size is lost.
            closer.callback(os.close, primary)
            fcntl.ioctl(
                secondary, termios.TIOCSWINSZ, struct.pack("HHHH", lines, columns, 0, 0)
            )
            return closer.enter_context(io.TextIOWrapper(io.FileIO(secondary, "w+")))

        # Neither pseudo-terminal is the controlling one, so these stay out.
        monkeypatch.setenv("COLUMNS", "50")
        monkeypatch.setenv("LINES", "10")
        monkeypatch.setattr(yuio.term, "_TTY_SETUP_PERFORMED", True)

        with closer:
            destination = sized_pty(133, 17)
            monkeypatch.setattr(yuio.term, "_TTY_OSTREAM", sized_pty(100, 40))

            assert tuple(yuio.term.get_tty_size(destination)) == (133, 17)
            assert tuple(yuio.term.get_tty_size()) == (100, 40)

    def test_columns_and_lines_apply_only_to_the_controlling_terminal(
        self, monkeypatch: pytest.MonkeyPatch
    ):
        monkeypatch.setenv("COLUMNS", "50")
        monkeypatch.setenv("LINES", "10")
        stream = io.StringIO()

        monkeypatch.setattr(yuio.term, "_is_ctty", lambda *_: False)
        assert tuple(yuio.term.get_tty_size(stream)) == (80, 24)

        monkeypatch.setattr(yuio.term, "_is_ctty", lambda *_: True)
        assert tuple(yuio.term.get_tty_size(stream)) == (50, 10)

    def test_measuring_a_given_stream_opens_no_terminal(
        self, monkeypatch: pytest.MonkeyPatch
    ):
        def opened():
            raise AssertionError("the terminal was opened")

        monkeypatch.setattr(yuio.term, "_TTY_SETUP_PERFORMED", False)
        monkeypatch.setattr(yuio.term, "_find_tty", opened)

        assert tuple(yuio.term.get_tty_size(io.StringIO())) == (80, 24)


class TestMayStopOn:
    @pytest.mark.linux
    @pytest.mark.darwin
    def test_another_terminal_is_not_one_this_program_can_be_stopped_on(self):
        import pty

        with contextlib.ExitStack() as closer:
            primary, secondary = pty.openpty()
            closer.callback(os.close, primary)
            elsewhere = closer.enter_context(
                io.TextIOWrapper(io.FileIO(secondary, "w+"))
            )

            assert yuio.term._may_stop_on(elsewhere) is False


def test_the_demo_tapes_clear_the_continuous_integration_markers(
    request: pytest.FixtureRequest, monkeypatch: pytest.MonkeyPatch
):
    monkeypatch.setattr(yuio.term, "_IN_CI", None)
    monkeypatch.setenv("CI", "true")
    monkeypatch.setenv("GITHUB_ACTIONS", "true")

    config = (request.config.rootpath / "docs/source/_tapes/_config.tape").read_text(
        encoding="utf-8"
    )
    for name, value in re.findall(
        r'^Env\s+"([^"]*)"\s+"([^"]*)"', config, re.MULTILINE
    ):
        monkeypatch.setenv(name, value)

    assert yuio.term.detect_ci() is False


class TestPublicationOrder:
    def test_every_gated_global_is_assigned_before_its_flag(self):
        # Compare line numbers: `ast.walk` is breadth-first, not in source order.
        source = pathlib.Path(yuio.term.__file__).read_text(encoding="utf-8")
        tree = ast.parse(source)

        checked: set[str] = set()

        for func in ast.walk(tree):
            if not isinstance(func, ast.FunctionDef):
                continue
            declared = {
                name
                for node in ast.walk(func)
                if isinstance(node, ast.Global)
                for name in node.names
            }
            assigns = [
                node
                for node in ast.walk(func)
                if isinstance(node, ast.Assign)
                and any(
                    isinstance(target, ast.Name) and target.id in declared
                    for target in node.targets
                )
            ]
            flag_lines = [
                node.lineno
                for node in assigns
                if any(
                    isinstance(target, ast.Name) and target.id.endswith("_PERFORMED")
                    for target in node.targets
                )
            ]
            if not flag_lines:
                continue
            checked.add(func.name)
            other_lines = [n.lineno for n in assigns if n.lineno not in flag_lines]
            assert not other_lines or max(other_lines) < min(flag_lines), (
                f"{func.name} assigns a gated global after publishing its flag"
            )

        # Guards against the search silently finding nothing.
        assert checked == {"_prepare_tty"}
