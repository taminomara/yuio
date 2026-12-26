import io

import pytest

import yuio.io
import yuio.string
import yuio.theme
from yuio.color import Color
from yuio.string import NO_WRAP_END, NO_WRAP_START
from yuio.theme import COLOR

from .conftest import make_term


@pytest.fixture(autouse=True)
def setup_repr_hl(theme):
    for names, color in [
        ("kwd", Color.FORE_RED),
        ("str", Color.FORE_GREEN),
        ("str esc", Color.FORE_BLUE),
        ("punct", Color.FORE_CYAN),
        ("comment", Color.FORE_MAGENTA),
        ("lit", Color.FORE_YELLOW),
        ("type", Color.FORE_BLACK),
        ("more", Color.FORE_WHITE),
    ]:
        theme.add_rule(f"hl[syntax=repr] {names}", color)


def _join_consecutive_strings(l):
    r = []
    for x in l:
        if isinstance(x, str) and r and isinstance(r[-1], str):
            r[-1] += x
        else:
            r.append(x)
    return r


@pytest.mark.parametrize(
    ("text", "kwargs", "expect"),
    [
        pytest.param(
            t"foo bar",
            {},
            [Color.NONE, "foo bar"],
            id="simple",
        ),
        pytest.param(
            t"foo {'interpolation'} bar",
            {},
            [Color.NONE, "foo ", "interpolation", " bar"],
            id="interpolation",
        ),
        pytest.param(
            t"foo {'абв'!s} bar",
            {},
            [Color.NONE, "foo ", "абв", " bar"],
            id="str",
        ),
        pytest.param(
            t"foo {'абв'!r} bar",
            {},
            [Color.NONE, "foo ", "'абв'", " bar"],
            id="repr",
        ),
        pytest.param(
            t"foo {'абв'!a} bar",
            {},
            [
                Color.NONE,
                "foo ",
                "'\\u0430\\u0431\\u0432'",
                " bar",
            ],
            id="ascii",
        ),
        pytest.param(
            t"foo {(1, 2)!r:#} bar",
            {},
            [
                Color.NONE,
                "foo ",
                Color.FORE_CYAN,
                "(",
                Color.FORE_YELLOW,
                "1",
                Color.FORE_CYAN,
                ", ",
                Color.FORE_YELLOW,
                "2",
                Color.FORE_CYAN,
                ")",
                Color.NONE,
                " bar",
            ],
            id="colorized_repr",
        ),
        pytest.param(
            t"foo {(1, 2):#} bar",
            {},
            [
                Color.NONE,
                "foo ",
                Color.FORE_CYAN,
                "(",
                Color.FORE_YELLOW,
                "1",
                Color.FORE_CYAN,
                ", ",
                Color.FORE_YELLOW,
                "2",
                Color.FORE_CYAN,
                ")",
                Color.NONE,
                " bar",
            ],
            id="colorized_repr_fallback",
        ),
        pytest.param(
            t"foo {(1, 2)!r:+} bar",
            {},
            [
                Color.NONE,
                "foo ",
                "(\n  1,\n  2\n)",
                " bar",
            ],
            id="multiline_repr",
        ),
        pytest.param(
            t"foo {(1, 2)!r:#+} bar",
            {},
            [
                Color.NONE,
                "foo ",
                Color.FORE_CYAN,
                "(",
                Color.NONE,
                "\n  ",
                Color.FORE_YELLOW,
                "1",
                Color.FORE_CYAN,
                ",",
                Color.NONE,
                "\n  ",
                Color.FORE_YELLOW,
                "2",
                Color.NONE,
                "\n",
                Color.FORE_CYAN,
                ")",
                Color.NONE,
                " bar",
            ],
            id="colorized_multiline_repr",
        ),
        pytest.param(
            t"foo {10:+05} bar",
            {},
            [
                Color.NONE,
                "foo ",
                "+0010",
                " bar",
            ],
            id="overridden_format",
        ),
        pytest.param(
            t"<c bold magenta>foo {(1, 2)!r:#}</c> bar",
            {},
            [
                Color.FORE_MAGENTA | Color.STYLE_BOLD,
                "foo ",
                Color.FORE_CYAN | Color.STYLE_BOLD,
                "(",
                Color.FORE_YELLOW | Color.STYLE_BOLD,
                "1",
                Color.FORE_CYAN | Color.STYLE_BOLD,
                ", ",
                Color.FORE_YELLOW | Color.STYLE_BOLD,
                "2",
                Color.FORE_CYAN | Color.STYLE_BOLD,
                ")",
                Color.NONE,
                " bar",
            ],
            id="colorized_repr_with_background",
        ),
        pytest.param(
            t"foo {'param':10} bar",
            {},
            [Color.NONE, "foo ", "param     ", " bar"],
            id="width",
        ),
        pytest.param(
            t"foo {'param':~<10} bar",
            {},
            [Color.NONE, "foo ", "param~~~~~", " bar"],
            id="fill",
        ),
        pytest.param(
            t"foo {'param':<10} bar",
            {},
            [Color.NONE, "foo ", "param     ", " bar"],
            id="flush_left",
        ),
        pytest.param(
            t"foo {'param':>10} bar",
            {},
            [Color.NONE, "foo ", "     param", " bar"],
            id="flush_right",
        ),
        pytest.param(
            t"foo {'param':^10} bar",
            {},
            [Color.NONE, "foo ", "  param   ", " bar"],
            id="center",
        ),
        pytest.param(
            t"foo {'param':✨<10} bar",
            {},
            [
                Color.NONE,
                "foo ",
                "param✨✨ ",
                " bar",
            ],
            id="flush_left_wide",
        ),
        pytest.param(
            t"foo {'param':✨>10} bar",
            {},
            [
                Color.NONE,
                "foo ",
                "✨✨ param",
                " bar",
            ],
            id="flush_right_wide",
        ),
        pytest.param(
            t"foo {'param':✨^10} bar",
            {},
            [
                Color.NONE,
                "foo ",
                "✨param✨ ",
                " bar",
            ],
            id="center_wide",
        ),
        pytest.param(
            t"foo `{10}` bar",
            {},
            [
                Color.NONE,
                "foo ",
                NO_WRAP_START,
                Color.FORE_MAGENTA,
                "10",
                NO_WRAP_END,
                Color.NONE,
                " bar",
            ],
            id="code",
        ),
        pytest.param(
            t"foo `...{10}...` bar",
            {},
            [
                Color.NONE,
                "foo ",
                NO_WRAP_START,
                Color.FORE_MAGENTA,
                "...10...",
                NO_WRAP_END,
                Color.NONE,
                " bar",
            ],
            id="code_with_symbols",
        ),
        pytest.param(
            t"`{10}` bar",
            {},
            [NO_WRAP_START, Color.FORE_MAGENTA, "10", NO_WRAP_END, Color.NONE, " bar"],
            id="code_start",
        ),
        pytest.param(
            t"foo `{10}`",
            {},
            [Color.NONE, "foo ", NO_WRAP_START, Color.FORE_MAGENTA, "10", NO_WRAP_END],
            id="code_end",
        ),
        pytest.param(
            t"foo `{10} {11}` bar",
            {},
            [
                Color.NONE,
                "foo ",
                NO_WRAP_START,
                Color.FORE_MAGENTA,
                "10 11",
                NO_WRAP_END,
                Color.NONE,
                " bar",
            ],
            id="code_multiple_interpolations",
        ),
        pytest.param(
            t"foo ` {10} ` bar",
            {},
            [
                Color.NONE,
                "foo ",
                NO_WRAP_START,
                Color.FORE_MAGENTA,
                "10",
                NO_WRAP_END,
                Color.NONE,
                " bar",
            ],
            id="code_trim_spaces",
        ),
        pytest.param(
            t"foo `  {10}  ` bar",
            {},
            [
                Color.NONE,
                "foo ",
                NO_WRAP_START,
                Color.FORE_MAGENTA,
                " 10 ",
                NO_WRAP_END,
                Color.NONE,
                " bar",
            ],
            id="code_trim_spaces_2",
        ),
        pytest.param(
            t"foo ```{10}``` bar",
            {},
            [
                Color.NONE,
                "foo ",
                NO_WRAP_START,
                Color.FORE_MAGENTA,
                "10",
                NO_WRAP_END,
                Color.NONE,
                " bar",
            ],
            id="code_long_fence",
        ),
    ],
)
def test_colorize(text, kwargs, expect, ctx):
    formatted = yuio.string.colorize(text, ctx=ctx, **kwargs)
    assert _join_consecutive_strings(formatted._parts) == _join_consecutive_strings(
        expect
    )


def test_a_scope_opened_by_a_field_inside_a_tag_sits_in_the_tags_chain():
    green, dim = Color.FORE_GREEN, Color.STYLE_DIM
    rules = {"note z": "dim"}
    theme = type(
        "Themed",
        (yuio.theme.Theme,),
        {"rules": rules, "colors": {"note": green, "dim": dim}},
    )()
    term = make_term(io.StringIO(), io.StringIO())
    ctx = yuio.string.ReprContext(term=term, theme=theme, width=80)

    class Child:
        def __colorized_str__(self, ctx):
            with ctx.scope("z"):
                return yuio.string.ColorizedString(ctx.get(COLOR), "z")

    child = Child()
    assert list(yuio.string.colorize(t"<c note>{child}</c>", ctx=ctx)) == [
        green | dim,
        "z",
    ]


def test_format_template_with_args_raises_eagerly():
    with pytest.raises(TypeError, match="args can't be given with template"):
        yuio.string.Format(t"foo {'x'}", "bar")  # type: ignore


def test_info_template_with_args_raises_eagerly(io_mocker):
    with io_mocker.mock():
        with pytest.raises(TypeError, match="args can't be given with template"):
            yuio.io.info(t"foo {'x'}", "bar")  # type: ignore
