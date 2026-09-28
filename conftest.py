from __future__ import annotations

import io
import platform
import sys

import pytest
from sybil import Sybil
from sybil.parsers.codeblock import PythonCodeBlockParser
from sybil.parsers.doctest import DocTestParser
from sybil.parsers.rest import SkipParser

import yuio.io
import yuio.term

if sys.version_info >= (3, 14):
    _sybil_monkeypatch = pytest.MonkeyPatch()

    def _setup(*_args, **_kwargs):
        from test.conftest import _install_io_state

        assert yuio.io._OUTPUT is None, "previous test didn't clean up"
        assert yuio.io._STDERR_CHANNEL is None, "previous test didn't clean up"
        assert yuio.io._STDOUT_CHANNEL is None, "previous test didn't clean up"
        assert yuio.io._BYPASS_STDERR_CHANNEL is None, "previous test didn't clean up"
        assert yuio.io._BYPASS_STDOUT_CHANNEL is None, "previous test didn't clean up"

        yuio.term._TTY_OSTREAM = None
        yuio.term._TTY_ISTREAM = None
        yuio.term._TTY_SETUP_PERFORMED = True
        yuio.term._EXPLICIT_COLOR_SUPPORT = yuio.term.ColorSupport.NONE
        yuio.term._COLOR_SUPPORT = yuio.term.ColorSupport.NONE
        yuio.term._COLOR_POLICY_PERFORMED = True
        yuio.term._EXPLICIT_INTERACTIVE = None
        yuio.term._INTERACTIVE_POLICY_PERFORMED = True
        yuio.term._TERMINAL_THEME = None
        yuio.term._TERMINAL_THEME_PERFORMED = True
        # Pinned so examples behave the same under capture and `pytest -s`.
        yuio.io._PROMPT_STATE = yuio.io._PromptState.INPUT_NOT_A_TERMINAL

        _install_io_state(
            _sybil_monkeypatch,
            None,
            None,
            stdout=io.StringIO(),
            stderr=io.StringIO(),
            enable_bg_updates=True,
        )

    def _teardown(*_args, **_kwargs):
        from test.conftest import _reset_terminal_resolution

        yuio.io.restore_streams()
        yuio.io._output().stop()
        _sybil_monkeypatch.undo()
        _reset_terminal_resolution()
        yuio.io._PROMPT_STATE = None

    pytest_collect_file = Sybil(
        parsers=[
            DocTestParser(),
            PythonCodeBlockParser(),
            SkipParser(),
        ],
        patterns=["*.rst", "*.py"],
        excludes=["yuio/_dist/*", "yuio/ext/sphinx/*"],
        setup=_setup,
        teardown=_teardown,
    ).pytest()


_PLATFORMS = {"windows", "linux", "darwin"}


def pytest_runtest_setup(item):
    supported_platforms = _PLATFORMS.intersection(
        mark.name for mark in item.iter_markers()
    )
    plat = platform.system().lower()
    if supported_platforms and plat not in supported_platforms:
        pytest.skip(f"cannot run on platform {plat}")


def pytest_ignore_collect(collection_path, config):
    if collection_path.name.endswith("_314.py"):
        return sys.version_info < (3, 14)

    return False
