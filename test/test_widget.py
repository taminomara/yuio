import contextlib
import io
import os
import string

import pytest

import yuio.color
import yuio.complete
import yuio.desc
import yuio.string
import yuio.term
import yuio.theme
import yuio.widget

from .conftest import BAD_SCOPES, RcCompare, WidgetChecker, color_at, make_term
from .conftest import TestTheme as _TestTheme

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import typing_extensions as _t
else:
    from yuio import _typing as _t


class TestRenderContext:
    def test_write(self, ostream: io.StringIO, rc: yuio.widget.RenderContext):
        rc.write("foobar!")
        rc.render()

        assert RcCompare.from_commands(ostream.getvalue()) == RcCompare(
            [
                "foobar!             ",
                "                    ",
                "                    ",
                "                    ",
                "                    ",
            ]
        )

    def test_write_wide(self, ostream: io.StringIO, rc: yuio.widget.RenderContext):
        rc.write("a👻b")
        rc.write(".")
        rc.new_line()
        rc.write("👻👻")
        rc.write(".")
        rc.render()

        assert RcCompare.from_commands(ostream.getvalue()) == RcCompare(
            [
                "a👻b.               ",
                "👻👻.               ",
                "                    ",
                "                    ",
                "                    ",
            ]
        )

    def test_write_wide_split_wide_char(
        self, ostream: io.StringIO, rc: yuio.widget.RenderContext
    ):
        rc.set_pos(-1, 0)
        rc.write("👻x👻y")
        rc.write(".")
        rc.set_pos(16, 1)
        rc.write("👻z👻")
        rc.render()

        assert RcCompare.from_commands(ostream.getvalue()) == RcCompare(
            [
                " x👻y.              ",
                "                👻z ",
                "                    ",
                "                    ",
                "                    ",
            ]
        )

    def test_write_newlines(self, ostream: io.StringIO, rc: yuio.widget.RenderContext):
        rc.write("foobar!\nfoo\tbar!")
        rc.render()

        assert RcCompare.from_commands(ostream.getvalue()) == RcCompare(
            [
                "foobar! foo bar!    ",
                "                    ",
                "                    ",
                "                    ",
                "                    ",
            ]
        )

    def test_write_newlines_wide(
        self, ostream: io.StringIO, rc: yuio.widget.RenderContext
    ):
        rc.write("foobar!\n👻\tbar!")
        rc.render()

        assert RcCompare.from_commands(ostream.getvalue()) == RcCompare(
            [
                "foobar! 👻 bar!     ",
                "                    ",
                "                    ",
                "                    ",
                "                    ",
            ]
        )

    def test_write_zero_width(
        self, ostream: io.StringIO, rc: yuio.widget.RenderContext
    ):
        rc.write("x\u0306y\u0306")
        rc.set_pos(-1, 1)
        rc.write("a\u0306b\u0306")
        rc.set_pos(19, 1)
        rc.write("c\u0306d\u0306")
        rc.render()

        assert ostream.getvalue() == (
            "\x1b[J\x1b[mx\u0306y\u0306"  # first write
            "\nb\u0306"  # second write
            "\x1b[20Gc\u0306"  # third write
            "\x1b[1A\x1b[1G"  # setting cursor final position
        )

    def test_write_beyond_borders(
        self, ostream: io.StringIO, rc: yuio.widget.RenderContext
    ):
        rc.move_pos(-1, 0)
        rc.write("123456678901234566789012345667890")
        rc.new_line()
        rc.write("123456678901234566789012345667890")
        rc.new_line()
        rc.move_pos(1, 0)
        rc.write("123456678901234566789012345667890")
        rc.render()

        assert RcCompare.from_commands(ostream.getvalue()) == RcCompare(
            [
                "23456678901234566789",
                "12345667890123456678",
                " 1234566789012345667",
                "                    ",
                "                    ",
            ]
        )

    def test_write_beyond_borders_wide(
        self, ostream: io.StringIO, rc: yuio.widget.RenderContext
    ):
        rc.move_pos(-1, 0)
        rc.write("12345667890👻1234566789012345667890")
        rc.new_line()
        rc.write("12345667890👻1234566789012345667890")
        rc.new_line()
        rc.move_pos(1, 0)
        rc.write("12345667890👻1234566789012345667890")
        rc.render()

        assert RcCompare.from_commands(ostream.getvalue()) == RcCompare(
            [
                "2345667890👻12345667",
                "12345667890👻1234566",
                " 12345667890👻123456",
                "                    ",
                "                    ",
            ]
        )

    def test_set_pos(self, ostream: io.StringIO, rc: yuio.widget.RenderContext):
        rc.set_pos(5, 2)
        rc.write("foobar!")
        rc.render()

        assert RcCompare.from_commands(ostream.getvalue()) == RcCompare(
            [
                "                    ",
                "                    ",
                "     foobar!        ",
                "                    ",
                "                    ",
            ]
        )

    def test_move_pos(self, ostream: io.StringIO, rc: yuio.widget.RenderContext):
        rc.write("foobar!")
        rc.move_pos(3, 1)
        rc.write("quxduo!")
        rc.move_pos(-4, -1)
        rc.write("xyz")
        rc.move_pos(3, 0)
        rc.write("123")
        rc.move_pos(-5, 2)
        rc.write("qqq")
        rc.render()

        assert RcCompare.from_commands(ostream.getvalue()) == RcCompare(
            [
                "foobar!      xyz   1",
                "          quxduo!   ",
                "                 qqq",
                "                    ",
                "                    ",
            ]
        )

    def test_new_line(self, ostream: io.StringIO, rc: yuio.widget.RenderContext):
        rc.write("foobar!")
        rc.new_line()
        rc.write("quxduo!")
        rc.new_line()
        rc.new_line()
        rc.new_line()
        rc.write("xxx")
        rc.new_line()
        rc.write("yyy")
        rc.render()

        assert RcCompare.from_commands(ostream.getvalue()) == RcCompare(
            [
                "foobar!             ",
                "quxduo!             ",
                "                    ",
                "                    ",
                "xxx                 ",
            ]
        )

    def test_set_pos_and_write_out_of_bounds(
        self, ostream: io.StringIO, rc: yuio.widget.RenderContext
    ):
        rc.set_pos(-2, 0)
        rc.write("foobar!")
        rc.set_pos(0, -2)
        rc.write("123")
        rc.set_pos(18, 1)
        rc.write("456")
        rc.set_pos(0, 6)
        rc.write("789")
        rc.render()

        assert RcCompare.from_commands(ostream.getvalue()) == RcCompare(
            [
                "obar!               ",
                "                  45",
                "                    ",
                "                    ",
                "                    ",
            ]
        )

    def test_write_max_width(self, ostream: io.StringIO, rc: yuio.widget.RenderContext):
        rc.write("foobar!", max_width=3)
        rc.set_pos(-3, 1)
        rc.write("123456", max_width=5)
        rc.render()

        assert RcCompare.from_commands(ostream.getvalue()) == RcCompare(
            [
                "foo                 ",
                "45                  ",
                "                    ",
                "                    ",
                "                    ",
            ]
        )

    def test_write_max_width_wide(
        self, ostream: io.StringIO, rc: yuio.widget.RenderContext
    ):
        rc.write("boo👻", max_width=3)
        rc.new_line()
        rc.write("bo👻o", max_width=3)
        rc.new_line()
        rc.write("👻boo", max_width=3)
        rc.set_pos(-2, 3)
        rc.write("👻boo", max_width=4)
        rc.new_line()
        rc.write("👻boo", max_width=10)
        rc.render()

        assert RcCompare.from_commands(ostream.getvalue()) == RcCompare(
            [
                "boo                 ",
                "bo                  ",
                "👻b                 ",
                "bo                  ",
                "👻boo               ",
            ]
        )

    def test_write_names_a_color(
        self, ostream: io.StringIO, rc: yuio.widget.RenderContext
    ):
        rc.write("foo")
        rc.write("bar", color="red")
        rc.set_pos(0, 1)
        rc.write("baz", color="green")
        rc.move_pos(2, 0)
        rc.write("qux", color="yellow")
        rc.render()

        assert RcCompare.from_commands(ostream.getvalue()) == RcCompare(
            [
                "foobar              ",
                "baz  qux            ",
                "                    ",
                "                    ",
                "                    ",
            ],
            [
                "   rrr              ",
                "ggg  yyy            ",
                "                    ",
                "                    ",
                "                    ",
            ],
        )

    def test_write_lays_a_color(
        self, ostream: io.StringIO, rc: yuio.widget.RenderContext
    ):
        rc.write("foo")
        rc.write("bar", color=yuio.color.Color.FORE_RED)
        rc.set_pos(0, 1)
        rc.write("baz", color=yuio.color.Color.FORE_GREEN)
        rc.move_pos(2, 0)
        rc.write("qux", color=yuio.color.Color.FORE_YELLOW)
        rc.render()

        assert RcCompare.from_commands(ostream.getvalue()) == RcCompare(
            [
                "foobar              ",
                "baz  qux            ",
                "                    ",
                "                    ",
                "                    ",
            ],
            [
                "   rrr              ",
                "ggg  yyy            ",
                "                    ",
                "                    ",
                "                    ",
            ],
        )

    def test_write_colorized_string(
        self, ostream: io.StringIO, rc: yuio.widget.RenderContext
    ):
        rc.write(["a", yuio.color.Color.FORE_RED, "b"])
        rc.new_line()
        rc.write(["c", yuio.color.Color.FORE_GREEN, "d"])
        rc.render()

        assert RcCompare.from_commands(ostream.getvalue()) == RcCompare(
            [
                "ab                  ",
                "cd                  ",
                "                    ",
                "                    ",
                "                    ",
            ],
            [
                " r                  ",
                " g                  ",
                "                    ",
                "                    ",
                "                    ",
            ],
        )

    def test_write_colorized_string_links(
        self, ostream: io.StringIO, rc: yuio.widget.RenderContext
    ):
        rc.write(["a", yuio.string.LinkMarker("A"), "xxx"])
        rc.new_line()
        rc.write(
            ["c", yuio.string.LinkMarker("B"), "d e", yuio.string.LinkMarker(""), "f"]
        )
        rc.render()

        assert RcCompare.from_commands(ostream.getvalue()) == RcCompare(
            [
                "axxx                ",
                "cd ef               ",
                "                    ",
                "                    ",
                "                    ",
            ],
            None,
            [
                " AAA                ",
                " BBB                ",
                "                    ",
                "                    ",
                "                    ",
            ],
        )

    def test_fill_no_frame(self, ostream: io.StringIO, rc: yuio.widget.RenderContext):
        assert rc.width == 20
        assert rc.height == 5

        for x in range(rc.width):
            for y in range(rc.height):
                rc.set_pos(x, y)
                rc.write(".")
        rc.render()

        assert RcCompare.from_commands(ostream.getvalue()) == RcCompare(
            [
                "....................",
                "....................",
                "....................",
                "....................",
                "....................",
            ]
        )

    def test_fill_frame(self, ostream: io.StringIO, rc: yuio.widget.RenderContext):
        with rc.frame(4, 1, width=5, height=2):
            assert rc.width == 5
            assert rc.height == 2
            for x in range(rc.width):
                for y in range(rc.height):
                    rc.set_pos(x, y)
                    rc.write(".")
        rc.render()

        assert RcCompare.from_commands(ostream.getvalue()) == RcCompare(
            [
                "                    ",
                "    .....           ",
                "    .....           ",
                "                    ",
                "                    ",
            ]
        )

    def test_frame_write(self, ostream: io.StringIO, rc: yuio.widget.RenderContext):
        rc.set_pos(1, 1)
        with rc.frame(4, 1, width=5, height=2):
            assert rc._frame_cursor_x == 0
            assert rc._frame_cursor_y == 0
            rc.write("Hi")
            rc.write("!")
        assert rc._frame_cursor_x == 1
        assert rc._frame_cursor_y == 1
        rc.write("@", color=yuio.color.Color.FORE_BLACK)
        rc.render()

        assert RcCompare.from_commands(ostream.getvalue()) == RcCompare(
            [
                "                    ",
                " @  Hi!             ",
                "                    ",
                "                    ",
                "                    ",
            ],
            [
                "                    ",
                " k                  ",
                "                    ",
                "                    ",
                "                    ",
            ],
        )

    def test_frame_write_out_of_bounds(
        self, ostream: io.StringIO, rc: yuio.widget.RenderContext
    ):
        with rc.frame(4, 1, width=5, height=2):
            rc.write("Hi there")
            rc.write("!")
            rc.set_pos(-1, -1)
            rc.write("@")
            rc.write("#")
            rc.move_pos(5, 0)
            rc.write("1")
            rc.write("2")
            rc.set_pos(0, 3)
            rc.write("3")
        rc.render()

        assert RcCompare.from_commands(ostream.getvalue()) == RcCompare(
            [
                "   @#     12        ",
                "    Hi there!       ",
                "                    ",
                "                    ",
                "    3               ",
            ]
        )

    def test_vertical_cursor_movement(
        self, ostream: io.StringIO, rc: yuio.widget.RenderContext
    ):
        rc.set_pos(0, 4)
        rc.write("11")
        rc.render()

        assert RcCompare.from_commands(ostream.getvalue()) == RcCompare(
            [
                "                    ",
                "                    ",
                "                    ",
                "                    ",
                "11                  ",
            ]
        )

        s = ostream.getvalue()
        l = len(s)

        # We can move the cursor down by using a CSI code or by printing '\n's.
        #
        # Suppose that our terminal is 5 lines high, the cursor was at the 3 line when
        # we started displaying a widget, and we want to move down 3 lines.
        # If we use a CSI code, the cursor will move down 2 lines
        # and hit the terminal border. So, we need to print '\n's instead,
        # so that the terminal could scroll its screen.
        assert s == "\x1b[J\n\n\n\n\x1b[m11\x1b[4A\x1b[1G"

        rc.prepare()
        rc.set_pos(0, 4)
        rc.write("22")
        rc.render()

        assert RcCompare.from_commands(ostream.getvalue()) == RcCompare(
            [
                "                    ",
                "                    ",
                "                    ",
                "                    ",
                "22                  ",
            ]
        )

        s = ostream.getvalue()[l:]
        l += len(s)

        # Now we know that the terminal won't scroll,
        # so we can use a CSI code to move down 5 lines at once.
        assert s == "\x1b[4B22\x1b[4A\x1b[1G"

    def test_write_text(self, ostream: io.StringIO, rc: yuio.widget.RenderContext):
        rc.set_pos(1, 1)
        rc.write_text(["Hello,", "world!"])
        rc.write("+")
        rc.render()

        assert RcCompare.from_commands(ostream.getvalue()) == RcCompare(
            [
                "                    ",
                " Hello,             ",
                " world!+            ",
                "                    ",
                "                    ",
            ]
        )

    def test_write_text_colors(
        self, ostream: io.StringIO, rc: yuio.widget.RenderContext
    ):
        rc.set_pos(1, 1)
        rc.write_text(
            [["Hello", yuio.color.Color.FORE_RED, ","], "world!"], color="green"
        )
        rc.write("+")
        rc.render()

        assert RcCompare.from_commands(ostream.getvalue()) == RcCompare(
            [
                "                    ",
                " Hello,             ",
                " world!+            ",
                "                    ",
                "                    ",
            ],
            [
                "                    ",
                " gggggr".ljust(20),
                " gggggg".ljust(20),
                "                    ",
                "                    ",
            ],
        )

    def test_the_canvas_measures_the_terminal_it_draws_on(
        self,
        term: yuio.term.Term,
        theme: yuio.theme.Theme,
        monkeypatch: pytest.MonkeyPatch,
    ):
        seen = []

        def spy(stream=None, /, fallback=(80, 24)):
            seen.append(stream)
            return os.terminal_size(fallback)

        monkeypatch.setattr(yuio.term, "get_tty_size", spy)

        rc = yuio.widget.RenderContext(term, theme)
        rc.prepare()

        assert seen == [term.ostream]


class TestRenderContextScopes:
    @pytest.fixture
    def rc(self, term):
        rules = {"task[status=running]": "red"}
        colors = {"red": yuio.color.Color.FORE_RED}
        theme = type(
            "Themed", (yuio.theme.Theme,), {"rules": rules, "colors": colors}
        )()
        rc = yuio.widget.RenderContext(term, theme)
        rc._override_wh = (20, 5)
        rc.prepare()
        return rc

    def test_a_string_context_starts_at_the_drawing_contexts_chain(self, rc):
        red = yuio.color.Color.FORE_RED
        assert rc.make_repr_context().get(yuio.theme.COLOR) == yuio.color.Color.NONE
        with rc.scope("task", status="running"):
            assert rc.get(yuio.theme.COLOR) == red
            assert rc.make_repr_context().get(yuio.theme.COLOR) == red
            assert rc.make_repr_context()._scope is rc._scope

    def test_the_key_covers_width_and_height(self, rc):
        whole = rc.cache_key
        hash(whole)
        with rc.frame(0, 0, width=10):
            narrow = rc.cache_key
        with rc.frame(0, 0, height=2):
            short = rc.cache_key
        assert len({whole, narrow, short}) == 3
        assert rc.cache_key == whole

    def test_the_key_covers_unicode_support(self, rc):
        def drawing(is_unicode):
            term = make_term(io.StringIO(), io.StringIO(), is_unicode=is_unicode)
            other = yuio.widget.RenderContext(term, rc.theme)
            other._override_wh = (20, 5)
            other.prepare()
            return other

        same, plain = drawing(True), drawing(False)
        with rc.scope("task"), same.scope("task"), plain.scope("task"):
            assert rc.cache_key == same.cache_key
            assert rc.cache_key != plain.cache_key

    @pytest.mark.parametrize("spec", ["msg/text:info", "task/log", "#ff8800"])
    def test_a_path_or_a_color_code_is_not_a_name(self, rc, spec):
        with pytest.raises(ValueError):
            rc.get_color(spec)
        with pytest.raises(ValueError):
            rc.write("x", color=spec)


_BLUE, _BOLD = yuio.color.Color.FORE_BLUE, yuio.color.Color.STYLE_BOLD


class TestWriteNamesItsColor:
    @pytest.fixture
    def theme(self) -> yuio.theme.Theme:
        class Boxes(_TestTheme):
            rules = {"box": "red", "box mark": "green"}

        return Boxes()

    @pytest.mark.parametrize(
        ("write", "colors"),
        [
            (lambda rc: rc.write("ab"), "rr"),
            (lambda rc: rc.write("ab", color="mark"), "gg"),
            (lambda rc: rc.write("ab", color=_BOLD), "RR"),
            (
                lambda rc: rc.write(
                    yuio.string.ColorizedString("a", _BLUE, "b", _BOLD, "c")
                ),
                "rbR",
            ),
            (lambda rc: rc.write_text(["ab"], color="mark"), "gg"),
        ],
    )
    def test_a_write_draws_in_the_color_it_names(self, ostream, rc, write, colors):
        with rc.scope("box"):
            write(rc)
        rc.render()
        assert (
            RcCompare.from_commands(ostream.getvalue()).colors[0][: len(colors)]
            == colors
        )

    def test_a_frame_draws_in_the_open_scope(self, ostream, rc):
        with rc.scope("box"), rc.frame(0, 1):
            rc.write("ab")
        rc.write("cd")
        rc.render()
        colors = RcCompare.from_commands(ostream.getvalue()).colors
        assert (colors[0][:2], colors[1][:2]) == ("  ", "rr")


class _Probe(yuio.widget.Widget[_t.Never]):
    node = None

    def layout(self, rc, /):
        return 1, 1

    def draw(self, rc, /):
        self.scope = rc._scope
        rc.write("x")


class _Keyed(yuio.widget.Widget[None]):
    def layout(self, rc, /):
        return 0, 0

    def draw(self, rc, /):
        pass

    @yuio.widget.bind("/", ctrl=True, show_in_inline_help=True)
    @yuio.widget.help(msg="find")
    def find(self):
        pass


class TestWidgetScope:
    def test_run_opens_widget_once(self, widget_checker, theme):
        theme.add_rule("widget", "red")
        probe = _Probe()
        widget_checker.expect_screen(["x".ljust(20)], colors=["r".ljust(20)])
        widget_checker.expect_widget_to_continue()
        widget_checker.check(yuio.widget.VerticalLayout(probe))
        assert probe.scope.path == (("widget", ()),)


class TestKeyLabels:
    def test_a_label_comes_from_its_slot_and_a_character_from_itself(
        self, widget_checker, theme
    ):
        # No selector can test `kbd[key=/]`, so `/` reads no label and shows itself.
        theme.add_rule("kbd[key=ctrl]", yuio.theme.KEY_LABEL("^"))
        widget_checker.expect_screen(["^/ find • f1 help".ljust(20)])
        widget_checker.expect_widget_to_continue()
        widget_checker.check(_Keyed())


class TestLine:
    def test_decoration_goes_before_the_text(
        self, widget_checker: WidgetChecker[yuio.widget.Line], theme
    ):
        theme.add_rule("box", yuio.theme.MARKER("> "))
        theme.add_rule("box > marker", "magenta")
        widget_checker.expect_screen(
            ["> Text 1 2 3 4 5 6 7"],
            colors=["mm" + " " * 18],
        )
        widget_checker.expect_widget_to_continue()

        line = yuio.widget.Line("Text 1 2 3 4 5 6 7 8 9 0", marker=True)
        widget_checker.check(yuio.widget.InScope(line, "box"))

    def test_simple(self, widget_checker: WidgetChecker[yuio.widget.Line]):
        widget_checker.expect_screen(
            [
                "Text                ",
                "                    ",
                "                    ",
                "                    ",
                "                    ",
            ],
        )
        widget_checker.expect_widget_to_continue()

        widget_checker.check(yuio.widget.Line("Text"))

    def test_long(self, widget_checker: WidgetChecker[yuio.widget.Line]):
        widget_checker.expect_screen(
            [
                "Text 1 2 3 4 5 6 7 8",
                "                    ",
                "                    ",
                "                    ",
                "                    ",
            ],
        )
        widget_checker.expect_widget_to_continue()

        widget_checker.check(yuio.widget.Line("Text 1 2 3 4 5 6 7 8 9 0"))

    def test_colorized_string(self, widget_checker: WidgetChecker[yuio.widget.Line]):
        widget_checker.expect_screen(
            [
                "Text blue           ",
                "                    ",
                "                    ",
                "                    ",
                "                    ",
            ],
            [
                "     bbbb           ",
                "                    ",
                "                    ",
                "                    ",
                "                    ",
            ],
        )
        widget_checker.expect_widget_to_continue()

        widget_checker.check(
            yuio.widget.Line(
                yuio.string.ColorizedString(
                    "Text ",
                    yuio.color.Color.FORE_BLUE,
                    "blue",
                )
            )
        )


class TestText:
    def test_decoration_indents_the_wrapped_lines(
        self, widget_checker: WidgetChecker[yuio.widget.Text], theme
    ):
        theme.add_rule("box", yuio.theme.MARKER("> "))
        theme.add_rule("box > marker", "magenta")
        widget_checker.expect_screen(
            [
                "> Text 1 2 3 4 5 6 7",
                "  8 9 0             ",
            ],
            colors=["mm" + " " * 18, " " * 20],
        )
        widget_checker.expect_widget_to_continue()

        text = yuio.widget.Text("Text 1 2 3 4 5 6 7 8 9 0", marker=True)
        widget_checker.check(yuio.widget.InScope(text, "box"))

    def test_simple(self, widget_checker: WidgetChecker[yuio.widget.Text]):
        widget_checker.expect_screen(
            [
                "Text                ",
                "                    ",
                "                    ",
                "                    ",
                "                    ",
            ],
        )
        widget_checker.expect_widget_to_continue()

        widget_checker.check(yuio.widget.Text("Text"))

    def test_multiline(self, widget_checker: WidgetChecker[yuio.widget.Text]):
        widget_checker.expect_screen(
            [
                "Text 1              ",
                "Text 2              ",
                "                    ",
                "                    ",
                "                    ",
            ],
        )
        widget_checker.expect_widget_to_continue()

        widget_checker.check(yuio.widget.Text("Text 1\nText 2"))

    def test_long(self, widget_checker: WidgetChecker[yuio.widget.Text]):
        widget_checker.expect_screen(
            [
                "Text 1 2 3 4 5 6 7 8",
                "9 0                 ",
                "                    ",
                "                    ",
                "                    ",
            ],
        )
        widget_checker.expect_widget_to_continue()

        widget_checker.check(yuio.widget.Text("Text 1 2 3 4 5 6 7 8 9 0"))

    def test_colorized_string(self, widget_checker: WidgetChecker[yuio.widget.Text]):
        widget_checker.expect_screen(
            [
                "Text blue           ",
                "                    ",
                "                    ",
                "                    ",
                "                    ",
            ],
            [
                "     bbbb           ",
                "                    ",
                "                    ",
                "                    ",
                "                    ",
            ],
        )
        widget_checker.expect_widget_to_continue()

        widget_checker.check(
            yuio.widget.Text(
                yuio.string.ColorizedString(
                    "Text ",
                    yuio.color.Color.FORE_BLUE,
                    "blue",
                )
            )
        )


class _Counting:
    renders = 0

    def __colorized_str__(self, ctx):
        self.renders += 1
        return yuio.string.ColorizedString("text")


class TestLineAndText:
    @pytest.mark.parametrize("cls", [yuio.widget.Line, yuio.widget.Text])
    def test_text_is_built_again_only_when_the_key_changes(self, rc, cls):
        text = _Counting()
        widget = cls(text)
        # The frame step goes last: a step after it would rebuild on width alone.
        steps = [
            contextlib.nullcontext(),
            contextlib.nullcontext(),
            rc.scope("box"),
            rc.frame(0, 0, width=10),
        ]
        for step, renders in zip(steps, [1, 1, 2, 3]):
            with step:
                widget.layout(rc)
                widget.draw(rc)
            assert text.renders == renders

    @pytest.mark.parametrize("cls", [yuio.widget.Line, yuio.widget.Text])
    def test_a_new_text_is_drawn(self, ostream, rc, cls):
        widget = cls("old")
        for text in ("old", "new"):
            widget.text = text
            rc.prepare()
            widget.layout(rc)
            widget.draw(rc)
            rc.render()
            drawn = RcCompare.from_commands(ostream.getvalue())
            assert drawn.screen[0].rstrip() == text

    @pytest.mark.parametrize("cls", [yuio.widget.Line, yuio.widget.Text])
    @pytest.mark.parametrize(
        ("kwargs", "line"), [({}, "Text"), ({"marker": True}, "! Text")]
    )
    def test_the_marker_is_drawn_on_request(
        self, widget_checker, theme, cls, kwargs, line
    ):
        theme.add_rule("widget", yuio.theme.MARKER("! "))
        widget_checker.expect_screen([line.ljust(20)])
        widget_checker.expect_widget_to_continue()
        widget_checker.check(cls("Text", **kwargs))


class TestInScope:
    def test_the_widget_draws_inside_the_scopes(self, widget_checker, theme):
        theme.add_rule("box > row[n=1]", ["red", yuio.theme.MARKER("! ")])
        widget_checker.expect_screen(["! Text".ljust(20)], colors=["rrrrrr" + " " * 14])
        widget_checker.expect_widget_to_continue()
        text = yuio.widget.Text("Text", marker=True)
        widget_checker.check(yuio.widget.InScope(text, "box", "row", n=1))

    def test_a_chain_with_attributes_on_every_scope(self, widget_checker, theme):
        theme.add_rule("box[kind=a] > row[n=1]", "red")
        widget_checker.expect_screen(["Text".ljust(20)], colors=["rrrr" + " " * 16])
        widget_checker.expect_widget_to_continue()
        widget_checker.check(
            yuio.widget.InScope(
                yuio.widget.Text("Text"), ("box", {"kind": "a"}), ("row", {"n": 1})
            )
        )

    def test_the_widget_gets_events_and_shows_its_help(self, widget_checker):
        widget_checker.expect_screen(["> x".ljust(20), "f1 help".ljust(20)])
        widget_checker.key(yuio.widget.Key.ENTER)
        result = widget_checker.check(
            yuio.widget.InScope(yuio.widget.Input(text="x"), "box")
        )
        assert result == "x"

    @pytest.mark.parametrize(("scopes", "attrs", "error"), BAD_SCOPES)
    def test_a_bad_scope_raises_when_the_widget_is_made(self, scopes, attrs, error):
        with pytest.raises(error):
            yuio.widget.InScope(yuio.widget.Empty(), *scopes, **attrs)


class TestScopeChange:
    @pytest.fixture
    def theme(self) -> yuio.theme.Theme:
        class States(_TestTheme):
            rules = {
                "input": "green",
                "input placeholder": "blue",
                "form[state=bad] input": "red",
                "form[state=bad] input placeholder": "yellow",
                "form[state=bad] option[active=yes]": yuio.theme.MARKER("=====> "),
                "form[state=bad] option[selected=yes]": yuio.theme.CHECK_MARK("[yes] "),
            }

        return States()

    @pytest.fixture
    def width(self) -> int:
        return 40

    def draw(self, ostream, rc, widget, state) -> RcCompare:
        rc.prepare()
        with rc.scope("form", state=state):
            widget.layout(rc)
            widget.draw(rc)
        rc.render()
        return RcCompare.from_commands(ostream.getvalue(), 40)

    @pytest.mark.parametrize(
        ("kwargs", "ok", "bad"),
        [({"text": "type"}, "gggg", "rrrr"), ({"placeholder": "type"}, "bbbb", "yyyy")],
    )
    def test_an_input_takes_the_colors_of_the_scope_it_is_drawn_in(
        self, ostream, rc, kwargs, ok, bad
    ):
        widget = yuio.widget.Input(**kwargs)
        for state, colors in [("ok", ok), ("bad", bad), ("ok", ok)]:
            drawn = self.draw(ostream, rc, widget, state)
            assert _cells(drawn, 0, "type") == colors

    @pytest.mark.parametrize(
        ("checkable", "ok", "bad"),
        [
            (False, "> first [comment]", "=====> first   [comment]"),
            (True, "> ◉ first   [comment]", "=====> [yes] first   [comment]"),
        ],
    )
    def test_a_grid_fits_its_columns_to_the_marks_of_the_scope_it_is_drawn_in(
        self, ostream, rc, checkable, ok, bad
    ):
        option = yuio.widget.Option(0, "first", comment="comment", selected=checkable)
        widget = yuio.widget.Grid([option], checkable=checkable)
        for state, line in [("ok", ok), ("bad", bad), ("ok", ok)]:
            drawn = self.draw(ostream, rc, widget, state)
            assert drawn.screen[0].rstrip() == line

    def test_a_grid_drops_a_column_when_its_marks_get_wider(self, ostream, rc):
        options = [yuio.widget.Option(i, f"option{i}") for i in range(6)]
        widget = yuio.widget.Grid(options, min_rows=None)
        columns = []
        for state in ["ok", "bad", "ok"]:
            drawn = self.draw(ostream, rc, widget, state)
            columns.append(drawn.screen[0].count("option"))
        assert columns == [3, 2, 3]


class TestInput:
    def test_simple(self, widget_checker: WidgetChecker[yuio.widget.Input]):
        widget_checker.expect_screen(
            [
                ">                   ",
                "f1 help             ",
                "                    ",
                "                    ",
                "                    ",
            ]
        )
        widget_checker.expect_widget_to_continue()

        widget_checker.check(yuio.widget.Input())

    def test_placeholder(self, widget_checker: WidgetChecker[yuio.widget.Input]):
        widget_checker.expect_screen(
            [
                "> type something    ",
                "f1 help             ",
                "                    ",
                "                    ",
                "                    ",
            ]
        )
        widget_checker.text("foo bar")
        widget_checker.expect_screen(
            [
                "> foo bar           ",
                "f1 help             ",
                "                    ",
                "                    ",
                "                    ",
            ]
        )
        widget_checker.expect_widget_to_continue()

        widget_checker.check(yuio.widget.Input(placeholder="type something"))

    def test_decoration(self, widget_checker: WidgetChecker[yuio.widget.Input], theme):
        theme.add_rule("input", yuio.theme.MARKER("//= "))
        widget_checker.expect_screen(
            [
                "//=                 ",
                "f1 help             ",
                "                    ",
                "                    ",
                "                    ",
            ]
        )
        widget_checker.expect_widget_to_continue()

        widget_checker.check(yuio.widget.Input())

    def test_no_decoration(
        self, widget_checker: WidgetChecker[yuio.widget.Input], theme
    ):
        theme.add_rule("input", yuio.theme.MARKER(""))
        widget_checker.expect_screen(
            [
                "                    ",
                "f1 help             ",
                "                    ",
                "                    ",
                "                    ",
            ]
        )
        widget_checker.text("foo bar")
        widget_checker.expect_screen(
            [
                "foo bar             ",
                "f1 help             ",
                "                    ",
                "                    ",
                "                    ",
            ]
        )
        widget_checker.expect_widget_to_continue()

        widget_checker.check(yuio.widget.Input())

    def test_single_line(self, widget_checker: WidgetChecker[yuio.widget.Input]):
        widget_checker.expect_screen(
            [
                "> hello             ",
                "f1 help             ",
                "                    ",
                "                    ",
                "                    ",
            ]
        )
        widget_checker.text(", world")
        widget_checker.expect_screen(
            [
                "> hello, world      ",
                "f1 help             ",
                "                    ",
                "                    ",
                "                    ",
            ]
        )
        widget_checker.key(yuio.widget.Key.TAB)
        widget_checker.paste("\t\n:P")
        widget_checker.expect_screen(
            [
                "> hello, world   :P ",
                "f1 help             ",
                "                    ",
                "                    ",
                "                    ",
            ]
        )
        widget_checker.key(yuio.widget.Key.ENTER)

        result = widget_checker.check(yuio.widget.Input(text="hello"))
        assert result == "hello, world   :P"

    def test_multiple_lines(self, widget_checker: WidgetChecker[yuio.widget.Input]):
        widget_checker.expect_screen(
            [
                "> hello             ",
                "f1 help             ",
                "                    ",
                "                    ",
                "                    ",
            ]
        )
        widget_checker.text(",")
        widget_checker.expect_screen(
            [
                "> hello,            ",
                "f1 help             ",
                "                    ",
                "                    ",
                "                    ",
            ]
        )
        widget_checker.key(yuio.widget.Key.ENTER)
        widget_checker.expect_screen(
            [
                "> hello,            ",
                "                    ",
                "f1 help             ",
                "                    ",
                "                    ",
            ]
        )
        widget_checker.text("world")
        widget_checker.expect_screen(
            [
                "> hello,            ",
                "  world             ",
                "f1 help             ",
                "                    ",
                "                    ",
            ]
        )
        widget_checker.key(yuio.widget.Key.TAB)
        widget_checker.paste("\t:D\n:P")
        widget_checker.expect_screen(
            [
                "> hello,            ",
                "  world  :D         ",
                "  :P                ",
                "f1 help             ",
                "                    ",
            ]
        )
        widget_checker.key(yuio.widget.Key.ENTER, alt=True)

        result = widget_checker.check(
            yuio.widget.Input(text="hello", allow_multiline=True)
        )
        assert result == "hello,\nworld  :D\n:P"

    def test_special_characters(self, widget_checker: WidgetChecker[yuio.widget.Input]):
        widget_checker.expect_screen(
            [
                "> hello             ",
                "f1 help             ",
                "                    ",
                "                    ",
                "                    ",
            ]
        )
        widget_checker.text(",")
        widget_checker.expect_screen(
            [
                "> hello,            ",
                "f1 help             ",
                "                    ",
                "                    ",
                "                    ",
            ]
        )
        widget_checker.text(" world")
        widget_checker.expect_screen(
            [
                "> hello, world      ",
                "f1 help             ",
                "                    ",
                "                    ",
                "                    ",
            ]
        )
        widget_checker.key(yuio.widget.Key.TAB)
        widget_checker.paste("\t\a:D\n:P")
        widget_checker.expect_screen(
            [
                "> hello, world\\t\\t\\a",
                "  :D :P             ",
                "f1 help             ",
                "                    ",
                "                    ",
            ]
        )
        widget_checker.key(yuio.widget.Key.ENTER)

        result = widget_checker.check(
            yuio.widget.Input(text="hello", allow_special_characters=True)
        )
        assert result == "hello, world\t\t\a:D :P"

    def test_long_word_break(self, widget_checker: WidgetChecker[yuio.widget.Input]):
        widget_checker.expect_screen(
            [
                "> xxxxxxxxxxxxxxxxxx",
                "f1 help             ",
                "                    ",
                "                    ",
                "                    ",
            ]
        )
        widget_checker.expect_widget_to_continue()

        widget_checker.check(yuio.widget.Input(text="xxxxxxxxxxxxxxxxxx", pos=0))

    def test_long_word_break_cursor_at_the_end(
        self, widget_checker: WidgetChecker[yuio.widget.Input]
    ):
        widget_checker.expect_screen(
            [
                "> xxxxxxxxxxxxxxxxxx",
                "                    ",
                "f1 help             ",
                "                    ",
                "                    ",
            ]
        )
        widget_checker.expect_widget_to_continue()

        widget_checker.check(yuio.widget.Input(text="xxxxxxxxxxxxxxxxxx", pos=18))

    def test_longer_word_break(self, widget_checker: WidgetChecker[yuio.widget.Input]):
        widget_checker.expect_screen(
            [
                "> xxxxxxxxxxxxxxxxxx",
                "  xx                ",
                "f1 help             ",
                "                    ",
                "                    ",
            ]
        )
        widget_checker.expect_widget_to_continue()

        widget_checker.check(yuio.widget.Input(text="xxxxxxxxxxxxxxxxxxxx"))

    @pytest.mark.parametrize(
        ("text", "pos", "cursor_pos", "events"),
        [
            (
                "foo bar qux duo",
                7,
                (7 + 2, 0),
                [
                    (
                        yuio.widget.KeyboardEvent("b", ctrl=True),
                        6,
                        (6 + 2, 0),
                    ),
                ],
            ),
            (
                "f\nx",
                3,
                (1 + 2, 1),
                [
                    (
                        yuio.widget.KeyboardEvent(yuio.widget.Key.ARROW_LEFT),
                        2,
                        (0 + 2, 1),
                    ),
                    (
                        yuio.widget.KeyboardEvent(yuio.widget.Key.ARROW_LEFT),
                        1,
                        (1 + 2, 0),
                    ),
                    (
                        yuio.widget.KeyboardEvent(yuio.widget.Key.ARROW_LEFT),
                        0,
                        (0 + 2, 0),
                    ),
                    (
                        yuio.widget.KeyboardEvent(yuio.widget.Key.ARROW_LEFT),
                        0,
                        (0 + 2, 0),
                    ),
                ],
            ),
            (
                "foo bar qux duo",
                7,
                (7 + 2, 0),
                [
                    (
                        yuio.widget.KeyboardEvent("f", ctrl=True),
                        8,
                        (8 + 2, 0),
                    ),
                ],
            ),
            (
                "f\nx",
                0,
                (0 + 2, 0),
                [
                    (
                        yuio.widget.KeyboardEvent(yuio.widget.Key.ARROW_RIGHT),
                        1,
                        (1 + 2, 0),
                    ),
                    (
                        yuio.widget.KeyboardEvent(yuio.widget.Key.ARROW_RIGHT),
                        2,
                        (0 + 2, 1),
                    ),
                    (
                        yuio.widget.KeyboardEvent(yuio.widget.Key.ARROW_RIGHT),
                        3,
                        (1 + 2, 1),
                    ),
                    (
                        yuio.widget.KeyboardEvent(yuio.widget.Key.ARROW_RIGHT),
                        3,
                        (1 + 2, 1),
                    ),
                ],
            ),
            (
                "foo bar qux duo",
                7,
                (7 + 2, 0),
                [
                    (
                        yuio.widget.KeyboardEvent("b", alt=True),
                        4,
                        (4 + 2, 0),
                    ),
                ],
            ),
            (
                "foo   bar baz",
                13,
                (13 + 2, 0),
                [
                    (
                        yuio.widget.KeyboardEvent(yuio.widget.Key.ARROW_LEFT, alt=True),
                        10,
                        (10 + 2, 0),
                    ),
                    (
                        yuio.widget.KeyboardEvent(yuio.widget.Key.ARROW_LEFT, alt=True),
                        6,
                        (6 + 2, 0),
                    ),
                    (
                        yuio.widget.KeyboardEvent(yuio.widget.Key.ARROW_LEFT, alt=True),
                        0,
                        (0 + 2, 0),
                    ),
                    (
                        yuio.widget.KeyboardEvent(yuio.widget.Key.ARROW_LEFT, alt=True),
                        0,
                        (0 + 2, 0),
                    ),
                ],
            ),
            (
                "foo  \n  bar  \nbaz\n  qux\nduo",
                27,
                (3 + 2, 4),
                [
                    (
                        yuio.widget.KeyboardEvent(yuio.widget.Key.ARROW_LEFT, alt=True),
                        24,
                        (0 + 2, 4),
                    ),
                    (
                        yuio.widget.KeyboardEvent(yuio.widget.Key.ARROW_LEFT, alt=True),
                        20,
                        (2 + 2, 3),
                    ),
                    (
                        yuio.widget.KeyboardEvent(yuio.widget.Key.ARROW_LEFT, alt=True),
                        18,
                        (0 + 2, 3),
                    ),
                    (
                        yuio.widget.KeyboardEvent(yuio.widget.Key.ARROW_LEFT, alt=True),
                        14,
                        (0 + 2, 2),
                    ),
                    (
                        yuio.widget.KeyboardEvent(yuio.widget.Key.ARROW_LEFT, alt=True),
                        8,
                        (2 + 2, 1),
                    ),
                    (
                        yuio.widget.KeyboardEvent(yuio.widget.Key.ARROW_LEFT, alt=True),
                        6,
                        (0 + 2, 1),
                    ),
                    (
                        yuio.widget.KeyboardEvent(yuio.widget.Key.ARROW_LEFT, alt=True),
                        0,
                        (0 + 2, 0),
                    ),
                    (
                        yuio.widget.KeyboardEvent(yuio.widget.Key.ARROW_LEFT, alt=True),
                        0,
                        (0 + 2, 0),
                    ),
                ],
            ),
            (
                "foo bar",
                4,
                (4 + 2, 0),
                [
                    (
                        yuio.widget.KeyboardEvent(yuio.widget.Key.ARROW_LEFT, alt=True),
                        0,
                        (0 + 2, 0),
                    ),
                ],
            ),
            (
                "foo bar",
                5,
                (5 + 2, 0),
                [
                    (
                        yuio.widget.KeyboardEvent(yuio.widget.Key.ARROW_LEFT, alt=True),
                        4,
                        (4 + 2, 0),
                    ),
                ],
            ),
            (
                "foo bar",
                6,
                (6 + 2, 0),
                [
                    (
                        yuio.widget.KeyboardEvent(yuio.widget.Key.ARROW_LEFT, alt=True),
                        4,
                        (4 + 2, 0),
                    ),
                ],
            ),
            (
                "foo bar qux duo",
                7,
                (7 + 2, 0),
                [
                    (
                        yuio.widget.KeyboardEvent("f", alt=True),
                        11,
                        (11 + 2, 0),
                    ),
                ],
            ),
            (
                "foo   bar baz",
                0,
                (0 + 2, 0),
                [
                    (
                        yuio.widget.KeyboardEvent(
                            yuio.widget.Key.ARROW_RIGHT, alt=True
                        ),
                        3,
                        (3 + 2, 0),
                    ),
                    (
                        yuio.widget.KeyboardEvent(
                            yuio.widget.Key.ARROW_RIGHT, alt=True
                        ),
                        9,
                        (9 + 2, 0),
                    ),
                    (
                        yuio.widget.KeyboardEvent(
                            yuio.widget.Key.ARROW_RIGHT, alt=True
                        ),
                        13,
                        (13 + 2, 0),
                    ),
                    (
                        yuio.widget.KeyboardEvent(
                            yuio.widget.Key.ARROW_RIGHT, alt=True
                        ),
                        13,
                        (13 + 2, 0),
                    ),
                ],
            ),
            (
                "foo  \n  bar  \nbaz\n  qux\nduo",
                0,
                (0 + 2, 0),
                [
                    (
                        yuio.widget.KeyboardEvent(
                            yuio.widget.Key.ARROW_RIGHT, alt=True
                        ),
                        3,
                        (3 + 2, 0),
                    ),
                    (
                        yuio.widget.KeyboardEvent(
                            yuio.widget.Key.ARROW_RIGHT, alt=True
                        ),
                        5,
                        (5 + 2, 0),
                    ),
                    (
                        yuio.widget.KeyboardEvent(
                            yuio.widget.Key.ARROW_RIGHT, alt=True
                        ),
                        11,
                        (5 + 2, 1),
                    ),
                    (
                        yuio.widget.KeyboardEvent(
                            yuio.widget.Key.ARROW_RIGHT, alt=True
                        ),
                        13,
                        (7 + 2, 1),
                    ),
                    (
                        yuio.widget.KeyboardEvent(
                            yuio.widget.Key.ARROW_RIGHT, alt=True
                        ),
                        17,
                        (3 + 2, 2),
                    ),
                    (
                        yuio.widget.KeyboardEvent(
                            yuio.widget.Key.ARROW_RIGHT, alt=True
                        ),
                        23,
                        (5 + 2, 3),
                    ),
                    (
                        yuio.widget.KeyboardEvent(
                            yuio.widget.Key.ARROW_RIGHT, alt=True
                        ),
                        27,
                        (3 + 2, 4),
                    ),
                    (
                        yuio.widget.KeyboardEvent(
                            yuio.widget.Key.ARROW_RIGHT, alt=True
                        ),
                        27,
                        (3 + 2, 4),
                    ),
                ],
            ),
            (
                "foo bar",
                3,
                (3 + 2, 0),
                [
                    (
                        yuio.widget.KeyboardEvent(
                            yuio.widget.Key.ARROW_RIGHT, alt=True
                        ),
                        7,
                        (7 + 2, 0),
                    ),
                ],
            ),
            (
                "foo bar",
                2,
                (2 + 2, 0),
                [
                    (
                        yuio.widget.KeyboardEvent(
                            yuio.widget.Key.ARROW_RIGHT, alt=True
                        ),
                        3,
                        (3 + 2, 0),
                    ),
                ],
            ),
            (
                "foo bar",
                1,
                (1 + 2, 0),
                [
                    (
                        yuio.widget.KeyboardEvent(
                            yuio.widget.Key.ARROW_RIGHT, alt=True
                        ),
                        3,
                        (3 + 2, 0),
                    ),
                ],
            ),
            (
                "foo bar qux duo",
                7,
                (7 + 2, 0),
                [
                    (
                        yuio.widget.KeyboardEvent("a", ctrl=True),
                        0,
                        (0 + 2, 0),
                    ),
                ],
            ),
            (
                "foo bar qux duo",
                7,
                (7 + 2, 0),
                [
                    (
                        yuio.widget.KeyboardEvent(yuio.widget.Key.HOME),
                        0,
                        (0 + 2, 0),
                    ),
                ],
            ),
            (
                "foo bar\nqux duo\nbrown fox",
                11,
                (3 + 2, 1),
                [
                    (
                        yuio.widget.KeyboardEvent(yuio.widget.Key.HOME),
                        8,
                        (0 + 2, 1),
                    ),
                    (
                        yuio.widget.KeyboardEvent(yuio.widget.Key.HOME),
                        8,
                        (0 + 2, 1),
                    ),
                    (
                        yuio.widget.KeyboardEvent(yuio.widget.Key.ARROW_LEFT),
                        7,
                        (7 + 2, 0),
                    ),
                    (
                        yuio.widget.KeyboardEvent(yuio.widget.Key.HOME),
                        0,
                        (0 + 2, 0),
                    ),
                    (
                        yuio.widget.KeyboardEvent(yuio.widget.Key.HOME),
                        0,
                        (0 + 2, 0),
                    ),
                ],
            ),
            (
                "foo bar qux duo",
                7,
                (7 + 2, 0),
                [
                    (
                        yuio.widget.KeyboardEvent("e", ctrl=True),
                        15,
                        (15 + 2, 0),
                    ),
                ],
            ),
            (
                "foo bar qux duo",
                7,
                (7 + 2, 0),
                [
                    (
                        yuio.widget.KeyboardEvent(yuio.widget.Key.END),
                        15,
                        (15 + 2, 0),
                    ),
                ],
            ),
            (
                "foo bar\nqux duo\nbrown fox",
                11,
                (3 + 2, 1),
                [
                    (
                        yuio.widget.KeyboardEvent(yuio.widget.Key.END),
                        15,
                        (7 + 2, 1),
                    ),
                    (
                        yuio.widget.KeyboardEvent(yuio.widget.Key.END),
                        15,
                        (7 + 2, 1),
                    ),
                    (
                        yuio.widget.KeyboardEvent(yuio.widget.Key.ARROW_RIGHT),
                        16,
                        (0 + 2, 2),
                    ),
                    (
                        yuio.widget.KeyboardEvent(yuio.widget.Key.END),
                        25,
                        (9 + 2, 2),
                    ),
                    (
                        yuio.widget.KeyboardEvent(yuio.widget.Key.END),
                        25,
                        (9 + 2, 2),
                    ),
                ],
            ),
            (
                "foo bar qux duo",
                7,
                (7 + 2, 0),
                [
                    (
                        yuio.widget.KeyboardEvent("p", ctrl=True),
                        0,
                        (0 + 2, 0),
                    ),
                ],
            ),
            (
                "foo bar qux duo",
                7,
                (7 + 2, 0),
                [
                    (
                        yuio.widget.KeyboardEvent(yuio.widget.Key.ARROW_UP),
                        0,
                        (0 + 2, 0),
                    ),
                ],
            ),
            (
                "foo bar\nqux duo\nbrown fox",
                11,
                (3 + 2, 1),
                [
                    (
                        yuio.widget.KeyboardEvent(yuio.widget.Key.ARROW_UP),
                        3,
                        (3 + 2, 0),
                    ),
                    (
                        yuio.widget.KeyboardEvent(yuio.widget.Key.ARROW_UP),
                        0,
                        (0 + 2, 0),
                    ),
                    (
                        yuio.widget.KeyboardEvent(yuio.widget.Key.ARROW_UP),
                        0,
                        (0 + 2, 0),
                    ),
                ],
            ),
            (
                "😊 bar\nqux 🙃\nbrown fox",
                9,
                (3 + 2, 1),
                [
                    (
                        yuio.widget.KeyboardEvent(yuio.widget.Key.ARROW_UP),
                        2,
                        (3 + 2, 0),
                    ),
                    (
                        yuio.widget.KeyboardEvent(yuio.widget.Key.ARROW_UP),
                        0,
                        (0 + 2, 0),
                    ),
                    (
                        yuio.widget.KeyboardEvent(yuio.widget.Key.ARROW_UP),
                        0,
                        (0 + 2, 0),
                    ),
                ],
            ),
            (
                "foo bar qux duo",
                7,
                (7 + 2, 0),
                [
                    (
                        yuio.widget.KeyboardEvent("n", ctrl=True),
                        15,
                        (15 + 2, 0),
                    ),
                ],
            ),
            (
                "foo bar qux duo",
                7,
                (7 + 2, 0),
                [
                    (
                        yuio.widget.KeyboardEvent(yuio.widget.Key.ARROW_DOWN),
                        15,
                        (15 + 2, 0),
                    ),
                ],
            ),
            (
                "foo bar\nqux duo\nbrown fox",
                11,
                (3 + 2, 1),
                [
                    (
                        yuio.widget.KeyboardEvent(yuio.widget.Key.ARROW_DOWN),
                        19,
                        (3 + 2, 2),
                    ),
                    (
                        yuio.widget.KeyboardEvent(yuio.widget.Key.ARROW_DOWN),
                        25,
                        (9 + 2, 2),
                    ),
                    (
                        yuio.widget.KeyboardEvent(yuio.widget.Key.ARROW_DOWN),
                        25,
                        (9 + 2, 2),
                    ),
                ],
            ),
            (
                "foo bar\nqux 🙃\n😊own fox",
                11,
                (3 + 2, 1),
                [
                    (
                        yuio.widget.KeyboardEvent(yuio.widget.Key.ARROW_DOWN),
                        16,
                        (3 + 2, 2),
                    ),
                    (
                        yuio.widget.KeyboardEvent(yuio.widget.Key.ARROW_DOWN),
                        22,
                        (9 + 2, 2),
                    ),
                    (
                        yuio.widget.KeyboardEvent(yuio.widget.Key.ARROW_DOWN),
                        22,
                        (9 + 2, 2),
                    ),
                ],
            ),
            (
                "xx\ayy",
                0,
                (0 + 2, 0),
                [
                    (
                        yuio.widget.KeyboardEvent(yuio.widget.Key.ARROW_RIGHT),
                        1,
                        (1 + 2, 0),
                    ),
                    (
                        yuio.widget.KeyboardEvent(yuio.widget.Key.ARROW_RIGHT),
                        2,
                        (2 + 2, 0),
                    ),
                    (
                        yuio.widget.KeyboardEvent(yuio.widget.Key.ARROW_RIGHT),
                        3,
                        (4 + 2, 0),
                    ),
                    (
                        yuio.widget.KeyboardEvent(yuio.widget.Key.ARROW_RIGHT),
                        4,
                        (5 + 2, 0),
                    ),
                ],
            ),
            (
                "\ayy",
                0,
                (0 + 2, 0),
                [
                    (
                        yuio.widget.KeyboardEvent(yuio.widget.Key.ARROW_RIGHT),
                        1,
                        (2 + 2, 0),
                    ),
                    (
                        yuio.widget.KeyboardEvent(yuio.widget.Key.ARROW_RIGHT),
                        2,
                        (3 + 2, 0),
                    ),
                    (
                        yuio.widget.KeyboardEvent(yuio.widget.Key.ARROW_RIGHT),
                        3,
                        (4 + 2, 0),
                    ),
                ],
            ),
        ],
    )
    def test_move(
        self,
        widget_checker: WidgetChecker[yuio.widget.Input],
        text: str,
        pos: int,
        cursor_pos: tuple[int, int],
        events: list[tuple[yuio.widget.KeyboardEvent, int, tuple[int, int]]],
    ):
        widget = yuio.widget.Input(text=text, pos=pos)

        widget_checker.expect_screen(cursor_x=cursor_pos[0], cursor_y=cursor_pos[1])
        for event, end_pos, (end_x, end_y) in events:
            widget_checker.keyboard_event(event)
            widget_checker.expect_widget_eq(lambda widget: widget.pos, end_pos)
            widget_checker.expect_screen(cursor_x=end_x, cursor_y=end_y)
        widget_checker.expect_widget_to_continue()
        widget_checker.check(widget)

    @pytest.mark.parametrize("undo_method", ["undo", "yank"])
    @pytest.mark.parametrize(
        ("text", "pos", "cursor_pos", "event", "end_text", "end_pos", "end_cursor_pos"),
        [
            (
                "foobar",
                3,
                (3 + 2, 0),
                yuio.widget.KeyboardEvent("h", ctrl=True),
                "fobar",
                2,
                (2 + 2, 0),
            ),
            (
                "foobar",
                3,
                (3 + 2, 0),
                yuio.widget.KeyboardEvent(yuio.widget.Key.BACKSPACE),
                "fobar",
                2,
                (2 + 2, 0),
            ),
            (
                "foobar",
                3,
                (3 + 2, 0),
                yuio.widget.KeyboardEvent(yuio.widget.Key.DELETE),
                "fooar",
                3,
                (3 + 2, 0),
            ),
            (
                "foobar",
                3,
                (3 + 2, 0),
                yuio.widget.KeyboardEvent("w", ctrl=True),
                "bar",
                0,
                (0 + 2, 0),
            ),
            (
                "foobar",
                3,
                (3 + 2, 0),
                yuio.widget.KeyboardEvent(yuio.widget.Key.BACKSPACE, alt=True),
                "bar",
                0,
                (0 + 2, 0),
            ),
            (
                "foobar",
                3,
                (3 + 2, 0),
                yuio.widget.KeyboardEvent("d", alt=True),
                "foo",
                3,
                (3 + 2, 0),
            ),
            (
                "foobar",
                3,
                (3 + 2, 0),
                yuio.widget.KeyboardEvent(yuio.widget.Key.DELETE, alt=True),
                "foo",
                3,
                (3 + 2, 0),
            ),
            (
                "foo\nbar qux\nduo",
                7,
                (3 + 2, 1),
                yuio.widget.KeyboardEvent("u", ctrl=True),
                "foo\n qux\nduo",
                4,
                (0 + 2, 1),
            ),
            (
                "foo\nbar qux\nduo",
                7,
                (3 + 2, 1),
                yuio.widget.KeyboardEvent("k", ctrl=True),
                "foo\nbar\nduo",
                7,
                (3 + 2, 1),
            ),
        ],
    )
    def test_modify(
        self,
        widget_checker: WidgetChecker[yuio.widget.Input],
        undo_method: _t.Literal["undo", "yank"],
        text: str,
        pos: int,
        cursor_pos: tuple[int, int],
        event: yuio.widget.KeyboardEvent,
        end_text: str,
        end_pos: int,
        end_cursor_pos: tuple[int, int],
    ):
        no_yank = undo_method == "yank" and event in [
            yuio.widget.KeyboardEvent("h", ctrl=True),
            yuio.widget.KeyboardEvent(yuio.widget.Key.BACKSPACE),
            yuio.widget.KeyboardEvent(yuio.widget.Key.DELETE),
        ]

        widget = yuio.widget.Input(text=text, pos=pos)

        widget_checker.expect_screen(cursor_x=cursor_pos[0], cursor_y=cursor_pos[1])
        widget_checker.keyboard_event(event)
        widget_checker.expect_widget_eq(lambda widget: widget.text, end_text)
        widget_checker.expect_widget_eq(lambda widget: widget.pos, end_pos)
        widget_checker.expect_screen(
            cursor_x=end_cursor_pos[0], cursor_y=end_cursor_pos[1]
        )
        if undo_method == "undo":
            widget_checker.key("-", ctrl=True)
            widget_checker.expect_widget_eq(lambda widget: widget.text, text)
            widget_checker.expect_widget_eq(lambda widget: widget.pos, pos)
            widget_checker.expect_screen(cursor_x=cursor_pos[0], cursor_y=cursor_pos[1])
        else:
            widget_checker.key("y", ctrl=True)
            if no_yank:
                widget_checker.expect_widget_eq(lambda widget: widget.text, end_text)
            else:
                widget_checker.expect_widget_eq(lambda widget: widget.text, text)
        widget_checker.expect_widget_to_continue()
        widget_checker.check(widget)

    @pytest.mark.parametrize(
        ("text", "pos", "widget_checker"),
        [
            # Undo single char
            (
                "foobar",
                3,
                (
                    WidgetChecker[yuio.widget.Input]()
                    .text("X")
                    .expect_widget_eq(lambda widget: widget.text, "fooXbar")
                    .expect_widget_eq(lambda widget: widget.pos, 4)
                    .key("-", ctrl=True)
                    .expect_widget_eq(lambda widget: widget.text, "foobar")
                    .expect_widget_eq(lambda widget: widget.pos, 3)
                    .expect_widget_to_continue()
                ),
            ),
            # Undo multiple chars
            (
                "foobar",
                3,
                (
                    WidgetChecker[yuio.widget.Input]()
                    .text("XYZ")
                    .expect_widget_eq(lambda widget: widget.text, "fooXYZbar")
                    .expect_widget_eq(lambda widget: widget.pos, 6)
                    .key("-", ctrl=True)
                    .expect_widget_eq(lambda widget: widget.text, "foobar")
                    .expect_widget_eq(lambda widget: widget.pos, 3)
                    .expect_widget_to_continue()
                ),
            ),
            # Undo multiple chars with whitespaces
            (
                "foobar",
                3,
                (
                    WidgetChecker[yuio.widget.Input]()
                    .text("X Y Z")
                    .expect_widget_eq(lambda widget: widget.text, "fooX Y Zbar")
                    .expect_widget_eq(lambda widget: widget.pos, 8)
                    .key("-", ctrl=True)
                    .expect_widget_eq(lambda widget: widget.text, "fooX Ybar")
                    .expect_widget_eq(lambda widget: widget.pos, 6)
                    .key("-", ctrl=True)
                    .expect_widget_eq(lambda widget: widget.text, "fooXbar")
                    .expect_widget_eq(lambda widget: widget.pos, 4)
                    .key("-", ctrl=True)
                    .expect_widget_eq(lambda widget: widget.text, "foobar")
                    .expect_widget_eq(lambda widget: widget.pos, 3)
                    .expect_widget_to_continue()
                ),
            ),
            # Undo multiple chars with multiple whitespaces
            (
                "foobar",
                3,
                (
                    WidgetChecker[yuio.widget.Input]()
                    .text("X  Y Z")
                    .expect_widget_eq(lambda widget: widget.text, "fooX  Y Zbar")
                    .expect_widget_eq(lambda widget: widget.pos, 9)
                    .key("-", ctrl=True)
                    .expect_widget_eq(lambda widget: widget.text, "fooX  Ybar")
                    .expect_widget_eq(lambda widget: widget.pos, 7)
                    .key("-", ctrl=True)
                    .expect_widget_eq(lambda widget: widget.text, "fooX  bar")
                    .expect_widget_eq(lambda widget: widget.pos, 6)
                    .key("-", ctrl=True)
                    .expect_widget_eq(lambda widget: widget.text, "fooXbar")
                    .expect_widget_eq(lambda widget: widget.pos, 4)
                    .key("-", ctrl=True)
                    .expect_widget_eq(lambda widget: widget.text, "foobar")
                    .expect_widget_eq(lambda widget: widget.pos, 3)
                    .expect_widget_to_continue()
                ),
            ),
            # Undo multiple chars with position change
            (
                "foobar",
                3,
                (
                    WidgetChecker[yuio.widget.Input]()
                    .text("XY")
                    .key(yuio.widget.Key.ARROW_LEFT)
                    .text("AB")
                    .expect_widget_eq(lambda widget: widget.text, "fooXABYbar")
                    .expect_widget_eq(lambda widget: widget.pos, 6)
                    .key("-", ctrl=True)
                    .expect_widget_eq(lambda widget: widget.text, "fooXYbar")
                    .expect_widget_eq(lambda widget: widget.pos, 4)
                    .key("-", ctrl=True)
                    .expect_widget_eq(lambda widget: widget.text, "foobar")
                    .expect_widget_eq(lambda widget: widget.pos, 3)
                    .expect_widget_to_continue()
                ),
            ),
            # Undo multiple chars with deletions
            (
                "foobar",
                3,
                (
                    WidgetChecker[yuio.widget.Input]()
                    .text("XY")
                    .key(yuio.widget.Key.DELETE)
                    .text("AB")
                    .key(yuio.widget.Key.BACKSPACE)
                    .expect_widget_eq(lambda widget: widget.text, "fooXYAar")
                    .expect_widget_eq(lambda widget: widget.pos, 6)
                    .key("-", ctrl=True)
                    .expect_widget_eq(lambda widget: widget.text, "fooXYABar")
                    .expect_widget_eq(lambda widget: widget.pos, 7)
                    .key("-", ctrl=True)
                    .expect_widget_eq(lambda widget: widget.text, "fooXYar")
                    .expect_widget_eq(lambda widget: widget.pos, 5)
                    .key("-", ctrl=True)
                    .expect_widget_eq(lambda widget: widget.text, "fooXYbar")
                    .expect_widget_eq(lambda widget: widget.pos, 5)
                    .key("-", ctrl=True)
                    .expect_widget_eq(lambda widget: widget.text, "foobar")
                    .expect_widget_eq(lambda widget: widget.pos, 3)
                    .expect_widget_to_continue()
                ),
            ),
            # Undo paste
            (
                "foobar",
                3,
                (
                    WidgetChecker[yuio.widget.Input]()
                    .text("XY")
                    .paste("AB")
                    .expect_widget_eq(lambda widget: widget.text, "fooXYABbar")
                    .expect_widget_eq(lambda widget: widget.pos, 7)
                    .key("-", ctrl=True)
                    .expect_widget_eq(lambda widget: widget.text, "fooXYbar")
                    .expect_widget_eq(lambda widget: widget.pos, 5)
                    .key("-", ctrl=True)
                    .expect_widget_eq(lambda widget: widget.text, "foobar")
                    .expect_widget_eq(lambda widget: widget.pos, 3)
                    .expect_widget_to_continue()
                ),
            ),
        ],
    )
    def test_undo(
        self,
        ostream: io.StringIO,
        term: yuio.term.Term,
        theme: yuio.theme.Theme,
        text: str,
        pos: int,
        widget_checker: WidgetChecker[yuio.widget.Input],
        width: int,
        height: int,
    ):
        widget = yuio.widget.Input(text=text, pos=pos)
        widget_checker.check(widget, term, theme, width, height)


def _cells(drawn: RcCompare, row: int, text: str, nth: int = 0) -> str:
    # The color letters under the `nth` occurrence of `text` on a screen row.
    line = drawn.screen[row]
    pos = -1
    for _ in range(nth + 1):
        pos = line.index(text, pos + 1)
    return drawn.colors[row][pos : pos + len(text)]


def _screenshot(widget_checker, ostream, width, widget, *keys) -> RcCompare:
    # The screen after the last key, read while the widget still runs.
    shots: list[RcCompare] = []
    for key in keys:
        widget_checker.key(key)
    widget_checker.call(
        lambda _: shots.append(RcCompare.from_commands(ostream.getvalue(), width))
    )
    widget_checker.expect_widget_to_continue()
    widget_checker.check(widget)
    return shots[0]


class TestInputParts:
    @pytest.fixture
    def theme(self) -> yuio.theme.Theme:
        class Parts(_TestTheme):
            rules = {
                "input": "yellow",
                "input > marker": "magenta",
                "input esc": "cyan",
                "input error": "red",
                "input placeholder": "green",
            }

        return Parts()

    def test_each_part_of_an_input_draws_in_its_own_scope(
        self, widget_checker, ostream
    ):
        widget = yuio.widget.Input(text="ab\x1bcd", allow_special_characters=True)
        widget.err_region = (3, 4)
        drawn = _screenshot(widget_checker, ostream, 20, widget)
        line = drawn.screen[0].rstrip()
        esc = line[4:-2]
        assert (line[:4], line[-2:], esc) == ("> ab", "cd", "<ESC>")
        assert [_cells(drawn, 0, s) for s in ("> ", "ab", esc, "c", "d")] == [
            "mm",
            "yy",
            "ccccc",
            "R",  # `input error` is bold red in TestTheme's own table
            "y",
        ]

    def test_a_placeholder_draws_in_its_own_scope(self, widget_checker, ostream):
        drawn = _screenshot(
            widget_checker, ostream, 20, yuio.widget.Input(placeholder="type")
        )
        assert [_cells(drawn, 0, s) for s in ("> ", "type")] == ["mm", "gggg"]


class TestGrid:
    def test_empty(self, widget_checker: WidgetChecker[yuio.widget.Grid[str]]):
        widget_checker.expect_screen(
            [
                "No options to displa",
                "f1 help             ",
                "                    ",
                "                    ",
                "                    ",
            ]
        )
        widget_checker.expect_widget_eq(
            yuio.widget.Grid.get_options,
            [],
        )
        widget_checker.expect_widget_to_continue()

        widget_checker.check(yuio.widget.Grid([]))

    def test_simple(self, widget_checker: WidgetChecker[yuio.widget.Grid[str]]):
        widget_checker.expect_screen(
            [
                "> a                 ",
                "  b                 ",
                "  c                 ",
                "f1 help             ",
                "                    ",
            ]
        )
        widget_checker.expect_widget_eq(
            yuio.widget.Grid.get_options,
            [
                yuio.widget.Option("a", "a"),
                yuio.widget.Option("b", "b"),
                yuio.widget.Option("c", "c"),
            ],
        )
        widget_checker.expect_widget_to_continue()

        widget_checker.check(
            yuio.widget.Grid(
                [
                    yuio.widget.Option("a", "a"),
                    yuio.widget.Option("b", "b"),
                    yuio.widget.Option("c", "c"),
                ]
            )
        )

    def test_row(self, widget_checker: WidgetChecker[yuio.widget.Grid[str]]):
        widget_checker.expect_screen(
            [
                "> a         c       ",
                "  b                 ",
                "f1 help             ",
                "                    ",
                "                    ",
            ]
        )
        widget_checker.expect_widget_to_continue()

        widget_checker.check(
            yuio.widget.Grid(
                [
                    yuio.widget.Option("a", "a"),
                    yuio.widget.Option("b", "b"),
                    yuio.widget.Option("c", "c"),
                ],
                min_rows=0,
            )
        )

    def test_long_option(self, widget_checker: WidgetChecker[yuio.widget.Grid[str]]):
        widget_checker.expect_screen(
            [
                "> xxxxxxxxxxxxxxxxxx",
                "  b                 ",
                "  c                 ",
                "f1 help             ",
                "                    ",
            ]
        )
        widget_checker.expect_widget_to_continue()

        widget_checker.check(
            yuio.widget.Grid(
                [
                    yuio.widget.Option("a", "xxxxxxxxxxxxxxxxxxxx"),
                    yuio.widget.Option("b", "b"),
                    yuio.widget.Option("c", "c"),
                ]
            )
        )

    def test_decoration(
        self, widget_checker: WidgetChecker[yuio.widget.Grid[str]], theme
    ):
        theme.add_rule("option[active=yes]", yuio.theme.MARKER("=/ "))
        widget_checker.expect_screen(
            [
                "=/ a                ",
                "   b                ",
                "   c                ",
                "f1 help             ",
                "                    ",
            ]
        )
        widget_checker.expect_widget_to_continue()

        widget_checker.check(
            yuio.widget.Grid(
                [
                    yuio.widget.Option("a", "a"),
                    yuio.widget.Option("b", "b"),
                    yuio.widget.Option("c", "c"),
                ],
            )
        )

    def test_long_decoration(
        self, widget_checker: WidgetChecker[yuio.widget.Grid[str]], theme
    ):
        theme.add_rule("option[active=yes]", yuio.theme.MARKER("~" * 20))
        widget_checker.expect_screen(
            [
                "~~~~~~~~~~~~~~~~~~~~",
                "                    ",
                "                    ",
                "f1 help             ",
                "                    ",
            ]
        )
        widget_checker.expect_widget_to_continue()

        widget_checker.check(
            yuio.widget.Grid(
                [
                    yuio.widget.Option("a", "a"),
                    yuio.widget.Option("b", "b"),
                    yuio.widget.Option("c", "c"),
                ],
            )
        )

    def test_default_index(self, widget_checker: WidgetChecker[yuio.widget.Grid[str]]):
        widget_checker.expect_screen(
            [
                "  a                 ",
                "> b                 ",
                "  c                 ",
                "f1 help             ",
                "                    ",
            ]
        )
        widget_checker.expect_widget_to_continue()

        widget_checker.check(
            yuio.widget.Grid(
                [
                    yuio.widget.Option("a", "a"),
                    yuio.widget.Option("b", "b"),
                    yuio.widget.Option("c", "c"),
                ],
                default_index=1,
            )
        )

    def test_default_index_wrap(
        self, widget_checker: WidgetChecker[yuio.widget.Grid[str]]
    ):
        widget_checker.expect_screen(
            [
                "  a                 ",
                "> b                 ",
                "  c                 ",
                "f1 help             ",
                "                    ",
            ]
        )
        widget_checker.expect_widget_to_continue()

        widget_checker.check(
            yuio.widget.Grid(
                [
                    yuio.widget.Option("a", "a"),
                    yuio.widget.Option("b", "b"),
                    yuio.widget.Option("c", "c"),
                ],
                default_index=4,
            )
        )

    def test_screens(self, widget_checker: WidgetChecker[yuio.widget.Grid[str]]):
        def set_index(i: int):
            def inner(w: yuio.widget.Grid[str]):
                print(i)
                w.index = i

            return inner

        widget_checker.expect_screen(
            [
                "> 1         4       ",
                "  2         5       ",
                "  3         6       ",
                "Page 1 of 3         ",
                "f1 help             ",
            ]
        )
        widget_checker.call(set_index(6))
        widget_checker.refresh()
        widget_checker.expect_screen(
            [
                "> 7         10      ",
                "  8         11      ",
                "  9         12      ",
                "Page 2 of 3         ",
                "f1 help             ",
            ]
        )
        widget_checker.call(set_index(9))
        widget_checker.refresh()
        widget_checker.expect_screen(
            [
                "  7       > 10      ",
                "  8         11      ",
                "  9         12      ",
                "Page 2 of 3         ",
                "f1 help             ",
            ]
        )
        widget_checker.call(set_index(12))
        widget_checker.refresh()
        widget_checker.expect_screen(
            [
                "> 13                ",
                "  14                ",
                "                    ",
                "Page 3 of 3         ",
                "f1 help             ",
            ]
        )
        widget_checker.expect_widget_to_continue()

        widget_checker.check(
            yuio.widget.Grid(
                [
                    yuio.widget.Option("1", "1"),
                    yuio.widget.Option("2", "2"),
                    yuio.widget.Option("3", "3"),
                    yuio.widget.Option("4", "4"),
                    yuio.widget.Option("5", "5"),
                    yuio.widget.Option("6", "6"),
                    yuio.widget.Option("7", "7"),
                    yuio.widget.Option("8", "8"),
                    yuio.widget.Option("9", "9"),
                    yuio.widget.Option("10", "10"),
                    yuio.widget.Option("11", "11"),
                    yuio.widget.Option("12", "12"),
                    yuio.widget.Option("13", "13"),
                    yuio.widget.Option("14", "14"),
                ],
            )
        )

    def test_comment(self, widget_checker: WidgetChecker[yuio.widget.Grid[int]]):
        widget_checker.expect_screen(
            [
                "> 0        [comment]",
                "  1 [loooooonggggg1]",
                "  loooooonggggg12345",
                "f1 help             ",
                "                    ",
            ]
        )
        widget_checker.expect_widget_to_continue()

        widget_checker.check(
            yuio.widget.Grid(
                [
                    yuio.widget.Option(value=0, display_text="0", comment="comment"),
                    yuio.widget.Option(
                        value=1, display_text="1", comment="loooooonggggg123456789"
                    ),
                    yuio.widget.Option(
                        value=2, display_text="loooooonggggg123456789", comment="hi"
                    ),
                ]
            )
        )

    def test_access_empty(self):
        grid = yuio.widget.Grid([])

        assert not grid.has_options()
        assert grid.index is None
        assert grid.get_option() is None

    def test_access(self):
        a = yuio.widget.Option("a", "a")
        b = yuio.widget.Option("b", "b")
        c = yuio.widget.Option("c", "c")

        grid = yuio.widget.Grid([a, b, c])

        assert grid.has_options()

        assert grid.index == 0
        assert grid.get_option() is a

        grid.next_item()

        assert grid.index == 1
        assert grid.get_option() is b

        grid.index = 2
        assert grid.index == 2
        assert grid.get_option() is c

        grid.index = 3
        assert grid.index == 0
        assert grid.get_option() is a

        grid.set_options([])
        assert not grid.has_options()
        assert grid.index is None
        assert grid.get_option() is None

        grid.set_options([a, b])

        assert grid.has_options()

        assert grid.index == 0
        assert grid.get_option() is a

        grid.index = 3
        assert grid.index == 1
        assert grid.get_option() is b

    @pytest.mark.parametrize(
        ("index", "events"),
        [
            (
                0,
                [
                    (
                        yuio.widget.KeyboardEvent(yuio.widget.Key.ARROW_DOWN),
                        1,
                    ),
                    (
                        yuio.widget.KeyboardEvent(yuio.widget.Key.ARROW_DOWN),
                        2,
                    ),
                    (
                        yuio.widget.KeyboardEvent(yuio.widget.Key.ARROW_DOWN),
                        3,
                    ),
                    (
                        yuio.widget.KeyboardEvent(yuio.widget.Key.ARROW_DOWN),
                        4,
                    ),
                    (
                        yuio.widget.KeyboardEvent(yuio.widget.Key.ARROW_UP),
                        3,
                    ),
                    (
                        yuio.widget.KeyboardEvent(yuio.widget.Key.ARROW_UP),
                        2,
                    ),
                    (
                        yuio.widget.KeyboardEvent(yuio.widget.Key.ARROW_UP),
                        1,
                    ),
                    (
                        yuio.widget.KeyboardEvent(yuio.widget.Key.ARROW_UP),
                        0,
                    ),
                    (
                        yuio.widget.KeyboardEvent(yuio.widget.Key.TAB),
                        1,
                    ),
                    (
                        yuio.widget.KeyboardEvent(yuio.widget.Key.TAB),
                        2,
                    ),
                    (
                        yuio.widget.KeyboardEvent(yuio.widget.Key.TAB),
                        3,
                    ),
                    (
                        yuio.widget.KeyboardEvent(yuio.widget.Key.TAB),
                        4,
                    ),
                    (
                        yuio.widget.KeyboardEvent(yuio.widget.Key.TAB, shift=True),
                        3,
                    ),
                    (
                        yuio.widget.KeyboardEvent(yuio.widget.Key.TAB, shift=True),
                        2,
                    ),
                    (
                        yuio.widget.KeyboardEvent(yuio.widget.Key.TAB, shift=True),
                        1,
                    ),
                    (
                        yuio.widget.KeyboardEvent(yuio.widget.Key.TAB, shift=True),
                        0,
                    ),
                ],
            ),
            (
                5,
                [
                    (
                        yuio.widget.KeyboardEvent(yuio.widget.Key.ARROW_DOWN),
                        6,
                    ),
                    (
                        yuio.widget.KeyboardEvent(yuio.widget.Key.ARROW_DOWN),
                        7,
                    ),
                    (
                        yuio.widget.KeyboardEvent(yuio.widget.Key.ARROW_DOWN),
                        8,
                    ),
                    (
                        yuio.widget.KeyboardEvent(yuio.widget.Key.ARROW_UP),
                        7,
                    ),
                    (
                        yuio.widget.KeyboardEvent(yuio.widget.Key.ARROW_UP),
                        6,
                    ),
                    (
                        yuio.widget.KeyboardEvent(yuio.widget.Key.ARROW_UP),
                        5,
                    ),
                ],
            ),
            (
                9,
                [
                    (
                        yuio.widget.KeyboardEvent(yuio.widget.Key.ARROW_DOWN),
                        10,
                    ),
                    (
                        yuio.widget.KeyboardEvent(yuio.widget.Key.ARROW_DOWN),
                        0,
                    ),
                    (
                        yuio.widget.KeyboardEvent(yuio.widget.Key.ARROW_DOWN),
                        1,
                    ),
                    (
                        yuio.widget.KeyboardEvent(yuio.widget.Key.ARROW_UP),
                        0,
                    ),
                    (
                        yuio.widget.KeyboardEvent(yuio.widget.Key.ARROW_UP),
                        10,
                    ),
                    (
                        yuio.widget.KeyboardEvent(yuio.widget.Key.ARROW_UP),
                        9,
                    ),
                ],
            ),
            (
                0,
                [
                    (
                        yuio.widget.KeyboardEvent(yuio.widget.Key.ARROW_RIGHT),
                        3,
                    ),
                    (
                        yuio.widget.KeyboardEvent(yuio.widget.Key.ARROW_RIGHT),
                        6,
                    ),
                    (
                        yuio.widget.KeyboardEvent(yuio.widget.Key.ARROW_RIGHT),
                        9,
                    ),
                    (
                        yuio.widget.KeyboardEvent(yuio.widget.Key.ARROW_RIGHT),
                        0,
                    ),
                    (
                        yuio.widget.KeyboardEvent(yuio.widget.Key.ARROW_LEFT),
                        9,
                    ),
                    (
                        yuio.widget.KeyboardEvent(yuio.widget.Key.ARROW_LEFT),
                        6,
                    ),
                    (
                        yuio.widget.KeyboardEvent(yuio.widget.Key.ARROW_LEFT),
                        3,
                    ),
                    (
                        yuio.widget.KeyboardEvent(yuio.widget.Key.ARROW_LEFT),
                        0,
                    ),
                ],
            ),
            (
                2,
                [
                    (
                        yuio.widget.KeyboardEvent(yuio.widget.Key.ARROW_RIGHT),
                        5,
                    ),
                    (
                        yuio.widget.KeyboardEvent(yuio.widget.Key.ARROW_RIGHT),
                        8,
                    ),
                    (
                        yuio.widget.KeyboardEvent(yuio.widget.Key.ARROW_RIGHT),
                        10,
                    ),
                    (
                        yuio.widget.KeyboardEvent(yuio.widget.Key.ARROW_RIGHT),
                        1,
                    ),
                ],
            ),
            (
                2,
                [
                    (
                        yuio.widget.KeyboardEvent(yuio.widget.Key.ARROW_LEFT),
                        10,
                    ),
                    (
                        yuio.widget.KeyboardEvent(yuio.widget.Key.ARROW_LEFT),
                        7,
                    ),
                    (
                        yuio.widget.KeyboardEvent(yuio.widget.Key.ARROW_LEFT),
                        4,
                    ),
                    (
                        yuio.widget.KeyboardEvent(yuio.widget.Key.ARROW_LEFT),
                        1,
                    ),
                ],
            ),
            (
                0,
                [
                    (
                        yuio.widget.KeyboardEvent(yuio.widget.Key.PAGE_DOWN),
                        6,
                    ),
                    (
                        yuio.widget.KeyboardEvent(yuio.widget.Key.PAGE_DOWN),
                        0,
                    ),
                    (
                        yuio.widget.KeyboardEvent(yuio.widget.Key.PAGE_UP),
                        10,
                    ),
                ],
            ),
            (
                0,
                [
                    (
                        yuio.widget.KeyboardEvent(yuio.widget.Key.PAGE_UP),
                        10,
                    ),
                    (
                        yuio.widget.KeyboardEvent(yuio.widget.Key.PAGE_UP),
                        5,
                    ),
                ],
            ),
            (
                2,
                [
                    (
                        yuio.widget.KeyboardEvent(yuio.widget.Key.PAGE_DOWN),
                        6,
                    ),
                    (
                        yuio.widget.KeyboardEvent(yuio.widget.Key.PAGE_DOWN),
                        0,
                    ),
                ],
            ),
            (
                2,
                [
                    (
                        yuio.widget.KeyboardEvent(yuio.widget.Key.PAGE_UP),
                        10,
                    ),
                    (
                        yuio.widget.KeyboardEvent(yuio.widget.Key.PAGE_UP),
                        5,
                    ),
                ],
            ),
            (
                10,
                [
                    (
                        yuio.widget.KeyboardEvent(yuio.widget.Key.PAGE_UP),
                        5,
                    ),
                    (
                        yuio.widget.KeyboardEvent(yuio.widget.Key.PAGE_UP),
                        10,
                    ),
                ],
            ),
            (
                5,
                [
                    (
                        yuio.widget.KeyboardEvent(yuio.widget.Key.HOME),
                        0,
                    ),
                    (
                        yuio.widget.KeyboardEvent(yuio.widget.Key.END),
                        10,
                    ),
                ],
            ),
            (
                None,
                [
                    (
                        yuio.widget.KeyboardEvent(yuio.widget.Key.TAB),
                        0,
                    ),
                ],
            ),
            (
                None,
                [
                    (
                        yuio.widget.KeyboardEvent(yuio.widget.Key.ARROW_DOWN),
                        0,
                    ),
                ],
            ),
            (
                None,
                [
                    (
                        yuio.widget.KeyboardEvent(yuio.widget.Key.ARROW_UP),
                        0,
                    ),
                ],
            ),
            (
                None,
                [
                    (
                        yuio.widget.KeyboardEvent(yuio.widget.Key.ARROW_LEFT),
                        0,
                    ),
                ],
            ),
            (
                None,
                [
                    (
                        yuio.widget.KeyboardEvent(yuio.widget.Key.ARROW_RIGHT),
                        0,
                    ),
                ],
            ),
            (
                None,
                [
                    (
                        yuio.widget.KeyboardEvent(yuio.widget.Key.PAGE_DOWN),
                        0,
                    ),
                ],
            ),
            (
                None,
                [
                    (
                        yuio.widget.KeyboardEvent(yuio.widget.Key.PAGE_UP),
                        0,
                    ),
                ],
            ),
            (
                None,
                [
                    (
                        yuio.widget.KeyboardEvent(yuio.widget.Key.HOME),
                        0,
                    ),
                ],
            ),
            (
                None,
                [
                    (
                        yuio.widget.KeyboardEvent(yuio.widget.Key.END),
                        0,
                    ),
                ],
            ),
        ],
    )
    def test_move(
        self,
        widget_checker: WidgetChecker[yuio.widget.Grid[int]],
        index: int | None,
        events: list[tuple[yuio.widget.KeyboardEvent, int | None]],
    ):
        widget = yuio.widget.Grid(
            [
                yuio.widget.Option(0, "0"),
                yuio.widget.Option(1, "1"),
                yuio.widget.Option(2, "2"),
                yuio.widget.Option(3, "3"),
                yuio.widget.Option(4, "4"),
                yuio.widget.Option(5, "5"),
                yuio.widget.Option(6, "6"),
                yuio.widget.Option(7, "7"),
                yuio.widget.Option(8, "8"),
                yuio.widget.Option(9, "9"),
                yuio.widget.Option(10, "10"),
            ],
            default_index=index,
        )

        widget_checker.expect_widget_eq(
            lambda widget: widget.index,
            index,
        )
        if index is not None:
            widget_checker.expect_widget_eq(
                lambda widget: widget.get_option().value,  # pyright:ignore[reportOptionalMemberAccess]
                index,
            )
        else:
            widget_checker.expect_widget_eq(
                lambda widget: widget.get_option(),
                None,
            )
        for event, expected_index in events:
            widget_checker.keyboard_event(event)
            widget_checker.expect_widget_eq(
                lambda widget: widget.index,
                expected_index,
            )
            if expected_index is not None:
                widget_checker.expect_widget_eq(
                    lambda widget: widget.get_option().value,  # pyright:ignore[reportOptionalMemberAccess]
                    expected_index,
                )
            else:
                widget_checker.expect_widget_eq(
                    lambda widget: widget.get_option(),
                    None,
                )
        widget_checker.expect_widget_to_continue()
        widget_checker.check(widget)

    @pytest.mark.parametrize(
        ("index", "events"),
        [
            (
                0,
                [
                    yuio.widget.KeyboardEvent(yuio.widget.Key.TAB),
                    yuio.widget.KeyboardEvent(yuio.widget.Key.ARROW_DOWN),
                    yuio.widget.KeyboardEvent(yuio.widget.Key.ARROW_UP),
                    yuio.widget.KeyboardEvent(yuio.widget.Key.ARROW_LEFT),
                    yuio.widget.KeyboardEvent(yuio.widget.Key.ARROW_RIGHT),
                    yuio.widget.KeyboardEvent(yuio.widget.Key.PAGE_DOWN),
                    yuio.widget.KeyboardEvent(yuio.widget.Key.PAGE_UP),
                    yuio.widget.KeyboardEvent(yuio.widget.Key.HOME),
                    yuio.widget.KeyboardEvent(yuio.widget.Key.END),
                ],
            ),
            (
                None,
                [
                    yuio.widget.KeyboardEvent(yuio.widget.Key.TAB),
                    yuio.widget.KeyboardEvent(yuio.widget.Key.ARROW_DOWN),
                    yuio.widget.KeyboardEvent(yuio.widget.Key.ARROW_UP),
                    yuio.widget.KeyboardEvent(yuio.widget.Key.ARROW_LEFT),
                    yuio.widget.KeyboardEvent(yuio.widget.Key.ARROW_RIGHT),
                    yuio.widget.KeyboardEvent(yuio.widget.Key.PAGE_DOWN),
                    yuio.widget.KeyboardEvent(yuio.widget.Key.PAGE_UP),
                    yuio.widget.KeyboardEvent(yuio.widget.Key.HOME),
                    yuio.widget.KeyboardEvent(yuio.widget.Key.END),
                ],
            ),
        ],
    )
    def test_move_empty(
        self,
        widget_checker: WidgetChecker[yuio.widget.Grid[int]],
        index: int | None,
        events: list[yuio.widget.KeyboardEvent],
    ):
        widget = yuio.widget.Grid([], default_index=index)

        widget_checker.expect_widget_eq(
            lambda widget: widget.index,
            None,
        )
        widget_checker.expect_widget_eq(
            lambda widget: widget.get_option(),
            None,
        )
        for event in events:
            widget_checker.keyboard_event(event)
            widget_checker.expect_widget_eq(
                lambda widget: widget.index,
                None,
            )
            widget_checker.expect_widget_eq(
                lambda widget: widget.get_option(),
                None,
            )
        widget_checker.expect_widget_to_continue()
        widget_checker.check(widget)

    @pytest.mark.parametrize(
        ("key", "index"),
        [
            *((k, i) for i, k in enumerate(string.digits)),
            *((k, i + 10) for i, k in enumerate(string.ascii_lowercase)),
            *((k, i + 10) for i, k in enumerate(string.ascii_uppercase)),
        ],
    )
    def test_quick_select(
        self,
        widget_checker: WidgetChecker[yuio.widget.Grid[None]],
        key: str,
        index: int,
    ):
        widget = yuio.widget.Grid(
            [
                *(yuio.widget.Option(None, k) for k in string.digits),
                *(yuio.widget.Option(None, k) for k in string.ascii_letters),
            ],
            default_index=None,
        )

        widget_checker.expect_widget_eq(
            lambda widget: widget.index,
            None,
        )
        widget_checker.key(key)
        widget_checker.expect_widget_eq(
            lambda widget: widget.index,
            index,
        )
        widget_checker.expect_widget_to_continue()
        widget_checker.check(widget)

    def test_quick_select_repeat(
        self,
        widget_checker: WidgetChecker[yuio.widget.Grid[None]],
    ):
        widget = yuio.widget.Grid(
            [
                yuio.widget.Option(None, "q"),
                yuio.widget.Option(None, "a"),
                yuio.widget.Option(None, "b"),
                yuio.widget.Option(None, "a"),
            ],
            default_index=None,
        )

        widget_checker.expect_widget_eq(
            lambda widget: widget.index,
            None,
        )
        widget_checker.key("a")
        widget_checker.expect_widget_eq(
            lambda widget: widget.index,
            1,
        )
        widget_checker.key("a")
        widget_checker.expect_widget_eq(
            lambda widget: widget.index,
            3,
        )
        widget_checker.key("a")
        widget_checker.expect_widget_eq(
            lambda widget: widget.index,
            1,
        )
        widget_checker.key("q")
        widget_checker.expect_widget_eq(
            lambda widget: widget.index,
            0,
        )
        widget_checker.expect_widget_to_continue()
        widget_checker.check(widget)


class TestGridChains:
    @pytest.fixture
    def theme(self) -> yuio.theme.Theme:
        class Kinds(_TestTheme):
            rules = {
                "option[kind=dir]": "blue",
                "option[selected=yes]": "green",
                "option[active=yes]": "red",
            }

        return Kinds()

    def draw(self, ostream, rc, grid) -> RcCompare:
        grid.layout(rc)
        grid.draw(rc)
        rc.render()
        return RcCompare.from_commands(ostream.getvalue())

    def test_the_cursor_and_the_tick_win_over_the_kind(self, ostream, rc):
        options = [
            yuio.widget.Option(s, s, color_tag="dir", selected=s == "c") for s in "abc"
        ]
        drawn = self.draw(ostream, rc, yuio.widget.Grid(options))
        assert [line[2] for line in drawn.colors[:3]] == ["r", "b", "g"]

    @pytest.mark.parametrize(
        ("checkable", "screen"),
        [(True, ["> ○ a", "  ◉ b"]), (False, ["> a", "  b"])],
    )
    def test_check_marks_show_only_where_options_can_be_ticked(
        self, ostream, rc, checkable, screen
    ):
        options = [yuio.widget.Option(s, s, selected=s == "b") for s in "ab"]
        drawn = self.draw(ostream, rc, yuio.widget.Grid(options, checkable=checkable))
        assert [line.rstrip() for line in drawn.screen[:2]] == screen


class TestGridParts:
    @pytest.fixture
    def theme(self) -> yuio.theme.Theme:
        class Parts(_TestTheme):
            rules = {
                "option[selected=no]": "white",
                "option[kind=dir]": "cyan",
                "option marker": "magenta",
                "option prefix": "red",
                "option suffix": "green",
                "option aside": "yellow",
                "option aside punct": "blue",
                "grid > empty": "green",
                "grid status": "white",
                "grid status number": "black",
            }

        return Parts()

    @pytest.fixture
    def width(self) -> int:
        return 30

    def draw(self, ostream, rc, grid) -> RcCompare:
        rc.prepare()
        grid.layout(rc)
        grid.draw(rc)
        rc.render()
        return RcCompare.from_commands(ostream.getvalue(), 30)

    def test_each_part_of_an_option_draws_in_its_own_scope(self, ostream, rc):
        options = [
            yuio.widget.Option(
                0,
                "dir",
                color_tag="dir",
                display_text_prefix="p/",
                display_text_suffix="/",
                comment="c",
            ),
            yuio.widget.Option(1, "two", color_tag="dir", display_text_suffix="*"),
            yuio.widget.Option(2, "three"),
        ]
        drawn = self.draw(ostream, rc, yuio.widget.Grid(options, checkable=True))
        assert [l.rstrip() for l in drawn.screen[:2]] == [
            "> ○ p/dir/   [c]",
            "  ○ two*",
        ]
        parts = [
            _cells(drawn, 0, s) for s in ["> ", "○ ", "p/", "dir/", " [", "c", "]"]
        ]
        assert parts == ["mm", "mm", "rr", "cccg", "bb", "y", "b"]
        assert [_cells(drawn, 1, s) for s in ["○ ", "two", "*"]] == ["mm", "ccc", "g"]
        # An option that can be ticked and isn't opens `selected=no`.
        assert _cells(drawn, 2, "three") == "wwwww"

    def test_the_page_line_and_an_empty_grid_draw_in_their_own_scopes(
        self, ostream, rc
    ):
        options = [yuio.widget.Option(i, f"o{i}") for i in range(30)]
        drawn = self.draw(ostream, rc, yuio.widget.Grid(options))
        row = next(i for i, l in enumerate(drawn.screen) if l.startswith("Page"))
        line = drawn.screen[row].rstrip()  # "Page 1 of N"
        assert _cells(drawn, row, "Page 1 of ") == "wwwwwkwwww"
        assert drawn.colors[row][len(line) - 1] == "k"
        drawn = self.draw(ostream, rc, yuio.widget.Grid([]))
        assert drawn.screen[0].startswith("No options")
        assert set(_cells(drawn, 0, "No options to display")) == {"g"}


class TestChoice:
    def test_empty(self, widget_checker: WidgetChecker[yuio.widget.Choice[int]]):
        widget_checker.expect_screen(
            [
                "No options to displa",
                "f1 help             ",
                "                    ",
                "                    ",
                "                    ",
            ]
        )
        widget_checker.key(yuio.widget.Key.ENTER)
        widget_checker.expect_widget_to_continue()

        widget_checker.check(yuio.widget.Choice([]))

    def test_simple(self, widget_checker: WidgetChecker[yuio.widget.Choice[int]]):
        widget_checker.expect_screen(
            [
                "> a                 ",
                "  b                 ",
                "  c                 ",
                "f1 help             ",
                "                    ",
            ]
        )
        widget_checker.key(yuio.widget.Key.ENTER)

        result = widget_checker.check(
            yuio.widget.Choice(
                [
                    yuio.widget.Option(1, "a"),
                    yuio.widget.Option(2, "b"),
                    yuio.widget.Option(3, "c"),
                ]
            )
        )

        assert result == 1

    def test_default_index(
        self, widget_checker: WidgetChecker[yuio.widget.Choice[int]]
    ):
        widget_checker.expect_screen(
            [
                "  a                 ",
                "> b                 ",
                "  c                 ",
                "f1 help             ",
                "                    ",
            ]
        )
        widget_checker.key(yuio.widget.Key.ENTER)

        result = widget_checker.check(
            yuio.widget.Choice(
                [
                    yuio.widget.Option(1, "a"),
                    yuio.widget.Option(2, "b"),
                    yuio.widget.Option(3, "c"),
                ],
                default_index=1,
            )
        )

        assert result == 2

    def test_navigate(self, widget_checker: WidgetChecker[yuio.widget.Choice[int]]):
        widget_checker.expect_screen(
            [
                "> a                 ",
                "  b                 ",
                "  c                 ",
                "f1 help             ",
                "                    ",
            ]
        )
        widget_checker.key(yuio.widget.Key.TAB)
        widget_checker.expect_screen(
            [
                "  a                 ",
                "> b                 ",
                "  c                 ",
                "f1 help             ",
                "                    ",
            ]
        )
        widget_checker.key(yuio.widget.Key.ENTER)

        result = widget_checker.check(
            yuio.widget.Choice(
                [
                    yuio.widget.Option(1, "a"),
                    yuio.widget.Option(2, "b"),
                    yuio.widget.Option(3, "c"),
                ]
            )
        )

        assert result == 2

    def test_accept_by_space(
        self, widget_checker: WidgetChecker[yuio.widget.Choice[int]]
    ):
        widget_checker.expect_screen(
            [
                "> a                 ",
                "  b                 ",
                "  c                 ",
                "f1 help             ",
                "                    ",
            ]
        )
        widget_checker.key(" ")

        result = widget_checker.check(
            yuio.widget.Choice(
                [
                    yuio.widget.Option(1, "a"),
                    yuio.widget.Option(2, "b"),
                    yuio.widget.Option(3, "c"),
                ]
            )
        )

        assert result == 1

    def test_search(self, widget_checker: WidgetChecker[yuio.widget.Choice[int]]):
        widget_checker.expect_screen(
            [
                "> a                 ",
                "  b                 ",
                "  c                 ",
                "f1 help             ",
                "                    ",
            ]
        )
        widget_checker.key("/")
        widget_checker.expect_screen(
            [
                "> a                 ",
                "  b                 ",
                "  c                 ",
                "/ Filter options... ",
                "f1 help             ",
            ]
        )
        widget_checker.key("a")
        widget_checker.expect_screen(
            [
                "> a                 ",
                "/ a                 ",
                "f1 help             ",
            ]
        )
        widget_checker.key(" ")
        widget_checker.expect_screen(
            [
                "No options to displa",
                "/ a                 ",
                "f1 help             ",
            ]
        )
        widget_checker.key("/")
        widget_checker.expect_screen(
            [
                "No options to displa",
                "/ a /               ",
                "f1 help             ",
            ]
        )
        widget_checker.key(yuio.widget.Key.BACKSPACE)
        widget_checker.key(yuio.widget.Key.BACKSPACE)
        widget_checker.expect_screen(
            [
                "> a                 ",
                "/ a                 ",
                "f1 help             ",
            ]
        )
        widget_checker.key(yuio.widget.Key.BACKSPACE)
        widget_checker.expect_screen(
            [
                "> a                 ",
                "  b                 ",
                "  c                 ",
                "/ Filter options... ",
                "f1 help             ",
            ]
        )
        widget_checker.key(yuio.widget.Key.BACKSPACE)
        widget_checker.expect_screen(
            [
                "> a                 ",
                "  b                 ",
                "  c                 ",
                "f1 help             ",
                "                    ",
            ]
        )
        widget_checker.text("/a")
        widget_checker.expect_screen(
            [
                "> a                 ",
                "/ a                 ",
                "f1 help             ",
            ]
        )
        widget_checker.key(yuio.widget.Key.ESCAPE)
        widget_checker.expect_screen(
            [
                "> a                 ",
                "  b                 ",
                "  c                 ",
                "f1 help             ",
                "                    ",
            ]
        )
        widget_checker.text("/a")
        widget_checker.key(yuio.widget.Key.ENTER)

        result = widget_checker.check(
            yuio.widget.Choice(
                [
                    yuio.widget.Option(1, "a"),
                    yuio.widget.Option(2, "b"),
                    yuio.widget.Option(3, "c"),
                ]
            )
        )

        assert result == 1

    def test_navigate_in_search(
        self, widget_checker: WidgetChecker[yuio.widget.Choice[int]]
    ):
        widget_checker.key("/")
        widget_checker.expect_screen(
            [
                "> a                 ",
                "  b                 ",
                "  c                 ",
                "/ Filter options... ",
                "f1 help             ",
            ]
        )
        widget_checker.key(yuio.widget.Key.TAB)
        widget_checker.expect_screen(
            [
                "  a                 ",
                "> b                 ",
                "  c                 ",
                "/ Filter options... ",
                "f1 help             ",
            ]
        )
        widget_checker.key(yuio.widget.Key.ARROW_UP)
        widget_checker.expect_screen(
            [
                "> a                 ",
                "  b                 ",
                "  c                 ",
                "/ Filter options... ",
                "f1 help             ",
            ]
        )
        widget_checker.key(yuio.widget.Key.ENTER)

        result = widget_checker.check(
            yuio.widget.Choice(
                [
                    yuio.widget.Option(1, "a"),
                    yuio.widget.Option(2, "b"),
                    yuio.widget.Option(3, "c"),
                ]
            )
        )

        assert result == 1

    def test_the_search_row_reads_its_marker_in_search(self, widget_checker, theme):
        theme.add_rule("search input", yuio.theme.MARKER("? "))
        widget_checker.key("/")
        widget_checker.expect_screen(
            [
                s.ljust(20)
                for s in ["> a", "  b", "  c", "? Filter options...", "f1 help"]
            ]
        )
        widget_checker.expect_widget_to_continue()
        widget_checker.check(
            yuio.widget.Choice([yuio.widget.Option(i, s) for i, s in enumerate("abc")])
        )

    def test_filter(self, widget_checker: WidgetChecker[yuio.widget.Choice[int]]):
        widget_checker.text("/1")
        widget_checker.expect_screen(
            [
                "> a                 ",
                "/ 1                 ",
                "f1 help             ",
            ]
        )
        widget_checker.key(yuio.widget.Key.ENTER)

        result = widget_checker.check(
            yuio.widget.Choice(
                [
                    yuio.widget.Option(1, "a"),
                    yuio.widget.Option(2, "b"),
                    yuio.widget.Option(3, "c"),
                ],
                filter=lambda opt, req: str(opt.value) == req,
            )
        )

        assert result == 1

    def test_mapper(self, widget_checker: WidgetChecker[yuio.widget.Choice[int]]):
        widget_checker.text("/a")
        widget_checker.expect_screen(
            [
                "No options to displa",
                "/ a                 ",
                "f1 help             ",
            ]
        )
        widget_checker.key(yuio.widget.Key.BACKSPACE)
        widget_checker.key("A")
        widget_checker.expect_screen(
            [
                "> a                 ",
                "/ A                 ",
                "f1 help             ",
            ]
        )
        widget_checker.key(yuio.widget.Key.ENTER)

        result = widget_checker.check(
            yuio.widget.Choice(
                [
                    yuio.widget.Option(1, "a"),
                    yuio.widget.Option(2, "b"),
                    yuio.widget.Option(3, "c"),
                ],
                mapper=lambda opt: opt.display_text.upper(),
            )
        )

        assert result == 1


class TestMultiselect:
    def test_empty(self, widget_checker: WidgetChecker[yuio.widget.Multiselect[int]]):
        widget_checker.expect_screen(
            [
                "No options to displa",
                "C-d accept • f1 help",
                "                    ",
                "                    ",
                "                    ",
            ]
        )
        widget_checker.key("d", ctrl=True)

        result = widget_checker.check(yuio.widget.Multiselect([]))
        assert result == []

    def test_simple(self, widget_checker: WidgetChecker[yuio.widget.Multiselect[int]]):
        widget_checker.expect_screen(
            [
                "> ○ a               ",
                "  ○ b               ",
                "  ○ c               ",
                "C-d accept • f1 help",
                "                    ",
            ]
        )
        widget_checker.key(yuio.widget.Key.ENTER)
        widget_checker.expect_screen(
            [
                "> ◉ a               ",
                "  ○ b               ",
                "  ○ c               ",
                "C-d accept • f1 help",
                "                    ",
            ]
        )
        widget_checker.key("d", ctrl=True)

        result = widget_checker.check(
            yuio.widget.Multiselect(
                [
                    yuio.widget.Option(1, "a"),
                    yuio.widget.Option(2, "b"),
                    yuio.widget.Option(3, "c"),
                ]
            )
        )

        assert result == [1]

    def test_decorations(
        self, widget_checker: WidgetChecker[yuio.widget.Multiselect[int]], theme
    ):
        theme.add_rule("option[active=yes]", yuio.theme.MARKER(">> "))
        theme.add_rule("option[selected=yes]", yuio.theme.CHECK_MARK("@@ "))
        theme.add_rule("option[selected=no]", yuio.theme.CHECK_MARK("-"))
        widget_checker.expect_screen(
            [
                ">> -  a             ",
                "   -  b             ",
                "   @@ c             ",
                "C-d accept • f1 help",
                "                    ",
            ]
        )
        widget_checker.key("d", ctrl=True)

        result = widget_checker.check(
            yuio.widget.Multiselect(
                [
                    yuio.widget.Option(1, "a"),
                    yuio.widget.Option(2, "b"),
                    yuio.widget.Option(3, "c", selected=True),
                ]
            )
        )

        assert result == [3]

    def test_select_many(
        self, widget_checker: WidgetChecker[yuio.widget.Multiselect[int]]
    ):
        widget_checker.expect_screen(
            [
                "> ○ a               ",
                "  ○ b               ",
                "  ○ c               ",
                "C-d accept • f1 help",
                "                    ",
            ]
        )
        widget_checker.key(yuio.widget.Key.ENTER)
        widget_checker.key("c")
        widget_checker.expect_screen(
            [
                "  ◉ a               ",
                "  ○ b               ",
                "> ○ c               ",
                "C-d accept • f1 help",
                "                    ",
            ]
        )
        widget_checker.key(yuio.widget.Key.ENTER)
        widget_checker.key("d", ctrl=True)

        result = widget_checker.check(
            yuio.widget.Multiselect(
                [
                    yuio.widget.Option(1, "a"),
                    yuio.widget.Option(2, "b"),
                    yuio.widget.Option(3, "c"),
                ]
            )
        )

        assert result == [1, 3]

    def test_navigate(
        self, widget_checker: WidgetChecker[yuio.widget.Multiselect[int]]
    ):
        widget_checker.expect_screen(
            [
                "> ○ a               ",
                "  ○ b               ",
                "  ○ c               ",
                "C-d accept • f1 help",
                "                    ",
            ]
        )
        widget_checker.key(yuio.widget.Key.ENTER)
        widget_checker.key(yuio.widget.Key.TAB)
        widget_checker.expect_screen(
            [
                "  ◉ a               ",
                "> ○ b               ",
                "  ○ c               ",
                "C-d accept • f1 help",
                "                    ",
            ]
        )
        widget_checker.key(yuio.widget.Key.ENTER)
        widget_checker.key("d", ctrl=True)

        result = widget_checker.check(
            yuio.widget.Multiselect(
                [
                    yuio.widget.Option(1, "a"),
                    yuio.widget.Option(2, "b"),
                    yuio.widget.Option(3, "c"),
                ]
            )
        )

        assert result == [1, 2]

    def test_select_by_space(
        self, widget_checker: WidgetChecker[yuio.widget.Multiselect[int]]
    ):
        widget_checker.expect_screen(
            [
                "> ○ a               ",
                "  ○ b               ",
                "  ○ c               ",
                "C-d accept • f1 help",
                "                    ",
            ]
        )
        widget_checker.key(" ")
        widget_checker.key("d", ctrl=True)

        result = widget_checker.check(
            yuio.widget.Multiselect(
                [
                    yuio.widget.Option(1, "a"),
                    yuio.widget.Option(2, "b"),
                    yuio.widget.Option(3, "c"),
                ]
            )
        )

        assert result == [1]

    def test_search(self, widget_checker: WidgetChecker[yuio.widget.Multiselect[int]]):
        widget_checker.expect_screen(
            [
                "> ○ a               ",
                "  ○ b               ",
                "  ○ c               ",
                "C-d accept • f1 help",
                "                    ",
            ]
        )
        widget_checker.key("/")
        widget_checker.expect_screen(
            [
                "> ○ a               ",
                "  ○ b               ",
                "  ○ c               ",
                "/ Filter options... ",
                "C-d accept • f1 help",
            ]
        )
        widget_checker.key("a")
        widget_checker.expect_screen(
            [
                "> ○ a               ",
                "/ a                 ",
                "C-d accept • f1 help",
            ]
        )
        widget_checker.key(" ")
        widget_checker.expect_screen(
            [
                "No options to displa",
                "/ a                 ",
                "C-d accept • f1 help",
            ]
        )
        widget_checker.key("/")
        widget_checker.expect_screen(
            [
                "No options to displa",
                "/ a /               ",
                "C-d accept • f1 help",
            ]
        )
        widget_checker.key(yuio.widget.Key.BACKSPACE)
        widget_checker.key(yuio.widget.Key.BACKSPACE)
        widget_checker.expect_screen(
            [
                "> ○ a               ",
                "/ a                 ",
                "C-d accept • f1 help",
            ]
        )
        widget_checker.key(yuio.widget.Key.ENTER)
        widget_checker.expect_screen(
            [
                "> ◉ a               ",
                "/ a                 ",
                "C-d accept • f1 help",
            ]
        )
        widget_checker.key(yuio.widget.Key.BACKSPACE)
        widget_checker.expect_screen(
            [
                "> ◉ a               ",
                "  ○ b               ",
                "  ○ c               ",
                "/ Filter options... ",
                "C-d accept • f1 help",
            ]
        )
        widget_checker.key(yuio.widget.Key.TAB)
        widget_checker.expect_screen(
            [
                "  ◉ a               ",
                "> ○ b               ",
                "  ○ c               ",
                "/ Filter options... ",
                "C-d accept • f1 help",
            ]
        )
        widget_checker.key(yuio.widget.Key.BACKSPACE)
        widget_checker.expect_screen(
            [
                "  ◉ a               ",
                "> ○ b               ",
                "  ○ c               ",
                "C-d accept • f1 help",
                "                    ",
            ]
        )
        widget_checker.text("/c")
        widget_checker.expect_screen(
            [
                "> ○ c               ",
                "/ c                 ",
                "C-d accept • f1 help",
            ]
        )
        widget_checker.key(yuio.widget.Key.ESCAPE)
        widget_checker.expect_screen(
            [
                "  ◉ a               ",
                "  ○ b               ",
                "> ○ c               ",
                "C-d accept • f1 help",
                "                    ",
            ]
        )
        widget_checker.text("/b")
        widget_checker.key(yuio.widget.Key.ENTER)
        widget_checker.key("d", ctrl=True)

        result = widget_checker.check(
            yuio.widget.Multiselect(
                [
                    yuio.widget.Option(1, "a"),
                    yuio.widget.Option(2, "b"),
                    yuio.widget.Option(3, "c"),
                ]
            )
        )

        assert result == [1, 2]

    def test_filter(self, widget_checker: WidgetChecker[yuio.widget.Multiselect[int]]):
        widget_checker.text("/1")
        widget_checker.expect_screen(
            [
                "> ○ a               ",
                "/ 1                 ",
                "C-d accept • f1 help",
            ]
        )
        widget_checker.key(yuio.widget.Key.ENTER)
        widget_checker.key("d", ctrl=True)

        result = widget_checker.check(
            yuio.widget.Multiselect(
                [
                    yuio.widget.Option(1, "a"),
                    yuio.widget.Option(2, "b"),
                    yuio.widget.Option(3, "c"),
                ],
                filter=lambda opt, req: str(opt.value) == req,
            )
        )

        assert result == [1]

    def test_mapper(self, widget_checker: WidgetChecker[yuio.widget.Multiselect[int]]):
        widget_checker.text("/a")
        widget_checker.expect_screen(
            [
                "No options to displa",
                "/ a                 ",
                "C-d accept • f1 help",
            ]
        )
        widget_checker.key(yuio.widget.Key.BACKSPACE)
        widget_checker.key("A")
        widget_checker.expect_screen(
            [
                "> ○ a               ",
                "/ A                 ",
                "C-d accept • f1 help",
            ]
        )
        widget_checker.key(yuio.widget.Key.ENTER)
        widget_checker.key("d", ctrl=True)

        result = widget_checker.check(
            yuio.widget.Multiselect(
                [
                    yuio.widget.Option(1, "a"),
                    yuio.widget.Option(2, "b"),
                    yuio.widget.Option(3, "c"),
                ],
                mapper=lambda opt: opt.display_text.upper(),
            )
        )

        assert result == [1]


class TestInputWithCompletion:
    @pytest.fixture
    def widget(self):
        return yuio.widget.InputWithCompletion(
            yuio.complete.Choice(
                [
                    yuio.complete.Option("apple"),
                    yuio.complete.Option("banana"),
                    yuio.complete.Option("bamboo"),
                    yuio.complete.Option("mayweed"),
                ]
            )
        )

    @pytest.fixture
    def widget_list(self):
        return yuio.widget.InputWithCompletion(
            yuio.complete.List(
                yuio.complete.Choice(
                    [
                        yuio.complete.Option("apple"),
                        yuio.complete.Option("banana"),
                        yuio.complete.Option("bamboo"),
                        yuio.complete.Option("mayweed"),
                    ]
                )
            )
        )

    def test_simple(
        self,
        widget_checker: WidgetChecker[yuio.widget.InputWithCompletion],
        widget: yuio.widget.InputWithCompletion,
    ):
        widget_checker.expect_screen(
            [
                ">                   ",
                "f1 help             ",
                "                    ",
                "                    ",
                "                    ",
            ]
        )
        widget_checker.expect_widget_to_continue()

        widget_checker.check(widget)

    def test_input(
        self,
        widget_checker: WidgetChecker[yuio.widget.InputWithCompletion],
        widget: yuio.widget.InputWithCompletion,
    ):
        widget_checker.expect_screen(
            [
                ">                   ",
                "f1 help             ",
                "                    ",
                "                    ",
                "                    ",
            ]
        )
        widget_checker.text("abc")
        widget_checker.expect_screen(
            [
                "> abc               ",
                "f1 help             ",
                "                    ",
                "                    ",
                "                    ",
            ]
        )
        widget_checker.key(yuio.widget.Key.ENTER)

        result = widget_checker.check(widget)
        assert result == "abc"

    def test_no_completion(
        self,
        widget_checker: WidgetChecker[yuio.widget.InputWithCompletion],
        widget: yuio.widget.InputWithCompletion,
    ):
        widget_checker.expect_screen(
            [
                ">                   ",
                "f1 help             ",
                "                    ",
                "                    ",
                "                    ",
            ]
        )
        widget_checker.text("x")
        widget_checker.expect_screen(
            [
                "> x                 ",
                "f1 help             ",
                "                    ",
                "                    ",
                "                    ",
            ]
        )
        widget_checker.key(yuio.widget.Key.TAB)
        widget_checker.expect_screen(
            [
                "> x                 ",
                "f1 help             ",
                "                    ",
                "                    ",
                "                    ",
            ]
        )
        widget_checker.key(yuio.widget.Key.ENTER)

        result = widget_checker.check(widget)
        assert result == "x"

    def test_finish_single_option(
        self,
        widget_checker: WidgetChecker[yuio.widget.InputWithCompletion],
        widget: yuio.widget.InputWithCompletion,
    ):
        widget_checker.expect_screen(
            [
                ">                   ",
                "f1 help             ",
                "                    ",
                "                    ",
                "                    ",
            ]
        )
        widget_checker.text("a")
        widget_checker.key(yuio.widget.Key.TAB)
        widget_checker.expect_screen(
            [
                "> apple             ",
                "f1 help             ",
                "                    ",
                "                    ",
                "                    ",
            ]
        )
        widget_checker.key(yuio.widget.Key.ENTER)

        result = widget_checker.check(widget)
        assert result == "apple"

    def test_finish_single_option_part(
        self,
        widget_checker: WidgetChecker[yuio.widget.InputWithCompletion],
        widget: yuio.widget.InputWithCompletion,
    ):
        widget_checker.expect_screen(
            [
                ">                   ",
                "f1 help             ",
                "                    ",
                "                    ",
                "                    ",
            ]
        )
        widget_checker.text("b")
        widget_checker.key(yuio.widget.Key.TAB)
        widget_checker.expect_screen(
            [
                "> ba                ",
                "f1 help             ",
                "                    ",
                "                    ",
                "                    ",
            ]
        )
        widget_checker.text("n")
        widget_checker.key(yuio.widget.Key.TAB)
        widget_checker.key(yuio.widget.Key.ENTER)

        result = widget_checker.check(widget)
        assert result == "banana"

    def test_finish_single_option_and_undo(
        self,
        widget_checker: WidgetChecker[yuio.widget.InputWithCompletion],
        widget: yuio.widget.InputWithCompletion,
    ):
        widget_checker.expect_screen(
            [
                ">                   ",
                "f1 help             ",
                "                    ",
                "                    ",
                "                    ",
            ]
        )
        widget_checker.text("a")
        widget_checker.key(yuio.widget.Key.TAB)
        widget_checker.expect_screen(
            [
                "> apple             ",
                "f1 help             ",
                "                    ",
                "                    ",
                "                    ",
            ]
        )
        widget_checker.key("-", ctrl=True)
        widget_checker.expect_screen(
            [
                "> a                 ",
                "f1 help             ",
                "                    ",
                "                    ",
                "                    ",
            ]
        )
        widget_checker.key(yuio.widget.Key.ENTER)

        result = widget_checker.check(widget)
        assert result == "a"

    def test_complete(
        self,
        widget_checker: WidgetChecker[yuio.widget.InputWithCompletion],
        widget: yuio.widget.InputWithCompletion,
    ):
        widget_checker.text("ba")
        widget_checker.expect_screen(
            [
                "> ba                ",
                "f1 help             ",
                "                    ",
                "                    ",
                "                    ",
            ]
        )
        widget_checker.key(yuio.widget.Key.TAB)
        widget_checker.expect_screen(
            [
                "> ba                ",
                "  bamboo    banana  ",
                "f1 help             ",
                "                    ",
                "                    ",
            ]
        )
        widget_checker.key(yuio.widget.Key.TAB)
        widget_checker.expect_screen(
            [
                "> bamboo            ",
                "> bamboo    banana  ",
                "f1 help             ",
                "                    ",
                "                    ",
            ]
        )
        widget_checker.key(yuio.widget.Key.TAB)
        widget_checker.expect_screen(
            [
                "> banana            ",
                "  bamboo  > banana  ",
                "f1 help             ",
                "                    ",
                "                    ",
            ]
        )
        widget_checker.key(yuio.widget.Key.ENTER)
        widget_checker.expect_screen(
            [
                "> banana            ",
                "f1 help             ",
                "                    ",
                "                    ",
                "                    ",
            ]
        )
        widget_checker.key(yuio.widget.Key.ENTER)

        result = widget_checker.check(widget)
        assert result == "banana"

    def test_navigate_completions(
        self,
        widget_checker: WidgetChecker[yuio.widget.InputWithCompletion],
        widget: yuio.widget.InputWithCompletion,
    ):
        widget_checker.text("ba")
        widget_checker.expect_screen(
            [
                "> ba                ",
                "f1 help             ",
                "                    ",
                "                    ",
                "                    ",
            ]
        )
        widget_checker.key(yuio.widget.Key.TAB)
        widget_checker.expect_screen(
            [
                "> ba                ",
                "  bamboo    banana  ",
                "f1 help             ",
                "                    ",
                "                    ",
            ]
        )
        widget_checker.key(yuio.widget.Key.ARROW_DOWN)
        widget_checker.expect_screen(
            [
                "> bamboo            ",
                "> bamboo    banana  ",
                "f1 help             ",
                "                    ",
                "                    ",
            ]
        )
        widget_checker.key(yuio.widget.Key.ARROW_RIGHT)
        widget_checker.expect_screen(
            [
                "> banana            ",
                "  bamboo  > banana  ",
                "f1 help             ",
                "                    ",
                "                    ",
            ]
        )
        widget_checker.key(yuio.widget.Key.ENTER)
        widget_checker.expect_screen(
            [
                "> banana            ",
                "f1 help             ",
                "                    ",
                "                    ",
                "                    ",
            ]
        )
        widget_checker.key(yuio.widget.Key.ENTER)

        result = widget_checker.check(widget)
        assert result == "banana"

    def test_complete_with_trailing_text(
        self,
        widget_checker: WidgetChecker[yuio.widget.InputWithCompletion],
        widget: yuio.widget.InputWithCompletion,
    ):
        widget_checker.text("xxx")
        widget_checker.key("a", ctrl=True)
        widget_checker.text("ba")
        widget_checker.expect_screen(
            [
                "> baxxx             ",
                "f1 help             ",
                "                    ",
                "                    ",
                "                    ",
            ]
        )
        widget_checker.key(yuio.widget.Key.TAB)
        widget_checker.expect_screen(
            [
                "> baxxx             ",
                "  bamboo    banana  ",
                "f1 help             ",
                "                    ",
                "                    ",
            ]
        )
        widget_checker.key(yuio.widget.Key.TAB)
        widget_checker.expect_screen(
            [
                "> bamboo            ",
                "> bamboo    banana  ",
                "f1 help             ",
                "                    ",
                "                    ",
            ]
        )
        widget_checker.key(yuio.widget.Key.TAB)
        widget_checker.expect_screen(
            [
                "> banana            ",
                "  bamboo  > banana  ",
                "f1 help             ",
                "                    ",
                "                    ",
            ]
        )
        widget_checker.key(yuio.widget.Key.ENTER)
        widget_checker.expect_screen(
            [
                "> banana            ",
                "f1 help             ",
                "                    ",
                "                    ",
                "                    ",
            ]
        )
        widget_checker.key(yuio.widget.Key.ENTER)

        result = widget_checker.check(widget)
        assert result == "banana"

    def test_cancel(
        self,
        widget_checker: WidgetChecker[yuio.widget.InputWithCompletion],
        widget: yuio.widget.InputWithCompletion,
    ):
        widget_checker.text("ba")
        widget_checker.key(yuio.widget.Key.TAB)
        widget_checker.expect_screen(
            [
                "> ba                ",
                "  bamboo    banana  ",
                "f1 help             ",
                "                    ",
                "                    ",
            ]
        )
        widget_checker.key(yuio.widget.Key.ESCAPE)
        widget_checker.expect_screen(
            [
                "> ba                ",
                "f1 help             ",
                "                    ",
                "                    ",
                "                    ",
            ]
        )
        widget_checker.key(yuio.widget.Key.TAB)
        widget_checker.key(yuio.widget.Key.TAB)
        widget_checker.expect_screen(
            [
                "> bamboo            ",
                "> bamboo    banana  ",
                "f1 help             ",
                "                    ",
                "                    ",
                "                    ",
            ]
        )
        widget_checker.key(yuio.widget.Key.ESCAPE)
        widget_checker.expect_screen(
            [
                "> ba                ",
                "f1 help             ",
                "                    ",
                "                    ",
                "                    ",
            ]
        )
        widget_checker.key(yuio.widget.Key.ENTER)

        result = widget_checker.check(widget)
        assert result == "ba"

    def test_undo(
        self,
        widget_checker: WidgetChecker[yuio.widget.InputWithCompletion],
        widget: yuio.widget.InputWithCompletion,
    ):
        widget_checker.text("ba")
        widget_checker.key(yuio.widget.Key.TAB)
        widget_checker.expect_screen(
            [
                "> ba                ",
                "  bamboo    banana  ",
                "f1 help             ",
                "                    ",
                "                    ",
            ]
        )
        widget_checker.key("-", ctrl=True)
        widget_checker.expect_screen(
            [
                "> ba                ",
                "f1 help             ",
                "                    ",
                "                    ",
                "                    ",
            ]
        )
        widget_checker.key(yuio.widget.Key.TAB)
        widget_checker.key(yuio.widget.Key.TAB)
        widget_checker.expect_screen(
            [
                "> bamboo            ",
                "> bamboo    banana  ",
                "f1 help             ",
                "                    ",
                "                    ",
                "                    ",
            ]
        )
        widget_checker.key("-", ctrl=True)
        widget_checker.expect_screen(
            [
                "> ba                ",
                "f1 help             ",
                "                    ",
                "                    ",
                "                    ",
            ]
        )
        widget_checker.key(yuio.widget.Key.ENTER)

        result = widget_checker.check(widget)
        assert result == "ba"

    def test_continue_typing(
        self,
        widget_checker: WidgetChecker[yuio.widget.InputWithCompletion],
        widget: yuio.widget.InputWithCompletion,
    ):
        widget_checker.text("ba")
        widget_checker.key(yuio.widget.Key.TAB)
        widget_checker.key(yuio.widget.Key.TAB)
        widget_checker.key(yuio.widget.Key.TAB)
        widget_checker.expect_screen(
            [
                "> banana            ",
                "  bamboo  > banana  ",
                "f1 help             ",
                "                    ",
                "                    ",
                "                    ",
            ]
        )
        widget_checker.key("s")
        widget_checker.expect_screen(
            [
                "> bananas           ",
                "f1 help             ",
                "                    ",
                "                    ",
                "                    ",
            ]
        )
        widget_checker.key(yuio.widget.Key.ENTER)
        result = widget_checker.check(widget)
        assert result == "bananas"

    def test_paste(
        self,
        widget_checker: WidgetChecker[yuio.widget.InputWithCompletion],
        widget: yuio.widget.InputWithCompletion,
    ):
        widget_checker.text("ba")
        widget_checker.key(yuio.widget.Key.TAB)
        widget_checker.key(yuio.widget.Key.TAB)
        widget_checker.key(yuio.widget.Key.TAB)
        widget_checker.expect_screen(
            [
                "> banana            ",
                "  bamboo  > banana  ",
                "f1 help             ",
                "                    ",
                "                    ",
                "                    ",
            ]
        )
        widget_checker.paste("ses")
        widget_checker.expect_screen(
            [
                "> bananases         ",
                "f1 help             ",
                "                    ",
                "                    ",
                "                    ",
            ]
        )
        widget_checker.key(yuio.widget.Key.ENTER)
        result = widget_checker.check(widget)
        assert result == "bananases"  # hobbitses!

    def test_continue_typing_and_undo(
        self,
        widget_checker: WidgetChecker[yuio.widget.InputWithCompletion],
        widget: yuio.widget.InputWithCompletion,
    ):
        widget_checker.text("ba")
        widget_checker.key(yuio.widget.Key.TAB)
        widget_checker.key(yuio.widget.Key.TAB)
        widget_checker.key(yuio.widget.Key.TAB)
        widget_checker.expect_screen(
            [
                "> banana            ",
                "  bamboo  > banana  ",
                "f1 help             ",
                "                    ",
                "                    ",
                "                    ",
            ]
        )
        widget_checker.key("s")
        widget_checker.expect_screen(
            [
                "> bananas           ",
                "f1 help             ",
                "                    ",
                "                    ",
                "                    ",
            ]
        )
        widget_checker.key("-", ctrl=True)
        widget_checker.expect_screen(
            [
                "> banana            ",
                "f1 help             ",
                "                    ",
                "                    ",
                "                    ",
            ]
        )
        widget_checker.key("-", ctrl=True)
        widget_checker.expect_screen(
            [
                "> ba                ",
                "f1 help             ",
                "                    ",
                "                    ",
                "                    ",
            ]
        )
        widget_checker.key("-", ctrl=True)
        widget_checker.expect_screen(
            [
                ">                   ",
                "f1 help             ",
                "                    ",
                "                    ",
                "                    ",
            ]
        )
        widget_checker.key(yuio.widget.Key.ENTER)
        result = widget_checker.check(widget)
        assert result == ""

    @pytest.mark.skip(reason="TODO")
    def test_rsymbols_on_enter(
        self,
        widget_checker: WidgetChecker[yuio.widget.InputWithCompletion],
        widget: yuio.widget.InputWithCompletion,
    ):
        pass

    @pytest.mark.skip(reason="TODO")
    def test_rsymbols_on_typing(
        self,
        widget_checker: WidgetChecker[yuio.widget.InputWithCompletion],
        widget: yuio.widget.InputWithCompletion,
    ):
        pass

    @pytest.mark.skip(reason="TODO")
    def test_rsymbols_on_esc(
        self,
        widget_checker: WidgetChecker[yuio.widget.InputWithCompletion],
        widget: yuio.widget.InputWithCompletion,
    ):
        pass

    @pytest.mark.skip(reason="TODO")
    def test_rsymbols_on_undo(
        self,
        widget_checker: WidgetChecker[yuio.widget.InputWithCompletion],
        widget: yuio.widget.InputWithCompletion,
    ):
        pass

    @pytest.mark.skip(reason="TODO")
    def test_rsymbols_on_paste(
        self,
        widget_checker: WidgetChecker[yuio.widget.InputWithCompletion],
        widget: yuio.widget.InputWithCompletion,
    ):
        pass

    # todo: test arrays


@pytest.mark.parametrize(
    ("keycodes", "expected"),
    [
        # Normal symbols.
        (["a"], [yuio.widget.KeyboardEvent("a")]),
        (["A"], [yuio.widget.KeyboardEvent("A")]),
        (["1"], [yuio.widget.KeyboardEvent("1")]),
        ([" "], [yuio.widget.KeyboardEvent(" ")]),
        (
            ["a", "b", "c"],
            [
                yuio.widget.KeyboardEvent("a"),
                yuio.widget.KeyboardEvent("b"),
                yuio.widget.KeyboardEvent("c"),
            ],
        ),
        # Special symbols.
        (["\t"], [yuio.widget.KeyboardEvent(yuio.widget.Key.TAB)]),
        (["\r"], [yuio.widget.KeyboardEvent(yuio.widget.Key.ENTER)]),
        (["\n"], [yuio.widget.KeyboardEvent(yuio.widget.Key.ENTER)]),
        (["\x7f"], [yuio.widget.KeyboardEvent(yuio.widget.Key.BACKSPACE)]),
        (["\x08"], [yuio.widget.KeyboardEvent(yuio.widget.Key.BACKSPACE)]),
        (["\x1b", ""], [yuio.widget.KeyboardEvent(yuio.widget.Key.ESCAPE)]),
        # Ctrl+letter.
        (["\x01"], [yuio.widget.KeyboardEvent("a", ctrl=True)]),
        (["\x02"], [yuio.widget.KeyboardEvent("b", ctrl=True)]),
        (["\x03"], [yuio.widget.KeyboardEvent("c", ctrl=True)]),
        (["\x04"], [yuio.widget.KeyboardEvent("d", ctrl=True)]),
        (["\x05"], [yuio.widget.KeyboardEvent("e", ctrl=True)]),
        (["\x06"], [yuio.widget.KeyboardEvent("f", ctrl=True)]),
        (["\x07"], [yuio.widget.KeyboardEvent("g", ctrl=True)]),
        (["\x0b"], [yuio.widget.KeyboardEvent("k", ctrl=True)]),
        (["\x0c"], [yuio.widget.KeyboardEvent("l", ctrl=True)]),
        (["\x0e"], [yuio.widget.KeyboardEvent("n", ctrl=True)]),
        (["\x0f"], [yuio.widget.KeyboardEvent("o", ctrl=True)]),
        (["\x10"], [yuio.widget.KeyboardEvent("p", ctrl=True)]),
        (["\x11"], [yuio.widget.KeyboardEvent("q", ctrl=True)]),
        (["\x12"], [yuio.widget.KeyboardEvent("r", ctrl=True)]),
        (["\x13"], [yuio.widget.KeyboardEvent("s", ctrl=True)]),
        (["\x14"], [yuio.widget.KeyboardEvent("t", ctrl=True)]),
        (["\x15"], [yuio.widget.KeyboardEvent("u", ctrl=True)]),
        (["\x16"], [yuio.widget.KeyboardEvent("v", ctrl=True)]),
        (["\x17"], [yuio.widget.KeyboardEvent("w", ctrl=True)]),
        (["\x18"], [yuio.widget.KeyboardEvent("x", ctrl=True)]),
        (["\x19"], [yuio.widget.KeyboardEvent("y", ctrl=True)]),
        (["\x1a"], [yuio.widget.KeyboardEvent("z", ctrl=True)]),
        (["\x1c"], [yuio.widget.KeyboardEvent("4", ctrl=True)]),
        (["\x1d"], [yuio.widget.KeyboardEvent("5", ctrl=True)]),
        (["\x1e"], [yuio.widget.KeyboardEvent("6", ctrl=True)]),
        (["\x1f"], [yuio.widget.KeyboardEvent("7", ctrl=True)]),
        # Alt+letter.
        (["\x1ba"], [yuio.widget.KeyboardEvent("a", alt=True)]),
        (["\x1bA"], [yuio.widget.KeyboardEvent("A", alt=True)]),
        (["\x1b1"], [yuio.widget.KeyboardEvent("1", alt=True)]),
        # Double escape means alt+escape.
        (
            ["\x1b\x1b"],
            [yuio.widget.KeyboardEvent(yuio.widget.Key.ESCAPE, alt=True)],
        ),
        # Multiple escapes fall back to alt+letter.
        (["\x1b\x1b\x1ba"], [yuio.widget.KeyboardEvent("a", alt=True)]),
        (
            ["\x1b\x1b\x1b"],
            [yuio.widget.KeyboardEvent(yuio.widget.Key.ESCAPE, alt=True)],
        ),
        # Arrow keys.
        (["\x1b[A"], [yuio.widget.KeyboardEvent(yuio.widget.Key.ARROW_UP)]),
        (["\x1b[B"], [yuio.widget.KeyboardEvent(yuio.widget.Key.ARROW_DOWN)]),
        (["\x1b[C"], [yuio.widget.KeyboardEvent(yuio.widget.Key.ARROW_RIGHT)]),
        (["\x1b[D"], [yuio.widget.KeyboardEvent(yuio.widget.Key.ARROW_LEFT)]),
        # Home/End.
        (["\x1b[H"], [yuio.widget.KeyboardEvent(yuio.widget.Key.HOME)]),
        (["\x1b[F"], [yuio.widget.KeyboardEvent(yuio.widget.Key.END)]),
        (["\x1b[1~"], [yuio.widget.KeyboardEvent(yuio.widget.Key.HOME)]),
        (["\x1b[4~"], [yuio.widget.KeyboardEvent(yuio.widget.Key.END)]),
        (["\x1b[7~"], [yuio.widget.KeyboardEvent(yuio.widget.Key.HOME)]),
        (["\x1b[8~"], [yuio.widget.KeyboardEvent(yuio.widget.Key.END)]),
        # Insert/Delete.
        (["\x1b[2~"], [yuio.widget.KeyboardEvent(yuio.widget.Key.INSERT)]),
        (["\x1b[3~"], [yuio.widget.KeyboardEvent(yuio.widget.Key.DELETE)]),
        # Page Up/Down.
        (["\x1b[5~"], [yuio.widget.KeyboardEvent(yuio.widget.Key.PAGE_UP)]),
        (["\x1b[6~"], [yuio.widget.KeyboardEvent(yuio.widget.Key.PAGE_DOWN)]),
        # Function keys.
        (["\x1b[11~"], [yuio.widget.KeyboardEvent(yuio.widget.Key.F1)]),
        (["\x1b[12~"], [yuio.widget.KeyboardEvent(yuio.widget.Key.F2)]),
        (["\x1b[13~"], [yuio.widget.KeyboardEvent(yuio.widget.Key.F3)]),
        (["\x1b[14~"], [yuio.widget.KeyboardEvent(yuio.widget.Key.F4)]),
        (["\x1b[15~"], [yuio.widget.KeyboardEvent(yuio.widget.Key.F5)]),
        (["\x1b[17~"], [yuio.widget.KeyboardEvent(yuio.widget.Key.F6)]),
        (["\x1b[18~"], [yuio.widget.KeyboardEvent(yuio.widget.Key.F7)]),
        (["\x1b[19~"], [yuio.widget.KeyboardEvent(yuio.widget.Key.F8)]),
        (["\x1b[20~"], [yuio.widget.KeyboardEvent(yuio.widget.Key.F9)]),
        (["\x1b[21~"], [yuio.widget.KeyboardEvent(yuio.widget.Key.F10)]),
        (["\x1b[23~"], [yuio.widget.KeyboardEvent(yuio.widget.Key.F11)]),
        (["\x1b[24~"], [yuio.widget.KeyboardEvent(yuio.widget.Key.F12)]),
        # Arrow keys with modifiers.
        (
            ["\x1b[1;2A"],
            [yuio.widget.KeyboardEvent(yuio.widget.Key.ARROW_UP, shift=True)],
        ),
        (
            ["\x1b[1;3A"],
            [yuio.widget.KeyboardEvent(yuio.widget.Key.ARROW_UP, alt=True)],
        ),
        (
            ["\x1b[1;4A"],
            [yuio.widget.KeyboardEvent(yuio.widget.Key.ARROW_UP, alt=True, shift=True)],
        ),
        (
            ["\x1b[1;5A"],
            [yuio.widget.KeyboardEvent(yuio.widget.Key.ARROW_UP, ctrl=True)],
        ),
        (
            ["\x1b[1;6A"],
            [
                yuio.widget.KeyboardEvent(
                    yuio.widget.Key.ARROW_UP, ctrl=True, shift=True
                )
            ],
        ),
        (
            ["\x1b[1;7A"],
            [yuio.widget.KeyboardEvent(yuio.widget.Key.ARROW_UP, ctrl=True, alt=True)],
        ),
        (
            ["\x1b[1;8A"],
            [
                yuio.widget.KeyboardEvent(
                    yuio.widget.Key.ARROW_UP, ctrl=True, alt=True, shift=True
                )
            ],
        ),
        (
            ["\x1b[1;5B"],
            [yuio.widget.KeyboardEvent(yuio.widget.Key.ARROW_DOWN, ctrl=True)],
        ),
        (
            ["\x1b[1;5C"],
            [yuio.widget.KeyboardEvent(yuio.widget.Key.ARROW_RIGHT, ctrl=True)],
        ),
        (
            ["\x1b[1;5D"],
            [yuio.widget.KeyboardEvent(yuio.widget.Key.ARROW_LEFT, ctrl=True)],
        ),
        (
            ["\x1b[3;5~"],
            [yuio.widget.KeyboardEvent(yuio.widget.Key.DELETE, ctrl=True)],
        ),
        # SS3 arrow keys.
        (["\x1bOA"], [yuio.widget.KeyboardEvent(yuio.widget.Key.ARROW_UP)]),
        (["\x1bOB"], [yuio.widget.KeyboardEvent(yuio.widget.Key.ARROW_DOWN)]),
        (["\x1bOC"], [yuio.widget.KeyboardEvent(yuio.widget.Key.ARROW_RIGHT)]),
        (["\x1bOD"], [yuio.widget.KeyboardEvent(yuio.widget.Key.ARROW_LEFT)]),
        # SS3 function keys.
        (["\x1bOP"], [yuio.widget.KeyboardEvent(yuio.widget.Key.F1)]),
        (["\x1bOQ"], [yuio.widget.KeyboardEvent(yuio.widget.Key.F2)]),
        (["\x1bOR"], [yuio.widget.KeyboardEvent(yuio.widget.Key.F3)]),
        (["\x1bOS"], [yuio.widget.KeyboardEvent(yuio.widget.Key.F4)]),
        # SS3 Home/End.
        (["\x1bOH"], [yuio.widget.KeyboardEvent(yuio.widget.Key.HOME)]),
        (["\x1bOF"], [yuio.widget.KeyboardEvent(yuio.widget.Key.END)]),
        # Shift+Tab (SS3 Z).
        (["\x1bOZ"], [yuio.widget.KeyboardEvent(yuio.widget.Key.TAB, shift=True)]),
        # SS3 Enter.
        (["\x1bOM"], [yuio.widget.KeyboardEvent(yuio.widget.Key.ENTER)]),
        # CSI u format.
        (["\x1b[97u"], [yuio.widget.KeyboardEvent("a")]),
        (["\x1b[97;2u"], [yuio.widget.KeyboardEvent("a", shift=True)]),
        (["\x1b[97;3u"], [yuio.widget.KeyboardEvent("a", alt=True)]),
        (["\x1b[97;5u"], [yuio.widget.KeyboardEvent("a", ctrl=True)]),
        (
            ["\x1b[97;8u"],
            [yuio.widget.KeyboardEvent("a", ctrl=True, alt=True, shift=True)],
        ),
        # CSI 27 format.
        (["\x1b[27;1;27~"], [yuio.widget.KeyboardEvent(yuio.widget.Key.ESCAPE)]),
        (["\x1b[27;2;97~"], [yuio.widget.KeyboardEvent("a", shift=True)]),
        (["\x1b[27;3;97~"], [yuio.widget.KeyboardEvent("a", alt=True)]),
        (["\x1b[27;5;97~"], [yuio.widget.KeyboardEvent("a", ctrl=True)]),
        (
            ["\x1b[27;8;97~"],
            [yuio.widget.KeyboardEvent("a", ctrl=True, alt=True, shift=True)],
        ),
        # DCS are ignored.
        (["\x1b]ignored\x1b\\"], []),
        (["\x1b]", "ignored", "\x1b\\"], []),
        (["\x1b]ignored\x9c"], []),
        # 8-bit CSI (0x9b).
        (["\x9bA"], [yuio.widget.KeyboardEvent(yuio.widget.Key.ARROW_UP)]),
        (["\x9bB"], [yuio.widget.KeyboardEvent(yuio.widget.Key.ARROW_DOWN)]),
        (["\x9b3~"], [yuio.widget.KeyboardEvent(yuio.widget.Key.DELETE)]),
        # 8-bit SS3 (0x8f).
        (["\x8fP"], [yuio.widget.KeyboardEvent(yuio.widget.Key.F1)]),
        (["\x8fA"], [yuio.widget.KeyboardEvent(yuio.widget.Key.ARROW_UP)]),
        # 8-bit DCS (0x90)
        (["\x90ignored\x1b\\"], []),
        # 8-bit SS2 (0x9d)
        (["\x9dignored\x1b\\"], []),
        # ESC [ without continuation gives alt+[.
        (["\x1b["], [yuio.widget.KeyboardEvent("[", alt=True)]),
        # ESC O without continuation gives alt+O, not SS3.
        (["\x1bO"], [yuio.widget.KeyboardEvent("O", alt=True)]),
        # Unicode characters.
        (["é"], [yuio.widget.KeyboardEvent("é")]),
        (["日"], [yuio.widget.KeyboardEvent("日")]),
        (["🎉"], [yuio.widget.KeyboardEvent("🎉")]),
        # High characters (>= 160).
        (["\xa0"], [yuio.widget.KeyboardEvent("\xa0")]),
        (["\xff"], [yuio.widget.KeyboardEvent("\xff")]),
        # Escape sequences come in a single chunk.
        (
            ["", "AB", "\x1b[AA\x1b[BB"],
            [
                yuio.widget.KeyboardEvent("A"),
                yuio.widget.KeyboardEvent("B"),
                yuio.widget.KeyboardEvent(yuio.widget.Key.ARROW_UP),
                yuio.widget.KeyboardEvent("A"),
                yuio.widget.KeyboardEvent(yuio.widget.Key.ARROW_DOWN),
                yuio.widget.KeyboardEvent("B"),
            ],
        ),
        # Bracketed paste.
        (
            ["\x1b[200~hello\x1b[201~"],
            [yuio.widget.KeyboardEvent(yuio.widget.Key.PASTE, paste_str="hello")],
        ),
        # Bracketed paste - text comes in chunks.
        (
            ["\x1b[200~", "hello", "\x1b[201~"],
            [yuio.widget.KeyboardEvent(yuio.widget.Key.PASTE, paste_str="hello")],
        ),
        (
            ["\x1b[200~", "hello ", "world", "\x1b[201~"],
            [yuio.widget.KeyboardEvent(yuio.widget.Key.PASTE, paste_str="hello world")],
        ),
        (
            ["\x1b[200~", "line1\nline2", "\x1b[201~"],
            [
                yuio.widget.KeyboardEvent(
                    yuio.widget.Key.PASTE, paste_str="line1\nline2"
                )
            ],
        ),
        (
            ["\x1b[200~", "", "\x1b[201~"],
            [yuio.widget.KeyboardEvent(yuio.widget.Key.PASTE, paste_str="")],
        ),
        # Paste with special characters.
        (
            ["\x1b[200~", "tab\there", "\x1b[201~"],
            [yuio.widget.KeyboardEvent(yuio.widget.Key.PASTE, paste_str="tab\there")],
        ),
        # Paste is followed by other characters.
        (
            ["\x1b[200~", "tab\there", "\x1b[201~AB"],
            [
                yuio.widget.KeyboardEvent(yuio.widget.Key.PASTE, paste_str="tab\there"),
                yuio.widget.KeyboardEvent("A"),
                yuio.widget.KeyboardEvent("B"),
            ],
        ),
    ],
)
def test_event_stream(
    keycodes: list[str],
    expected: list[yuio.widget.KeyboardEvent],
    monkeypatch,
):
    keycode_iter = iter(keycodes)
    monkeypatch.setattr("yuio.term._read_keycode", lambda *_: next(keycode_iter, "$"))

    stream = yuio.widget._event_stream(None, None)  # type: ignore
    for event in expected:
        assert next(stream) == event
    assert next(stream) == yuio.widget.KeyboardEvent("$")


class TestTaskWidget:
    @pytest.fixture
    def theme(self) -> yuio.theme.Theme:
        class Statuses(_TestTheme):
            rules = {
                "task[status=running]": "red",
                "task[status=done]": ["green", yuio.theme.MARKER("+ ")],
                "task > bar > done": [
                    "bold",
                    yuio.theme.GRADIENT("#ff0000", "#0000ff"),
                ],
            }

        return Statuses()

    def test_the_message_follows_the_status(self, ostream, rc):
        task = yuio.widget.Task("message")
        for status, colors in [("RUNNING", "rrrrrrr"), ("DONE", "ggggggg")]:
            task.status = yuio.widget.Task.Status[status]
            rc.prepare()
            task.draw(rc)
            rc.render()
            drawn = RcCompare.from_commands(ostream.getvalue())
            assert (drawn.screen[0][2:9], drawn.colors[0][2:9]) == ("message", colors)

    def test_a_printed_task_reads_its_marker_in_its_status(self, theme):
        task = yuio.widget.Task("message")
        task.status = yuio.widget.Task.Status.DONE
        ctx = yuio.string.ReprContext.make_dummy(theme=theme)
        assert str(ctx.str(task)) == "+ message - done"

    def test_a_drawn_task_prints_in_the_form_its_destination_needs(self, rc, theme):
        link = yuio.string.Link("report", url="http://x.y")
        task = yuio.widget.Task("%s", link)
        task.status = yuio.widget.Task.Status.DONE
        rc.prepare()
        task.draw(rc)
        plain = yuio.string.ReprContext.make_dummy(theme=theme).term
        ctx = yuio.string.ReprContext(term=plain, theme=theme, width=rc.width)
        assert str(ctx.str(task)) == "+ report [http://x.y] - done"

    @pytest.mark.parametrize("gradient", [True, False])
    def test_the_bar_lays_its_gradient_over_the_done_color(self, term, theme, gradient):
        class Plain(_TestTheme):
            rules = {"task > bar > done": "bold"}

        rc = yuio.widget.RenderContext(term, theme if gradient else Plain())
        rc._override_wh = (20, 5)
        rc.prepare()
        task = yuio.widget.Task("t")
        task.status = yuio.widget.Task.Status.RUNNING
        task.progress(1.0)
        task.draw(rc)

        def code(color: yuio.color.Color) -> str:
            return (color | yuio.color.Color.STYLE_BOLD).as_code(term.color_support)

        hex = yuio.color.Color.fore_from_hex
        ends = (
            [hex("#ff0000"), hex("#0000ff")] if gradient else [yuio.color.Color()] * 2
        )
        assert "".join(rc._lines[0]).rstrip() == "■■■■■ t - 100.00%"
        assert [rc._colors[0][0], rc._colors[0][4]] == [code(color) for color in ends]

    def test_each_cell_takes_the_gradient_at_its_place(self, ostream, istream):
        class Graded(_TestTheme):
            rules = {
                "task > bar > done": yuio.theme.GRADIENT("#ff0000", "#0000ff"),
                "task > bar > pending": yuio.theme.GRADIENT("#00ff00", "#ffffff"),
            }

        term = make_term(ostream, istream, is_unicode=False)
        theme = Graded()
        theme.progress_bar_width = 7  # `[`, five cells, `]`
        rc = yuio.widget.RenderContext(term, theme)
        rc._override_wh = (20, 5)
        rc.prepare()
        task = yuio.widget.Task("t")
        task.status = yuio.widget.Task.Status.RUNNING
        task.progress(0.5)
        task.draw(rc)
        assert "".join(rc._lines[0]).startswith("[-->  ]")
        hex = yuio.color.Color.fore_from_hex
        done = yuio.color.Color.lerp(hex("#ff0000"), hex("#0000ff"))
        pending = yuio.color.Color.lerp(hex("#00ff00"), hex("#ffffff"))
        # The transition takes the third of five places, after two done cells.
        assert rc._colors[0][1:6] == [
            color.as_code(term.color_support)
            for color in (done(0), done(1 / 4), done(2 / 4), pending(3 / 4), pending(1))
        ]

    def test_a_gradient_with_equal_ends_colors_its_cells(self, ostream, istream):
        class Flat(_TestTheme):
            rules = {
                "task > bar > done": yuio.theme.GRADIENT("#ff0000", "#ff0000"),
                "task > bar > pending": yuio.theme.GRADIENT("#00ff00", "#00ff00"),
            }

        term = make_term(ostream, istream, is_unicode=False)
        theme = Flat()
        theme.progress_bar_width = 7  # `[`, five cells, `]`
        rc = yuio.widget.RenderContext(term, theme)
        rc._override_wh = (20, 5)
        rc.prepare()
        task = yuio.widget.Task("t")
        task.status = yuio.widget.Task.Status.RUNNING
        task.progress(0.5)
        task.draw(rc)
        assert "".join(rc._lines[0]).startswith("[-->  ]")
        done, pending = (
            yuio.color.Color.fore_from_hex(hex).as_code(term.color_support)
            for hex in ("#ff0000", "#00ff00")
        )
        assert rc._colors[0][1:6] == [done] * 3 + [pending] * 2

    def test_a_comment_reset_during_a_draw_still_draws(self, ostream, rc):
        stored = []

        class Reset(yuio.widget.Task):
            # Another thread's `comment()` resets the cached comment
            # right after each store.
            @property
            def _yuio_internal__cached_comment(self):
                return None

            @_yuio_internal__cached_comment.setter
            def _yuio_internal__cached_comment(self, value):
                stored.append(value)

        task = Reset("t", comment="c")
        task.status = yuio.widget.Task.Status.RUNNING
        rc.prepare()
        task.draw(rc)
        rc.render()
        # The draw stored its comment where the reset can reach it.
        assert [value for value in stored if value is not None]
        assert RcCompare.from_commands(ostream.getvalue()).screen[0].rstrip()[-5:] == (
            "t - c"
        )

    def test_a_comment_is_built_again_under_another_theme(self, term):
        def themed(color):
            class Coded(_TestTheme):
                rules = {"task > aside code": color}

            return Coded()

        task = yuio.widget.Task("t", comment="`x`")
        task.status = yuio.widget.Task.Status.RUNNING
        cells = []
        for color in ["red", "green"]:
            rc = yuio.widget.RenderContext(term, themed(color))
            rc._override_wh = (20, 5)
            rc.prepare()
            task.draw(rc)
            line = "".join(rc._lines[0])
            cells.append(rc._colors[0][line.index("x")])
        red, green = (
            c.as_code(term.color_support)
            for c in (yuio.color.Color.FORE_RED, yuio.color.Color.FORE_GREEN)
        )
        assert cells == [red, green]

    def test_a_new_height_does_not_format_the_texts_again(self, rc):
        formatted = []

        class Arg:
            def __str__(self):
                formatted.append(self)
                return "x"

        message, comment = Arg(), Arg()
        task = yuio.widget.Task("%s", message)
        task.comment("%s", comment)
        task.status = yuio.widget.Task.Status.RUNNING
        rc.prepare()
        for height in (3, 4):
            with rc.frame(0, 0, height=height):
                task.draw(rc)
        assert formatted == [message, comment]


class TestTaskParts:
    @pytest.fixture
    def theme(self) -> yuio.theme.Theme:
        class Parts(_TestTheme):
            rules = {
                "task": "white",
                "task > marker": "magenta",
                "task > sep": "yellow",
                "task > progress": "cyan",
                "task > aside": "green",
                "task > bar": "blue",
                "task > bar > done": "red",
                "task > bar > pending": "black",
            }

        return Parts()

    @pytest.fixture
    def term(self, ostream, istream):
        return make_term(ostream, istream, is_unicode=False)

    def draw(self, ostream, rc, task) -> RcCompare:
        rc.prepare()
        task.draw(rc)
        rc.render()
        return RcCompare.from_commands(ostream.getvalue())

    def test_each_part_of_a_running_task_draws_in_its_own_scope(self, ostream, rc):
        task = yuio.widget.Task("t", comment="c")
        task.status = yuio.widget.Task.Status.RUNNING
        task.progress(0.5)
        drawn = self.draw(ostream, rc, task)
        # TestTheme's bar is 5 wide: `[`, done, transition, pending, `]`.
        assert drawn.screen[0].rstrip() == "[-> ] t - 50.00% - c"
        assert drawn.colors[0][:5] == "brrkb"
        parts = [("t", 0), (" - ", 0), ("50.00%", 0), (" - ", 1), ("c", 0)]
        assert [_cells(drawn, 0, s, n) for s, n in parts] == [
            "w",
            "yyy",
            "cccccc",
            "yyy",
            "g",
        ]

    def test_a_bar_with_no_room_draws_the_spinner(self, ostream, rc, theme):
        theme.progress_bar_width = 3  # `[`, one cell, `]`
        task = yuio.widget.Task("t")
        task.status = yuio.widget.Task.Status.RUNNING
        task.progress(0.5)
        drawn = self.draw(ostream, rc, task)
        assert drawn.screen[0].rstrip() == "# t - 50.00%"

    @pytest.mark.parametrize("slot", [yuio.theme.BAR_DONE, yuio.theme.BAR_PENDING])
    def test_a_bar_without_a_symbol_for_its_cells_draws_the_spinner(
        self, ostream, term, theme, slot
    ):
        theme.add_rule("task > bar", slot(""))
        rc = yuio.widget.RenderContext(term, theme)
        rc._override_wh = (20, 5)
        task = yuio.widget.Task("t")
        task.status = yuio.widget.Task.Status.RUNNING
        task.progress(0.5)
        drawn = self.draw(ostream, rc, task)
        assert drawn.screen[0].rstrip() == "# t - 50.00%"

    @pytest.mark.parametrize(
        ("status", "line"), [("RUNNING", "=> t - 3/10"), ("DONE", "=> t - done")]
    )
    def test_an_overridden_progressbar_replaces_all_before_the_message(
        self, ostream, rc, status, line
    ):
        class Arrow(yuio.widget.Task):
            def _draw_task_progressbar(self, rc):
                rc.write("=> ")

        task = Arrow("t")
        task.status = yuio.widget.Task.Status[status]
        task.progress(3, 10)
        drawn = self.draw(ostream, rc, task)
        assert drawn.screen[0].rstrip() == line

    def test_a_done_and_total_draw_in_progress_with_a_sep_between(self, ostream, rc):
        task = yuio.widget.Task("t")
        task.status = yuio.widget.Task.Status.RUNNING
        task.progress(3, 10)
        drawn = self.draw(ostream, rc, task)
        assert drawn.screen[0].rstrip().endswith("t - 3/10")
        assert [_cells(drawn, 0, s) for s in ("3", "/", "10")] == ["c", "y", "cc"]

    def test_the_status_draws_its_mark_separator_and_word_in_their_scopes(
        self, ostream, rc
    ):
        for status, mark in [("RUNNING", "#"), ("DONE", ">")]:
            task = yuio.widget.Task("t")
            task.status = yuio.widget.Task.Status[status]
            drawn = self.draw(ostream, rc, task)
            assert (drawn.screen[0][0], drawn.colors[0][0]) == (mark, "m")
        assert [_cells(drawn, 0, s) for s in (" - ", "done")] == ["yyy", "cccc"]

    def test_a_printed_task_colors_its_parts(self, theme):
        task = yuio.widget.Task("t")
        task.status = yuio.widget.Task.Status.DONE
        ctx = yuio.string.ReprContext.make_dummy(
            theme=theme, color_support=yuio.term.ColorSupport.ANSI_TRUE
        )
        text = ctx.str(task)
        assert str(text) == "> t - done"

        def code(color):
            return color.as_code(yuio.term.ColorSupport.ANSI_TRUE)

        assert [color_at(text, s) for s in (">", "t", " - ", "done")] == [
            code(yuio.color.Color.FORE_MAGENTA),
            code(yuio.color.Color.FORE_WHITE),
            code(yuio.color.Color.FORE_YELLOW),
            code(yuio.color.Color.FORE_CYAN),
        ]


class TestLogTaskWidget:
    def test_layout_grows_with_lines(self, rc: yuio.widget.RenderContext):
        w = yuio.widget.LogTask("title")
        # No lines: just the header.
        assert w.layout(rc) == (1, 1)
        w.append_log_line(yuio.string.ColorizedString("a"))
        assert w.layout(rc) == (1, 2)
        w.append_log_line(yuio.string.ColorizedString("b"))
        assert w.layout(rc) == (1, 3)

    def test_ring_buffer_evicts_oldest(self, rc: yuio.widget.RenderContext):
        w = yuio.widget.LogTask("title", max_lines=2)
        w.append_log_line(yuio.string.ColorizedString("a"))
        w.append_log_line(yuio.string.ColorizedString("b"))
        w.append_log_line(yuio.string.ColorizedString("c"))

        # The first appended ("a") should have been evicted.
        lines = list(w._log_lines)
        assert len(lines) == 2
        assert [str(line) for line in lines] == ["b", "c"]

        # Layout reflects the capped buffer size.
        assert w.layout(rc) == (1, 3)

    def test_layout_caps_at_max_lines(self, rc: yuio.widget.RenderContext):
        w = yuio.widget.LogTask("title", max_lines=3)
        for i in range(10):
            w.append_log_line(yuio.string.ColorizedString(f"l{i}"))
        # 1 header + 3 lines, regardless of how many were appended.
        assert w.layout(rc) == (1, 4)
        assert len(w._log_lines) == 3


class TestVerticalLayout:
    def test_builder_returns_builder(self):
        builder = yuio.widget.VerticalLayout.builder()
        assert isinstance(builder, yuio.widget.VerticalLayoutBuilder)

    def test_builder_builds_layout(self):
        widget = (
            yuio.widget.VerticalLayout.builder()
            .add(yuio.widget.Line("hi"))
            .add(yuio.widget.Input(), receive_events=True)
            .build()
        )
        assert isinstance(widget, yuio.widget.VerticalLayout)


class _BrightNodeTheme(_TestTheme):
    # Colors a node's values, so the help bar's own color has to win over them.
    rules = {
        "hl[syntax=sh-usage] value": "green",
        "help-bar hint": "cyan",
        "help-bar hint hl *": "cyan",
    }


class _LoudNodeTheme(_TestTheme):
    # Colors a node's values, with no rule in the help bar to mute them.
    rules = {"hl[syntax=sh-usage] value": "green", "help-bar hint": "cyan"}


class _HelpWithNode(yuio.widget.Widget[None]):
    # Help data carrying a description node next to a string action.
    def __init__(self, node: yuio.desc.Desc):
        self._node = node

    def layout(self, rc: yuio.widget.RenderContext, /) -> tuple[int, int]:
        return 0, 0

    def draw(self, rc: yuio.widget.RenderContext, /):
        pass

    @yuio.widget.bind(yuio.widget.Key.TAB, show_in_inline_help=True)
    @yuio.widget.help(msg="next")
    def tab(self):
        pass

    @property
    def help_data(self) -> yuio.widget.WidgetHelp:
        return super().help_data.with_action(
            group="Input Format", msg=self._node, prepend=True, prepend_group=True
        )


class TestHelpWithDescNodes:
    @pytest.fixture
    def node(self) -> yuio.desc.Desc:
        return yuio.desc.Choice(
            ("alpha", "bravo", "charlie", "delta", "echo", "foxtrot")
        )

    @pytest.fixture
    def width(self, request: pytest.FixtureRequest) -> int:
        return getattr(request, "param", 40)

    @pytest.fixture
    def height(self) -> int:
        return 8

    @pytest.mark.parametrize("width", [40], indirect=True)
    def test_a_node_in_the_help_bar_is_cut_to_the_room_left(
        self, node, widget_checker: WidgetChecker[_HelpWithNode]
    ):
        # 40 columns, minus 7 for `f1 help`, minus 11 for `tab next` and its
        # separator, minus 3 for the node's own separator: 19 for the node.
        widget_checker.expect_screen(["{alpha|bravo|…} • tab next • f1 help".ljust(40)])
        widget_checker.expect_widget_to_continue()
        widget_checker.check(_HelpWithNode(node))

    @pytest.mark.parametrize("width", [40], indirect=True)
    def test_a_node_in_the_help_bar_takes_the_bar_color_only(
        self, node, widget_checker: WidgetChecker[_HelpWithNode]
    ):
        widget_checker.expect_screen(
            ["{alpha|bravo|…} • tab next • f1 help".ljust(40)],
            colors=["c" * 15 + " " * 25],
        )
        widget_checker.expect_widget_to_continue()
        widget_checker.check(_HelpWithNode(node), theme=_BrightNodeTheme())

    @pytest.mark.parametrize("width", [40], indirect=True)
    def test_a_theme_without_a_muting_rule_shows_the_nodes_colors(
        self, node, widget_checker: WidgetChecker[_HelpWithNode]
    ):
        widget_checker.expect_screen(
            ["{alpha|bravo|…} • tab next • f1 help".ljust(40)],
            colors=["cgggggcgggggccc" + " " * 25],
        )
        widget_checker.expect_widget_to_continue()
        widget_checker.check(_HelpWithNode(node), theme=_LoudNodeTheme())

    @pytest.mark.parametrize("width", [20], indirect=True)
    def test_a_node_that_cannot_fit_is_dropped(
        self, node, widget_checker: WidgetChecker[_HelpWithNode]
    ):
        widget_checker.expect_screen(["tab next • f1 help  "])
        widget_checker.expect_widget_to_continue()
        widget_checker.check(_HelpWithNode(node))

    @pytest.mark.parametrize("width", [60], indirect=True)
    def test_the_help_menu_shows_the_node_whole(
        self, node, widget_checker: WidgetChecker[_HelpWithNode]
    ):
        widget_checker.key(yuio.widget.Key.F1)
        widget_checker.expect_screen(
            [
                "Input Format".ljust(60),
                " " * 60,
                "            - alpha".ljust(60),
                "            - bravo".ljust(60),
                "            - charlie".ljust(60),
                "            - delta".ljust(60),
                "            - echo".ljust(60),
                ":".ljust(60),
            ]
        )
        widget_checker.expect_widget_to_continue()
        widget_checker.check(_HelpWithNode(node))

    @pytest.mark.parametrize("width", [60], indirect=True)
    def test_the_help_menu_lists_a_choice_one_value_per_line(
        self, node, widget_checker: WidgetChecker[_HelpWithNode]
    ):
        widget_checker.key(yuio.widget.Key.F1)
        widget_checker.expect_screen(
            [
                "Input Format".ljust(60),
                " " * 60,
                "            (comma-separated)".ljust(60),
                "            - alpha".ljust(60),
                "            - bravo".ljust(60),
                "            - charlie".ljust(60),
                "            - delta".ljust(60),
                ":".ljust(60),
            ]
        )
        widget_checker.expect_widget_to_continue()
        widget_checker.check(_HelpWithNode(yuio.desc.List(node, ",")))

    @pytest.mark.parametrize("width", [60], indirect=True)
    def test_help_menu_search_matches_the_node_text(
        self, node, widget_checker: WidgetChecker[_HelpWithNode]
    ):
        widget_checker.key(yuio.widget.Key.F1)
        widget_checker.text("/charlie")
        widget_checker.expect_screen(
            [
                "Input Format".ljust(60),
                " " * 60,
                "            - alpha".ljust(60),
                "            - bravo".ljust(60),
                "            - charlie".ljust(60),
                "            - delta".ljust(60),
                "            - echo".ljust(60),
                "/ charlie".ljust(60),
            ]
        )
        widget_checker.expect_widget_to_continue()
        widget_checker.check(_HelpWithNode(node))


class _TwoKeys(yuio.widget.Widget[None]):
    def layout(self, rc, /):
        return 0, 0

    def draw(self, rc, /):
        pass

    @yuio.widget.bind("x", ctrl=True, show_in_inline_help=True)
    @yuio.widget.bind("y", ctrl=True, show_in_inline_help=True)
    @yuio.widget.help(msg="cut", group="Edit")
    def cut(self):
        pass

    @property
    def help_data(self):
        return super().help_data.with_action(
            group="Input Format", msg="a hint", prepend=True, prepend_group=True
        )


class TestHelpParts:
    @pytest.fixture
    def theme(self) -> yuio.theme.Theme:
        class Parts(_TestTheme):
            rules = {
                "widget": "white",
                "help-bar > action": "red",
                "help-bar > hint": "green",
                "help-bar > sep": "yellow",
                "help-bar > action > sep": "blue",
                "help-bar > action > kbd": "magenta",
                "help-menu > heading": "red",
                "help-menu > action": "yellow",
                "help-menu > action > sep": "blue",
                "help-menu > action > kbd": "magenta",
                "help-menu > marker": "green",
            }

        return Parts()

    @pytest.fixture
    def width(self) -> int:
        return 40

    @pytest.fixture
    def height(self) -> int:
        return 24

    def test_each_part_of_the_help_bar_draws_in_its_own_scope(
        self, widget_checker, ostream
    ):
        drawn = _screenshot(widget_checker, ostream, 40, _TwoKeys())
        assert drawn.screen[0].rstrip() == "a hint • C-x/C-y cut • f1 help"
        cells = [
            _cells(drawn, 0, text, nth)
            for text, nth in [
                ("a hint", 0),
                (" • ", 0),
                ("C-x", 0),
                ("/", 0),
                ("cut", 0),
                (" • ", 1),
                ("f1", 0),
                ("help", 0),
            ]
        ]
        assert cells == ["gggggg", "yyy", "mmm", "b", "rrr", "yyy", "mm", "rrrr"]

    def test_each_part_of_the_help_screen_draws_in_its_own_scope(
        self, widget_checker, ostream
    ):
        drawn = _screenshot(widget_checker, ostream, 40, _TwoKeys(), yuio.widget.Key.F1)
        edit = next(i for i, l in enumerate(drawn.screen) if l.strip() == "Edit")
        keys = next(i for i, l in enumerate(drawn.screen) if "C-x/C-y" in l)
        assert _cells(drawn, edit, "Edit") == "rrrr"
        assert [_cells(drawn, keys, s) for s in ("C-x", "/", "cut")] == [
            "mmm",
            "b",
            "yyy",
        ]
        assert (drawn.screen[-1][0], drawn.colors[-1][0]) == (":", "g")

    def test_a_widget_that_runs_again_under_another_theme_builds_its_help_again(
        self, istream
    ):
        class Before(_TestTheme):
            rules = {
                "help-bar > hint": "red",
                "kbd[key=ctrl]": yuio.theme.KEY_LABEL("^"),
            }

        class After(_TestTheme):
            rules = {
                "help-bar > hint": "green",
                "kbd[key=ctrl]": yuio.theme.KEY_LABEL("ctrl+"),
            }

        widget = _TwoKeys()
        for theme, bar, color in [
            (Before(), "a hint • ^x/^y cut • f1 help", "rrrrrr"),
            (After(), "a hint • ctrl+x/ctrl+y cut • f1 help", "gggggg"),
        ]:
            ostream = io.StringIO()
            term = make_term(ostream, istream)
            checker = WidgetChecker[_TwoKeys](term, theme, 40, 24)
            drawn = _screenshot(checker, ostream, 40, widget)
            assert drawn.screen[0].rstrip() == bar
            assert _cells(drawn, 0, "a hint") == color

    @pytest.mark.parametrize(("before", "after"), [(20, 10), (10, 20)])
    def test_the_help_screen_scrolls_to_its_end_after_a_resize(
        self, term, theme, before, after
    ):
        widget_checker = WidgetChecker[_TwoKeys](term, theme, 40, before)
        shots: list[list[str]] = []

        def resize(_):
            yuio.widget.RenderContext._override_wh = (40, after)

        def screenshot(_):
            rows = RcCompare.from_commands(term.ostream.getvalue(), 40).screen
            shots.append([row.strip() for row in rows or []])

        widget_checker.key(yuio.widget.Key.F1)
        widget_checker.key(yuio.widget.Key.END)
        widget_checker.call(resize)
        widget_checker.key(yuio.widget.Key.END)
        widget_checker.call(screenshot)
        widget_checker.expect_widget_to_continue()
        widget_checker.check(_TwoKeys())
        # Two empty lines end the list, and the last one holds the prompt.
        assert shots[0][after - 3 : after] == ["bsp  means Backspace", "", ":"]


class TestBinding:
    def test_help_takes_the_event_from_a_binding(self):
        shown = yuio.widget.bind("s", ctrl=True, show_in_inline_help=True)
        hidden = yuio.widget.bind("q", show_in_detailed_help=False)
        assert isinstance(shown, yuio.widget.Binding)

        help = yuio.widget.WidgetHelp().with_action(shown, hidden, "F2", msg="save")

        event = yuio.widget.KeyboardEvent("s", ctrl=True)
        assert help.inline_help == [([event, "F2"], "save")]
        assert help.groups == {"Actions": [([event, "F2"], "save")]}


class TestMakeDummy:
    @pytest.mark.parametrize(
        ("height", "expected"),
        [(5, "Hello,\nwonderful\nworld\n\n\n"), (2, "Hello,\nwonderful\n")],
    )
    def test_text_is_wrapped_and_cut_to_the_size(self, height: int, expected: str):
        out = io.StringIO()
        rc = yuio.widget.RenderContext.make_dummy(width=10, height=height, ostream=out)
        widget = yuio.widget.Text("Hello, wonderful world")
        widget.layout(rc)
        widget.draw(rc)
        rc.render()
        assert out.getvalue() == expected

    def test_rows_as_wide_as_the_canvas_end_with_a_newline(self):
        out = io.StringIO()
        rc = yuio.widget.RenderContext.make_dummy(width=5, height=3, ostream=out)
        widget = yuio.widget.Text("Hello World ab")
        widget.layout(rc)
        widget.draw(rc)
        rc.render()
        assert out.getvalue() == "Hello\nWorld\nab\n"

    def test_each_render_prints_only_its_own_canvas(self):
        out = io.StringIO()
        rc = yuio.widget.RenderContext.make_dummy(width=10, height=1, ostream=out)
        rc.write("one")
        rc.render()
        rc.prepare()
        rc.write("two")
        rc.render()
        assert out.getvalue() == "one\ntwo\n"

    def test_theme_colors_are_used(self):
        class Theme(yuio.theme.Theme):
            colors = {"greeting": yuio.color.Color.FORE_RED}

        out = io.StringIO()
        rc = yuio.widget.RenderContext.make_dummy(
            width=20,
            height=1,
            ostream=out,
            theme=Theme(),
            color_support=yuio.term.ColorSupport.ANSI,
        )
        ctx = rc.make_repr_context()
        rc.write(yuio.string.colorize("<c greeting>Hello</c>", ctx=ctx))
        rc.render()
        assert out.getvalue() == "\x1b[;31mHello\x1b[m\n"

    def test_color_ends_with_the_canvas(self):
        out = io.StringIO()
        rc = yuio.widget.RenderContext.make_dummy(
            width=3, height=1, ostream=out, color_support=yuio.term.ColorSupport.ANSI
        )
        rc.write("abc", color=yuio.color.Color.FORE_RED)
        rc.render()
        rc.prepare()
        rc.write("xy")
        rc.render()
        assert out.getvalue() == "\x1b[;31mabc\x1b[m\nxy\n"

    def test_theme_is_adapted_for_the_terminal(self):
        class Theme(yuio.theme.Theme):
            @_t.override
            def for_term(self, term, palette, /):
                return adapted

        adapted = yuio.theme.Theme()
        rc = yuio.widget.RenderContext.make_dummy(theme=Theme())
        assert rc.theme is adapted

    @pytest.mark.parametrize("is_unicode", [True, False])
    def test_terminal_may_have_no_unicode(self, is_unicode: bool):
        rc = yuio.widget.RenderContext.make_dummy(is_unicode=is_unicode)
        assert rc.term.is_unicode is is_unicode

    def test_nothing_reaches_the_terminal_by_default(
        self, capfd: pytest.CaptureFixture[str]
    ):
        rc = yuio.widget.RenderContext.make_dummy(width=20, height=1)
        rc.write("Hello")
        rc.render()
        assert capfd.readouterr() == ("", "")
