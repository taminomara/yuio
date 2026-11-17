import copy
import dataclasses
import io
import pathlib
import textwrap
import warnings

import pytest

import yuio.color
import yuio.term
import yuio.theme

from .conftest import make_palette


class TestColors:
    def test_colors_immutable(self, theme):
        with pytest.raises(TypeError, match=r"Theme\.colors is immutable"):
            theme.colors = {}
        with pytest.raises(TypeError, match=r"Theme\.colors is immutable"):
            del theme.colors
        with pytest.raises(TypeError, match=r"Theme\.colors is immutable"):
            theme.colors["foo"] = "bar"
        with pytest.raises(TypeError, match=r"Theme\.colors is immutable"):
            del theme.colors["foo"]
        with pytest.raises(TypeError, match=r"Theme\.colors is immutable"):
            theme.__class__.colors = {}
        with pytest.raises(TypeError, match=r"Theme\.colors is immutable"):
            del theme.__class__.colors
        with pytest.raises(TypeError, match=r"Theme\.colors is immutable"):
            theme.__class__.colors["foo"] = "bar"
        with pytest.raises(TypeError, match=r"Theme\.colors is immutable"):
            del theme.__class__.colors["foo"]

    def test_get_color(self, theme):
        assert theme.get_color("code") == yuio.color.Color.FORE_MAGENTA
        assert theme.get_color("note") == yuio.color.Color.FORE_CYAN
        assert theme.get_color("bold") == yuio.color.Color.STYLE_BOLD
        assert theme.get_color("b") == yuio.color.Color.STYLE_BOLD
        assert theme.get_color("dim") == yuio.color.Color.STYLE_DIM
        assert theme.get_color("d") == yuio.color.Color.STYLE_DIM
        assert theme.get_color("normal") == yuio.color.Color.FORE_NORMAL
        assert theme.get_color("red") == yuio.color.Color.FORE_RED
        assert theme.get_color("green") == yuio.color.Color.FORE_GREEN
        assert theme.get_color("yellow") == yuio.color.Color.FORE_YELLOW
        assert theme.get_color("blue") == yuio.color.Color.FORE_BLUE
        assert theme.get_color("magenta") == yuio.color.Color.FORE_MAGENTA
        assert theme.get_color("cyan") == yuio.color.Color.FORE_CYAN
        assert theme.get_color("#ff0000") == yuio.color.Color(
            fore=yuio.color.ColorValue.from_rgb(0xFF, 0x00, 0x00)
        )
        assert theme.get_color("bg#ff0000") == yuio.color.Color(
            back=yuio.color.ColorValue.from_rgb(0xFF, 0x00, 0x00)
        )
        assert theme.get_color("#00ff00 bg#ff0000") == yuio.color.Color(
            fore=yuio.color.ColorValue.from_rgb(0x00, 0xFF, 0x00),
            back=yuio.color.ColorValue.from_rgb(0xFF, 0x00, 0x00),
        )
        with pytest.warns(yuio.theme.ThemeWarning, match=r"#ffxxyy"):
            assert theme.get_color("#ffxxyy") == yuio.color.Color.NONE
        with pytest.warns(yuio.theme.ThemeWarning, match=r"bg#ffxxyy"):
            assert theme.get_color("bg#ffxxyy") == yuio.color.Color.NONE

    def test_to_color(self, theme):
        assert theme.to_color(None) == yuio.color.Color.NONE
        assert theme.to_color("blue") == yuio.color.Color.FORE_BLUE
        assert (
            theme.to_color(yuio.color.Color.FORE_MAGENTA)
            == yuio.color.Color.FORE_MAGENTA
        )

    def test_color_paths(self):
        class A(yuio.theme.Theme):
            colors = {
                "x": yuio.color.Color.STYLE_BOLD,
                "x/y": yuio.color.Color.FORE_RED,
                "x/z": yuio.color.Color.FORE_GREEN,
                "y/y": yuio.color.Color.FORE_BLUE,
            }

        a = A()

        assert a.get_color("x") == yuio.color.Color.STYLE_BOLD
        assert (
            a.get_color("x/y")
            == yuio.color.Color.STYLE_BOLD | yuio.color.Color.FORE_RED
        )
        assert (
            a.get_color("x/z")
            == yuio.color.Color.STYLE_BOLD | yuio.color.Color.FORE_GREEN
        )
        assert a.get_color("y/y") == yuio.color.Color.FORE_BLUE

    def test_color_redirect(self):
        class A(yuio.theme.Theme):
            colors = {
                "t_r": yuio.color.Color.FORE_RED,
                "t_g": yuio.color.Color.FORE_GREEN,
                "t_b": yuio.color.Color.STYLE_BOLD,
                "t_d": yuio.color.Color.STYLE_DIM,
                "b": yuio.color.Color.BACK_CYAN,
                "x": "t_b",
                "x/y": "t_r",
                "y": "t_d",
                "y/y": "x/y",
                "z": "x/y y/y b",
            }

        a = A()

        assert a.get_color("x") == yuio.color.Color.STYLE_BOLD
        assert (
            a.get_color("x/y")
            == yuio.color.Color.STYLE_BOLD | yuio.color.Color.FORE_RED
        )
        assert a.get_color("y") == yuio.color.Color.STYLE_DIM
        assert (
            a.get_color("y/y")
            == yuio.color.Color.STYLE_DIM
            | yuio.color.Color.STYLE_BOLD
            | yuio.color.Color.FORE_RED
        )
        assert (
            a.get_color("z")
            == yuio.color.Color.STYLE_DIM
            | yuio.color.Color.STYLE_BOLD
            | yuio.color.Color.FORE_RED
            | yuio.color.Color.BACK_CYAN
        )

    def test_color_ctx(self):
        class A(yuio.theme.Theme):
            colors = {
                "x": yuio.color.Color.STYLE_BOLD,
                "x:y": yuio.color.Color.FORE_RED,
                "x:y/z": yuio.color.Color.STYLE_DIM,
                "x:a": yuio.color.Color.FORE_GREEN,
                "q/q": yuio.color.Color.FORE_BLUE,
            }

        a = A()

        assert a.get_color("x") == yuio.color.Color.STYLE_BOLD
        assert (
            a.get_color("x:y")
            == yuio.color.Color.STYLE_BOLD | yuio.color.Color.FORE_RED
        )
        assert (
            a.get_color("x:a")
            == yuio.color.Color.STYLE_BOLD | yuio.color.Color.FORE_GREEN
        )
        assert (
            a.get_color("x/a/q:y")
            == yuio.color.Color.STYLE_BOLD | yuio.color.Color.FORE_RED
        )
        assert (
            a.get_color("x:y/z")
            == yuio.color.Color.STYLE_BOLD
            | yuio.color.Color.FORE_RED
            | yuio.color.Color.STYLE_DIM
        )
        assert a.get_color("q/q") == yuio.color.Color.FORE_BLUE
        assert a.get_color("q/q:y") == yuio.color.Color.FORE_BLUE

    def test_simple_inheritance(self):
        class A(yuio.theme.Theme):
            colors = {
                "t_a": yuio.color.Color.FORE_RED,
                "t_ab": yuio.color.Color.FORE_GREEN,
                "t_abc": yuio.color.Color.FORE_BLUE,
            }

        class B(yuio.theme.Theme):
            colors = {
                "t_b": yuio.color.Color.FORE_CYAN,
                "t_ab": yuio.color.Color.FORE_MAGENTA,
                "t_abc": yuio.color.Color.FORE_YELLOW,
            }

        class C(A, B):
            colors = {
                "t_c": yuio.color.Color.FORE_BLACK,
                "t_abc": yuio.color.Color.FORE_WHITE,
            }

        c = C()

        assert C.colors["t_a"] == yuio.color.Color.FORE_RED
        assert C.colors["t_b"] == yuio.color.Color.FORE_CYAN
        assert C.colors["t_c"] == yuio.color.Color.FORE_BLACK
        assert C.colors["t_ab"] == yuio.color.Color.FORE_GREEN
        assert C.colors["t_abc"] == yuio.color.Color.FORE_WHITE

        assert c.get_color("t_a") == yuio.color.Color.FORE_RED
        assert c.get_color("t_b") == yuio.color.Color.FORE_CYAN
        assert c.get_color("t_c") == yuio.color.Color.FORE_BLACK
        assert c.get_color("t_ab") == yuio.color.Color.FORE_GREEN
        assert c.get_color("t_abc") == yuio.color.Color.FORE_WHITE

    def test_color_overrides(self):
        class A(yuio.theme.Theme):
            colors = {
                "t_a": yuio.color.Color.FORE_RED,
                "t_b": yuio.color.Color.FORE_GREEN,
                "t_b_2": yuio.color.Color.FORE_MAGENTA,
            }

            def __init__(self):
                super().__init__()

                self._set_color_if_not_overridden("t_a", yuio.color.Color.BACK_RED)
                self._set_color_if_not_overridden("t_b", yuio.color.Color.BACK_GREEN)
                self.set_color("t_b_2", yuio.color.Color.BACK_MAGENTA)

        class B(A):
            colors = {
                "t_b": yuio.color.Color.FORE_CYAN,
                "t_b_2": yuio.color.Color.FORE_CYAN,
            }

        class C(B):
            pass

        a = A()
        b = B()
        c = C()

        assert A.colors["t_a"] == yuio.color.Color.FORE_RED
        assert A.colors["t_b"] == yuio.color.Color.FORE_GREEN
        assert A.colors["t_b_2"] == yuio.color.Color.FORE_MAGENTA

        assert a.get_color("t_a") == yuio.color.Color.BACK_RED
        assert a.get_color("t_b") == yuio.color.Color.BACK_GREEN
        assert a.get_color("t_b_2") == yuio.color.Color.BACK_MAGENTA

        assert B.colors["t_a"] == yuio.color.Color.FORE_RED
        assert B.colors["t_b"] == yuio.color.Color.FORE_CYAN
        assert B.colors["t_b_2"] == yuio.color.Color.FORE_CYAN

        assert b.get_color("t_a") == yuio.color.Color.BACK_RED
        assert b.get_color("t_b") == yuio.color.Color.FORE_CYAN
        assert b.get_color("t_b_2") == yuio.color.Color.BACK_MAGENTA

        assert C.colors["t_a"] == yuio.color.Color.FORE_RED
        assert C.colors["t_b"] == yuio.color.Color.FORE_CYAN
        assert C.colors["t_b_2"] == yuio.color.Color.FORE_CYAN

        assert c.get_color("t_a") == yuio.color.Color.BACK_RED
        assert c.get_color("t_b") == yuio.color.Color.FORE_CYAN
        assert c.get_color("t_b_2") == yuio.color.Color.BACK_MAGENTA

    def test_set_color(self):
        class A(yuio.theme.Theme):
            colors = {
                "x": yuio.color.Color.STYLE_BOLD,
            }

        a = A()

        assert a.get_color("x") == yuio.color.Color.STYLE_BOLD
        assert a.get_color("x/y") == yuio.color.Color.STYLE_BOLD
        assert a.get_color("z") == yuio.color.Color.NONE

        a.set_color("x", yuio.color.Color.FORE_RED)
        a.set_color("z", yuio.color.Color.FORE_BLUE)

        assert a.get_color("x") == yuio.color.Color.FORE_RED
        assert a.get_color("x/y") == yuio.color.Color.FORE_RED
        assert a.get_color("z") == yuio.color.Color.FORE_BLUE

    def test_set_color_if_not_overridden_error_outside_of_init(self):
        class A(yuio.theme.Theme):
            colors = {
                "x": yuio.color.Color.STYLE_BOLD,
            }

        a = A()

        with pytest.raises(TypeError):
            a._set_color_if_not_overridden("x", yuio.color.Color.FORE_RED)


class TestDecorations:
    def test_unicode_decorations_immutable(self, theme):
        with pytest.raises(
            TypeError, match=r"Theme\.msg_decorations_unicode is immutable"
        ):
            theme.msg_decorations_unicode = {}
        with pytest.raises(
            TypeError, match=r"Theme\.msg_decorations_unicode is immutable"
        ):
            del theme.msg_decorations_unicode
        with pytest.raises(
            TypeError, match=r"Theme\.msg_decorations_unicode is immutable"
        ):
            theme.msg_decorations_unicode["foo"] = "bar"
        with pytest.raises(
            TypeError, match=r"Theme\.msg_decorations_unicode is immutable"
        ):
            del theme.msg_decorations_unicode["foo"]
        with pytest.raises(
            TypeError, match=r"Theme\.msg_decorations_unicode is immutable"
        ):
            theme.__class__.msg_decorations_unicode = {}
        with pytest.raises(
            TypeError, match=r"Theme\.msg_decorations_unicode is immutable"
        ):
            del theme.__class__.msg_decorations_unicode
        with pytest.raises(
            TypeError, match=r"Theme\.msg_decorations_unicode is immutable"
        ):
            theme.__class__.msg_decorations_unicode["foo"] = "bar"
        with pytest.raises(
            TypeError, match=r"Theme\.msg_decorations_unicode is immutable"
        ):
            del theme.__class__.msg_decorations_unicode["foo"]

    def test_ascii_decorations_immutable(self, theme):
        with pytest.raises(
            TypeError, match=r"Theme\.msg_decorations_ascii is immutable"
        ):
            theme.msg_decorations_ascii = {}
        with pytest.raises(
            TypeError, match=r"Theme\.msg_decorations_ascii is immutable"
        ):
            del theme.msg_decorations_ascii
        with pytest.raises(
            TypeError, match=r"Theme\.msg_decorations_ascii is immutable"
        ):
            theme.msg_decorations_ascii["foo"] = "bar"
        with pytest.raises(
            TypeError, match=r"Theme\.msg_decorations_ascii is immutable"
        ):
            del theme.msg_decorations_ascii["foo"]
        with pytest.raises(
            TypeError, match=r"Theme\.msg_decorations_ascii is immutable"
        ):
            theme.__class__.msg_decorations_ascii = {}
        with pytest.raises(
            TypeError, match=r"Theme\.msg_decorations_ascii is immutable"
        ):
            del theme.__class__.msg_decorations_ascii
        with pytest.raises(
            TypeError, match=r"Theme\.msg_decorations_ascii is immutable"
        ):
            theme.__class__.msg_decorations_ascii["foo"] = "bar"
        with pytest.raises(
            TypeError, match=r"Theme\.msg_decorations_ascii is immutable"
        ):
            del theme.__class__.msg_decorations_ascii["foo"]

    def test_get_msg_decoration(self, theme):
        assert theme.get_msg_decoration("heading/1", is_unicode=True) == "⣿ "
        assert theme.get_msg_decoration("heading/1", is_unicode=False) == "# "
        assert theme.get_msg_decoration("unknown", is_unicode=True) == ""
        assert theme.get_msg_decoration("unknown", is_unicode=False) == ""

    def test_question_widget_paths_have_defaults(self, theme):
        assert (
            theme.get_msg_decoration("menu/question/decoration", is_unicode=True)
            == "> "
        )
        assert (
            theme.get_msg_decoration("menu/question/decoration", is_unicode=False)
            == "> "
        )
        assert (
            theme.get_msg_decoration("menu/question/decoration_error", is_unicode=True)
            == "▲ "
        )
        assert (
            theme.get_msg_decoration("menu/question/decoration_error", is_unicode=False)
            == "! "
        )
        # The test theme copies the default decorations, not the default colors.
        theme = yuio.theme.DefaultTheme()
        assert theme.get_color("menu/text:question") == theme.get_color(
            "msg/text:question"
        )
        assert theme.get_color("menu/decoration:question") == theme.get_color(
            "msg/decoration:question"
        )
        assert theme.get_color("menu/decoration:question/error") == theme.get_color(
            "msg/decoration:error"
        )
        # Details and errors sit under the bold question but render regular.
        assert theme.get_color("menu/text:question").bold
        error = theme.get_color("menu/text:question/error")
        assert error.fore == theme.get_color("msg/text:error").fore
        assert error.bold is False
        for path in ("msg/text/details:question", "menu/text/details:question"):
            details = theme.get_color(path)
            assert details.fore == theme.get_color("secondary_color").fore
            assert details.bold is False

    def test_decoration_overrides(self):
        class A(yuio.theme.Theme):
            msg_decorations_unicode = {
                "t_a": "a_u",
                "t_b": "a_u",
                "t_b_2": "a_u",
            }

            msg_decorations_ascii = {
                "t_a": "a_a",
                "t_b": "a_a",
                "t_b_2": "a_a",
            }

            def __init__(self):
                super().__init__()

                self._set_msg_decoration_unicode_if_not_overridden("t_a", "a2_u")
                self._set_msg_decoration_unicode_if_not_overridden("t_b", "a2_u")
                self.set_msg_decoration_unicode("t_b_2", "a2_u")

                self._set_msg_decoration_ascii_if_not_overridden("t_a", "a2_a")
                self._set_msg_decoration_ascii_if_not_overridden("t_b", "a2_a")
                self.set_msg_decoration_ascii("t_b_2", "a2_a")

        class B(A):
            msg_decorations_unicode = {
                "t_b": "b_u",
                "t_b_2": "b_u",
            }

            msg_decorations_ascii = {
                "t_b": "b_a",
                "t_b_2": "b_a",
            }

        class C(B):
            pass

        a = A()
        b = B()
        c = C()

        assert A.msg_decorations_unicode["t_a"] == "a_u"
        assert A.msg_decorations_ascii["t_a"] == "a_a"
        assert A.msg_decorations_unicode["t_b"] == "a_u"
        assert A.msg_decorations_ascii["t_b"] == "a_a"
        assert A.msg_decorations_unicode["t_b_2"] == "a_u"
        assert A.msg_decorations_ascii["t_b_2"] == "a_a"

        assert a.msg_decorations_unicode["t_a"] == "a2_u"
        assert a.msg_decorations_ascii["t_a"] == "a2_a"
        assert a.msg_decorations_unicode["t_b"] == "a2_u"
        assert a.msg_decorations_ascii["t_b"] == "a2_a"
        assert a.msg_decorations_unicode["t_b_2"] == "a2_u"
        assert a.msg_decorations_ascii["t_b_2"] == "a2_a"

        assert B.msg_decorations_unicode["t_a"] == "a_u"
        assert B.msg_decorations_ascii["t_a"] == "a_a"
        assert B.msg_decorations_unicode["t_b"] == "b_u"
        assert B.msg_decorations_ascii["t_b"] == "b_a"
        assert B.msg_decorations_unicode["t_b_2"] == "b_u"
        assert B.msg_decorations_ascii["t_b_2"] == "b_a"

        assert b.msg_decorations_unicode["t_a"] == "a2_u"
        assert b.msg_decorations_ascii["t_a"] == "a2_a"
        assert b.msg_decorations_unicode["t_b"] == "b_u"
        assert b.msg_decorations_ascii["t_b"] == "b_a"
        assert b.msg_decorations_unicode["t_b_2"] == "a2_u"
        assert b.msg_decorations_ascii["t_b_2"] == "a2_a"

        assert C.msg_decorations_unicode["t_a"] == "a_u"
        assert C.msg_decorations_ascii["t_a"] == "a_a"
        assert C.msg_decorations_unicode["t_b"] == "b_u"
        assert C.msg_decorations_ascii["t_b"] == "b_a"
        assert C.msg_decorations_unicode["t_b_2"] == "b_u"
        assert C.msg_decorations_ascii["t_b_2"] == "b_a"

        assert c.msg_decorations_unicode["t_a"] == "a2_u"
        assert c.msg_decorations_ascii["t_a"] == "a2_a"
        assert c.msg_decorations_unicode["t_b"] == "b_u"
        assert c.msg_decorations_ascii["t_b"] == "b_a"
        assert c.msg_decorations_unicode["t_b_2"] == "a2_u"
        assert c.msg_decorations_ascii["t_b_2"] == "a2_a"


class TestBrokenTheme:
    class RecursiveTheme(yuio.theme.Theme):
        colors = {
            "a": "b",
            "b": "c",
            "c": "a",
        }

    class ThemeEmptyKey(yuio.theme.Theme):
        colors = {
            "": "bold",
        }

    class ThemeEmptyValue(yuio.theme.Theme):
        colors = {
            "bold": "",
        }

    def test_recursion(self):
        theme = self.RecursiveTheme()
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", yuio.theme.RecursiveThemeWarning)
            assert theme.get_color("a") == yuio.color.Color.NONE

    def test_warnings(self):
        theme = self.RecursiveTheme()
        with warnings.catch_warnings():
            warnings.simplefilter("error", yuio.theme.RecursiveThemeWarning)
            with pytest.raises(yuio.theme.RecursiveThemeWarning):
                theme.get_color("a")

    def test_check(self):
        theme = self.RecursiveTheme()
        with pytest.raises(yuio.theme.RecursiveThemeWarning):
            theme.check()

    def test_empty_key(self):
        theme = self.ThemeEmptyKey()
        with pytest.warns(
            yuio.theme.ThemeWarning, match=r"colors map contains an empty key"
        ):
            theme.check()

    def test_empty_value(self):
        theme = self.ThemeEmptyValue()
        with pytest.warns(
            yuio.theme.ThemeWarning, match=r"color value for path 'bold' is empty"
        ):
            theme.check()


palette_dark = make_palette()

palette_light = dataclasses.replace(
    palette_dark,
    background=yuio.color.ColorValue.from_hex("#FFCFCF"),
    foreground=yuio.color.ColorValue.from_hex("#00240A"),
    lightness=yuio.term.Lightness.LIGHT,
)

palette_unknown = make_palette(lightness=yuio.term.Lightness.UNKNOWN)


class TestDefaultTheme:
    def _term(self, **kwargs):
        return yuio.term.Term(io.StringIO(), **kwargs)

    def test_no_color_overrides(self):
        theme = yuio.theme.DefaultTheme().for_term(self._term(), None)
        assert (
            theme.get_color("low_priority_color_a") == yuio.color.Color.FORE_NORMAL_DIM
        )
        assert (
            theme.get_color("low_priority_color_b") == yuio.color.Color.FORE_NORMAL_DIM
        )

    def test_no_color_overrides_unknown_lightness(self):
        theme = yuio.theme.DefaultTheme().for_term(
            self._term(color_support=yuio.term.ColorSupport.ANSI_TRUE), palette_unknown
        )
        assert (
            theme.get_color("low_priority_color_a") == yuio.color.Color.FORE_NORMAL_DIM
        )
        assert (
            theme.get_color("low_priority_color_b") == yuio.color.Color.FORE_NORMAL_DIM
        )
        assert theme.get_color(
            "task/progressbar/done/start"
        ) == yuio.color.Color.fore_from_hex("#0000FF")
        assert theme.get_color(
            "task/progressbar/done/end"
        ) == yuio.color.Color.fore_from_hex("#FF00FF")

    def test_dark_theme(self):
        theme = yuio.theme.DefaultTheme().for_term(
            self._term(color_support=yuio.term.ColorSupport.ANSI_TRUE), palette_dark
        )
        assert theme.get_color(
            "low_priority_color_a"
        ) == yuio.color.Color.fore_from_hex("#655151")
        assert theme.get_color(
            "low_priority_color_b"
        ) == yuio.color.Color.fore_from_hex("#5A4949")
        assert theme.get_color(
            "task/progressbar/done/start"
        ) == yuio.color.Color.fore_from_hex("#0000FF")
        assert theme.get_color(
            "task/progressbar/done/end"
        ) == yuio.color.Color.fore_from_hex("#FF00FF")

    def test_light_theme(self):
        theme = yuio.theme.DefaultTheme().for_term(
            self._term(color_support=yuio.term.ColorSupport.ANSI_TRUE), palette_light
        )
        assert theme.get_color(
            "low_priority_color_a"
        ) == yuio.color.Color.fore_from_hex("#00B231")
        assert theme.get_color(
            "low_priority_color_b"
        ) == yuio.color.Color.fore_from_hex("#00BF35")
        assert theme.get_color(
            "task/progressbar/done/start"
        ) == yuio.color.Color.fore_from_hex("#0000FF")
        assert theme.get_color(
            "task/progressbar/done/end"
        ) == yuio.color.Color.fore_from_hex("#FF00FF")

    def test_no_true_color_means_no_term_colors(self):
        theme = yuio.theme.DefaultTheme().for_term(
            self._term(color_support=yuio.term.ColorSupport.ANSI_256), palette_dark
        )
        assert theme.get_color("term/red") == yuio.color.Color.NONE

    def test_check(self):
        yuio.theme.DefaultTheme().check()

    def test_config_highlighter_colors(self):
        theme = yuio.theme.DefaultTheme()
        assert theme.get_color("hl/key:yaml") == yuio.color.Color.STYLE_BOLD
        assert theme.get_color("hl/anchor:yaml") == theme.get_color("accent_color")
        assert theme.get_color("hl/lit/date:toml") == theme.get_color("hl/lit:toml")


class TestCopyAndForTerm:
    def test_for_term_never_returns_the_theme_it_was_called_on(self):
        base = yuio.theme.Theme()
        assert base.for_term(yuio.term.Term(io.StringIO()), None) is not base
        default = yuio.theme.DefaultTheme()
        assert default.for_term(yuio.term.Term(io.StringIO()), None) is not default

    def test_a_for_term_that_returns_the_theme_it_was_called_on_is_rejected(self):
        class InPlace(yuio.theme.Theme):
            def for_term(self, term, palette, /):
                return self

        with pytest.raises(TypeError, match="InPlace.for_term must return a copy"):
            InPlace().for_term(yuio.term.Term(io.StringIO()), None)

    def test_a_for_term_that_returns_nothing_is_rejected(self):
        class Forgetful(yuio.theme.Theme):
            def for_term(self, term, palette, /):
                super().for_term(term, palette)

        with pytest.raises(TypeError, match="Forgetful.for_term must return a copy"):
            Forgetful().for_term(yuio.term.Term(io.StringIO()), None)  # type: ignore

    def test_a_copy_keeps_its_type(self):
        class MyTheme(yuio.theme.DefaultTheme):
            pass

        assert type(copy.copy(MyTheme())) is MyTheme

    def test_a_mutation_on_the_copy_is_invisible_on_the_source(self):
        source = yuio.theme.DefaultTheme()
        assert source.get_color("code") != yuio.color.Color.FORE_RED
        clone = copy.copy(source)

        clone.set_color("code", yuio.color.Color.FORE_RED)

        assert clone.get_color("code") == yuio.color.Color.FORE_RED
        assert source.get_color("code") != yuio.color.Color.FORE_RED

    def test_a_mutation_on_the_source_is_invisible_on_the_copy(self):
        source = yuio.theme.DefaultTheme()
        clone = copy.copy(source)
        assert clone.get_color("code") != yuio.color.Color.FORE_RED

        source.set_color("code", yuio.color.Color.FORE_RED)

        assert clone.get_color("code") != yuio.color.Color.FORE_RED

    def test_a_copy_shares_its_sources_cache_until_a_mutation(self):
        source = yuio.theme.DefaultTheme()
        source.get_color("code")
        clone = copy.copy(source)
        assert clone._Theme__color_cache is source._Theme__color_cache  # type: ignore

        clone.set_color("code", yuio.color.Color.FORE_RED)

        assert clone._Theme__color_cache is not source._Theme__color_cache  # type: ignore
        assert source.get_color("code") != yuio.color.Color.FORE_RED

    def test_for_term_in_a_subclass_records_the_subclass(self):
        class Base(yuio.theme.DefaultTheme):
            def for_term(self, term, palette, /):
                theme = super().for_term(term, palette)
                theme._set_color_if_not_overridden("code", yuio.color.Color.FORE_RED)
                return theme

        class Child(Base):
            colors = {"code": yuio.color.Color.FORE_BLUE}

        theme = Child().for_term(yuio.term.Term(io.StringIO()), None)

        # `Base.for_term` may not override what `Child` declared.
        assert theme.get_color("code") == yuio.color.Color.FORE_BLUE

    def test_for_term_in_a_child_may_override_its_own_declaration(self):
        class Child(yuio.theme.DefaultTheme):
            colors = {"code": yuio.color.Color.FORE_BLUE}

            def for_term(self, term, palette, /):
                theme = super().for_term(term, palette)
                theme._set_color_if_not_overridden("code", yuio.color.Color.FORE_RED)
                return theme

        theme = Child().for_term(yuio.term.Term(io.StringIO()), None)

        assert theme.get_color("code") == yuio.color.Color.FORE_RED

    def test_set_color_after_for_term_records_the_instances_class(self):
        class Child(yuio.theme.DefaultTheme):
            pass

        theme = Child().for_term(yuio.term.Term(io.StringIO()), None)
        theme.set_color("code", yuio.color.Color.FORE_RED)

        assert theme.colors._ImmutableDict__sources["code"] is Child  # type: ignore


class TestLoad:
    @pytest.fixture(autouse=True)
    def setup_theme_file(self, tmp_path: pathlib.Path):
        self.ok = tmp_path / "ok.json"
        self.ok.write_text(
            textwrap.dedent(
                """
            {
                "progress_bar_width": 25,
                "spinner_update_rate_ms": 100,
                "separate_headings": false,
                "colors": {
                    "red": "#ff5555",
                    "green": "#55ff55",
                    "bold_red": "bold red"
                },
                "msg_decorations_unicode": {
                    "heading/1": "=> "
                }
            }
        """
            )
        )

        self.include = tmp_path / "include.json"
        self.include.write_text(
            textwrap.dedent(
                """
            {
                "include": "ok.json",
                "colors": {
                    "red": "#ff0000"
                }
            }
        """
            )
        )

        self.invalid = tmp_path / "invalid.json"
        self.invalid.write_text(
            textwrap.dedent(
                """
            {
                "progress_bar_width": -1
            }
        """
            )
        )

        self.broken = tmp_path / "broken.json"
        self.broken.write_text(
            textwrap.dedent(
                """
            broken json
        """
            )
        )

    def test_ok(self, monkeypatch):
        monkeypatch.setenv("YUIO_THEME_PATH", str(self.ok))
        theme = yuio.theme.load()

        assert theme.progress_bar_width == 25
        assert theme.spinner_update_rate_ms == 100
        assert theme.get_color("red") == yuio.color.Color.fore_from_rgb(
            0xFF, 0x55, 0x55
        )
        assert theme.get_color("green") == yuio.color.Color.fore_from_rgb(
            0x55, 0xFF, 0x55
        )
        assert theme.get_color("bold_red") == yuio.color.Color.fore_from_rgb(
            0xFF, 0x55, 0x55, bold=True
        )
        assert theme.msg_decorations_unicode["heading/1"] == "=> "

    def test_include(self, monkeypatch):
        monkeypatch.setenv("YUIO_THEME_PATH", str(self.include))
        theme = yuio.theme.load()

        assert theme.progress_bar_width == 25
        assert theme.spinner_update_rate_ms == 100
        assert theme.get_color("red") == yuio.color.Color.fore_from_rgb(
            0xFF, 0x00, 0x00
        )
        assert theme.get_color("green") == yuio.color.Color.fore_from_rgb(
            0x55, 0xFF, 0x55
        )
        assert theme.get_color("bold_red") == yuio.color.Color.fore_from_rgb(
            0xFF, 0x00, 0x00, bold=True
        )
        assert theme.msg_decorations_unicode["heading/1"] == "=> "

    def test_invalid(self, monkeypatch):
        monkeypatch.setenv("YUIO_THEME_PATH", str(self.invalid))
        with pytest.warns(yuio.theme.ThemeWarning):
            theme = yuio.theme.load()
        assert theme.progress_bar_width == 15

    def test_broken(self, monkeypatch):
        monkeypatch.setenv("YUIO_THEME_PATH", str(self.invalid))
        with pytest.warns(yuio.theme.ThemeWarning):
            theme = yuio.theme.load()
        assert theme.progress_bar_width == 15

    def test_a_stale_fallback_width_key_is_ignored(self, monkeypatch, tmp_path):
        stale = tmp_path / "stale.json"
        stale.write_text('{"fallback_width": 100, "progress_bar_width": 3}')
        monkeypatch.setenv("YUIO_THEME_PATH", str(stale))

        theme = yuio.theme.load()

        assert theme.progress_bar_width == 3
        assert not hasattr(theme, "fallback_width")
