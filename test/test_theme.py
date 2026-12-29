import ast
import collections
import contextlib
import copy
import dataclasses
import gc
import io
import json
import pathlib
import pickle
import re
import runpy
import sys
import textwrap
import threading
import warnings
import weakref

import pytest

import yuio.color
import yuio.string
import yuio.term
import yuio.theme
from yuio.color import Color
from yuio.theme import (
    COLOR,
    CharSlot,
    FramesSlot,
    GradientSlot,
    RulerParts,
    RulerSlot,
    TextSlot,
    TextVariants,
    ThemeError,
    ThemeWarning,
)

from .conftest import TestTheme as _TestTheme
from .conftest import _merge_rules, _slot_rules, make_palette, terminal_kinds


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

    def test_resolve_color(self, theme):
        assert theme.resolve_color("code") == yuio.color.Color.FORE_MAGENTA
        assert theme.resolve_color("note") == yuio.color.Color.FORE_CYAN
        assert theme.resolve_color("bold") == yuio.color.Color.STYLE_BOLD
        assert theme.resolve_color("b") == yuio.color.Color.STYLE_BOLD
        assert theme.resolve_color("dim") == yuio.color.Color.STYLE_DIM
        assert theme.resolve_color("d") == yuio.color.Color.STYLE_DIM
        assert theme.resolve_color("normal") == yuio.color.Color.FORE_NORMAL
        assert theme.resolve_color("red") == yuio.color.Color.FORE_RED
        assert theme.resolve_color("green") == yuio.color.Color.FORE_GREEN
        assert theme.resolve_color("yellow") == yuio.color.Color.FORE_YELLOW
        assert theme.resolve_color("blue") == yuio.color.Color.FORE_BLUE
        assert theme.resolve_color("magenta") == yuio.color.Color.FORE_MAGENTA
        assert theme.resolve_color("cyan") == yuio.color.Color.FORE_CYAN
        assert theme.resolve_color("#ff0000") == yuio.color.Color(
            fore=yuio.color.ColorValue.from_rgb(0xFF, 0x00, 0x00)
        )
        assert theme.resolve_color("bg#ff0000") == yuio.color.Color(
            back=yuio.color.ColorValue.from_rgb(0xFF, 0x00, 0x00)
        )
        assert theme.resolve_color("#00ff00 bg#ff0000") == yuio.color.Color(
            fore=yuio.color.ColorValue.from_rgb(0x00, 0xFF, 0x00),
            back=yuio.color.ColorValue.from_rgb(0xFF, 0x00, 0x00),
        )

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

        assert dict(C.colors) == {
            "t_c": yuio.color.Color.FORE_BLACK,
            "t_abc": yuio.color.Color.FORE_WHITE,
        }

        assert c.resolve_color("t_a") == yuio.color.Color.FORE_RED
        assert c.resolve_color("t_b") == yuio.color.Color.FORE_CYAN
        assert c.resolve_color("t_c") == yuio.color.Color.FORE_BLACK
        assert c.resolve_color("t_ab") == yuio.color.Color.FORE_GREEN
        assert c.resolve_color("t_abc") == yuio.color.Color.FORE_WHITE

    def test_a_color_set_in_init_loses_to_a_derived_table(self):
        class A(yuio.theme.Theme):
            colors = {
                "t_a": yuio.color.Color.FORE_RED,
                "t_b_2": yuio.color.Color.FORE_MAGENTA,
            }

            def __init__(self):
                super().__init__()

                self.set_color("t_a", yuio.color.Color.BACK_RED)
                self.set_color("t_b_2", yuio.color.Color.BACK_MAGENTA)

        class B(A):
            colors = {
                "t_b_2": yuio.color.Color.FORE_CYAN,
            }

        class C(B):
            pass

        assert A().resolve_color("t_a") == yuio.color.Color.BACK_RED
        assert A().resolve_color("t_b_2") == yuio.color.Color.BACK_MAGENTA

        assert B().resolve_color("t_a") == yuio.color.Color.BACK_RED
        assert B().resolve_color("t_b_2") == yuio.color.Color.FORE_CYAN

        assert C().resolve_color("t_a") == yuio.color.Color.BACK_RED
        assert C().resolve_color("t_b_2") == yuio.color.Color.FORE_CYAN

    def test_set_color(self):
        class A(yuio.theme.Theme):
            colors = {
                "x": yuio.color.Color.STYLE_BOLD,
            }

        a = A()

        assert a.resolve_color("x") == yuio.color.Color.STYLE_BOLD
        assert a.resolve_color("z") == yuio.color.Color.NONE

        a.set_color("x", yuio.color.Color.FORE_RED)
        a.set_color("z", yuio.color.Color.FORE_BLUE)

        assert a.resolve_color("x") == yuio.color.Color.FORE_RED
        assert a.resolve_color("z") == yuio.color.Color.FORE_BLUE


class TestColorsTable:
    @pytest.mark.parametrize(
        ("key", "value"),
        [
            ("msg/text:info", "red"),
            ("task/log", "dim"),
            ("log:info", "red"),
            ("", "bold"),
            ("Odd", "bold"),
            (5, "bold"),
            ("x", "bold;red"),
            ("x", "#12345"),
            ("x", "a/b"),
            ("x", 5),
        ],
    )
    def test_a_mistake_fails_where_the_class_is_written(self, key, value):
        with pytest.raises(ThemeError, match=re.escape(f"Broken.colors[{key!r}]")):

            class Broken(yuio.theme.Theme):
                colors = {key: value}

    def test_a_table_that_is_not_a_mapping_fails(self):
        with pytest.raises(ThemeError, match=r"Broken\.colors"):

            class Broken(yuio.theme.Theme):
                colors = ["bold"]  # type: ignore

    @pytest.mark.parametrize(
        ("name", "color"), [("a/b", "bold"), ("", "bold"), ("x", "bold;red")]
    )
    def test_set_color_checks_what_it_is_given(self, name, color):
        with pytest.raises(ThemeError, match=re.escape(f"set_color({name!r})")):
            yuio.theme.Theme().set_color(name, color)

    @pytest.mark.parametrize("text", ["#ffxxyy", "bg#ffxxyy", "msg/text:info"])
    def test_resolve_color_reads_names_and_codes_only(self, text):
        with pytest.raises(ThemeError):
            yuio.theme.Theme().resolve_color(text)

    def test_colors_read_on_a_class_are_its_own_table(self):
        class A(yuio.theme.Theme):
            colors = {"a": Color.FORE_RED, "ab": Color.FORE_GREEN}

        class B(A):
            colors = {"ab": Color.FORE_MAGENTA}

        class Bare(B):
            pass

        theme = B()
        theme.set_color("c", Color.FORE_BLUE)
        assert dict(B.colors) == dict(theme.colors) == {"ab": Color.FORE_MAGENTA}
        assert dict(Bare.colors) == {}
        assert theme.resolve_color("a") == Color.FORE_RED
        assert theme.resolve_color("ab") == Color.FORE_MAGENTA
        assert theme.resolve_color("c") == Color.FORE_BLUE

    @pytest.mark.parametrize("kind", list(terminal_kinds()))
    def test_a_derived_table_beats_what_for_term_sets(self, kind):
        class Mine(yuio.theme.DefaultTheme):
            colors = {
                "low_priority_color_a": Color.FORE_RED,
                "term_red": Color.FORE_GREEN,
            }

        support, palette = terminal_kinds()[kind]
        ctx = yuio.string.ReprContext.make_dummy(
            theme=Mine(), color_support=support, palette=palette
        )
        assert ctx.theme.resolve_color("low_priority_color_a") == Color.FORE_RED
        assert ctx.theme.resolve_color("term_red") == Color.FORE_GREEN


class Looped(yuio.theme.Theme):
    colors = {"a": "b", "b": "c", "c": "a"}


class TestCheck:
    @pytest.mark.parametrize("action", ["ignore", "error", "always"])
    def test_a_loop_raises_naming_its_colors_in_order(self, action):
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter(action)
            with pytest.raises(ThemeError, match=r"a -> b -> c -> a"):
                Looped().check()
        assert caught == []

    def test_a_loop_after_sound_colors_raises(self):
        class Later(yuio.theme.DefaultTheme):
            colors = {"loop_a": "loop_b", "loop_b": "loop_a"}

        with pytest.raises(ThemeError, match=r"loop_a -> loop_b -> loop_a"):
            Later().check()

    def test_a_theme_that_warned_still_raises(self):
        theme = Looped()
        with pytest.warns(yuio.theme.RecursiveThemeWarning):
            theme.resolve_color("a")
        with pytest.raises(ThemeError):
            theme.check()

    def test_an_adapted_copy_is_checked(self):
        class Adapting(yuio.theme.Theme):
            def for_term(self, term, palette, /):
                theme = super().for_term(term, palette)
                theme.set_color("x", "y")
                theme.set_color("y", "x")
                return theme

        assert Adapting().check() is None
        with pytest.raises(ThemeError, match=r"x -> y -> x"):
            Adapting().for_term(yuio.term.Term(io.StringIO()), None).check()

    def test_a_sound_theme_returns_nothing_and_warns_nothing(self):
        class Empty(yuio.theme.Theme):
            colors = {"bold": ""}

        with warnings.catch_warnings():
            warnings.simplefilter("error")
            assert yuio.theme.DefaultTheme().check() is None
            assert Empty().check() is None
            assert Empty().resolve_color("bold") == Color.NONE

    def test_check_leaves_the_compiled_theme_alone(self):
        theme = Looped()
        with pytest.warns(yuio.theme.RecursiveThemeWarning):
            compiled = theme._yuio_internal__get_compiled()
        with pytest.raises(ThemeError):
            theme.check()
        assert theme._yuio_internal__get_compiled() is compiled


palette_dark = make_palette()

palette_light = terminal_kinds()["true-light"][1]

palette_unknown = make_palette(lightness=yuio.term.Lightness.UNKNOWN)


class TestDefaultTheme:
    def _term(self, **kwargs):
        return yuio.term.Term(io.StringIO(), **kwargs)

    def test_no_color_overrides(self):
        theme = yuio.theme.DefaultTheme().for_term(self._term(), None)
        assert (
            theme.resolve_color("low_priority_color_a")
            == yuio.color.Color.FORE_NORMAL_DIM
        )
        assert (
            theme.resolve_color("low_priority_color_b")
            == yuio.color.Color.FORE_NORMAL_DIM
        )

    def test_no_color_overrides_unknown_lightness(self):
        theme = yuio.theme.DefaultTheme().for_term(
            self._term(color_support=yuio.term.ColorSupport.ANSI_TRUE), palette_unknown
        )
        assert (
            theme.resolve_color("low_priority_color_a")
            == yuio.color.Color.FORE_NORMAL_DIM
        )
        assert (
            theme.resolve_color("low_priority_color_b")
            == yuio.color.Color.FORE_NORMAL_DIM
        )
        assert theme.resolve_color(
            "term_bright_blue"
        ) == yuio.color.Color.fore_from_hex("#0000FF")
        assert theme.resolve_color(
            "term_bright_magenta"
        ) == yuio.color.Color.fore_from_hex("#FF00FF")

    def test_dark_theme(self):
        theme = yuio.theme.DefaultTheme().for_term(
            self._term(color_support=yuio.term.ColorSupport.ANSI_TRUE), palette_dark
        )
        assert theme.resolve_color(
            "low_priority_color_a"
        ) == yuio.color.Color.fore_from_hex("#655151")
        assert theme.resolve_color(
            "low_priority_color_b"
        ) == yuio.color.Color.fore_from_hex("#5A4949")
        assert theme.resolve_color(
            "term_bright_blue"
        ) == yuio.color.Color.fore_from_hex("#0000FF")
        assert theme.resolve_color(
            "term_bright_magenta"
        ) == yuio.color.Color.fore_from_hex("#FF00FF")

    def test_light_theme(self):
        theme = yuio.theme.DefaultTheme().for_term(
            self._term(color_support=yuio.term.ColorSupport.ANSI_TRUE), palette_light
        )
        assert theme.resolve_color(
            "low_priority_color_a"
        ) == yuio.color.Color.fore_from_hex("#00B231")
        assert theme.resolve_color(
            "low_priority_color_b"
        ) == yuio.color.Color.fore_from_hex("#00BF35")
        assert theme.resolve_color(
            "term_bright_blue"
        ) == yuio.color.Color.fore_from_hex("#0000FF")
        assert theme.resolve_color(
            "term_bright_magenta"
        ) == yuio.color.Color.fore_from_hex("#FF00FF")

    def test_no_true_color_means_no_term_colors(self):
        theme = yuio.theme.DefaultTheme().for_term(
            self._term(color_support=yuio.term.ColorSupport.ANSI_256), palette_dark
        )
        assert theme.resolve_color("term_red") == yuio.color.Color.NONE

    def test_check(self):
        yuio.theme.DefaultTheme().check()

    def test_config_highlighter_colors(self):
        theme = yuio.theme.DefaultTheme()
        ctx = yuio.string.ReprContext.make_dummy(theme=theme)
        with ctx.scope("hl", syntax="yaml"):
            assert ctx.get_color("key") == Color.FORE_NORMAL | Color.STYLE_BOLD
            assert ctx.get_color("anchor") == theme.resolve_color("accent_color")
        with ctx.scope("hl", syntax="toml"):
            assert ctx.get_color("lit date") == ctx.get_color("lit")


_PART = re.compile(r"([a-z][a-z0-9_-]*|\*)((?:\[[^\]]*\])*)")
_ATTR = re.compile(r"\[([a-z][a-z0-9_]*)")


def _between(start, end):
    doc = yuio.theme.__doc__
    return doc[doc.index(f".. _{start}:") : doc.index(f".. _{end}:")]


def _parts(text):
    return [(m[1], set(_ATTR.findall(m[2]))) for m in _PART.finditer(text)]


def _tree_blocks():
    return re.findall(
        r"\.\. code-block:: text\n\n((?:(?:    .*)?\n)+)",
        _between("builtin-scopes", "color-names"),
    )


def _tree_parts():
    return [
        part for block in _tree_blocks() for part in _parts(block) if part[0] != "*"
    ]


def _slot_rows():
    rows = re.split(r"\n    \*   - ", _between("builtin-slots", "builtin-scopes"))[2:]
    cells = [re.split(r"\n        - ", row) for row in rows]
    return {re.search(r":data:`yuio\.theme\.(\w+)`", c[0])[1]: c for c in cells}


def _literal(node):
    return (
        node.value
        if isinstance(node, ast.Constant) and isinstance(node.value, str)
        else None
    )


def _opened_in_source():
    # Literal scope and attribute names in yuio/. Token names in highlighter
    # rules are written with `/` between steps.
    names, attrs = set(), set()
    for path in pathlib.Path(yuio.__file__).parent.rglob("*.py"):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if not isinstance(node, ast.Call):
                continue
            func = (
                node.func.attr
                if isinstance(node.func, ast.Attribute)
                else getattr(node.func, "id", "")
            )
            args = [_literal(arg) for arg in node.args]
            if func in ("scope", "InScope", "_yuio_internal__raw_in_scope"):
                # The first argument of a wrapper is what it wraps.
                for arg in node.args[func != "scope" :]:
                    if isinstance(arg, ast.Tuple):
                        arg, table = arg.elts
                        if isinstance(table, ast.Dict):
                            attrs.update(_literal(key) for key in table.keys)
                    names.add(_literal(arg))
                if func != "_yuio_internal__raw_in_scope":
                    attrs.update(k.arg for k in node.keywords)
            elif func in ("get_color", "path") and args and args[0]:
                names.update(args[0].split())
            for k in node.keywords:
                if k.arg in (
                    "color",
                    "base_color",
                    "default_color",
                ) and _literal(k.value):
                    names.update(_literal(k.value).replace("/", " ").split())
    return names - {None}, attrs - {None}


class TestReference:
    def test_every_slot_is_listed_with_its_kind(self):
        rows = _slot_rows()
        assert set(rows) == {
            name
            for name in yuio.theme.__all__
            if isinstance(getattr(yuio.theme, name), yuio.theme.Slot)
        }
        for name, cells in rows.items():
            assert f":class:`{type(getattr(yuio.theme, name)).__name__}`" in cells[1], (
                name
            )

    def test_every_scope_yuio_opens_is_in_the_reference(self):
        tree = _tree_parts()
        names, attrs = _opened_in_source()
        colors = set(yuio.theme.DefaultTheme()._yuio_internal__get_compiled().colors)
        assert names - {n for n, _ in tree} - colors == set()
        assert attrs - {a for _, a_set in tree for a in a_set} == set()


_OFF_FLAG = re.compile(r" (?:bold|dim|italic|underline|inverse|blink)=False")


def _drawn(color: Color) -> str:
    # `Color.as_code` resets every flag first, so a flag that is off draws
    # like an unset one.
    return _OFF_FLAG.sub("", repr(color))


_ADMONITION_KINDS = sorted(
    {
        match[1]
        for selector in yuio.theme.DefaultTheme.rules
        if (match := re.match(r"admonition\[kind=([\w-]+)\]", selector))
    }
)


class TestDefaultLook:
    @pytest.mark.parametrize("leaf", ["default", "answer"])
    def test_a_questions_default_and_answer_follow_code(self, leaf):
        class Recolored(yuio.theme.DefaultTheme):
            colors = {"code": Color.FORE_MAGENTA}

        ctx = yuio.string.ReprContext.make_dummy(theme=Recolored())
        with ctx.scope("question").scope(leaf):
            color = ctx.get(yuio.theme.COLOR)
        assert color.fore == Color.FORE_MAGENTA.fore

    @pytest.mark.parametrize("kind", list(terminal_kinds()))
    def test_a_ruler_of_every_weight_is_muted(self, kind):
        class Extended(yuio.theme.DefaultTheme):
            rules = {"hr[weight=extra]": yuio.theme.RULER(RulerParts(middle="~"))}

        support, palette = terminal_kinds()[kind]
        ctx = yuio.string.ReprContext.make_dummy(
            theme=Extended(), color_support=support, palette=palette
        )
        muted = _drawn(ctx.theme.resolve_color("secondary_color"))
        for weight in (0, 1, 2, 3, "extra"):
            ruler = list(ctx.str(yuio.string.Hr(weight=weight, width=4)))[1]
            assert _drawn(ruler) == muted, weight

    @pytest.mark.parametrize("part", ["title", "body"])
    @pytest.mark.parametrize("kind", _ADMONITION_KINDS)
    def test_a_note_inside_any_admonition_looks_like_one_outside(self, kind, part):
        ctx = yuio.string.ReprContext.make_dummy(
            theme=yuio.theme.DefaultTheme(),
            color_support=yuio.term.ColorSupport.ANSI_TRUE,
        )

        def color(*chain):
            with contextlib.ExitStack() as stack:
                for name, attrs in chain:
                    stack.enter_context(ctx.scope(name, **attrs))
                return ctx.get(yuio.theme.COLOR)

        note = (("admonition", {"kind": "note"}), (part, {}))
        outer = (("admonition", {"kind": kind}), ("body", {}))
        assert color(("doc", {}), *outer, *note) == color(("doc", {}), *note)

    @pytest.mark.parametrize("is_unicode", [True, False], ids=["unicode", "ascii"])
    def test_a_ruler_of_weight_0_is_blank(self, is_unicode):
        ctx = yuio.string.ReprContext.make_dummy(
            theme=yuio.theme.DefaultTheme(), is_unicode=is_unicode
        )
        assert str(ctx.str(yuio.string.Hr(weight=0, width=4))) == "    "
        assert str(ctx.str(yuio.string.Hr("ab", weight=0, width=6))) == "  ab  "

    def test_a_flag_that_is_off_draws_like_an_unset_one(self):
        off = Color(fore=Color.FORE_RED.fore, bold=False, underline=False)
        support = yuio.term.ColorSupport.ANSI_256
        assert off.as_code(support) == Color.FORE_RED.as_code(support)
        assert _drawn(off) == _drawn(Color.FORE_RED) == "<Color fore=<RED>>"
        assert _drawn(Color.STYLE_NORMAL) == "<Color>"
        assert _drawn(Color.STYLE_BOLD) == "<Color bold=True>"

    def test_the_test_theme_takes_the_default_themes_slot_rules(self):
        marker, spinner = yuio.theme.MARKER("> "), yuio.theme.SPINNER("⣤")
        assert _slot_rules(
            {"a": "red", "b": [marker, "bold"], "c": spinner, "d": Color.FORE_RED}
        ) == {"b": [marker], "c": [spinner]}
        for selector, slots in _slot_rules(yuio.theme.DefaultTheme.rules).items():
            if selector == "task[status=running]":
                continue  # TestTheme has its own spinner.
            assert list(_TestTheme.rules[selector])[: len(slots)] == slots

    def test_merged_tables_keep_every_declaration_of_a_selector(self):
        marker, spinner = yuio.theme.MARKER("> "), yuio.theme.SPINNER("⣤")
        merged = _merge_rules(
            {"q": marker, "a": [spinner]}, {"b": "red", "q": "blue", "a": ("bold",)}
        )
        assert merged == {"q": [marker, "blue"], "a": [spinner, "bold"], "b": ["red"]}
        assert list(merged) == ["q", "a", "b"]
        theme = themed({"q": merged["q"]})()
        assert chain(theme, "q").get(yuio.theme.MARKER) == "> "
        assert chain(theme, "q").get(COLOR) == BLUE

    def test_a_later_table_replaces_the_slots_it_sets(self):
        old, new = yuio.theme.MARKER("> "), yuio.theme.MARKER("* ")
        spinner = yuio.theme.SPINNER("⣤")
        merged = _merge_rules({"q": [old, "red", spinner]}, {"q": ["bold", new]})
        assert merged == {"q": ["red", spinner, "bold", new]}

    def test_the_test_themes_rules_set_no_slot_twice(self):
        with warnings.catch_warnings():
            warnings.simplefilter("error", yuio.theme.ThemeWarning)
            themed(_TestTheme.rules)


class TestWidgetRules:
    def test_a_description_node_is_muted_and_a_string_hint_keeps_its_tags(self):
        ctx = yuio.string.ReprContext.make_dummy(
            theme=yuio.theme.DefaultTheme(),
            color_support=yuio.term.ColorSupport.ANSI_256,
        )
        with ctx.scope("widget", "help-bar", "hint"):
            hint = ctx.get(COLOR)
            code = ctx.get_color("code")
            assert (code.fore, code.bold) == (hint.fore, True)
            with ctx.scope("hl", syntax="sh-usage"):
                assert _drawn(ctx.get(COLOR)) == _drawn(hint)
                assert _drawn(ctx.get_color("metavar")) == _drawn(hint)

    @pytest.mark.parametrize(
        ("chain", "block"),
        [
            (
                [
                    ("widget", {}),
                    ("help-menu", {}),
                    ("action", {}),
                    ("doc", {}),
                    ("list", {}),
                    ("item", {}),
                ],
                "widget",
            ),
            (
                [
                    ("widget", {}),
                    ("help-menu", {}),
                    ("action", {}),
                    ("doc", {}),
                    ("list", {}),
                    ("item", {}),
                ],
                "help-menu",
            ),
            (
                [
                    ("widget", {}),
                    ("help-bar", {}),
                    ("hint", {}),
                    ("doc", {}),
                    ("list", {}),
                    ("item", {}),
                ],
                "help-bar",
            ),
            (
                [
                    ("widget", {}),
                    ("question", {}),
                    ("doc", {}),
                    ("list", {}),
                    ("item", {}),
                ],
                "widget",
            ),
            (
                [
                    ("widget", {}),
                    ("question", {}),
                    ("doc", {}),
                    ("list", {}),
                    ("item", {}),
                ],
                "question",
            ),
            (
                [
                    ("widget", {}),
                    ("question", {}),
                    ("msg", {"tag": "error"}),
                    ("doc", {}),
                    ("list", {}),
                    ("item", {}),
                ],
                "question",
            ),
            (
                [
                    ("task", {"status": "done"}),
                    ("pane", {}),
                    ("msg", {"tag": "info"}),
                ],
                "task",
            ),
            (
                [
                    ("task", {"status": "running"}),
                    ("pane", {}),
                    ("doc", {}),
                    ("list", {}),
                    ("item", {}),
                ],
                "task",
            ),
        ],
    )
    def test_block_rules_do_not_reach_nested_content(self, chain, block):
        ctx = yuio.string.ReprContext.make_dummy(theme=yuio.theme.DefaultTheme())
        with contextlib.ExitStack() as stack:
            for name, attrs in [*chain, ("marker", {})]:
                stack.enter_context(ctx.scope(name, **attrs))
            names = [
                {compound.name for compound in rule.selector}
                for rule in ctx._scope.rules
            ]
            assert not [n for n in names if block in n]

    @staticmethod
    def _option_color(*chain) -> Color:
        ctx = yuio.string.ReprContext.make_dummy(
            theme=yuio.theme.DefaultTheme(),
            color_support=yuio.term.ColorSupport.ANSI_TRUE,
        )
        with contextlib.ExitStack() as stack:
            for name, attrs in [("widget", {}), ("grid", {}), *chain]:
                stack.enter_context(ctx.scope(name, **attrs))
            return ctx.get(COLOR)

    @pytest.mark.parametrize("part", ["prefix", "suffix"])
    @pytest.mark.parametrize(
        "kind",
        ["dir", "exec", "symlink", "socket", "pipe", "block_device", "char_device"],
    )
    def test_a_kind_gives_an_options_prefix_and_suffix_its_bold_only(self, kind, part):
        option = self._option_color(("option", {"kind": kind}))
        drawn = self._option_color(("option", {"kind": kind}), (part, {}))
        plain = self._option_color(("option", {}), (part, {}))
        assert (drawn.fore, bool(drawn.bold)) == (plain.fore, bool(option.bold))

    def test_a_ticked_options_brackets_take_the_ticks_bold(self):
        plain = self._option_color(("option", {}), ("aside", {}), ("punct", {}))
        ticked = self._option_color(
            ("option", {"selected": "yes"}), ("aside", {}), ("punct", {})
        )
        assert (ticked.fore, ticked.bold, plain.bold) == (plain.fore, True, False)


EXAMPLES = pathlib.Path(__file__).parent.parent / "examples"


def _example_ctx(path, cls, **kwargs):
    theme = runpy.run_path(str(EXAMPLES / path))[cls]()
    return yuio.string.ReprContext.make_dummy(theme=theme, **kwargs)


class TestExampleThemes:
    @pytest.mark.parametrize(
        ("path", "cls"),
        [("theme.py", "BlockProgressTheme"), ("docs/themes_progress_bars.py", "Theme")],
    )
    def test_bar_and_spinner(self, path, cls):
        ctx = _example_ctx(path, cls)
        with ctx.scope("task", status="running"):
            assert ctx.get(yuio.theme.SPINNER) == tuple("|||/-\\")
            with ctx.scope("bar"):
                parts = [
                    ctx.get(slot)
                    for slot in (
                        yuio.theme.BAR_START,
                        yuio.theme.BAR_END,
                        yuio.theme.BAR_DONE,
                        yuio.theme.BAR_PENDING,
                    )
                ]
                assert parts == ["|", "|", "█", " "]
                assert ctx.get(yuio.theme.BAR_TRANSITION) == tuple("█▉▊▋▌▍▎▏ ")
        # Without Unicode the bar keeps DefaultTheme's look.
        plain = _example_ctx(path, cls, is_unicode=False)
        with plain.scope("task", status="running").scope("bar"):
            parts = [
                plain.get(slot)
                for slot in (
                    yuio.theme.BAR_START,
                    yuio.theme.BAR_END,
                    yuio.theme.BAR_DONE,
                )
            ]
            assert parts == ["[", "]", "-"]

    def test_first_heading_takes_heading_color(self):
        ctx = _example_ctx("theme.py", "BlockProgressTheme")
        with ctx.scope("heading", level=1):
            assert ctx.get(COLOR).fore == ctx.theme.resolve_color("heading_color").fore

    @pytest.mark.parametrize(
        ("path", "cls"),
        [("theme.py", "BlockProgressTheme"), ("docs/themes_accent_colors.py", "Theme")],
    )
    def test_gradient_from_terminal_colors(self, path, cls):
        support, palette = terminal_kinds()["true-dark"]
        ctx = _example_ctx(path, cls, color_support=support, palette=palette)
        with ctx.scope("task", "bar", "done"):
            assert ctx.get(yuio.theme.GRADIENT) == (
                Color(fore=palette.bright_yellow),
                Color(fore=palette.bright_red),
            )

    def test_message_markers(self):
        ctx = _example_ctx(
            "docs/themes_message_decorations.py", "Theme", is_unicode=False
        )
        with ctx.scope("heading", level=1):
            assert ctx.get(yuio.theme.MARKER) == "=> "
        with ctx.scope("msg", tag="info"):
            assert ctx.get(yuio.theme.MARKER) == "-> "

    def test_dynamic_background(self):
        support, palette = terminal_kinds()["true-dark"]
        ctx = _example_ctx(
            "docs/themes_dynamic_colors.py",
            "Theme",
            color_support=support,
            palette=palette,
        )
        assert ctx.theme.resolve_color("dark_magenta_bg").back is not None

    @pytest.mark.skipif(
        sys.version_info < (3, 11), reason="the example imports typing.Never"
    )
    def test_custom_task_spinner(self):
        for is_unicode, frames in [(True, "⠋⠙⠹⠸⠼⠴⠦⠧⠇⠏"), (False, "|-+x*")]:
            ctx = _example_ctx(
                "cookbook/custom_task.py", "CustomTheme", is_unicode=is_unicode
            )
            with ctx.scope("task", status="running"):
                assert ctx.get(yuio.theme.SPINNER) == tuple(frames)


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

    def test_a_mutation_on_either_side_of_a_copy_is_invisible_on_the_other(self):
        source = yuio.theme.DefaultTheme()
        code, note = source.resolve_color("code"), source.resolve_color("note")
        assert yuio.color.Color.FORE_RED not in (code, note)
        clone = copy.copy(source)

        clone.set_color("code", yuio.color.Color.FORE_RED)
        source.set_color("note", yuio.color.Color.FORE_RED)

        assert clone.resolve_color("code") == yuio.color.Color.FORE_RED
        assert clone.resolve_color("note") == note
        assert source.resolve_color("code") == code
        assert source.resolve_color("note") == yuio.color.Color.FORE_RED

    class WithState(yuio.theme.DefaultTheme):
        def __init__(self):
            super().__init__()
            self.extra = ["kept"]

    @staticmethod
    def assert_duplicate(clone: yuio.theme.Theme, source: yuio.theme.Theme):
        assert type(clone) is type(source)
        assert (
            clone._yuio_internal__get_compiled()
            is source._yuio_internal__get_compiled()
        )
        for name in source._yuio_internal__get_compiled().colors:
            assert clone.resolve_color(name) == source.resolve_color(name)
        note = source.resolve_color("note")
        clone.set_color("note", "#123456")
        assert clone.resolve_color("note") == Color.fore_from_hex("#123456")
        assert source.resolve_color("note") == note

    def test_a_used_theme_can_be_deep_copied(self):
        theme = self.WithState()
        ctx = yuio.string.ReprContext(term=yuio.term.Term(io.StringIO()), theme=theme)
        ctx.get_color("note")
        with ctx.scope("msg", tag="info"):
            ctx.get(COLOR)

        clone = copy.deepcopy(theme)

        self.assert_duplicate(clone, theme)
        assert clone.extra == ["kept"]

    def test_the_theme_of_a_dummy_context_can_be_deep_copied(self):
        ctx = yuio.string.ReprContext.make_dummy()
        ctx.get_color("note")

        clone = copy.deepcopy(ctx.theme)

        self.assert_duplicate(clone, ctx.theme)

    def test_a_deep_copy_keeps_slot_rules_added_with_add_rule(self):
        theme = yuio.theme.Theme()
        theme.add_rule("q", [yuio.theme.MARKER("> "), yuio.theme.SPINNER("⣤⠶")])
        ctx = yuio.string.ReprContext.make_dummy(theme=copy.deepcopy(theme))
        with ctx.scope("q"):
            assert ctx.get(yuio.theme.MARKER) == "> "
            assert ctx.get(yuio.theme.SPINNER) == ("⣤", "⠶")

    def test_a_theme_that_holds_slots_cannot_be_pickled(self):
        theme = yuio.theme.Theme()
        theme.add_rule("q", yuio.theme.MARKER("> "))
        with pytest.raises(TypeError, match="slots can't be pickled"):
            pickle.dumps(theme)

    def test_for_term_in_a_subclass_records_the_subclass(self):
        class Base(yuio.theme.DefaultTheme):
            def for_term(self, term, palette, /):
                theme = super().for_term(term, palette)
                theme.set_color("code", yuio.color.Color.FORE_RED)
                return theme

        class Child(Base):
            colors = {"code": yuio.color.Color.FORE_BLUE}

        theme = Child().for_term(yuio.term.Term(io.StringIO()), None)

        # `Base.for_term` may not override what `Child` declared.
        assert theme.resolve_color("code") == yuio.color.Color.FORE_BLUE

    def test_for_term_in_a_child_may_override_its_own_declaration(self):
        class Child(yuio.theme.DefaultTheme):
            colors = {"code": yuio.color.Color.FORE_BLUE}

            def for_term(self, term, palette, /):
                theme = super().for_term(term, palette)
                theme.set_color("code", yuio.color.Color.FORE_RED)
                return theme

        theme = Child().for_term(yuio.term.Term(io.StringIO()), None)

        assert theme.resolve_color("code") == yuio.color.Color.FORE_RED

    @pytest.mark.parametrize("duplicate", [copy.copy, copy.deepcopy])
    def test_a_copy_made_in_for_term_records_the_class_running_it(self, duplicate):
        class Base(yuio.theme.Theme):
            def for_term(self, term, palette, /):
                theme = duplicate(self)
                theme.set_color("x", Color.FORE_RED)
                return theme

        class Child(Base):
            colors = {"x": Color.FORE_BLUE}

        theme = Child().for_term(yuio.term.Term(io.StringIO()), None)

        assert theme.resolve_color("x") == Color.FORE_BLUE

    def test_threads_adapting_one_theme_at_once_keep_colors_in_place(self):
        # This thread enters `for_term`, the other thread enters it too,
        # this thread leaves, then the other thread leaves.
        go, entered, release = threading.Event(), threading.Event(), threading.Event()

        class Paused(yuio.theme.Theme):
            def for_term(self, term, palette, /):
                if threading.current_thread() is not other:
                    go.set()
                    assert entered.wait(10)
                else:
                    entered.set()
                    assert release.wait(10)
                theme = super().for_term(term, palette)
                theme.set_color("x", Color.FORE_RED)
                return theme

        class Derived(Paused):
            colors = {"x": Color.FORE_GREEN}

        shared = Derived()
        term = yuio.term.Term(io.StringIO())
        adapted: list[yuio.theme.Theme] = []

        def adapt_later():
            assert go.wait(10)
            adapted.append(shared.for_term(term, None))

        other = threading.Thread(target=adapt_later)
        other.start()
        try:
            adapted.append(shared.for_term(term, None))
        finally:
            release.set()
            other.join()

        assert len(adapted) == 2
        for theme in adapted:
            assert theme.resolve_color("x") == Color.FORE_GREEN
        for theme in [shared, *adapted]:
            theme.set_color("x", Color.FORE_BLUE)
            assert theme.resolve_color("x") == Color.FORE_BLUE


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
        assert theme.resolve_color("red") == yuio.color.Color.fore_from_rgb(
            0xFF, 0x55, 0x55
        )
        assert theme.resolve_color("green") == yuio.color.Color.fore_from_rgb(
            0x55, 0xFF, 0x55
        )
        assert theme.resolve_color("bold_red") == yuio.color.Color.fore_from_rgb(
            0xFF, 0x55, 0x55, bold=True
        )

    def test_include(self, monkeypatch):
        monkeypatch.setenv("YUIO_THEME_PATH", str(self.include))
        theme = yuio.theme.load()

        assert theme.progress_bar_width == 25
        assert theme.spinner_update_rate_ms == 100
        assert theme.resolve_color("red") == yuio.color.Color.fore_from_rgb(
            0xFF, 0x00, 0x00
        )
        assert theme.resolve_color("green") == yuio.color.Color.fore_from_rgb(
            0x55, 0xFF, 0x55
        )
        assert theme.resolve_color("bold_red") == yuio.color.Color.fore_from_rgb(
            0xFF, 0x00, 0x00, bold=True
        )

    def test_invalid(self, monkeypatch):
        monkeypatch.setenv("YUIO_THEME_PATH", str(self.invalid))
        with pytest.warns(yuio.theme.ThemeWarning):
            theme = yuio.theme.load()
        assert theme.progress_bar_width == 15

    def test_broken(self, monkeypatch):
        monkeypatch.setenv("YUIO_THEME_PATH", str(self.broken))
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

    def test_a_bad_color_entry_is_skipped_with_a_warning(self, monkeypatch, tmp_path):
        path = tmp_path / "bad.json"
        path.write_text(
            json.dumps(
                {
                    "colors": {
                        "red": "#ff0000",
                        "msg/text:info": "red",
                        "code": "bold;red",
                        "Odd": "bold",
                        "five": 5,
                        "many": ["bold"],
                        "fine": "bold red",
                    }
                }
            )
        )
        monkeypatch.setenv("YUIO_THEME_PATH", str(path))
        with pytest.warns(yuio.theme.ThemeWarning) as caught:
            theme = yuio.theme.load()
        messages = [str(w.message) for w in caught]
        assert len(messages) == 5
        for key in ("msg/text:info", "code", "Odd", "five", "many"):
            assert any(f"colors[{key!r}]" in m for m in messages), key
        assert theme.resolve_color("fine") == Color.fore_from_hex("#ff0000", bold=True)
        assert theme.resolve_color("code") == yuio.theme.DefaultTheme().resolve_color(
            "code"
        )

    def test_decoration_keys_are_ignored_without_complaint(self, monkeypatch):
        monkeypatch.setenv("YUIO_THEME_PATH", str(self.ok))
        with warnings.catch_warnings():
            warnings.simplefilter("error")
            theme = yuio.theme.load()
        assert not hasattr(theme, "msg_decorations_unicode")

    def test_files_that_include_each_other_load_once(self, monkeypatch, tmp_path):
        first, second = tmp_path / "first.json", tmp_path / "second.json"
        first.write_text(
            json.dumps({"include": "second.json", "colors": {"x": "#ff0000"}})
        )
        second.write_text(
            json.dumps(
                {
                    "include": f"../{tmp_path.name}/first.json",
                    "colors": {"x": "#00ff00", "y": "#0000ff"},
                }
            )
        )
        monkeypatch.setenv("YUIO_THEME_PATH", str(first))

        with warnings.catch_warnings():
            warnings.simplefilter("error")
            theme = yuio.theme.load()

        assert theme.resolve_color("x") == Color.fore_from_hex("#ff0000")
        assert theme.resolve_color("y") == Color.fore_from_hex("#0000ff")

    @pytest.mark.skipif(sys.platform == "win32", reason="needs symlinks")
    def test_a_link_reads_includes_next_to_itself(self, monkeypatch, tmp_path):
        real = tmp_path / "real"
        real.mkdir()
        (real / "theme.json").write_text(json.dumps({"include": "local.json"}))
        for name, color in [("one", "#ff0000"), ("two", "#00ff00")]:
            (tmp_path / name).mkdir()
            (tmp_path / name / "theme.json").symlink_to(real / "theme.json")
            (tmp_path / name / "local.json").write_text(
                json.dumps({"colors": {name: color}})
            )
        root = tmp_path / "root.json"
        root.write_text(json.dumps({"include": ["one/theme.json", "two/theme.json"]}))
        monkeypatch.setenv("YUIO_THEME_PATH", str(root))

        theme = yuio.theme.load()

        assert theme.resolve_color("one") == Color.fore_from_hex("#ff0000")
        assert theme.resolve_color("two") == Color.fore_from_hex("#00ff00")

    def test_a_file_color_beats_what_for_term_sets(self, monkeypatch, tmp_path):
        path = tmp_path / "term.json"
        path.write_text(
            '{"colors": {"term_red": "#123456", "low_priority_color_a": "#654321"}}'
        )
        monkeypatch.setenv("YUIO_THEME_PATH", str(path))
        support, palette = terminal_kinds()["true-dark"]
        ctx = yuio.string.ReprContext.make_dummy(
            theme=yuio.theme.load(), color_support=support, palette=palette
        )
        assert ctx.theme.resolve_color("term_red") == Color.fore_from_hex("#123456")
        assert ctx.theme.resolve_color("low_priority_color_a") == Color.fore_from_hex(
            "#654321"
        )


P = yuio.theme._Compound


class TestGrammar:
    def test_theme_error_is_a_value_error(self):
        assert issubclass(yuio.theme.ThemeError, ValueError)

    @pytest.mark.parametrize(
        ("text", "compounds"),
        [
            ("kbd", (P("kbd", ()),)),
            ("*", (P(None, ()),)),
            ("help-bar hint *", (P("help-bar", ()), P("hint", ()), P(None, ()))),
            ("task > marker", (P("task", ()), P("marker", (), True))),
            ("a > b c", (P("a", ()), P("b", (), True), P("c", ()))),
            (
                "log[level=info] field[name=asctime]",
                (P("log", (("level", "info"),)), P("field", (("name", "asctime"),))),
            ),
            ("role[name=cli:cmd]", (P("role", (("name", "cli:cmd"),)),)),
            ("*[level=1]", (P(None, (("level", "1"),)),)),
            (
                "option[selected=yes][active=yes]",
                (P("option", (("active", "yes"), ("selected", "yes"))),),
            ),
        ],
    )
    def test_selectors(self, text, compounds):
        assert yuio.theme._parse_selector(text) == compounds

    @pytest.mark.parametrize(
        "text", ["task>marker", "  task  >  marker ", "task\t>\tmarker"]
    )
    def test_spacing_round_a_combinator_does_not_matter(self, text):
        assert yuio.theme._parse_selector(text) == yuio.theme._parse_selector(
            "task > marker"
        )

    @pytest.mark.parametrize(
        "text",
        [
            "",
            " ",
            "help-bar >",
            "> a",
            "a > > b",
            "msg/text:info",
            "heading[level = 1]",
            "a[b]",
            "a[=c]",
            "a[b=]",
            "A",
            "a b[",
            "a,b",
            "a[b-c=1]",
            "a[b=c d]",
            "**",
        ],
    )
    def test_malformed_selectors_are_rejected(self, text):
        with pytest.raises(yuio.theme.ThemeError):
            yuio.theme._parse_selector(text)

    def test_specificity_counts_names_and_attributes(self):
        count = lambda text: yuio.theme._specificity(yuio.theme._parse_selector(text))
        assert count("*") == 0
        assert count("help-bar hint *") == 2
        assert count("task > marker") == 2
        assert count("option[selected=yes][active=yes]") == 3

    def test_color_text(self):
        parse = yuio.theme._parse_color_text
        assert parse("bold accent_color") == ("bold", "accent_color")
        assert parse("") == ()
        assert parse("  bold  ") == ("bold",)
        assert parse("#ff8800 bg#202020") == (
            yuio.color.Color.fore_from_hex("#ff8800"),
            yuio.color.Color.back_from_hex("#202020"),
        )

    @pytest.mark.parametrize(
        "text", ["bold;red", "msg/text:info", "#ff88", "bg#zzzzzz", "Bold"]
    )
    def test_malformed_color_text_is_rejected(self, text):
        with pytest.raises(yuio.theme.ThemeError):
            yuio.theme._parse_color_text(text)


class TestSlots:
    def test_unset_values(self):
        assert TextSlot("X").unset == ""
        assert CharSlot("X").unset == ""
        assert FramesSlot("X").unset == ()
        assert RulerSlot("X").unset == RulerParts()
        assert GradientSlot("X").unset == (Color.NONE, Color.NONE)
        assert COLOR.unset == Color.NONE

    def test_a_slot_call_makes_an_opaque_value(self):
        value = TextSlot("X")("▲ ", ascii="! ")
        assert type(value) is yuio.theme.SlotValue
        with pytest.raises(AttributeError):
            value.value = "x"

    @pytest.mark.parametrize(
        "call",
        [
            lambda: TextSlot("X")("a\nb"),
            lambda: TextSlot("X")("x", ascii="é"),
            lambda: TextSlot("X")("x", ascii="a\nb"),
            lambda: CharSlot("X")("ab"),
            lambda: CharSlot("X")("\n"),
            lambda: CharSlot("X")("🌍"),
            lambda: CharSlot("X")("…", ascii="..."),
            lambda: FramesSlot("X")(["ab", "c"]),
            lambda: FramesSlot("X")("⣤🌍"),
            lambda: FramesSlot("X", width=1)(["ab"]),
            lambda: FramesSlot("X")("⣤", ascii=["|", "é"]),
            lambda: RulerSlot("X")(RulerParts(middle="─\n")),
            lambda: RulerSlot("X")(
                RulerParts(middle="─"), ascii=RulerParts(middle="─")
            ),
            lambda: GradientSlot("X")("bold;red", ""),
            lambda: GradientSlot("X")("blue", 5),  # type: ignore
            lambda: COLOR("bold;red"),
            lambda: COLOR(5),  # type: ignore
        ],
    )
    def test_a_value_that_does_not_fit_fails_at_the_call(self, call):
        with pytest.raises(ThemeError):
            call()

    def test_values_that_fit(self):
        values = [
            TextSlot("X")(""),
            CharSlot("X")(""),
            CharSlot("X")("…", ascii="~"),
            FramesSlot("X")(()),
            FramesSlot("X")("⣤⣤⠶", ascii="|/-\\"),
            FramesSlot("X")(["ab", "cd"]),
            FramesSlot("X", width=1)("⣤⠶"),
            RulerSlot("X")(RulerParts(middle="─"), ascii=RulerParts(middle="-")),
            GradientSlot("X")("blue", ""),
            GradientSlot("X")(Color.FORE_BLUE, "#ff00ff"),
            COLOR(""),
            COLOR("bold #ff00ff"),
            COLOR(Color.FORE_BLUE),
        ]
        assert all(type(value) is yuio.theme.SlotValue for value in values)

    @pytest.mark.parametrize(
        ("slot", "ascii"),
        [
            (TextSlot("X"), "! "),
            (CharSlot("X"), "~"),
            (FramesSlot("X"), ("|", "/")),
            (RulerSlot("X"), RulerParts(middle="-")),
        ],
    )
    def test_every_text_kind_takes_ascii_text_alone(self, slot, ascii):
        assert slot(None, ascii=ascii).value == TextVariants(None, ascii)
        assert slot(ascii).value == TextVariants(ascii, ascii)

    def test_a_slot_value_prints_as_nested_fields(self):
        ctx = yuio.string.ReprContext.make_dummy()

        marker = yuio.theme.MARKER("▲ ", ascii="! ")
        assert str(ctx.repr(marker, multiline=True, width=30)) == (
            "SlotValue(\n"
            "  slot=<TextSlot MARKER>,\n"
            "  value=TextVariants(\n"
            "    unicode='▲ ',\n"
            "    ascii='! '\n"
            "  )\n"
            ")"
        )
        ruler = yuio.theme.RULER(RulerParts(left_start="<", middle="=", right_end=">"))
        assert str(ctx.repr(ruler, max_depth=1)) == (
            "SlotValue(slot=<RulerSlot RULER>, value=TextVariants(...))"
        )

    def test_a_third_party_kind(self):
        class CountSlot(yuio.theme.Slot[int, int]):
            @property
            def unset(self) -> int:
                return 0

            def __call__(self, value: int, /) -> yuio.theme.SlotValue[int, int]:
                if value < 0:
                    raise ThemeError("a count is not negative")
                return yuio.theme.SlotValue(self, value)

            def resolve(self, value, resolver, /):
                return value

        count = CountSlot("COUNT")
        assert chain(themed({"q": count(3)})(), "q").get(count) == 3
        with pytest.raises(ThemeError):
            count(-1)

    def test_only_the_value_that_wins_is_resolved(self):
        resolved = []

        class CountSlot(yuio.theme.Slot[int, int]):
            @property
            def unset(self) -> int:
                return 0

            def __call__(self, value: int, /) -> yuio.theme.SlotValue[int, int]:
                return yuio.theme.SlotValue(self, value)

            def resolve(self, value, resolver, /):
                resolved.append(value)
                return value

        count = CountSlot("COUNT")
        theme = themed({"q": count(1), "q[x=1]": count(2), "*": count(3)})()
        assert chain(theme, ("q", {"x": "1"})).get(count) == 2
        assert resolved == [2]

    @pytest.mark.parametrize("unicode", [True, False])
    def test_stacked_values_are_resolved_together_for_the_terminal(self, unicode):
        resolved = []

        class Sum(yuio.theme.StackingSlot[int, str]):
            @property
            def unset(self) -> str:
                return ""

            def __call__(self, value: int, /) -> yuio.theme.SlotValue[int, str]:
                return yuio.theme.SlotValue(self, value)

            def stack(self, lower: int, higher: int, /) -> int:
                return lower + higher

            def resolve(self, value, resolver, /):
                resolved.append(value)
                return ("•" if resolver.is_unicode else "*") * value

        total = Sum("TOTAL")
        node = chain(themed({"*": total(1), "q": total(2)})(), "q", unicode=unicode)
        assert node.get(total) == node.get(total) == ("•••" if unicode else "***")
        assert resolved == [3]

    def test_a_third_party_kind_looks_color_names_up(self):
        class BoldSlot(yuio.theme.Slot[tuple[Color | str, ...], Color]):
            @property
            def unset(self) -> Color:
                return Color.NONE

            def __call__(self, color: str, /):
                return yuio.theme.SlotValue(self, COLOR(color).value)

            def resolve(self, value, resolver, /):
                return resolver.resolve_color((*value, Color.STYLE_BOLD))

        slot = BoldSlot("BOLD")
        theme = themed({"q": slot("dim red")})()
        assert chain(theme, "q").get(slot) == RED | DIM | BOLD
        theme.set_color("red", GREEN)
        assert chain(theme, "q").get(slot) == GREEN | DIM | BOLD

    def test_the_bars_transition_draws_one_cell_per_frame(self):
        with pytest.raises(ThemeError):
            yuio.theme.BAR_TRANSITION(["ab"])
        yuio.theme.BAR_TRANSITION("")

    def test_a_slot_is_itself_after_a_copy(self):
        for slot in [yuio.theme.MARKER, COLOR, DIGITS, TextSlot("X")]:
            assert copy.copy(slot) is slot
            assert copy.deepcopy(slot) is slot

    def test_a_slot_cannot_be_pickled(self):
        for slot in [yuio.theme.MARKER, TextSlot("X")]:
            with pytest.raises(
                TypeError, match=f"<TextSlot {slot.name}>: slots can't be pickled"
            ):
                pickle.dumps(slot)

    def test_a_dataclass_kind_compares_by_identity(self):
        class Tagged(yuio.theme.Slot[str, str]):
            @property
            def unset(self) -> str:
                return ""

            def __call__(self, value: str, /) -> yuio.theme.SlotValue[str, str]:
                return yuio.theme.SlotValue(self, value)

            def resolve(self, value, resolver, /):
                return value

        @dataclasses.dataclass(frozen=True, eq=False)
        class ByIdentity(Tagged):
            name: str

        first, second = ByIdentity("x"), ByIdentity("x")
        theme = themed({"q": [first("1"), second("2")]})()
        assert chain(theme, "q").get(first) == "1"
        assert chain(theme, "q").get(second) == "2"


class TestSlotTyping:
    def test_reads_have_the_type_the_kind_promises(self, assert_types):
        assert_types(
            """
            from collections.abc import Sequence

            import yuio.color
            import yuio.string
            import yuio.theme
            from typing_extensions import assert_type

            ctx = yuio.string.ReprContext.make_dummy()
            assert_type(ctx.get(yuio.theme.MARKER), str)
            assert_type(ctx.get(yuio.theme.OVERFLOW), str)
            assert_type(ctx.get(yuio.theme.SPINNER), Sequence[str])
            assert_type(ctx.get(yuio.theme.RULER), yuio.theme.RulerParts)
            assert_type(
                ctx.get(yuio.theme.GRADIENT), tuple[yuio.color.Color, yuio.color.Color]
            )
            assert_type(ctx.get(yuio.theme.COLOR), yuio.color.Color)
            assert_type(ctx.get_color("marker"), yuio.color.Color)
            """
        )

    def test_a_value_fits_its_slot(self, assert_types):
        assert_types(
            """
            import yuio.string
            from yuio.theme import COLOR, MARKER, SlotValue

            ctx = yuio.string.ReprContext.make_dummy()
            SlotValue(MARKER, 5)
            SlotValue(COLOR, "bold")
            SlotValue(MARKER, MARKER("x").value)
            SlotValue(COLOR, COLOR("bold").value)
            """,
            expect={
                "pyright": [(line, "reportArgumentType") for line in (5, 6)],
                "ty": [(line, "invalid-argument-type") for line in (5, 6)],
                "pyrefly": [(line, "bad-argument-type") for line in (5, 6)],
            },
        )

    def test_a_third_party_kind_needs_no_casts(self, assert_types):
        assert_types(
            """
            import yuio.string
            from typing_extensions import assert_type
            from yuio.theme import Slot, SlotValue, ThemeResolver

            class CountSlot(Slot[int, str]):
                @property
                def unset(self) -> str:
                    return ""

                def __call__(self, value: int, /) -> SlotValue[int, str]:
                    return SlotValue(self, value)

                def resolve(self, value: int, resolver: ThemeResolver, /) -> str:
                    return "*" * value

            ctx = yuio.string.ReprContext.make_dummy()
            assert_type(ctx.get(CountSlot("COUNT")), str)
            """
        )

    def test_three_mistakes_are_rejected_before_anything_runs(self, assert_types):
        assert_types(
            """
            from yuio.theme import GradientSlot, RulerParts, RulerSlot, TextSlot

            TextSlot("X")(1)
            GradientSlot("X")("blue", "magenta", ascii="x")
            RulerSlot("X")(RulerParts(), ascii="-")
            TextSlot("X")("x", ascii="y")
            TextSlot("X")(None, ascii="y")
            GradientSlot("X")("blue", "magenta")
            RulerSlot("X")(RulerParts(), ascii=RulerParts())
            """,
            expect={
                "pyright": [
                    (3, "reportArgumentType"),
                    (4, "reportCallIssue"),
                    (5, "reportArgumentType"),
                ],
                "ty": [
                    (3, "invalid-argument-type"),
                    (4, "unknown-argument"),
                    (5, "invalid-argument-type"),
                ],
                "pyrefly": [
                    (3, "bad-argument-type"),
                    (4, "unexpected-keyword"),
                    (5, "bad-argument-type"),
                ],
            },
        )


class TestRulesTable:
    def test_a_malformed_selector_fails_where_the_class_is_written(self):
        with pytest.raises(ThemeError, match=r"Broken\.rules\['help-bar >'\]"):

            class Broken(yuio.theme.Theme):
                rules = {"help-bar >": "bold"}

    @pytest.mark.parametrize(
        "value", [123, None, ["bold", 5], "bold;red", "msg/text:info", {"a": 1}]
    )
    def test_a_malformed_value_fails_where_the_class_is_written(self, value):
        with pytest.raises(ThemeError, match=r"Broken\.rules\['note'\]"):

            class Broken(yuio.theme.Theme):
                rules = {"note": value}

    @pytest.mark.parametrize("table", [["note"], "note", None])
    def test_a_table_that_is_not_a_mapping_fails_where_the_class_is_written(
        self, table
    ):
        with pytest.raises(ThemeError, match=r"Broken\.rules: expected a mapping"):

            class Broken(yuio.theme.Theme):
                rules = table

    def test_a_selector_that_is_not_text_fails_where_it_is_written(self):
        with pytest.raises(ThemeError, match=r"Broken\.rules\[5\]"):

            class Broken(yuio.theme.Theme):
                rules = {5: "bold"}

        with pytest.raises(ThemeError, match=r"add_rule\(5\)"):
            yuio.theme.Theme().add_rule(5, "bold")  # type: ignore

    def test_values_a_rule_accepts(self):
        class Fine(yuio.theme.Theme):
            rules = {
                "note": "bold accent_color",
                "a": Color.FORE_RED,
                "b": yuio.theme.MARKER("# "),
                "c": ["bold", yuio.theme.MARKER("# "), Color.FORE_RED],
                "d": [],
                "e": "",
                "f": ("bold", "dim"),
            }

        assert set(Fine.rules) == {"note", "a", "b", "c", "d", "e", "f"}

    def test_rules_read_on_a_class_are_its_own_table(self):
        class Base(yuio.theme.Theme):
            rules = {"a": "bold"}

        class Derived(Base):
            rules = {"b": "dim"}

        class Bare(Base):
            pass

        assert dict(Base.rules) == {"a": "bold"}
        assert dict(Derived.rules) == {"b": "dim"}
        assert dict(Bare.rules) == {}
        assert dict(Derived().rules) == {"b": "dim"}

    def test_rules_are_read_only(self):
        with pytest.raises(TypeError):
            yuio.theme.Theme.rules["a"] = "bold"
        with pytest.raises(TypeError, match=r"Theme\.rules is immutable"):
            yuio.theme.Theme().rules = {}

    def test_add_rule_checks_what_it_is_given(self):
        theme = yuio.theme.Theme()
        assert theme.add_rule("task > marker", "bold") is None
        with pytest.raises(ThemeError):
            theme.add_rule("task >", "bold")
        with pytest.raises(ThemeError):
            theme.add_rule("task", 5)


class TestResolveColor:
    class Loop(yuio.theme.Theme):
        colors = {"bold": Color.STYLE_BOLD, "a": "b", "b": "a bold"}

    def test_a_color_is_read_by_name(self, theme):
        assert theme.resolve_color("note") == Color.FORE_CYAN
        assert theme.resolve_color("bold red") == Color.STYLE_BOLD | Color.FORE_RED
        assert theme.resolve_color("") == Color.NONE
        assert theme.resolve_color("no_such_color bold") == Color.STYLE_BOLD
        assert theme.resolve_color("#ff8800") == Color.fore_from_hex("#ff8800")

    def test_a_derived_class_replaces_a_color(self):
        class Base(yuio.theme.Theme):
            colors = {"x": Color.FORE_RED}

        class Derived(Base):
            colors = {"x": Color.FORE_GREEN}

        assert Derived().resolve_color("x") == Color.FORE_GREEN

    def test_a_class_without_tables_adds_no_block(self):
        class Base(yuio.theme.Theme):
            colors = {"x": Color.FORE_RED}

        class Other(Base):
            colors = {"x": Color.FORE_GREEN}

        class Bare(Base):
            pass

        class Both(Bare, Other):
            pass

        # Ancestry: Both, Bare, Other, Base. Base's table repeated in Bare would win.
        assert Both().resolve_color("x") == Color.FORE_GREEN

    def test_two_bases_follow_the_linearized_ancestry(self):
        class Root(yuio.theme.Theme):
            colors = {"x": Color.FORE_RED}

        class Left(Root):
            colors = {"x": Color.FORE_GREEN}

        class Right(Root):
            colors = {"x": Color.FORE_BLUE}

        class Both(Left, Right):
            pass

        assert Both().resolve_color("x") == Color.FORE_GREEN

    def test_an_addition_made_while_adapting_loses_to_a_derived_table(self):
        class Base(yuio.theme.Theme):
            def for_term(self, term, palette, /):
                theme = super().for_term(term, palette)
                theme.set_color("x", Color.FORE_RED)
                return theme

        class Derived(Base):
            colors = {"x": Color.FORE_GREEN}

        adapted = Derived().for_term(yuio.term.Term(io.StringIO()), None)
        assert adapted.resolve_color("x") == Color.FORE_GREEN

    def test_an_outside_addition_stays_last_in_an_adapted_copy(self):
        class Base(yuio.theme.Theme):
            def for_term(self, term, palette, /):
                theme = super().for_term(term, palette)
                theme.set_color("x", Color.FORE_RED)
                return theme

        theme = Base()
        theme.set_color("x", Color.FORE_BLUE)
        adapted = theme.for_term(yuio.term.Term(io.StringIO()), None)
        assert adapted.resolve_color("x") == Color.FORE_BLUE

    def test_a_copy_and_its_source_do_not_see_each_others_additions(self):
        source = yuio.theme.Theme()
        source.set_color("x", Color.FORE_RED)
        clone = copy.copy(source)
        clone.set_color("x", Color.FORE_GREEN)
        source.set_color("y", Color.FORE_BLUE)
        assert source.resolve_color("x") == Color.FORE_RED
        assert clone.resolve_color("x") == Color.FORE_GREEN
        assert clone.resolve_color("y") == Color.NONE

    def test_a_copy_and_its_source_do_not_see_each_others_rules(self):
        source = yuio.theme.Theme()
        source.add_rule("q", Color.FORE_RED)
        clone = copy.copy(source)
        clone.add_rule("q", Color.FORE_GREEN)
        source.add_rule("p", Color.FORE_BLUE)
        assert chain(source, "q").get(COLOR) == Color.FORE_RED
        assert chain(clone, "q").get(COLOR) == Color.FORE_GREEN
        assert chain(clone, "p").get(COLOR) == Color.NONE

    def test_a_theme_can_change_an_unrelated_theme_while_it_is_made(self):
        other = yuio.theme.Theme()

        class Outer(yuio.theme.Theme):
            def __init__(self):
                super().__init__()
                other.set_color("x", Color.FORE_RED)
                other.add_rule("q", Color.STYLE_BOLD)

        Outer()
        assert other.resolve_color("x") == Color.FORE_RED
        assert chain(other, "q").get(COLOR) == Color.STYLE_BOLD

    def test_the_compiled_table_holds_every_color_name(self):
        names = {
            name
            for cls in yuio.theme.DefaultTheme.__mro__
            if issubclass(cls, yuio.theme.Theme)
            for name in cls.colors
        }
        assert (
            set(yuio.theme.DefaultTheme()._yuio_internal__get_compiled().colors)
            == names
        )

    @pytest.mark.parametrize(
        ("colors", "expected", "loop"),
        [
            (
                {"a": "b", "b": "a bold"},
                {"a": Color.STYLE_BOLD, "b": Color.STYLE_BOLD},
                "a -> b -> a",
            ),
            (
                {"b": "a bold", "a": "b"},
                {"a": Color.NONE, "b": Color.STYLE_BOLD},
                "b -> a -> b",
            ),
        ],
    )
    def test_a_loop_is_cut_where_it_leads_back_to_the_name_listed_first(
        self, colors, expected, loop
    ):
        colors = {"bold": Color.STYLE_BOLD, **colors}
        theme = type("Loop", (yuio.theme.Theme,), {"colors": colors})()
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            for name in ["b", "a", "b"]:
                assert theme.resolve_color(name) == expected[name]
        assert [str(w.message) for w in caught] == [
            f"color names refer to each other in a loop: {loop}"
        ]

    def test_code_that_shows_a_loop_warning_reads_the_loop_without_a_new_one(
        self, monkeypatch
    ):
        theme = self.Loop()
        shown = []

        def show(message, *args):
            shown.append((str(message), theme.resolve_color("b")))

        monkeypatch.setattr(warnings, "showwarning", show)
        with warnings.catch_warnings():
            warnings.simplefilter("always")
            assert theme.resolve_color("a") == Color.STYLE_BOLD
        assert shown == [
            (
                "color names refer to each other in a loop: a -> b -> a",
                Color.STYLE_BOLD,
            )
        ]

    def test_each_name_is_resolved_once(self):
        reads = collections.Counter[str]()

        class Counting(dict[str, tuple[str, ...]]):
            def __getitem__(self, name: str) -> tuple[str, ...]:
                reads[name] += 1
                return super().__getitem__(name)

        texts = Counting({f"x{i}": (f"x{i + 1}", f"x{i + 1}") for i in range(12)})
        texts |= {"x12": ("a",), "a": ("b",), "b": ("a",)}
        _, loops = yuio.theme._resolve_color_names(texts, False)
        assert reads == dict.fromkeys(texts, 1)
        assert loops == ["a -> b -> a"]


RED, GREEN, BLUE = Color.FORE_RED, Color.FORE_GREEN, Color.FORE_BLUE
BOLD, DIM, REGULAR = Color.STYLE_BOLD, Color.STYLE_DIM, Color.STYLE_NORMAL
PALETTE = {
    "red": RED,
    "green": GREEN,
    "blue": BLUE,
    "bold": BOLD,
    "dim": DIM,
    "regular": REGULAR,
}


def themed(rules, /, *, colors=PALETTE, base=yuio.theme.Theme):
    return type("Themed", (base,), {"rules": rules, "colors": colors})


def chain(theme, *scopes, unicode=True):
    # A context with `scopes` open; a `Color` among them is a tint.
    term = yuio.term.Term(io.StringIO(), is_unicode=unicode)
    ctx = yuio.string.ReprContext(term=term, theme=theme)
    ctx.scope(*scopes).__enter__()
    return ctx


M = yuio.theme.MARKER


class TestChains:
    def test_a_name_matches_a_scope(self):
        theme = themed({"note": "red"})()
        assert chain(theme, "note").get(COLOR) == RED
        assert chain(theme, "other").get(COLOR) == Color.NONE

    def test_a_space_means_anywhere_inside(self):
        theme = themed({"a c": "red"})()
        assert chain(theme, "a", "b", "c").get(COLOR) == RED
        assert chain(theme, "c").get(COLOR) == Color.NONE

    def test_an_angle_means_directly_inside(self):
        theme = themed({"a > c": "red"})()
        assert chain(theme, "a", "c").get(COLOR) == RED
        assert chain(theme, "a", "b", "c").get(COLOR) == Color.NONE

    def test_an_attribute_test(self):
        theme = themed({"msg[tag=error]": "red"})()
        assert chain(theme, ("msg", {"tag": "error"})).get(COLOR) == RED
        assert chain(theme, ("msg", {"tag": "error", "extra": "1"})).get(COLOR) == RED
        assert chain(theme, ("msg", {"tag": "info"})).get(COLOR) == Color.NONE
        assert chain(theme, "msg").get(COLOR) == Color.NONE

    def test_a_wildcard_is_exactly_one_scope(self):
        theme = themed({"a *": "red"})()
        assert chain(theme, "a", "b").get(COLOR) == RED
        assert chain(theme, "a").get(COLOR) == Color.NONE

    def test_a_lone_wildcard_applies_with_no_scope_open(self):
        theme = themed({"*": "bold", "a *": "red"})()
        assert chain(theme).get(COLOR) == BOLD
        assert chain(theme, "x").get(COLOR) == BOLD

    def test_the_last_part_must_match_the_innermost_scope(self):
        theme = themed({"b": "green", "a": "red"})()
        assert chain(theme, "b").get(COLOR) == GREEN
        assert chain(theme, "a", "b").get(COLOR) == GREEN

    def test_more_conditions_win_and_ties_go_to_the_later_rule(self):
        base = themed({"h": "red", "h[level=1]": "blue"})
        theme = themed({"h": "green"}, base=base)()
        assert chain(theme, "h").get(COLOR) == GREEN
        assert chain(theme, ("h", {"level": "1"})).get(COLOR) == BLUE
        tie = themed({"h": "red", "* > h": "green"})()
        assert chain(tie, "a", "h").get(COLOR) == GREEN
        assert chain(tie, "h").get(COLOR) == RED

    def test_rules_stack(self):
        theme = themed({"h": "bold"}, base=themed({"h": "red"}))()
        assert chain(theme, "h").get(COLOR) == RED | BOLD

    def test_a_derived_rule_stacks_with_base_rules_by_rank(self):
        colors = {**PALETTE, "accent_color": Color.FORE_MAGENTA}
        base = themed(
            {"heading": "bold", "heading[level=1]": "accent_color"}, colors=colors
        )
        theme = themed({"heading": "regular"}, base=base, colors={})()
        node = chain(theme, "doc", ("heading", {"level": "1"}))
        assert node.get(COLOR) == BOLD | REGULAR | Color.FORE_MAGENTA

    def test_a_scope_named_like_a_color_takes_it(self):
        colors = {**PALETTE, "note": Color.FORE_CYAN}
        plain = themed({}, colors=colors)()
        assert chain(plain, "note").get(COLOR) == Color.FORE_CYAN
        ruled = themed({"note": "bold"}, colors=colors)()
        assert chain(ruled, "note").get(COLOR) == Color.FORE_CYAN | BOLD
        assert ruled.resolve_color("note") == Color.FORE_CYAN

    def test_color_inherits_one_attribute_at_a_time(self):
        theme = themed({"a": "bold red", "a b": "green", "a c": "regular"})()
        assert chain(theme, "a", "b").get(COLOR) == BOLD | RED | GREEN
        assert chain(theme, "a", "c").get(COLOR) == BOLD | RED | REGULAR
        assert chain(theme, "a", "d").get(COLOR) == BOLD | RED

    def test_empty_color_text_sets_nothing(self):
        theme = themed({"a": "bold", "a[x=1]": ""})()
        assert chain(theme, ("a", {"x": "1"})).get(COLOR) == BOLD

    def test_a_repeated_name_matches_at_every_level(self):
        theme = themed({"list": "bold", "list list": "red", "list > list": "dim"})()
        assert chain(theme, "list").get(COLOR) == BOLD
        assert chain(theme, "list", "list").get(COLOR) == BOLD | RED | DIM
        assert chain(theme, "list", "item", "list").get(COLOR) == BOLD | RED

    def test_a_tint_is_laid_over_the_chain_and_selectors_do_not_see_it(self):
        theme = themed({"a": "bold", "a > b": "dim"})()
        assert chain(theme, "a", RED).get(COLOR) == BOLD | RED
        assert chain(theme, "a", RED, "b").get(COLOR) == BOLD | RED | DIM

    def test_scopes_past_the_cache_size_read_their_own_values(self):
        last = yuio.theme._SCOPE_CACHE_SIZE + 100
        theme = themed({"k[i=7]": "red", f"k[i={last}]": "green"})()
        ctx = chain(theme, "p")

        def read(i):
            with ctx.scope("k", i=i):
                return ctx.cache_key, ctx.get(COLOR)

        first = [read(i) for i in range(last + 1)]
        assert first[7][1] == RED
        assert first[last][1] == GREEN
        assert first[8][1] == Color.NONE
        cached = theme._yuio_internal__get_compiled().get_scope.cache_info().currsize
        assert cached <= yuio.theme._SCOPE_CACHE_SIZE
        assert read(last) == first[last]

    def test_a_scope_made_again_keeps_its_key_and_reads(self, monkeypatch):
        monkeypatch.setattr(yuio.theme, "_SCOPE_CACHE_SIZE", 1)
        theme = themed({"a": "bold", "a b": "red", "*": DEPTH(1)})()
        scopes = [("a", {"x": "1"}), GREEN, "b", "c", DIM]
        first, second = chain(theme, *scopes), chain(theme, *scopes)
        assert first._scope is not second._scope
        assert first.cache_key == second.cache_key
        for ctx in (first, second):
            assert ctx.get(COLOR) == BOLD | GREEN | RED | DIM
            assert ctx.get(DEPTH) == 1111

    def test_the_key_follows_the_theme(self):
        theme, other = themed({"a": "red"})(), themed({"a": "red"})()
        key = chain(theme, "a").cache_key
        assert chain(copy.copy(theme), "a").cache_key == key
        assert chain(other, "a").cache_key != key
        theme.set_color("x", "red")
        assert chain(theme, "a").cache_key != key

    def test_a_discarded_theme_takes_its_scopes_along(self):
        theme = themed({"a": "red"})()
        assert chain(theme, "a").get(COLOR) == RED
        compiled = weakref.ref(theme._yuio_internal__get_compiled())
        del theme
        gc.collect()
        assert compiled() is None

    def test_a_value_outside_the_grammar_still_opens_a_scope(self):
        theme = themed({"msg": "red"})()
        assert chain(theme, ("msg", {"tag": "a b]"})).get(COLOR) == RED

    def test_a_rule_added_later_is_seen(self):
        theme = themed({})()
        assert chain(theme, "a").get(COLOR) == Color.NONE
        theme.add_rule("a", "red")
        assert chain(theme, "a").get(COLOR) == RED

    def test_a_rule_added_while_adapting_loses_a_tie_to_a_derived_table(self):
        class Base(themed({})):
            def for_term(self, term, palette, /):
                theme = super().for_term(term, palette)
                theme.add_rule("a", "red")
                return theme

        derived = themed({"a": "green"}, base=Base)()
        term = yuio.term.Term(io.StringIO())
        assert chain(derived.for_term(term, None), "a").get(COLOR) == GREEN
        outside = Base()
        outside.add_rule("a", "blue")
        assert chain(outside.for_term(term, None), "a").get(COLOR) == BLUE

    def test_a_space_backtracks_over_every_enclosing_scope(self):
        theme = themed({"a > b > c d": "red"})()
        assert chain(theme, "a", "b", "c", "x", "b", "c", "d").get(COLOR) == RED
        assert chain(theme, "a", "x", "b", "c", "d").get(COLOR) == Color.NONE

    def test_partial_matches_that_overlap_are_all_followed(self):
        theme = themed({"a > a > b": "red", "a[x=1] > a a > b": "green"})()
        assert chain(theme, "a", "a", "a", "b").get(COLOR) == RED
        marked = ("a", {"x": "1"})
        assert chain(theme, marked, "a", "c", "a", "b").get(COLOR) == GREEN
        assert chain(theme, "a", marked, "c", "a", "b").get(COLOR) == Color.NONE

    def test_opening_a_scope_costs_the_same_at_any_depth(self):
        theme = themed({"a c": M("+"), "x a > c": M("-"), "b *": "bold"})()

        def calls(depth):
            ctx = chain(theme, *["a", "b"] * depth)
            count = 0

            def profile(frame, event, arg):
                nonlocal count
                in_theme = frame.f_globals["__name__"] == yuio.theme.__name__
                count += event == "call" and in_theme

            sys.setprofile(profile)
            try:
                assert ctx.scope("c").get(M) == "+"
            finally:
                sys.setprofile(None)
            return count

        assert calls(2) == calls(200)

    def test_named_and_wildcard_rules_rank_together(self):
        later_wildcard = themed({"a": "red", "*[k=v]": "green"})()
        assert chain(later_wildcard, ("a", {"k": "v"})).get(COLOR) == GREEN
        later_name = themed({"*[k=v]": "green", "a": "red"})()
        assert chain(later_name, ("a", {"k": "v"})).get(COLOR) == RED

    def test_the_implicit_color_rule_loses_ties_to_written_ones(self):
        colors = {**PALETTE, "note": Color.FORE_CYAN}
        assert chain(themed({"note": "red"}, colors=colors)(), "note").get(COLOR) == RED
        wildcard = themed({"*": "red"}, colors=colors)()
        assert chain(wildcard, "note").get(COLOR) == Color.FORE_CYAN

    def test_a_space_after_an_angle_means_anywhere_inside_again(self):
        theme = themed({"a > b c": "red"})()
        assert chain(theme, "a", "b", "x", "c").get(COLOR) == RED
        assert chain(theme, "a", "x", "b", "c").get(COLOR) == Color.NONE

    def test_one_rule_sets_a_color_and_a_slot_and_each_is_ranked_on_its_own(self):
        theme = themed({"a": [M("> "), "red"], "a[x=1]": "green"})()
        node = chain(theme, ("a", {"x": "1"}))
        assert (node.get(COLOR), node.get(M)) == (GREEN, "> ")

    def test_a_lone_wildcard_stops_inheritance_of_what_it_sets(self):
        theme = themed({"*": "red", "a": "green bold"})()
        assert chain(theme, "a", "b").get(COLOR) == RED | BOLD

    def test_an_empty_list_takes_no_part(self):
        theme = themed({"a": [M("> "), "red"], "a[x=1]": []})()
        node = chain(theme, ("a", {"x": "1"}))
        assert (node.get(COLOR), node.get(M)) == (RED, "> ")

    def test_a_color_added_later_colors_the_scope_of_its_name(self):
        theme = themed({})()
        theme.set_color("panel", BLUE)
        assert chain(theme, "panel").get(COLOR) == BLUE


class Digits(yuio.theme.StackingSlot[int, int]):
    @property
    def unset(self) -> int:
        return -1

    def stack(self, lower: int, higher: int, /) -> int:
        return lower * 10 + higher

    def __call__(self, value: int, /) -> yuio.theme.SlotValue[int, int]:
        return yuio.theme.SlotValue(self, value)

    def resolve(self, value, resolver, /):
        return value


class Depth(yuio.theme.InheritingSlot[int, int]):
    @property
    def unset(self) -> int:
        return -1

    def inherit(self, outer: int, own: int, /) -> int:
        return outer * 10 + own

    def __call__(self, value: int, /) -> yuio.theme.SlotValue[int, int]:
        return yuio.theme.SlotValue(self, value)

    def resolve(self, value, resolver, /):
        return value


DIGITS, DEPTH = Digits("DIGITS"), Depth("DEPTH")


class Trail(yuio.theme.StackingSlot[str, str], yuio.theme.InheritingSlot[str, str]):
    @property
    def unset(self) -> str:
        return ""

    def stack(self, lower: str, higher: str, /) -> str:
        return f"{lower}+{higher}"

    def inherit(self, outer: str, own: str, /) -> str:
        return f"{outer}/{own}"

    def __call__(self, value: str, /) -> yuio.theme.SlotValue[str, str]:
        return yuio.theme.SlotValue(self, value)

    def resolve(self, value, resolver, /):
        return value


TRAIL = Trail("TRAIL")


class TestSlotsOnChains:
    def test_the_highest_ranked_value_wins_whole(self):
        theme = themed({"a": M("> "), "a[x=1]": M("# ")})()
        assert chain(theme, "a").get(M) == "> "
        assert chain(theme, ("a", {"x": "1"})).get(M) == "# "

    def test_a_slot_is_not_inherited(self):
        theme = themed({"a": M("> ")})()
        assert chain(theme, "a", "b").get(M) == ""

    def test_a_lone_wildcard_sets_a_slot_everywhere(self):
        theme = themed({"*": yuio.theme.OVERFLOW("…", ascii="~")})()
        assert chain(theme).get(yuio.theme.OVERFLOW) == "…"
        assert chain(theme, "a", "b", unicode=False).get(yuio.theme.OVERFLOW) == "~"

    def test_an_empty_value_means_no_decoration_here(self):
        theme = themed({"a": M("> "), "a[x=1]": M("")})()
        assert chain(theme, ("a", {"x": "1"})).get(M) == ""

    def test_ascii_forms(self):
        theme = themed({"a": M("▲ ", ascii="! "), "b": M("> "), "c": M("▲ ")})()
        assert chain(theme, "a", unicode=False).get(M) == "! "
        assert chain(theme, "b", unicode=False).get(M) == "> "
        assert chain(theme, "c", unicode=False).get(M) == ""

    def test_a_value_with_no_ascii_form_is_passed_over(self):
        theme = themed({"a": M("! "), "a[x=1]": M("▲ ")})()
        assert chain(theme, ("a", {"x": "1"})).get(M) == "▲ "
        assert chain(theme, ("a", {"x": "1"}), unicode=False).get(M) == "! "

    def test_a_value_with_only_ascii_text_leaves_the_other_to_lower_rules(self):
        base = themed({"a": M("▲ ", ascii="! "), "b": M("● ")})
        theme = themed(
            {"a": M(None, ascii="* "), "b": M(None, ascii="> ")}, base=base
        )()
        assert chain(theme, "a").get(M) == "▲ "
        assert chain(theme, "b").get(M) == "● "
        assert chain(theme, "a", unicode=False).get(M) == "* "
        assert chain(theme, "b", unicode=False).get(M) == "> "

    def test_only_ascii_text_reads_as_unset_on_a_unicode_terminal(self):
        theme = themed({"a": M(None, ascii="* ")})()
        assert chain(theme, "a").get(M) == ""
        assert chain(theme, "a", unicode=False).get(M) == "* "

    def test_unset_gives_the_ascii_text_that_rules_lack(self):
        class Bullet(yuio.theme.TextSlot):
            @property
            def unset(self):
                return "*"

        bullet = Bullet("BULLET")
        theme = themed({"a": bullet("▲")})()
        assert chain(theme, "a").get(bullet) == "▲"
        assert chain(theme, "a", unicode=False).get(bullet) == "*"
        assert chain(theme, "b", unicode=False).get(bullet) == "*"

    @pytest.mark.parametrize(
        ("value", "slot", "expected"),
        [
            ([M("1"), "red", M("2")], M, "2"),
            ([M("1"), M("▲")], M, "▲"),
            ([DIGITS(1), DIGITS(2)], DIGITS, 2),
            ([COLOR("bold"), COLOR("red")], COLOR, RED),
            (["bold", COLOR("red")], COLOR, RED),
            ([COLOR("red"), "bold", "dim"], COLOR, BOLD | DIM),
        ],
    )
    def test_a_rule_setting_a_slot_twice_warns_and_keeps_the_last(
        self, value, slot, expected
    ):
        with pytest.warns(ThemeWarning) as caught:
            theme = themed({"a": value})()
        assert len(caught) == 1
        assert chain(theme, "a").get(slot) == expected

    def test_a_color_call_between_color_texts_replaces_and_is_replaced(self):
        with pytest.warns(ThemeWarning) as caught:
            theme = themed({"a": ["bold", COLOR("red"), "dim"]})()
        assert [str(w.message).partition("twice, ")[2] for w in caught] == [
            "to ('bold',) and to ('red',); the last value wins",
            "to ('red',) and to ('dim',); the last value wins",
        ]
        assert chain(theme, "a").get(COLOR) == DIM

    def test_the_warning_points_at_the_class(self):
        with pytest.warns(ThemeWarning) as caught:

            class Twice(yuio.theme.Theme):
                rules = {"note": [M("1"), M("2")]}

        (warning,) = caught
        assert warning.filename == __file__
        assert str(warning.message) == (
            f"{Twice.__qualname__}.rules['note']: `MARKER` is set twice, "
            "to TextVariants(unicode='1', ascii='1') "
            "and to TextVariants(unicode='2', ascii='2'); the last value wins"
        )

    def test_the_warning_points_at_the_added_rule(self):
        theme = yuio.theme.Theme()
        with pytest.warns(ThemeWarning) as caught:
            theme.add_rule("a > b", ["bold", COLOR("red")])
        (warning,) = caught
        assert warning.filename == __file__
        assert str(warning.message) == (
            "add_rule('a > b'): `COLOR` is set twice, "
            "to ('bold',) and to ('red',); the last value wins"
        )

    @pytest.mark.parametrize(
        "value",
        [
            "bold red",
            ["bold", Color.FORE_RED],
            ["bold", M("> "), Color.FORE_RED],
            COLOR("bold", Color.FORE_RED),
            COLOR("bold red"),
        ],
    )
    def test_plain_colors_are_one_color_call(self, value):
        with warnings.catch_warnings():
            warnings.simplefilter("error")
            theme = themed({"a": value})()
        assert chain(theme, "a").get(COLOR) == BOLD | RED

    def test_with_no_gradient_a_bar_part_takes_its_own_color(self):
        node = chain(themed({"done": "red"})(), "bar", "done")
        start, end = node.get(yuio.theme.GRADIENT)
        assert (node.get(COLOR) | start, node.get(COLOR) | end) == (RED, RED)

    def test_a_gradient_looks_its_words_up_when_read(self):
        theme = themed({"bar": yuio.theme.GRADIENT("red", "")})()
        assert chain(theme, "bar").get(yuio.theme.GRADIENT) == (RED, Color.NONE)
        theme.set_color("red", GREEN)
        assert chain(theme, "bar").get(yuio.theme.GRADIENT) == (
            GREEN,
            Color.NONE,
        )

    def test_frames_and_ruler_parts(self):
        parts = yuio.theme.RulerParts(middle="─")
        theme = themed(
            {"t": yuio.theme.SPINNER("⣤⠶", ascii="|/"), "hr": yuio.theme.RULER(parts)}
        )()
        assert chain(theme, "t").get(yuio.theme.SPINNER) == ("⣤", "⠶")
        assert chain(theme, "t", unicode=False).get(yuio.theme.SPINNER) == (
            "|",
            "/",
        )
        assert chain(theme, "hr").get(yuio.theme.RULER) == parts
        assert (
            chain(theme, "hr", unicode=False).get(yuio.theme.RULER)
            == yuio.theme.RulerParts()
        )

    def test_a_stacking_slot_folds_from_the_lowest_rank(self):
        theme = themed({"*": DIGITS(4), "a": DIGITS(1), "a[x=1]": DIGITS(2)})()
        assert chain(theme, ("a", {"x": "1"})).get(DIGITS) == 412
        assert chain(theme, "b").get(DIGITS) == 4
        assert chain(themed({"a": DIGITS(1)})(), "b").get(DIGITS) == -1

    def test_an_inheriting_slot_combines_with_the_enclosing_scope(self):
        theme = themed({"a": DEPTH(1), "a b": DEPTH(2)})()
        assert chain(theme, "a").get(DEPTH) == 1
        assert chain(theme, "a", "b").get(DEPTH) == 12
        assert chain(theme, "a", "c").get(DEPTH) == 1
        assert chain(theme, "c").get(DEPTH) == -1

    def test_a_lone_wildcard_applies_at_every_level_of_an_inheriting_slot(self):
        theme = themed({"*": DEPTH(1)})()
        assert [chain(theme, *s).get(DEPTH) for s in [(), ("a",), ("a", "b")]] == [
            1,
            11,
            111,
        ]

    def test_a_tint_reads_slots_from_the_nearest_named_scope(self):
        theme = themed({"a": [M("> "), "bold"]})()
        tint = chain(theme, "a", RED)
        assert tint.get(M) == "> "
        assert tint.get(yuio.theme.COLOR) == BOLD | RED

    def test_the_color_slot_is_the_finished_color(self):
        theme = themed({"a": "bold", "a b": "red"})()
        assert chain(theme, "a", "b").get(yuio.theme.COLOR) == BOLD | RED

    def test_a_kind_that_stacks_and_inherits_does_both(self):
        rules = {
            "a": TRAIL("1"),
            "a[x=1]": TRAIL("2"),
            "b": TRAIL("3"),
            "a b": TRAIL("4"),
        }
        theme, a = themed(rules)(), ("a", {"x": "1"})
        assert chain(theme, a).get(TRAIL) == "1+2"
        assert chain(theme, a, "b").get(TRAIL) == "1+2/3+4"
        assert chain(theme, a, "c").get(TRAIL) == "1+2"
        assert chain(theme, "b").get(TRAIL) == "3"

    def test_threads_reading_one_theme_at_once_agree(self):
        rules = {
            "msg[tag=error]": ["red", M("▲ ", ascii="! ")],
            "msg > marker": "bold",
            "task": ["dim", DEPTH(1)],
            "task task": DEPTH(2),
        }
        error = ("msg", {"tag": "error"})
        chains = [
            (error,),
            (error, "marker"),
            (("msg", {"tag": "info"}), "marker"),
            ("task", "task", "task"),
            ("task", error),
        ]
        expected = [
            (RED, "▲ ", -1),
            (RED | BOLD, "", -1),
            (BOLD, "", -1),
            (DIM, "", 122),
            (DIM | RED, "▲ ", 1),
        ]
        for _ in range(20):
            theme = themed(rules)()
            theme._yuio_internal__get_compiled()
            term = yuio.term.Term(io.StringIO(), is_unicode=True)
            barrier = threading.Barrier(8)
            seen, errors = [], []
            # A context belongs to one thread.
            contexts = [
                yuio.string.ReprContext(term=term, theme=theme) for _ in range(8)
            ]

            def read(shift, ctx, barrier=barrier, seen=seen, errors=errors):
                barrier.wait()
                try:
                    for step in range(len(chains) * 4):
                        i = (step + shift) % len(chains)
                        with contextlib.ExitStack() as stack:
                            for scope in chains[i]:
                                name, attrs = (
                                    (scope, {}) if isinstance(scope, str) else scope
                                )
                                stack.enter_context(ctx.scope(name, **attrs))
                            got = (ctx.get(COLOR), ctx.get(M), ctx.get(DEPTH))
                            seen.append((i, got))
                except BaseException as error:
                    errors.append(error)

            threads = [
                threading.Thread(target=read, args=(n, contexts[n])) for n in range(8)
            ]
            for thread in threads:
                thread.start()
            for thread in threads:
                thread.join()
            assert errors == []
            assert len(seen) == 8 * len(chains) * 4
            for i, got in seen:
                assert got == expected[i], chains[i]
