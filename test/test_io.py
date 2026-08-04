import asyncio
import concurrent.futures
import datetime
import io
import sys
import textwrap

import pytest

import yuio.io
import yuio.parse
import yuio.string
import yuio.term
import yuio.theme
import yuio.widget
from yuio import _t

from .conftest import IOMocker, RcCompare


class TestSetup:
    @pytest.fixture(autouse=True)
    def setup_io_fresh(self, monkeypatch: pytest.MonkeyPatch):
        monkeypatch.setattr("yuio.io._IO_MANAGER", None)

        yield

        yuio.io.restore_streams()
        if yuio.io._IO_MANAGER is not None:
            yuio.io._IO_MANAGER.stop()
            yuio.io._IO_MANAGER = None

    def test_implicit(self, monkeypatch: pytest.MonkeyPatch):
        stdout = io.StringIO()
        monkeypatch.setattr("sys.stdout", stdout)

        stderr = io.StringIO()
        monkeypatch.setattr("sys.stderr", stderr)

        stdin = io.StringIO()
        monkeypatch.setattr("sys.stdin", stdin)

        assert yuio.io.get_term().ostream is stderr
        assert yuio.io.get_term().istream is stdin

        assert yuio.io.orig_stderr() is stderr
        assert sys.stderr is stderr
        assert sys.stdin is stdin
        assert not yuio.io.streams_wrapped()

        yuio.io.info("Foo bar!")

        assert stderr.getvalue() == "Foo bar!\n"

    def test_term(self, term):
        yuio.io.setup(term=term)
        assert yuio.io.get_term() is term
        assert isinstance(yuio.io.get_theme(), yuio.theme.DefaultTheme)

    def test_theme(self, term):
        theme = yuio.theme.DefaultTheme(term)
        yuio.io.setup(theme=theme)
        assert yuio.io.get_theme() is theme

    def test_theme_callable(self, term):
        n_called = 0
        current_theme = None
        current_term = None

        def theme(term):
            nonlocal n_called, current_theme, current_term
            n_called += 1
            current_theme = yuio.theme.Theme()
            current_term = term
            return current_theme

        yuio.io.setup(theme=theme)
        assert n_called == 1
        assert yuio.io.get_theme() is current_theme
        assert yuio.io.get_term() is current_term

        yuio.io.setup(theme=theme)
        assert n_called == 2
        assert yuio.io.get_theme() is current_theme
        assert yuio.io.get_term() is current_term

        yuio.io.setup(term=term)
        assert n_called == 3
        assert current_term is term
        assert yuio.io.get_theme() is current_theme
        assert yuio.io.get_term() is current_term

    def test_wrap_streams(self, monkeypatch: pytest.MonkeyPatch, ostream):
        monkeypatch.setattr("sys.stdout", ostream)
        monkeypatch.setattr("sys.stderr", ostream)

        yuio.io.setup(wrap_stdio=True)

        assert yuio.io.streams_wrapped()
        assert sys.stdout is not ostream
        assert getattr(sys.stdout, "_YuioOutputWrapper__wrapped") is ostream
        assert yuio.io.orig_stderr() is ostream
        assert sys.stderr is not ostream
        assert getattr(sys.stderr, "_YuioOutputWrapper__wrapped") is ostream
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
            "                    ",
            "⣿ Bar.              ",
            "                    ",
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
                "                    ",
                "⣿ foo bar 2!        ",
                "                    ",
                "⣿ foo bar 3!        ",
                "                    ",
            ],
            [
                "mm########          ",
                "                    ",
                "mm##########        ",
                "                    ",
                "mm##########        ",
                "                    ",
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

    def test_raw_err(self, term):
        with pytest.raises(
            TypeError, match=r"term, to_stdout, and to_stderr can't be given together"
        ):
            yuio.io.raw("asd", term=term, to_stdout=True, to_stderr=True)

        with pytest.raises(ValueError, match=r"invalid exc_info"):
            yuio.io.raw("asd", exc_info=(1, 2, 3, 4))  # type: ignore


class TestAsk:
    def test_simple(self, io_mocker: IOMocker):
        io_mocker.expect_screen(
            [
                "Hello?              ",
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
                "Hello?              ",
                ">                   ",
                "f1 help             ",
                "                    ",
                "                    ",
            ],
        )
        io_mocker.key(yuio.widget.Key.ENTER)
        io_mocker.expect_screen(
            [
                "Hello?              ",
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
                "What's your deal?   ",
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
                "Enter something:    ",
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
                "Enter something:    ",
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
                "Q?                  ",
                "> {default}         ",
                "f1 help             ",
                "                    ",
                "                    ",
            ],
        )
        io_mocker.key(yuio.widget.Key.ENTER)

        with io_mocker.mock():
            assert yuio.io.ask("Q?", default="{default}") == "{default}"

    def test_default_overridden(self, io_mocker: IOMocker):
        io_mocker.expect_screen(
            [
                "Q?                  ",
                "> {default}         ",
                "f1 help             ",
                "                    ",
                "                    ",
            ],
        )
        io_mocker.text("foo!")
        io_mocker.key(yuio.widget.Key.ENTER)

        with io_mocker.mock():
            assert yuio.io.ask("Q?", default="{default}") == "foo!"

    def test_default_optional(self, io_mocker: IOMocker):
        io_mocker.expect_screen(
            [
                "Q?                  ",
                "> <none>            ",
                "f1 help             ",
                "                    ",
                "                    ",
            ],
        )
        io_mocker.key(yuio.widget.Key.ENTER)

        with io_mocker.mock():
            assert yuio.io.ask("Q?", default=None) is None

    def test_default_other_type(self, io_mocker: IOMocker):
        io_mocker.expect_screen(
            [
                "Q?                  ",
                "> 10                ",
                "f1 help             ",
                "                    ",
                "                    ",
            ],
        )
        io_mocker.key(yuio.widget.Key.ENTER)

        with io_mocker.mock():
            assert yuio.io.ask("Q?", default=10) == 10

    def test_default_add_colon(self, io_mocker: IOMocker):
        io_mocker.expect_screen(
            [
                "Q:                  ",
                "> {default}         ",
                "f1 help             ",
                "                    ",
                "                    ",
            ],
        )
        io_mocker.key(yuio.widget.Key.ENTER)

        with io_mocker.mock():
            assert yuio.io.ask("Q", default="{default}") == "{default}"

    def test_default_dont_add_colon(self, io_mocker: IOMocker):
        io_mocker.expect_screen(
            [
                "Q:                  ",
                "> {default}         ",
                "f1 help             ",
                "                    ",
                "                    ",
            ],
        )
        io_mocker.key(yuio.widget.Key.ENTER)

        with io_mocker.mock():
            assert yuio.io.ask("Q:", default="{default}") == "{default}"

    def test_input_description(self, io_mocker: IOMocker):
        io_mocker.expect_screen(
            [
                "Q:                  ",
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
                "Q:                  ",
                "> <default>         ",
                "f1 help             ",
                "                    ",
                "                    ",
            ],
        )
        io_mocker.key(yuio.widget.Key.ENTER)

        with io_mocker.mock():
            assert (
                yuio.io.ask("Q:", default="{default}", default_description="<default>")
                == "{default}"
            )

    def test_parser(self, io_mocker: IOMocker):
        io_mocker.expect_screen(
            [
                "Are you there?      ",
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
                "Are you there?      ",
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
                "Enter some numbers: ",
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
                "Enter password:     ",
                ">                   ",
                "f1 help             ",
                "                    ",
                "                    ",
            ],
        )
        io_mocker.text("123 456")
        io_mocker.expect_screen(
            [
                "Enter password:     ",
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
                "Enter some numbers: ",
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
                "Enter some numbers: ",
                "> 123 xxx 456       ",
                "▲ Can't parse 'xxx' ",
                "as int              ",
                "f1 help             ",
            ],
            [
                "bbbbbbbbbbbbbbbbbbb ",
                "      RRR           ",
                "mrrrrrrrrrrrrrmmmmm ",
                "rrrmmm              ",
                "                    ",
            ],
        )
        io_mocker.key("g", ctrl=True)
        io_mocker.key("w", ctrl=True)
        io_mocker.expect_screen(
            [
                "Enter some numbers: ",
                "> 123  456          ",
                "f1 help             ",
                "                    ",
                "                    ",
            ],
            [
                "bbbbbbbbbbbbbbbbbbb ",
                "                    ",
                "                    ",
                "                    ",
                "                    ",
            ],
        )
        io_mocker.key(yuio.widget.Key.ENTER)

        with io_mocker.mock():
            assert yuio.io.ask[list[int]]("Enter some numbers") == [123, 456]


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
        # `S` comes from the subscript, `parser=`, or the `str` default; `default`
        # widens the result to `S | <default type>`; `default_non_interactive`
        # never affects it. Every checker must agree, so no `expect=`.
        assert_types(
            """
            import enum

            import yuio
            import yuio.io
            import yuio.parse
            from typing_extensions import assert_type, cast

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

            # `default_non_interactive` never leaks into the return type.
            assert_type(
                yuio.io.ask[int]("n", default=1, default_non_interactive="skip"), int
            )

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
            """
        )

    @pytest.mark.parametrize(
        ("code", "expect"),
        [
            pytest.param(
                """
                import typing
                import yuio.io
                yuio.io.ask[typing.Literal["a", "b"]]("x")
                """,
                {
                    "pyright": [(3, "reportArgumentType")],
                    "ty": [(3, "invalid-argument-type")],
                    # pyrefly accepts a bare `Literal` subscript.
                },
                id="literal",
            ),
            pytest.param(
                """
                import typing
                import yuio.io
                yuio.io.ask[typing.Annotated[int, "meta"]]("x")
                """,
                {
                    "pyright": [(3, "reportArgumentType")],
                    "ty": [(3, "invalid-argument-type")],
                    "pyrefly": [(3, "bad-index")],
                },
                id="annotated",
            ),
            pytest.param(
                """
                import yuio.io
                yuio.io.ask[int | str]("x")
                """,
                {
                    "pyright": [(2, "reportArgumentType")],
                    "ty": [(2, "invalid-argument-type")],
                    # pyrefly accepts a bare union subscript.
                },
                id="union",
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
        # Documented breaking change: these subscript/parser forms are type
        # errors (they still work at runtime). The exact (line, code) per checker
        # is pinned so a test can't pass on an unrelated error masking the
        # expected one; pyrefly accepts bare `Literal`/union subscripts, so it's
        # omitted for those.
        assert_types(code, expect=expect)


class TestAskNoColor:
    @pytest.fixture
    def term(self, ostream: io.StringIO, istream: _t.TextIO) -> yuio.term.Term:
        return yuio.term.Term(
            ostream,
            istream,
            color_support=yuio.term.ColorSupport.NONE,
            ostream_is_tty=True,
            istream_is_tty=True,
            is_unicode=True,
        )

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
            assert yuio.io.ask("Q?", default="{default}") == "{default}"

    def test_default_overridden(self, io_mocker: IOMocker):
        io_mocker.expect_screen(
            [
                "> Q? [{default}]    ",
            ],
        )
        io_mocker.expect_istream_readline("foo!\n")

        with io_mocker.mock():
            assert yuio.io.ask("Q?", default="{default}") == "foo!"

    def test_default_optional(self, io_mocker: IOMocker):
        io_mocker.expect_screen(
            [
                "> Q? [<none>]       ",
            ],
        )
        io_mocker.expect_istream_readline("\n")

        with io_mocker.mock():
            assert yuio.io.ask("Q?", default=None) is None

    def test_default_other_type(self, io_mocker: IOMocker):
        io_mocker.expect_screen(
            [
                "> Q? [10]           ",
            ],
        )
        io_mocker.expect_istream_readline("\n")

        with io_mocker.mock():
            assert yuio.io.ask("Q?", default=10) == 10

    def test_default_add_colon(self, io_mocker: IOMocker):
        io_mocker.expect_screen(
            [
                "> Q [{default}]:    ",
            ],
        )
        io_mocker.expect_istream_readline("\n")

        with io_mocker.mock():
            assert yuio.io.ask("Q", default="{default}") == "{default}"

    def test_default_dont_add_colon(self, io_mocker: IOMocker):
        io_mocker.expect_screen(
            [
                "> Q [{default}]:    ",
            ],
        )
        io_mocker.expect_istream_readline("\n")

        with io_mocker.mock():
            assert yuio.io.ask("Q:", default="{default}") == "{default}"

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
                yuio.io.ask("Q:", default="{default}", default_description="<default>")
                == "{default}"
            )

    def test_parser(self, io_mocker: IOMocker):
        io_mocker.expect_screen(
            [
                "> Are you there? (  ",
                "  {yes|no})         ",
            ],
        )
        io_mocker.expect_istream_readline("what?\n")
        io_mocker.expect_screen(
            [
                "> Are you there? (  ",
                "  {yes|no}) what?   ",
                "Can't parse 'what?' ",
                "as bool, should be  ",
                "yes, no, true, or   ",
                "false               ",
                "> Are you there? (  ",
                "  {yes|no})         ",
            ],
        )
        io_mocker.expect_istream_readline("y\n")

        with io_mocker.mock():
            assert yuio.io.ask("Are you there?", parser=yuio.parse.Bool())

    def test_parser_hint(self, io_mocker: IOMocker):
        io_mocker.expect_screen(
            [
                "> Are you there? (  ",
                "  {yes|no})         ",
            ],
        )
        io_mocker.expect_istream_readline("what?\n")
        io_mocker.expect_screen(
            [
                "> Are you there? (  ",
                "  {yes|no}) what?   ",
                "Can't parse 'what?' ",
                "as bool, should be  ",
                "yes, no, true, or   ",
                "false               ",
                "> Are you there? (  ",
                "  {yes|no})         ",
            ],
        )
        io_mocker.expect_istream_readline("y\n")

        with io_mocker.mock():
            assert yuio.io.ask[bool]("Are you there?")

    def test_type_hint_and_parser(self, io_mocker: IOMocker):
        io_mocker.expect_screen(
            [
                "> Enter some numbers",
                "  (<int>[ <int>[    ",
                "  ...]]):           ",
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
        self, io_mocker: IOMocker, istream, monkeypatch: pytest.MonkeyPatch
    ):
        import termios

        def fileno():
            return 123

        mode = orig_mode = [0, 0, termios.ECHO, 0, 0, 0, []]

        def tcgetattr(fd):
            assert fd == 123
            return mode[:]

        def tcsetattr(fd, flags, new_mode):
            assert fd == 123
            nonlocal mode
            mode = new_mode[:]

        monkeypatch.setattr(istream, "fileno", fileno)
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
        self, io_mocker: IOMocker, istream, monkeypatch: pytest.MonkeyPatch
    ):
        import termios

        def fileno():
            return 123

        def tcgetattr(fd):
            assert fd == 123
            return [0, 0, termios.ECHO, 0, 0, 0, []]

        def tcsetattr(fd, flags, new_mode):
            assert fd == 123
            raise termios.error("error")

        monkeypatch.setattr(istream, "fileno", fileno)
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
        self, io_mocker: IOMocker, istream, monkeypatch: pytest.MonkeyPatch
    ):
        import termios

        def fileno():
            return 123

        mode = orig_mode = [0, 0, termios.ECHO, 0, 0, 0, []]
        n_calls = 0

        def tcgetattr(fd):
            assert fd == 123
            return mode[:]

        def tcsetattr(fd, flags, new_mode):
            assert fd == 123
            nonlocal mode, n_calls
            mode = new_mode[:]
            if n_calls == 1:
                raise termios.error("error")
            n_calls += 1

        monkeypatch.setattr(istream, "fileno", fileno)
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


class TestAskNonInteractive:
    @pytest.fixture
    def term(self, ostream: io.StringIO, istream: _t.TextIO) -> yuio.term.Term:
        istream.readable = lambda: False
        return yuio.term.Term(
            ostream,
            istream,
            color_support=yuio.term.ColorSupport.ANSI_TRUE,
            ostream_is_tty=False,
            istream_is_tty=False,
            is_unicode=True,
        )

    def test_default(self, io_mocker: IOMocker):
        with io_mocker.mock():
            assert yuio.io.ask("Meow?", default="Meow!") == "Meow!"

    def test_default_non_interactive(self, io_mocker: IOMocker):
        with io_mocker.mock():
            assert (
                yuio.io.ask("Meow?", default="Meow!", default_non_interactive="Boop!")
                == "Boop!"
            )

    def test_no_default(self, io_mocker: IOMocker):
        with io_mocker.mock():
            with pytest.raises(
                yuio.io.UserIoError, match=r"non-interactive environment"
            ):
                yuio.io.ask("Meow?")


class TestWaitForUser:
    def test_simple(self, io_mocker: IOMocker):
        io_mocker.expect_screen(
            [
                "Press enter to      ",
                "continue            ",
            ]
        )
        io_mocker.key(yuio.widget.Key.ENTER)

        with io_mocker.mock():
            yuio.io.wait_for_user()

    def test_msg(self, io_mocker: IOMocker):
        io_mocker.expect_screen(
            [
                "Slam that Enter     ",
                "button!             ",
            ]
        )
        io_mocker.key(yuio.widget.Key.ENTER)

        with io_mocker.mock():
            yuio.io.wait_for_user("Slam that Enter button!")

    def test_msg_format(self, io_mocker: IOMocker):
        io_mocker.expect_screen(
            [
                "Slam that Enter     ",
                "button!             ",
            ]
        )
        io_mocker.key(yuio.widget.Key.ENTER)

        with io_mocker.mock():
            yuio.io.wait_for_user("Slam that %s button!", "Enter")


class TestWaitForUserNoColor:
    @pytest.fixture
    def term(self, ostream: io.StringIO, istream: _t.TextIO) -> yuio.term.Term:
        return yuio.term.Term(
            ostream,
            istream,
            color_support=yuio.term.ColorSupport.NONE,
            ostream_is_tty=True,
            istream_is_tty=True,
            is_unicode=True,
        )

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


class TestWaitForUserNonInteractive:
    @pytest.fixture
    def term(self, ostream: io.StringIO, istream: _t.TextIO) -> yuio.term.Term:
        istream.readable = lambda: False
        return yuio.term.Term(
            ostream,
            istream,
            color_support=yuio.term.ColorSupport.ANSI_TRUE,
            ostream_is_tty=False,
            istream_is_tty=False,
            is_unicode=True,
        )

    def test_wait(self, io_mocker: IOMocker):
        io_mocker.expect_screen([])
        with io_mocker.mock():
            yuio.io.wait_for_user()


class TestDetectEditor:
    @pytest.fixture(autouse=True)
    def setup_env(self, monkeypatch):
        monkeypatch.delenv("EDITOR", raising=False)
        monkeypatch.delenv("VISUAL", raising=False)
        return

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


@pytest.mark.linux
@pytest.mark.darwin
class TestEditUnix:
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
class TestEditLinux:
    def test_editor_unknown_signal(self, monkeypatch: pytest.MonkeyPatch):
        monkeypatch.setattr("yuio.io.detect_editor", lambda _: "kill -60 $$; cat")
        with pytest.raises(yuio.io.UserIoError, match=r"died with unknown signal -60"):
            assert yuio.io.edit("foobar")


@pytest.mark.windows
class TestEditWindows:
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


class TestDetectShell:
    @pytest.fixture(autouse=True)
    def setup_env(self, monkeypatch):
        monkeypatch.delenv("SHELL", raising=False)
        return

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


class TestTask:
    @pytest.fixture
    def width(self):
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
            for i in range(4):
                yield i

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
        theme.set_msg_decoration_unicode("progress_bar/start_symbol", "[")
        theme.set_msg_decoration_unicode("progress_bar/end_symbol", "]")
        theme.set_msg_decoration_unicode("progress_bar/done_symbol", ">")
        theme.set_msg_decoration_unicode("progress_bar/pending_symbol", ".")
        theme.set_msg_decoration_unicode("progress_bar/transition_pattern", "")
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
        theme.set_msg_decoration_unicode("progress_bar/start_symbol", "[")
        theme.set_msg_decoration_unicode("progress_bar/end_symbol", "]")
        theme.set_msg_decoration_unicode("progress_bar/done_symbol", ">")
        theme.set_msg_decoration_unicode("progress_bar/pending_symbol", ".")
        theme.set_msg_decoration_unicode(
            "progress_bar/transition_pattern", "9876543210"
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
            for msg, priority, status, children in children:
                create_task(msg, priority, status, children, parent=task)

        io_mocker.expect_screen(expected)
        io_mocker.expect_mark()
        with io_mocker.mock():
            for msg, priority, status, children in tasks:
                create_task(msg, priority, status, children)
            io_mocker.mark()


class TestTaskBackground:
    is_foreground = False

    @pytest.fixture
    def width(self):
        return 40

    @pytest.fixture(autouse=True)
    def setup_is_foreground(self, monkeypatch: pytest.MonkeyPatch):
        def is_foreground(*_, **__):
            return self.is_foreground

        monkeypatch.setattr("yuio.term._is_foreground", is_foreground)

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


class TestMessageChannel:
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
            ch = yuio.io.MessageChannel()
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
        new_term = yuio.term.Term(ostream, ostream, is_unicode=True)

        with io_mocker.mock():
            yuio.io.info("Foo.")
            ch = yuio.io.MessageChannel(term=new_term, width=width)
            getattr(ch, meth)(*args, **kwargs)

        assert RcCompare.from_commands(ostream.getvalue()) == RcCompare(expected)

    def test_print_hook_is_invoked(self, io_mocker: IOMocker):
        """A custom _print receives the post-pipeline ColorizedString and renders it."""

        captured: list[str] = []

        class CapturingChannel(yuio.io.MessageChannel):
            def _print(self, msg, ctx, *, ignore_suspended, heading):
                captured.append("".join(msg.as_code(ctx.term.color_support)))

        with io_mocker.mock():
            ch = CapturingChannel()
            ch.info("hello %s", "world")

        assert len(captured) == 1
        assert "hello world" in captured[0]

    def test_get_indent_hook_can_add_prefix(self, io_mocker: IOMocker):
        """A subclass can prepend a prefix via _get_indent."""

        captured: list[str] = []

        class PrefixingChannel(yuio.io.MessageChannel):
            def _get_indent(self, tag, ctx):
                indent, cont = super()._get_indent(tag, ctx)
                prefix = yuio.string.ColorizedString(["[X] "])
                return prefix + indent, prefix + cont

            def _print(self, msg, ctx, *, ignore_suspended, heading):
                captured.append("".join(msg.as_code(ctx.term.color_support)))

        with io_mocker.mock():
            ch = PrefixingChannel()
            ch.info("hi")

        assert len(captured) == 1
        assert "[X] " in captured[0]

    def test_make_ctx_hook_can_narrow_width(self, io_mocker: IOMocker):
        """A subclass can narrow the context width via _make_ctx."""

        captured_widths: list[int] = []

        class NarrowChannel(yuio.io.MessageChannel):
            def _make_ctx(self, ctx, /, **kwargs):
                kwargs["width"] = 5
                return super()._make_ctx(ctx, **kwargs)

            def _print(self, msg, ctx, *, ignore_suspended, heading):
                captured_widths.append(ctx.width)

        with io_mocker.mock():
            ch = NarrowChannel()
            ch.info("hi")

        assert captured_widths == [5]


class TestSuspendOutput:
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
    def test_ignore(self, io_mocker: IOMocker, meth, args, expected):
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
                getattr(o, meth)(*args)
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
        theme.set_color("log", "yellow")
        theme.set_color("log:info", "cyan")
        theme.set_color("log/add_data:info", "red")
        theme.set_color("log/name:info", "green")
        theme.set_color("log/levelname:info", "blue")
        theme.set_color("log/colMessage:info", "magenta")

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


class TestLogTask:
    @pytest.fixture
    def width(self):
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
                "   │  step                              ",
            ]
        )
        io_mocker.expect_mark()
        io_mocker.expect_screen([])

        with io_mocker.mock():
            with yuio.io.Task("Outer") as outer:
                with yuio.io.LogTask("Inner", parent=outer) as inner:
                    inner.channel.info("step")
                    io_mocker.mark()

    def test_info_lands_in_pane(self, io_mocker: IOMocker):
        """Calling .channel.info() on a LogTask routes the message into its widget."""
        with io_mocker.mock():
            with yuio.io.LogTask("Working") as t:
                t.channel.info("step 1")
                t.channel.info("step 2")
                # Inspect the widget directly -- the pane has two entries.
                assert len(t._widget._log_lines) == 2

    def test_warning_uses_warning_tag(self, io_mocker: IOMocker):
        """channel.warning() applies the warning tag's color path; line is rendered."""
        with io_mocker.mock():
            with yuio.io.LogTask("Working") as t:
                t.channel.warning("uh oh")
                # Get the rendered text - check that we have one line.
                assert len(t._widget._log_lines) == 1
                # The line should contain the message text.
                rendered = str(t._widget._log_lines[-1])
                assert "uh oh" in rendered

    def test_default_max_lines_matches_widget(self, io_mocker: IOMocker):
        """A LogTask without an explicit max_lines keeps the widget default (5)."""
        t = yuio.io.LogTask("Working", persistent=True)
        for i in range(7):
            t._widget.append_log_line(yuio.string.ColorizedString(f"l{i}"))
        assert len(t._widget._log_lines) == 5

    def test_ring_buffer_limits(self, io_mocker: IOMocker):
        """LogTask's ring buffer respects max_lines."""
        with io_mocker.mock():
            with yuio.io.LogTask("Working", max_lines=2) as t:
                t.channel.info("a")
                t.channel.info("b")
                t.channel.info("c")
                assert len(t._widget._log_lines) == 2

    def test_multiline_message_split(self, io_mocker: IOMocker):
        """A multi-line message splits into multiple entries."""
        with io_mocker.mock():
            with yuio.io.LogTask("Working", max_lines=10) as t:
                t.channel.info("line a\nline b\nline c")
                # Should produce at least 3 entries (one per line).
                # The wrap pipeline may also wrap long lines, but for short
                # 3-line input we expect exactly 3 (or potentially more if
                # the wrap pipeline added something).
                assert len(t._widget._log_lines) >= 3

    def test_status_setter_no_arg_error(self, io_mocker: IOMocker):
        """task.error() with no args sets status to ERROR (Task-method behavior)."""
        with io_mocker.mock():
            # Keep the widget around after error() so we can inspect status.
            t = yuio.io.LogTask("Working", persistent=True)
            t.error()
            assert t._widget.status == yuio.widget.Task.Status.ERROR

    def test_message_error_with_arg(self, io_mocker: IOMocker):
        """task.channel.error(msg) logs the message (MessageChannel-method behavior)."""
        with io_mocker.mock():
            with yuio.io.LogTask("Working") as t:
                initial_status = t._widget.status
                t.channel.error("oops")
                # After channel.error("oops"), status should NOT be ERROR.
                assert t._widget.status == initial_status
                # Message should be in the pane.
                assert len(t._widget._log_lines) == 1
                assert "oops" in str(t._widget._log_lines[-1])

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
        assert len(t._widget._log_lines) == 0
        assert "hello-from-plain-mode" in ostream.getvalue()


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
                progress_seen.append(task._widget._progress)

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
        assert task._widget.status == yuio.widget.Task.Status.DONE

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
        assert task._widget.status == yuio.widget.Task.Status.DONE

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
