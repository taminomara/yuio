import asyncio
import codecs
import concurrent.futures
import contextlib
import datetime
import errno
import io
import json
import logging
import os
import pathlib
import re
import signal
import subprocess
import sys
import tempfile
import textwrap
import threading
import time
import warnings

import pytest

import yuio.app
import yuio.color
import yuio.desc
import yuio.io
import yuio.parse
import yuio.string
import yuio.term
import yuio.theme
import yuio.util
import yuio.widget
from yuio import _t

from .conftest import (
    IOMocker,
    MergedOStreams,
    PromptState,
    RcCompare,
    _install_io_state,
    _MockedIStream,
    _MockedOStream,
    _TtyStream,
    clean_child_env,
    make_palette,
    make_term,
    pin_prompt_state,
    run_isolated_snippet,
    run_on_a_terminal,
)

_PALETTE = make_palette()

InstallOutput = _t.Callable[..., yuio.io._IoState]


def _pin_prompt_state(monkeypatch: pytest.MonkeyPatch, prompt_state: PromptState):
    pin_prompt_state(yuio.io._state(), prompt_state, monkeypatch.setattr)


@pytest.mark.usefixtures("fresh_output_layer")
class TestSetup:
    def test_implicit(self, monkeypatch: pytest.MonkeyPatch):
        stdout = io.StringIO()
        monkeypatch.setattr("sys.stdout", stdout)

        stderr = io.StringIO()
        monkeypatch.setattr("sys.stderr", stderr)

        stdin = io.StringIO()
        monkeypatch.setattr("sys.stdin", stdin)

        assert yuio.io.stderr.term.ostream is stderr
        assert yuio.io.stderr.term.istream is stdin

        assert yuio.io.orig_stderr() is stderr
        assert sys.stderr is stderr
        assert sys.stdin is stdin
        assert not yuio.io.streams_wrapped()

        yuio.io.info("Foo bar!")

        assert stderr.getvalue() == "Foo bar!\n"

    def test_a_terminal_given_to_setup_raises(self, term: yuio.term.Term):
        with pytest.raises(TypeError, match="term"):
            yuio.io.setup(term=term)

    @pytest.mark.parametrize("name", ["colors", "color_support"])
    def test_a_color_setting_given_to_setup_raises(self, name: str):
        with pytest.raises(TypeError, match=name):
            yuio.io.setup(**{name: True})

    def test_theme(self, term):
        theme = yuio.theme.DefaultTheme()
        yuio.io.setup(theme=theme)
        assert yuio.io._state().theme is theme
        assert type(yuio.io.get_theme()) is yuio.theme.DefaultTheme
        assert yuio.io.get_theme() is not theme

    def test_a_theme_given_to_setup_is_not_looked_for_in_the_theme_file(
        self, monkeypatch: pytest.MonkeyPatch
    ):
        monkeypatch.setenv("YUIO_THEME_PATH", "/nonexistent/theme.json")
        monkeypatch.setattr("sys.stdout", io.StringIO())
        monkeypatch.setattr("sys.stderr", io.StringIO())
        monkeypatch.setattr("sys.stdin", io.StringIO())
        mine = yuio.theme.Theme()

        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            yuio.io.setup(theme=mine, wrap_stdio=False)

        assert [
            str(w.message)
            for w in caught
            if issubclass(w.category, yuio.theme.ThemeWarning)
        ] == []
        assert yuio.io._state().theme is mine

    def test_a_theme_given_to_setup_is_not_reported_as_unloadable(
        self, monkeypatch: pytest.MonkeyPatch
    ):
        monkeypatch.setenv("YUIO_THEME_PATH", "/nonexistent/theme.json")
        stderr = io.StringIO()
        monkeypatch.setattr("sys.stdout", io.StringIO())
        monkeypatch.setattr("sys.stderr", stderr)
        monkeypatch.setattr("sys.stdin", io.StringIO())
        mine = yuio.theme.Theme()

        with warnings.catch_warnings():
            warnings.simplefilter("error")
            yuio.io.setup(theme=mine, wrap_stdio=False)
            yuio.io.info("hello")

        assert stderr.getvalue() == "hello\n"
        assert yuio.io._state().theme is mine

    def test_a_configured_theme_file_that_cannot_be_read_falls_back_silently(
        self, monkeypatch: pytest.MonkeyPatch
    ):
        monkeypatch.setenv("YUIO_THEME_PATH", "/nonexistent/theme.json")
        stderr = io.StringIO()
        monkeypatch.setattr("sys.stdout", io.StringIO())
        monkeypatch.setattr("sys.stderr", stderr)
        monkeypatch.setattr("sys.stdin", io.StringIO())

        with warnings.catch_warnings():
            warnings.simplefilter("error")
            yuio.io.setup(wrap_stdio=False)

        assert stderr.getvalue() == ""
        assert isinstance(yuio.io.get_theme(), yuio.theme.DefaultTheme)

    def test_a_theme_that_cannot_be_read_never_costs_a_message(
        self, tmp_path: pathlib.Path, monkeypatch: pytest.MonkeyPatch
    ):
        monkeypatch.setenv("YUIO_THEME_PATH", "/nonexistent/theme.json")
        stdout = io.StringIO()
        monkeypatch.setattr("sys.stdout", stdout)
        monkeypatch.setattr("sys.stdin", io.StringIO())

        # A stderr that can't be written to.
        (path := tmp_path / "read-only").touch()
        with open(path, encoding="utf-8") as handle:
            monkeypatch.setattr("sys.stderr", handle)

            with warnings.catch_warnings():
                warnings.simplefilter("error")
                yuio.io.stdout.info("hello")

        assert stdout.getvalue() == "hello\n"
        assert isinstance(yuio.io.get_theme(), yuio.theme.DefaultTheme)

    def test_concurrent_setups_build_once_and_lose_no_ones_theme(
        self, monkeypatch: pytest.MonkeyPatch
    ):
        monkeypatch.delenv("YUIO_THEME_PATH", raising=False)
        monkeypatch.setattr("sys.stdout", io.StringIO())
        monkeypatch.setattr("sys.stderr", io.StringIO())
        monkeypatch.setattr("sys.stdin", io.StringIO())

        record_lock = threading.Lock()
        built: list[yuio.io._IoState] = []
        applied: list[object] = []

        real_build_state = yuio.io._IoState.from_std_streams

        def slow_build_state(**kwargs: _t.Any) -> yuio.io._IoState:
            # Keep the winner inside the build while the others queue behind it.
            time.sleep(0.05)
            state = real_build_state(**kwargs)
            with record_lock:
                built.append(state)
            return state

        real_setattr = yuio.io._IoState.__setattr__

        def spy_setattr(self: yuio.io._IoState, name: str, value: object):
            if name == "theme":
                with record_lock:
                    applied.append(value)
            real_setattr(self, name, value)

        monkeypatch.setattr(yuio.io._IoState, "from_std_streams", slow_build_state)
        monkeypatch.setattr(yuio.io._IoState, "__setattr__", spy_setattr)

        themes = [yuio.theme.Theme() for _ in range(8)]
        barrier = threading.Barrier(len(themes))
        failures: list[BaseException] = []

        def configure(mine: yuio.theme.Theme):
            try:
                barrier.wait()
                yuio.io.setup(theme=mine, wrap_stdio=False)
            except BaseException as e:
                with record_lock:
                    failures.append(e)

        threads = [threading.Thread(target=configure, args=(t,)) for t in themes]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()

        assert failures == []
        assert len(built) == 1
        assert [t for t in themes if not any(a is t for a in applied)] == []

    def test_wrap_streams(self, monkeypatch: pytest.MonkeyPatch, ostream):
        monkeypatch.setattr("sys.stdout", ostream)
        monkeypatch.setattr("sys.stderr", ostream)

        yuio.io.setup(wrap_stdio=True)

        assert yuio.io.streams_wrapped()
        assert sys.stdout is not ostream
        assert sys.stdout._wrapped is ostream
        assert yuio.io.orig_stderr() is ostream
        assert sys.stderr is not ostream
        assert sys.stderr._wrapped is ostream
        assert yuio.io.orig_stdout() is ostream

        yuio.io.restore_streams()
        assert not yuio.io.streams_wrapped()
        assert sys.stdout is ostream
        assert sys.stderr is ostream
        assert yuio.io.orig_stdout() is ostream
        assert yuio.io.orig_stderr() is ostream

        yuio.io.restore_streams()
        assert not yuio.io.streams_wrapped()
        assert sys.stdout is ostream
        assert sys.stderr is ostream
        assert yuio.io.orig_stdout() is ostream
        assert yuio.io.orig_stderr() is ostream

    def test_wrap_streams_reports_a_falsy_original(
        self, monkeypatch: pytest.MonkeyPatch
    ):
        class FalsyStream(_MockedOStream):
            def __bool__(self) -> bool:
                return False

        ostream = FalsyStream()
        monkeypatch.setattr("sys.stdout", ostream)
        monkeypatch.setattr("sys.stderr", ostream)

        yuio.io.setup(wrap_stdio=True)

        assert yuio.io.orig_stdout() is ostream
        assert yuio.io.orig_stderr() is ostream

    def test_wrap_streams_not_tty(self, monkeypatch: pytest.MonkeyPatch, ostream):
        monkeypatch.setattr(ostream, "isatty", lambda: False)
        monkeypatch.setattr("sys.stdout", ostream)
        monkeypatch.setattr("sys.stderr", ostream)

        yuio.io.setup(wrap_stdio=True)

        assert yuio.io.streams_wrapped()
        assert sys.stdout is ostream
        assert yuio.io.orig_stderr() is ostream
        assert sys.stderr is ostream
        assert yuio.io.orig_stdout() is ostream

        yuio.io.restore_streams()
        assert not yuio.io.streams_wrapped()
        assert sys.stdout is ostream
        assert sys.stderr is ostream
        assert yuio.io.orig_stdout() is ostream
        assert yuio.io.orig_stderr() is ostream

        yuio.io.restore_streams()
        assert not yuio.io.streams_wrapped()
        assert sys.stdout is ostream
        assert sys.stderr is ostream
        assert yuio.io.orig_stdout() is ostream
        assert yuio.io.orig_stderr() is ostream

    def test_a_task_without_setup_wraps_the_streams(
        self, monkeypatch: pytest.MonkeyPatch, ostream
    ):
        monkeypatch.setattr("sys.stdout", ostream)
        monkeypatch.setattr("sys.stderr", ostream)

        with yuio.io.Task("Task"):
            assert yuio.io.streams_wrapped()
            assert sys.stdout._wrapped is ostream
            assert sys.stderr._wrapped is ostream

    def test_a_message_on_the_terminal_without_setup_wraps_the_streams(
        self, monkeypatch: pytest.MonkeyPatch, ostream
    ):
        monkeypatch.setattr("sys.stdout", ostream)
        monkeypatch.setattr("sys.stderr", ostream)

        yuio.io.info("meow")

        assert yuio.io.streams_wrapped()
        assert sys.stdout._wrapped is ostream

    def test_setup_leaves_the_streams_as_they_are_unless_told(
        self, monkeypatch: pytest.MonkeyPatch, ostream
    ):
        monkeypatch.setattr("sys.stdout", ostream)
        monkeypatch.setattr("sys.stderr", ostream)

        # The first one builds the task display, which wraps.
        yuio.io.setup()
        assert yuio.io.streams_wrapped()

        yuio.io.setup()
        assert yuio.io.streams_wrapped()

        yuio.io.restore_streams()
        yuio.io.setup()
        assert not yuio.io.streams_wrapped()
        assert sys.stdout is ostream

    def test_setup_wraps_and_unwraps_when_told(
        self, monkeypatch: pytest.MonkeyPatch, ostream
    ):
        monkeypatch.setattr("sys.stdout", ostream)
        monkeypatch.setattr("sys.stderr", ostream)

        yuio.io.setup(wrap_stdio=True)
        assert yuio.io.streams_wrapped()

        yuio.io.setup(wrap_stdio=False)
        assert not yuio.io.streams_wrapped()
        assert sys.stdout is ostream
        assert sys.stderr is ostream

        # Unwrapped by request stays unwrapped.
        with yuio.io.Task("Task"):
            assert not yuio.io.streams_wrapped()

        yuio.io.setup(wrap_stdio=True)
        assert sys.stdout._wrapped is ostream

    def test_no_wrap_streams_on_a_cold_process(
        self, monkeypatch: pytest.MonkeyPatch, ostream
    ):
        monkeypatch.setattr("sys.stdout", ostream)
        monkeypatch.setattr("sys.stderr", ostream)

        yuio.io.setup(wrap_stdio=False)

        assert yuio.io._state().display is not None
        assert not yuio.io.streams_wrapped()
        assert sys.stdout is ostream
        assert sys.stderr is ostream
        assert yuio.io.orig_stdout() is ostream
        assert yuio.io.orig_stderr() is ostream


_COLOR_ENV = (
    "NO_COLOR",
    "FORCE_NO_COLOR",
    "FORCE_COLOR",
    "YUIO_FORCE_FULL_TERM_SUPPORT",
    "TERM",
    "COLORTERM",
)


class _RedirectedStandardStreams:
    @pytest.fixture(autouse=True)
    def redirected(self, monkeypatch: pytest.MonkeyPatch, fresh_output_layer):
        # `io.StringIO`, not the mocks: the mocks report `isatty()` as True.
        self.stderr, self.stdout = io.StringIO(), io.StringIO()
        self._monkeypatch = monkeypatch
        for name in _COLOR_ENV:
            monkeypatch.delenv(name, raising=False)

    def _redirect(self):
        # Called from the test body: pytest reinstalls capture between setup and call.
        self._monkeypatch.setattr("sys.stderr", self.stderr)
        self._monkeypatch.setattr("sys.stdout", self.stdout)
        self._monkeypatch.setattr("sys.stdin", io.StringIO())


class TestSetupKnobs(_RedirectedStandardStreams):
    def test_a_color_level_reaches_the_default_terminals(self):
        self._redirect()

        yuio.io.setup(color=yuio.term.ColorSupport.ANSI_256, wrap_stdio=False)

        assert yuio.io.get_term().color_support is yuio.term.ColorSupport.ANSI_256
        assert yuio.io._state().stdout_term.color_support is (
            yuio.term.ColorSupport.ANSI_256
        )

    def test_a_later_setup_re_resolves_over_the_same_streams(
        self, monkeypatch: pytest.MonkeyPatch
    ):
        self._redirect()

        yuio.io.setup(wrap_stdio=False)
        before = yuio.io.stderr
        kinds = type(yuio.io.stderr), type(yuio.io.stdout)

        new_stderr, new_stdout = io.StringIO(), io.StringIO()
        monkeypatch.setattr("sys.stderr", new_stderr)
        monkeypatch.setattr("sys.stdout", new_stdout)
        yuio.io.setup(color=True, wrap_stdio=False)

        assert yuio.io.stderr is before
        assert yuio.io.get_term().ostream is self.stderr
        assert yuio.io._state().stdout_term.ostream is self.stdout
        assert yuio.io.get_term().color_support is yuio.term.ColorSupport.ANSI
        assert (type(yuio.io.stderr), type(yuio.io.stdout)) == kinds

        yuio.io.info("x")
        assert "x" in self.stderr.getvalue()
        assert new_stderr.getvalue() == ""

    def test_none_means_autodetect_again(self):
        self._redirect()

        yuio.io.setup(color=True, wrap_stdio=False)
        yuio.io.setup(color=None, wrap_stdio=False)

        assert yuio.io.get_term().color_support is yuio.term.ColorSupport.NONE

    def test_missing_keeps_the_previous_value(self):
        self._redirect()

        yuio.io.setup(color=True, wrap_stdio=False)
        yuio.io.setup(wrap_stdio=False)

        assert yuio.io.get_term().color_support is yuio.term.ColorSupport.ANSI

    def test_true_and_a_pinned_ansi_level_are_different_settings(
        self, monkeypatch: pytest.MonkeyPatch
    ):
        self._redirect()

        # `True` lets the environment raise the level; the enum pins it.
        monkeypatch.setenv("COLORTERM", "truecolor")
        yuio.io.setup(color=True, wrap_stdio=False)
        assert yuio.io.get_term().color_support is yuio.term.ColorSupport.ANSI_TRUE

        yuio.io.setup(color=yuio.term.ColorSupport.ANSI, wrap_stdio=False)
        assert yuio.io.get_term().color_support is yuio.term.ColorSupport.ANSI

    def test_the_environment_and_the_flag_combine_as_before(self):
        self._redirect()

        expected = {
            ((), None): yuio.term.ColorSupport.NONE,
            (("NO_COLOR",), None): yuio.term.ColorSupport.NONE,
            (("FORCE_COLOR",), None): yuio.term.ColorSupport.ANSI,
            (
                ("NO_COLOR",),
                yuio.app._prescan(["--color"])[0],
            ): yuio.term.ColorSupport.ANSI,
            (
                ("FORCE_COLOR",),
                yuio.app._prescan(["--no-color"])[0],
            ): yuio.term.ColorSupport.NONE,
        }
        for (env, flag), level in expected.items():
            # Each row is a process of its own: resolution happens once per state.
            with pytest.MonkeyPatch.context() as mp:
                mp.setattr("yuio.io._STATE", None)
                for name in env:
                    mp.setenv(name, "1")
                yuio.io.setup(color=flag, wrap_stdio=False)
                assert yuio.io.get_term().color_support is level, (env, flag)
                yuio.io._display().stop()

    def test_full_term_support_reaches_the_default_streams_only(
        self, monkeypatch: pytest.MonkeyPatch
    ):
        self._redirect()

        monkeypatch.setenv("YUIO_FORCE_FULL_TERM_SUPPORT", "1")
        yuio.io.setup(wrap_stdio=False)

        term = yuio.io.get_term()
        assert term.color_support is yuio.term.ColorSupport.ANSI_TRUE
        assert term.is_unicode is True
        assert (
            yuio.term.get_term_from_stream(io.StringIO()).color_support
            is yuio.term.ColorSupport.NONE
        )

        yuio.io.setup(color=False, wrap_stdio=False)
        assert yuio.io.get_term().color_support is yuio.term.ColorSupport.NONE

    def test_a_later_setup_changes_the_answer(self):
        self._redirect()

        yuio.io.setup(interactive=True, wrap_stdio=False)
        assert yuio.io.interactive()

        yuio.io.setup(interactive=False, wrap_stdio=False)
        assert not yuio.io.interactive()

    def test_a_setup_that_changes_nothing_leaves_the_display_alone(
        self, monkeypatch: pytest.MonkeyPatch
    ):
        self._redirect()

        yuio.io.setup(color=True, wrap_stdio=False)
        calls: list[object] = []
        monkeypatch.setattr(
            yuio.io._Display, "reconfigure", lambda self, *a: calls.append(a)
        )

        yuio.io.setup(color=True, wrap_stdio=False)

        assert calls == []


class TestColorSetting(_RedirectedStandardStreams):
    @pytest.mark.parametrize(
        "color", [None, True, False, yuio.term.ColorSupport.ANSI_256]
    )
    def test_the_setting_is_what_setup_was_given(
        self, color, monkeypatch: pytest.MonkeyPatch
    ):
        self._redirect()
        monkeypatch.setenv("NO_COLOR", "1")

        yuio.io.setup(color=color, wrap_stdio=False)

        assert yuio.io.get_color_setting() is color

    def test_without_setup_the_setting_is_none(self):
        self._redirect()

        assert yuio.io.get_color_setting() is None
        assert yuio.io._state().display is None

    @pytest.mark.linux
    @pytest.mark.darwin
    def test_only_a_standard_stream_on_the_controlling_terminal_reads_term(
        self, monkeypatch: pytest.MonkeyPatch
    ):
        self._redirect()
        monkeypatch.setattr("yuio.term._is_ctty", lambda stream: stream is self.stderr)
        monkeypatch.setenv("COLORTERM", "truecolor")

        yuio.io.setup(wrap_stdio=False)

        assert yuio.io.get_term().color_support is yuio.term.ColorSupport.ANSI_TRUE
        assert yuio.io._state().stdout_term.color_support is (
            yuio.term.ColorSupport.NONE
        )

    @pytest.mark.linux
    @pytest.mark.darwin
    def test_forced_color_on_a_redirected_stream_takes_the_environments_level(
        self, monkeypatch: pytest.MonkeyPatch
    ):
        self._redirect()
        monkeypatch.setenv("COLORTERM", "truecolor")
        monkeypatch.setenv("FORCE_COLOR", "1")

        yuio.io.setup(wrap_stdio=False)

        assert yuio.io.get_term().color_support is yuio.term.ColorSupport.ANSI_TRUE

    def test_forced_color_in_ci_takes_the_vendors_level(
        self, monkeypatch: pytest.MonkeyPatch
    ):
        self._redirect()
        monkeypatch.setattr("yuio.term._IN_CI", None)
        monkeypatch.setenv("GITHUB_ACTIONS", "true")

        yuio.io.setup(color=True, wrap_stdio=False)
        assert yuio.io.get_term().color_support is yuio.term.ColorSupport.ANSI_TRUE

        yuio.io.setup(color=None, wrap_stdio=False)
        assert yuio.io.get_term().color_support is yuio.term.ColorSupport.NONE

    def test_a_forced_prompt_resolves_the_tty_with_the_setting(
        self, monkeypatch: pytest.MonkeyPatch
    ):
        self._redirect()
        seen: list[object] = []
        monkeypatch.setattr(
            yuio.term, "get_tty", lambda *, color_support: seen.append(color_support)
        )

        yuio.io.setup(color=False, interactive=True, wrap_stdio=False)
        with pytest.raises(yuio.io.UserIoError):
            yuio.io.ask("Region?")

        assert seen == [False]

    def test_a_forced_prompt_resolves_the_tty_once_per_state(
        self, monkeypatch: pytest.MonkeyPatch
    ):
        self._redirect()
        seen: list[object] = []
        monkeypatch.setattr(
            yuio.term, "get_tty", lambda *, color_support: seen.append(color_support)
        )

        yuio.io.setup(color=False, interactive=True, wrap_stdio=False)
        for _ in range(2):
            with pytest.raises(yuio.io.UserIoError):
                yuio.io.ask("Region?")

        assert seen == [False]

    def test_a_changed_color_setting_resolves_the_tty_again(
        self, monkeypatch: pytest.MonkeyPatch
    ):
        self._redirect()
        seen: list[object] = []
        monkeypatch.setattr(
            yuio.term, "get_tty", lambda *, color_support: seen.append(color_support)
        )

        yuio.io.setup(color=False, interactive=True, wrap_stdio=False)
        with pytest.raises(yuio.io.UserIoError):
            yuio.io.ask("Region?")
        yuio.io.setup(color=True, wrap_stdio=False)
        with pytest.raises(yuio.io.UserIoError):
            yuio.io.ask("Region?")

        assert seen == [False, True]

    def test_a_channel_given_the_programs_setting_follows_it(self):
        self._redirect()

        yuio.io.setup(color=True, wrap_stdio=False)
        channel = yuio.io.MessageChannel.from_stream(
            io.StringIO(), color_support=yuio.io.get_color_setting()
        )

        assert channel.term.color_support is yuio.term.ColorSupport.ANSI

    @pytest.mark.linux
    @pytest.mark.darwin
    def test_a_channel_asked_to_detect_reads_term_on_the_controlling_terminal(
        self, monkeypatch: pytest.MonkeyPatch
    ):
        monkeypatch.setenv("COLORTERM", "truecolor")
        ours, theirs = io.StringIO(), io.StringIO()
        monkeypatch.setattr("yuio.term._is_ctty", lambda stream: stream is ours)

        detected = yuio.io.MessageChannel.from_stream(ours, color_support=None)
        elsewhere = yuio.io.MessageChannel.from_stream(theirs, color_support=None)

        assert detected.term.color_support is yuio.term.ColorSupport.ANSI_TRUE
        assert elsewhere.term.color_support is yuio.term.ColorSupport.NONE


class TestNoStandardInput(_RedirectedStandardStreams):
    # As under `pythonw.exe` or a windowed frozen build.

    def _redirect(self):
        super()._redirect()
        self._monkeypatch.setattr("sys.stdin", None)
        # No controlling terminal for a forced question to move to.
        self._monkeypatch.setattr("yuio.term._TTY_ISTREAM", None)

    def test_the_terminal_gets_a_closed_input_stream(self):
        self._redirect()

        term = yuio.io.get_term()

        assert term.istream.closed
        assert not term.istream_is_tty
        assert not yuio.io.interactive()

    def test_a_question_falls_back_to_its_default(self):
        self._redirect()

        assert yuio.io.ask("Region?", default="us-east") == "us-east"
        assert "the input stream is not a terminal" in self.stderr.getvalue()

    def test_a_forced_question_runs_out_of_input(self):
        self._redirect()

        yuio.io.setup(interactive=True, wrap_stdio=False)

        with pytest.raises(yuio.io.UserIoError, match="Unexpected end of input"):
            yuio.io.ask("Region?")
        assert yuio.io.ask("Region?", default="us-east") == "us-east"
        assert "the input stream ran out" in self.stderr.getvalue()
        yuio.io.wait_for_user()


class TestStateSideEffects(_RedirectedStandardStreams):
    def _unwrapped(self):
        return sys.stderr is self.stderr and sys.stdout is self.stdout

    def test_a_channel_over_a_file_touches_nothing(self):
        self._redirect()

        yuio.io.MessageChannel.from_stream(io.StringIO()).info("x")
        assert self._unwrapped()
        assert yuio.io._STATE is None or yuio.io._STATE.display is None

    def test_reading_a_module_channel_wraps_nothing(self):
        self._redirect()

        _ = yuio.io.stderr
        assert self._unwrapped()
        assert yuio.io._state().display is None

    def test_get_theme_wraps_nothing(self):
        self._redirect()

        yuio.io.get_theme()
        assert self._unwrapped()
        assert yuio.io._state().display is None

    def test_get_term_builds_no_display(self):
        self._redirect()

        yuio.io.get_term()
        assert yuio.io._state().display is None

    def test_orig_streams_before_any_state(self):
        self._redirect()

        assert yuio.io.orig_stderr() is self.stderr
        assert yuio.io.orig_stdout() is self.stdout
        assert yuio.io.streams_wrapped() is False
        yuio.io.restore_streams()  # a no-op with no display

    def test_a_message_on_a_file_stderr_builds_no_display_and_wraps_nothing(self):
        self._redirect()

        yuio.io.info("x")
        assert yuio.io._state().display is None
        assert self._unwrapped()
        assert self.stderr.getvalue() == "x\n"

    def test_setup_builds_the_display_and_wraps_only_when_asked(self):
        self._redirect()

        yuio.io.setup(wrap_stdio=False)
        assert yuio.io._state().display is not None
        assert self._unwrapped()


class TestThemeAdaptation:
    @pytest.fixture(autouse=True)
    def redirected(
        self,
        monkeypatch: pytest.MonkeyPatch,
        term_device: int,
        fresh_output_layer: None,
    ):
        self.stderr = _MockedOStream(device=term_device)
        self.stdout = _MockedOStream()
        self.stdin = _MockedIStream(device=term_device)
        self._monkeypatch = monkeypatch
        monkeypatch.setattr(yuio.term, "_TTY_SETUP_PERFORMED", True)
        monkeypatch.setattr(yuio.term, "_TTY_OSTREAM", self.stderr)
        monkeypatch.setattr(yuio.term, "_TTY_ISTREAM", self.stdin)
        for name in _COLOR_ENV:
            monkeypatch.delenv(name, raising=False)
        # With no flag, `FORCE_COLOR` is what gives the mocked terminals a colour
        # level; the mocks report `isatty()` as True.
        monkeypatch.setenv("FORCE_COLOR", "1")
        self.queries: list[object] = []
        monkeypatch.setattr(
            yuio.term,
            "query_terminal_palette",
            lambda t: self.queries.append(t) or _PALETTE,
        )

    def _redirect(self):
        # Called from the test body: pytest reinstalls capture between setup and call.
        self._monkeypatch.setattr("sys.stderr", self.stderr)
        self._monkeypatch.setattr("sys.stdout", self.stdout)
        self._monkeypatch.setattr("sys.stdin", self.stdin)

    def _first_touch(self, theme: yuio.theme.Theme) -> yuio.io._IoState:
        # The state a first touch builds, with a theme of the test's choosing.
        state = yuio.io._IoState.from_std_streams(
            theme=theme, color=None, interactive=None
        )
        self._monkeypatch.setattr("yuio.io._STATE", state)
        return state

    class Marking(yuio.theme.Theme):
        calls: list[tuple[object, object]] = []

        def for_term(self, term, palette, /):
            theme = super().for_term(term, palette)
            self.calls.append((term.ostream, palette))
            theme.marked = True  # type: ignore
            return theme

    def test_for_term_runs_once_for_stderr_and_once_for_stdout_on_another_device(self):
        self._redirect()

        theme = self.Marking()
        theme.calls.clear()
        yuio.io.setup(theme=theme, wrap_stdio=False)

        assert [o for o, _ in theme.calls] == [self.stderr, self.stdout]
        for channel in (yuio.io.stderr, yuio.io.stdout, yuio.io.SuspendOutput().stderr):
            assert getattr(channel.theme, "marked", False)

    def test_for_term_runs_once_when_both_streams_are_one_device(
        self, monkeypatch: pytest.MonkeyPatch, term_device: int
    ):
        self._redirect()

        monkeypatch.setattr("sys.stdout", _MockedOStream(device=term_device))
        theme = self.Marking()
        theme.calls.clear()
        yuio.io.setup(theme=theme, wrap_stdio=False)

        assert len(theme.calls) == 1
        assert yuio.io.stdout.theme is yuio.io.stderr.theme

    def test_a_user_channel_never_adapts(self):
        self._redirect()

        theme = self.Marking()
        theme.calls.clear()
        yuio.io.MessageChannel.from_stream(io.StringIO()).info("x")

        assert theme.calls == []
        assert self.queries == []

    def test_the_palette_is_queried_inside_setup(self):
        self._redirect()

        yuio.io.setup(color=True, wrap_stdio=False)
        assert len(self.queries) == 1
        yuio.io.info("x")
        assert len(self.queries) == 1

    def test_in_the_background_the_palette_is_not_queried(
        self, monkeypatch: pytest.MonkeyPatch
    ):
        self._redirect()

        monkeypatch.setattr(yuio.term, "is_foreground", lambda *_, **__: False)
        yuio.io.setup(color=True, wrap_stdio=False)
        assert self.queries == []

    def test_without_setup_the_palette_is_queried_when_a_theme_is_first_read(self):
        self._redirect()

        yuio.io.get_term()
        yuio.io.interactive()
        _ = yuio.io.stderr.term
        assert self.queries == []
        yuio.io.info("x")
        assert len(self.queries) == 1
        yuio.io.stdout.info("x")
        assert len(self.queries) == 1

    def test_a_file_channel_triggers_no_query(self):
        self._redirect()

        yuio.io.MessageChannel.from_stream(io.StringIO()).info("x")
        assert self.queries == []

    def test_with_stderr_redirected_nothing_is_queried(
        self, monkeypatch: pytest.MonkeyPatch
    ):
        self._redirect()

        monkeypatch.setattr("sys.stderr", _MockedOStream())
        yuio.io.setup(color=True, wrap_stdio=False)
        assert self.queries == []

    def test_a_second_pty_gets_no_palette(self):
        self._redirect()

        # The fixture's stdout is a second terminal-like stream on no device.
        theme = self.Marking()
        theme.calls.clear()
        yuio.io.setup(theme=theme, color=True, wrap_stdio=False)

        assert theme.calls[0] == (self.stderr, _PALETTE)
        assert theme.calls[1] == (self.stdout, None)

    def test_a_changed_color_re_adapts_and_re_queries(self):
        self._redirect()

        theme = self.Marking()
        theme.calls.clear()
        yuio.io.setup(theme=theme, color=True, wrap_stdio=False)
        yuio.io.setup(color=yuio.term.ColorSupport.ANSI_256, wrap_stdio=False)

        assert len(theme.calls) == 4
        assert len(self.queries) == 2

    def test_no_colour_means_no_query(self):
        self._redirect()

        yuio.io.setup(color=False, wrap_stdio=False)
        assert self.queries == []

    def test_the_terminal_asked_is_the_one_messages_go_to(self):
        self._redirect()

        yuio.io.setup(color=True, wrap_stdio=False)
        assert self.queries == [yuio.io.get_term()]

    def test_in_ci_nothing_is_queried(self, monkeypatch: pytest.MonkeyPatch):
        self._redirect()

        monkeypatch.setenv("GITHUB_ACTIONS", "true")
        monkeypatch.setattr(yuio.term, "_IN_CI", None)
        yuio.io.setup(color=True, wrap_stdio=False)
        assert self.queries == []

    def test_with_stdin_redirected_nothing_is_queried(
        self, monkeypatch: pytest.MonkeyPatch
    ):
        self._redirect()

        monkeypatch.setattr("sys.stdin", io.StringIO())
        yuio.io.setup(color=True, wrap_stdio=False)
        assert self.queries == []

    def test_with_interactivity_turned_off_nothing_is_queried(self):
        self._redirect()

        yuio.io.setup(color=True, interactive=False, wrap_stdio=False)
        assert self.queries == []

    def test_forced_interactivity_still_queries_a_terminal(self):
        self._redirect()

        yuio.io.setup(color=True, interactive=True, wrap_stdio=False)
        assert len(self.queries) == 1

    def test_forced_interactivity_does_not_query_past_a_redirected_stdin(
        self, monkeypatch: pytest.MonkeyPatch
    ):
        self._redirect()

        monkeypatch.setattr("sys.stdin", io.StringIO())
        yuio.io.setup(color=True, interactive=True, wrap_stdio=False)
        assert self.queries == []

    def test_a_changed_interactive_setting_asks_again(self):
        self._redirect()

        theme = self.Marking()
        theme.calls.clear()
        yuio.io.setup(theme=theme, color=True, interactive=False, wrap_stdio=False)
        yuio.io.setup(interactive=None, wrap_stdio=False)

        assert [palette for _, palette in theme.calls][::2] == [None, _PALETTE]

    def test_two_threads_touching_the_channels_both_see_adapted_themes(self):
        self._redirect()

        class Slow(self.Marking):
            def for_term(self, term, palette, /):
                time.sleep(0.05)
                return super().for_term(term, palette)

        self._first_touch(Slow())
        seen: list[bool] = []

        def touch(name: str):
            channel = getattr(yuio.io, name)
            seen.append(getattr(channel.theme, "marked", False))

        threads = [
            threading.Thread(target=touch, args=(n,)) for n in ("stderr", "stdout")
        ]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        assert seen == [True, True]

    def test_a_question_that_is_the_first_call_renders_with_the_adapted_theme(self):
        self._redirect()

        theme = self.Marking()
        theme.calls.clear()
        pin_prompt_state(self._first_touch(theme), PromptState.INPUT_NOT_A_TERMINAL)

        assert yuio.io.ask("Q?", default="d") == "d"
        assert getattr(yuio.io.stderr.theme, "marked", False)

    def test_a_for_term_that_raises_propagates_every_time(self):
        self._redirect()

        class Broken(yuio.theme.Theme):
            def for_term(self, term, palette, /):
                raise RuntimeError("boom from for_term")

        with pytest.raises(RuntimeError, match="boom from for_term"):
            yuio.io.setup(theme=Broken(), wrap_stdio=False)

        with pytest.raises(RuntimeError, match="boom from for_term"):
            yuio.io.info("x")
        with pytest.raises(RuntimeError, match="boom from for_term"):
            yuio.io.info("x")

    def test_a_reconfigure_whose_theme_raises_leaves_one_terminal_everywhere(self):
        self._redirect()

        class Broken(yuio.theme.Theme):
            def for_term(self, term, palette, /):
                raise RuntimeError("boom from for_term")

        yuio.io.setup(wrap_stdio=False)
        with pytest.raises(RuntimeError, match="boom from for_term"):
            yuio.io.setup(
                theme=Broken(),
                color=yuio.term.ColorSupport.ANSI_256,
                wrap_stdio=False,
            )

        state = yuio.io._state()
        assert yuio.io.get_term().color_support is yuio.term.ColorSupport.ANSI_256
        assert yuio.io.stderr.term is yuio.io.get_term()
        assert state.stderr_bypass_channel.term is yuio.io.get_term()
        assert yuio.io.stdout.term is state.stdout_term

    def test_a_for_term_that_asks_for_the_theme_gets_the_base(self):
        self._redirect()

        seen: list[object] = []

        class Nosy(yuio.theme.Theme):
            def for_term(self, term, palette, /):
                seen.append(yuio.io.get_theme())
                return super().for_term(term, palette)

        theme = Nosy()
        yuio.io.setup(theme=theme, wrap_stdio=False)

        assert seen
        assert all(s is theme for s in seen)

    def test_a_display_built_by_a_log_handler_during_the_push_ends_up_adapted(self):
        self._redirect()

        class Logging(self.Marking):
            def for_term(self, term, palette, /):
                yuio._logger.warning("during the push")
                return super().for_term(term, palette)

        handler = yuio.io.Handler()
        yuio._logger.addHandler(handler)
        try:
            self._first_touch(Logging())
            yuio.io.get_theme()
        finally:
            yuio._logger.removeHandler(handler)

        display = yuio.io._state().display
        assert display is not None
        assert getattr(display.theme, "marked", False)

    def test_a_query_that_raises_yields_none_one_warning_and_no_recursion(
        self, monkeypatch: pytest.MonkeyPatch
    ):
        self._redirect()

        def boom(term):
            raise TimeoutError("no answer")

        monkeypatch.setattr(yuio.term, "query_terminal_palette", boom)
        records: list[logging.LogRecord] = []

        class Capture(logging.Handler):
            def emit(self, record: logging.LogRecord):
                records.append(record)

        handler = yuio.io.Handler()
        capture = Capture()
        yuio._logger.addHandler(handler)
        yuio._logger.addHandler(capture)
        try:
            yuio.io.setup(color=True, wrap_stdio=False)
        finally:
            yuio._logger.removeHandler(handler)
            yuio._logger.removeHandler(capture)

        assert yuio.io._state().palette() is None
        assert len(records) == 1
        assert records[0].exc_info is not None


class TestReconfigureOrder:
    def test_tasks_are_cleared_under_the_old_terminal_before_the_swap(
        self, io_mocker: IOMocker, monkeypatch: pytest.MonkeyPatch
    ):
        events: list[str] = []
        display = yuio.io._display()
        original_clear = display._clear_tasks

        def clear():
            events.append(f"clear:{display._term.color_support.name}")
            original_clear()

        monkeypatch.setattr(display, "_clear_tasks", clear)

        with io_mocker.mock():
            with yuio.io.Task("Task"):
                yuio.io.setup(color=yuio.term.ColorSupport.NONE, wrap_stdio=False)
                events.append(f"after:{display._term.color_support.name}")

        assert events[0] == "clear:ANSI_TRUE"
        assert "after:NONE" in events

    def test_reconfigure_drops_the_cached_tick_rate(
        self, term: yuio.term.InteractiveTerm
    ):
        class Slow(yuio.theme.Theme):
            spinner_update_rate_ms = 200

        class Fast(yuio.theme.Theme):
            spinner_update_rate_ms = 50

        display = yuio.io._display()
        display.reconfigure(term, Slow())
        assert display._update_rate_us == 200_000

        display.reconfigure(term, Fast())

        assert display._update_rate_us == 50_000


def _sigcont_handler():
    return signal.getsignal(signal.SIGCONT) if hasattr(signal, "SIGCONT") else None


def _fail_refresh_thread_start(monkeypatch: pytest.MonkeyPatch) -> threading.Event:
    real_start = threading.Thread.start
    failing = threading.Event()
    failing.set()

    def start(self: threading.Thread):
        if self.name == "yuio_io_task_refresh" and failing.is_set():
            raise RuntimeError("can't start new thread")
        return real_start(self)

    monkeypatch.setattr(threading.Thread, "start", start)
    return failing


def _count_setup_sigcont_attempts(
    monkeypatch: pytest.MonkeyPatch,
) -> _t.Callable[[], int]:
    attempts = 0
    real_setup_sigcont = yuio.io._Display._setup_sigcont

    def counting_setup_sigcont(self: yuio.io._Display):
        nonlocal attempts
        attempts += 1
        return real_setup_sigcont(self)

    monkeypatch.setattr(yuio.io._Display, "_setup_sigcont", counting_setup_sigcont)
    return lambda: attempts


@pytest.mark.usefixtures("fresh_output_layer")
class TestFirstTouch:
    def test_str_on_worker_thread(self):
        with concurrent.futures.ThreadPoolExecutor(1) as executor:
            result = executor.submit(
                lambda: str(yuio.string.Format("hello %s", "world"))
            ).result()

        assert result == "hello world"

    def test_message_on_worker_thread(self, monkeypatch: pytest.MonkeyPatch):
        stderr = io.StringIO()
        monkeypatch.setattr("sys.stdout", io.StringIO())
        monkeypatch.setattr("sys.stderr", stderr)
        monkeypatch.setattr("sys.stdin", io.StringIO())

        with concurrent.futures.ThreadPoolExecutor(1) as executor:
            executor.submit(yuio.io.info, "hello").result()

        assert stderr.getvalue() == "hello\n"

    def test_reading_a_channels_term_on_worker_thread(self):
        with concurrent.futures.ThreadPoolExecutor(1) as executor:
            result = executor.submit(lambda: yuio.io.stderr.term).result()

        assert isinstance(result, yuio.term.Term)

    def test_setup_on_worker_thread(self, monkeypatch: pytest.MonkeyPatch):
        stderr = io.StringIO()
        monkeypatch.setattr("sys.stdout", io.StringIO())
        monkeypatch.setattr("sys.stderr", stderr)
        monkeypatch.setattr("sys.stdin", io.StringIO())

        with concurrent.futures.ThreadPoolExecutor(1) as executor:
            executor.submit(yuio.io.setup, wrap_stdio=False).result()

        assert yuio.io.stderr.term.ostream is stderr

    def test_a_touch_while_the_build_runs_waits_for_the_channels(
        self, monkeypatch: pytest.MonkeyPatch
    ):
        monkeypatch.setattr("sys.stdout", io.StringIO())
        monkeypatch.setattr("sys.stderr", io.StringIO())
        monkeypatch.setattr("sys.stdin", io.StringIO())

        make_std_channels = yuio.io._make_std_channels
        building = threading.Event()
        finish = threading.Event()

        def slow_make_std_channels(term, task_ostream, **kwargs):
            building.set()
            finish.wait(5)
            return make_std_channels(term, task_ostream, **kwargs)

        monkeypatch.setattr("yuio.io._make_std_channels", slow_make_std_channels)

        def touch():
            assert building.wait(5)
            return yuio.io.stdout

        with concurrent.futures.ThreadPoolExecutor(2) as executor:
            builder = executor.submit(lambda: yuio.io.stderr)
            late = executor.submit(touch)
            assert building.wait(5)
            # Let the late arrival reach the accessor while the builder is mid-publish.
            time.sleep(0.05)
            finish.set()

            assert isinstance(builder.result(), yuio.io.MessageChannelBase)
            assert isinstance(late.result(), yuio.io.MessageChannelBase)

    def test_str_on_main_thread_does_not_start_background_updates(self):
        handler_before = _sigcont_handler()

        assert str(yuio.string.Format("hello %s", "world")) == "hello world"

        assert yuio.io._display()._thread is None
        assert _sigcont_handler() is handler_before

    def test_stop_after_failed_background_thread_start_does_not_raise(
        self,
        term: yuio.term.Term,
        theme: yuio.theme.Theme,
        monkeypatch: pytest.MonkeyPatch,
    ):
        _fail_refresh_thread_start(monkeypatch)
        destination = yuio.io._Display(term, theme, enable_bg_updates=True)

        with pytest.raises(RuntimeError):
            destination.print(["hello\n"])

        destination.stop()

    def test_background_thread_starts_after_an_earlier_start_failed(
        self,
        term: yuio.term.Term,
        theme: yuio.theme.Theme,
        monkeypatch: pytest.MonkeyPatch,
    ):
        failing = _fail_refresh_thread_start(monkeypatch)
        destination = yuio.io._Display(term, theme, enable_bg_updates=True)
        with pytest.raises(RuntimeError):
            destination.print(["hello\n"])
        failing.clear()

        destination.print(["hello\n"])

        try:
            assert destination._thread is not None
            assert destination._thread.is_alive()
        finally:
            destination.stop()

    def test_repeated_output_starts_the_background_thread_only_once(
        self, term: yuio.term.Term, theme: yuio.theme.Theme
    ):
        destination = yuio.io._Display(term, theme, enable_bg_updates=True)

        try:
            destination.print(["one\n"])
            thread = destination._thread
            destination.print(["two\n"])

            assert thread is not None
            assert destination._thread is thread
        finally:
            destination.stop()

    def test_sigcont_setup_is_not_retried_when_platform_has_no_sigcont(
        self,
        term: yuio.term.Term,
        theme: yuio.theme.Theme,
        monkeypatch: pytest.MonkeyPatch,
    ):
        monkeypatch.delattr(signal, "SIGCONT", raising=False)
        attempts = _count_setup_sigcont_attempts(monkeypatch)
        destination = yuio.io._Display(term, theme, enable_bg_updates=True)

        try:
            destination.print(["one\n"])
            destination.print(["two\n"])
        finally:
            destination.stop()

        assert attempts() == 1

    def test_sigcont_setup_is_not_retried_on_worker_thread_without_sigcont(
        self,
        term: yuio.term.Term,
        theme: yuio.theme.Theme,
        monkeypatch: pytest.MonkeyPatch,
    ):
        monkeypatch.delattr(signal, "SIGCONT", raising=False)
        attempts = _count_setup_sigcont_attempts(monkeypatch)
        destination = yuio.io._Display(term, theme, enable_bg_updates=True)

        try:
            with concurrent.futures.ThreadPoolExecutor(1) as executor:
                executor.submit(destination.print, ["one\n"]).result()
                executor.submit(destination.print, ["two\n"]).result()
        finally:
            destination.stop()

        assert attempts() == 1

    @pytest.mark.linux
    @pytest.mark.darwin
    def test_stop_leaves_sigcont_handler_alone_when_platform_had_no_sigcont(
        self,
        term: yuio.term.Term,
        theme: yuio.theme.Theme,
        monkeypatch: pytest.MonkeyPatch,
    ):
        with monkeypatch.context() as no_sigcont:
            no_sigcont.delattr(signal, "SIGCONT")
            destination = yuio.io._Display(term, theme, enable_bg_updates=True)
            destination.print(["hello\n"])
        handler_before = signal.getsignal(signal.SIGCONT)

        destination.stop()

        assert signal.getsignal(signal.SIGCONT) is handler_before

    @pytest.mark.linux
    @pytest.mark.darwin
    def test_stop_does_not_raise_when_sigcont_disappears_after_install(
        self,
        term: yuio.term.Term,
        theme: yuio.theme.Theme,
        monkeypatch: pytest.MonkeyPatch,
    ):
        handler_before = signal.getsignal(signal.SIGCONT)
        destination = yuio.io._Display(term, theme, enable_bg_updates=True)
        destination.print(["hello\n"])

        try:
            with monkeypatch.context() as no_sigcont:
                no_sigcont.delattr(signal, "SIGCONT")

                destination.stop()
        finally:
            signal.signal(signal.SIGCONT, handler_before)

    @pytest.mark.linux
    @pytest.mark.darwin
    def test_unknown_sigcont_handler_is_left_in_place(
        self,
        term: yuio.term.Term,
        theme: yuio.theme.Theme,
        monkeypatch: pytest.MonkeyPatch,
    ):
        # `getsignal` returns `None` for a handler installed before the interpreter
        # started.
        handler_before = signal.getsignal(signal.SIGCONT)
        real_getsignal = signal.getsignal

        with monkeypatch.context() as unknown_handler:
            unknown_handler.setattr(
                signal,
                "getsignal",
                lambda sig: None if sig == signal.SIGCONT else real_getsignal(sig),
            )
            destination = yuio.io._Display(term, theme, enable_bg_updates=True)
            destination.print(["hello\n"])

            destination.stop()

        assert signal.getsignal(signal.SIGCONT) is handler_before

    @pytest.mark.linux
    @pytest.mark.darwin
    def test_falsy_previous_sigcont_handler_is_chained_to(
        self,
        term: yuio.term.Term,
        theme: yuio.theme.Theme,
    ):
        class FalsyHandler:
            def __init__(self):
                self.called = False

            def __bool__(self):
                return False

            def __call__(self, sig: int, frame: object):
                self.called = True

        prev_handler = FalsyHandler()
        handler_before = signal.getsignal(signal.SIGCONT)
        signal.signal(signal.SIGCONT, prev_handler)
        try:
            destination = yuio.io._Display(term, theme, enable_bg_updates=True)
            try:
                destination.print(["hello\n"])

                os.kill(os.getpid(), signal.SIGCONT)
                # The interpreter runs the handler between bytecodes.
                for _ in range(100):
                    if prev_handler.called:
                        break
                    time.sleep(0.01)
            finally:
                destination.stop()
        finally:
            signal.signal(signal.SIGCONT, handler_before)

        assert prev_handler.called

    @pytest.mark.linux
    @pytest.mark.darwin
    def test_setup_on_main_thread_installs_sigcont_handler(
        self, monkeypatch: pytest.MonkeyPatch
    ):
        monkeypatch.setattr("sys.stdout", io.StringIO())
        monkeypatch.setattr("sys.stderr", io.StringIO())
        monkeypatch.setattr("sys.stdin", io.StringIO())
        handler_before = signal.getsignal(signal.SIGCONT)

        yuio.io.setup(wrap_stdio=False)

        assert signal.getsignal(signal.SIGCONT) is not handler_before

    @pytest.mark.linux
    @pytest.mark.darwin
    def test_sigcont_installed_after_first_output_on_worker_thread(
        self, monkeypatch: pytest.MonkeyPatch
    ):
        # stderr must be a tty for the signal hook to be installed.
        monkeypatch.setattr("sys.stdout", io.StringIO())
        monkeypatch.setattr("sys.stderr", _MockedOStream())
        monkeypatch.setattr("sys.stdin", io.StringIO())
        handler_before = signal.getsignal(signal.SIGCONT)

        with concurrent.futures.ThreadPoolExecutor(1) as executor:
            executor.submit(yuio.io.info, "from worker").result()
        assert signal.getsignal(signal.SIGCONT) is handler_before

        yuio.io.info("from main")

        assert signal.getsignal(signal.SIGCONT) is not handler_before

    def test_output_after_stop_does_not_start_background_thread(
        self, term: yuio.term.Term, theme: yuio.theme.Theme
    ):
        destination = yuio.io._Display(term, theme, enable_bg_updates=True)
        destination.stop()

        destination.print(["hello\n"])

        assert destination._thread is None

    def test_task_on_worker_thread_starts_background_updates(
        self, term: yuio.term.Term, install_output: InstallOutput
    ):
        destination = install_output(term, enable_bg_updates=True).display
        handler_before = _sigcont_handler()

        def work():
            with yuio.io.Task("working"):
                pass

        try:
            with concurrent.futures.ThreadPoolExecutor(1) as executor:
                executor.submit(work).result()

            assert destination._thread is not None
            assert _sigcont_handler() is handler_before
        finally:
            destination.stop()

    @pytest.mark.linux
    @pytest.mark.darwin
    def test_stop_restores_previous_sigcont_handler(
        self, monkeypatch: pytest.MonkeyPatch
    ):
        monkeypatch.setattr("sys.stdout", io.StringIO())
        monkeypatch.setattr("sys.stderr", _MockedOStream())
        monkeypatch.setattr("sys.stdin", io.StringIO())
        handler_before = signal.getsignal(signal.SIGCONT)
        yuio.io.info("from main")
        assert signal.getsignal(signal.SIGCONT) is not handler_before

        yuio.io._display().stop()

        assert signal.getsignal(signal.SIGCONT) is handler_before


# Two handles on one terminal, so the takeover is observable.
_TAKEOVER_SNIPPET = textwrap.dedent("""
    import io
    import sys
    import tempfile

    device = tempfile.TemporaryFile()

    class _Tty(io.StringIO):
        def isatty(self):
            return True

        def fileno(self):
            return device.fileno()

    report = sys.__stdout__
    sys.stdout = _Tty()
    sys.stderr = _Tty()

    import yuio.io
    {setup}
    with yuio.io.Task("working"):
        print("PLAIN-PRINT-LINE")

    print("wrapped:", isinstance(sys.stdout, yuio.io._YuioOutputWrapper), file=report)
    landed = "PLAIN-PRINT-LINE" in yuio.io.orig_stdout().getvalue()
    print("landed:", landed, file=report)

    # Shutdown flushes the replacement stream, not `report`.
    report.flush()
""")


class TestWhoWrapsTheStreams:
    @pytest.mark.parametrize(
        ("setup", "wrapped"),
        [
            ("", True),
            ("yuio.io.setup()", True),
            ("yuio.io.setup(wrap_stdio=False)", False),
        ],
        ids=["no-setup", "setup", "setup-declines"],
    )
    def test_a_task_takes_over_the_programs_streams_unless_setup_declined(
        self, setup: str, wrapped: bool, tmp_path: pathlib.Path
    ):
        output = run_isolated_snippet(_TAKEOVER_SNIPPET.format(setup=setup), tmp_path)

        assert f"wrapped: {wrapped}" in output
        assert "landed: True" in output


class TestDegradedConfiguration:
    def test_a_theme_that_cannot_be_read_leaves_the_program_alone(
        self, tmp_path: pathlib.Path
    ):
        result = run_isolated_snippet(
            """
            import io
            import sys
            import warnings

            report = sys.__stdout__
            sys.stderr = io.StringIO()
            warnings.simplefilter("error")

            import yuio.io

            yuio.io.info("first")
            yuio.io.info("second")
            yuio.io.info("third")
            print("survived", file=report)
            print(sys.stderr.getvalue(), file=report)
            report.flush()
            """,
            tmp_path,
            {"YUIO_THEME_PATH": "/nonexistent/theme.json"},
        )

        assert "survived" in result
        assert "theme" not in result
        assert result.count("first") == 1
        assert result.count("second") == 1
        assert result.count("third") == 1


@pytest.mark.usefixtures("fresh_output_layer")
class TestStringConversion:
    def test_an_imported_output_layer_does_not_change_a_conversion(
        self, tmp_path: pathlib.Path
    ):
        output = run_isolated_snippet(
            """
            import json

            import yuio.io
            import yuio.string

            print(json.dumps(str(yuio.string.Hr())))
            """,
            tmp_path,
        )

        assert json.loads(output) == str(
            yuio.string.ReprContext.make_dummy().str(yuio.string.Hr())
        )

    def test_a_later_setup_does_not_change_what_the_next_conversion_renders(
        self, monkeypatch: pytest.MonkeyPatch
    ):
        monkeypatch.setattr("sys.stdout", io.StringIO())
        monkeypatch.setattr("sys.stderr", io.StringIO())
        monkeypatch.setattr("sys.stdin", io.StringIO())
        dashes, equals = yuio.theme.Theme(), yuio.theme.Theme()
        dashes.add_rule(
            "hr[weight=1]", yuio.theme.RULER(yuio.theme.RulerParts(middle="-"))
        )
        equals.add_rule(
            "hr[weight=1]", yuio.theme.RULER(yuio.theme.RulerParts(middle="="))
        )

        yuio.io.setup(theme=dashes, wrap_stdio=False)
        before = str(yuio.string.Hr())
        yuio.io.setup(theme=equals, wrap_stdio=False)
        after = str(yuio.string.Hr())

        assert before == after


@pytest.mark.usefixtures("fresh_output_layer")
class TestConversionIsInvariant:
    def test_the_same_value_renders_identically_whatever_was_configured(self):
        value = yuio.string.Hr()
        before = str(value)
        theme = yuio.theme.DefaultTheme()
        yuio.io.setup(theme=theme)
        after = str(value)

        assert before == after

    def test_it_renders_identically_on_a_worker_thread(self):
        value = yuio.string.Format("hello %s", "world")
        results = []
        t = threading.Thread(target=lambda: results.append(str(value)))
        t.start()
        t.join()

        assert results == [str(value)]


class TestFormattingLayerStandsAlone:
    def test_importing_the_formatting_layer_does_not_reach_the_output_layer(
        self, tmp_path: pathlib.Path
    ):
        # Windows has no `SIGCONT`, so the handler probe is inert there.
        result = run_isolated_snippet(
            """
            import signal
            import sys
            import threading

            import yuio.string

            rendered = str(yuio.string.Format("hello %s"))
            sigcont = getattr(signal, "SIGCONT", None)
            print("io_imported:", "yuio.io" in sys.modules)
            print("threads:", threading.active_count())
            print(
                "sigcont:",
                sigcont is None or signal.getsignal(sigcont) is signal.SIG_DFL,
            )
            print("rendered:", rendered)
            """,
            tmp_path,
        )

        assert "io_imported: False" in result
        assert "threads: 1" in result
        assert "sigcont: True" in result
        assert "rendered: hello %s" in result


class TestExitPath:
    def test_output_held_by_a_suspension_that_is_never_resumed_lands_at_exit(
        self, tmp_path: pathlib.Path
    ):
        result = run_isolated_snippet(
            """
            import atexit, io, sys

            class _Tty(io.StringIO):
                def isatty(self):
                    return True

            # The runner returns stdout only; copy the tty's contents there at exit.
            # `atexit` runs last in, first out, so this hook runs after the drain.
            report, tty = sys.stdout, _Tty()
            sys.stderr = tty
            atexit.register(lambda: (report.write(tty.getvalue()), report.flush()))

            import yuio.io
            yuio.io.SuspendOutput()          # entered, never resumed
            yuio.io.info("QUEUED-LINE")
            print("held:", "QUEUED-LINE" not in tty.getvalue())
            """,
            tmp_path,
        )

        assert "held: True" in result
        assert "QUEUED-LINE" in result

    @pytest.mark.linux
    @pytest.mark.darwin
    def test_teardown_completes_on_a_worker_thread(self, tmp_path: pathlib.Path):
        result = run_isolated_snippet(
            """
            import io, signal, sys, threading

            class _Tty(io.StringIO):
                def isatty(self):
                    return True

            # The signal hook goes in only when output reaches a terminal.
            sys.stderr = _Tty()

            import yuio.io

            # The worker's exception goes to the thread excepthook; the runner discards
            # stderr, so report on stdout.
            failures = []
            threading.excepthook = lambda args: failures.append(args.exc_type.__name__)

            yuio.io.info("build it")
            out = yuio.io._display()
            t = threading.Thread(target=out.stop)
            t.start(); t.join()

            print("teardown_raised:", failures)
            print("stopped:", out._stop)
            print(
                "handler_kept:",
                signal.getsignal(signal.SIGCONT) is not signal.SIG_DFL,
            )
            """,
            tmp_path,
        )

        assert "teardown_raised: []" in result
        assert "stopped: True" in result
        assert "handler_kept: True" in result


class _FrozenClock:
    """Freezes :func:`time.monotonic_ns`, which drives task update rate limiting."""

    def __init__(self, monkeypatch: pytest.MonkeyPatch):
        self.now_ns = 0
        monkeypatch.setattr("yuio.io.time.monotonic_ns", lambda: self.now_ns)

    def advance_us(self, us: int):
        self.now_ns += us * 1_000


def _count_term_pos_resets(
    destination: yuio.io._Display, monkeypatch: pytest.MonkeyPatch
) -> _t.Callable[[], int]:
    resets = 0
    real_prepare = destination.rc.prepare

    def counting_prepare(**kwargs: bool):
        nonlocal resets
        if kwargs.get("reset_term_pos"):
            resets += 1
        return real_prepare(**kwargs)

    monkeypatch.setattr(destination.rc, "prepare", counting_prepare)
    return lambda: resets


def _count_renders(
    destination: yuio.io._Display, monkeypatch: pytest.MonkeyPatch
) -> _t.Callable[[], int]:
    renders = 0
    real_render = destination.rc.render

    def counting_render():
        nonlocal renders
        renders += 1
        return real_render()

    monkeypatch.setattr(destination.rc, "render", counting_render)
    return lambda: renders


class TestSuspendResumeRedraw:
    @pytest.fixture
    def destination(
        self,
        term: yuio.term.Term,
        install_output: InstallOutput,
        monkeypatch: pytest.MonkeyPatch,
    ) -> yuio.io._Display:
        destination = install_output(term, enable_bg_updates=True).display
        # Tests drive the updater by hand.
        monkeypatch.setattr(destination, "_ensure_bg_updates", lambda: None)
        # Settle the themes, which replaces the render context, before a test
        # instruments it.
        yuio.io._state().adapted_themes()
        return destination

    def test_suspension_is_detected_when_the_update_is_rate_limited(
        self, destination: yuio.io._Display, monkeypatch: pytest.MonkeyPatch
    ):
        clock = _FrozenClock(monkeypatch)
        resets = _count_term_pos_resets(destination, monkeypatch)

        with yuio.io.Task("task"):
            destination._show_tasks(immediate_render=True)
            # A deadline already passed means the process was suspended.
            destination._show_tasks(deadline_ns=clock.now_ns)
            clock.advance_us(destination._update_rate_us)
            destination._show_tasks()

        assert resets() == 1

    def test_task_updates_are_rate_limited(
        self, destination: yuio.io._Display, monkeypatch: pytest.MonkeyPatch
    ):
        clock = _FrozenClock(monkeypatch)
        renders = _count_renders(destination, monkeypatch)

        with yuio.io.Task("task"):
            destination._show_tasks(immediate_render=True)
            renders_before = renders()

            destination._update_tasks()
            clock.advance_us(destination._update_rate_us - 1)
            destination._show_tasks()
            destination._show_tasks()
            renders_within_the_update_rate = renders()

            clock.advance_us(1)
            destination._show_tasks()
            renders_after_the_update_rate = renders()

        assert renders_within_the_update_rate == renders_before
        assert renders_after_the_update_rate == renders_before + 1

    def test_a_theme_given_to_a_later_setup_changes_the_task_update_rate(
        self, destination: yuio.io._Display, monkeypatch: pytest.MonkeyPatch
    ):
        class FastTheme(yuio.theme.Theme):
            spinner_update_rate_ms = 60

        clock = _FrozenClock(monkeypatch)

        with yuio.io.Task("task"):
            # Rendering under the old theme caches its update rate.
            destination._show_tasks(immediate_render=True)

            yuio.io.setup(theme=FastTheme(), wrap_stdio=False)
            # Setup replaces the render context, so the counter goes on the new one.
            renders = _count_renders(destination, monkeypatch)
            destination._show_tasks(immediate_render=True)
            renders_before = renders()

            destination._update_tasks()
            clock.advance_us(60_000 - 1)
            destination._show_tasks()
            renders_within_the_update_rate = renders()

            clock.advance_us(1)
            destination._show_tasks()
            renders_after_the_update_rate = renders()

        assert renders_within_the_update_rate == renders_before
        assert renders_after_the_update_rate == renders_before + 1


MESSAGE_CASES = [
    (
        "info",
        ("Bar.",),
        {},
        [
            "Bar.                ",
        ],
    ),
    (
        "warning",
        ("Bar.",),
        {},
        [
            "Bar.                ",
        ],
    ),
    (
        "success",
        ("Bar.",),
        {},
        [
            "Bar.                ",
        ],
    ),
    (
        "failure",
        ("Bar.",),
        {},
        [
            "Bar.                ",
        ],
    ),
    (
        "failure_with_tb",
        ("Bar.",),
        {},
        [
            "Bar.                ",
        ],
    ),
    (
        "error",
        ("Bar.",),
        {},
        [
            "Bar.                ",
        ],
    ),
    (
        "error_with_tb",
        ("Bar.",),
        {},
        [
            "Bar.                ",
        ],
    ),
    (
        "heading",
        ("Bar.",),
        {},
        [
            "⣿ Bar.              ",
        ],
    ),
    (
        "md",
        ("Bar.",),
        {},
        [
            "Bar.                ",
        ],
    ),
    (
        "rst",
        ("Bar.",),
        {},
        [
            "Bar.                ",
        ],
    ),
    (
        "hl",
        ('{"foo": 10}',),
        {"syntax": "json"},
        [
            '{"foo": 10}         ',
        ],
    ),
    (
        "br",
        (),
        {},
        [
            "                    ",
        ],
    ),
    (
        "hr",
        (),
        {},
        [
            "────────────────────",
        ],
    ),
    (
        "raw",
        (yuio.string.ColorizedString("Bar."),),
        {},
        [
            "Bar.                ",
        ],
    ),
]


MESSAGE_CALLS = [
    pytest.param(lambda **kwargs: yuio.io.info("meow", **kwargs), id="info"),
    pytest.param(lambda **kwargs: yuio.io.raw("meow", **kwargs), id="raw"),
    pytest.param(
        lambda **kwargs: yuio.io.MessageChannel(yuio.io.stderr.term).info(
            "meow", **kwargs
        ),
        id="channel-info",
    ),
    pytest.param(
        lambda **kwargs: yuio.io.MessageChannel(yuio.io.stderr.term).raw(
            "meow", **kwargs
        ),
        id="channel-raw",
    ),
]


class TestMessage:
    @pytest.mark.parametrize(("meth", "args", "kwargs", "expected"), MESSAGE_CASES)
    def test_simple(self, io_mocker: IOMocker, meth, args, kwargs, expected):
        io_mocker.expect_screen(
            [
                "Foo.                ",
                *expected,
            ]
        )

        with io_mocker.mock():
            yuio.io.info("Foo.")
            getattr(yuio.io, meth)(*args, **kwargs)

    def test_info(self, ostream: io.StringIO):
        yuio.io.info("foo bar!")
        assert RcCompare.from_commands(ostream.getvalue()) == RcCompare(
            [
                "foo bar!            ",
            ],
            [
                "cccccccc            ",
            ],
        )

    def test_info_wrap(self, ostream: io.StringIO):
        yuio.io.info("foo bar baz foo bar baz foo bar baz!")
        assert RcCompare.from_commands(ostream.getvalue()) == RcCompare(
            [
                "foo bar baz foo bar ",
                "baz foo bar baz!    ",
            ],
            [
                "ccccccccccccccccccc ",
                "cccccccccccccccc    ",
            ],
        )

    def test_info_args(self, ostream: io.StringIO):
        yuio.io.info("%s %s!", "foo", "bar")
        assert RcCompare.from_commands(ostream.getvalue()) == RcCompare(
            [
                "foo bar!            ",
            ],
            [
                "cccccccc            ",
            ],
        )

    def test_info_color_tags(self, ostream: io.StringIO):
        yuio.io.info("`%s` <c bold>%s</c>!", "<c green>foo</c>", "bar")
        assert RcCompare.from_commands(ostream.getvalue()) == RcCompare(
            [
                "<c green>foo</c> bar",
                "!                   ",
            ],
            [
                "mmmmmmmmmmmmmmmmcCCC",
                "c                   ",
            ],
        )

    def test_warning(self, ostream: io.StringIO):
        yuio.io.warning("foo bar!")
        assert RcCompare.from_commands(ostream.getvalue()) == RcCompare(
            [
                "foo bar!            ",
            ],
            [
                "yyyyyyyy            ",
            ],
        )

    def test_error(self, ostream: io.StringIO):
        yuio.io.error("foo bar!")
        assert RcCompare.from_commands(ostream.getvalue()) == RcCompare(
            [
                "foo bar!            ",
            ],
            [
                "rrrrrrrr            ",
            ],
        )

    def test_error_with_tb(self, ostream: io.StringIO, monkeypatch: pytest.MonkeyPatch):
        monkeypatch.setattr(
            "traceback.format_exception", lambda ty, val, tb: [f"{ty.__name__}: {val}"]
        )

        try:
            raise RuntimeError("something happened")
        except RuntimeError:
            yuio.io.error_with_tb("foo bar!")
        assert RcCompare.from_commands(ostream.getvalue()) == RcCompare(
            [
                "foo bar!            ",
                "  RuntimeError: some",
                "thing happened      ",
            ],
            [
                "rrrrrrrr            ",
                "                    ",
                "                    ",
            ],
        )

    def test_error_with_tb_manual(
        self, ostream: io.StringIO, monkeypatch: pytest.MonkeyPatch
    ):
        monkeypatch.setattr(
            "traceback.format_exception", lambda ty, val, tb: [f"{ty.__name__}: {val}"]
        )

        try:
            raise RuntimeError("something happened")
        except RuntimeError as e:
            yuio.io.error_with_tb("foo bar!", exc_info=(TypeError, e, e.__traceback__))
        assert RcCompare.from_commands(ostream.getvalue()) == RcCompare(
            [
                "foo bar!            ",
                "  TypeError: somethi",
                "ng happened         ",
            ],
            [
                "rrrrrrrr            ",
                "                    ",
                "                    ",
            ],
        )

    def test_failure(self, ostream: io.StringIO):
        yuio.io.failure("foo bar!")
        assert RcCompare.from_commands(ostream.getvalue()) == RcCompare(
            [
                "foo bar!            ",
            ],
            [
                "RRRRRRRR            ",
            ],
        )

    def test_failure_with_tb(
        self, ostream: io.StringIO, monkeypatch: pytest.MonkeyPatch
    ):
        monkeypatch.setattr(
            "traceback.format_exception", lambda ty, val, tb: [f"{ty.__name__}: {val}"]
        )

        try:
            raise RuntimeError("something happened")
        except RuntimeError:
            yuio.io.failure_with_tb("foo bar!")
        assert RcCompare.from_commands(ostream.getvalue()) == RcCompare(
            [
                "foo bar!            ",
                "  RuntimeError: some",
                "thing happened      ",
            ],
            [
                "RRRRRRRR            ",
                "                    ",
                "                    ",
            ],
        )

    def test_failure_with_tb_manual(
        self, ostream: io.StringIO, monkeypatch: pytest.MonkeyPatch
    ):
        monkeypatch.setattr(
            "traceback.format_exception", lambda ty, val, tb: [f"{ty.__name__}: {val}"]
        )

        try:
            raise RuntimeError("something happened")
        except RuntimeError as e:
            yuio.io.failure_with_tb(
                "foo bar!", exc_info=(TypeError, e, e.__traceback__)
            )
        assert RcCompare.from_commands(ostream.getvalue()) == RcCompare(
            [
                "foo bar!            ",
                "  TypeError: somethi",
                "ng happened         ",
            ],
            [
                "RRRRRRRR            ",
                "                    ",
                "                    ",
            ],
        )

    def test_failure_with_tb_manual_2(
        self, ostream: io.StringIO, monkeypatch: pytest.MonkeyPatch
    ):
        monkeypatch.setattr(
            "traceback.format_exception", lambda ty, val, tb: [f"{ty.__name__}: {val}"]
        )

        try:
            raise RuntimeError("something happened")
        except RuntimeError as e:
            yuio.io.failure_with_tb("foo bar!", exc_info=e)
        assert RcCompare.from_commands(ostream.getvalue()) == RcCompare(
            [
                "foo bar!            ",
                "  RuntimeError: some",
                "thing happened      ",
            ],
            [
                "RRRRRRRR            ",
                "                    ",
                "                    ",
            ],
        )

    def test_success(self, ostream: io.StringIO):
        yuio.io.success("foo bar!")
        assert RcCompare.from_commands(ostream.getvalue()) == RcCompare(
            [
                "foo bar!            ",
            ],
            [
                "gggggggg            ",
            ],
        )

    def test_heading(self, ostream: io.StringIO):
        yuio.io.heading("foo bar!")
        yuio.io.heading("foo bar 2!")
        yuio.io.heading("foo bar 3!", wrap=False)
        assert RcCompare.from_commands(ostream.getvalue()) == RcCompare(
            [
                "⣿ foo bar!          ",
                "⣿ foo bar 2!        ",
                "⣿ foo bar 3!        ",
            ],
            [
                "mm########          ",
                "mm##########        ",
                "mm##########        ",
            ],
        )

    def test_md(self, ostream: io.StringIO):
        yuio.io.md("# Foo!\n\n- bar\n- baz")
        assert RcCompare.from_commands(ostream.getvalue()) == RcCompare(
            [
                "⣿ Foo!              ",
                "                    ",
                "•   bar             ",
                "•   baz             ",
            ],
            [
                "mmCCCC              ",
                "                    ",
                "mmmmccc             ",
                "mmmmccc             ",
            ],
        )

    def test_br(self, ostream: io.StringIO):
        yuio.io.info("foo")
        yuio.io.br()
        yuio.io.info("bar")
        assert RcCompare.from_commands(ostream.getvalue()) == RcCompare(
            [
                "foo                 ",
                "                    ",
                "bar                 ",
            ],
            [
                "ccc                 ",
                "                    ",
                "ccc                 ",
            ],
        )

    def test_hr(self, ostream: io.StringIO):
        yuio.io.hr()
        yuio.io.hr(weight=2)
        yuio.io.hr("foo")
        assert RcCompare.from_commands(ostream.getvalue()) == RcCompare(
            [
                "────────────────────",
                "━━━━━━━━━━━━━━━━━━━━",
                "───────╴foo╶────────",
            ],
            [
                "mmmmmmmmmmmmmmmmmmmm",
                "mmmmmmmmmmmmmmmmmmmm",
                "mmmmmmmmcccmmmmmmmmm",
            ],
        )

    def test_hl(self, ostream):
        yuio.io.hl('{"foo": true}', syntax="json")
        assert RcCompare.from_commands(ostream.getvalue()) == RcCompare(
            [
                '{"foo": true}       ',
            ],
            [
                "ccccccccccccc       ",
            ],
        )

    def test_raw_err(self):
        with pytest.raises(ValueError, match=r"invalid exc_info"):
            yuio.io.raw("asd", exc_info=(1, 2, 3, 4))  # type: ignore

    @pytest.mark.parametrize("send", MESSAGE_CALLS)
    @pytest.mark.parametrize("name", ["term", "to_stdout", "to_stderr"])
    def test_a_destination_keyword_on_a_message_raises(
        self, name: str, send: _t.Callable[..., None]
    ):
        with pytest.raises(TypeError, match=name):
            send(**{name: True})

    @pytest.mark.parametrize("send", MESSAGE_CALLS)
    @pytest.mark.parametrize(
        "name", ["theme", "multiline", "highlighted", "max_depth", "width"]
    )
    def test_a_formatting_keyword_on_a_message_raises(
        self, name: str, send: _t.Callable[..., None]
    ):
        with pytest.raises(TypeError, match=name):
            send(**{name: None})


def _assert_silent(*streams: io.StringIO):
    assert [stream.getvalue() for stream in streams] == [""] * len(streams)


# `make_term` overrides for a redirected default channel.
_NOT_A_TERMINAL = {
    "color_support": yuio.term.ColorSupport.NONE,
    "ostream_is_tty": False,
    "istream_is_tty": False,
}
_REDIRECTED_OUTPUT = {
    "color_support": yuio.term.ColorSupport.NONE,
    "ostream_is_tty": False,
    "is_unicode": False,
}


class _SeparateDestinations:
    # Three separately observable destinations: the default channel, the terminal,
    # and the standard streams.

    @pytest.fixture
    def default_device(self) -> _t.Iterator[int]:
        # `same_device` compares OS devices, so each leg needs its own.
        with tempfile.TemporaryFile() as file:
            yield file.fileno()

    @pytest.fixture
    def default_ostream(self, default_device: int) -> io.StringIO:
        return _MockedOStream(device=default_device)

    @pytest.fixture
    def default_istream(self, default_device: int) -> _t.TextIO:
        return _MockedIStream(device=default_device)

    @pytest.fixture
    def default_term(
        self, default_ostream: io.StringIO, default_istream: _t.TextIO
    ) -> yuio.term.Term:
        return make_term(default_ostream, default_istream)

    @pytest.fixture
    def default_mocker(
        self,
        default_term: yuio.term.Term,
        theme: yuio.theme.Theme,
        width: int,
        height: int,
    ) -> IOMocker:
        return IOMocker(default_term, theme, width, height)

    @pytest.fixture
    def tty_color(self, term: yuio.term.InteractiveTerm) -> yuio.term.ColorSupport:
        # What `yuio.term.get_tty` resolves the mocked controlling terminal with.
        return term.color_support

    @pytest.fixture(autouse=True)
    def setup_io_separate(
        self,
        default_term: yuio.term.Term,
        install_output: InstallOutput,
        tty_color: yuio.term.ColorSupport,
    ):
        install_output(default_term, tty_color=tty_color)


class TestSeparateDestinations(_SeparateDestinations):
    def test_message_goes_to_the_default_channels_destination(
        self,
        default_ostream: io.StringIO,
        ostream: io.StringIO,
        stdout: io.StringIO,
        stderr: io.StringIO,
    ):
        yuio.io.info("meow")

        assert default_ostream.getvalue() == "\x1b[;36mmeow\x1b[m\n"
        _assert_silent(ostream, stdout, stderr)

    def test_message_to_stdout_goes_to_the_standard_output_stream(
        self,
        default_ostream: io.StringIO,
        ostream: io.StringIO,
        stdout: io.StringIO,
        stderr: io.StringIO,
    ):
        yuio.io.stdout.info("meow")

        # Plain: nothing forces colour on the standard streams.
        assert stdout.getvalue() == "meow\n"
        _assert_silent(default_ostream, ostream, stderr)

    def test_message_to_stderr_goes_to_the_standard_error_stream(
        self,
        default_ostream: io.StringIO,
        ostream: io.StringIO,
        stdout: io.StringIO,
        stderr: io.StringIO,
    ):
        # `yuio.io.stderr` points at `default_term` here, so use the real stderr stream.
        err = yuio.io.MessageChannel(yuio.term.get_term_from_stream(stderr))
        err.info("meow")

        assert stderr.getvalue() == "meow\n"
        _assert_silent(default_ostream, ostream, stdout)

    def test_message_to_a_dummy_terminal_is_not_re_routed(
        self,
        default_ostream: io.StringIO,
        ostream: io.StringIO,
        stdout: io.StringIO,
        stderr: io.StringIO,
    ):
        with pytest.raises(ValueError, match=r"closed file"):
            yuio.io.MessageChannel(yuio.term.Term(yuio.util.ClosedIO())).info("meow")

        _assert_silent(default_ostream, ostream, stdout, stderr)

    def test_message_to_a_read_only_terminal_is_not_re_routed(
        self,
        tmp_path: pathlib.Path,
        default_ostream: io.StringIO,
        ostream: io.StringIO,
        stdout: io.StringIO,
        stderr: io.StringIO,
    ):
        (path := tmp_path / "read-only").touch()
        with open(path, encoding="utf-8") as handle:
            with pytest.raises(io.UnsupportedOperation):
                yuio.io.MessageChannel(yuio.term.Term(handle)).info("meow")

        _assert_silent(default_ostream, ostream, stdout, stderr)

    def test_message_to_a_closed_terminal_is_not_re_routed(
        self,
        tmp_path: pathlib.Path,
        default_ostream: io.StringIO,
        ostream: io.StringIO,
        stdout: io.StringIO,
        stderr: io.StringIO,
    ):
        with open(tmp_path / "closed", "w", encoding="utf-8") as handle:
            pass

        with pytest.raises(ValueError, match=r"closed file"):
            yuio.io.MessageChannel(yuio.term.Term(handle)).info("meow")

        _assert_silent(default_ostream, ostream, stdout, stderr)

    def test_question_and_its_record_go_to_the_default_channels_destination(
        self,
        default_mocker: IOMocker,
        default_ostream: io.StringIO,
        ostream: io.StringIO,
        stdout: io.StringIO,
        stderr: io.StringIO,
    ):
        default_mocker.expect_screen(
            [
                "> Hello?            ",
                ">                   ",
                "f1 help             ",
                "                    ",
                "                    ",
            ],
        )
        default_mocker.expect_eq(lambda: ostream.getvalue(), "")
        default_mocker.text("Hii~")
        default_mocker.key(yuio.widget.Key.ENTER)

        with default_mocker.mock():
            assert yuio.io.ask("Hello?") == "Hii~"

        assert RcCompare.from_commands(default_ostream.getvalue()) == RcCompare(
            [
                "> Hello? Hii~       ",
            ],
        )
        _assert_silent(ostream, stdout, stderr)

    def test_wait_for_user_prompts_on_the_default_channels_destination(
        self,
        default_mocker: IOMocker,
        ostream: io.StringIO,
        stdout: io.StringIO,
        stderr: io.StringIO,
    ):
        default_mocker.expect_screen(
            [
                "> Press enter to    ",
                "  continue          ",
            ]
        )
        default_mocker.key(yuio.widget.Key.ENTER)

        with default_mocker.mock():
            yuio.io.wait_for_user()

        _assert_silent(ostream, stdout, stderr)


def _no_single_terminal(
    mp: pytest.MonkeyPatch, *, tty_istream: _t.TextIO | None
) -> io.StringIO:
    # `get_tty` declines, so a forced question falls back to the default channel.
    # Returns the standard input it would have read.
    mp.setattr("yuio.term._TTY_ISTREAM", tty_istream)
    mp.setattr("sys.stdin", stdin := io.StringIO("Hii~\n"))
    return stdin


class TestForcedInteractiveDestination(_SeparateDestinations):
    # `--interactive` with the default channel on its own terminal and `get_tty`
    # handing out `ostream`/`istream`.

    @pytest.fixture
    def prompt_state(self) -> PromptState:
        return PromptState.FORCED

    def test_a_question_and_its_record_go_to_the_terminal_device(
        self,
        io_mocker: IOMocker,
        default_ostream: io.StringIO,
        ostream: io.StringIO,
        stdout: io.StringIO,
        stderr: io.StringIO,
    ):
        io_mocker.expect_screen(
            [
                "> Hello?            ",
                ">                   ",
                "f1 help             ",
                "                    ",
                "                    ",
            ],
        )
        io_mocker.expect_eq(lambda: default_ostream.getvalue(), "")
        io_mocker.text("Hii~")
        io_mocker.key(yuio.widget.Key.ENTER)

        with io_mocker.mock():
            assert yuio.io.ask("Hello?") == "Hii~"

        assert RcCompare.from_commands(ostream.getvalue()) == RcCompare(
            [
                "> Hello? Hii~       ",
            ],
        )
        assert default_ostream.getvalue() == ""
        assert stdout.getvalue() == ""
        assert stderr.getvalue() == ""

    def test_wait_for_user_prompts_on_the_terminal_device(
        self,
        io_mocker: IOMocker,
        default_ostream: io.StringIO,
        stdout: io.StringIO,
        stderr: io.StringIO,
    ):
        io_mocker.expect_screen(
            [
                "> Press enter to    ",
                "  continue          ",
            ]
        )
        io_mocker.key(yuio.widget.Key.ENTER)

        with io_mocker.mock():
            yuio.io.wait_for_user()

        assert default_ostream.getvalue() == ""
        assert stdout.getvalue() == ""
        assert stderr.getvalue() == ""

    def test_an_ordinary_message_stays_on_the_default_channels_destination(
        self,
        default_ostream: io.StringIO,
        ostream: io.StringIO,
        stdout: io.StringIO,
        stderr: io.StringIO,
    ):
        yuio.io.info("meow")

        assert default_ostream.getvalue() == "\x1b[;36mmeow\x1b[m\n"
        _assert_silent(ostream, stdout, stderr)

    def test_a_question_falls_back_where_there_is_no_controlling_terminal(
        self,
        default_mocker: IOMocker,
        default_ostream: io.StringIO,
        stderr: io.StringIO,
        monkeypatch: pytest.MonkeyPatch,
    ):
        default_mocker.text("Hii~")
        default_mocker.key(yuio.widget.Key.ENTER)
        stdin = _no_single_terminal(monkeypatch, tty_istream=None)

        with default_mocker.mock():
            assert yuio.io.ask("Hello?") == "Hii~"

        assert RcCompare.from_commands(default_ostream.getvalue()) == RcCompare(
            [
                "> Hello? Hii~       ",
            ],
        )
        assert stderr.getvalue() == ""
        assert stdin.tell() == 0

    def test_a_question_falls_back_where_the_terminal_is_two_devices(
        self,
        default_mocker: IOMocker,
        default_ostream: io.StringIO,
        ostream: io.StringIO,
        stderr: io.StringIO,
        other_device: int,
        monkeypatch: pytest.MonkeyPatch,
    ):
        default_mocker.text("Hii~")
        default_mocker.key(yuio.widget.Key.ENTER)
        stdin = _no_single_terminal(
            monkeypatch, tty_istream=_MockedIStream(device=other_device)
        )

        with default_mocker.mock():
            assert yuio.io.ask("Hello?") == "Hii~"

        assert "Hello?" in default_ostream.getvalue()
        assert stderr.getvalue() == ""
        assert stdin.tell() == 0
        assert ostream.getvalue() == ""


class TestAChannelWritesToItsOwnDestination(_SeparateDestinations):
    def test_a_channel_over_a_file_does_not_reach_the_output_machinery(
        self,
        monkeypatch: pytest.MonkeyPatch,
        tmp_path: pathlib.Path,
    ):
        reached: list[str] = []
        monkeypatch.setattr(
            yuio.io._Display,
            "print",
            lambda self, lines, stream=None, **kwargs: reached.extend(lines),
        )
        path = tmp_path / "run.log"

        with open(path, "w") as file:
            yuio.io.MessageChannel.from_stream(file).info("meow")

        assert path.read_text() == "meow\n"
        assert reached == []

    def test_concurrent_messages_on_one_channel_arrive_whole(
        self, tmp_path: pathlib.Path
    ):
        path = tmp_path / "run.log"
        # Unbuffered, so text and newline are separate writes that can interleave.
        with io.TextIOWrapper(
            open(path, "wb", buffering=0), encoding="utf-8", write_through=True
        ) as file:
            channel = yuio.io.MessageChannel.from_stream(file, width=1000)
            barrier = threading.Barrier(8)

            def write(n: int):
                barrier.wait()
                for _ in range(50):
                    channel.info("%s", "x" * 400 + str(n))

            with concurrent.futures.ThreadPoolExecutor(8) as pool:
                for future in [pool.submit(write, n) for n in range(8)]:
                    future.result()

        lines = path.read_text().splitlines()
        assert len(lines) == 8 * 50
        assert all(re.fullmatch(r"x{400}\d", line) for line in lines)

    def test_a_channel_over_another_terminal_does_not_build_a_second_output(
        self, ostream: io.StringIO
    ):
        state = yuio.io._STATE
        other = _MockedOStream()
        channel = yuio.io.MessageChannel(
            yuio.term.InteractiveTerm(other, _MockedIStream(), ostream_is_tty=True)
        )

        channel.info("meow")

        assert other.getvalue() == "meow\n"
        assert ostream.getvalue() == ""
        assert yuio.io._STATE is state


class _ADestinationThatCannotBeWritten(_SeparateDestinations):
    # The default channel's stream is opened for reading, so every write fails.

    @pytest.fixture
    def default_ostream(self, tmp_path: pathlib.Path) -> _t.Iterator[_t.TextIO]:
        (path := tmp_path / "read-only").touch()
        with open(path, encoding="utf-8") as handle:
            yield handle


class TestAReportThatCannotBePlaced(_ADestinationThatCannotBeWritten):
    @pytest.fixture
    def prompt_state(self) -> PromptState:
        return PromptState.IN_CI

    def test_a_skipped_question_still_returns_its_value(
        self,
        ostream: io.StringIO,
        stdout: io.StringIO,
        stderr: io.StringIO,
    ):
        assert yuio.io.ask("Region?", default="us-east") == "us-east"

        _assert_silent(ostream, stdout, stderr)


class TestAPromptThatCannotBePlaced(_ADestinationThatCannotBeWritten):
    @pytest.fixture
    def default_term(
        self, default_ostream: io.StringIO, default_istream: _t.TextIO
    ) -> yuio.term.Term:
        # No colour, so the failing write is the plain prompt, not a widget frame.
        return make_term(
            default_ostream,
            default_istream,
            color_support=yuio.term.ColorSupport.NONE,
            is_unicode=False,
        )

    def test_a_prompt_that_cannot_be_shown_still_fails_its_question(
        self,
        ostream: io.StringIO,
        stdout: io.StringIO,
        stderr: io.StringIO,
    ):
        with pytest.raises(yuio.io.UserIoError):
            yuio.io.ask("Region?", default="us-east")

        _assert_silent(ostream, stdout, stderr)


class _UnmaskedSecret(yuio.parse.Str):
    # A secret parser that masks nothing itself, unlike the bundled one.

    def is_secret(self) -> bool:
        return True

    def parse_with_ctx(self, ctx: yuio.parse.StrParsingContext, /) -> str:
        value = super().parse_with_ctx(ctx)
        if len(value) < 8:
            raise yuio.parse.ParsingError("%r is too short", value, ctx=ctx)
        return value


# Every gate but the default channel's own (`INPUT_NOT_A_TERMINAL`, pinned by the
# class below), with the reason the report names for it.
_SKIP_REASONS = [
    pytest.param(PromptState.DISABLED, "interactive mode is turned off", id="disabled"),
    pytest.param(PromptState.NO_CONSOLE, "no console is attached", id="no-console"),
    pytest.param(
        PromptState.IN_CI,
        "a continuous integration environment was detected",
        id="ci",
    ),
    pytest.param(
        PromptState.OUTPUT_NOT_A_TERMINAL,
        "the output stream is not a terminal",
        id="output-not-a-terminal",
    ),
    pytest.param(
        PromptState.SPLIT_DEVICE,
        "the input and the output streams are different devices",
        id="split-device",
    ),
]


class TestSkippedQuestionReport(_SeparateDestinations):
    # The default channel reads from a file, as under a CI runner.

    @pytest.fixture
    def default_term(
        self, default_ostream: io.StringIO, default_istream: _t.TextIO
    ) -> yuio.term.Term:
        return make_term(default_ostream, default_istream, **_NOT_A_TERMINAL)

    @pytest.fixture
    def prompt_state(self) -> PromptState:
        return PromptState.INPUT_NOT_A_TERMINAL

    @pytest.fixture
    def default_istream(self) -> _t.TextIO:
        # Empty, so a question past the gate runs out of input at once.
        return io.StringIO()

    @pytest.fixture
    def default_verbosity_logging(self) -> _t.Iterator[None]:
        # What `yuio.app.App` installs when no `-v` is given.
        root = logging.getLogger()
        handlers, level = root.handlers[:], root.level
        root.handlers = [yuio.io.Handler()]
        root.setLevel(logging.WARNING)

        yield

        root.handlers = handlers
        root.setLevel(level)

    @staticmethod
    def _let_the_question_through(monkeypatch: pytest.MonkeyPatch):
        # Past the gate, so the end-of-input report site is reached.
        _pin_prompt_state(monkeypatch, PromptState.OK)

    def test_the_report_goes_to_the_destination_the_question_would_have_used(
        self,
        default_ostream: io.StringIO,
        ostream: io.StringIO,
        stdout: io.StringIO,
        stderr: io.StringIO,
    ):
        assert yuio.io.ask("Region?", default="us-east") == "us-east"

        assert "Region?" in default_ostream.getvalue()
        _assert_silent(ostream, stdout, stderr)

    def test_the_report_appears_at_default_verbosity(
        self, default_verbosity_logging: None, default_ostream: io.StringIO
    ):
        logging.getLogger("yuio.test").info("gated behind a flag")

        yuio.io.ask("Region?", default="us-east")

        report = default_ostream.getvalue()
        assert "gated behind a flag" not in report
        assert "Region?" in report

    def test_the_report_names_the_question_the_value_and_the_reason(
        self, default_ostream: io.StringIO
    ):
        yuio.io.ask("Region?", default="us-east")

        assert default_ostream.getvalue() == (
            "Not asking Region? because the input stream is not a terminal, "
            "using us-east\n"
        )

    def test_the_report_names_a_question_the_way_its_prompt_would_have(
        self, default_ostream: io.StringIO
    ):
        # The prompt strips the trailing colon and whitespace before displaying.
        yuio.io.ask("Enter region:   ", default="us-east")

        assert "Not asking Enter region because" in default_ostream.getvalue()

    @pytest.mark.parametrize(("state", "reason"), _SKIP_REASONS)
    def test_the_report_names_the_question_and_the_reason(
        self,
        state: PromptState,
        reason: str,
        default_ostream: io.StringIO,
        monkeypatch: pytest.MonkeyPatch,
    ):
        _pin_prompt_state(monkeypatch, state)

        yuio.io.ask("Password for alice@prod-db", default="x")

        report = " ".join(default_ostream.getvalue().split())
        assert "Not asking Password for alice@prod-db" in report
        assert reason in report
        assert "using x" in report

    @pytest.mark.parametrize(("state", "reason"), _SKIP_REASONS)
    def test_a_question_that_fails_names_the_condition_that_shut_the_gate(
        self, state: PromptState, reason: str, monkeypatch: pytest.MonkeyPatch
    ):
        _pin_prompt_state(monkeypatch, state)

        with pytest.raises(yuio.io.UserIoError, match=reason):
            yuio.io.ask("Region?")

    def test_the_report_is_not_wrapped_off_a_terminal(
        self, default_ostream: io.StringIO, monkeypatch: pytest.MonkeyPatch
    ):
        # The whole report is 91 characters wide.
        _pin_prompt_state(monkeypatch, PromptState.IN_CI)

        yuio.io.ask("Region?", default="us-east")

        assert default_ostream.getvalue() == (
            "Not asking Region? because a continuous integration environment "
            "was detected, using us-east\n"
        )

    def test_both_sites_normalize_the_question_the_same_way(
        self, default_ostream: io.StringIO, monkeypatch: pytest.MonkeyPatch
    ):
        yuio.io.ask("Enter region:   ", default="us-east")
        from_the_gate = default_ostream.getvalue()

        default_ostream.seek(0)
        default_ostream.truncate()
        self._let_the_question_through(monkeypatch)
        yuio.io.ask("Enter region:   ", default="us-east")
        from_the_end_of_input = default_ostream.getvalue()

        assert "Not asking Enter region because" in from_the_gate
        assert "Not asking Enter region because" in from_the_end_of_input

    def test_a_question_that_fails_for_want_of_a_default_writes_no_report(
        self, default_ostream: io.StringIO
    ):
        with pytest.raises(yuio.io.UserIoError, match=r"Can't ask a question"):
            yuio.io.ask("Region?")

        assert default_ostream.getvalue() == ""

    def test_an_enter_value_alone_leaves_a_skipped_question_with_no_answer(
        self, default_ostream: io.StringIO
    ):
        with pytest.raises(
            yuio.io.UserIoError,
            match=r"Can't ask a question because the input stream is not a terminal",
        ):
            yuio.io.ask("Region?", default_interactive="us-east")

        assert default_ostream.getvalue() == ""

    def test_a_secret_questions_report_omits_the_value(
        self, default_ostream: io.StringIO, monkeypatch: pytest.MonkeyPatch
    ):
        _pin_prompt_state(monkeypatch, PromptState.IN_CI)

        yuio.io.ask("Token?", parser=_UnmaskedSecret(), default="s3cret")

        report = " ".join(default_ostream.getvalue().split())
        assert "Not asking Token?" in report
        assert "using the default" in report
        assert "s3cret" not in report

    def test_a_question_whose_input_ran_out_reports_the_skip(
        self,
        default_ostream: io.StringIO,
        ostream: io.StringIO,
        stdout: io.StringIO,
        stderr: io.StringIO,
        monkeypatch: pytest.MonkeyPatch,
    ):
        self._let_the_question_through(monkeypatch)

        assert yuio.io.ask("Region?", default="us-east") == "us-east"

        report = default_ostream.getvalue()
        assert "Region?" in report
        assert "the input stream ran out" in report
        assert "us-east" in report
        _assert_silent(ostream, stdout, stderr)


class TestTheSkipReportUnderASuspension(_SeparateDestinations):
    # The default channel is on a terminal, so a suspension can hold its messages.

    @pytest.fixture
    def default_term(
        self, default_ostream: io.StringIO, default_istream: _t.TextIO
    ) -> yuio.term.Term:
        # No colour, so the question reads the stream instead of running a widget.
        return make_term(
            default_ostream,
            default_istream,
            color_support=yuio.term.ColorSupport.NONE,
            is_unicode=False,
        )

    @pytest.fixture
    def prompt_state(self) -> PromptState:
        return PromptState.INPUT_NOT_A_TERMINAL

    @pytest.fixture
    def width(self) -> int:
        # Wide enough that a report doesn't wrap.
        return 200

    @pytest.fixture
    def default_istream(self) -> _t.TextIO:
        # Empty, so a question past the gate runs out of input at once.
        return io.StringIO()

    def test_a_report_from_the_gate_keeps_its_place_behind_earlier_output(
        self, default_ostream: io.StringIO
    ):
        with yuio.io.SuspendOutput():
            yuio.io.info("before the question")
            yuio.io.ask("Region?", default="us-east")

            assert "Not asking" not in default_ostream.getvalue()

        out = default_ostream.getvalue()
        assert out.index("before the question") < out.index("Not asking")

    def test_an_end_of_input_report_is_not_held_by_the_suspension(
        self, default_ostream: io.StringIO, monkeypatch: pytest.MonkeyPatch
    ):
        _pin_prompt_state(monkeypatch, PromptState.OK)

        with yuio.io.SuspendOutput():
            yuio.io.ask("Region?", default="us-east")

            assert "the input stream ran out" in default_ostream.getvalue()


class TestTheSkipReportIsPaintedAsAWarning(_SeparateDestinations):
    @pytest.fixture
    def prompt_state(self) -> PromptState:
        return PromptState.INPUT_NOT_A_TERMINAL

    @pytest.mark.parametrize(
        "parser",
        [yuio.parse.Str(), _UnmaskedSecret()],
        ids=["plain", "secret"],
    )
    def test_the_report_is_painted_as_a_warning_rather_than_as_info(
        self, parser: yuio.parse.Parser[str], default_ostream: io.StringIO
    ):
        yuio.io.ask("Region?", parser=parser, default="us-east")

        report = default_ostream.getvalue()
        assert report.startswith("\x1b[;33mNot asking ")  # `msg[tag=warning]`
        assert "\x1b[;36m" not in report  # `msg[tag=info]`


class TestWhichConditionTheReportNames(_SeparateDestinations):
    # The first condition in detection order wins, whatever else holds.
    @pytest.fixture
    def default_term(
        self, default_ostream: io.StringIO, default_istream: _t.TextIO
    ) -> yuio.term.Term:
        return make_term(default_ostream, default_istream, **_NOT_A_TERMINAL)

    @pytest.fixture
    def prompt_state(self) -> PromptState | None:
        # Worked out from the streams each test installs.
        return None

    @pytest.mark.parametrize(
        ("run", "destination", "reason"),
        [
            pytest.param(
                {"console": False},
                {"istream_is_tty": False},
                "no console is attached",
                id="no-console-over-redirect",
            ),
            pytest.param(
                {"in_ci": True},
                {"istream_is_tty": False},
                "continuous integration",
                id="ci-over-redirect",
            ),
            pytest.param(
                {"console": False, "in_ci": True},
                {},
                "no console is attached",
                id="no-console-over-ci",
            ),
            pytest.param(
                {},
                {"ostream_is_tty": False},
                "the output stream is not a terminal",
                id="redirected-stderr",
            ),
            pytest.param(
                {},
                {"is_same_device": False},
                "the input and the output streams are different devices",
                id="two-terminals",
            ),
        ],
    )
    def test_the_report_names_the_first_condition_that_holds(
        self,
        run: dict[str, bool],
        destination: dict[str, bool],
        reason: str,
        default_ostream: io.StringIO,
        default_istream: _t.TextIO,
        install_output: InstallOutput,
        monkeypatch: pytest.MonkeyPatch,
    ):
        _process_facts(monkeypatch, **run)
        # No colour, so the assertion reads words.
        install_output(
            make_term(
                default_ostream,
                default_istream,
                color_support=yuio.term.ColorSupport.NONE,
                **destination,
            )
        )

        yuio.io.ask("Region?", default="us-east")

        report = " ".join(default_ostream.getvalue().split())
        assert reason in report


class _DucktypedStream:
    # A stream shim with no descriptor and no `io` base class.
    encoding = "utf-8"

    def __init__(self):
        self.text = ""

    def write(self, s: str) -> int:
        self.text += s
        return len(s)

    def writelines(self, lines: _t.Iterable[str]):
        for line in lines:
            self.write(line)

    def flush(self):
        pass

    def isatty(self) -> bool:
        return False


class _StreamWithNoDescriptor(_DucktypedStream):
    # What a `_t.TextIO` subclass inherits when it doesn't override `fileno`.
    def fileno(self) -> int:
        return None  # type: ignore[return-value]


class _StreamWithUncallableFileno(_DucktypedStream):
    fileno = 1


class TestWhichChannelsReachTheTaskTerminal:
    # A channel on the task terminal is sequenced against the drawing; every other
    # one writes directly.

    def test_the_default_channel_on_the_task_terminal_is_sequenced(
        self, term: yuio.term.Term, ostream: io.StringIO, install_output: InstallOutput
    ):
        install_output(term)

        with yuio.io.Task("Task"):
            ostream.truncate(0)
            ostream.seek(0)

            yuio.io.info("meow")

            # The task line is erased before the write.
            assert ostream.getvalue().startswith("\x1b[1A\x1b[J")
            assert "meow" in ostream.getvalue()

    def test_a_standard_output_stream_elsewhere_writes_directly(
        self,
        term: yuio.term.Term,
        ostream: io.StringIO,
        stdout: io.StringIO,
        install_output: InstallOutput,
    ):
        install_output(term)

        with yuio.io.Task("Task"):
            ostream.truncate(0)
            ostream.seek(0)

            yuio.io.stdout.info("meow")

            # Nothing is erased on the task terminal, and the write isn't held.
            assert ostream.getvalue() == ""
            assert "meow" in stdout.getvalue()

    def test_a_standard_output_stream_on_the_task_terminal_is_sequenced(
        self, merged_ostreams: MergedOStreams, install_output: InstallOutput
    ):
        # One open file behind two stream objects, as `prog > log 2>&1` gives.
        err = _MockedOStream(device=merged_ostreams.first.fileno())
        out = _MockedOStream(device=merged_ostreams.first.fileno())
        task_term = yuio.term.InteractiveTerm(
            err,
            _MockedIStream(device=merged_ostreams.first.fileno()),
            color_support=yuio.term.ColorSupport.ANSI_TRUE,
            ostream_is_tty=True,
            istream_is_tty=True,
            is_same_device=True,
            is_unicode=True,
        )
        install_output(task_term, stdout=out, stderr=err)

        with yuio.io.Task("Task"):
            err.truncate(0)
            err.seek(0)

            yuio.io.stdout.info("meow")

            # The task line is erased before the write.
            assert err.getvalue().startswith("\x1b[1A\x1b[J")
            assert "Task" in err.getvalue()

        assert "meow" in out.getvalue()

    def test_output_held_by_a_suspension_replays_on_the_task_terminal(
        self,
        term: yuio.term.Term,
        ostream: io.StringIO,
        install_output: InstallOutput,
    ):
        install_output(term)

        with yuio.io.SuspendOutput():
            yuio.io.info("meow")
            assert "meow" not in ostream.getvalue()

        assert "meow" in ostream.getvalue()

    def test_output_to_a_non_terminal_default_channel_is_not_held(
        self, install_output: InstallOutput
    ):
        plain = io.StringIO()
        install_output(yuio.term.InteractiveTerm(plain, _MockedIStream()))

        with yuio.io.SuspendOutput():
            yuio.io.info("meow")
            assert plain.getvalue() == "meow\n"


class TestCiRuleAtTheChannel:
    def test_in_ci_a_channel_on_a_terminal_stream_cannot_be_paused(
        self,
        term: yuio.term.InteractiveTerm,
        ostream: io.StringIO,
        monkeypatch: pytest.MonkeyPatch,
    ):
        monkeypatch.setenv("GITHUB_ACTIONS", "true")
        monkeypatch.setattr(yuio.term, "_IN_CI", None)

        assert term.ostream_is_tty is True
        channel, bypass = yuio.io._make_std_channels(
            term, term.ostream, for_stdout=False
        )

        assert bypass is channel
        with yuio.io.SuspendOutput():
            channel.info("meow")
            assert "meow" in ostream.getvalue()

    def test_outside_ci_a_channel_on_the_same_stream_is_paused(
        self, term: yuio.term.InteractiveTerm, ostream: io.StringIO
    ):
        channel, bypass = yuio.io._make_std_channels(
            term, term.ostream, for_stdout=False
        )

        with yuio.io.SuspendOutput():
            channel.info("held")
            bypass.info("meow")
            assert "held" not in ostream.getvalue()
            assert "meow" in ostream.getvalue()
        assert "held" in ostream.getvalue()


class TestGetTerm:
    def test_get_term_is_the_default_channels_terminal(self):
        assert yuio.io.get_term() is yuio.io.stderr.term

    def test_get_term_is_interactive(self):
        assert isinstance(yuio.io.get_term(), yuio.term.InteractiveTerm)


class TestHeadings:
    # Raw contents rather than `RcCompare`, which trims trailing blank rows.

    def test_a_heading_printed_first_has_no_blank_lines(self, ostream: io.StringIO):
        yuio.io.heading("First")

        assert ostream.getvalue() == "\x1b[;35m⣿ \x1b[;1mFirst\x1b[m\n"

    def test_a_heading_after_other_output_has_no_blank_line_above_it(
        self, ostream: io.StringIO
    ):
        yuio.io.info("body")
        yuio.io.heading("Second")

        assert ostream.getvalue() == (
            "\x1b[;36mbody\x1b[m\n\x1b[;35m⣿ \x1b[;1mSecond\x1b[m\n"
        )

    def test_two_headings_in_a_row_have_no_blank_line_between_them(
        self, ostream: io.StringIO
    ):
        yuio.io.heading("First")
        yuio.io.heading("Second")

        assert ostream.getvalue() == (
            "\x1b[;35m⣿ \x1b[;1mFirst\x1b[m\n\x1b[;35m⣿ \x1b[;1mSecond\x1b[m\n"
        )

    def test_an_unwrapped_heading_aligns_its_later_lines_under_the_marker(
        self, ostream: io.StringIO
    ):
        yuio.io.heading("alpha\nbeta", wrap=False)

        assert ostream.getvalue() == (
            "\x1b[;35m⣿ \x1b[;1malpha\n\x1b[m  \x1b[;1mbeta\x1b[m\n"
        )

    def test_a_heading_with_tag_none_prints_as_plain_raw(self, ostream: io.StringIO):
        yuio.io.heading("Title", tag=None)

        assert ostream.getvalue() == "\x1b[mTitle\n"


class TestMessageScopes:
    @pytest.fixture
    def theme(self) -> yuio.theme.Theme:
        class Scoped(yuio.theme.Theme):
            rules = {
                "msg": yuio.color.Color.FORE_BLUE,
                "msg[tag=info]": yuio.color.Color.FORE_GREEN,
                "msg[tag=deploy]": [yuio.color.Color.FORE_RED, yuio.theme.MARKER("* ")],
                "msg[tag=deploy] marker": yuio.color.Color.FORE_MAGENTA,
                "heading[level=2]": [
                    yuio.color.Color.STYLE_BOLD,
                    yuio.theme.MARKER("## "),
                ],
            }

        return Scoped()

    def test_a_message_has_the_color_of_its_tag(self, ostream: io.StringIO):
        yuio.io.info("hi")
        assert ostream.getvalue() == "\x1b[;32mhi\x1b[m\n"

    def test_a_marker_has_the_color_of_its_marker_leaf(self, ostream: io.StringIO):
        yuio.io.raw("go", tag="deploy", add_newline=True)
        assert ostream.getvalue() == "\x1b[;35m* \x1b[;31mgo\x1b[m\n"

    def test_line_ends_and_the_continuation_indent_stay_plain(
        self, ostream: io.StringIO
    ):
        yuio.io.raw(" ".join(["aaaa"] * 6), tag="deploy", wrap=True, add_newline=True)
        assert ostream.getvalue() == (
            "\x1b[;35m* \x1b[;31maaaa aaaa aaaa\x1b[m\n  \x1b[;31maaaa aaaa aaaa\x1b[m\n"
        )

    def test_a_tag_no_selector_can_test_still_opens_msg(self, ostream: io.StringIO):
        yuio.io.raw("x", tag="info/extra", add_newline=True)
        assert ostream.getvalue() == "\x1b[;34mx\x1b[m\n"

    def test_a_heading_opens_heading_with_its_level(self, ostream: io.StringIO):
        yuio.io.heading("Title", level=2)
        assert ostream.getvalue() == "\x1b[;1m## Title\x1b[m\n"

    def test_a_tag_given_to_heading_replaces_the_heading(self, ostream: io.StringIO):
        yuio.io.heading("Title", level=2, tag="info")
        assert ostream.getvalue() == "\x1b[;32mTitle\x1b[m\n"

    def test_a_traceback_stays_outside_the_message_scope(self, ostream: io.StringIO):
        try:
            raise RuntimeError("boom")
        except RuntimeError:
            yuio.io.error_with_tb("failed")
        first, _, rest = ostream.getvalue().partition("\n")
        assert first == "\x1b[;34mfailed\x1b[m"
        assert "boom" in rest
        assert "\x1b[;34m" not in rest


class TestQuestionScopes:
    RULES = {
        "question": yuio.color.Color.FORE_BLUE,
        "question details": yuio.color.Color.FORE_RED,
        "question hint": yuio.color.Color.FORE_CYAN,
        "question default": yuio.color.Color.FORE_GREEN,
    }

    def render(self, block, width=None):
        theme = type("Scoped", (yuio.theme.Theme,), {"rules": self.RULES})()
        ctx = yuio.string.ReprContext.make_dummy(
            theme=theme, color_support=yuio.term.ColorSupport.ANSI_TRUE
        )
        with ctx.scope("question"):
            lines, _ = block.render(ctx, width, "", "")
        return ["".join(line.as_code(ctx.term.color_support)) for line in lines]

    def test_a_compact_block_draws_hint_and_default_in_their_leaves(self):
        block = yuio.io._QuestionBlock(
            "Where", (), True, None, yuio.desc.Desc.of("a region"), "us"
        )
        assert self.render(block) == [
            "\x1b[;34mWhere (\x1b[;36ma region\x1b[;34m) [\x1b[;32mus\x1b[;34m]:\x1b[m"
        ]

    def test_details_draw_in_their_leaf(self):
        block = yuio.io._QuestionBlock("Where", (), True, "Pick one.", None, None)
        assert self.render(block) == [
            "\x1b[;34mWhere\x1b[m",
            "\x1b[;31mPick one.\x1b[m",
        ]


class TestPlainPromptScopes:
    @pytest.fixture
    def answers(self, term_device: int) -> io.StringIO:
        return _MockedOStream(device=term_device)

    @pytest.fixture
    def istream(self, answers: io.StringIO) -> _t.TextIO:
        return answers

    @pytest.fixture
    def term(self, ostream: io.StringIO, istream: _t.TextIO) -> yuio.term.Term:
        # Colors, but the input is not the terminal: the plain prompt, colored.
        return make_term(ostream, istream, istream_is_tty=False)

    @pytest.fixture
    def width(self) -> int:
        return 40

    def test_the_plain_prompt_draws_inside_question(
        self, answers: io.StringIO, ostream: io.StringIO
    ):
        answers.write("\n")
        answers.seek(0)
        yuio.io.ask("Name", default="bob")
        assert ostream.getvalue() == (
            "\x1b[;35m> \x1b[;34mName [\x1b[;35mbob\x1b[;34m]:\x1b[m "
        )

    def test_wait_for_user_draws_inside_question(
        self, answers: io.StringIO, ostream: io.StringIO
    ):
        answers.write("\n")
        answers.seek(0)
        yuio.io.wait_for_user()
        assert ostream.getvalue() == (
            "\x1b[;35m> \x1b[;34mPress \x1b[;36menter\x1b[;34m to continue \x1b[m"
        )

    @pytest.mark.parametrize(
        "prompt",
        [
            lambda arg: yuio.io.ask("Name %s", arg, default="bob"),
            lambda arg: yuio.io.wait_for_user("Press %s", arg),
        ],
        ids=["ask", "wait_for_user"],
    )
    def test_the_plain_prompt_formats_its_arguments_once(
        self, prompt: _t.Callable[[object], object], answers: io.StringIO
    ):
        class Counter:
            calls = 0

            def __str__(self) -> str:
                self.calls += 1
                return str(self.calls)

        counter = Counter()
        answers.write("\n")
        answers.seek(0)
        prompt(counter)
        assert counter.calls == 1

    def test_an_expanded_prompt_draws_its_listing_in_the_question_color(
        self, answers: io.StringIO, ostream: io.StringIO
    ):
        answers.write("b\n")
        answers.seek(0)
        yuio.io.ask("Where", parser=yuio.parse.Literal("a", "b"), details="More words.")
        assert ostream.getvalue() == (
            "\x1b[;35m> \x1b[;34mWhere\x1b[m\n"
            "\x1b[m  \x1b[;2mMore words.\x1b[m\n"
            "\x1b[m  \x1b[;34m- a\x1b[m\n"
            "\x1b[m  \x1b[;34m- b\x1b[m\n"
            "\x1b[;35m> \x1b[m"
        )

    def test_an_expanded_prompt_draws_its_hint_note_in_the_question_color(
        self, answers: io.StringIO, ostream: io.StringIO
    ):
        class Hinted(yuio.parse.Str):
            def describe(self):  # type: ignore[override]
                return "a hint"

        answers.write("x\n")
        answers.seek(0)
        yuio.io.ask("Where", parser=Hinted(), details="More words.")
        assert ostream.getvalue() == (
            "\x1b[;35m> \x1b[;34mWhere\x1b[m\n"
            "\x1b[m  \x1b[;2mMore words.\x1b[m\n"
            "\x1b[m  \x1b[;34m(a hint)\x1b[m\n"
            "\x1b[;35m> \x1b[m"
        )


class TestAnsweredQuestionScope:
    @pytest.fixture
    def theme(self, theme: yuio.theme.Theme) -> yuio.theme.Theme:
        theme.add_rule("question", yuio.theme.MARKER("? "))
        return theme

    def test_the_record_of_an_answer_opens_question(
        self, io_mocker: IOMocker, ostream: io.StringIO
    ):
        io_mocker.text("yes")
        io_mocker.key(yuio.widget.Key.ENTER)
        with io_mocker.mock():
            yuio.io.ask("Hello?")
        assert "\x1b[;35m? \x1b[;34mHello? \x1b[;35myes\x1b[m\n" in ostream.getvalue()

    def test_the_answer_has_the_color_of_its_leaf(
        self, theme: yuio.theme.Theme, io_mocker: IOMocker, ostream: io.StringIO
    ):
        theme.add_rule("question answer", yuio.color.Color.FORE_GREEN)
        io_mocker.text("yes")
        io_mocker.key(yuio.widget.Key.ENTER)
        with io_mocker.mock():
            yuio.io.ask("Hello?")
        assert "\x1b[;35m? \x1b[;34mHello? \x1b[;32myes\x1b[m\n" in ostream.getvalue()

    def test_the_record_keeps_the_colon_and_wraps(
        self, io_mocker: IOMocker, ostream: io.StringIO
    ):
        io_mocker.text("us-east-1")
        io_mocker.key(yuio.widget.Key.ENTER)
        with io_mocker.mock():
            yuio.io.ask("Which deployment region")
        assert ostream.getvalue().endswith(
            "\x1b[;35m? \x1b[;34mWhich deployment\x1b[m\n"
            "  \x1b[;34mregion: \x1b[;35mus-east-1\x1b[m\n"
        )

    def test_a_question_rule_reaches_a_tag_in_the_record(
        self, theme: yuio.theme.Theme, io_mocker: IOMocker, ostream: io.StringIO
    ):
        theme.add_rule("question note", yuio.color.Color.FORE_GREEN)
        io_mocker.text("yes")
        io_mocker.key(yuio.widget.Key.ENTER)
        with io_mocker.mock():
            yuio.io.ask("Deploy <c note>prod</c>?")
        assert ostream.getvalue().endswith(
            "\x1b[;35m? \x1b[;34mDeploy \x1b[;32mprod\x1b[;34m? \x1b[;35myes\x1b[m\n"
        )


class TestQuestionRuleReachesBothForms:
    @pytest.fixture
    def theme(self, theme: yuio.theme.Theme) -> yuio.theme.Theme:
        theme.add_rule("question", yuio.color.Color.FORE_GREEN)
        return theme

    def test_the_widget_question_and_its_record_take_the_question_rule(
        self, io_mocker: IOMocker, ostream: io.StringIO
    ):
        io_mocker.text("yes")
        io_mocker.key(yuio.widget.Key.ENTER)
        with io_mocker.mock():
            yuio.io.ask("Hello?")
        out = ostream.getvalue()
        assert "\x1b[;35m> \x1b[;32mHello?\n" in out
        assert "\x1b[;35m> \x1b[;32mHello? \x1b[;35myes\x1b[m\n" in out


class TestWidgetQuestionFormat:
    def test_a_bad_format_raises_before_ask_draws(
        self, io_mocker: IOMocker, ostream: io.StringIO
    ):
        with io_mocker.mock():
            with pytest.raises(TypeError):
                yuio.io.ask("Count %d?", "x")
        assert ostream.getvalue() == ""

    def test_a_bad_format_raises_before_wait_for_user_draws(
        self, io_mocker: IOMocker, ostream: io.StringIO
    ):
        with io_mocker.mock():
            with pytest.raises(TypeError):
                yuio.io.wait_for_user("Press %d", "x")
        assert ostream.getvalue() == ""

    def test_the_record_repeats_the_question_shown_before_the_answer(
        self, io_mocker: IOMocker, ostream: io.StringIO
    ):
        class Pending:
            count = 3

            def __str__(self):
                return str(self.count)

        pending = Pending()

        def change_while_shown():
            pending.count = 7
            return True

        io_mocker.expect_screen(
            ["> Drop 3 files?     ", ">                   ", "f1 help             "]
        )
        io_mocker.expect(change_while_shown)
        io_mocker.text("yes")
        io_mocker.key(yuio.widget.Key.ENTER)
        with io_mocker.mock():
            yuio.io.ask("Drop %s files?", pending)
        assert ostream.getvalue().endswith("Drop 3 files? \x1b[;35myes\x1b[m\n")

    def test_a_widget_question_rule_colors_the_widget_question(
        self, theme: yuio.theme.Theme, io_mocker: IOMocker, ostream: io.StringIO
    ):
        theme.add_rule("widget question", yuio.color.Color.FORE_GREEN)
        io_mocker.text("yes")
        io_mocker.key(yuio.widget.Key.ENTER)
        with io_mocker.mock():
            yuio.io.ask("Hello?")
        assert "\x1b[;35m> \x1b[;32mHello?\n" in ostream.getvalue()


def _run_with_merged_streams(snippet: str, tmp_path: pathlib.Path) -> str:
    # A real process gets a shell's buffering: stdout block-buffered, stderr
    # line-buffered.
    script = tmp_path / "snippet.py"
    script.write_text(textwrap.dedent(snippet))
    merged = tmp_path / "merged"
    env = clean_child_env({"NO_COLOR": "1"})
    # Unbuffering stdout makes both write orders coincide, hiding what this checks.
    env.pop("PYTHONUNBUFFERED", None)
    with open(merged, "w", encoding="utf-8") as stream:
        subprocess.run(
            [sys.executable, str(script)],
            stdout=stream,
            stderr=stream,
            env=env,
            cwd=tmp_path,
            check=True,
            timeout=60,
        )
    return merged.read_text(encoding="utf-8")


class TestStandardStreamOutput:
    def test_output_to_stdout_keeps_write_order_with_print(
        self, tmp_path: pathlib.Path
    ):
        output = _run_with_merged_streams(
            """
            import yuio.io

            stdout = yuio.io.stdout
            print("first-print")
            stdout.info("second-yuio")
            print("third-print")
            stdout.info("fourth-yuio")
            """,
            tmp_path,
        )

        assert output.split() == [
            "first-print",
            "second-yuio",
            "third-print",
            "fourth-yuio",
        ]


class TestModuleChannels:
    def test_module_messages_follow_the_stderr_channels_enabled_flag(
        self, ostream: io.StringIO, monkeypatch: pytest.MonkeyPatch
    ):
        monkeypatch.setattr(yuio.io.stderr, "enabled", False)

        yuio.io.info("meow")

        assert ostream.getvalue() == ""

    def test_reading_a_module_channel_twice_gives_the_same_object(self):
        assert yuio.io.stdout is yuio.io.stdout
        assert yuio.io.stderr is yuio.io.stderr

    def test_importing_the_module_builds_no_channel(self, tmp_path: pathlib.Path):
        output = run_isolated_snippet(
            """
            import yuio.io

            assert yuio.io._STATE is None
            channels = (yuio.io.stdout, yuio.io.stderr)
            assert all(
                isinstance(ch, yuio.io.MessageChannelBase) for ch in channels
            ), channels
            assert yuio.io._STATE is not None
            assert yuio.io._STATE.display is None
            print("ok")
            """,
            tmp_path,
        )

        assert output.strip() == "ok"

    def test_a_misspelled_module_attribute_raises(self):
        with pytest.raises(AttributeError):
            _ = yuio.io.stdotu  # type: ignore[attr-defined]

    def test_the_module_channels_are_listed_in_dir(self):
        names = dir(yuio.io)

        assert "stdout" in names
        assert "stderr" in names
        assert set(vars(yuio.io)) <= set(names)


class TestModuleReprContext:
    # XXX: what the fuck is this?
    def test_the_module_has_no_repr_context_factory(self):
        assert "make_repr_context" not in yuio.io.__all__
        with pytest.raises(AttributeError):
            _ = yuio.io.make_repr_context  # type: ignore[attr-defined]
        assert not hasattr(yuio.io, "_make_repr_context")


@pytest.mark.usefixtures("fresh_output_layer")
class TestUnusualStandardStreams:
    def test_a_ducktyped_standard_stream_receives_output(
        self, monkeypatch: pytest.MonkeyPatch
    ):
        stdout, stderr = _DucktypedStream(), _DucktypedStream()
        monkeypatch.setattr("sys.stdout", stdout)
        monkeypatch.setattr("sys.stderr", stderr)

        yuio.io.info("meow")

        assert stderr.text == "meow\n"

    def test_a_standard_stream_reporting_no_descriptor_receives_output(
        self, monkeypatch: pytest.MonkeyPatch
    ):
        stdout, stderr = _StreamWithNoDescriptor(), _StreamWithNoDescriptor()
        monkeypatch.setattr("sys.stdout", stdout)
        monkeypatch.setattr("sys.stderr", stderr)

        yuio.io.info("meow")

        assert stderr.text == "meow\n"

    def test_a_standard_stream_with_an_uncallable_fileno_receives_output(
        self, monkeypatch: pytest.MonkeyPatch
    ):
        stdout, stderr = _StreamWithUncallableFileno(), _StreamWithUncallableFileno()
        monkeypatch.setattr("sys.stdout", stdout)
        monkeypatch.setattr("sys.stderr", stderr)

        yuio.io.info("meow")

        assert stderr.text == "meow\n"

    def test_output_works_when_a_standard_stream_is_none(
        self, monkeypatch: pytest.MonkeyPatch
    ):
        stderr = _DucktypedStream()
        monkeypatch.setattr("sys.stdout", None)
        monkeypatch.setattr("sys.stderr", stderr)

        yuio.io.info("meow")

        assert stderr.text == "meow\n"


@pytest.mark.usefixtures("fresh_output_layer")
class TestStreamsBoundAtSetup:
    def test_output_to_stdout_stays_on_the_stream_captured_at_setup(
        self, theme: yuio.theme.Theme, monkeypatch: pytest.MonkeyPatch
    ):
        bound, rebound = _MockedOStream(), _MockedOStream()
        monkeypatch.setattr("sys.stdout", bound)
        monkeypatch.setattr("sys.stderr", _MockedOStream())
        yuio.io.setup(theme=theme)
        monkeypatch.setattr("sys.stdout", rebound)

        yuio.io.stdout.info("meow")

        assert bound.getvalue() == "meow\n"
        assert rebound.getvalue() == ""

    def test_output_to_stderr_stays_on_the_stream_captured_at_setup(
        self, theme: yuio.theme.Theme, monkeypatch: pytest.MonkeyPatch
    ):
        bound, rebound = _MockedOStream(), _MockedOStream()
        monkeypatch.setattr("sys.stdout", _MockedOStream())
        monkeypatch.setattr("sys.stderr", bound)
        yuio.io.setup(theme=theme)
        monkeypatch.setattr("sys.stderr", rebound)

        yuio.io.stderr.info("meow")

        assert bound.getvalue() == "meow\n"
        assert rebound.getvalue() == ""

    def test_a_second_setup_does_not_recapture_the_standard_streams(
        self, theme: yuio.theme.Theme, monkeypatch: pytest.MonkeyPatch
    ):
        bound, rebound = _MockedOStream(), _MockedOStream()
        monkeypatch.setattr("sys.stdout", bound)
        monkeypatch.setattr("sys.stderr", _MockedOStream())
        yuio.io.setup(theme=theme, wrap_stdio=False)

        monkeypatch.setattr("sys.stdout", rebound)
        yuio.io.setup(theme=theme, wrap_stdio=False)

        yuio.io.stdout.info("meow")

        assert bound.getvalue() == "meow\n"
        assert rebound.getvalue() == ""

    def test_a_second_setup_does_not_recapture_the_error_stream(
        self, theme: yuio.theme.Theme, monkeypatch: pytest.MonkeyPatch
    ):
        bound, rebound = _MockedOStream(), _MockedOStream()
        monkeypatch.setattr("sys.stdout", _MockedOStream())
        monkeypatch.setattr("sys.stderr", bound)
        yuio.io.setup(theme=theme, wrap_stdio=False)

        monkeypatch.setattr("sys.stderr", rebound)
        yuio.io.setup(theme=theme, wrap_stdio=False)

        yuio.io.stderr.info("meow")

        assert bound.getvalue() == "meow\n"
        assert rebound.getvalue() == ""

    def test_a_second_setup_does_not_regroup_the_standard_streams(
        self,
        theme: yuio.theme.Theme,
        merged_ostreams: MergedOStreams,
        monkeypatch: pytest.MonkeyPatch,
    ):
        monkeypatch.setattr("sys.stdout", merged_ostreams.first)
        monkeypatch.setattr("sys.stderr", merged_ostreams.second)
        yuio.io.setup(theme=theme)
        channel = yuio.io.stdout

        monkeypatch.setattr("sys.stdout", merged_ostreams.other)
        yuio.io.setup(theme=theme)

        assert yuio.io.stdout is channel
        assert yuio.io.stdout.term.ostream is merged_ostreams.first

    def test_a_standard_output_stream_elsewhere_is_left_unwrapped(
        self,
        stdout: io.StringIO,
        stderr: io.StringIO,
        monkeypatch: pytest.MonkeyPatch,
    ):
        monkeypatch.setattr("sys.stdout", stdout)
        monkeypatch.setattr("sys.stderr", stderr)

        yuio.io.wrap_streams()

        assert sys.stdout is stdout
        assert isinstance(sys.stderr, yuio.io._YuioOutputWrapper)

    def test_streams_pointed_away_from_the_task_terminal_are_left_unwrapped(
        self,
        term: yuio.term.Term,
        install_output: InstallOutput,
        monkeypatch: pytest.MonkeyPatch,
    ):
        elsewhere = _MockedOStream()
        monkeypatch.setattr("sys.stdout", elsewhere)
        monkeypatch.setattr("sys.stderr", elsewhere)
        install_output(term, stdout=elsewhere, stderr=elsewhere)

        yuio.io.wrap_streams()

        assert sys.stdout is elsewhere
        assert sys.stderr is elsewhere


class TestColorOnDestinations:
    def test_forced_color_does_not_reach_a_caller_built_terminal(
        self, monkeypatch: pytest.MonkeyPatch
    ):
        monkeypatch.setenv("FORCE_COLOR", "1")
        stream = io.StringIO()
        channel = yuio.io.MessageChannel(term=yuio.term.get_term_from_stream(stream))

        channel.info("meow")

        assert stream.getvalue() == "meow\n"

    def test_forced_color_reaches_a_non_terminal_that_opted_in(
        self, monkeypatch: pytest.MonkeyPatch
    ):
        monkeypatch.setenv("FORCE_COLOR", "1")
        stream = io.StringIO()
        channel = yuio.io.MessageChannel.from_stream(stream, color_support=True)

        channel.info("meow")

        # Cyan is the process-wide theme's info colour.
        assert stream.getvalue() == "\x1b[;36mmeow\x1b[m\n"

    def test_forced_color_does_not_reach_a_channel_built_over_a_stream(
        self, monkeypatch: pytest.MonkeyPatch
    ):
        monkeypatch.setenv("FORCE_COLOR", "1")
        stream = io.StringIO()
        channel = yuio.io.MessageChannel.from_stream(stream)

        channel.info("meow")

        assert stream.getvalue() == "meow\n"

    def test_forced_color_reaches_a_redirected_standard_stream(
        self,
        term: yuio.term.Term,
        install_output: InstallOutput,
        monkeypatch: pytest.MonkeyPatch,
    ):
        redirected_stdout = io.StringIO()
        monkeypatch.setenv("FORCE_COLOR", "1")
        install_output(term, stdout=redirected_stdout)

        yuio.io.stdout.info("meow")

        assert redirected_stdout.getvalue() == "\x1b[;36mmeow\x1b[m\n"

    def test_the_process_theme_keeps_defined_colors_without_a_probe(
        self, install_output: InstallOutput
    ):
        install_output(theme=None)

        theme = yuio.io.get_theme()

        assert isinstance(theme, yuio.theme.DefaultTheme)
        # A probed terminal palette derives this colour from the terminal's colours.
        assert (
            theme.resolve_color("low_priority_color_a")
            == yuio.color.Color.FORE_NORMAL_DIM
        )

    def test_decorations_follow_each_destinations_unicode_support(
        self,
    ):
        unicode_stream = io.TextIOWrapper(io.BytesIO(), encoding="utf-8")
        ascii_stream = io.TextIOWrapper(io.BytesIO(), encoding="ascii")
        unicode_channel = yuio.io.MessageChannel(
            term=yuio.term.get_term_from_stream(unicode_stream)
        )
        ascii_channel = yuio.io.MessageChannel(
            term=yuio.term.get_term_from_stream(ascii_stream)
        )

        unicode_channel.heading("Title")
        ascii_channel.heading("Title")

        assert unicode_stream.buffer.getvalue().decode("utf-8") == "⣿ Title\n"
        assert ascii_stream.buffer.getvalue().decode("ascii") == "# Title\n"


class _StandardStream(io.StringIO):
    # A standard stream reporting as a tty or a redirect, on a chosen device.

    def __init__(self, *, tty: bool, device: int, readable: bool):
        super().__init__()
        self._tty = tty
        self._device = device
        self._readable = readable

    def isatty(self) -> bool:
        return self._tty

    def fileno(self) -> int:
        return self._device

    def readable(self) -> bool:
        return self._readable

    def writable(self) -> bool:
        return not self._readable


@pytest.fixture
def other_device() -> _t.Iterator[int]:
    with tempfile.TemporaryFile() as file:
        yield file.fileno()


def _process_facts(
    monkeypatch: pytest.MonkeyPatch, *, in_ci: bool = False, console: bool = True
):
    monkeypatch.setattr("yuio.term._IN_CI", in_ci)
    monkeypatch.setattr("yuio.term._has_console_window", lambda: console)


def _install_run(
    monkeypatch: pytest.MonkeyPatch,
    device: int,
    *,
    in_ci: bool = False,
    console: bool = True,
    stdin_is_tty: bool = True,
    stderr_is_tty: bool = True,
    stderr_device: int | None = None,
):
    # Called from the test body: pytest rebinds the standard streams after fixtures run.
    _process_facts(monkeypatch, in_ci=in_ci, console=console)
    monkeypatch.setattr(
        "sys.stdin",
        _StandardStream(tty=stdin_is_tty, device=device, readable=True),
    )
    stderr = _StandardStream(
        tty=stderr_is_tty,
        device=device if stderr_device is None else stderr_device,
        readable=False,
    )
    monkeypatch.setattr("sys.stderr", stderr)
    # The run's terminals come from these streams, so the state is rebuilt here.
    _install_io_state(
        monkeypatch,
        None,
        None,
        stdout=io.StringIO(),
        stderr=stderr,
        enable_bg_updates=False,
    )


class TestInteractive:
    @pytest.fixture
    def prompt_state(self) -> PromptState | None:
        return None

    @pytest.mark.parametrize(
        ("in_ci", "console", "stdin_is_tty", "stderr_is_tty", "one_device", "expected"),
        [
            (False, True, True, True, True, True),
            # Each condition alone makes the run non-interactive.
            (True, True, True, True, True, False),
            (False, False, True, True, True, False),
            (False, True, False, True, True, False),
            (False, True, True, False, True, False),
            (False, True, True, True, False, False),
        ],
        ids=[
            "all-hold",
            "ci",
            "no-console",
            "stdin-not-a-tty",
            "stderr-not-a-tty",
            "two-devices",
        ],
    )
    def test_every_condition_has_to_hold(
        self,
        in_ci: bool,
        console: bool,
        stdin_is_tty: bool,
        stderr_is_tty: bool,
        one_device: bool,
        expected: bool,
        term_device: int,
        other_device: int,
        monkeypatch: pytest.MonkeyPatch,
    ):
        _install_run(
            monkeypatch,
            term_device,
            in_ci=in_ci,
            console=console,
            stdin_is_tty=stdin_is_tty,
            stderr_is_tty=stderr_is_tty,
            stderr_device=term_device if one_device else other_device,
        )

        assert yuio.io.interactive() is expected

    def test_a_redirected_stdout_does_not_stop_a_question(
        self, term_device: int, monkeypatch: pytest.MonkeyPatch
    ):
        _install_run(monkeypatch, term_device)
        monkeypatch.setattr("sys.stdout", io.StringIO())

        assert yuio.io.interactive() is True

    def test_a_setting_that_says_yes_asks_where_inference_would_not(
        self, term_device: int, monkeypatch: pytest.MonkeyPatch
    ):
        _install_run(
            monkeypatch, term_device, in_ci=True, console=False, stdin_is_tty=False
        )
        yuio.io.setup(interactive=True, wrap_stdio=False)

        assert yuio.io.interactive() is True

    def test_a_setting_that_says_no_refuses_where_inference_would_ask(
        self, term_device: int, monkeypatch: pytest.MonkeyPatch
    ):
        _install_run(monkeypatch, term_device)
        yuio.io.setup(interactive=False, wrap_stdio=False)

        assert yuio.io.interactive() is False

    def test_the_command_line_reaches_the_answer(
        self,
        term_device: int,
        monkeypatch: pytest.MonkeyPatch,
    ):
        _install_run(monkeypatch, term_device)
        interactive = yuio.app._prescan(["--no-interactive"])[1]

        yuio.io.setup(interactive=interactive, wrap_stdio=False)

        assert yuio.io.interactive() is False

    def test_answering_builds_no_output_and_takes_over_no_stream(
        self, tmp_path: pathlib.Path
    ):
        result = run_isolated_snippet(
            """
            import sys

            import yuio.io

            print("interactive:", yuio.io.interactive())
            print("display:", yuio.io._STATE.display is None)
            print("wrapped:", yuio.io.streams_wrapped())
            print("stderr:", sys.stderr is sys.__stderr__)
            """,
            tmp_path,
        )

        assert "interactive: False" in result
        assert "display: True" in result
        assert "wrapped: False" in result
        assert "stderr: True" in result


class TestAsk:
    def test_simple(self, io_mocker: IOMocker):
        io_mocker.expect_screen(
            [
                "> Hello?            ",
                ">                   ",
                "f1 help             ",
                "                    ",
                "                    ",
            ],
        )
        io_mocker.text("Hii~")
        io_mocker.key(yuio.widget.Key.ENTER)

        with io_mocker.mock():
            assert yuio.io.ask("Hello?") == "Hii~"

    def test_empty(self, io_mocker: IOMocker):
        io_mocker.expect_screen(
            [
                "> Hello?            ",
                ">                   ",
                "f1 help             ",
                "                    ",
                "                    ",
            ],
        )
        io_mocker.key(yuio.widget.Key.ENTER)
        io_mocker.expect_screen(
            [
                "> Hello?            ",
                ">                   ",
                "▲ Input is required ",
                "f1 help             ",
                "                    ",
            ],
        )
        io_mocker.text("123")
        io_mocker.key(yuio.widget.Key.ENTER)

        with io_mocker.mock():
            assert yuio.io.ask("Hello?") == "123"

    def test_format(self, io_mocker: IOMocker):
        io_mocker.expect_screen(
            [
                "> What's your deal? ",
                ">                   ",
                "f1 help             ",
                "                    ",
                "                    ",
            ],
        )
        io_mocker.text("meow =^..^=")
        io_mocker.key(yuio.widget.Key.ENTER)

        with io_mocker.mock():
            assert yuio.io.ask("What's your %s?", "deal") == "meow =^..^="

    def test_add_colon(self, io_mocker: IOMocker):
        io_mocker.expect_screen(
            [
                "> Enter something:  ",
                ">                   ",
                "f1 help             ",
                "                    ",
                "                    ",
            ],
        )
        io_mocker.text("123")
        io_mocker.key(yuio.widget.Key.ENTER)

        with io_mocker.mock():
            assert yuio.io.ask("Enter something") == "123"

    def test_dont_add_colon(self, io_mocker: IOMocker):
        io_mocker.expect_screen(
            [
                "> Enter something:  ",
                ">                   ",
                "f1 help             ",
                "                    ",
                "                    ",
            ],
        )
        io_mocker.text("123")
        io_mocker.key(yuio.widget.Key.ENTER)

        with io_mocker.mock():
            assert yuio.io.ask("Enter something:") == "123"

    def test_default(self, io_mocker: IOMocker):
        io_mocker.expect_screen(
            [
                "> Q?                ",
                "> {default}         ",
                "f1 help             ",
                "                    ",
                "                    ",
            ],
        )
        io_mocker.key(yuio.widget.Key.ENTER)

        with io_mocker.mock():
            assert yuio.io.ask("Q?", default_interactive="{default}") == "{default}"

    def test_default_overridden(self, io_mocker: IOMocker):
        io_mocker.expect_screen(
            [
                "> Q?                ",
                "> {default}         ",
                "f1 help             ",
                "                    ",
                "                    ",
            ],
        )
        io_mocker.text("foo!")
        io_mocker.key(yuio.widget.Key.ENTER)

        with io_mocker.mock():
            assert yuio.io.ask("Q?", default_interactive="{default}") == "foo!"

    def test_default_optional(self, io_mocker: IOMocker):
        io_mocker.expect_screen(
            [
                "> Q?                ",
                "> <none>            ",
                "f1 help             ",
                "                    ",
                "                    ",
            ],
        )
        io_mocker.key(yuio.widget.Key.ENTER)

        with io_mocker.mock():
            assert yuio.io.ask("Q?", default_interactive=None) is None

    def test_default_other_type(self, io_mocker: IOMocker):
        io_mocker.expect_screen(
            [
                "> Q?                ",
                "> 10                ",
                "f1 help             ",
                "                    ",
                "                    ",
            ],
        )
        io_mocker.key(yuio.widget.Key.ENTER)

        with io_mocker.mock():
            assert yuio.io.ask("Q?", default_interactive=10) == 10

    def test_default_add_colon(self, io_mocker: IOMocker):
        io_mocker.expect_screen(
            [
                "> Q:                ",
                "> {default}         ",
                "f1 help             ",
                "                    ",
                "                    ",
            ],
        )
        io_mocker.key(yuio.widget.Key.ENTER)

        with io_mocker.mock():
            assert yuio.io.ask("Q", default_interactive="{default}") == "{default}"

    def test_default_dont_add_colon(self, io_mocker: IOMocker):
        io_mocker.expect_screen(
            [
                "> Q:                ",
                "> {default}         ",
                "f1 help             ",
                "                    ",
                "                    ",
            ],
        )
        io_mocker.key(yuio.widget.Key.ENTER)

        with io_mocker.mock():
            assert yuio.io.ask("Q:", default_interactive="{default}") == "{default}"

    def test_input_description(self, io_mocker: IOMocker):
        io_mocker.expect_screen(
            [
                "> Q:                ",
                ">                   ",
                "<text> • f1 help    ",
                "                    ",
                "                    ",
            ],
        )
        io_mocker.key(yuio.widget.Key.F1)
        io_mocker.expect_screen(
            [
                "Input Format        ",
                "                    ",
                "            <text>  ",
                "                    ",
                ":                   ",
            ],
        )
        io_mocker.key(yuio.widget.Key.ESCAPE)
        io_mocker.text("123")
        io_mocker.key(yuio.widget.Key.ENTER)

        with io_mocker.mock():
            assert yuio.io.ask("Q:", input_description="<text>") == "123"

    def test_default_description(self, io_mocker: IOMocker):
        io_mocker.expect_screen(
            [
                "> Q:                ",
                "> <default>         ",
                "f1 help             ",
                "                    ",
                "                    ",
            ],
        )
        io_mocker.key(yuio.widget.Key.ENTER)

        with io_mocker.mock():
            assert (
                yuio.io.ask(
                    "Q:",
                    default_interactive="{default}",
                    default_description="<default>",
                )
                == "{default}"
            )

    def test_parser(self, io_mocker: IOMocker):
        io_mocker.expect_screen(
            [
                "> Are you there?    ",
                "> no                ",
                "  yes               ",
                "f1 help             ",
                "                    ",
            ],
        )
        io_mocker.key(yuio.widget.Key.TAB)
        io_mocker.key(yuio.widget.Key.ENTER)

        with io_mocker.mock():
            assert yuio.io.ask("Are you there?", parser=yuio.parse.Bool())

    def test_type_hint(self, io_mocker: IOMocker):
        io_mocker.expect_screen(
            [
                "> Are you there?    ",
                "> no                ",
                "  yes               ",
                "f1 help             ",
                "                    ",
            ],
        )
        io_mocker.key(yuio.widget.Key.TAB)
        io_mocker.key(yuio.widget.Key.ENTER)

        with io_mocker.mock():
            assert yuio.io.ask[bool]("Are you there?")

    def test_type_hint_and_parser(self, io_mocker: IOMocker):
        io_mocker.expect_screen(
            [
                "> Enter some numbers",
                ">                   ",
                "f1 help             ",
                "                    ",
                "                    ",
            ],
        )
        io_mocker.text("123 456")
        io_mocker.key(yuio.widget.Key.ENTER)

        with io_mocker.mock():
            assert yuio.io.ask[bool](
                "Enter some numbers",
                parser=yuio.parse.List(yuio.parse.Int()),  # type: ignore
            ) == [123, 456]

    def test_secret(self, io_mocker: IOMocker):
        io_mocker.expect_screen(
            [
                "> Enter password:   ",
                ">                   ",
                "f1 help             ",
                "                    ",
                "                    ",
            ],
        )
        io_mocker.text("123 456")
        io_mocker.expect_screen(
            [
                "> Enter password:   ",
                "> *******           ",
                "f1 help             ",
                "                    ",
                "                    ",
            ],
        )
        io_mocker.key(yuio.widget.Key.ENTER)

        with io_mocker.mock():
            assert (
                yuio.io.ask[yuio.parse.SecretString]("Enter password").data == "123 456"
            )

    def test_error_highlighting(self, io_mocker: IOMocker):
        io_mocker.expect_screen(
            [
                "> Enter some numbers",
                ">                   ",
                "f1 help             ",
                "                    ",
                "                    ",
            ],
        )
        io_mocker.text("123 xxx 456")
        io_mocker.key(yuio.widget.Key.ENTER)
        io_mocker.expect_screen(
            [
                "> Enter some numbers",
                "> 123 xxx 456       ",
                "▲ Can't parse 'xxx' ",
                "  as int            ",
                "f1 help             ",
            ],
            [
                "mmbbbbbbbbbbbbbbbbbb",
                "      RRR           ",
                "mmrrrrrrrrrrrrmmmmm ",
                "  rrrmmm            ",
                "                    ",
            ],
        )
        io_mocker.key("g", ctrl=True)
        io_mocker.key("w", ctrl=True)
        io_mocker.expect_screen(
            [
                "> Enter some numbers",
                "> 123  456          ",
                "f1 help             ",
                "                    ",
                "                    ",
            ],
            [
                "mmbbbbbbbbbbbbbbbbbb",
                "                    ",
                "                    ",
                "                    ",
                "                    ",
            ],
        )
        io_mocker.key(yuio.widget.Key.ENTER)

        with io_mocker.mock():
            assert yuio.io.ask[list[int]]("Enter some numbers") == [123, 456]


class TestAskStringHints:
    @pytest.fixture(autouse=True)
    def capture_parser(self, monkeypatch: pytest.MonkeyPatch):
        monkeypatch.setattr(yuio.io, "_ask", lambda *args, **kwargs: kwargs["parser"])

    def test_a_string_hint_resolves_a_local_name(self):
        Count = int  # noqa: F841

        assert isinstance(yuio.io.ask["Count"]("Q"), yuio.parse.Int)

    @pytest.mark.skipif(
        sys.version_info < (3, 11),
        reason="strings inside builtin generics are evaluated since 3.11",
    )
    def test_a_nested_string_resolves_a_module_name(self):
        parser = yuio.io.ask[list["pathlib.Path"]]("Q")

        assert repr(parser) == "List(Path)"


class TestAskTyping:
    """
    Static type-inference coverage for :obj:`yuio.io.ask`.

    The ``assert_types`` fixture (``test/conftest.py``) runs a type checker on
    each snippet, so these are real tests in the suite rather than a separate
    type-check pass. It is parametrized over pyright, ty, and pyrefly and carries
    the gating marks, so each test runs once per checker: ty/pyrefly in the quick
    ``poe test``, pyright only under ``full`` (CI).

    """

    def test_ask_subscript_repr(self) -> None:
        # Subscripting `ask` builds a callable at runtime; its repr echoes the hint.
        assert repr(yuio.io.ask) == "ask"
        assert repr(yuio.io.ask[int]) == "ask[int]"

    def test_ask_inference(self, assert_types) -> None:
        assert_types(
            """
            import enum

            import yuio
            import yuio.io
            import yuio.parse
            from typing_extensions import Annotated, Literal, Optional, assert_type, cast

            class Beverage(enum.Enum):
                COFFEE = 1
                TEA = 2

            # Subscript inference: plain types, enums, generic collections.
            assert_type(yuio.io.ask[int]("n"), int)
            assert_type(yuio.io.ask[str]("s"), str)
            assert_type(yuio.io.ask[bool]("y?", default=True), bool)
            assert_type(yuio.io.ask[Beverage]("drink"), Beverage)
            assert_type(yuio.io.ask[list[int]]("nums"), list[int])
            assert_type(yuio.io.ask[dict[str, int]]("m"), dict[str, int])

            # Bare call parses as `str`.
            assert_type(yuio.io.ask("text"), str)

            # `default=None` widens to `T | None`.
            assert_type(yuio.io.ask("text", default=None), str | None)
            assert_type(yuio.io.ask[int]("n", default=None), int | None)

            # A concrete non-None default widens the result; a bare string
            # literal trips ty's literal inference, so pin the type with `cast`.
            skip = cast(str, "none")
            assert_type(yuio.io.ask[int]("n", default=skip), int | str)

            assert_type(
                yuio.io.ask[int]("n", default_interactive=1, default=skip), int | str
            )

            dyn = cast(str, "n")
            assert_type(yuio.io.ask[int]("n %s", "x"), int)
            assert_type(yuio.io.ask[int](dyn), int)
            assert_type(yuio.io.ask("text %s", "x"), str)
            assert_type(yuio.io.ask(dyn), str)

            # `parser=` drives inference, including through a wrapped parser.
            assert_type(yuio.io.ask("n", parser=yuio.parse.Int()), int)
            list_parser = yuio.parse.List(yuio.parse.Int())
            assert_type(yuio.io.ask("nums", parser=list_parser), list[int])

            # An explicitly-annotated empty collection default stays `T` (a bare
            # `default=[]` would infer differently across checkers).
            empty: list[int] = []
            assert_type(yuio.io.ask[list[int]]("nums", default=empty), list[int])

            # Forwarding wrapper: `M` falls back to `Never`, so this returns `int`.
            def forward(msg: str, default: int | yuio.Missing = yuio.MISSING) -> int:
                return yuio.io.ask[int](msg, default=default)

            # A subscript is a type argument, so any type expression works.
            Alias = int | None
            assert_type(yuio.io.ask[Literal["a", "b"]]("x"), Literal["a", "b"])
            assert_type(yuio.io.ask[Annotated[int, "meta"]]("x"), int)
            assert_type(yuio.io.ask[int | str]("x"), int | str)
            assert_type(yuio.io.ask[Optional[int]]("x"), int | None)
            assert_type(yuio.io.ask[Alias]("x"), int | None)
            assert_type(yuio.io.ask[list[Literal["a"]]]("x"), list[Literal["a"]])
            assert_type(yuio.io.ask[int | None]("x", default=None), int | None)
            """
        )

    @pytest.mark.parametrize(
        ("code", "expect"),
        [
            pytest.param(
                """
                import yuio.io
                yuio.io.ask["int"]("x")
                """,
                {
                    # pyrefly doesn't read a string as a type argument here.
                    "pyrefly": [(2, "not-a-type")],
                },
                id="string",
            ),
            pytest.param(
                """
                import yuio.io
                import yuio.parse
                yuio.io.ask[bool]("x", parser=yuio.parse.Int())
                """,
                {
                    "pyright": [(3, "reportArgumentType"), (3, "reportCallIssue")],
                    "ty": [(3, "no-matching-overload")],
                    "pyrefly": [(3, "no-matching-overload")],
                },
                id="mismatched-parser",
            ),
        ],
    )
    def test_ask_non_inferring_forms(self, assert_types, code, expect) -> None:
        # The exact (line, code) per checker is pinned so a test can't pass on
        # an unrelated error masking the expected one.
        assert_types(code, expect=expect)


class TestModuleChannelTyping:
    """
    Static typing of the lazy module attributes :obj:`yuio.io.stdout` and
    :obj:`yuio.io.stderr`.
    """

    def test_module_channels_are_message_channels(self, assert_types) -> None:
        assert_types(
            """
            import yuio.io
            from typing_extensions import assert_type

            assert_type(yuio.io.stdout, yuio.io.MessageChannelBase)
            assert_type(yuio.io.stderr, yuio.io.MessageChannelBase)
            """
        )

    def test_a_misspelled_module_attribute_is_an_error(self, assert_types) -> None:
        assert_types(
            """
            import yuio.io

            yuio.io.stdotu
            """,
            expect={
                "pyright": [(3, "reportAttributeAccessIssue")],
                "ty": [(3, "missing-attribute")],
                "pyrefly": [(3, "missing-attribute")],
            },
        )


class TestAskNoColor:
    @pytest.fixture
    def term(self, ostream: io.StringIO, istream: _t.TextIO) -> yuio.term.Term:
        return make_term(ostream, istream, color_support=yuio.term.ColorSupport.NONE)

    def test_simple(self, io_mocker: IOMocker):
        io_mocker.expect_screen(
            [
                "> Hello?            ",
            ],
        )
        io_mocker.expect_istream_readline("Hii~")

        with io_mocker.mock():
            assert yuio.io.ask("Hello?") == "Hii~"

    def test_empty(self, io_mocker: IOMocker):
        io_mocker.expect_screen(
            [
                "> Hello?            ",
            ],
        )
        io_mocker.expect_istream_readline("\n")
        io_mocker.expect_screen(
            [
                "> Hello?            ",
                "Input is required.  ",
                "> Hello?            ",
            ],
        )
        io_mocker.expect_istream_readline("Hii~\n")

        with io_mocker.mock():
            assert yuio.io.ask("Hello?") == "Hii~"

    def test_format(self, io_mocker: IOMocker):
        io_mocker.expect_screen(
            [
                "> What's your deal? ",
            ],
        )
        io_mocker.expect_istream_readline("meow =^..^=\n")

        with io_mocker.mock():
            assert yuio.io.ask("What's your %s?", "deal") == "meow =^..^="

    def test_add_colon(self, io_mocker: IOMocker):
        io_mocker.expect_screen(
            [
                "> Enter something:  ",
            ],
        )
        io_mocker.expect_istream_readline("123\n")

        with io_mocker.mock():
            assert yuio.io.ask("Enter something") == "123"

    def test_dont_add_colon(self, io_mocker: IOMocker):
        io_mocker.expect_screen(
            [
                "> Enter something:  ",
            ],
        )
        io_mocker.expect_istream_readline("123\n")

        with io_mocker.mock():
            assert yuio.io.ask("Enter something:") == "123"

    def test_default(self, io_mocker: IOMocker):
        io_mocker.expect_screen(
            [
                "> Q? [{default}]    ",
            ],
        )
        io_mocker.expect_istream_readline("\n")

        with io_mocker.mock():
            assert yuio.io.ask("Q?", default_interactive="{default}") == "{default}"

    def test_default_overridden(self, io_mocker: IOMocker):
        io_mocker.expect_screen(
            [
                "> Q? [{default}]    ",
            ],
        )
        io_mocker.expect_istream_readline("foo!\n")

        with io_mocker.mock():
            assert yuio.io.ask("Q?", default_interactive="{default}") == "foo!"

    def test_default_optional(self, io_mocker: IOMocker):
        io_mocker.expect_screen(
            [
                "> Q? [<none>]       ",
            ],
        )
        io_mocker.expect_istream_readline("\n")

        with io_mocker.mock():
            assert yuio.io.ask("Q?", default_interactive=None) is None

    def test_default_other_type(self, io_mocker: IOMocker):
        io_mocker.expect_screen(
            [
                "> Q? [10]           ",
            ],
        )
        io_mocker.expect_istream_readline("\n")

        with io_mocker.mock():
            assert yuio.io.ask("Q?", default_interactive=10) == 10

    def test_default_add_colon(self, io_mocker: IOMocker):
        io_mocker.expect_screen(
            [
                "> Q [{default}]:    ",
            ],
        )
        io_mocker.expect_istream_readline("\n")

        with io_mocker.mock():
            assert yuio.io.ask("Q", default_interactive="{default}") == "{default}"

    def test_default_dont_add_colon(self, io_mocker: IOMocker):
        io_mocker.expect_screen(
            [
                "> Q [{default}]:    ",
            ],
        )
        io_mocker.expect_istream_readline("\n")

        with io_mocker.mock():
            assert yuio.io.ask("Q:", default_interactive="{default}") == "{default}"

    def test_input_description(self, io_mocker: IOMocker):
        io_mocker.expect_screen(
            [
                "> Q (<text>):       ",
            ],
        )
        io_mocker.expect_istream_readline("123\n")

        with io_mocker.mock():
            assert yuio.io.ask("Q:", input_description="<text>") == "123"

    def test_default_description(self, io_mocker: IOMocker):
        io_mocker.expect_screen(
            [
                "> Q [<default>]:    ",
            ],
        )
        io_mocker.expect_istream_readline("\n")

        with io_mocker.mock():
            assert (
                yuio.io.ask(
                    "Q:",
                    default_interactive="{default}",
                    default_description="<default>",
                )
                == "{default}"
            )

    def test_parser(self, io_mocker: IOMocker):
        io_mocker.expect_screen(
            [
                "> Are you there?    ",
                "  - yes             ",
                "  - no              ",
                ">                   ",
            ],
        )
        io_mocker.expect_istream_readline("what?\n")
        io_mocker.expect_screen(
            [
                "> Are you there?    ",
                "  - yes             ",
                "  - no              ",
                "> what?             ",
                "Can't parse 'what?' ",
                "as bool, should be  ",
                "yes, no, true, or   ",
                "false               ",
                ">                   ",
            ],
        )
        io_mocker.expect_istream_readline("y\n")

        with io_mocker.mock():
            assert yuio.io.ask("Are you there?", parser=yuio.parse.Bool())

    def test_parser_hint(self, io_mocker: IOMocker):
        io_mocker.expect_screen(
            [
                "> Are you there?    ",
                "  - yes             ",
                "  - no              ",
                ">                   ",
            ],
        )
        io_mocker.expect_istream_readline("what?\n")
        io_mocker.expect_screen(
            [
                "> Are you there?    ",
                "  - yes             ",
                "  - no              ",
                "> what?             ",
                "Can't parse 'what?' ",
                "as bool, should be  ",
                "yes, no, true, or   ",
                "false               ",
                ">                   ",
            ],
        )
        io_mocker.expect_istream_readline("y\n")

        with io_mocker.mock():
            assert yuio.io.ask[bool]("Are you there?")

    def test_type_hint_and_parser(self, io_mocker: IOMocker):
        io_mocker.expect_screen(
            [
                "> Enter some numbers",
                "  (<int>[ ...])     ",
                ">                   ",
            ],
        )
        io_mocker.expect_istream_readline("123 456\n")

        with io_mocker.mock():
            assert yuio.io.ask[bool](
                "Enter some numbers",
                parser=yuio.parse.List(yuio.parse.Int()),  # type: ignore
            ) == [123, 456]

    @pytest.mark.linux
    @pytest.mark.darwin
    def test_secret_fallback(self, io_mocker: IOMocker):
        io_mocker.expect_screen(
            [
                "Warning: Password   ",
                "input may be echoed.",
                "> Enter password:   ",
                "                    ",
                "                    ",
            ],
        )
        io_mocker.expect_istream_readline("123 456\n")

        with io_mocker.mock():
            assert (
                yuio.io.ask[yuio.parse.SecretString]("Enter password").data == "123 456"
            )

    @pytest.mark.linux
    @pytest.mark.darwin
    def test_secret_unix(
        self, io_mocker: IOMocker, term_device: int, monkeypatch: pytest.MonkeyPatch
    ):
        import termios

        # `ECHO` is an `lflag`, index three, which is the slot `_getpass` masks.
        mode = orig_mode = [0, 0, 0, termios.ECHO, 0, 0, []]

        def tcgetattr(fd):
            assert fd == term_device
            return mode[:]

        def tcsetattr(fd, flags, new_mode):
            assert fd == term_device
            nonlocal mode
            mode = new_mode[:]

        monkeypatch.setattr(termios, "tcgetattr", tcgetattr)
        monkeypatch.setattr(termios, "tcsetattr", tcsetattr)

        io_mocker.expect_screen(
            [
                "> Enter password:   ",
                "                    ",
                "                    ",
                "                    ",
                "                    ",
            ],
        )
        io_mocker.expect_eq(lambda: mode[3], 0)
        io_mocker.expect_istream_readline("123 456\n", echo=False)
        io_mocker.expect_mark()
        io_mocker.expect_eq(lambda: mode, orig_mode)
        io_mocker.expect_screen(
            [
                "> Enter password:   ",
                "                    ",
                "                    ",
                "                    ",
                "                    ",
            ],
        )

        with io_mocker.mock():
            assert (
                yuio.io.ask[yuio.parse.SecretString]("Enter password").data == "123 456"
            )
            io_mocker.mark()

    @pytest.mark.linux
    @pytest.mark.darwin
    def test_secret_unix_fallback_if_termios_throws(
        self, io_mocker: IOMocker, term_device: int, monkeypatch: pytest.MonkeyPatch
    ):
        import termios

        def tcgetattr(fd):
            assert fd == term_device
            return [0, 0, 0, termios.ECHO, 0, 0, []]

        def tcsetattr(fd, flags, new_mode):
            assert fd == term_device
            raise termios.error("error")

        monkeypatch.setattr(termios, "tcgetattr", tcgetattr)
        monkeypatch.setattr(termios, "tcsetattr", tcsetattr)

        io_mocker.expect_screen(
            [
                "Warning: Password   ",
                "input may be echoed.",
                "> Enter password:   ",
                "                    ",
                "                    ",
            ],
        )
        io_mocker.expect_istream_readline("123 456\n", echo=False)

        with io_mocker.mock():
            assert (
                yuio.io.ask[yuio.parse.SecretString]("Enter password").data == "123 456"
            )

    @pytest.mark.linux
    @pytest.mark.darwin
    def test_secret_unix_raise_if_termios_throws_after_readline(
        self, io_mocker: IOMocker, term_device: int, monkeypatch: pytest.MonkeyPatch
    ):
        import termios

        mode = orig_mode = [0, 0, 0, termios.ECHO, 0, 0, []]
        n_calls = 0

        def tcgetattr(fd):
            assert fd == term_device
            return mode[:]

        def tcsetattr(fd, flags, new_mode):
            assert fd == term_device
            nonlocal mode, n_calls
            mode = new_mode[:]
            if n_calls == 1:
                raise termios.error("error")
            n_calls += 1

        monkeypatch.setattr(termios, "tcgetattr", tcgetattr)
        monkeypatch.setattr(termios, "tcsetattr", tcsetattr)

        io_mocker.expect_screen(
            [
                "> Enter password:   ",
                "                    ",
                "                    ",
                "                    ",
                "                    ",
            ],
        )
        io_mocker.expect_eq(lambda: mode[3], 0)
        io_mocker.expect_istream_readline("123 456\n", echo=False)

        with io_mocker.mock(), pytest.raises(termios.error, match=r"^error$"):
            assert (
                yuio.io.ask[yuio.parse.SecretString]("Enter password").data == "123 456"
            )

        assert mode == orig_mode

    @pytest.mark.linux
    @pytest.mark.darwin
    def test_secret_unix_end_of_input(
        self, io_mocker: IOMocker, term_device: int, monkeypatch: pytest.MonkeyPatch
    ):
        import termios

        mode = orig_mode = [0, 0, 0, termios.ECHO, 0, 0, []]

        def tcgetattr(fd):
            assert fd == term_device
            return mode[:]

        def tcsetattr(fd, flags, new_mode):
            assert fd == term_device
            nonlocal mode
            mode = new_mode[:]

        monkeypatch.setattr(termios, "tcgetattr", tcgetattr)
        monkeypatch.setattr(termios, "tcsetattr", tcsetattr)

        io_mocker.expect_istream_readline("", echo=False)

        with io_mocker.mock():
            assert (
                yuio.io.ask[yuio.parse.SecretString]("Enter password", default="Boop!")
                == "Boop!"
            )

        assert mode == orig_mode

    @pytest.mark.linux
    @pytest.mark.darwin
    def test_secret_end_of_input_reports_the_skip_without_naming_the_value(
        self, io_mocker: IOMocker, ostream: io.StringIO, monkeypatch: pytest.MonkeyPatch
    ):
        # A `None` default wraps the parser in `Optional`, which `is_secret` must
        # survive.
        monkeypatch.setattr("yuio.term._IN_CI", False)

        io_mocker.expect_istream_readline("")

        with io_mocker.mock():
            assert (
                yuio.io.ask(
                    "Enter password",
                    parser=_UnmaskedSecret(),
                    default_interactive=None,
                    default="s3cret",
                )
                == "s3cret"
            )

        # Unwrapped, since the report's line breaks depend on the prompt before it.
        report = " ".join(ostream.getvalue().split())
        assert (
            "Not asking Enter password because the input stream ran out, "
            "using the default" in report
        )
        assert "s3cret" not in report

    @pytest.mark.windows
    def test_secret_windows(self, io_mocker: IOMocker, monkeypatch: pytest.MonkeyPatch):
        import msvcrt

        input_str = "X\b\b\basX\bd\0\0dsa\r\n"
        output_str = ""
        input_index = 0

        def getwch():
            nonlocal input_index
            assert input_index < len(input_str)
            c = input_str[input_index]
            input_index += 1
            return c

        def putwch(c):
            nonlocal output_str
            output_str += c

        monkeypatch.setattr(msvcrt, "getwch", getwch)
        monkeypatch.setattr(msvcrt, "putwch", putwch)

        io_mocker.expect_screen(
            [
                "> Enter password:   ",
                "                    ",
                "                    ",
                "                    ",
                "                    ",
            ],
        )

        with io_mocker.mock():
            assert (
                yuio.io.ask[yuio.parse.SecretString]("Enter password").data == "asddsa"
            )

        assert output_str == "*\b \b***\b \b****\r\n"

    @pytest.mark.windows
    def test_secret_windows_keyboard_interrupt(
        self, io_mocker: IOMocker, monkeypatch: pytest.MonkeyPatch
    ):
        import msvcrt

        input_str = "abc\003"
        output_str = ""
        input_index = 0

        def getwch():
            nonlocal input_index
            assert input_index < len(input_str)
            c = input_str[input_index]
            input_index += 1
            return c

        def putwch(c):
            nonlocal output_str
            output_str += c

        monkeypatch.setattr(msvcrt, "getwch", getwch)
        monkeypatch.setattr(msvcrt, "putwch", putwch)

        io_mocker.expect_screen(
            [
                "> Enter password:   ",
                "                    ",
                "                    ",
                "                    ",
                "                    ",
            ],
        )

        with io_mocker.mock(), pytest.raises(KeyboardInterrupt):
            assert (
                yuio.io.ask[yuio.parse.SecretString]("Enter password").data == "asddsa"
            )

        assert output_str == "***"


class TestPromptStyleLadder:
    @pytest.fixture
    def term(
        self, request: pytest.FixtureRequest, ostream: io.StringIO, istream: _t.TextIO
    ) -> yuio.term.InteractiveTerm:
        # A test that doesn't name a rung gets the top one.
        color_support, ostream_is_tty = getattr(
            request, "param", (yuio.term.ColorSupport.ANSI, True)
        )
        return yuio.term.InteractiveTerm(
            ostream,
            istream,
            color_support=color_support,
            ostream_is_tty=ostream_is_tty,
            istream_is_tty=True,
            is_same_device=True,
            is_unicode=True,
        )

    @pytest.mark.parametrize(
        "term", [(yuio.term.ColorSupport.ANSI, True)], indirect=True
    )
    def test_a_terminal_that_supports_colors_gets_the_selection_widget(
        self, io_mocker: IOMocker
    ):
        # Basic colour is the bar, not the true colour other terminals here report.
        io_mocker.expect_screen(
            [
                "> Where?            ",
                "> us-east           ",
                "  eu-west           ",
                "f1 help             ",
                "                    ",
            ],
        )
        io_mocker.key(yuio.widget.Key.ENTER)

        with io_mocker.mock():
            assert (
                yuio.io.ask("Where?", parser=yuio.parse.Literal("us-east", "eu-west"))
                == "us-east"
            )

    @pytest.mark.parametrize(
        "term", [(yuio.term.ColorSupport.NONE, True)], indirect=True
    )
    def test_a_terminal_without_colors_gets_the_plain_prompt(self, io_mocker: IOMocker):
        io_mocker.expect_istream_readline("us-east\n")

        with io_mocker.mock():
            assert (
                yuio.io.ask("Where?", parser=yuio.parse.Literal("us-east", "eu-west"))
                == "us-east"
            )

    @pytest.mark.parametrize(
        "term", [(yuio.term.ColorSupport.ANSI_TRUE, False)], indirect=True
    )
    def test_a_destination_that_is_not_a_terminal_is_not_asked_at_all(
        self, monkeypatch: pytest.MonkeyPatch
    ):
        _pin_prompt_state(monkeypatch, PromptState.OUTPUT_NOT_A_TERMINAL)

        assert (
            yuio.io.ask(
                "Where?",
                parser=yuio.parse.Literal("us-east", "eu-west"),
                default="us-east",
            )
            == "us-east"
        )


class TestPlainPromptChoices:
    @pytest.fixture
    def term(
        self,
        ostream: io.StringIO,
        istream: _t.TextIO,
        request: pytest.FixtureRequest,
    ) -> yuio.term.Term:
        return make_term(
            ostream,
            istream,
            color_support=yuio.term.ColorSupport.NONE,
            **getattr(request, "param", {}),
        )

    @pytest.fixture
    def width(self, request: pytest.FixtureRequest) -> int:
        # Wide enough that a prompt and its choices stay on one line.
        return getattr(request, "param", 200)

    @pytest.fixture
    def answers(self, term_device: int) -> io.StringIO:
        # A seekable buffer as the terminal's input, so a test can seed lines. On
        # the terminal's device, so its two sides read as one place.
        return _MockedOStream(device=term_device)

    @pytest.fixture
    def istream(self, answers: io.StringIO) -> _t.TextIO:
        return answers

    @pytest.fixture
    def regions(self) -> list[str]:
        # Ten, so the listing is longer than a narrow terminal.
        return [f"region-{i:02}" for i in range(10)]

    def test_the_prompt_names_every_valid_choice(
        self, answers: io.StringIO, ostream: io.StringIO
    ):
        answers.write("eu-west\n")
        answers.seek(0)

        assert (
            yuio.io.ask(
                "Where?", parser=yuio.parse.Literal("us-east", "eu-west", "ap-south")
            )
            == "eu-west"
        )

        assert ostream.getvalue() == "> Where? ({us-east|eu-west|ap-south}) "

    def test_a_string_returned_by_describe_is_shown(
        self, answers: io.StringIO, ostream: io.StringIO
    ):
        class Hinted(yuio.parse.Str):
            def describe(self):  # type: ignore[override]
                return "a hint"

        answers.write("x\n")
        answers.seek(0)

        assert yuio.io.ask("Where?", parser=Hinted()) == "x"

        assert ostream.getvalue() == "> Where? (a hint) "

    def test_a_lone_choice_is_named_without_braces(
        self, answers: io.StringIO, ostream: io.StringIO
    ):
        answers.write("us-east\n")
        answers.seek(0)

        assert yuio.io.ask("Where?", parser=yuio.parse.Literal("us-east")) == "us-east"

        assert ostream.getvalue() == "> Where? (us-east) "

    def test_the_prompt_lists_every_choice_of_a_long_set(
        self, regions: list[str], answers: io.StringIO, ostream: io.StringIO
    ):
        answers.write("region-03\n")
        answers.seek(0)

        assert (
            yuio.io.ask("Where?", parser=yuio.parse.OneOf(yuio.parse.Str(), regions))
            == "region-03"
        )

        prompt = ostream.getvalue()
        for region in regions:
            assert region in prompt

    def test_a_union_lists_the_choices_of_every_member(
        self, regions: list[str], answers: io.StringIO, ostream: io.StringIO
    ):
        answers.write("region-03\n")
        answers.seek(0)

        assert (
            yuio.io.ask(
                "Where?",
                parser=yuio.parse.Union(
                    yuio.parse.OneOf(yuio.parse.Str(), regions),
                    yuio.parse.Literal("us-east", "eu-west"),
                ),
            )
            == "region-03"
        )

        assert ostream.getvalue() == (
            "> Where? ({region-00|region-01|region-02|region-03|region-04"
            "|region-05|region-06|region-07|region-08|region-09"
            "|us-east|eu-west}) "
        )

    def test_a_union_that_also_takes_free_form_input_says_so(
        self, answers: io.StringIO, ostream: io.StringIO
    ):
        answers.write("anywhere\n")
        answers.seek(0)

        assert (
            yuio.io.ask(
                "Where?",
                parser=yuio.parse.Union(
                    yuio.parse.Literal("us-east", "eu-west"),
                    yuio.parse.Str(),
                ),
            )
            == "anywhere"
        )

        assert ostream.getvalue() == "> Where? ({us-east|eu-west|<str>}) "

    def test_a_set_lists_the_values_its_items_accept(
        self, regions: list[str], answers: io.StringIO, ostream: io.StringIO
    ):
        answers.write("region-03 region-05\n")
        answers.seek(0)

        assert yuio.io.ask(
            "Where?",
            parser=yuio.parse.Set(yuio.parse.OneOf(yuio.parse.Str(), regions)),
        ) == {"region-03", "region-05"}

        assert ostream.getvalue() == (
            "> Where? ({region-00|region-01|region-02|region-03|region-04"
            "|region-05|region-06|region-07|region-08|region-09}[ ...]) "
        )

    def test_a_delimited_collection_lists_its_values_with_its_delimiter(
        self, answers: io.StringIO, ostream: io.StringIO
    ):
        answers.write("a,c\n")
        answers.seek(0)

        assert yuio.io.ask(
            "Where?",
            parser=yuio.parse.List(yuio.parse.Literal("a", "b", "c"), delimiter=","),
        ) == ["a", "c"]

        assert ostream.getvalue() == "> Where? ({a|b|c}[,...]) "

    def test_a_none_default_does_not_cost_a_collection_its_listing(
        self, regions: list[str], answers: io.StringIO, ostream: io.StringIO
    ):
        answers.write("region-03 region-05\n")
        answers.seek(0)

        assert yuio.io.ask(
            "Where?",
            parser=yuio.parse.Set(yuio.parse.OneOf(yuio.parse.Str(), regions)),
            default_interactive=None,
        ) == {"region-03", "region-05"}

        assert ostream.getvalue() == (
            "> Where? ({region-00|region-01|region-02|region-03|region-04"
            "|region-05|region-06|region-07|region-08|region-09}[ ...])"
            " [<none>] "
        )

    def test_a_parser_that_narrowed_its_values_away_lists_none_of_them(
        self, answers: io.StringIO, ostream: io.StringIO
    ):
        answers.write("a\n")
        answers.seek(0)

        with pytest.raises(yuio.io.UserIoError):
            yuio.io.ask(
                "Where?",
                parser=yuio.parse.OneOf(yuio.parse.Literal("a", "b"), []),
            )

        assert ostream.getvalue() == "> Where? Can't parse 'a', should be\n> Where? "

    def test_a_collection_of_a_narrowed_away_parser_lists_none_of_them(
        self, answers: io.StringIO, ostream: io.StringIO
    ):
        answers.write("a\n")
        answers.seek(0)

        with pytest.raises(yuio.io.UserIoError):
            yuio.io.ask(
                "Where?",
                parser=yuio.parse.Set(
                    yuio.parse.OneOf(yuio.parse.Literal("a", "b"), [])
                ),
            )

        assert ostream.getvalue() == (
            "> Where? ({}[ ...]) Can't parse 'a', should be\n> Where? ({}[ ...]) "
        )

    @pytest.mark.linux
    @pytest.mark.darwin
    def test_a_secret_prompt_names_none_of_its_values(
        self, regions: list[str], answers: io.StringIO, ostream: io.StringIO
    ):
        answers.write("region-03\n")
        answers.seek(0)

        assert (
            yuio.io.ask(
                "Where?",
                parser=yuio.parse.Secret(yuio.parse.OneOf(yuio.parse.Str(), regions)),
            ).data
            == "region-03"
        )

        assert ostream.getvalue() == "Warning: Password input may be echoed.\n> Where? "

    @pytest.mark.linux
    @pytest.mark.darwin
    def test_a_short_secret_set_is_not_listed(
        self, answers: io.StringIO, ostream: io.StringIO
    ):
        answers.write("a\n")
        answers.seek(0)

        assert (
            yuio.io.ask(
                "Where?",
                parser=yuio.parse.Secret(
                    yuio.parse.OneOf(yuio.parse.Str(), ["a", "b"])
                ),
            ).data
            == "a"
        )

        assert ostream.getvalue() == "Warning: Password input may be echoed.\n> Where? "

    def test_a_label_replaces_the_listing_at_a_plain_prompt(
        self, answers: io.StringIO, ostream: io.StringIO
    ):
        answers.write("eu-west\n")
        answers.seek(0)

        assert (
            yuio.io.ask(
                "Where?",
                parser=yuio.parse.WithMeta(
                    yuio.parse.Literal("us-east", "eu-west"), desc="a region"
                ),
            )
            == "eu-west"
        )

        assert ostream.getvalue() == "> Where? (a region) "

    def test_a_failing_value_mapping_still_describes(
        self, answers: io.StringIO, ostream: io.StringIO
    ):

        def to_zone(region: str) -> str:
            if region == "eu-west":
                raise RuntimeError("no zone for eu-west")
            return region + "a"

        answers.write("us-east\n")
        answers.seek(0)

        assert (
            yuio.io.ask(
                "Where?",
                parser=yuio.parse.Map(
                    yuio.parse.Literal("us-east", "eu-west"), to_zone
                ),
            )
            == "us-easta"
        )

        assert ostream.getvalue() == "> Where? ({us-east|eu-west}) "

    def test_a_caller_supplied_description_replaces_the_listing(
        self, regions: list[str], answers: io.StringIO, ostream: io.StringIO
    ):
        answers.write("region-03\n")
        answers.seek(0)

        yuio.io.ask(
            "Where?",
            parser=yuio.parse.OneOf(yuio.parse.Str(), regions),
            input_description="a region",
        )

        assert ostream.getvalue() == "> Where? (a region) "

    def test_a_default_is_described_beside_the_choices(
        self, regions: list[str], answers: io.StringIO, ostream: io.StringIO
    ):
        answers.write("\n")
        answers.seek(0)

        assert (
            yuio.io.ask(
                "Where?",
                parser=yuio.parse.OneOf(yuio.parse.Str(), regions),
                default_interactive="region-00",
            )
            == "region-00"
        )

        assert ostream.getvalue() == (
            "> Where? ({region-00|region-01|region-02|region-03|region-04"
            "|region-05|region-06|region-07|region-08|region-09}) [region-00] "
        )

    @pytest.mark.parametrize("width", [40], indirect=True)
    def test_a_listing_wider_than_the_terminal_goes_under_the_question(
        self, regions: list[str], answers: io.StringIO, ostream: io.StringIO
    ):
        answers.write("region-03\n")
        answers.seek(0)

        yuio.io.ask("Where?", parser=yuio.parse.OneOf(yuio.parse.Str(), regions))

        assert ostream.getvalue() == (
            "> Where?\n" + "".join(f"  - {r}\n" for r in regions) + "> "
        )

    @pytest.mark.parametrize("width", [19], indirect=True)
    def test_a_hint_that_exactly_fits_stays_inline(
        self, answers: io.StringIO, ostream: io.StringIO
    ):
        answers.write("a\n")
        answers.seek(0)

        yuio.io.ask("Where?", parser=yuio.parse.Literal("a", "b", "c"))

        assert ostream.getvalue() == "> Where? ({a|b|c}) "

    @pytest.mark.parametrize("width", [18], indirect=True)
    def test_a_hint_one_column_too_wide_goes_under_the_question(
        self, answers: io.StringIO, ostream: io.StringIO
    ):
        answers.write("a\n")
        answers.seek(0)

        yuio.io.ask("Where?", parser=yuio.parse.Literal("a", "b", "c"))

        assert ostream.getvalue() == "> Where?\n  - a\n  - b\n  - c\n> "

    @pytest.mark.parametrize("width", [30], indirect=True)
    def test_a_list_of_choices_names_its_delimiter_on_its_own_line(
        self, answers: io.StringIO, ostream: io.StringIO
    ):
        answers.write("aaa\n")
        answers.seek(0)

        yuio.io.ask(
            "Where?", parser=yuio.parse.List(yuio.parse.Literal("aaa", "bbb", "ccc"))
        )

        assert ostream.getvalue() == (
            "> Where?\n  (space-separated)\n  - aaa\n  - bbb\n  - ccc\n> "
        )

    @pytest.mark.parametrize("width", [30], indirect=True)
    @pytest.mark.parametrize(
        ("delimiter", "note"),
        [(",", "comma-separated"), (";", 'separated by ";"')],
    )
    def test_a_delimiter_is_named_or_quoted(
        self, delimiter: str, note: str, answers: io.StringIO, ostream: io.StringIO
    ):
        answers.write("aaa\n")
        answers.seek(0)

        yuio.io.ask(
            "Where?",
            parser=yuio.parse.List(
                yuio.parse.Literal("aaa", "bbb", "ccc"), delimiter=delimiter
            ),
        )

        assert (
            ostream.getvalue() == f"> Where?\n  ({note})\n  - aaa\n  - bbb\n  - ccc\n> "
        )

    @pytest.mark.parametrize("width", [40], indirect=True)
    def test_a_union_listing_names_its_free_form_member(
        self, regions: list[str], answers: io.StringIO, ostream: io.StringIO
    ):
        answers.write("anywhere\n")
        answers.seek(0)

        yuio.io.ask(
            "Where?",
            parser=yuio.parse.Union(
                yuio.parse.OneOf(yuio.parse.Str(), regions), yuio.parse.Str()
            ),
        )

        assert ostream.getvalue() == (
            "> Where?\n" + "".join(f"  - {r}\n" for r in regions) + "  - <str>\n> "
        )

    @pytest.mark.parametrize("width", [20], indirect=True)
    def test_a_hint_that_is_not_a_set_of_values_takes_its_own_line(
        self, answers: io.StringIO, ostream: io.StringIO
    ):
        answers.write("x\n")
        answers.seek(0)

        yuio.io.ask(
            "Where?",
            parser=yuio.parse.Str(),
            input_description="a region of the northern hemisphere",
        )

        assert ostream.getvalue().startswith("> Where?\n  (a region")
        assert ostream.getvalue().endswith("\n> ")

    @pytest.mark.parametrize("width", [18], indirect=True)
    def test_a_hint_that_is_not_a_listing_goes_on_its_own_line(
        self, answers: io.StringIO, ostream: io.StringIO
    ):
        answers.write("h:1\n")
        answers.seek(0)

        yuio.io.ask(
            "Where?", parser=yuio.parse.Str(), input_description="<host>:<port>"
        )

        assert ostream.getvalue() == "> Where?\n  (<host>:<port>)\n> "

    def test_details_expand_the_block_and_the_hint_sits_above_the_input(
        self, answers: io.StringIO, ostream: io.StringIO
    ):
        answers.write("\n")
        answers.seek(0)

        yuio.io.ask(
            "Regions",
            parser=yuio.parse.Literal("aaa", "bbb"),
            default_interactive="aaa",
            details="Regions outside the EU need a DPA.",
        )

        assert ostream.getvalue() == (
            "> Regions\n  Regions outside the EU need a DPA.\n  - aaa\n  - bbb\n> [aaa] "
        )

    def test_a_pane_decoration_frames_the_block(
        self, answers: io.StringIO, ostream: io.StringIO
    ):
        answers.write("\n")
        answers.seek(0)
        yuio.io.get_theme().add_rule("question", yuio.theme.MARKER("| "))

        yuio.io.ask(
            "Regions",
            parser=yuio.parse.Literal("aaa", "bbb"),
            default_interactive="aaa",
            details="Regions outside the EU need a DPA.",
        )

        assert ostream.getvalue() == (
            "| Regions\n  Regions outside the EU need a DPA.\n  - aaa\n  - bbb\n| [aaa] "
        )

    @pytest.mark.parametrize("width", [40], indirect=True)
    def test_the_block_is_written_while_output_is_suspended(
        self,
        regions: list[str],
        answers: io.StringIO,
        ostream: io.StringIO,
        monkeypatch: pytest.MonkeyPatch,
    ):
        answers.write("region-03\n")
        answers.seek(0)
        written_before_suspend: list[str] = []
        enter = yuio.io.SuspendOutput.__enter__

        def recording_enter(self):
            written_before_suspend.append(ostream.getvalue())
            return enter(self)

        monkeypatch.setattr(yuio.io.SuspendOutput, "__enter__", recording_enter)

        yuio.io.ask("Where?", parser=yuio.parse.OneOf(yuio.parse.Str(), regions))

        assert written_before_suspend == [""]
        assert ostream.getvalue().endswith("  - region-09\n> ")

    def test_empty_details_mean_none(self, answers: io.StringIO, ostream: io.StringIO):
        answers.write("\n")
        answers.seek(0)

        yuio.io.ask(
            "Regions",
            parser=yuio.parse.Literal("aaa", "bbb"),
            default_interactive="aaa",
            details="",
        )

        assert ostream.getvalue() == "> Regions ({aaa|bbb}) [aaa]: "

    @pytest.mark.parametrize("width", [30], indirect=True)
    def test_a_wrapped_question_measures_its_last_line(
        self, answers: io.StringIO, ostream: io.StringIO
    ):
        answers.write("a\n")
        answers.seek(0)

        yuio.io.ask(
            "Pick the deployment region now", parser=yuio.parse.Literal("a", "b")
        )

        assert ostream.getvalue() == "> Pick the deployment region\n  now ({a|b}): "

    @pytest.mark.parametrize("width", [30], indirect=True)
    def test_a_retry_shows_the_whole_wrapped_question_again(
        self, answers: io.StringIO, ostream: io.StringIO
    ):
        answers.write("x\na\n")
        answers.seek(0)

        yuio.io.ask(
            "Pick the deployment region now", parser=yuio.parse.Literal("a", "b")
        )

        prompt = "> Pick the deployment region\n  now ({a|b}): "
        assert ostream.getvalue().count(prompt) == 2

    def test_an_explicit_newline_in_the_question_keeps_the_indents(
        self, answers: io.StringIO, ostream: io.StringIO
    ):
        answers.write("a\n")
        answers.seek(0)

        yuio.io.ask("Line one\nLine two", parser=yuio.parse.Literal("a", "b"))

        assert ostream.getvalue() == "> Line one\n  Line two ({a|b}): "

    @pytest.mark.parametrize("width", [40], indirect=True)
    def test_a_question_above_a_listing_has_no_colon(
        self, regions: list[str], answers: io.StringIO, ostream: io.StringIO
    ):
        answers.write("region-03\n")
        answers.seek(0)

        yuio.io.ask("Region", parser=yuio.parse.OneOf(yuio.parse.Str(), regions))

        assert ostream.getvalue() == (
            "> Region\n" + "".join(f"  - {r}\n" for r in regions) + "> "
        )

    @pytest.mark.parametrize("width", [40], indirect=True)
    def test_a_delimiter_note_takes_its_own_line(
        self, regions: list[str], answers: io.StringIO, ostream: io.StringIO
    ):
        answers.write("region-03\n")
        answers.seek(0)

        yuio.io.ask(
            "Regions",
            parser=yuio.parse.List(
                yuio.parse.OneOf(yuio.parse.Str(), regions), delimiter=","
            ),
        )

        assert ostream.getvalue().startswith("> Regions\n  (comma-separated)\n")

    @pytest.mark.parametrize("width", [40], indirect=True)
    def test_a_default_marker_after_a_colon_question_has_no_colon(
        self, regions: list[str], answers: io.StringIO, ostream: io.StringIO
    ):
        answers.write("\n")
        answers.seek(0)

        yuio.io.ask(
            "Region",
            parser=yuio.parse.OneOf(yuio.parse.Str(), regions),
            default_interactive="region-00",
        )

        assert ostream.getvalue().startswith("> Region\n")
        assert ostream.getvalue().endswith("  - region-09\n> [region-00] ")

    @pytest.mark.parametrize("width", [40], indirect=True)
    def test_the_default_marker_follows_a_listing(
        self, regions: list[str], answers: io.StringIO, ostream: io.StringIO
    ):
        answers.write("\n")
        answers.seek(0)

        assert (
            yuio.io.ask(
                "Where?",
                parser=yuio.parse.OneOf(yuio.parse.Str(), regions),
                default_interactive="region-00",
            )
            == "region-00"
        )

        assert ostream.getvalue().endswith("  - region-09\n> [region-00] ")

    @pytest.mark.parametrize("width", [40], indirect=True)
    @pytest.mark.parametrize("term", [{"ostream_is_tty": False}], indirect=True)
    def test_an_unknown_width_keeps_the_hint_inline(
        self, regions: list[str], answers: io.StringIO, ostream: io.StringIO
    ):
        # A non-tty output has no width.
        answers.write("region-03\n")
        answers.seek(0)

        yuio.io.ask("Where?", parser=yuio.parse.OneOf(yuio.parse.Str(), regions))

        assert ostream.getvalue().startswith("> Where? ({region-00|")


class TestWidgetPromptChoices:
    @pytest.fixture
    def width(self, request: pytest.FixtureRequest) -> int:
        # Wide enough for a format hint and the help entry beside it.
        return getattr(request, "param", 40)

    @pytest.fixture
    def regions(self) -> list[str]:
        # Ten, so the listing is longer than a narrow terminal.
        return [f"region-{i:02}" for i in range(10)]

    @pytest.mark.parametrize("width", [80], indirect=True)
    def test_a_long_list_of_values_fills_the_room_the_help_bar_has(
        self, regions: list[str], io_mocker: IOMocker, ctx: yuio.string.ReprContext
    ):
        # 80 columns, minus 7 for `f1 help`, minus 3 for the hint's separator.
        parser = yuio.parse.List(yuio.parse.OneOf(yuio.parse.Str(), regions))
        hint = str(parser.describe().truncate(ctx, 70))
        assert hint.count("region-") > 4
        io_mocker.expect_screen(
            [
                "> Where?".ljust(80),
                ">".ljust(80),
                f"{hint} • f1 help".ljust(80),
                " " * 80,
                " " * 80,
            ],
        )
        io_mocker.text("region-03")
        io_mocker.key(yuio.widget.Key.ENTER)

        with io_mocker.mock():
            assert yuio.io.ask("Where?", parser=parser) == ["region-03"]

    @pytest.mark.parametrize(
        ("width", "bar"),
        [(100, f"{'x' * 60} • f1 help"), (40, "f1 help")],
        indirect=["width"],
    )
    def test_a_caller_supplied_hint_fills_the_room_the_bar_has(
        self, io_mocker: IOMocker, width: int, bar: str
    ):
        # A text hint that does not fit collapses to an ellipsis, which is dropped.
        io_mocker.expect_screen(
            [
                "> Q?".ljust(width),
                ">".ljust(width),
                bar.ljust(width),
                " " * width,
                " " * width,
            ],
        )
        io_mocker.text("answer")
        io_mocker.key(yuio.widget.Key.ENTER)

        with io_mocker.mock():
            assert (
                yuio.io.ask("Q?", parser=yuio.parse.Str(), input_description="x" * 60)
                == "answer"
            )

    def test_the_widget_question_is_decorated(self, io_mocker: IOMocker):
        io_mocker.expect_screen(
            [
                "> Where?".ljust(40),
                ">".ljust(40),
                "f1 help".ljust(40),
                " " * 40,
                " " * 40,
            ],
        )
        io_mocker.text("x")
        io_mocker.key(yuio.widget.Key.ENTER)

        with io_mocker.mock():
            assert yuio.io.ask("Where?", parser=yuio.parse.Str()) == "x"

    def test_a_question_without_punctuation_gets_a_colon_when_the_widget_follows(
        self, io_mocker: IOMocker
    ):
        io_mocker.expect_screen(
            [
                "> Region:".ljust(40),
                ">".ljust(40),
                "f1 help".ljust(40),
                " " * 40,
                " " * 40,
            ],
        )
        io_mocker.text("x")
        io_mocker.key(yuio.widget.Key.ENTER)

        with io_mocker.mock():
            assert yuio.io.ask("Region", parser=yuio.parse.Str()) == "x"

    def test_details_go_under_the_question_and_remove_the_colon(
        self, io_mocker: IOMocker
    ):
        io_mocker.expect_screen(
            [
                "> Region".ljust(40),
                "  Debug is noisy.".ljust(40),
                ">".ljust(40),
                "f1 help".ljust(40),
                " " * 40,
            ],
        )
        io_mocker.text("x")
        io_mocker.key(yuio.widget.Key.ENTER)

        with io_mocker.mock():
            assert (
                yuio.io.ask(
                    "Region", parser=yuio.parse.Str(), details="Debug is noisy."
                )
                == "x"
            )

    def test_a_choice_widget_renders_the_block_without_a_hint(
        self, io_mocker: IOMocker
    ):
        io_mocker.expect_screen(
            [
                "> Where?".ljust(40),
                "  Pick one.".ljust(40),
                "> us-east".ljust(40),
                "  eu-west".ljust(40),
                "f1 help".ljust(40),
            ],
        )
        io_mocker.key(yuio.widget.Key.ENTER)

        with io_mocker.mock():
            assert (
                yuio.io.ask(
                    "Where?",
                    parser=yuio.parse.Literal("us-east", "eu-west"),
                    details="Pick one.",
                )
                == "us-east"
            )

    def test_the_error_line_uses_the_theme_decoration(self, io_mocker: IOMocker):
        io_mocker.text("x")
        io_mocker.key(yuio.widget.Key.ENTER)
        io_mocker.expect_screen(
            [
                "> N:".ljust(40),
                "> x".ljust(40),
                "▲ Can't parse 'x' as int".ljust(40),
                "f1 help".ljust(40),
                " " * 40,
            ],
        )
        io_mocker.key(yuio.widget.Key.BACKSPACE)
        io_mocker.text("1")
        io_mocker.key(yuio.widget.Key.ENTER)

        with io_mocker.mock():
            assert yuio.io.ask("N", parser=yuio.parse.Int()) == 1

    def test_the_error_line_opens_msg_error_inside_question(
        self, io_mocker: IOMocker, theme
    ):
        theme.add_rule("widget question", yuio.theme.MARKER("Q "))
        theme.add_rule("question > msg[tag=error]", yuio.theme.MARKER("E "))
        io_mocker.text("x")
        io_mocker.key(yuio.widget.Key.ENTER)
        io_mocker.expect_screen(
            [
                "Q N:".ljust(40),
                "> x".ljust(40),
                "E Can't parse 'x' as int".ljust(40),
                "f1 help".ljust(40),
                " " * 40,
            ],
        )
        io_mocker.key(yuio.widget.Key.BACKSPACE)
        io_mocker.text("1")
        io_mocker.key(yuio.widget.Key.ENTER)

        with io_mocker.mock():
            assert yuio.io.ask("N", parser=yuio.parse.Int()) == 1

    def test_building_the_prompt_does_not_map_every_value(self, io_mocker: IOMocker):
        mapped: list[str] = []

        def to_zone(region: str) -> str:
            mapped.append(region)
            return region + "a"

        io_mocker.key(yuio.widget.Key.ENTER)

        with io_mocker.mock():
            assert (
                yuio.io.ask(
                    "Where?",
                    parser=yuio.parse.Map(
                        yuio.parse.Literal("us-east", "eu-west"), to_zone
                    ),
                )
                == "us-easta"
            )

        assert mapped == ["us-east"]

    @pytest.mark.parametrize("width", [70], indirect=True)
    def test_a_set_over_a_free_form_union_gets_a_text_input(self, io_mocker: IOMocker):
        io_mocker.expect_screen(
            [
                "> Where?                                                              ",
                ">                                                                     ",
                "{us-east|eu-west|<str>}[ ...] • f1 help                               ",
                "                                                                      ",
                "                                                                      ",
            ],
        )
        io_mocker.text("anywhere")
        io_mocker.key(yuio.widget.Key.ENTER)

        with io_mocker.mock():
            assert yuio.io.ask(
                "Where?",
                parser=yuio.parse.Set(
                    yuio.parse.Union(
                        yuio.parse.Literal("us-east", "eu-west"), yuio.parse.Str()
                    )
                ),
            ) == {"anywhere"}


class TestAskWhereNobodyIsWatching:
    @pytest.fixture
    def term(self, ostream: io.StringIO, istream: _t.TextIO) -> yuio.term.Term:
        # No colour, so a question reads the stream by line.
        return make_term(ostream, istream, color_support=yuio.term.ColorSupport.NONE)

    @pytest.fixture
    def prompt_state(self) -> PromptState:
        return PromptState.INPUT_NOT_A_TERMINAL

    @pytest.fixture
    def answers(self, term_device: int) -> io.StringIO:
        # A seeded buffer as the terminal's input, so a question that reads it gets
        # the wrong answer, not the default.
        return _MockedOStream("Hii~\n", device=term_device)

    @pytest.fixture
    def istream(self, answers: io.StringIO) -> _t.TextIO:
        return answers

    def test_default(self):
        assert yuio.io.ask("Meow?", default="Meow!") == "Meow!"

    def test_the_unattended_default_answers_rather_than_the_enter_value(self):
        assert (
            yuio.io.ask("Meow?", default_interactive="Meow!", default="Boop!")
            == "Boop!"
        )

    def test_no_default(self):
        with pytest.raises(yuio.io.UserIoError, match=r"Can't ask a question"):
            yuio.io.ask("Meow?")

    def test_the_input_stream_is_not_read(self, answers: io.StringIO):
        assert yuio.io.ask("Meow?", default="Boop!") == "Boop!"

        assert answers.tell() == 0


class TestPlainPromptReads:
    @pytest.fixture
    def term(self, ostream: io.StringIO, istream: _t.TextIO) -> yuio.term.Term:
        return make_term(ostream, istream, color_support=yuio.term.ColorSupport.NONE)

    @pytest.fixture
    def answers(self, term_device: int) -> io.StringIO:
        # A seekable buffer as the terminal's input, so a test can seed several
        # lines and check how far the read got. On the terminal's device, so its
        # two sides read as one place.
        return _MockedOStream(device=term_device)

    @pytest.fixture
    def istream(self, answers: io.StringIO) -> _t.TextIO:
        return answers

    def test_a_question_reads_one_line(
        self, answers: io.StringIO, ostream: io.StringIO
    ):
        answers.write("Hii~\nnot read\n")
        answers.seek(0)

        assert yuio.io.ask("Hello?") == "Hii~"

        assert "Hello?" in ostream.getvalue()
        assert answers.readline() == "not read\n"

    def test_a_validation_failure_consumes_the_next_line(
        self, answers: io.StringIO, ostream: io.StringIO
    ):
        answers.write("meow\n42\n")
        answers.seek(0)

        assert yuio.io.ask("How many?", parser=yuio.parse.Int()) == 42

        assert "Can't parse" in ostream.getvalue()
        assert answers.read() == ""

    def test_end_of_input_without_a_default_raises(self):
        with pytest.raises(yuio.io.UserIoError, match=r"end of input"):
            yuio.io.ask("Hello?")

    def test_end_of_input_takes_the_unattended_default(self):
        assert (
            yuio.io.ask("Hello?", default_interactive="Meow!", default="Boop!")
            == "Boop!"
        )

    def test_end_of_input_does_not_fall_back_to_the_enter_value(self):
        with pytest.raises(yuio.io.UserIoError, match=r"end of input"):
            yuio.io.ask("Hello?", default_interactive="Meow!")

    def test_end_of_input_mid_retry_takes_the_unattended_default(
        self, answers: io.StringIO, ostream: io.StringIO
    ):
        answers.write("meow\n")
        answers.seek(0)

        assert yuio.io.ask("How many?", parser=yuio.parse.Int(), default=0) == 0

        assert "Can't parse" in ostream.getvalue()

    def test_a_blank_line_is_not_end_of_input(self, answers: io.StringIO):
        answers.write("\n")
        answers.seek(0)

        assert (
            yuio.io.ask("Hello?", default_interactive="Meow!", default="Boop!")
            == "Meow!"
        )

    def test_a_blank_line_without_a_default_asks_again(
        self, answers: io.StringIO, ostream: io.StringIO
    ):
        answers.write("\nHii~\n")
        answers.seek(0)

        assert yuio.io.ask("Hello?") == "Hii~"

        assert "Input is required." in ostream.getvalue()

    def test_wait_for_user_consumes_one_line(
        self, answers: io.StringIO, ostream: io.StringIO
    ):
        answers.write("\nnot read\n")
        answers.seek(0)

        yuio.io.wait_for_user()

        assert "Press" in ostream.getvalue()
        assert answers.readline() == "not read\n"

    def test_wait_for_user_returns_at_end_of_input(self, ostream: io.StringIO):
        yuio.io.wait_for_user()

        assert "Press" in ostream.getvalue()


class _RecordingIStream(_MockedOStream):
    # Samples something at the moment of the read.

    def __init__(
        self,
        initial: str,
        sample: _t.Callable[[], _t.Any],
        *,
        device: int | None = None,
    ):
        super().__init__(initial, device=device)
        self._sample = sample
        self.at_read: _t.Any = None

    def readline(self, *args: _t.Any, **kwargs: _t.Any) -> str:
        self.at_read = self._sample()
        return super().readline(*args, **kwargs)


class _SecretPromptOnAPlainPrompt:
    @pytest.fixture
    def term(self, ostream: io.StringIO, istream: _t.TextIO) -> yuio.term.Term:
        return make_term(ostream, istream, color_support=yuio.term.ColorSupport.NONE)

    @pytest.fixture
    def width(self) -> int:
        # Wide enough that a report doesn't wrap.
        return 200

    @pytest.fixture
    def answers(self, term_device: int) -> io.StringIO:
        # A seekable buffer as the terminal's input, so a test can seed lines. On
        # the terminal's device, so its two sides read as one place.
        return _MockedOStream(device=term_device)

    @pytest.fixture
    def istream(self, answers: io.StringIO) -> _t.TextIO:
        return answers


@pytest.mark.linux
@pytest.mark.darwin
class TestSecretPromptEchoWarning(_SecretPromptOnAPlainPrompt):
    # The no-echo fallback is Unix-only.

    @pytest.fixture
    def answers(self, ostream: io.StringIO, term_device: int) -> _RecordingIStream:
        # `termios` refuses a file descriptor, which sends the read down the fallback.
        return _RecordingIStream("typed\n", ostream.getvalue, device=term_device)

    def test_the_echo_warning_reaches_the_destination_before_the_read(
        self, answers: _RecordingIStream, ostream: io.StringIO
    ):
        answer = yuio.io.ask[yuio.parse.SecretString]("Password?")

        assert answer.data == "typed"
        assert "Warning: Password input may be echoed." in answers.at_read
        assert "Password?" in ostream.getvalue()


@pytest.mark.linux
@pytest.mark.darwin
class TestSecretPromptRetryReport(_SecretPromptOnAPlainPrompt):
    def test_a_bundled_secret_parser_masks_the_value_in_a_retry_report(
        self, answers: io.StringIO, ostream: io.StringIO
    ):
        answers.write("hunter2\n8080\n")
        answers.seek(0)

        answer = yuio.io.ask("Port?", parser=yuio.parse.Secret(yuio.parse.Int()))

        assert answer.data == 8080
        report = " ".join(ostream.getvalue().split())
        assert "Can't parse value as int" in report
        assert "hunter2" not in report

    def test_a_callers_own_secret_parser_reports_the_value_its_error_names(
        self, answers: io.StringIO, ostream: io.StringIO
    ):
        answers.write("hunter2\nlong enough\n")
        answers.seek(0)

        answer = yuio.io.ask("Password?", parser=_UnmaskedSecret())

        assert answer == "long enough"
        report = " ".join(ostream.getvalue().split())
        assert "'hunter2' is too short" in report


class _BrokenIStream(io.StringIO):
    def readline(self, *args: _t.Any, **kwargs: _t.Any) -> str:
        raise OSError("Input/output error")


class TestAskWhenTheReadFails:
    @pytest.fixture
    def term(self, ostream: io.StringIO, istream: _t.TextIO) -> yuio.term.Term:
        return make_term(ostream, istream, color_support=yuio.term.ColorSupport.NONE)

    @pytest.fixture
    def istream(self) -> _t.TextIO:
        return _BrokenIStream()

    def test_a_failed_read_raises_even_though_there_is_a_default(self):
        with pytest.raises(yuio.io.UserIoError, match=r"read user input"):
            yuio.io.ask("Hello?", default_interactive="Meow!", default="Boop!")

    def test_wait_for_user_returns_when_the_read_fails(self):
        yuio.io.wait_for_user()


class TestAskWithRedirectedDestination(_SeparateDestinations):
    # `prog 2>log`: output to a file, input still the terminal.

    @pytest.fixture
    def default_term(
        self, default_ostream: io.StringIO, default_istream: _t.TextIO
    ) -> yuio.term.Term:
        return make_term(default_ostream, default_istream, **_REDIRECTED_OUTPUT)

    @pytest.fixture
    def prompt_state(self) -> PromptState:
        return PromptState.OUTPUT_NOT_A_TERMINAL

    @pytest.fixture
    def width(self) -> int:
        # Wide enough that the report doesn't wrap.
        return 200

    def test_the_question_is_not_asked_and_the_file_says_which_one(
        self, default_ostream: io.StringIO, ostream: io.StringIO
    ):
        assert yuio.io.ask("Hello?", default="Hii~") == "Hii~"

        report = " ".join(default_ostream.getvalue().split())
        assert report == (
            "Not asking Hello? because the output stream is not a terminal, using Hii~"
        )
        assert ostream.getvalue() == ""


class TestForcedAskWithRedirectedDestination(_SeparateDestinations):
    # `prog 2>log --interactive` with no terminal to move to.

    @pytest.fixture
    def default_term(
        self, default_ostream: io.StringIO, default_istream: _t.TextIO
    ) -> yuio.term.Term:
        return make_term(default_ostream, default_istream, **_REDIRECTED_OUTPUT)

    @pytest.fixture
    def prompt_state(self) -> PromptState:
        return PromptState.FORCED

    @pytest.fixture
    def width(self) -> int:
        # Wide enough that the prompt doesn't wrap.
        return 200

    @pytest.fixture
    def default_istream(self, default_device: int) -> _t.TextIO:
        # A seeded buffer as the input side.
        return _MockedOStream("Hii~\n", device=default_device)

    def test_the_prompt_goes_into_the_file(
        self,
        default_ostream: io.StringIO,
        ostream: io.StringIO,
        stderr: io.StringIO,
        monkeypatch: pytest.MonkeyPatch,
    ):
        stdin = _no_single_terminal(monkeypatch, tty_istream=None)

        assert yuio.io.ask("Hello?") == "Hii~"

        assert "Hello?" in default_ostream.getvalue()
        assert stderr.getvalue() == ""
        assert stdin.tell() == 0
        assert ostream.getvalue() == ""


_BACKGROUNDED_PROMPTS = [
    pytest.param(lambda: yuio.io.ask("Hello?"), id="ask"),
    pytest.param(lambda: yuio.io.wait_for_user(), id="wait_for_user"),
]


class _BackgroundedPrompt(_SeparateDestinations):
    # `prog &`, with the default channel on its own terminal and `get_tty` handing
    # out another. The stop is recorded, not delivered; a real `SIGTSTP` would stop
    # the suite.

    @pytest.fixture
    def default_term(
        self, default_ostream: io.StringIO, default_istream: _t.TextIO
    ) -> yuio.term.Term:
        # Without colour the prompt is plain, so no widget claims the terminal.
        return make_term(
            default_ostream, default_istream, color_support=yuio.term.ColorSupport.NONE
        )

    @pytest.fixture
    def width(self) -> int:
        # Wide enough that the notice doesn't wrap.
        return 200

    @pytest.fixture
    def answers(self, default_device: int) -> io.StringIO:
        # A seeded buffer as the default channel's input, so a test can check how
        # far the read got.
        return _MockedOStream("Hii~\n", device=default_device)

    @pytest.fixture
    def default_istream(self, answers: io.StringIO) -> _t.TextIO:
        return answers

    @pytest.fixture
    def tty_ostream(self) -> io.StringIO:
        return _MockedOStream()

    @pytest.fixture
    def tty_istream(self) -> _t.TextIO:
        # A seeded buffer, distinct from the answers, so reading the wrong leg can't
        # pass by coincidence.
        return _MockedOStream("typed\n")

    @pytest.fixture
    def tty_color(self) -> yuio.term.ColorSupport:
        # Without colour the prompt is plain, so no widget claims the terminal.
        return yuio.term.ColorSupport.NONE

    @pytest.fixture(autouse=True)
    def pauses(
        self,
        tty_ostream: io.StringIO,
        tty_istream: _t.TextIO,
        default_ostream: io.StringIO,
        monkeypatch: pytest.MonkeyPatch,
    ) -> list[tuple[str, str]]:
        monkeypatch.setattr("yuio.term._TTY_OSTREAM", tty_ostream)
        monkeypatch.setattr("yuio.term._TTY_ISTREAM", tty_istream)
        monkeypatch.setattr("yuio.term._IN_CI", False)
        monkeypatch.setattr("yuio.term._may_stop_on", lambda *_, **__: True)

        # What each leg holds at the moment the program stops.
        sampled: list[tuple[str, str]] = []
        monkeypatch.setattr(
            "yuio.term._pause",
            lambda: sampled.append(
                (tty_ostream.getvalue(), default_ostream.getvalue())
            ),
        )
        return sampled


@pytest.mark.parametrize("prompt", _BACKGROUNDED_PROMPTS)
class TestBackgroundedPromptOnASeparateDestination(_BackgroundedPrompt):
    def test_the_resume_notice_goes_to_the_questions_destination(
        self,
        prompt: _t.Callable[[], object],
        pauses: list[tuple[str, str]],
        tty_ostream: io.StringIO,
        default_ostream: io.StringIO,
    ):
        prompt()

        assert len(pauses) == 1
        assert "to resume" in default_ostream.getvalue()
        assert "to resume" not in tty_ostream.getvalue()


class TestABackgroundedQuestionWithABadFormat(_BackgroundedPrompt):
    def test_the_format_error_raises_before_the_program_stops(
        self, pauses: list[tuple[str, str]], default_ostream: io.StringIO
    ):
        with pytest.raises(TypeError):
            yuio.io.ask("Count %d?", "x")
        assert pauses == []
        assert "to resume" not in default_ostream.getvalue()


@pytest.mark.parametrize("prompt", _BACKGROUNDED_PROMPTS)
class TestBackgroundedPromptWithOutputSuspended(_BackgroundedPrompt):
    # A caller's suspension covers the terminal the default channel points at.

    @pytest.fixture
    def tty_ostream(self, default_ostream: io.StringIO) -> io.StringIO:
        return default_ostream

    def test_the_notice_is_on_the_terminal_before_the_program_stops(
        self, prompt: _t.Callable[[], object], pauses: list[tuple[str, str]]
    ):
        with yuio.io.SuspendOutput():
            prompt()

        assert len(pauses) == 1
        on_the_terminal, _ = pauses[0]
        assert "to resume" in on_the_terminal


class _ForcedPromptWithNoTerminalToMoveTo(_BackgroundedPrompt):
    # `--interactive` with no whole terminal for `get_tty` to hand out.

    @pytest.fixture(autouse=True)
    def forced_with_no_terminal_to_move_to(
        self, pauses: list[tuple[str, str]], monkeypatch: pytest.MonkeyPatch
    ):
        _pin_prompt_state(monkeypatch, PromptState.FORCED)
        # No input side, so `yuio.term.get_tty` declines.
        monkeypatch.setattr("yuio.term._TTY_ISTREAM", None)


@pytest.mark.parametrize("prompt", _BACKGROUNDED_PROMPTS)
@pytest.mark.parametrize(
    ("istream_is_tty", "stops"),
    [(True, True), (False, False)],
    ids=["terminal", "file"],
)
class TestABackgroundedForcedPromptStopsOnlyForATerminal(
    _ForcedPromptWithNoTerminalToMoveTo
):
    @pytest.fixture
    def default_term(
        self,
        default_ostream: io.StringIO,
        default_istream: _t.TextIO,
        istream_is_tty: bool,
    ) -> yuio.term.InteractiveTerm:
        return yuio.term.InteractiveTerm(
            default_ostream,
            default_istream,
            ostream_is_tty=True,
            istream_is_tty=istream_is_tty,
            is_same_device=True,
            is_unicode=True,
        )

    def test_the_program_stops_only_where_the_answer_is_typed(
        self,
        prompt: _t.Callable[[], object],
        stops: bool,
        pauses: list[tuple[str, str]],
        answers: io.StringIO,
        default_ostream: io.StringIO,
        tty_ostream: io.StringIO,
    ):
        prompt()

        assert answers.tell() == len("Hii~\n")
        assert bool(pauses) is stops
        assert ("to resume" in default_ostream.getvalue()) is stops
        assert "to resume" not in tty_ostream.getvalue()


@pytest.mark.parametrize("prompt", _BACKGROUNDED_PROMPTS)
class TestABackgroundedForcedPromptWithNothingToAskOn(
    _ForcedPromptWithNoTerminalToMoveTo
):
    # `--interactive` with the default channel redirected too.

    @pytest.fixture
    def default_term(
        self, default_ostream: io.StringIO, default_istream: _t.TextIO
    ) -> yuio.term.Term:
        return make_term(default_ostream, default_istream, **_REDIRECTED_OUTPUT)

    def test_the_program_does_not_stop(
        self,
        prompt: _t.Callable[[], object],
        pauses: list[tuple[str, str]],
        answers: io.StringIO,
        default_ostream: io.StringIO,
        tty_ostream: io.StringIO,
    ):
        prompt()

        assert answers.tell() == len("Hii~\n")
        assert pauses == []
        assert "to resume" not in default_ostream.getvalue()
        assert "to resume" not in tty_ostream.getvalue()


# A job-control shell: own session, terminal on the standard streams, job in its own
# process group. Runs as its own process: the suite stubs foreground detection,
# and job control needs a controlling terminal.
_JOB_CONTROL_SHELL = """
    import contextlib
    import fcntl
    import os
    import signal
    import subprocess
    import sys
    import termios

    snippet, log_path, result_path, pgid_path, job, answers_path = sys.argv[1:7]
    modes = sys.argv[7].split(",")

    if "ctty" in modes:
        fcntl.ioctl(0, termios.TIOCSCTTY, 0)


    def start_the_job():
        if "setsid" in modes:
            # Session leader with no controlling terminal, so `tcgetpgrp` raises ENOTTY.
            os.setsid()
            return
        os.setpgid(0, 0)
        # A terminal nobody controls has no foreground group to join.
        if job == "foreground" and "ctty" in modes:
            # fd 0 is a file when the job is answered from one.
            fd = 0 if os.isatty(0) else 1
            # Claiming the terminal would otherwise stop us on SIGTTOU.
            signal.signal(signal.SIGTTOU, signal.SIG_IGN)
            os.tcsetpgrp(fd, os.getpgrp())
            signal.signal(signal.SIGTTOU, signal.SIG_DFL)


    with contextlib.ExitStack() as streams:
        if answers_path == "-":
            # fd 0 is the shell's own, so it stays out of the stack.
            answers = 0
        else:
            answers = streams.enter_context(open(answers_path, encoding="utf-8"))
        log = streams.enter_context(open(log_path, "w", encoding="utf-8"))
        proc = subprocess.Popen(
            [sys.executable, snippet],
            stdin=answers,
            stdout=1,
            stderr=log,
            preexec_fn=start_the_job,
        )
    # The job leads a process group of its own, so its pid names that group.
    with open(pgid_path, "w", encoding="utf-8") as pgid:
        pgid.write(str(proc.pid))
    _, status = os.waitpid(proc.pid, os.WUNTRACED)
    if os.WIFSTOPPED(status):
        os.kill(proc.pid, signal.SIGKILL)
        os.waitpid(proc.pid, 0)
        outcome = "stopped"
    elif os.WIFEXITED(status) and os.WEXITSTATUS(status) == 0:
        outcome = "exited"
    else:
        outcome = f"failed with {status}"
    with open(result_path, "w", encoding="utf-8") as result:
        result.write(outcome)
"""

# The harness runs the job as `prog 2>log`, so a prompt only happens under
# `--interactive`.
_ASK_SNIPPET = """
    import sys

    import yuio.io
    yuio.io.setup(interactive=True, wrap_stdio=False)

    print("answer:", yuio.io.ask("Hello?"), file=sys.stderr, flush=True)
"""

_WAIT_FOR_USER_SNIPPET = """
    import sys

    import yuio.io
    yuio.io.setup(interactive=True, wrap_stdio=False)

    yuio.io.wait_for_user()
"""


def _kill_the_session(shell: subprocess.Popen[str], pgid_path: pathlib.Path):
    # The job's group is stopped and outside the shell's; left alive it blocks the
    # drain thread.
    job_pgid = pgid_path.read_text(encoding="utf-8").strip()
    if job_pgid.isdigit():
        try:
            os.killpg(int(job_pgid), signal.SIGKILL)
        except ProcessLookupError:
            pass
    os.killpg(os.getpgid(shell.pid), signal.SIGKILL)


def _run_as_a_job(
    snippet: str,
    tmp_path: pathlib.Path,
    *,
    foreground: bool,
    answers: str | None = None,
    controlling_terminal: bool = True,
    session_leader: bool = False,
    split_devices: bool = False,
    env_extra: dict[str, str] | None = None,
    osc_queries: bool = False,
) -> tuple[str, str, str, str]:
    # Runs `snippet` as `prog 2>log`: stderr on a file, the terminal on the other two.
    # With `answers`, stdin is a file holding them (`prog < answers.txt 2>log`).
    # Returns outcome, log, output terminal, input terminal (empty unless
    # `split_devices`). `Hii~` is typed at the input terminal before the job starts.
    import pty

    if not foreground and (session_leader or not controlling_terminal):
        raise ValueError(
            "the shell cannot background a job that leads a session of its own or "
            "that has no controlling terminal; pass foreground=True"
        )

    (tmp_path / "shell.py").write_text(
        textwrap.dedent(_JOB_CONTROL_SHELL), encoding="utf-8"
    )
    (tmp_path / "snippet.py").write_text(textwrap.dedent(snippet), encoding="utf-8")

    # `-` tells the shell to leave the terminal on the job's input stream.
    answers_path = "-"
    if answers is not None:
        (tmp_path / "answers.txt").write_text(answers, encoding="utf-8")
        answers_path = str(tmp_path / "answers.txt")

    env = clean_child_env({"NO_COLOR": "1"})
    if not osc_queries:
        env["YUIO_DISABLE_OSC_QUERIES"] = "1"
    env.update(env_extra or {})

    modes = []
    if controlling_terminal:
        modes.append("ctty")
    if session_leader:
        modes.append("setsid")

    # The job's process group, so a timeout can reach it.
    (pgid_path := tmp_path / "pgid").write_text("", encoding="utf-8")

    # `split_devices` puts reads and writes on two terminals.
    in_master, in_slave = pty.openpty()
    out_master, out_slave = pty.openpty() if split_devices else (in_master, in_slave)

    output_shown: list[bytes] = []
    input_shown: list[bytes] = []

    def drain(master: int, into: list[bytes]):
        # Drain, or a full buffer wedges the job.
        while True:
            try:
                if not (chunk := os.read(master, 1024)):
                    return
                into.append(chunk)
            except OSError:
                return

    drains = [(out_master, output_shown)]
    if split_devices:
        drains.append((in_master, input_shown))
    readers = [
        threading.Thread(target=drain, args=args, daemon=True) for args in drains
    ]
    for reader in readers:
        reader.start()

    try:
        try:
            shell = subprocess.Popen(
                [
                    sys.executable,
                    str(tmp_path / "shell.py"),
                    str(tmp_path / "snippet.py"),
                    str(tmp_path / "log"),
                    str(tmp_path / "result"),
                    str(pgid_path),
                    "foreground" if foreground else "background",
                    answers_path,
                    ",".join(modes),
                ],
                stdin=in_slave,
                stdout=out_slave,
                stderr=subprocess.PIPE,
                cwd=tmp_path,
                env=env,
                start_new_session=True,
                text=True,
            )
        finally:
            os.close(in_slave)
            if split_devices:
                os.close(out_slave)

        deadline = time.monotonic() + 60
        os.write(in_master, b"Hii~\n")
        try:
            _, errors = shell.communicate(timeout=max(1.0, deadline - time.monotonic()))
        except subprocess.TimeoutExpired:
            _kill_the_session(shell, pgid_path)
            shell.communicate()
            log_path = tmp_path / "log"
            log = log_path.read_text(encoding="utf-8") if log_path.exists() else ""
            output = b"".join(output_shown).decode("utf-8", errors="replace")
            typed_input = b"".join(input_shown).decode("utf-8", errors="replace")
            raise TimeoutError(
                f"job timed out; output terminal showed {output!r}, input terminal "
                f"showed {typed_input!r}, log held {log!r}"
            ) from None
    finally:
        for reader in readers:
            reader.join(timeout=10)
        os.close(in_master)
        if split_devices:
            os.close(out_master)

    assert shell.returncode == 0, errors
    return (
        (tmp_path / "result").read_text(encoding="utf-8"),
        (tmp_path / "log").read_text(encoding="utf-8"),
        b"".join(output_shown).decode("utf-8", errors="replace"),
        b"".join(input_shown).decode("utf-8", errors="replace"),
    )


_REPORT_THE_PALETTE = """
import yuio.io
import yuio.theme

seen = []


class Recording(yuio.theme.Theme):
    def for_term(self, term, palette, /):
        seen.append(palette)
        return super().for_term(term, palette)


yuio.io.setup(theme=Recording())
with open("result", "w") as result:
    result.write("palette" if seen[0] is not None else "no palette")
"""


@pytest.mark.linux
@pytest.mark.darwin
class TestThePaletteOnARealTerminal:
    def test_a_program_on_a_terminal_gets_the_terminals_palette(
        self, tmp_path: pathlib.Path
    ):
        result, shown = run_on_a_terminal(_REPORT_THE_PALETTE, tmp_path)

        assert b"\x1b]11;?" in shown
        assert result == "palette"

    def test_a_program_with_redirected_input_does_not_ask(self, tmp_path: pathlib.Path):
        (tmp_path / "answers").write_text("", encoding="utf-8")

        result, shown = run_on_a_terminal(
            _REPORT_THE_PALETTE, tmp_path, stdin="answers"
        )

        assert b"\x1b]" not in shown
        assert result == "no palette"


@pytest.mark.linux
@pytest.mark.darwin
@pytest.mark.parametrize(
    "snippet",
    [_ASK_SNIPPET, _WAIT_FOR_USER_SNIPPET],
    ids=["ask", "wait_for_user"],
)
class TestPromptsUnderJobControl:
    def test_a_prompt_in_the_foreground_does_not_stop_the_program(
        self, snippet: str, tmp_path: pathlib.Path
    ):
        outcome, log, *_ = _run_as_a_job(snippet, tmp_path, foreground=True)

        assert outcome == "exited", log

    def test_a_prompt_in_the_background_stops_the_program(
        self, snippet: str, tmp_path: pathlib.Path
    ):
        outcome, log, terminal, *_ = _run_as_a_job(snippet, tmp_path, foreground=False)

        # The notice separates a deliberate stop from `SIGTTIN` on a read; both end
        # "stopped".
        assert "to resume" in terminal, log
        assert "to resume" not in log
        assert outcome == "stopped", log


@pytest.mark.linux
@pytest.mark.darwin
class TestAForcedQuestionReadsTheTerminal:
    def test_the_prompt_goes_to_the_terminal_not_the_log(self, tmp_path: pathlib.Path):
        outcome, log, terminal, *_ = _run_as_a_job(
            _ASK_SNIPPET, tmp_path, foreground=True, answers="from-the-file\n"
        )

        assert outcome == "exited", log
        assert "answer: Hii~" in log
        assert "Hello?" in terminal
        assert "Hello?" not in log


@pytest.mark.linux
@pytest.mark.darwin
class TestStoppingRequiresRecoverability:
    def test_a_session_leader_is_not_stopped_and_is_told_nothing(
        self, tmp_path: pathlib.Path
    ):
        snippet = """
            import sys

            import yuio.io
            yuio.io.setup(interactive=True, wrap_stdio=False)

            yuio.io.ask("Region", default="us-east")
            print("completed", file=sys.stderr, flush=True)
        """

        ended, log, tty, _ = _run_as_a_job(
            snippet,
            tmp_path,
            foreground=True,
            session_leader=True,
        )

        # An orphaned group discards the stop signal, so the notice is what catches a
        # wrong answer.
        assert ended == "exited"
        assert "to resume" not in tty
        assert "completed" in log


# The walk past the immediate parent reads `/proc`, so Linux-only.
@pytest.mark.linux
class TestStoppingLooksPastTheImmediateParent:
    def test_a_child_of_a_backgrounded_job_is_told_how_to_resume(
        self, tmp_path: pathlib.Path
    ):
        # `state` reports the child's view, so a run that never reaches the walk fails
        # on that line.
        snippet = """
            import os
            import signal
            import subprocess
            import sys

            import yuio.io

            if sys.argv[1:] == ["child"]:
                print(
                    f"state foreground={os.tcgetpgrp(1) == os.getpgrp()} "
                    f"parent_in_group={os.getpgid(os.getppid()) == os.getpgrp()}",
                    file=sys.stderr,
                    flush=True,
                )
                yuio.io.setup(interactive=True, wrap_stdio=False)
                yuio.io.ask("Hello?")
                print("the child completed", file=sys.stderr, flush=True)
                sys.exit(0)

            # The signals hit the whole group, and ignore survives `exec`, so the child
            # resets them.
            signal.signal(signal.SIGTTIN, signal.SIG_IGN)
            signal.signal(signal.SIGTTOU, signal.SIG_IGN)

            def take_the_signals_back():
                signal.signal(signal.SIGTTIN, signal.SIG_DFL)
                signal.signal(signal.SIGTTOU, signal.SIG_DFL)

            child = subprocess.Popen(
                [sys.executable, sys.argv[0], "child"],
                preexec_fn=take_the_signals_back,
            )

            def give_up(*_):
                child.kill()
                print("the child never settled", file=sys.stderr, flush=True)
                os._exit(1)

            signal.signal(signal.SIGALRM, give_up)
            signal.alarm(30)
            _, status = os.waitpid(child.pid, os.WUNTRACED)
            if os.WIFSTOPPED(status):
                child.kill()
                child.wait()
                print("the child stopped", file=sys.stderr, flush=True)
            else:
                print(f"the child ended with {status}", file=sys.stderr, flush=True)
        """

        ended, log, tty, _ = _run_as_a_job(snippet, tmp_path, foreground=False)

        assert "state foreground=False parent_in_group=True" in log
        assert "the child stopped" in log
        # `SIGTTIN` stops the child either way, so the notice is what catches a wrong
        # answer.
        assert "to resume" in tty, log
        assert "to resume" not in log
        assert ended == "exited"


@pytest.mark.linux
@pytest.mark.darwin
class TestJobControlHarnessIsolation:
    def test_the_child_does_not_inherit_a_continuous_integration_marker(
        self, tmp_path: pathlib.Path, monkeypatch: pytest.MonkeyPatch
    ):
        monkeypatch.setenv("CI", "true")
        monkeypatch.setenv("GITHUB_ACTIONS", "true")

        snippet = """
            import sys

            import yuio.term

            print("ci:", yuio.term.detect_ci(), file=sys.stderr, flush=True)
        """

        _, log, *_ = _run_as_a_job(snippet, tmp_path, foreground=True)

        assert "ci: False" in log


@pytest.mark.linux
@pytest.mark.darwin
class TestJobControlHarnessReach:
    def test_a_job_without_a_controlling_terminal_still_has_terminal_streams(
        self, tmp_path: pathlib.Path
    ):
        snippet = """
            import os
            import sys

            try:
                os.close(os.open("/dev/tty", os.O_RDWR))
                print("tty: open", file=sys.stderr, flush=True)
            except OSError as e:
                print("tty:", e.errno, file=sys.stderr, flush=True)
            print("isatty:", sys.stdout.isatty(), file=sys.stderr, flush=True)
        """

        _, log, _, _ = _run_as_a_job(
            snippet, tmp_path, foreground=True, controlling_terminal=False
        )

        assert f"tty: {errno.ENXIO}" in log
        assert "isatty: True" in log

    def test_split_devices_gives_the_job_two_different_terminals(
        self, tmp_path: pathlib.Path
    ):
        snippet = """
            import os
            import sys

            print("on-stdout", flush=True)
            print("on-stderr", file=sys.stderr, flush=True)
            print("ttys:", os.isatty(0), os.isatty(1), file=sys.stderr, flush=True)
            print("in:", os.fstat(0).st_rdev, file=sys.stderr, flush=True)
            print("out:", os.fstat(1).st_rdev, file=sys.stderr, flush=True)
        """

        _, log, output_terminal, _ = _run_as_a_job(
            snippet, tmp_path, foreground=True, split_devices=True
        )

        assert "ttys: True True" in log
        in_rdev = int(log.split("in:")[1].split()[0])
        out_rdev = int(log.split("out:")[1].split()[0])
        assert in_rdev != out_rdev
        assert "on-stdout" in output_terminal
        assert "on-stderr" in log


@pytest.mark.linux
@pytest.mark.darwin
@pytest.mark.parametrize("route", ["editor", "shell"])
class TestAChildAcrossTwoTerminals:
    def test_the_child_takes_the_streams_a_question_would_have(
        self, route: str, tmp_path: pathlib.Path
    ):
        # `get_tty` refuses a split terminal, so the child gets the standard streams.
        # It exits at once; one that waited for input would wait forever.
        snippet = """
            import os
            import sys

            import yuio.io
            yuio.io.setup(interactive=True, wrap_stdio=False)

            routes = {
                "editor": lambda: yuio.io.edit("alice@prod-db", editor="true"),
                "shell": lambda: yuio.io.shell(shell="true"),
            }

            try:
                routes[os.environ["ROUTE"]]()
                print("outcome: returned", file=sys.stderr, flush=True)
            except yuio.io.UserIoError as e:
                print("outcome: refused:", e, file=sys.stderr, flush=True)
        """

        _, log, _, _ = _run_as_a_job(
            snippet,
            tmp_path,
            foreground=True,
            controlling_terminal=False,
            split_devices=True,
            env_extra={"ROUTE": route},
        )

        assert "outcome: returned" in log


@pytest.mark.linux
@pytest.mark.darwin
class TestChildProcessUnderDetectedCi:
    def test_the_editor_is_not_launched(self, tmp_path: pathlib.Path):
        snippet = """
            import sys
            import yuio.io, yuio.term

            print("tty:", yuio.term.get_tty() is not None, file=sys.stderr, flush=True)
            try:
                yuio.io.edit("foobar", editor="cat")
                print("edited", file=sys.stderr, flush=True)
            except yuio.io.UserIoError as e:
                print("refused:", e, file=sys.stderr, flush=True)
        """

        _, log, *_ = _run_as_a_job(
            snippet, tmp_path, foreground=True, env_extra={"CI": "true"}
        )

        assert "tty: True" in log
        assert "refused: Can't run editor in non-interactive environment" in log


class TestInterrogationIsBoundToTheTerminal:
    @pytest.mark.linux
    @pytest.mark.darwin
    def test_a_channel_over_a_plain_file_writes_nothing_to_the_terminal(
        self, tmp_path: pathlib.Path
    ):
        # The harness exports `NO_COLOR` and redirects stderr; the snippet redirects
        # stdout too and re-enables colour.
        snippet = """
            import os
            import sys

            os.environ.pop("NO_COLOR", None)
            os.environ["TERM"] = "xterm-256color"
            sys.stdout = open("out.log", "w")

            import yuio.io

            with open("app.log", "w") as handle:
                channel = yuio.io.MessageChannel.from_stream(handle)
                channel.info("only ever printed to a file")
            with open("app.log") as handle:
                print("logged:", handle.read().strip(), file=sys.stderr, flush=True)
        """

        _, log, tty, _ = _run_as_a_job(
            snippet, tmp_path, foreground=True, osc_queries=True
        )

        assert "logged: only ever printed to a file" in log
        assert "\x1b" not in tty

    def test_the_interrogation_does_not_report_what_it_read(
        self, caplog: pytest.LogCaptureFixture, monkeypatch: pytest.MonkeyPatch
    ):
        monkeypatch.setattr(yuio.term, "_read_keycode", lambda *a, **k: "hunter2")
        monkeypatch.setattr(
            yuio.term, "_enter_raw_mode", lambda *a, **k: contextlib.nullcontext()
        )
        monkeypatch.setattr(yuio.term, "_flush_input_buffer", lambda *a, **k: None)

        with caplog.at_level(logging.DEBUG, logger="yuio.internal"):
            assert yuio.term._query_term(io.StringIO(), io.StringIO(), "") is None

        assert not any("hunter2" in record.getMessage() for record in caplog.records)


class TestWaitForUser:
    def test_simple(self, io_mocker: IOMocker):
        io_mocker.expect_screen(
            [
                "> Press enter to    ",
                "  continue          ",
            ]
        )
        io_mocker.key(yuio.widget.Key.ENTER)

        with io_mocker.mock():
            yuio.io.wait_for_user()

    def test_msg(self, io_mocker: IOMocker):
        io_mocker.expect_screen(
            [
                "> Slam that Enter   ",
                "  button!           ",
            ]
        )
        io_mocker.key(yuio.widget.Key.ENTER)

        with io_mocker.mock():
            yuio.io.wait_for_user("Slam that Enter button!")

    def test_msg_format(self, io_mocker: IOMocker):
        io_mocker.expect_screen(
            [
                "> Slam that Enter   ",
                "  button!           ",
            ]
        )
        io_mocker.key(yuio.widget.Key.ENTER)

        with io_mocker.mock():
            yuio.io.wait_for_user("Slam that %s button!", "Enter")


class TestWaitForUserNoColor:
    @pytest.fixture
    def term(self, ostream: io.StringIO, istream: _t.TextIO) -> yuio.term.Term:
        return make_term(ostream, istream, color_support=yuio.term.ColorSupport.NONE)

    def test_simple(self, io_mocker: IOMocker):
        io_mocker.expect_screen(
            [
                "> Press enter to    ",
                "  continue          ",
            ]
        )
        io_mocker.expect_istream_readline("\n")

        with io_mocker.mock():
            yuio.io.wait_for_user()

    def test_end_of_input(self, io_mocker: IOMocker):
        io_mocker.expect_screen(
            [
                "> Press enter to    ",
                "  continue          ",
            ]
        )
        io_mocker.expect_istream_readline("")

        with io_mocker.mock():
            yuio.io.wait_for_user()

    def test_add_space(self, io_mocker: IOMocker):
        io_mocker.expect_screen(
            [
                "> Press enter to    ",
                "  continue          ",
            ]
        )
        io_mocker.expect_istream_readline(".\n")
        io_mocker.expect_screen(
            [
                "> Press enter to    ",
                "  continue .        ",
            ]
        )

        with io_mocker.mock():
            yuio.io.wait_for_user()

    def test_strip_end(self, io_mocker: IOMocker):
        io_mocker.expect_screen(
            [
                "> Ends with spaces  ",
            ]
        )
        io_mocker.expect_istream_readline(".\n")
        io_mocker.expect_screen(
            [
                "> Ends with spaces .",
            ]
        )

        with io_mocker.mock():
            yuio.io.wait_for_user("Ends with spaces   ")

    def test_msg(self, io_mocker: IOMocker):
        io_mocker.expect_screen(
            [
                "> Slam that Enter   ",
                "  button!           ",
            ]
        )
        io_mocker.expect_istream_readline("\n")

        with io_mocker.mock():
            yuio.io.wait_for_user("Slam that Enter button!")

    def test_msg_format(self, io_mocker: IOMocker):
        io_mocker.expect_screen(
            [
                "> Slam that Enter   ",
                "  button!           ",
            ]
        )
        io_mocker.expect_istream_readline("\n")

        with io_mocker.mock():
            yuio.io.wait_for_user("Slam that %s button!", "Enter")


class TestWaitForUserWhereNobodyIsWatching:
    @pytest.fixture
    def prompt_state(self) -> PromptState:
        return PromptState.INPUT_NOT_A_TERMINAL

    def test_wait(self, io_mocker: IOMocker, ostream: io.StringIO):
        io_mocker.expect_screen([])
        with io_mocker.mock():
            yuio.io.wait_for_user()

        assert ostream.getvalue() == ""


class TestDetectEditor:
    @pytest.fixture(autouse=True)
    def setup_env(self, monkeypatch):
        monkeypatch.delenv("EDITOR", raising=False)
        monkeypatch.delenv("VISUAL", raising=False)

    @pytest.mark.linux
    @pytest.mark.darwin
    def test_env_editor(self, monkeypatch: pytest.MonkeyPatch):
        monkeypatch.setenv("EDITOR", "foobar")
        assert yuio.io.detect_editor() == "foobar"

    @pytest.mark.linux
    @pytest.mark.darwin
    def test_env_visual(self, monkeypatch: pytest.MonkeyPatch):
        monkeypatch.setenv("EDITOR", "foobar")
        monkeypatch.setenv("VISUAL", "visual")
        assert yuio.io.detect_editor() == "visual"

    @pytest.mark.windows
    def test_env_windows(self, monkeypatch: pytest.MonkeyPatch):
        monkeypatch.setenv("EDITOR", "foobar")
        monkeypatch.setenv("VISUAL", "visual")
        monkeypatch.setattr(
            "shutil.which", lambda exc: exc if exc == "notepad" else None
        )
        assert yuio.io.detect_editor() == "notepad"

    @pytest.mark.parametrize(
        "editor",
        [
            "vi",
            "nano",
            "notepad",
        ],
    )
    def test_which(self, editor: str, monkeypatch: pytest.MonkeyPatch):
        monkeypatch.setattr("shutil.which", lambda exc: exc if exc == editor else None)
        assert yuio.io.detect_editor() == editor

    def test_fail(self, monkeypatch: pytest.MonkeyPatch):
        monkeypatch.setattr("shutil.which", lambda exc: None)
        assert yuio.io.detect_editor() is None

    def test_fallbacks(self, monkeypatch: pytest.MonkeyPatch):
        seen = []
        monkeypatch.setattr("shutil.which", lambda exc: (seen.append(exc), None)[1])
        assert yuio.io.detect_editor(fallbacks=["fallback 1", "fallback 2"]) is None
        assert seen == ["fallback 1", "fallback 2"]


class _TtyFile(io.TextIOWrapper):
    def isatty(self) -> bool:
        return True


class _EditTest:
    # `edit` hands the streams' descriptors to the editor, so they must be real files.

    @pytest.fixture
    def ostream(self, tmp_path):
        with (
            open(tmp_path / "ostream", "wb") as raw,
            _TtyFile(raw, encoding="utf-8") as stream,
        ):
            yield stream

    @pytest.fixture
    def istream(self, ostream: _t.TextIO):
        # A second handle on the same file, so a launch that mixes the sides shows.
        with (
            open(ostream.name, "rb") as raw,
            _TtyFile(raw, encoding="utf-8") as stream,
        ):
            yield stream


@pytest.mark.linux
@pytest.mark.darwin
class TestEditUnix(_EditTest):
    _EDITOR = "echo ' edited' >>"

    def test_simple(self, monkeypatch: pytest.MonkeyPatch):
        monkeypatch.setattr("yuio.io.detect_editor", lambda _: self._EDITOR)
        assert yuio.io.edit("foobar") == "foobar edited\n"

    def test_editor(self, monkeypatch: pytest.MonkeyPatch):
        monkeypatch.setattr("yuio.io.detect_editor", lambda _: None)
        assert yuio.io.edit("foobar", editor=self._EDITOR) == "foobar edited\n"

    def test_editor_error(self, monkeypatch: pytest.MonkeyPatch):
        monkeypatch.setattr("yuio.io.detect_editor", lambda _: "exit 1; cat")
        with pytest.raises(yuio.io.UserIoError, match=r"returned exit code 1"):
            assert yuio.io.edit("foobar")

    def test_editor_signal(self, monkeypatch: pytest.MonkeyPatch):
        monkeypatch.setattr("yuio.io.detect_editor", lambda _: "kill -9 $$; cat")
        with pytest.raises(yuio.io.UserIoError, match=r"died with SIGKILL"):
            assert yuio.io.edit("foobar")

    def test_no_editor(self, monkeypatch: pytest.MonkeyPatch):
        monkeypatch.setattr("yuio.io.detect_editor", lambda _: None)
        with pytest.raises(yuio.io.UserIoError, match=r"Can't find a usable editor"):
            assert yuio.io.edit("foobar")

    def test_comments(self, monkeypatch: pytest.MonkeyPatch):
        monkeypatch.setattr("yuio.io.detect_editor", lambda _: self._EDITOR)
        assert (
            yuio.io.edit("# foo\n  # bar\nbaz #", comment_marker="#")
            == "baz # edited\n"
        )
        assert yuio.io.edit("foo\n#", comment_marker="#") == "foo\n"

    def test_comments_long_marker(self, monkeypatch: pytest.MonkeyPatch):
        monkeypatch.setattr("yuio.io.detect_editor", lambda _: self._EDITOR)
        assert (
            yuio.io.edit("// foo\n  # bar\nbaz //", comment_marker="//")
            == "  # bar\nbaz // edited\n"
        )
        assert yuio.io.edit("foo\n//", comment_marker="//") == "foo\n"

    def test_comments_long_marker_special_symbols(
        self, monkeypatch: pytest.MonkeyPatch
    ):
        monkeypatch.setattr("yuio.io.detect_editor", lambda _: self._EDITOR)
        assert yuio.io.edit("a\nb\n[ab]", comment_marker="[ab]") == "a\nb\n"

    def test_file_removed(self, monkeypatch: pytest.MonkeyPatch):
        monkeypatch.setattr("yuio.io.detect_editor", lambda _: "rm")
        with pytest.raises(yuio.io.UserIoError, match=r"can't read back edited file"):
            yuio.io.edit("foo")


@pytest.mark.linux
class TestEditLinux(_EditTest):
    def test_editor_unknown_signal(self, monkeypatch: pytest.MonkeyPatch):
        monkeypatch.setattr("yuio.io.detect_editor", lambda _: "kill -60 $$; cat")
        with pytest.raises(yuio.io.UserIoError, match=r"died with unknown signal -60"):
            assert yuio.io.edit("foobar")


@pytest.mark.windows
class TestEditWindows(_EditTest):
    SCRIPT = textwrap.dedent(
        """
        @echo off
        echo Edited content> %1
        """
    )

    def test_edit(self, tmp_path, monkeypatch):
        script = tmp_path / "edit.bat"
        script.write_text(self.SCRIPT)

        monkeypatch.setattr("yuio.io.detect_editor", lambda _: str(script))
        assert yuio.io.edit("foo").strip() == "Edited content"

    def test_no_editor(self, monkeypatch: pytest.MonkeyPatch):
        monkeypatch.setattr("yuio.io.detect_editor", lambda _: None)
        with pytest.raises(yuio.io.UserIoError, match=r"Can't find a usable editor"):
            assert yuio.io.edit("foobar")

    def test_editor_not_found(self):
        with pytest.raises(yuio.io.UserIoError, match=r"no such file or directory"):
            yuio.io.edit("foo", editor="/foo/bar")


# The two child launchers, with the detector each one consults for its command.
_CHILD_LAUNCHES = [
    pytest.param("yuio.io.detect_editor", lambda: yuio.io.edit("foobar"), id="edit"),
    pytest.param("yuio.io.detect_shell", lambda: yuio.io.shell(), id="shell"),
]


@pytest.fixture
def launches(monkeypatch: pytest.MonkeyPatch) -> list[dict[str, object]]:
    # Records the keyword arguments of every `subprocess.run` call in place of
    # running anything.
    recorded: list[dict[str, object]] = []

    def run(args, **kwargs):
        recorded.append(kwargs)
        return subprocess.CompletedProcess(args, 0)

    monkeypatch.setattr("subprocess.run", run)
    return recorded


def _assert_child_got(
    launches: list[dict[str, object]], *, stdin: int, stdout: int, stderr: int
):
    assert len(launches) == 1
    launch = launches[0]
    assert (launch.get("stdin"), launch.get("stdout"), launch.get("stderr")) == (
        stdin,
        stdout,
        stderr,
    )


class _StreamsWithoutDescriptors:
    # A single stream standing in for `/dev/tty`, with no descriptor for a child.

    @pytest.fixture
    def ostream(self) -> io.StringIO:
        return _MockedOStream()

    @pytest.fixture
    def istream(self, ostream: io.StringIO) -> _t.TextIO:
        return ostream


class TestDetectShell:
    @pytest.fixture(autouse=True)
    def setup_env(self, monkeypatch):
        monkeypatch.delenv("SHELL", raising=False)

    @pytest.mark.linux
    @pytest.mark.darwin
    def test_env(self, monkeypatch: pytest.MonkeyPatch):
        monkeypatch.setenv("SHELL", "foobar")
        assert yuio.io.detect_shell() == "foobar"

    @pytest.mark.windows
    def test_env_windows(self, monkeypatch: pytest.MonkeyPatch):
        monkeypatch.setenv("SHELL", "foobar")
        monkeypatch.setattr("shutil.which", lambda exc: exc if exc == "pwsh" else None)
        assert yuio.io.detect_shell() == "pwsh"

    @pytest.mark.parametrize(
        "shell",
        [
            "bash",
            "sh",
            "/bin/sh",
        ],
    )
    @pytest.mark.linux
    @pytest.mark.darwin
    def test_which_unix(self, shell: str, monkeypatch: pytest.MonkeyPatch):
        monkeypatch.setattr("shutil.which", lambda exc: exc if exc == shell else None)
        assert yuio.io.detect_shell() == shell

    @pytest.mark.parametrize(
        "shell",
        [
            "pwsh",
            "powershell",
        ],
    )
    @pytest.mark.windows
    def test_which_windows(self, shell: str, monkeypatch: pytest.MonkeyPatch):
        monkeypatch.setattr("shutil.which", lambda exc: exc if exc == shell else None)
        assert yuio.io.detect_shell() == shell

    def test_fail(self, monkeypatch: pytest.MonkeyPatch):
        monkeypatch.setattr("shutil.which", lambda exc: None)
        assert yuio.io.detect_shell() is None

    def test_fallbacks(self, monkeypatch: pytest.MonkeyPatch):
        seen = []
        monkeypatch.setattr("shutil.which", lambda exc: (seen.append(exc), None)[1])
        assert yuio.io.detect_shell(fallbacks=["fallback 1", "fallback 2"]) is None
        assert seen == ["fallback 1", "fallback 2"]


class _MockedOStreamWithNoDescriptor(_MockedOStream):
    def fileno(self) -> int:
        return None  # type: ignore[return-value]


@pytest.mark.parametrize(("detector", "launch_child"), _CHILD_LAUNCHES)
class TestChildWithNonDescriptorFileno(_StreamsWithoutDescriptors):
    # `fileno` returning `None` instead of raising, as an unoverridden
    # `_t.TextIO.fileno` does.

    @pytest.fixture
    def ostream(self) -> io.StringIO:
        return _MockedOStreamWithNoDescriptor()

    def test_the_launch_is_refused(
        self,
        detector: str,
        launch_child: _t.Callable[[], object],
        monkeypatch: pytest.MonkeyPatch,
    ):
        monkeypatch.setattr(detector, lambda *_, **__: "cat")
        with pytest.raises(
            yuio.io.UserIoError, match=r"terminal streams don't have file descriptors"
        ):
            launch_child()


@pytest.mark.parametrize(("detector", "launch_child"), _CHILD_LAUNCHES)
class TestChildProcessWhereNobodyIsWatching:
    @pytest.fixture
    def prompt_state(self) -> PromptState:
        return PromptState.INPUT_NOT_A_TERMINAL

    def test_the_child_is_not_launched(
        self,
        detector: str,
        launch_child: _t.Callable[[], object],
        monkeypatch: pytest.MonkeyPatch,
    ):
        monkeypatch.setattr(detector, lambda *_, **__: "cat")

        with pytest.raises(
            yuio.io.UserIoError, match=r"Can't run (editor|shell) in non-interactive"
        ):
            launch_child()


@pytest.mark.linux
@pytest.mark.darwin
class TestChildProcessWithoutATerminalOnOutput(_EditTest):
    # `prog 2>log` with `/dev/tty` unavailable: a terminal on input, a file on output.

    @pytest.fixture
    def ostream(self, tmp_path):
        with open(tmp_path / "ostream", "w", encoding="utf-8") as stream:
            yield stream

    @pytest.fixture
    def istream(self, tmp_path):
        (path := tmp_path / "istream").touch()
        with (
            open(path, "rb") as raw,
            _TtyFile(raw, encoding="utf-8") as stream,
        ):
            yield stream

    @pytest.mark.parametrize(("detector", "launch_child"), _CHILD_LAUNCHES)
    def test_the_child_is_given_what_a_prompt_would_have_used(
        self,
        detector: str,
        launch_child: _t.Callable[[], object],
        launches: list[dict[str, object]],
        istream: _t.TextIO,
        ostream: _t.TextIO,
        monkeypatch: pytest.MonkeyPatch,
    ):
        monkeypatch.setattr(detector, lambda *_, **__: "cat")

        launch_child()

        _assert_child_got(
            launches,
            stdin=istream.fileno(),
            stdout=ostream.fileno(),
            stderr=ostream.fileno(),
        )


@pytest.mark.parametrize(("detector", "launch_child"), _CHILD_LAUNCHES)
class TestChildProcessStreams(_EditTest):
    # The child writes to descriptors, so what it gets is only visible in the
    # launch arguments.

    def test_the_child_gets_the_terminal_on_all_three_streams(
        self,
        detector: str,
        launch_child: _t.Callable[[], object],
        launches: list[dict[str, object]],
        istream: _t.TextIO,
        ostream: _t.TextIO,
        monkeypatch: pytest.MonkeyPatch,
    ):
        monkeypatch.setattr(detector, lambda *_, **__: "cat")

        launch_child()

        _assert_child_got(
            launches,
            stdin=istream.fileno(),
            stdout=ostream.fileno(),
            stderr=ostream.fileno(),
        )

    def test_output_is_held_while_the_child_holds_the_terminal(
        self,
        detector: str,
        launch_child: _t.Callable[[], object],
        ostream: _t.TextIO,
        tmp_path: pathlib.Path,
        monkeypatch: pytest.MonkeyPatch,
    ):
        monkeypatch.setattr(detector, lambda *_, **__: "cat")

        def terminal() -> str:
            ostream.flush()
            return (tmp_path / "ostream").read_text(encoding="utf-8")

        during: list[str] = []

        def run(args, **_):
            yuio.io.info("meow")
            during.append(terminal())
            return subprocess.CompletedProcess(args, 0)

        monkeypatch.setattr("subprocess.run", run)

        launch_child()

        assert during == [""]
        assert "meow" in terminal()


@pytest.mark.parametrize(("detector", "launch_child"), _CHILD_LAUNCHES)
class TestChildProcessOnASeparateDestination(_SeparateDestinations):
    # The default channel is on its own terminal, and `get_tty` hands out another.

    def test_the_child_gets_the_questions_destination(
        self,
        detector: str,
        launch_child: _t.Callable[[], object],
        launches: list[dict[str, object]],
        default_device: int,
        term_device: int,
        monkeypatch: pytest.MonkeyPatch,
    ):
        monkeypatch.setattr(detector, lambda *_, **__: "cat")

        launch_child()

        assert term_device != default_device
        _assert_child_got(
            launches, stdin=default_device, stdout=default_device, stderr=default_device
        )


class _BackgroundedEdit(_EditTest):
    # `prog &`. The stop is recorded, not delivered; a real `SIGTSTP` would stop
    # the suite.

    @pytest.fixture
    def width(self) -> int:
        # Wide enough that the notice doesn't wrap.
        return 200

    @pytest.fixture(autouse=True)
    def pauses(
        self,
        ostream: _t.TextIO,
        tmp_path: pathlib.Path,
        monkeypatch: pytest.MonkeyPatch,
    ) -> list[str]:
        monkeypatch.setattr("yuio.term._may_stop_on", lambda *_, **__: True)
        monkeypatch.setattr(
            "subprocess.run", lambda args, **_: subprocess.CompletedProcess(args, 0)
        )

        # What the terminal holds at the moment the program stops.
        sampled: list[str] = []

        def pause():
            ostream.flush()
            sampled.append((tmp_path / "ostream").read_text(encoding="utf-8"))

        monkeypatch.setattr("yuio.term._pause", pause)
        return sampled


@pytest.mark.parametrize(("detector", "launch_child"), _CHILD_LAUNCHES)
class TestABackgroundedChildProcess(_BackgroundedEdit):
    def test_the_notice_is_on_the_terminal_before_the_program_stops(
        self,
        detector: str,
        launch_child: _t.Callable[[], object],
        pauses: list[str],
        monkeypatch: pytest.MonkeyPatch,
    ):
        monkeypatch.setattr(detector, lambda *_, **__: "cat")

        with yuio.io.SuspendOutput():
            launch_child()

        assert len(pauses) == 1
        assert "to resume" in pauses[0]


@pytest.mark.parametrize(("detector", "launch_child"), _CHILD_LAUNCHES)
class TestABackgroundedChildProcessOnARedirectedDestination(
    _SeparateDestinations, _BackgroundedEdit
):
    # `prog 2>log &`: the child's streams reach no terminal, so nothing stops.
    # `pauses` samples `ostream`, the terminal; the assertions read
    # `default_ostream`, the redirected default channel.

    @pytest.fixture
    def default_term(
        self, default_ostream: io.StringIO, default_istream: _t.TextIO
    ) -> yuio.term.Term:
        # Only the output side is redirected, as under `2>log`.
        return make_term(
            default_ostream,
            default_istream,
            color_support=yuio.term.ColorSupport.NONE,
            ostream_is_tty=False,
        )

    def test_the_program_does_not_stop(
        self,
        detector: str,
        launch_child: _t.Callable[[], object],
        pauses: list[str],
        default_ostream: io.StringIO,
        monkeypatch: pytest.MonkeyPatch,
    ):
        monkeypatch.setattr(detector, lambda *_, **__: "cat")

        launch_child()

        assert pauses == []
        assert "to resume" not in default_ostream.getvalue()


class TestChildWithoutFileDescriptors(_StreamsWithoutDescriptors):
    @pytest.mark.parametrize(("detector", "launch_child"), _CHILD_LAUNCHES)
    def test_the_launch_is_refused(
        self,
        detector: str,
        launch_child: _t.Callable[[], object],
        monkeypatch: pytest.MonkeyPatch,
    ):
        monkeypatch.setattr(detector, lambda *_, **__: "cat")
        with pytest.raises(
            yuio.io.UserIoError, match=r"terminal streams don't have file descriptors"
        ):
            launch_child()

    @pytest.mark.linux
    @pytest.mark.darwin
    def test_shell_prompt_marker_rcfile_removed(
        self, monkeypatch: pytest.MonkeyPatch, tmp_path
    ):
        monkeypatch.setattr("tempfile.tempdir", str(tmp_path))
        monkeypatch.setattr("yuio.io.detect_shell", lambda **_: "bash")
        with pytest.raises(
            yuio.io.UserIoError, match=r"terminal streams don't have file descriptors"
        ):
            yuio.io.shell(prompt_marker="marker")
        assert list(tmp_path.iterdir()) == []


class TestTask:
    @pytest.fixture
    def width(self) -> int:
        return 40

    def test_simple(self, io_mocker: IOMocker):
        io_mocker.expect_screen(
            [
                "⣿ task                                  ",
            ]
        )
        io_mocker.expect_mark()
        io_mocker.expect_screen([])

        with io_mocker.mock():
            with yuio.io.Task("task"):
                io_mocker.mark()

    def test_a_theme_given_to_a_later_setup_redraws_the_tasks_on_screen(
        self, ostream: io.StringIO, theme: yuio.theme.Theme, width: int
    ):
        other_theme = type(theme)()
        other_theme.add_rule("task[status=running]", yuio.theme.SPINNER("@"))

        with yuio.io.Task("task"):
            yuio.io.setup(theme=other_theme, wrap_stdio=False)

            assert RcCompare.from_commands(ostream.getvalue(), width) == RcCompare(
                [
                    "@ task                                  ",
                ]
            )

    def test_format(self, io_mocker: IOMocker):
        io_mocker.expect_screen(
            [
                "⣿ task 1                                ",
            ]
        )
        io_mocker.expect_mark()
        io_mocker.expect_screen([])

        with io_mocker.mock():
            with yuio.io.Task("task `%s`", 1):
                io_mocker.mark()

    def test_info_while_in_task(self, io_mocker: IOMocker):
        io_mocker.expect_screen(
            [
                "⣿ task 1                                ",
            ]
        )
        io_mocker.expect_mark()
        io_mocker.expect_screen(
            [
                "hello world!                            ",
                "⣿ task 1                                ",
            ]
        )
        io_mocker.expect_mark()
        io_mocker.expect_screen(
            [
                "hello world!                            ",
                "hello world 2!                          ",
            ]
        )

        with io_mocker.mock():
            with yuio.io.Task("task `%s`", 1):
                io_mocker.mark()
                yuio.io.info("hello world!")
                io_mocker.mark()
            yuio.io.info("hello world 2!")

    def test_print_while_in_task(self, io_mocker: IOMocker):
        io_mocker.expect_screen(
            [
                "⣿ task 1                                ",
            ]
        )
        io_mocker.expect_mark()
        io_mocker.expect_screen(
            [
                "hello world!                            ",
                "⣿ task 1                                ",
            ]
        )
        io_mocker.expect_mark()
        io_mocker.expect_screen(
            [
                "hello world!                            ",
                "hello world 2!                          ",
            ]
        )

        with io_mocker.mock(wrap_streams=True):
            with yuio.io.Task("task `%s`", 1):
                io_mocker.mark()
                print("hello", "world!")
                io_mocker.mark()
            print("hello", "world", "2!")

    def test_error_in_task(self, io_mocker: IOMocker):
        io_mocker.expect_screen(
            [
                "⣿ task                                  ",
            ]
        )
        io_mocker.expect_mark()
        io_mocker.expect_screen([])

        with io_mocker.mock():
            with pytest.raises(RuntimeError, match=r"eh..."):
                with yuio.io.Task("task"):
                    io_mocker.mark()
                    raise RuntimeError("eh...")

    def test_manual_error(self, io_mocker: IOMocker):
        io_mocker.expect_screen(
            [
                "⣿ task                                  ",
            ]
        )
        io_mocker.expect_mark()
        io_mocker.expect_screen([])

        with io_mocker.mock():
            task = yuio.io.Task("task")
            io_mocker.mark()
            task.error()

    def test_manual_done(self, io_mocker: IOMocker):
        io_mocker.expect_screen(
            [
                "⣿ task                                  ",
            ]
        )
        io_mocker.expect_mark()
        io_mocker.expect_screen([])

        with io_mocker.mock():
            task = yuio.io.Task("task")
            io_mocker.mark()
            task.done()

    def test_comment(self, io_mocker: IOMocker):
        io_mocker.expect_screen(
            [
                "⣿ task                                  ",
            ]
        )
        io_mocker.expect_mark()
        io_mocker.expect_screen(
            [
                "⣿ task - yaaay!                         ",
            ]
        )
        io_mocker.expect_mark()
        io_mocker.expect_screen([])

        with io_mocker.mock():
            with yuio.io.Task("task") as task:
                io_mocker.mark()
                task.comment("yaaay!")
                io_mocker.mark()

    def test_comment_format(self, io_mocker: IOMocker):
        io_mocker.expect_screen(
            [
                "⣿ task                                  ",
            ]
        )
        io_mocker.expect_mark()
        io_mocker.expect_screen(
            [
                "⣿ task - yaaay 1!                       ",
            ]
        )
        io_mocker.expect_mark()
        io_mocker.expect_screen([])

        with io_mocker.mock():
            with yuio.io.Task("task") as task:
                io_mocker.mark()
                task.comment("yaaay `%s`!", 1)
                io_mocker.mark()

    def test_comment_format_chached(self, io_mocker: IOMocker):
        class Fmt:
            i = 0

            def __str__(self):
                self.i += 1
                return str(self.i)

        fmt = Fmt()

        io_mocker.expect_screen(
            [
                "⣿ task                                  ",
            ]
        )
        io_mocker.expect_mark()
        io_mocker.expect_screen(
            [
                "⣿ task - yaaay 1!                       ",
            ]
        )
        io_mocker.expect_mark()
        io_mocker.expect_screen(
            [
                "■■□□□ task - 50.00% - yaaay 1!          ",
            ]
        )
        io_mocker.expect_mark()
        io_mocker.expect_screen(
            [
                "■■□□□ task - 50.00% - yaaay 2!          ",
            ]
        )
        io_mocker.expect_mark()
        io_mocker.expect_screen([])

        with io_mocker.mock():
            with yuio.io.Task("task") as task:
                io_mocker.mark()
                task.comment("yaaay `%s`!", fmt)
                io_mocker.mark()
                task.progress(0.5)
                io_mocker.mark()
                task.comment("yaaay `%s`!", fmt)
                io_mocker.mark()

    @pytest.mark.parametrize(
        ("args", "kwargs", "comment", "expected"),
        [
            (
                (0.3,),
                {},
                None,
                [
                    "■■□□□ task - 30.00%                     ",
                ],
            ),
            (
                (0.3,),
                {"unit": "whatever"},
                None,
                [
                    "■■□□□ task - 30.00%                     ",
                ],
            ),
            (
                (0.3,),
                {"ndigits": 0},
                None,
                [
                    "■■□□□ task - 30%                        ",
                ],
            ),
            (
                (11, 15),
                {},
                None,
                [
                    "■■■■□ task - 11/15                      ",
                ],
            ),
            (
                (10.5, 15),
                {},
                None,
                [
                    "■■■■□ task - 10.50/15.00                ",
                ],
            ),
            (
                (11, 15.0),
                {},
                None,
                [
                    "■■■■□ task - 11.00/15.00                ",
                ],
            ),
            (
                (10.5, 15),
                {"unit": "Kg"},
                None,
                [
                    "■■■■□ task - 10.50/15.00Kg              ",
                ],
            ),
            (
                (10.5, 15),
                {"ndigits": 3},
                None,
                [
                    "■■■■□ task - 10.500/15.000              ",
                ],
            ),
            (
                (10.5, 15),
                {"ndigits": 3, "unit": "Kg"},
                None,
                [
                    "■■■■□ task - 10.500/15.000Kg            ",
                ],
            ),
            (
                (0.3,),
                {},
                "comment!",
                [
                    "■■□□□ task - 30.00% - comment!          ",
                ],
            ),
            (
                (0.3,),
                {"unit": "whatever"},
                "comment!",
                [
                    "■■□□□ task - 30.00% - comment!          ",
                ],
            ),
            (
                (0.3,),
                {"ndigits": 0},
                "comment!",
                [
                    "■■□□□ task - 30% - comment!             ",
                ],
            ),
            (
                (11, 15),
                {},
                "comment!",
                [
                    "■■■■□ task - 11/15 - comment!           ",
                ],
            ),
            (
                (10.5, 15),
                {},
                "comment!",
                [
                    "■■■■□ task - 10.50/15.00 - comment!     ",
                ],
            ),
            (
                (10.5, 15),
                {"unit": "Kg"},
                "comment!",
                [
                    "■■■■□ task - 10.50/15.00Kg - comment!   ",
                ],
            ),
            (
                (10.5, 15),
                {"ndigits": 3},
                "comment!",
                [
                    "■■■■□ task - 10.500/15.000 - comment!   ",
                ],
            ),
            (
                (10.5, 15),
                {"ndigits": 3, "unit": "Kg"},
                "comment!",
                [
                    "■■■■□ task - 10.500/15.000Kg - comment! ",
                ],
            ),
        ],
    )
    def test_progress(self, io_mocker: IOMocker, args, kwargs, comment, expected):
        io_mocker.expect_screen(
            [
                "⣿ task                                  ",
            ]
        )
        io_mocker.expect_mark()
        io_mocker.expect_screen(expected)
        io_mocker.expect_mark()

        with io_mocker.mock():
            with yuio.io.Task("task") as task:
                io_mocker.mark()
                task.progress(*args, **kwargs)
                if comment:
                    task.comment(comment)
                io_mocker.mark()

    @pytest.mark.parametrize(
        ("args", "kwargs", "expected"),
        [
            (
                (50, 100),
                {},
                [
                    "■■□□□ task - 50.00/100.00B              ",
                ],
            ),
            (
                (0.50, 1),
                {},
                [
                    "■■□□□ task - 0.50/1.00B                 ",
                ],
            ),
            (
                (50, 100 * 1024),
                {},
                [
                    "□□□□□ task - 50.00B/100.00K             ",
                ],
            ),
            (
                (50, 100 * 1024 + 100),
                {},
                [
                    "□□□□□ task - 50.00B/100.10K             ",
                ],
            ),
            (
                (50 * 1024, 100 * 1024),
                {},
                [
                    "■■□□□ task - 50.00/100.00K              ",
                ],
            ),
            (
                (50 * 1024, 100.1 * 1024),
                {},
                [
                    "■■□□□ task - 50.00/100.10K              ",
                ],
            ),
            (
                (50, 100.501 * 1024 * 1024),
                {},
                [
                    "□□□□□ task - 50.00B/100.50M             ",
                ],
            ),
            (
                (50, 100.501 * 1024 * 1024),
                {"ndigits": 4},
                [
                    "□□□□□ task - 50.0000B/100.5010M         ",
                ],
            ),
            (
                (1 * 1024 * 1024 * 1024, 100.5 * 1024 * 1024 * 1024),
                {},
                [
                    "□□□□□ task - 1.00/100.50G               ",
                ],
            ),
            (
                (1 * 1024 * 1024 * 1024, 5000 * 1024 * 1024 * 1024 * 1024 * 1024),
                {},
                [
                    "□□□□□ task - 1.00G/5000.00P             ",
                ],
            ),
        ],
    )
    def test_progress_size(self, io_mocker: IOMocker, args, kwargs, expected):
        io_mocker.expect_screen(
            [
                "⣿ task                                  ",
            ]
        )
        io_mocker.expect_mark()
        io_mocker.expect_screen(expected)
        io_mocker.expect_mark()

        with io_mocker.mock():
            with yuio.io.Task("task") as task:
                io_mocker.mark()
                task.progress_size(*args, **kwargs)
                io_mocker.mark()

    @pytest.mark.parametrize(
        ("args", "kwargs", "expected"),
        [
            (
                (50, 100),
                {},
                [
                    "■■□□□ task - 50.00/100.00               ",
                ],
            ),
            (
                (50000, 100000),
                {},
                [
                    "■■□□□ task - 50.00K/100.00K             ",
                ],
            ),
            (
                (0.01052, 0.1),
                {},
                [
                    "■□□□□ task - 10.52m/100.00m             ",
                ],
            ),
            (
                (0.000000000000000000000001, 1000000000000000000000000),
                {},
                [
                    "□□□□□ task - 1.00y/1.00Y                ",
                ],
            ),
            (
                (0.0000000000000000000000001, 1000200000000000000000000000),
                {},
                [
                    "□□□□□ task - 0.10y/1000.20Y             ",
                ],
            ),
            (
                (50, 100),
                {"unit": "V"},
                [
                    "■■□□□ task - 50.00V/100.00V             ",
                ],
            ),
            (
                (0.00050, 0.001001),
                {"unit": "V"},
                [
                    "■■□□□ task - 500.00uV/1.00mV            ",
                ],
            ),
            (
                (0.00050, 0.001001),
                {"ndigits": 4},
                [
                    "■■□□□ task - 500.0000u/1.0010m          ",
                ],
            ),
        ],
    )
    def test_progress_scale(self, io_mocker: IOMocker, args, kwargs, expected):
        io_mocker.expect_screen(
            [
                "⣿ task                                  ",
            ]
        )
        io_mocker.expect_mark()
        io_mocker.expect_screen(expected)
        io_mocker.expect_mark()

        with io_mocker.mock():
            with yuio.io.Task("task") as task:
                io_mocker.mark()
                task.progress_scale(*args, **kwargs)
                io_mocker.mark()

    def test_reset_progress(self, io_mocker: IOMocker):
        io_mocker.expect_screen(
            [
                "⣿ task                                  ",
            ]
        )
        io_mocker.expect_mark()
        io_mocker.expect_screen(
            [
                "■■□□□ task - 2/5                        ",
            ]
        )
        io_mocker.expect_mark()
        io_mocker.expect_screen(
            [
                "⣿ task                                  ",
            ]
        )
        io_mocker.expect_mark()

        with io_mocker.mock():
            with yuio.io.Task("task") as task:
                io_mocker.mark()
                task.progress(2, 5)
                io_mocker.mark()
                task.progress(None)
                io_mocker.mark()

    @pytest.mark.parametrize(
        ("kwargs", "expected_format"),
        [
            ({}, "{}/{}"),
            ({"ndigits": 2}, "{}.00/{}.00"),
            ({"unit": "x"}, "{}/{}x"),
            ({"unit": "y", "ndigits": 1}, "{}.0/{}.0y"),
        ],
    )
    def test_iter(self, io_mocker: IOMocker, kwargs, expected_format: str):
        io_mocker.expect_screen(
            [
                "⣿ task                                  ",
            ]
        )
        io_mocker.expect_mark()
        io_mocker.expect_screen(
            [
                f"□□□□□ task - {expected_format.format(0, 5):<27}",
            ]
        )
        io_mocker.expect_mark()
        io_mocker.expect_screen(
            [
                f"■□□□□ task - {expected_format.format(1, 5):<27}",
            ]
        )
        io_mocker.expect_mark()
        io_mocker.expect_screen(
            [
                f"■■□□□ task - {expected_format.format(2, 5):<27}",
            ]
        )
        io_mocker.expect_mark()
        io_mocker.expect_screen(
            [
                f"■■■□□ task - {expected_format.format(3, 5):<27}",
            ]
        )
        io_mocker.expect_mark()
        io_mocker.expect_screen(
            [
                f"■■■■□ task - {expected_format.format(4, 5):<27}",
            ]
        )
        io_mocker.expect_mark()
        io_mocker.expect_screen(
            [
                f"■■■■■ task - {expected_format.format(5, 5):<27}",
            ]
        )
        io_mocker.expect_mark()
        io_mocker.expect_screen([])

        elems = [1, 2, "A", "B", object()]

        with io_mocker.mock():
            with yuio.io.Task("task") as task:
                io_mocker.mark()
                for i, elem in enumerate(task.iter(elems, **kwargs)):
                    assert elem is elems[i]
                    io_mocker.mark()
                io_mocker.mark()

    def test_iter_sized_with_explicit_total(self, io_mocker: IOMocker):
        # Sized collection: passing `total=` should override len().
        io_mocker.expect_screen(
            [
                "⣿ task                                  ",
            ]
        )
        io_mocker.expect_mark()
        # Note progress is reported against total=2, not len(elems)=3.
        io_mocker.expect_screen(
            [
                "□□□□□ task - 0/2                        ",
            ]
        )
        io_mocker.expect_mark()
        io_mocker.expect_screen(
            [
                "■■□□□ task - 1/2                        ",
            ]
        )
        io_mocker.expect_mark()
        io_mocker.expect_screen(
            [
                "■■■■■ task - 2/2                        ",
            ]
        )
        io_mocker.expect_mark()
        # Third yield: _i is clipped at _len, so still 2/2.
        io_mocker.expect_screen(
            [
                "■■■■■ task - 2/2                        ",
            ]
        )
        io_mocker.expect_mark()
        io_mocker.expect_screen([])

        elems = [1, 2, 3]

        with io_mocker.mock():
            with yuio.io.Task("task") as task:
                io_mocker.mark()
                for _ in task.iter(elems, total=2):
                    io_mocker.mark()
                io_mocker.mark()

    def test_iter_unsized_with_total(self, io_mocker: IOMocker):
        # Unsized (generator) iterator: total= is required and used for progress.
        io_mocker.expect_screen(
            [
                "⣿ task                                  ",
            ]
        )
        io_mocker.expect_mark()
        io_mocker.expect_screen(
            [
                "□□□□□ task - 0/3                        ",
            ]
        )
        io_mocker.expect_mark()
        io_mocker.expect_screen(
            [
                "■■□□□ task - 1/3                        ",
            ]
        )
        io_mocker.expect_mark()
        io_mocker.expect_screen(
            [
                "■■■□□ task - 2/3                        ",
            ]
        )
        io_mocker.expect_mark()
        io_mocker.expect_screen(
            [
                "■■■■■ task - 3/3                        ",
            ]
        )
        io_mocker.expect_mark()
        io_mocker.expect_screen([])

        def gen():
            yield "a"
            yield "b"
            yield "c"

        with io_mocker.mock():
            with yuio.io.Task("task") as task:
                io_mocker.mark()
                for _ in task.iter(gen(), total=3):
                    io_mocker.mark()
                io_mocker.mark()

    def test_iter_unsized_without_total_raises(self, io_mocker: IOMocker):
        # Unsized iterator without total= is a programmer error.
        def gen():
            yield 1

        with io_mocker.mock():
            with yuio.io.Task("task") as task:
                with pytest.raises(TypeError, match="explicit length"):
                    task.iter(gen())

    def test_iter_total_less_than_actual(self, io_mocker: IOMocker):
        # If actual yields > total, progress clips at total (no over-report).
        io_mocker.expect_screen(
            [
                "⣿ task                                  ",
            ]
        )
        io_mocker.expect_mark()
        io_mocker.expect_screen(
            [
                "□□□□□ task - 0/2                        ",
            ]
        )
        io_mocker.expect_mark()
        io_mocker.expect_screen(
            [
                "■■□□□ task - 1/2                        ",
            ]
        )
        io_mocker.expect_mark()
        io_mocker.expect_screen(
            [
                "■■■■■ task - 2/2                        ",
            ]
        )
        io_mocker.expect_mark()
        # Subsequent yields don't push progress past total.
        io_mocker.expect_screen(
            [
                "■■■■■ task - 2/2                        ",
            ]
        )
        io_mocker.expect_mark()
        io_mocker.expect_screen(
            [
                "■■■■■ task - 2/2                        ",
            ]
        )
        io_mocker.expect_mark()
        io_mocker.expect_screen([])

        def gen():
            yield from range(4)

        with io_mocker.mock():
            with yuio.io.Task("task") as task:
                io_mocker.mark()
                for _ in task.iter(gen(), total=2):
                    io_mocker.mark()
                io_mocker.mark()

    def test_iter_total_greater_than_actual(self, io_mocker: IOMocker):
        # If actual yields < total, final state stays below 100%.
        io_mocker.expect_screen(
            [
                "⣿ task                                  ",
            ]
        )
        io_mocker.expect_mark()
        io_mocker.expect_screen(
            [
                "□□□□□ task - 0/10                       ",
            ]
        )
        io_mocker.expect_mark()
        io_mocker.expect_screen(
            [
                "□□□□□ task - 1/10                       ",
            ]
        )
        io_mocker.expect_mark()
        io_mocker.expect_screen(
            [
                "■□□□□ task - 2/10                       ",
            ]
        )
        io_mocker.expect_mark()
        io_mocker.expect_screen([])

        def gen():
            yield "a"
            yield "b"

        with io_mocker.mock():
            with yuio.io.Task("task") as task:
                io_mocker.mark()
                for _ in task.iter(gen(), total=10):
                    io_mocker.mark()
                io_mocker.mark()

    def test_iter_unit(self, io_mocker: IOMocker):
        # `unit=` is honored together with `total=`.
        io_mocker.expect_screen(
            [
                "⣿ task                                  ",
            ]
        )
        io_mocker.expect_mark()
        io_mocker.expect_screen(
            [
                "□□□□□ task - 0/2 hosts                  ",
            ]
        )
        io_mocker.expect_mark()
        io_mocker.expect_screen(
            [
                "■■□□□ task - 1/2 hosts                  ",
            ]
        )
        io_mocker.expect_mark()
        io_mocker.expect_screen(
            [
                "■■■■■ task - 2/2 hosts                  ",
            ]
        )
        io_mocker.expect_mark()
        io_mocker.expect_screen([])

        def gen():
            yield "x"
            yield "y"

        with io_mocker.mock():
            with yuio.io.Task("task") as task:
                io_mocker.mark()
                for _ in task.iter(gen(), total=2, unit=" hosts"):
                    io_mocker.mark()
                io_mocker.mark()

    def test_multiple_tasks(self, io_mocker: IOMocker):
        io_mocker.expect_screen(
            [
                "⣿ T1                                    ",
                "⣿ T2                                    ",
            ]
        )
        io_mocker.expect_mark()
        io_mocker.expect_screen(
            [
                "■■□□□ T1 - 2/5                          ",
                "■■■■□ T2 - 4/5                          ",
            ]
        )
        io_mocker.expect_mark()
        io_mocker.expect_screen(
            [
                "foo                                     ",
                "■■□□□ T1 - 2/5                          ",
                "■■■■□ T2 - 4/5                          ",
            ]
        )
        io_mocker.expect_mark()
        io_mocker.expect_screen(
            [
                "foo                                     ",
                "■■□□□ T1 - 2/5                          ",
            ]
        )
        io_mocker.expect_mark()
        io_mocker.expect_screen(
            [
                "foo                                     ",
                "bar                                     ",
                "■■□□□ T1 - 2/5                          ",
            ]
        )
        io_mocker.expect_mark()
        io_mocker.expect_screen(
            [
                "foo                                     ",
                "bar                                     ",
            ]
        )
        io_mocker.expect_mark()
        io_mocker.expect_screen(
            [
                "foo                                     ",
                "bar                                     ",
                "baz                                     ",
            ]
        )

        with io_mocker.mock():
            t1 = yuio.io.Task("T1")
            t2 = yuio.io.Task("T2")
            io_mocker.mark()
            t1.progress(2, 5)
            t2.progress(4, 5)
            io_mocker.mark()
            yuio.io.info("foo")
            io_mocker.mark()
            t2.done()
            io_mocker.mark()
            yuio.io.info("bar")
            io_mocker.mark()
            t1.done()
            io_mocker.mark()
            yuio.io.info("baz")

    def test_subtask(self, io_mocker: IOMocker):
        io_mocker.expect_screen(
            [
                "⣿ T1                                    ",
                "  ⣿ T1.1                                ",
                "  ⣿ T1.2                                ",
            ]
        )
        io_mocker.expect_mark()
        io_mocker.expect_screen(
            [
                "⣿ T1                                    ",
                "  ⣿ T1.1                                ",
                "  ⣿ T1.2 - done                         ",
            ]
        )
        io_mocker.expect_mark()
        io_mocker.expect_screen(
            [
                "foo                                     ",
                "⣿ T1                                    ",
                "  ⣿ T1.1                                ",
                "  ⣿ T1.2 - done                         ",
            ]
        )
        io_mocker.expect_mark()
        io_mocker.expect_screen(
            [
                "foo                                     ",
                "⣿ T1                                    ",
                "  ■■□□□ T1.1 - 2/5                      ",
                "  ⣿ T1.2 - done                         ",
            ]
        )
        io_mocker.expect_mark()
        io_mocker.expect_screen(
            [
                "foo                                     ",
            ]
        )
        io_mocker.expect_mark()
        io_mocker.expect_screen(
            [
                "foo                                     ",
                "bar                                     ",
            ]
        )

        with io_mocker.mock():
            t1 = yuio.io.Task("T1")
            t11 = t1.subtask("T1.1", persistent=True)
            t12 = t1.subtask("T1.2", persistent=True)
            io_mocker.mark()
            t12.done()
            io_mocker.mark()
            yuio.io.info("foo")
            io_mocker.mark()
            t11.progress(2, 5)
            io_mocker.mark()
            t1.done()
            io_mocker.mark()
            yuio.io.info("bar")

    def test_progressbar_decoration(self, theme: yuio.theme.Theme, io_mocker: IOMocker):
        theme.add_rule(
            "task > bar",
            [
                yuio.theme.BAR_START("["),
                yuio.theme.BAR_END("]"),
                yuio.theme.BAR_DONE(">"),
                yuio.theme.BAR_PENDING("."),
                yuio.theme.BAR_TRANSITION(""),
            ],
        )
        theme.progress_bar_width = 17

        io_mocker.expect_screen(
            [
                "[>>>>>>.........] Task - 40.00%         ",
            ]
        )
        io_mocker.expect_mark()
        io_mocker.expect_screen(
            [
                "[>>>>>>.........] Task - 41.00%         ",
            ]
        )
        io_mocker.expect_mark()
        io_mocker.expect_screen(
            [
                "[>>>>>>>........] Task - 45.00%         ",
            ]
        )
        io_mocker.expect_mark()
        io_mocker.expect_screen(
            [
                "[>>>>>>>>.......] Task - 50.00%         ",
            ]
        )
        io_mocker.expect_mark()

        with io_mocker.mock():
            with yuio.io.Task("Task") as task:
                task.progress(0.40)
                io_mocker.mark()
                task.progress(0.41)
                io_mocker.mark()
                task.progress(0.45)
                io_mocker.mark()
                task.progress(0.50)
                io_mocker.mark()

    def test_progressbar_decoration_transition(
        self, theme: yuio.theme.Theme, io_mocker: IOMocker
    ):
        theme.add_rule(
            "task > bar",
            [
                yuio.theme.BAR_START("["),
                yuio.theme.BAR_END("]"),
                yuio.theme.BAR_DONE(">"),
                yuio.theme.BAR_PENDING("."),
                yuio.theme.BAR_TRANSITION("9876543210"),
            ],
        )
        theme.progress_bar_width = 17

        io_mocker.expect_screen(
            [
                "[>>>>>>0........] Task - 40.00%         ",
            ]
        )
        io_mocker.expect_mark()
        io_mocker.expect_screen(
            [
                "[>>>>>>2........] Task - 41.00%         ",
            ]
        )
        io_mocker.expect_mark()
        io_mocker.expect_screen(
            [
                "[>>>>>>8........] Task - 45.00%         ",
            ]
        )
        io_mocker.expect_mark()
        io_mocker.expect_screen(
            [
                "[>>>>>>>5.......] Task - 50.00%         ",
            ]
        )
        io_mocker.expect_mark()

        with io_mocker.mock():
            with yuio.io.Task("Task") as task:
                task.progress(0.40)
                io_mocker.mark()
                task.progress(0.41)
                io_mocker.mark()
                task.progress(0.45)
                io_mocker.mark()
                task.progress(0.50)
                io_mocker.mark()

    @pytest.mark.parametrize(
        ("tasks", "expected", "height"),
        [
            (
                [
                    ("T1", 1, None, []),
                    ("T2", 1, None, []),
                    ("T3", 1, None, []),
                    ("T4", 1, None, []),
                    ("T5", 1, None, []),
                ],
                [
                    "+5 more                                 ",
                ],
                1,
            ),
            (
                [
                    ("T1", 1, None, []),
                    ("T2", 1, None, []),
                    ("T3", 1, None, []),
                    ("T4", 1, None, []),
                    ("T5", 1, None, []),
                ],
                [
                    "+2 more                                 ",
                    "⣿ T3                                    ",
                    "⣿ T4                                    ",
                    "⣿ T5                                    ",
                ],
                4,
            ),
            (
                [
                    ("T1", None, None, []),
                    ("T2", None, None, []),
                    ("T3", None, yuio.io.Task.Status.DONE, []),
                    ("T4", None, yuio.io.Task.Status.DONE, []),
                    ("T5", None, None, []),
                ],
                [
                    "⣿ T1                                    ",
                    "⣿ T2                                    ",
                    "+2 more                                 ",
                    "⣿ T5                                    ",
                ],
                4,
            ),
            (
                [
                    ("T1", 2, None, []),
                    ("T2", 1, None, []),
                    ("T3", 1, None, []),
                    ("T4", 1, None, []),
                    ("T5", 1, None, []),
                ],
                [
                    "⣿ T1                                    ",
                    "+2 more                                 ",
                    "⣿ T4                                    ",
                    "⣿ T5                                    ",
                ],
                4,
            ),
            (
                [
                    ("T1", 2, None, []),
                    ("T2", 1, None, []),
                    ("T3", 1, None, []),
                    ("T4", 2, None, []),
                    ("T5", 1, None, []),
                    ("T6", 1, None, []),
                ],
                [
                    "⣿ T1                                    ",
                    "+2 more                                 ",
                    "⣿ T4                                    ",
                    "+2 more                                 ",
                ],
                4,
            ),
            (
                [
                    ("T1", 2, None, []),
                    ("T2", 1, None, []),
                    ("T3", 1, None, []),
                    ("T4", 2, None, []),
                    ("T5", 1, None, []),
                    ("T6", 1, None, []),
                ],
                [
                    "+3 more                                 ",
                    "⣿ T4                                    ",
                    "+2 more                                 ",
                ],
                3,
            ),
            (
                [
                    (
                        "T1",
                        1,
                        None,
                        [
                            (
                                "T2",
                                1,
                                None,
                                [
                                    ("T3", 1, None, []),
                                    ("T4", 1, None, []),
                                ],
                            ),
                        ],
                    ),
                ],
                [
                    "⣿ T1                                    ",
                    "  ⣿ T2                                  ",
                    "    +2 more                             ",
                ],
                3,
            ),
            (
                [
                    (
                        "T1",
                        1,
                        None,
                        [
                            (
                                "T2",
                                1,
                                None,
                                [
                                    ("T3", 1, None, []),
                                    ("T4", 1, None, []),
                                ],
                            ),
                        ],
                    ),
                ],
                [
                    "⣿ T1                                    ",
                    "  +3 more                               ",
                ],
                2,
            ),
            (
                [
                    (
                        "T1",
                        1,
                        None,
                        [
                            (
                                "T2",
                                1,
                                None,
                                [
                                    ("T3", 1, None, []),
                                    ("T4", 1, None, []),
                                ],
                            ),
                            ("T5", 1, None, []),
                        ],
                    ),
                ],
                [
                    "⣿ T1                                    ",
                    "  ⣿ T2                                  ",
                    "    +2 more                             ",
                    "  ⣿ T5                                  ",
                ],
                4,
            ),
        ],
    )
    def test_tasks_collapsed(self, tasks, expected, io_mocker):
        def create_task(msg, priority, status, children, parent=None):
            task = yuio.io.Task(
                msg, parent=parent, initial_status=status or yuio.io.Task.Status.RUNNING
            )
            if priority is not None:
                task._get_priority = lambda: priority
            for child in children:
                create_task(*child, parent=task)

        io_mocker.expect_screen(expected)
        io_mocker.expect_mark()
        with io_mocker.mock():
            for msg, priority, status, children in tasks:
                create_task(msg, priority, status, children)
            io_mocker.mark()


class TestTaskBackground:
    @pytest.fixture
    def width(self) -> int:
        return 40

    is_foreground = False

    @pytest.fixture(autouse=True)
    def setup_is_foreground(self, monkeypatch: pytest.MonkeyPatch):
        def is_foreground(*_, **__):
            return self.is_foreground

        monkeypatch.setattr("yuio.term.is_foreground", is_foreground)

    def test_background(self, io_mocker):
        io_mocker.expect_screen(
            [
                "> task - running                        ",
            ]
        )
        io_mocker.expect_mark()
        io_mocker.expect_screen(
            [
                "> task - running                        ",
            ]
        )
        io_mocker.expect_mark()
        io_mocker.expect_screen(
            [
                "> task - running                        ",
                "> task - done                           ",
            ]
        )

        with io_mocker.mock():
            with yuio.io.Task("task") as task:
                io_mocker.mark()
                task.progress(0.5)
                io_mocker.mark()

    def test_background_switch(self, io_mocker):
        io_mocker.expect_screen(
            [
                "> task - running                        ",
            ]
        )
        io_mocker.expect_mark()
        io_mocker.expect_screen(
            [
                "> task - running                        ",
            ]
        )
        io_mocker.expect_mark()
        io_mocker.expect_screen(
            [
                "> task - running                        ",
                "■■□□□ task - 50.00%                     ",
            ]
        )
        io_mocker.expect_mark()
        io_mocker.expect_screen(
            [
                "> task - running                        ",
                "■■□□□ task - 50.00%                     ",
            ]
        )
        io_mocker.expect_mark()
        io_mocker.expect_screen(
            [
                "> task - running                        ",
                "■■□□□ task - 50.00%                     ",
                "> task - done                           ",
            ]
        )

        with io_mocker.mock():
            with yuio.io.Task("task") as task:
                io_mocker.mark()
                task.progress(0.5)
                io_mocker.mark()
                self.is_foreground = True
                task.progress(0.5)
                io_mocker.mark()
                self.is_foreground = False
                task.progress(0.5)
                io_mocker.mark()

    def test_background_switch_with_subtasks(self, io_mocker):
        io_mocker.expect_screen(
            [
                "> task - running                        ",
            ]
        )
        io_mocker.expect_mark()
        io_mocker.expect_screen(
            [
                "> task - running                        ",
                "> a - running                           ",
                "> b - running                           ",
                "> c - running                           ",
            ]
        )
        io_mocker.expect_mark()
        io_mocker.expect_screen(
            [
                "> task - running                        ",
                "> a - running                           ",
                "> b - running                           ",
                "> c - running                           ",
                "⣿ task                                  ",
                "  ⣿ a - comment                         ",
                "  ⣿ b                                   ",
                "  ⣿ c                                   ",
            ]
        )
        io_mocker.expect_mark()
        io_mocker.expect_screen(
            [
                "> task - running                        ",
                "> a - running                           ",
                "> b - running                           ",
                "> c - running                           ",
                "⣿ task                                  ",
                "  ⣿ a - done                            ",
                "  ⣿ b                                   ",
                "  ⣿ c                                   ",
                "> b - done                              ",
            ]
        )
        io_mocker.expect_mark()
        io_mocker.expect_screen(
            [
                "> task - running                        ",
                "> a - running                           ",
                "> b - running                           ",
                "> c - running                           ",
                "⣿ task                                  ",
                "  ⣿ a - done                            ",
                "  ⣿ b                                   ",
                "  ⣿ c                                   ",
                "> b - done                              ",
                "⣿ task                                  ",
                "  ⣿ a - done                            ",
                "  ⣿ b - done                            ",
                "  ⣿ c - done                            ",
            ]
        )
        io_mocker.expect_mark()
        io_mocker.expect_screen(
            [
                "> task - running                        ",
                "> a - running                           ",
                "> b - running                           ",
                "> c - running                           ",
                "⣿ task                                  ",
                "  ⣿ a - done                            ",
                "  ⣿ b                                   ",
                "  ⣿ c                                   ",
                "> b - done                              ",
                "⣿ task                                  ",
                "  ⣿ a - done                            ",
                "  ⣿ b - done                            ",
                "  ⣿ c - done                            ",
                "> task - done                           ",
            ]
        )
        with io_mocker.mock():
            with yuio.io.Task("task") as task:
                io_mocker.mark()
                a = task.subtask("a", persistent=True)
                b = task.subtask("b", persistent=True)
                c = task.subtask("c", persistent=True)
                io_mocker.mark()
                self.is_foreground = True
                a.comment("comment")
                io_mocker.mark()
                a.done()
                self.is_foreground = False
                b.done()
                io_mocker.mark()
                self.is_foreground = True
                c.done()
                io_mocker.mark()
                self.is_foreground = False


class _EmptyLookingSink:
    def __init__(self):
        self.lines: list[str] = []

    def __len__(self) -> int:
        return len(self.lines)

    def writelines(self, lines: _t.Iterable[str]):
        self.lines.extend(lines)

    def flush(self): ...


class TestMessageChannel:
    @pytest.mark.parametrize("name", ["to_stdout", "to_stderr", "to_stdotu"])
    def test_an_unknown_constructor_argument_raises(self, name: str):
        with pytest.raises(TypeError, match=name):
            yuio.io.MessageChannel(**{name: True})

    def test_a_bypass_keyword_on_raw_raises(self):
        with pytest.raises(TypeError, match="ignore_suspended"):
            yuio.io.stderr.raw("x", ignore_suspended=True)  # type: ignore

    def test_a_context_keyword_on_a_message_raises(self):
        ctx = yuio.io.stderr.make_repr_context()
        with pytest.raises(TypeError, match="ctx"):
            yuio.io.stderr.info("x", ctx=ctx)  # type: ignore

    def test_a_module_level_raw_takes_no_bypass_or_context(self):
        with pytest.raises(TypeError):
            yuio.io.raw("x", ignore_suspended=True)  # type: ignore
        with pytest.raises(TypeError):
            yuio.io.raw("x", ctx=None)  # type: ignore

    def test_a_channel_over_a_dummy_term_reports_it(self):
        term = yuio.string.ReprContext.make_dummy().term

        assert yuio.io.MessageChannel(term).term is term

    def test_a_channel_over_a_raw_stream_raises(self):
        with pytest.raises(TypeError):
            yuio.io.MessageChannel(io.StringIO())  # type: ignore

    def test_from_stream_builds_a_plain_terminal(self):
        stream = io.StringIO()

        channel = yuio.io.MessageChannel.from_stream(stream)

        assert channel.term.ostream is stream
        assert channel.term.color_support is yuio.term.ColorSupport.NONE

    @pytest.mark.linux
    @pytest.mark.darwin
    def test_true_on_from_stream_takes_the_environments_level(
        self, monkeypatch: pytest.MonkeyPatch
    ):
        monkeypatch.setenv("COLORTERM", "truecolor")

        channel = yuio.io.MessageChannel.from_stream(io.StringIO(), color_support=True)

        assert channel.term.color_support is yuio.term.ColorSupport.ANSI_TRUE

    def test_from_stream_forwards_the_constructor_settings(self):
        stream = io.StringIO()

        yuio.io.MessageChannel.from_stream(stream, width=7).info("aaa bbb ccc")

        assert stream.getvalue() == "aaa bbb\nccc\n"

    def test_a_channel_without_a_theme_uses_the_base_theme(self):
        channel = yuio.io.MessageChannel(yuio.term.Term(io.StringIO()))

        assert channel.theme is yuio.io._state().theme

    def test_an_explicit_theme_is_final(self):
        theme = yuio.theme.Theme()

        channel = yuio.io.MessageChannel(yuio.term.Term(io.StringIO()), theme=theme)

        assert channel.theme is theme
        assert channel.make_repr_context().theme is theme

    def test_a_channel_over_an_empty_looking_sink_writes_to_it(
        self, install_output: InstallOutput
    ):
        default_stream = io.StringIO()
        install_output(yuio.term.InteractiveTerm(default_stream, default_stream))
        sink = _EmptyLookingSink()

        yuio.io.MessageChannel.from_stream(sink).info("secret payload")  # type: ignore

        assert "".join(sink.lines) == "secret payload\n"
        assert default_stream.getvalue() == ""

    def test_a_channel_over_a_codecs_writer_writes_to_it(self, tmp_path: pathlib.Path):
        path = tmp_path / "run.log"
        with open(path, "wb") as raw:
            channel = yuio.io.MessageChannel.from_stream(
                codecs.getwriter("utf-8")(raw)  # type: ignore
            )

            channel.info("wörld")

        assert path.read_bytes() == "wörld\n".encode()

    def test_a_channel_over_a_codecs_reader_writer_writes_to_it(
        self, tmp_path: pathlib.Path
    ):
        path = tmp_path / "run.log"
        with open(path, "w+b") as raw:
            stream = codecs.StreamReaderWriter(
                raw, codecs.getreader("utf-8"), codecs.getwriter("utf-8")
            )

            yuio.io.MessageChannel.from_stream(stream).info("wörld")  # type: ignore

        assert path.read_bytes() == "wörld\n".encode()

    def test_a_channel_over_a_spooled_temporary_file_writes_to_it(self):
        with tempfile.SpooledTemporaryFile(mode="w+") as stream:
            channel = yuio.io.MessageChannel.from_stream(stream)  # type: ignore

            channel.info("hello")

            stream.seek(0)
            assert stream.read() == "hello\n"

    def test_a_channel_over_a_terminal_reports_it(self):
        ostream = io.StringIO()
        term = yuio.term.Term(ostream)

        channel = yuio.io.MessageChannel(term)

        assert channel.term is term

    def test_a_channel_that_sets_a_term_in_init_writes_to_it(self):
        stream = io.StringIO()

        class OwnTermChannel(yuio.io.MessageChannel):
            def __init__(self):
                super().__init__(yuio.io.stderr.term)
                self.term = yuio.term.Term(stream)

        OwnTermChannel().info("hello")

        assert stream.getvalue() == "hello\n"

    def test_a_channel_re_targeted_after_init_writes_to_the_new_terminal(self):
        stream = io.StringIO()
        own_term = yuio.term.Term(stream)
        channel = yuio.io.MessageChannel(yuio.io.stderr.term)

        channel.term = own_term
        channel.info("hello")
        channel.heading("Title")

        assert stream.getvalue() == "hello\n# Title\n"

    def test_a_re_targeted_channel_gets_none_of_the_default_output(
        self,
    ):
        stream = io.StringIO()
        channel = yuio.io.MessageChannel(yuio.io.stderr.term)

        channel.term = yuio.term.Term(stream)
        yuio.io.info("elsewhere")
        channel.heading("Title")

        assert stream.getvalue() == "# Title\n"

    def test_a_channel_re_targeted_to_the_default_one_writes_there(
        self, install_output: InstallOutput
    ):
        default_stream = io.StringIO()
        install_output(yuio.term.InteractiveTerm(default_stream, default_stream))
        log_stream = io.StringIO()

        channel = yuio.io.MessageChannel(yuio.term.Term(log_stream))
        channel.info("to the log")
        channel.term = yuio.io.stderr.term

        channel.info("meant for the default")

        assert default_stream.getvalue() == "meant for the default\n"
        assert log_stream.getvalue() == "to the log\n"

    def test_a_channel_re_targeted_to_the_default_one_writes_in_order_there(
        self, install_output: InstallOutput
    ):
        default_stream = io.StringIO()
        install_output(yuio.term.InteractiveTerm(default_stream, default_stream))
        log_stream = io.StringIO()

        channel = yuio.io.MessageChannel(yuio.term.Term(log_stream))
        channel.term = yuio.io.stderr.term

        yuio.io.info("from the default channel")
        channel.heading("Title")

        assert default_stream.getvalue() == "from the default channel\n# Title\n"

    def test_a_channel_width_formats_a_message_without_redirecting_it(self):
        channel_stream = io.StringIO()
        channel = yuio.io.MessageChannel(yuio.term.Term(channel_stream), width=7)

        channel.info("aaa bbb ccc")

        assert channel_stream.getvalue() == "aaa bbb\nccc\n"

    def test_a_channel_over_a_non_terminal_does_not_wrap(self):
        stream = io.StringIO()
        channel = yuio.io.MessageChannel(yuio.term.Term(stream))
        text = ("word " * 40).strip()

        channel.info(text)

        assert stream.getvalue() == text + "\n"

    def test_a_channel_of_unknown_size_wraps_at_eighty(
        self, monkeypatch: pytest.MonkeyPatch
    ):
        monkeypatch.setattr(
            "yuio.term.get_tty_size",
            lambda stream=None, /, fallback=(80, 24): os.terminal_size(fallback),
        )
        stream = io.StringIO()
        channel = yuio.io.MessageChannel(yuio.term.Term(stream, ostream_is_tty=True))
        text = ("word " * 20).strip()  # 99 columns

        channel.info(text)

        lines = stream.getvalue().splitlines()
        assert len(lines) == 2
        assert max(len(line) for line in lines) <= 80

    def test_an_explicit_none_width_on_a_terminal_channel_is_unlimited(self):
        stream = io.StringIO()
        channel = yuio.io.MessageChannel(
            yuio.term.Term(stream, ostream_is_tty=True), width=None
        )
        text = ("word " * 40).strip()

        channel.info(text)

        assert stream.getvalue() == text + "\n"

    def test_a_channel_elsewhere_ignores_the_default_channels_width(self):
        default_rc = yuio.io._display().rc
        default_rc._override_wh = (7, 5)
        default_rc.prepare()
        stream = io.StringIO()
        channel = yuio.io.MessageChannel(yuio.term.Term(stream, ostream_is_tty=True))

        channel.info("aaa bbb ccc")

        assert stream.getvalue() == "aaa bbb ccc\n"

    def test_a_channel_over_a_stream_makes_a_context_over_a_terminal(self):
        stream = io.StringIO()

        ctx = yuio.io.MessageChannel.from_stream(stream, width=120).make_repr_context()

        assert isinstance(ctx.term, yuio.term.Term)
        assert ctx.term.ostream is stream

    def test_a_channel_reports_the_term_it_was_re_targeted_to(self):
        first_stream = io.StringIO()
        first_term = yuio.term.Term(first_stream)
        second_stream = io.StringIO()
        second_term = yuio.term.Term(second_stream)
        channel = yuio.io.MessageChannel(first_term)
        channel.info("first")

        channel.term = second_term
        channel.info("second")

        assert channel.term is second_term
        assert first_stream.getvalue() == "first\n"
        assert second_stream.getvalue() == "second\n"

    def test_a_channel_over_the_default_terminal_writes_beside_it(
        self, ostream: io.StringIO
    ):
        channel = yuio.io.MessageChannel(yuio.io.stderr.term)

        yuio.io.info("body")
        channel.heading("Title")

        assert ostream.getvalue() == (
            "\x1b[;36mbody\x1b[m\n\x1b[;35m⣿ \x1b[;1mTitle\x1b[m\n"
        )

    @pytest.mark.parametrize("enabled", [True, False])
    @pytest.mark.parametrize(("meth", "args", "kwargs", "expected"), MESSAGE_CASES)
    def test_enable_disable(
        self, io_mocker: IOMocker, meth, args, kwargs, enabled, expected
    ):
        io_mocker.expect_screen(
            [
                "Foo.                ",
            ]
        )
        io_mocker.expect_mark()
        io_mocker.expect_screen(
            [
                "Foo.                ",
                *(expected if enabled else []),
            ]
        )

        with io_mocker.mock():
            yuio.io.info("Foo.")
            ch = yuio.io.MessageChannel(yuio.io.stderr.term)
            ch.enabled = enabled
            io_mocker.mark()
            getattr(ch, meth)(*args, **kwargs)

    @pytest.mark.parametrize(("meth", "args", "kwargs", "expected"), MESSAGE_CASES)
    def test_redirect(self, io_mocker: IOMocker, meth, args, kwargs, expected, width):
        io_mocker.expect_screen(
            [
                "Foo.                ",
            ]
        )

        ostream = io.StringIO()
        new_term = yuio.term.Term(ostream, is_unicode=True)

        with io_mocker.mock():
            yuio.io.info("Foo.")
            ch = yuio.io.MessageChannel(term=new_term, width=width)
            getattr(ch, meth)(*args, **kwargs)

        assert RcCompare.from_commands(ostream.getvalue()) == RcCompare(list(expected))

    def test_print_hook_is_invoked(self, io_mocker: IOMocker):
        """A custom _print receives the post-pipeline ColorizedString and renders it."""

        captured: list[str] = []

        class CapturingChannel(yuio.io.MessageChannel):
            def _print(self, msg, ctx):
                captured.append("".join(msg.as_code(ctx.term.color_support)))

        with io_mocker.mock():
            ch = CapturingChannel(yuio.io.stderr.term)
            ch.info("hello %s", "world")

        assert len(captured) == 1
        assert "hello world" in captured[0]

    def test_get_indent_hook_can_add_prefix(self, io_mocker: IOMocker):
        """A prefix from _get_indent comes before the message's marker."""

        captured: list[str] = []

        class PrefixingChannel(yuio.io.MessageChannel):
            def _get_indent(self, ctx):
                prefix = yuio.string.ColorizedString(["[X] "])
                return prefix, prefix

            def _print(self, msg, ctx):
                captured.append("".join(msg.as_code(ctx.term.color_support)))

        with io_mocker.mock():
            ch = PrefixingChannel(yuio.io.stderr.term)
            ch.heading("alpha beta gamma")

        assert captured == [
            "\x1b[m[X] \x1b[;35m⣿ \x1b[;1malpha beta\x1b[m\n[X]   \x1b[;1mgamma\x1b[m\n"
        ]

    def test_make_repr_context_override_can_narrow_width(self, io_mocker: IOMocker):
        captured_widths: list[int | None] = []

        class NarrowChannel(yuio.io.MessageChannel):
            def make_repr_context(self):
                ctx = super().make_repr_context()
                ctx.width = 5
                return ctx

            def _print(self, msg, ctx):
                captured_widths.append(ctx.width)

        with io_mocker.mock():
            NarrowChannel(yuio.io.stderr.term).info("hi")

        assert captured_widths == [5]

    def test_default_width_hook_applies_unless_a_width_is_given(self):
        class NarrowChannel(yuio.io.MessageChannel):
            def _default_width(self):
                return 5

        term = yuio.io.stderr.term
        assert NarrowChannel(term).make_repr_context().width == 5
        assert NarrowChannel(term, width=10).make_repr_context().width == 10

    def test_channel_theme_is_used_by_its_repr_context(self):
        theme = yuio.theme.Theme()

        ch = yuio.io.MessageChannel(yuio.io.stderr.term, theme=theme)

        assert ch.make_repr_context().theme is theme

    def test_channel_theme_colors_its_messages(self, io_mocker: IOMocker):
        class MagentaTheme(yuio.theme.Theme):
            rules = {"msg[tag=info]": yuio.color.Color.FORE_MAGENTA}

        captured: list[tuple[str, yuio.term.ColorSupport]] = []

        class CapturingChannel(yuio.io.MessageChannel):
            def _print(self, msg, ctx):
                captured.append(
                    (
                        "".join(msg.as_code(ctx.term.color_support)),
                        ctx.term.color_support,
                    )
                )

        with io_mocker.mock():
            CapturingChannel(yuio.io.stderr.term, theme=MagentaTheme()).info("hi")

        assert len(captured) == 1
        code, color_support = captured[0]
        # Without colour every code renders empty and the assertion below is free.
        assert color_support is not yuio.term.ColorSupport.NONE
        assert yuio.color.Color.FORE_MAGENTA.as_code(color_support) in code


class TestChannelWidth:
    def test_a_file_backed_channel_does_not_follow_the_controlling_terminal(
        self,
        tmp_path: pathlib.Path,
        monkeypatch: pytest.MonkeyPatch,
    ):
        # Colour is on, so the log file's terminal is colour-capable and only its
        # lack of a TTY keeps it from being measured.

        path = tmp_path / "app.log"
        text = ("word " * 40).strip()

        def render(terminal_columns: int) -> str:
            def measure(stream=None, /, fallback=(80, 24)):
                # The log file reports a size too, so the two can't be confused.
                if stream is None:
                    return os.terminal_size((terminal_columns, 24))
                return os.terminal_size((33, 24))

            monkeypatch.setattr("yuio.term.get_tty_size", measure)
            with open(path, "w", encoding="utf-8") as handle:
                term = yuio.term.get_term_from_stream(handle, color_support=True)
                yuio.io.MessageChannel(term=term).info(text)
            return path.read_text(encoding="utf-8")

        narrow = render(40)

        assert narrow == render(120)
        lines = [re.sub(r"\x1b\[[\d;]*m", "", line) for line in narrow.splitlines()]
        assert lines == [text]


class _StreamThatFailsItsFirstWrite(io.StringIO):
    # Goes away between the first held write and the second, like a pipe whose
    # reader exited.
    def __init__(self):
        super().__init__()
        self._failed = False

    def writelines(self, lines: _t.Iterable[str], /):
        if not self._failed:
            self._failed = True
            raise OSError(errno.EPIPE, "broken pipe")
        super().writelines(lines)


class TestSuspendOutput:
    def test_output_headed_for_another_destination_is_not_held(
        self, stdout: io.StringIO
    ):
        with yuio.io.SuspendOutput():
            yuio.io.stdout.info("meow")

            assert stdout.getvalue() == "meow\n"

    def test_the_suspender_takes_no_channel_argument(self):
        with pytest.raises(TypeError):
            # Resumed so an unexpectedly built suspender doesn't pause output for the
            # session.
            yuio.io.SuspendOutput(  # type: ignore
                yuio.io.MessageChannel(yuio.io.stderr.term)
            ).resume()

    def test_the_suspenders_own_messages_bypass_the_pause(
        self, ostream: io.StringIO, stdout: io.StringIO, stderr: io.StringIO
    ):
        with yuio.io.SuspendOutput() as o:
            yuio.io.info("held")
            o.stderr.info("bypassing")

            assert "bypassing" in ostream.getvalue()
            assert "held" not in ostream.getvalue()
            assert stdout.getvalue() == ""
            assert stderr.getvalue() == ""

    def test_the_bypass_channels_share_the_default_channels_terminals(self):
        with yuio.io.SuspendOutput() as o:
            assert o.stderr.term is yuio.io.stderr.term
            assert o.stdout.term is yuio.io.stdout.term

    def test_the_suspender_is_not_a_channel(self):
        assert not issubclass(yuio.io.SuspendOutput, yuio.io.MessageChannelBase)
        with yuio.io.SuspendOutput() as o:
            assert not hasattr(o, "info")

    def test_resume_twice_releases_the_pause_once(self):
        o = yuio.io.SuspendOutput()
        o.resume()
        o.resume()
        assert yuio.io._display()._suspended == 0

    def test_a_bypass_channel_over_a_plain_destination_is_the_default_channel(
        self, install_output: InstallOutput
    ):
        plain = io.StringIO()
        install_output(yuio.term.InteractiveTerm(plain, _MockedIStream()))

        assert yuio.io.SuspendOutput().stderr is yuio.io.stderr

    def test_replayed_output_reaches_the_file_it_was_written_to(
        self,
        install_output: InstallOutput,
        tmp_path: pathlib.Path,
    ):
        log_path = tmp_path / "log"
        # Block buffering, so output that isn't flushed stays off disk.
        with open(log_path, "w", encoding="utf-8") as log:
            destination = install_output(
                yuio.term.InteractiveTerm(log, _MockedIStream(), ostream_is_tty=True),
                stdout=log,
                stderr=log,
            ).display

            with yuio.io.SuspendOutput():
                yuio.io.info("meow")

            on_disk = log_path.read_text(encoding="utf-8")
            destination.stop()

        assert on_disk == "meow\n"

    def test_replayed_output_lands_in_the_order_it_was_queued(
        self,
        install_output: InstallOutput,
        monkeypatch: pytest.MonkeyPatch,
        tmp_path: pathlib.Path,
    ):
        log_path = tmp_path / "log"
        # Two block-buffered handles on one file, as `prog > log 2>&1`: unflushed
        # writes land in flush order. Both are ttys, so both channels queue behind one
        # suspension. No colour, so the assertion reads words.
        with (
            _TtyStream(open(log_path, "wb"), encoding="utf-8") as first,
            _TtyStream(
                os.fdopen(os.dup(first.fileno()), "wb"), encoding="utf-8"
            ) as second,
        ):
            destination = install_output(stdout=first, stderr=second).display

            with yuio.io.SuspendOutput():
                yuio.io.stdout.info("one")
                yuio.io.stderr.info("two")
                yuio.io.stdout.info("three")

            on_disk = log_path.read_text(encoding="utf-8")
            destination.stop()

        assert on_disk.split() == ["one", "two", "three"]

    @pytest.mark.parametrize("drain", ["resume", "stop"])
    def test_a_failed_queued_write_spares_the_rest_of_the_queue(
        self,
        install_output: InstallOutput,
        drain: str,
    ):
        stream = _StreamThatFailsItsFirstWrite()
        destination = install_output(
            yuio.term.InteractiveTerm(stream, _MockedIStream(), ostream_is_tty=True),
            stdout=stream,
            stderr=stream,
        ).display

        suspended = yuio.io.SuspendOutput()
        yuio.io.info("lost")
        yuio.io.info("kept")

        if drain == "resume":
            suspended.resume()
        else:
            destination.stop()

        assert stream.getvalue().split() == ["kept"]

    @pytest.mark.parametrize(("meth", "args", "kwargs", "expected"), MESSAGE_CASES)
    def test_simple(self, io_mocker: IOMocker, meth, args, kwargs, expected):
        io_mocker.expect_screen(
            [
                "Foo.                ",
            ]
        )
        io_mocker.expect_mark()
        io_mocker.expect_screen(
            [
                "Foo.                ",
            ]
        )
        io_mocker.expect_mark()
        io_mocker.expect_screen(
            [
                "Foo.                ",
                *expected,
            ]
        )

        with io_mocker.mock():
            yuio.io.info("Foo.")
            with yuio.io.SuspendOutput():
                io_mocker.mark()
                getattr(yuio.io, meth)(*args, **kwargs)
                io_mocker.mark()

    @pytest.mark.parametrize(
        "meth",
        [
            lambda s: sys.stderr.write(s + "\n"),
            lambda s: sys.stdout.write(s + "\n"),
            lambda s: print(s),
        ],
    )
    def test_streams(self, io_mocker: IOMocker, meth):
        io_mocker.expect_screen(
            [
                "Foo.                ",
            ]
        )
        io_mocker.expect_mark()
        io_mocker.expect_screen(
            [
                "Foo.                ",
            ]
        )
        io_mocker.expect_mark()
        io_mocker.expect_screen(
            [
                "Foo.                ",
                "Bar.                ",
            ]
        )

        with io_mocker.mock(wrap_streams=True):
            yuio.io.info("Foo.")
            with yuio.io.SuspendOutput():
                io_mocker.mark()
                meth("Bar.")
                io_mocker.mark()

    @pytest.mark.parametrize(
        ("meth", "args", "expected"),
        [
            (
                "warning",
                ("Bar.",),
                [
                    "Bar.                ",
                ],
            ),
            (
                "success",
                ("Bar.",),
                [
                    "Bar.                ",
                ],
            ),
            (
                "error",
                ("Bar.",),
                [
                    "Bar.                ",
                ],
            ),
            (
                "error_with_tb",
                ("Bar.",),
                [
                    "Bar.                ",
                ],
            ),
            (
                "md",
                ("Bar.",),
                [
                    "Bar.                ",
                ],
            ),
            (
                "br",
                (),
                [
                    "                    ",
                ],
            ),
            (
                "raw",
                (yuio.string.ColorizedString("Bar.\n"),),
                [
                    "Bar.                ",
                ],
            ),
        ],
    )
    def test_bypass(self, io_mocker: IOMocker, meth, args, expected):
        io_mocker.expect_screen(
            [
                "Foo.                ",
            ]
        )
        io_mocker.expect_mark()
        io_mocker.expect_screen(
            [
                "Foo.                ",
                *expected,
            ]
        )
        io_mocker.expect_mark()
        io_mocker.expect_screen(
            [
                "Foo.                ",
                *expected,
                *expected,
            ]
        )

        with io_mocker.mock():
            yuio.io.info("Foo.")
            with yuio.io.SuspendOutput() as o:
                io_mocker.mark()
                getattr(yuio.io, meth)(*args)
                getattr(o.stderr, meth)(*args)
                io_mocker.mark()

    def test_task(self, io_mocker: IOMocker):
        io_mocker.expect_screen(
            [
                "Foo.                ",
            ]
        )
        io_mocker.expect_mark()
        io_mocker.expect_screen(
            [
                "Foo.                ",
            ]
        )
        io_mocker.expect_mark()
        io_mocker.expect_screen(
            [
                "Foo.                ",
            ]
        )
        io_mocker.expect_mark()
        io_mocker.expect_screen(
            [
                "Foo.                ",
            ]
        )

        with io_mocker.mock():
            yuio.io.info("Foo.")
            io_mocker.mark()
            with yuio.io.SuspendOutput():
                task = yuio.io.Task("Task")
                io_mocker.mark()
                task.done()
                io_mocker.mark()

    def test_task_start_before_suspended(self, io_mocker: IOMocker):
        io_mocker.expect_screen(
            [
                "Foo.                ",
                "⣿ Task              ",
            ]
        )
        io_mocker.expect_mark()
        io_mocker.expect_screen(
            [
                "Foo.                ",
            ]
        )
        io_mocker.expect_mark()
        io_mocker.expect_screen(
            [
                "Foo.                ",
                "⣿ Task              ",
            ]
        )
        io_mocker.expect_mark()
        io_mocker.expect_screen(
            [
                "Foo.                ",
            ]
        )

        with io_mocker.mock():
            yuio.io.info("Foo.")
            task = yuio.io.Task("Task")
            io_mocker.mark()
            with yuio.io.SuspendOutput():
                io_mocker.mark()
            io_mocker.mark()
            task.done()

    def test_task_finish_while_suspended(self, io_mocker: IOMocker):
        io_mocker.expect_screen(
            [
                "Foo.                ",
                "⣿ Task              ",
            ]
        )
        io_mocker.expect_mark()
        io_mocker.expect_screen(
            [
                "Foo.                ",
            ]
        )
        io_mocker.expect_mark()
        io_mocker.expect_screen(
            [
                "Foo.                ",
            ]
        )
        io_mocker.expect_mark()
        io_mocker.expect_screen(
            [
                "Foo.                ",
            ]
        )

        with io_mocker.mock():
            yuio.io.info("Foo.")
            task = yuio.io.Task("Task")
            io_mocker.mark()
            with yuio.io.SuspendOutput():
                io_mocker.mark()
                task.done()
                io_mocker.mark()


def _wrap_the_standard_streams(
    theme: yuio.theme.Theme,
    monkeypatch: pytest.MonkeyPatch,
    *,
    device: int | None = None,
) -> tuple[io.StringIO, io.StringIO]:
    # Reassigned in the test body: pytest reinstalls capture between setup and call.
    stdout, stderr = _MockedOStream(device=device), _MockedOStream(device=device)
    monkeypatch.setattr("sys.stdout", stdout)
    monkeypatch.setattr("sys.stderr", stderr)
    # Colour, so tasks are drawn and writes have to step around them.
    yuio.io.setup(theme=theme, color=True)
    # Nothing drawn yet, so switching the refresh thread off keeps redraws on this
    # thread.
    monkeypatch.setattr(yuio.io._display(), "_enable_bg_updates", False)
    return stdout, stderr


@pytest.mark.usefixtures("fresh_output_layer")
class TestWrappedStreamsResolveToTheirDestination:
    def test_a_message_over_wrapped_stderr_is_held_by_a_suspension(
        self, theme: yuio.theme.Theme, monkeypatch: pytest.MonkeyPatch
    ):
        _, stderr = _wrap_the_standard_streams(theme, monkeypatch)
        channel = yuio.io.MessageChannel(yuio.term.get_term_from_stream(sys.stderr))

        with yuio.io.SuspendOutput():
            channel.info("meow")

            assert "meow" not in stderr.getvalue()

        assert "meow" in stderr.getvalue()

    def test_the_bypass_channel_writes_past_the_pause(
        self, theme: yuio.theme.Theme, monkeypatch: pytest.MonkeyPatch
    ):
        _, stderr = _wrap_the_standard_streams(theme, monkeypatch)

        with yuio.io.SuspendOutput() as o:
            o.stderr.info("meow")

            assert "meow" in stderr.getvalue()

    def test_a_message_over_wrapped_stdout_is_held_by_a_suspension(
        self, theme: yuio.theme.Theme, monkeypatch: pytest.MonkeyPatch, term_device: int
    ):
        # `prog >log 2>&1`: both standard streams are one place.
        stdout, _ = _wrap_the_standard_streams(theme, monkeypatch, device=term_device)
        channel = yuio.io.MessageChannel(yuio.term.get_term_from_stream(sys.stdout))

        with yuio.io.SuspendOutput():
            channel.info("meow")

            assert "meow" not in stdout.getvalue()

        assert "meow" in stdout.getvalue()

    def test_a_message_over_the_wrapped_standard_error_clears_progress_first(
        self, theme: yuio.theme.Theme, monkeypatch: pytest.MonkeyPatch
    ):
        _, stderr = _wrap_the_standard_streams(theme, monkeypatch)
        channel = yuio.io.MessageChannel(yuio.term.get_term_from_stream(sys.stderr))

        with yuio.io.Task("Task"):
            stderr.truncate(0)
            stderr.seek(0)

            channel.info("meow")

            assert stderr.getvalue().startswith("\x1b[1A\x1b[J")
            assert "meow" in stderr.getvalue()


class TestProgressClearing:
    def test_a_message_to_another_destination_leaves_progress_alone(
        self, ostream: io.StringIO, stdout: io.StringIO
    ):
        with yuio.io.Task("Task"):
            assert "Task" in ostream.getvalue()
            ostream.truncate(0)
            ostream.seek(0)

            yuio.io.stdout.info("meow")

            assert ostream.getvalue() == ""

        assert "meow" in stdout.getvalue()

    def test_a_caller_channel_on_the_same_stream_writes_over_progress(
        self, term: yuio.term.Term, ostream: io.StringIO
    ):
        channel = yuio.io.MessageChannel(term=term)

        with yuio.io.Task("Task"):
            ostream.truncate(0)
            ostream.seek(0)

            channel.info("meow")

            assert not ostream.getvalue().startswith("\x1b[1A\x1b[J")
            assert "meow" in ostream.getvalue()

    def test_a_caller_channel_elsewhere_leaves_progress_alone(
        self, ostream: io.StringIO
    ):
        elsewhere = _MockedOStream()
        channel = yuio.io.MessageChannel(yuio.term.get_term_from_stream(elsewhere))

        with yuio.io.Task("Task"):
            ostream.truncate(0)
            ostream.seek(0)

            channel.info("meow")

            assert ostream.getvalue() == ""

        assert "meow" in elsewhere.getvalue()

    def test_a_prompt_on_another_terminal_leaves_progress_alone(
        self, ostream: io.StringIO
    ):
        elsewhere = _MockedOStream()
        channel = yuio.io._StdChannel(
            yuio.term.get_interactive_term_from_streams(elsewhere, _MockedIStream()),
            on_display=True,
            bypass_suspension=True,
        )

        with yuio.io.Task("Task"):
            ostream.truncate(0)
            ostream.seek(0)

            channel.info("meow")

            assert ostream.getvalue() == ""

        assert "meow" in elsewhere.getvalue()


class _Progress(_t.NamedTuple):
    destination: yuio.io._Display
    clock: _FrozenClock
    renders: _t.Callable[[], int]


class TestProgressFollowsDefaultChannel:
    @pytest.fixture
    def progress(
        self, install_output: InstallOutput, monkeypatch: pytest.MonkeyPatch
    ) -> _t.Callable[..., _Progress]:
        # A default channel, with a frozen clock and a count of its renders.
        def start(term: yuio.term.Term | None = None, **kwargs: _t.Any) -> _Progress:
            destination = install_output(term, **kwargs).display
            # Settle the themes, which replaces the render context, before the
            # counter goes on it.
            yuio.io._state().adapted_themes()
            clock = _FrozenClock(monkeypatch)
            renders = _count_renders(destination, monkeypatch)
            return _Progress(destination, clock, renders)

        return start

    @staticmethod
    def _redirected_stream() -> io.StringIO:
        # Not a tty, unlike every other stream in play.
        return io.StringIO()

    def test_progress_renders_when_the_default_channels_stream_is_a_terminal(
        self,
        ostream: io.StringIO,
        stdout: io.StringIO,
        stderr: io.StringIO,
        progress: _t.Callable[..., _Progress],
    ):
        renders = progress(color=True).renders

        with yuio.io.Task("Fetching"):
            yuio.io.info("meow")

        assert renders() > 0
        assert "Fetching" in stderr.getvalue()
        assert stdout.getvalue() == ""
        assert ostream.getvalue() == ""

    def test_progress_stays_off_the_process_streams_when_the_channel_moves(
        self,
        term: yuio.term.Term,
        ostream: io.StringIO,
        stdout: io.StringIO,
        stderr: io.StringIO,
        progress: _t.Callable[..., _Progress],
    ):
        renders = progress(term).renders

        with yuio.io.Task("Fetching"):
            yuio.io.info("meow")

        assert renders() > 0
        assert "Fetching" in ostream.getvalue()
        assert stderr.getvalue() == ""
        assert stdout.getvalue() == ""

    def test_progress_does_not_follow_a_channels_own_terminal(
        self, stderr: io.StringIO, install_output: InstallOutput
    ):
        install_output()
        elsewhere = _MockedOStream()
        channel = yuio.io.MessageChannel(term=yuio.term.get_term_from_stream(elsewhere))

        # The comment redraws progress after the foreign write.
        with yuio.io.Task("Fetching") as task:
            channel.info("meow")
            task.comment("still going")

        assert "meow" in elsewhere.getvalue()
        assert "Fetching" not in elsewhere.getvalue()
        assert "Fetching" in stderr.getvalue()

    def test_a_redirected_default_channel_stops_progress(
        self,
        ostream: io.StringIO,
        stdout: io.StringIO,
        progress: _t.Callable[..., _Progress],
    ):
        redirected = self._redirected_stream()
        renders = progress(stderr=redirected).renders

        with yuio.io.Task("Fetching"):
            pass

        assert renders() == 0
        assert "\x1b" not in redirected.getvalue()
        assert ostream.getvalue() == ""
        assert stdout.getvalue() == ""

    def test_forced_color_does_not_re_enable_progress(
        self,
        progress: _t.Callable[..., _Progress],
        monkeypatch: pytest.MonkeyPatch,
    ):
        redirected = self._redirected_stream()
        renders = progress(stderr=redirected, color=True).renders

        with yuio.io.Task("Fetching"):
            pass

        assert renders() == 0
        # Forced colour reaches the stream, so the gate is what stops progress.
        assert "\x1b[" in redirected.getvalue()

    @pytest.mark.parametrize(
        ("term_kwargs", "plain"),
        [
            ({"color_support": yuio.term.ColorSupport.NONE}, True),
            ({"ostream_is_tty": False}, False),
        ],
        ids=["colorless", "not-a-tty"],
    )
    def test_a_default_channel_that_cannot_draw_stops_progress(
        self,
        term_kwargs: dict[str, _t.Any],
        plain: bool,
        stderr: io.StringIO,
        istream: _t.TextIO,
        progress: _t.Callable[..., _Progress],
    ):
        # Only this one gate condition fails; every other holds.
        cannot_draw = yuio.term.InteractiveTerm(
            stderr,
            istream,
            **{
                "color_support": yuio.term.ColorSupport.ANSI_TRUE,
                "ostream_is_tty": True,
                "istream_is_tty": True,
                "is_same_device": True,
                "is_unicode": True,
                **term_kwargs,
            },
        )
        renders = progress(cannot_draw).renders

        with yuio.io.Task("Fetching"):
            pass

        assert renders() == 0
        assert "Fetching" in stderr.getvalue()
        if plain:
            assert "\x1b" not in stderr.getvalue()

    def test_background_updates_do_not_bypass_a_redirected_default_channel(
        self, progress: _t.Callable[..., _Progress]
    ):
        redirected = self._redirected_stream()
        destination, clock, renders = progress(
            stderr=redirected, enable_bg_updates=True
        )

        with yuio.io.Task("Fetching"):
            # Past the update rate, so the tick isn't rate-limited away.
            clock.advance_us(destination._update_rate_us)
            # A background tick and an immediate update from the calling thread.
            destination._show_tasks(
                deadline_ns=clock.now_ns + destination.TASK_RENDER_TIMEOUT_NS
            )
            destination._show_tasks(immediate_render=True)

        assert renders() == 0
        assert "\x1b" not in redirected.getvalue()

    def test_one_destination_owns_the_progress_machinery_for_every_write(
        self, install_output: InstallOutput
    ):
        destination = install_output(enable_bg_updates=True).display
        elsewhere = _MockedOStream()
        channel = yuio.io.MessageChannel(term=yuio.term.get_term_from_stream(elsewhere))

        with yuio.io.Task("Fetching"):
            yuio.io.info("meow")
            yuio.io.stdout.info("meow")
            channel.info("meow")

            assert destination.tasks_root._get_children()

        refreshers = [
            thread
            for thread in threading.enumerate()
            if thread.name == "yuio_io_task_refresh"
        ]
        assert refreshers == [destination._thread]

    def test_a_forced_prompt_reaches_the_terminal_without_progress(
        self,
        progress: _t.Callable[..., _Progress],
        term_device: int,
        monkeypatch: pytest.MonkeyPatch,
    ):
        tty_ostream = _MockedOStream(device=term_device)
        tty_istream = _MockedOStream("west\n", device=term_device)
        monkeypatch.setattr("yuio.term._TTY_OSTREAM", tty_ostream)
        monkeypatch.setattr("yuio.term._TTY_ISTREAM", tty_istream)
        redirected = self._redirected_stream()
        renders = progress(stderr=redirected).renders
        _pin_prompt_state(monkeypatch, PromptState.FORCED)

        with yuio.io.Task("Fetching"):
            answer = yuio.io.ask("Which region")

        assert answer == "west"
        assert "Which region" in tty_ostream.getvalue()
        assert "Which region" not in redirected.getvalue()
        assert renders() == 0


class TestLog:
    @pytest.fixture(autouse=True)
    def setup_logger(self):
        import logging

        self.logger = logging.getLogger("yuio.test.test_log")
        self.logger.setLevel(logging.DEBUG)
        handler = yuio.io.Handler()
        self.logger.addHandler(handler)

        yield

        self.logger.removeHandler(handler)

    def test_simple(self, ostream: io.StringIO):
        self.logger.debug("debug")
        self.logger.info("info")
        self.logger.warning("warning")
        self.logger.error("error")
        self.logger.critical("critical")

        value = ostream.getvalue()
        assert "yuio.test.test_log DEBUG debug" in value
        assert "yuio.test.test_log INFO info" in value
        assert "yuio.test.test_log WARNING warning" in value
        assert "yuio.test.test_log ERROR error" in value
        assert "yuio.test.test_log CRITICAL critical" in value

    def test_tb(self, ostream: io.StringIO):
        self.logger.debug("debug")
        try:
            raise RuntimeError("oh no!")
        except RuntimeError:
            self.logger.exception("something went wrong")

        value = ostream.getvalue()
        assert "something went wrong" in value
        assert "oh no!" in value

    def test_stack(self, ostream: io.StringIO):
        self.logger.info("hi there!", stack_info=True)

        value = ostream.getvalue()
        assert "hi there!" in value
        assert 'self.logger.info("hi there!", stack_info=True)' in value

    def test_colors(self, theme: yuio.theme.Theme, io_mocker: IOMocker):
        self.logger.handlers[0].setFormatter(
            yuio.io.Formatter(
                "%(name)s %(levelname)s %(add_data)d %(add_data_2)s %(colMessage)s",
                defaults={
                    "add_data": 10,
                    "add_data_2": "asd",
                },
            )
        )
        theme.add_rule("log", "yellow")
        theme.add_rule("log[level=info]", "cyan")
        theme.add_rule("log[level=info] field[name=add_data]", "red")
        theme.add_rule("log[level=info] field[name=name]", "green")
        theme.add_rule("log[level=info] field[name=levelname]", "blue")
        theme.add_rule("log[level=info] field[name=colMessage]", "magenta")

        io_mocker.expect_screen(
            [
                "yuio.test.test_log I",
                "NFO 10 asd msg arg  ",
                "yuio.test.test_log E",
                "RROR 10 asd m2 `arg`",
            ],
            [
                "ggggggggggggggggggcb",
                "bbbcrrcccccmmmmmmm  ",
                "yyyyyyyyyyyyyyyyyyyy",
                "yyyyyyyyyyyyyyyyYYYy",
            ],
        )

        with io_mocker.mock():
            self.logger.info("msg %s", "arg")
            self.logger.error(
                "m2 `%s`", yuio.io.WithBaseColor("arg", base_color="bold")
            )

    def test_a_level_no_selector_can_test_takes_the_level_less_rules(
        self, theme: yuio.theme.Theme, ostream: io.StringIO
    ):
        theme.add_rule("log field[name=levelname]", "red")
        theme.add_rule("log[level=info] field[name=levelname]", "green")
        self.logger.log(15, "custom")  # named "Level 15"
        assert "\x1b[;31mLevel 15" in ostream.getvalue()

    def test_a_number_field_takes_its_field_color(
        self, theme: yuio.theme.Theme, ostream: io.StringIO
    ):
        self.logger.handlers[0].setFormatter(
            yuio.io.Formatter("%(lineno)d %(colMessage)s")
        )
        theme.add_rule("log field[name=lineno]", "yellow")
        self.logger.info("x")
        assert re.search(r"\x1b\[;33m\d+", ostream.getvalue())

    def test_the_arguments_of_col_message_render_inside_its_field(
        self, theme: yuio.theme.Theme, ostream: io.StringIO
    ):
        self.logger.handlers[0].setFormatter(yuio.io.Formatter("%(colMessage)s"))
        theme.add_rule("field[name=colMessage] doc", "red")
        self.logger.info("a %s", yuio.string.Md("e"))
        assert "a \x1b[;31me\x1b[m" in ostream.getvalue()

    def test_a_record_on_a_file_stderr_is_not_held_by_a_pause(
        self, install_output: InstallOutput
    ):
        log = io.StringIO()
        install_output(yuio.term.InteractiveTerm(log, _MockedIStream()), stderr=log)

        with yuio.io.SuspendOutput():
            self.logger.info("during the pause")
            assert "during the pause" in log.getvalue()

    def test_a_record_on_the_task_terminal_is_held_by_a_pause(
        self, ostream: io.StringIO
    ):
        with yuio.io.SuspendOutput():
            self.logger.info("during the pause")
            assert "during the pause" not in ostream.getvalue()
        assert "during the pause" in ostream.getvalue()

    @pytest.mark.usefixtures("fresh_output_layer")
    def test_a_record_that_is_the_first_call_renders_with_the_adapted_theme(
        self, monkeypatch: pytest.MonkeyPatch
    ):
        stderr = _MockedOStream()
        monkeypatch.setattr("sys.stderr", stderr)
        monkeypatch.setattr("sys.stdout", _MockedOStream())
        monkeypatch.setattr("sys.stdin", io.StringIO())
        seen: list[object] = []

        class Marking(yuio.theme.Theme):
            rules = {"log[level=info]": yuio.color.Color.FORE_RED}

            def for_term(self, term, palette, /):
                theme = super().for_term(term, palette)
                theme.add_rule("log[level=info]", yuio.color.Color.FORE_GREEN)
                seen.append(theme)
                return theme

        # The state a first touch builds, but with a theme and colours.
        monkeypatch.setattr(
            "yuio.io._STATE",
            yuio.io._IoState.from_std_streams(
                theme=Marking(), color=yuio.term.ColorSupport.ANSI, interactive=None
            ),
        )

        self.logger.info("first")

        assert seen, "for_term ran"
        assert "\x1b[;32m" in stderr.getvalue()


class TestLogTask:
    @pytest.fixture
    def width(self) -> int:
        return 40

    def test_renders_header_only(self, io_mocker: IOMocker):
        """An idle LogTask renders only the task header (no pane)."""
        io_mocker.expect_screen(
            [
                "⣿ Working                               ",
            ]
        )
        io_mocker.expect_mark()
        io_mocker.expect_screen([])

        with io_mocker.mock():
            with yuio.io.LogTask("Working"):
                io_mocker.mark()

    def test_renders_pane_below_header(self, io_mocker: IOMocker):
        """Log lines render beneath the header, each prefixed by the pane decoration."""
        io_mocker.expect_screen(
            [
                "⣿ Working                               ",
                " │  step 1                              ",
                " │  step 2                              ",
            ]
        )
        io_mocker.expect_mark()
        io_mocker.expect_screen([])

        with io_mocker.mock():
            with yuio.io.LogTask("Working") as t:
                t.channel.info("step 1")
                t.channel.info("step 2")
                io_mocker.mark()

    def test_the_pane_formats_against_its_destination(
        self, io_mocker: IOMocker, term: yuio.term.Term
    ):
        io_mocker.expect_screen(
            [
                "⣿ Working                               ",
                " │  a line that wraps at the            ",
                " │  destination's width                 ",
            ]
        )
        io_mocker.expect_mark()
        io_mocker.expect_screen([])

        with io_mocker.mock():
            with yuio.io.LogTask("Working") as t:
                assert t.channel.term is term
                t.channel.info("a line that wraps at the destination's width")
                io_mocker.mark()

    def test_pane_evicts_oldest_visually(self, io_mocker: IOMocker):
        """With ``max_lines=2``, the third entry pushes the oldest off the pane."""
        io_mocker.expect_screen(
            [
                "⣿ Working                               ",
                " │  b                                   ",
                " │  c                                   ",
            ]
        )
        io_mocker.expect_mark()
        io_mocker.expect_screen([])

        with io_mocker.mock():
            with yuio.io.LogTask("Working", max_lines=2) as t:
                t.channel.info("a")
                t.channel.info("b")
                t.channel.info("c")
                io_mocker.mark()

    def test_multiline_message_renders_per_line(self, io_mocker: IOMocker):
        """A newline-separated message renders as multiple pane entries."""
        io_mocker.expect_screen(
            [
                "⣿ Working                               ",
                " │  alpha                               ",
                " │  beta                                ",
                " │  gamma                               ",
            ]
        )
        io_mocker.expect_mark()
        io_mocker.expect_screen([])

        with io_mocker.mock():
            with yuio.io.LogTask("Working", max_lines=5) as t:
                t.channel.info("alpha\nbeta\ngamma")
                io_mocker.mark()

    def test_long_message_wraps_within_pane(self, io_mocker: IOMocker):
        """A message wider than the pane wraps onto continuation lines."""
        io_mocker.expect_screen(
            [
                "⣿ Working                               ",
                " │  this is a very long line that wraps ",
                " │  across multiple lines               ",
            ]
        )
        io_mocker.expect_mark()
        io_mocker.expect_screen([])

        with io_mocker.mock():
            with yuio.io.LogTask("Working", max_lines=5) as t:
                t.channel.info(
                    "this is a very long line that wraps across multiple lines"
                )
                io_mocker.mark()

    def test_subtask_pane_indents_under_parent(self, io_mocker: IOMocker):
        """A LogTask nested under a parent task indents its pane with the tree."""
        io_mocker.expect_screen(
            [
                "⣿ Outer                                 ",
                "  ⣿ Inner                               ",
                "   │  aaaa bbbb cccc dddd eeee ffff     ",
                "   │  ggggg                             ",
            ]
        )
        io_mocker.expect_mark()
        io_mocker.expect_screen([])

        with io_mocker.mock():
            with yuio.io.Task("Outer") as outer:
                with yuio.io.LogTask("Inner", parent=outer) as inner:
                    # Fits the terminal's width but not the pane's.
                    inner.channel.info("aaaa bbbb cccc dddd eeee ffff ggggg")
                    io_mocker.mark()

    def test_info_lands_in_pane(self, io_mocker: IOMocker):
        """Calling .channel.info() on a LogTask routes the message into its widget."""
        with io_mocker.mock():
            with yuio.io.LogTask("Working") as t:
                t.channel.info("step 1")
                t.channel.info("step 2")
                # Inspect the widget directly -- the pane has two entries.
                assert len(t._yuio_internal__widget._log_lines) == 2

    def test_warning_uses_warning_tag(self, io_mocker: IOMocker):
        """channel.warning() opens the warning tag's scope; line is rendered."""
        with io_mocker.mock():
            with yuio.io.LogTask("Working") as t:
                t.channel.warning("uh oh")
                # Get the rendered text - check that we have one line.
                assert len(t._yuio_internal__widget._log_lines) == 1
                # The line should contain the message text.
                rendered = str(t._yuio_internal__widget._log_lines[-1])
                assert "uh oh" in rendered

    def test_default_max_lines_matches_widget(self, io_mocker: IOMocker):
        """A LogTask without an explicit max_lines keeps the widget default (5)."""
        t = yuio.io.LogTask("Working", persistent=True)
        for i in range(7):
            t._yuio_internal__widget.append_log_line(
                yuio.string.ColorizedString(f"l{i}")
            )
        assert len(t._yuio_internal__widget._log_lines) == 5

    def test_ring_buffer_limits(self, io_mocker: IOMocker):
        """LogTask's ring buffer respects max_lines."""
        with io_mocker.mock():
            with yuio.io.LogTask("Working", max_lines=2) as t:
                t.channel.info("a")
                t.channel.info("b")
                t.channel.info("c")
                assert len(t._yuio_internal__widget._log_lines) == 2

    def test_multiline_message_split(self, io_mocker: IOMocker):
        """A multi-line message splits into multiple entries."""
        with io_mocker.mock():
            with yuio.io.LogTask("Working", max_lines=10) as t:
                t.channel.info("line a\nline b\nline c")
                # Should produce at least 3 entries (one per line).
                # The wrap pipeline may also wrap long lines, but for short
                # 3-line input we expect exactly 3 (or potentially more if
                # the wrap pipeline added something).
                assert len(t._yuio_internal__widget._log_lines) >= 3

    def test_status_setter_no_arg_error(self, io_mocker: IOMocker):
        """task.error() with no args sets status to ERROR (Task-method behavior)."""
        with io_mocker.mock():
            # Keep the widget around after error() so we can inspect status.
            t = yuio.io.LogTask("Working", persistent=True)
            t.error()
            assert t._yuio_internal__widget.status == yuio.widget.Task.Status.ERROR

    def test_message_error_with_arg(self, io_mocker: IOMocker):
        """task.channel.error(msg) logs the message (MessageChannel-method behavior)."""
        with io_mocker.mock():
            with yuio.io.LogTask("Working") as t:
                initial_status = t._yuio_internal__widget.status
                t.channel.error("oops")
                # After channel.error("oops"), status should NOT be ERROR.
                assert t._yuio_internal__widget.status == initial_status
                # Message should be in the pane.
                assert len(t._yuio_internal__widget._log_lines) == 1
                assert "oops" in str(t._yuio_internal__widget._log_lines[-1])

    def test_plain_mode_falls_back_to_super_print(
        self, monkeypatch: pytest.MonkeyPatch, ostream: io.StringIO
    ):
        """When widgets aren't displayed, channel messages still reach output.

        In plain-mode environments (CI, redirected shells) the channel's
        ``_print`` must delegate to ``MessageChannel._print`` instead of
        dropping the message.
        """

        monkeypatch.setattr(
            yuio.io.TaskBase, "_widgets_are_displayed", lambda self: False
        )

        t = yuio.io.LogTask("Working", persistent=True)
        assert t._widgets_are_displayed() is False

        t.channel.info("hello-from-plain-mode")

        # Not routed into the pane, but emitted through the regular pipeline.
        assert len(t._yuio_internal__widget._log_lines) == 0
        assert "hello-from-plain-mode" in ostream.getvalue()

    def test_plain_mode_delegates_without_holding_the_output_lock(
        self, monkeypatch: pytest.MonkeyPatch, ostream: io.StringIO
    ):
        monkeypatch.setattr(
            yuio.io.TaskBase, "_widgets_are_displayed", lambda self: False
        )
        held: list[bool] = []
        t = yuio.io.LogTask("Working", persistent=True)
        delegate = t.channel._channel
        monkeypatch.setattr(
            type(delegate),
            "_print",
            lambda *args, **kwargs: held.append(yuio.io._IO_LOCK._is_owned()),
        )

        t.channel.info("hello-from-plain-mode")

        assert held == [False]


class TestTaskScopes:
    @pytest.fixture
    def width(self) -> int:
        return 40

    @pytest.fixture
    def theme(self, theme: yuio.theme.Theme) -> yuio.theme.Theme:
        theme.add_rule(
            "task > pane", [yuio.color.Color.FORE_GREEN, yuio.theme.MARKER("| ")]
        )
        theme.add_rule("task > pane > marker", yuio.color.Color.FORE_BLUE)
        theme.add_rule("task > more", yuio.color.Color.FORE_RED)
        return theme

    def test_a_pane_line_has_the_pane_marker_and_color(self, io_mocker: IOMocker):
        io_mocker.expect_screen(
            ["⣿ Working" + " " * 31, "| step" + " " * 34],
            [" " * 40, "bbcccc" + " " * 34],
        )
        io_mocker.expect_mark()
        with io_mocker.mock():
            with yuio.io.LogTask("Working") as t:
                t.channel.info("step")
                io_mocker.mark()

    @pytest.mark.parametrize("height", [1])
    def test_the_hidden_tasks_row_has_the_color_of_task_more(self, io_mocker: IOMocker):
        io_mocker.expect_screen(["+3 more" + " " * 33], ["rrrrrrr" + " " * 33])
        io_mocker.expect_mark()
        with io_mocker.mock():
            for msg in ("T1", "T2", "T3"):
                yuio.io.Task(msg, parent=None)
            io_mocker.mark()

    @pytest.mark.parametrize("height", [2])
    def test_a_hidden_tasks_row_above_a_shown_task_has_the_color_of_task_more(
        self, io_mocker: IOMocker
    ):
        io_mocker.expect_screen(
            ["+2 more" + " " * 33, "⣿ T3" + " " * 36],
            ["rrrrrrr" + " " * 33, " " * 40],
        )
        io_mocker.expect_mark()
        with io_mocker.mock():
            for msg in ("T1", "T2", "T3"):
                yuio.io.Task(msg, parent=None)
            io_mocker.mark()

    @pytest.mark.parametrize("height", [2])
    def test_two_hidden_tasks_rows_in_a_row_have_the_color_of_task_more(
        self, io_mocker: IOMocker
    ):
        # `Ac` hides first and `A` joins it; `B` can't join a deeper hole.
        io_mocker.expect_screen(
            ["+2 more" + " " * 33, "+2 more" + " " * 33],
            ["rrrrrrr" + " " * 33, "rrrrrrr" + " " * 33],
        )
        io_mocker.expect_mark()
        with io_mocker.mock():
            a = yuio.io.Task("A", parent=None)
            yuio.io.Task("Ac", parent=a)
            yuio.io.Task("B", parent=None)
            yuio.io.Task("C", parent=None)
            io_mocker.mark()

    def test_a_pane_out_of_view_colors_the_newline_and_the_traceback(
        self, monkeypatch: pytest.MonkeyPatch, ostream: io.StringIO
    ):
        monkeypatch.setattr(
            yuio.io.TaskBase, "_widgets_are_displayed", lambda self: False
        )
        t = yuio.io.LogTask("Working", persistent=True)
        try:
            raise RuntimeError("boom")
        except RuntimeError:
            t.channel.error_with_tb("failed")
        out = ostream.getvalue()
        msg = out[out.index("\x1b[;34m| ") :]
        assert msg.startswith(
            "\x1b[;34m| \x1b[;31mfailed\x1b[;32m\n"
            "  Traceback (most recent call last):\n"
        )
        before_last_line = msg[: msg.index("RuntimeError: boom")]
        last_color = before_last_line[before_last_line.rindex("\x1b[") :]
        assert last_color.startswith("\x1b[;32m")

    @pytest.mark.parametrize(
        ("tag", "bold"), [("info", False), ("success", True), ("failure", True)]
    )
    def test_markers_inside_the_pane_keep_their_own_color(self, tag: str, bold: bool):
        ctx = yuio.string.ReprContext.make_dummy(theme=yuio.theme.DefaultTheme())
        with contextlib.ExitStack() as stack:
            for name, attrs in [
                ("task", {}),
                ("pane", {}),
                ("msg", {"tag": tag}),
                ("doc", {}),
                ("list", {}),
                ("item", {}),
            ]:
                stack.enter_context(ctx.scope(name, **attrs))
            color = ctx.get_color("marker")
        assert color.fore == yuio.color.Color.FORE_NORMAL_DIM.fore
        assert color.dim
        assert bool(color.bold) is bold


class TestCurrentTask:
    def test_no_active_task(self):
        assert yuio.io.current_task() is None

    def test_single_task(self):
        with yuio.io.Task("outer") as t:
            assert yuio.io.current_task() is t
        assert yuio.io.current_task() is None

    def test_nested_tasks(self):
        with yuio.io.Task("outer") as outer:
            assert yuio.io.current_task() is outer
            with yuio.io.Task("inner") as inner:
                assert yuio.io.current_task() is inner
                with yuio.io.Task("innermost") as innermost:
                    assert yuio.io.current_task() is innermost
                assert yuio.io.current_task() is inner
            assert yuio.io.current_task() is outer
        assert yuio.io.current_task() is None

    def test_sibling_tasks(self):
        with yuio.io.Task("a") as a:
            assert yuio.io.current_task() is a
        assert yuio.io.current_task() is None

        with yuio.io.Task("b") as b:
            assert yuio.io.current_task() is b
        assert yuio.io.current_task() is None

    def test_exception_resets_var(self):
        with pytest.raises(RuntimeError, match="boom"):
            with yuio.io.Task("oops"):
                assert yuio.io.current_task() is not None
                raise RuntimeError("boom")
        assert yuio.io.current_task() is None

    def test_asyncio_tasks_isolated(self):
        # Each asyncio task gets its own copy of contextvars,
        # so two concurrent tasks see their own `current_task()`.
        seen: dict[int, yuio.io.TaskBase | None] = {}
        barrier = asyncio.Event()

        async def worker(i: int):
            with yuio.io.Task(f"worker-{i}") as t:
                # Wait for both tasks to enter so contexts genuinely overlap.
                if i == 0:
                    barrier.set()
                else:
                    await barrier.wait()
                # Yield control back to the loop, ensuring interleaving.
                await asyncio.sleep(0)
                seen[i] = yuio.io.current_task()
                assert yuio.io.current_task() is t

        async def driver():
            assert yuio.io.current_task() is None
            await asyncio.gather(worker(0), worker(1))
            # Parent's current_task() is unaffected by what workers did.
            assert yuio.io.current_task() is None

        asyncio.run(driver())

        assert seen[0] is not None
        assert seen[1] is not None
        assert seen[0] is not seen[1]


class TestCopyCurrentContext:
    def test_propagates_current_task(self):
        with yuio.io.Task("outer") as outer:
            with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
                fn = yuio.io.copy_current_context(yuio.io.current_task)
                fut = pool.submit(fn)
                assert fut.result() is outer

    def test_capture_at_wrap_time(self):
        # The context is captured when copy_current_context() is called,
        # not when the wrapper is invoked. Submitting from two different
        # active tasks must yield two different results.
        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
            with yuio.io.Task("A") as a:
                fn_a = yuio.io.copy_current_context(yuio.io.current_task)
            with yuio.io.Task("B") as b:
                fn_b = yuio.io.copy_current_context(yuio.io.current_task)
            # By the time we submit, both A and B are out of scope on this
            # thread, but the captured contexts still pin them.
            assert yuio.io.current_task() is None
            fut_a = pool.submit(fn_a)
            fut_b = pool.submit(fn_b)
            assert fut_a.result() is a
            assert fut_b.result() is b

    def test_nested_captures_innermost(self):
        with yuio.io.Task("outer") as outer:
            with yuio.io.Task("inner") as inner:
                with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
                    fn = yuio.io.copy_current_context(yuio.io.current_task)
                    fut = pool.submit(fn)
                    assert fut.result() is inner
            # After inner exits, capturing reflects outer.
            with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
                fn = yuio.io.copy_current_context(yuio.io.current_task)
                fut = pool.submit(fn)
                assert fut.result() is outer


class TestTaskAsync:
    def test_task_inside_coroutine(self):
        async def main():
            with yuio.io.Task("async-task") as t:
                assert yuio.io.current_task() is t
            assert yuio.io.current_task() is None

        asyncio.run(main())

    def test_async_gather_isolates_context(self):
        # asyncio propagates contextvars to spawned tasks for free,
        # so workers see their own `current_task()` without a helper.
        seen = []

        async def worker(i: int):
            with yuio.io.Task(f"w{i}") as t:
                await asyncio.sleep(0)
                seen.append((i, yuio.io.current_task()))
                assert yuio.io.current_task() is t

        async def main():
            await asyncio.gather(*(worker(i) for i in range(4)))

        asyncio.run(main())

        assert len(seen) == 4
        tasks = {t for _, t in seen}
        assert len(tasks) == 4

    def test_async_exception_resets(self):
        async def main():
            with pytest.raises(RuntimeError, match="nope"):
                with yuio.io.Task("oops"):
                    assert yuio.io.current_task() is not None
                    raise RuntimeError("nope")
            assert yuio.io.current_task() is None

        asyncio.run(main())


class _FakeClock:
    """Drives :func:`time.monotonic` and :func:`time.sleep` deterministically.

    ``advance(t)`` simulates `t` seconds of work without sleeping.
    Patched :func:`time.sleep` calls advance the same clock, so the
    code under test sees consistent wall-clock progression.
    """

    def __init__(self):
        self.now = 0.0
        self.sleeps: list[float] = []

    def monotonic(self) -> float:
        return self.now

    def sleep(self, d: float) -> None:
        if d > 0:
            self.sleeps.append(d)
            self.now += d

    def advance(self, d: float) -> None:
        self.now += d


def _install_fake_clock(monkeypatch: pytest.MonkeyPatch) -> _FakeClock:
    clock = _FakeClock()
    monkeypatch.setattr("yuio.io.time.monotonic", clock.monotonic)
    monkeypatch.setattr("yuio.io.time.sleep", clock.sleep)
    return clock


def _install_fake_async_clock(monkeypatch: pytest.MonkeyPatch) -> _FakeClock:
    clock = _FakeClock()
    monkeypatch.setattr("yuio.io.time.monotonic", clock.monotonic)

    async def fake_async_sleep(d: float) -> None:
        clock.sleep(d)

    monkeypatch.setattr("yuio.io.asyncio.sleep", fake_async_sleep)
    return clock


def _approx_seconds(td: datetime.timedelta) -> float:
    return td.total_seconds()


class TestIterTime:
    def test_basic(self, monkeypatch: pytest.MonkeyPatch):
        _install_fake_clock(monkeypatch)

        with yuio.io.Task("task") as task:
            yielded = [td for td in task.iter_time(0.3, interval=0.1)]

        assert [round(_approx_seconds(v), 6) for v in yielded] == [0.1, 0.2, 0.3]

    def test_progress_reported(self, monkeypatch: pytest.MonkeyPatch):
        _install_fake_clock(monkeypatch)

        # We snapshot the widget's internal progress fraction at each yield.
        progress_seen: list[float | None] = []
        with yuio.io.Task("task") as task:
            for _ in task.iter_time(0.3, interval=0.1):
                progress_seen.append(task._yuio_internal__widget._progress)

        # Three ticks at 0.1, 0.2, 0.3 against total 0.3 -> 1/3, 2/3, 1.0.
        assert progress_seen == pytest.approx([1 / 3, 2 / 3, 1.0])

    def test_drift_correction(self, monkeypatch: pytest.MonkeyPatch):
        clock = _install_fake_clock(monkeypatch)

        yielded: list[float] = []
        wall_at_yield: list[float] = []
        with yuio.io.Task("task") as task:
            for v in task.iter_time(0.3, interval=0.1):
                wall_at_yield.append(clock.now)
                # Simulate slow body that's still faster than interval.
                clock.advance(0.02)
                yielded.append(round(_approx_seconds(v), 6))

        # Three ticks aligned to wall clock: each yield happens at exactly
        # the tick boundary, not at boundary + N * body_time.
        assert yielded == [0.1, 0.2, 0.3]
        assert wall_at_yield == pytest.approx([0.1, 0.2, 0.3])
        # Without drift correction the total wall would be
        # duration + N * body_time = 0.3 + 3*0.02 = 0.36. With it, the
        # only "extra" time is the body call after the final yield.
        assert clock.now == pytest.approx(0.32)

    def test_clamping(self, monkeypatch: pytest.MonkeyPatch):
        clock = _install_fake_clock(monkeypatch)

        yielded: list[float] = []
        with yuio.io.Task("task") as task:
            for v in task.iter_time(0.3, interval=0.1):
                clock.advance(0.013)  # Body jitter.
                yielded.append(_approx_seconds(v))

        # All yielded values should be exact tick boundaries or the final
        # clamp at duration. None of them should be `0.1 + jitter` etc.
        for v in yielded:
            # Allow tiny float artefacts.
            assert any(abs(v - target) < 1e-9 for target in (0.1, 0.2, 0.3)), (
                f"{v} is not a clean tick"
            )

    def test_slow_body_skips(self, monkeypatch: pytest.MonkeyPatch):
        clock = _install_fake_clock(monkeypatch)

        yielded: list[float] = []
        with yuio.io.Task("task") as task:
            for v in task.iter_time(0.5, interval=0.1):
                clock.advance(0.25)  # Slow body eats 2.5 ticks per iter.
                yielded.append(round(_approx_seconds(v), 6))

        # First yield: at t=0.1 (no body run yet, just normal sleep).
        # After yield, body runs 0.25s -> wall t=0.35. Next tick: ceil(0.35/0.1)=4
        # -> target 0.4. Yields [0.1, 0.4]. After body, wall=0.65. Next
        # ceil(0.65/0.1)=7 -> target 0.7, but clamped to 0.5 -> yields 0.5
        # and exits.
        assert yielded == [0.1, 0.4, 0.5]
        # Critically: never more than duration/interval = 5 yields.
        assert len(yielded) <= 5

    def test_final_tick_clamped(self, monkeypatch: pytest.MonkeyPatch):
        _install_fake_clock(monkeypatch)

        yielded: list[float] = []
        with yuio.io.Task("task") as task:
            for v in task.iter_time(0.35, interval=0.1):
                yielded.append(round(_approx_seconds(v), 6))

        assert yielded == [0.1, 0.2, 0.3, 0.35]

    def test_break_early(self, monkeypatch: pytest.MonkeyPatch):
        clock = _install_fake_clock(monkeypatch)

        with yuio.io.Task("task") as task:
            for v in task.iter_time(10.0, interval=0.1):
                break
        # Only one sleep should have been issued (the first tick).
        assert clock.sleeps == [0.1]
        # Task should have exited cleanly with DONE status.
        assert task._yuio_internal__widget.status == yuio.widget.Task.Status.DONE

    def test_duration_zero(self, monkeypatch: pytest.MonkeyPatch):
        clock = _install_fake_clock(monkeypatch)

        with yuio.io.Task("task") as task:
            yielded = list(task.iter_time(0, interval=0.1))

        assert yielded == []
        assert clock.sleeps == []

    def test_accepts_timedelta(self, monkeypatch: pytest.MonkeyPatch):
        _install_fake_clock(monkeypatch)

        with yuio.io.Task("task") as task:
            yielded = list(
                task.iter_time(
                    datetime.timedelta(seconds=0.3),
                    interval=datetime.timedelta(milliseconds=100),
                )
            )

        assert [round(_approx_seconds(v), 6) for v in yielded] == [0.1, 0.2, 0.3]

    def test_invalid_interval_zero(self, monkeypatch: pytest.MonkeyPatch):
        _install_fake_clock(monkeypatch)

        with yuio.io.Task("task") as task:
            with pytest.raises(ValueError, match="interval must be positive"):
                next(iter(task.iter_time(1.0, interval=0)))

    def test_invalid_interval_negative(self, monkeypatch: pytest.MonkeyPatch):
        _install_fake_clock(monkeypatch)

        with yuio.io.Task("task") as task:
            with pytest.raises(ValueError, match="interval must be positive"):
                next(iter(task.iter_time(1.0, interval=-0.1)))

    def test_current_task(self, monkeypatch: pytest.MonkeyPatch):
        _install_fake_clock(monkeypatch)

        seen: list[yuio.io.TaskBase | None] = []
        with yuio.io.Task("task") as task:
            for _ in task.iter_time(0.2, interval=0.1):
                seen.append(yuio.io.current_task())

        assert all(s is task for s in seen)
        assert len(seen) == 2


class TestAsyncIterTime:
    def _run(self, coro):
        return asyncio.run(coro)

    def test_basic(self, monkeypatch: pytest.MonkeyPatch):
        _install_fake_async_clock(monkeypatch)

        async def main():
            yielded = []
            with yuio.io.Task("task") as task:
                async for v in task.async_iter_time(0.3, interval=0.1):
                    yielded.append(round(_approx_seconds(v), 6))
            return yielded

        assert self._run(main()) == [0.1, 0.2, 0.3]

    def test_drift_correction(self, monkeypatch: pytest.MonkeyPatch):
        clock = _install_fake_async_clock(monkeypatch)
        wall_at_yield: list[float] = []

        async def main():
            yielded = []
            with yuio.io.Task("task") as task:
                async for v in task.async_iter_time(0.3, interval=0.1):
                    wall_at_yield.append(clock.now)
                    clock.advance(0.02)
                    yielded.append(round(_approx_seconds(v), 6))
            return yielded

        assert self._run(main()) == [0.1, 0.2, 0.3]
        assert wall_at_yield == pytest.approx([0.1, 0.2, 0.3])
        assert clock.now == pytest.approx(0.32)

    def test_slow_body_skips(self, monkeypatch: pytest.MonkeyPatch):
        clock = _install_fake_async_clock(monkeypatch)

        async def main():
            yielded = []
            with yuio.io.Task("task") as task:
                async for v in task.async_iter_time(0.5, interval=0.1):
                    clock.advance(0.25)
                    yielded.append(round(_approx_seconds(v), 6))
            return yielded

        assert self._run(main()) == [0.1, 0.4, 0.5]

    def test_final_tick_clamped(self, monkeypatch: pytest.MonkeyPatch):
        _install_fake_async_clock(monkeypatch)

        async def main():
            yielded = []
            with yuio.io.Task("task") as task:
                async for v in task.async_iter_time(0.35, interval=0.1):
                    yielded.append(round(_approx_seconds(v), 6))
            return yielded

        assert self._run(main()) == [0.1, 0.2, 0.3, 0.35]

    def test_break_early(self, monkeypatch: pytest.MonkeyPatch):
        clock = _install_fake_async_clock(monkeypatch)

        async def main():
            with yuio.io.Task("task") as task:
                async for _ in task.async_iter_time(10.0, interval=0.1):
                    break
            return task

        task = self._run(main())
        assert clock.sleeps == [0.1]
        assert task._yuio_internal__widget.status == yuio.widget.Task.Status.DONE

    def test_accepts_timedelta(self, monkeypatch: pytest.MonkeyPatch):
        _install_fake_async_clock(monkeypatch)

        async def main():
            yielded = []
            with yuio.io.Task("task") as task:
                async for v in task.async_iter_time(
                    datetime.timedelta(seconds=0.3),
                    interval=datetime.timedelta(milliseconds=100),
                ):
                    yielded.append(round(_approx_seconds(v), 6))
            return yielded

        assert self._run(main()) == [0.1, 0.2, 0.3]

    def test_duration_zero(self, monkeypatch: pytest.MonkeyPatch):
        clock = _install_fake_async_clock(monkeypatch)

        async def main():
            yielded = []
            with yuio.io.Task("task") as task:
                async for v in task.async_iter_time(0, interval=0.1):
                    yielded.append(v)
            return yielded

        assert self._run(main()) == []
        assert clock.sleeps == []

    def test_invalid_interval(self, monkeypatch: pytest.MonkeyPatch):
        _install_fake_async_clock(monkeypatch)

        async def main():
            with yuio.io.Task("task") as task:
                with pytest.raises(ValueError, match="interval must be positive"):
                    async for _ in task.async_iter_time(1.0, interval=0):
                        pass

        self._run(main())


class TestWait:
    def test_creates_task(self, monkeypatch: pytest.MonkeyPatch):
        _install_fake_clock(monkeypatch)

        seen: list[yuio.io.TaskBase | None] = []
        original_iter_time = yuio.io.Task.iter_time

        def spy_iter_time(self, *args, **kwargs):
            seen.append(yuio.io.current_task())
            yield from original_iter_time(self, *args, **kwargs)

        monkeypatch.setattr("yuio.io.Task.iter_time", spy_iter_time)
        yuio.io.wait(0.1)
        assert len(seen) == 1
        assert seen[0] is not None
        assert isinstance(seen[0], yuio.io.Task)

    def test_auto_nests(self, monkeypatch: pytest.MonkeyPatch):
        _install_fake_clock(monkeypatch)

        with yuio.io.Task("outer") as outer:
            captured: list[yuio.io.TaskBase | None] = []

            original_iter_time = yuio.io.Task.iter_time

            def spy_iter_time(self, *args, **kwargs):
                # Record this wait-task's parent.
                captured.append(self._get_parent())
                yield from original_iter_time(self, *args, **kwargs)

            monkeypatch.setattr("yuio.io.Task.iter_time", spy_iter_time)
            yuio.io.wait(0.1)

        assert captured == [outer]

    def test_message_default(self, monkeypatch: pytest.MonkeyPatch):
        _install_fake_clock(monkeypatch)

        captured: list[str] = []
        original_init = yuio.io.Task.__init__

        def spy_init(self, msg, *args, **kwargs):
            captured.append(msg)
            original_init(self, msg, *args, **kwargs)

        monkeypatch.setattr("yuio.io.Task.__init__", spy_init)
        yuio.io.wait(0.1)
        assert captured == ["Waiting"]

    def test_message_format(self, monkeypatch: pytest.MonkeyPatch):
        _install_fake_clock(monkeypatch)

        captured: list[tuple[str, tuple]] = []
        original_init = yuio.io.Task.__init__

        def spy_init(self, msg, *args, **kwargs):
            captured.append((msg, args))
            original_init(self, msg, *args, **kwargs)

        monkeypatch.setattr("yuio.io.Task.__init__", spy_init)
        yuio.io.wait(0.1, "Cooling `%s`", "down")
        assert captured == [("Cooling `%s`", ("down",))]

    def test_passes_task_kwargs(self, monkeypatch: pytest.MonkeyPatch):
        _install_fake_clock(monkeypatch)

        captured: dict = {}
        original_init = yuio.io.Task.__init__

        def spy_init(self, msg, *args, **kwargs):
            captured.update(kwargs)
            original_init(self, msg, *args, **kwargs)

        monkeypatch.setattr("yuio.io.Task.__init__", spy_init)
        yuio.io.wait(0.1, "Hi", persistent=True, comment="cm", parent=None)
        assert captured["persistent"] is True
        assert captured["comment"] == "cm"
        assert captured["parent"] is None

    def test_blocks_for_duration(self, monkeypatch: pytest.MonkeyPatch):
        clock = _install_fake_clock(monkeypatch)
        start = clock.now
        yuio.io.wait(0.5, interval=0.1)
        assert clock.now - start == pytest.approx(0.5)


class TestAsyncWait:
    def _run(self, coro):
        return asyncio.run(coro)

    def test_creates_task(self, monkeypatch: pytest.MonkeyPatch):
        _install_fake_async_clock(monkeypatch)

        seen: list[yuio.io.TaskBase | None] = []
        original = yuio.io.Task.async_iter_time

        async def spy(self, *args, **kwargs):
            seen.append(yuio.io.current_task())
            async for v in original(self, *args, **kwargs):
                yield v

        monkeypatch.setattr("yuio.io.Task.async_iter_time", spy)

        async def main():
            await yuio.io.async_wait(0.1)

        self._run(main())
        assert len(seen) == 1
        assert isinstance(seen[0], yuio.io.Task)

    def test_auto_nests(self, monkeypatch: pytest.MonkeyPatch):
        _install_fake_async_clock(monkeypatch)

        captured: list[yuio.io.TaskBase | None] = []
        original = yuio.io.Task.async_iter_time

        async def spy(self, *args, **kwargs):
            captured.append(self._get_parent())
            async for v in original(self, *args, **kwargs):
                yield v

        monkeypatch.setattr("yuio.io.Task.async_iter_time", spy)

        async def main():
            with yuio.io.Task("outer") as outer:
                await yuio.io.async_wait(0.1)
            return outer

        outer = self._run(main())
        assert captured == [outer]

    def test_message_format(self, monkeypatch: pytest.MonkeyPatch):
        _install_fake_async_clock(monkeypatch)

        captured: list[tuple[str, tuple]] = []
        original_init = yuio.io.Task.__init__

        def spy_init(self, msg, *args, **kwargs):
            captured.append((msg, args))
            original_init(self, msg, *args, **kwargs)

        monkeypatch.setattr("yuio.io.Task.__init__", spy_init)

        async def main():
            await yuio.io.async_wait(0.1, "Cooling `%s`", "down")

        self._run(main())
        assert captured == [("Cooling `%s`", ("down",))]

    def test_blocks_for_duration(self, monkeypatch: pytest.MonkeyPatch):
        clock = _install_fake_async_clock(monkeypatch)
        start = clock.now

        async def main():
            await yuio.io.async_wait(0.5, interval=0.1)

        self._run(main())
        assert clock.now - start == pytest.approx(0.5)
