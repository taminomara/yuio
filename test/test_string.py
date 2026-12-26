import collections
import dataclasses
import enum
import io
import json
import logging
from dataclasses import dataclass

import pytest

import yuio.desc
import yuio.hl
import yuio.string
import yuio.term
import yuio.theme
from yuio.color import Color
from yuio.string import NO_WRAP_END, NO_WRAP_START, Esc, LinkMarker, ReprContext
from yuio.theme import COLOR, MARKER, OVERFLOW, RULER, RulerParts

from .conftest import (
    BAD_SCOPES,
    color_at,
    colored_ctx,
    make_palette,
    make_term,
    run_isolated_snippet,
)
from .conftest import TestTheme as _TestTheme

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import typing_extensions as _t
else:
    from yuio import _typing as _t


_s = yuio.string.ColorizedString


def _pinned_str(cases: list[tuple[_t.Any, ...]]) -> list[tuple[_t.Any, ...]]:
    # Rows whose plain `str()` rendering is pinned; `None` leaves it unchecked.
    return [case for case in cases if case[-1] is not None]


def _touch_width(s: yuio.string.ColorizedString):
    _ = s.width
    return s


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


@pytest.mark.parametrize(
    ("text", "width", "length"),
    [
        pytest.param(
            _s(),
            0,
            0,
            id="empty",
        ),
        pytest.param(
            _s(Color.FORE_RED),
            0,
            0,
            id="color",
        ),
        pytest.param(
            _s(NO_WRAP_START),
            0,
            0,
            id="no-wrap-marker",
        ),
        pytest.param(
            _s(""),
            0,
            0,
            id="empty-string",
        ),
        pytest.param(
            _s("abc"),
            3,
            3,
            id="ascii",
        ),
        pytest.param(
            _s("абв"),
            3,
            3,
            id="cyrillic",
        ),
        pytest.param(
            _s("a\nb"),
            3,
            3,
            id="newline",
        ),
        pytest.param(
            _s("👻"),
            2,
            1,
            id="wide",
        ),
        pytest.param(
            _s("abc", ""),
            3,
            3,
            id="empty-string",
        ),
        pytest.param(
            _s("abc", "def"),
            6,
            6,
            id="ascii",
        ),
        pytest.param(
            _s("abc", "👻"),
            5,
            4,
            id="wide",
        ),
        pytest.param(
            _s(_s()),
            0,
            0,
            id="col-string-empty",
        ),
        pytest.param(
            _s(_s("asd")),
            3,
            3,
            id="col-string-non-empty",
        ),
        pytest.param(
            _s(_s("asd", "👻")),
            5,
            4,
            id="col-string-wide",
        ),
        pytest.param(
            _s(_touch_width(_s())),
            0,
            0,
            id="col-string-empty-with-cached-width",
        ),
        pytest.param(
            _s(_touch_width(_s("asd"))),
            3,
            3,
            id="col-string-non-empty-with-cached-width",
        ),
        pytest.param(
            _s(_touch_width(_s("asd", "👻"))),
            5,
            4,
            id="col-string-wide-with-cached-width",
        ),
        pytest.param(
            _touch_width(_s("asd")) + "👻",
            5,
            4,
            id="cached-width-resets",
        ),
        pytest.param(
            _touch_width(_s("asd")) + _s("👻"),
            5,
            4,
            id="cached-width-resets",
        ),
        pytest.param(
            _touch_width(_s("asd")) + _touch_width(_s("👻")),
            5,
            4,
            id="cached-width-sum",
        ),
        pytest.param(
            _s(LinkMarker("https://example.com"), "link"),
            4,
            4,
            id="link-marker",
        ),
    ],
)
def test_width_and_len(text, width, length):
    assert text.width == width
    assert text.len == len(text) == length
    assert bool(text) is (len(text) > 0)


@pytest.mark.parametrize(
    ("l", "r", "expected"),
    [
        ("asd", _s("asd"), False),
        (_s("asd"), "asd", False),
        (_s(), _s(), True),
        (_s("foo"), _s("foo"), True),
        (_s(Color.NONE, "foo"), _s("foo"), True),
        (_s(Color.FORE_RED, "foo"), _s("foo"), False),
        (_s("foo", "bar"), _s("foobar"), False),
    ],
)
def test_eq(l, r, expected):
    assert (l == r) is expected
    assert (l != r) is (not expected)


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        pytest.param(
            [],
            [],
            id="empty",
        ),
        pytest.param(
            [""],
            [],
            id="empty-string",
        ),
        pytest.param(
            ["abc"],
            [Color.NONE, "abc"],
            id="normal",
        ),
        pytest.param(
            [Color.FORE_RED, "abc"],
            [Color.FORE_RED, "abc"],
            id="color",
        ),
        pytest.param(
            [LinkMarker("https://example.com"), "link"],
            [LinkMarker("https://example.com"), Color.NONE, "link"],
            id="link",
        ),
        pytest.param(
            ["abc", LinkMarker("https://example.com")],
            [Color.NONE, "abc"],
            id="link-tail",
        ),
        pytest.param(
            ["abc", LinkMarker("https://example.com"), "def"],
            [Color.NONE, "abc", LinkMarker("https://example.com"), "def"],
            id="link-tail-string",
        ),
        pytest.param(
            [LinkMarker("https://a.com"), LinkMarker("https://b.com"), "abc"],
            [LinkMarker("https://b.com"), Color.NONE, "abc"],
            id="link-change",
        ),
        pytest.param(
            [LinkMarker("https://a.com"), LinkMarker(None), "abc"],
            [Color.NONE, "abc"],
            id="link-none",
        ),
        pytest.param(
            ["abc", Color.FORE_GREEN],
            [Color.NONE, "abc"],
            id="color-tail",
        ),
        pytest.param(
            ["abc", Color.FORE_GREEN, "def"],
            [Color.NONE, "abc", Color.FORE_GREEN, "def"],
            id="color-tail-string",
        ),
        pytest.param(
            [Color.FORE_RED, Color.FORE_GREEN, "abc"],
            [Color.FORE_GREEN, "abc"],
            id="color-change",
        ),
        pytest.param(
            [NO_WRAP_END],
            [],
            id="no-wrap-extra-end",
        ),
        pytest.param(
            [NO_WRAP_START],
            [NO_WRAP_START],
            id="no-wrap-start",
        ),
        pytest.param(
            [NO_WRAP_START, NO_WRAP_END],
            [],
            id="no-wrap-empty",
        ),
        pytest.param(
            [NO_WRAP_START, "asd", NO_WRAP_END],
            [NO_WRAP_START, Color.NONE, "asd", NO_WRAP_END],
            id="no-wrap",
        ),
        pytest.param(
            [NO_WRAP_START, "asd", NO_WRAP_END, "dsa"],
            [NO_WRAP_START, Color.NONE, "asd", NO_WRAP_END, "dsa"],
            id="no-wrap-continue",
        ),
        pytest.param(
            [NO_WRAP_START, "asd", NO_WRAP_END, NO_WRAP_START],
            [NO_WRAP_START, Color.NONE, "asd", NO_WRAP_END, NO_WRAP_START],
            id="no-wrap-continue-start",
        ),
        pytest.param(
            [NO_WRAP_START, "asd", NO_WRAP_END, NO_WRAP_START, NO_WRAP_END],
            [NO_WRAP_START, Color.NONE, "asd", NO_WRAP_END],
            id="no-wrap-continue-empty",
        ),
        pytest.param(
            [NO_WRAP_START, NO_WRAP_START, "asd", NO_WRAP_END, NO_WRAP_END],
            [NO_WRAP_START, Color.NONE, "asd", NO_WRAP_END],
            id="no-wrap-nested",
        ),
        pytest.param(
            [_s("abc")],
            [Color.NONE, "abc"],
            id="col-string-simple",
        ),
        pytest.param(
            [_s("abc", "def")],
            [Color.NONE, "abc", "def"],
            id="col-string-multi",
        ),
        pytest.param(
            [_s("abc", Color.FORE_RED, "def")],
            [Color.NONE, "abc", Color.FORE_RED, "def"],
            id="col-string-colors",
        ),
        pytest.param(
            ["xxx", _s("abc")],
            [Color.NONE, "xxx", "abc"],
            id="col-string-prefix",
        ),
        pytest.param(
            ["xxx", _s(Color.FORE_RED, "abc")],
            [Color.NONE, "xxx", Color.FORE_RED, "abc"],
            id="col-string-prefix-different-color",
        ),
        pytest.param(
            [Color.FORE_RED, "xxx", _s("abc")],
            [Color.FORE_RED, "xxx", Color.NONE, "abc"],
            id="col-string-prefix-different-color",
        ),
        pytest.param(
            [_s("abc", Color.FORE_RED, "def"), "xxx"],
            [Color.NONE, "abc", Color.FORE_RED, "def", Color.NONE, "xxx"],
            id="col-string-active-color-did-not-change",
        ),
        pytest.param(
            [Color.FORE_GREEN, _s("abc", Color.FORE_RED, "def"), "xxx"],
            [Color.NONE, "abc", Color.FORE_RED, "def", Color.FORE_GREEN, "xxx"],
            id="col-string-active-color-did-not-change",
        ),
        pytest.param(
            [Color.FORE_GREEN, "xxx", _s("abc", Color.FORE_RED, "def"), "xxx"],
            [
                Color.FORE_GREEN,
                "xxx",
                Color.NONE,
                "abc",
                Color.FORE_RED,
                "def",
                Color.FORE_GREEN,
                "xxx",
            ],
            id="col-string-active-color-did-not-change",
        ),
        pytest.param(
            [LinkMarker("https://a.com"), _s("abc")],
            [LinkMarker("https://a.com"), Color.NONE, "abc"],
            id="col-string-with-active-link",
        ),
        pytest.param(
            [_s(LinkMarker("https://a.com"), "abc"), "def"],
            [LinkMarker("https://a.com"), Color.NONE, "abc", LinkMarker(None), "def"],
            id="col-string-with-link-preserves-link-context",
        ),
        pytest.param(
            [_s(LinkMarker("https://a.com"), "abc"), _s("def")],
            [LinkMarker("https://a.com"), Color.NONE, "abc", LinkMarker(None), "def"],
            id="col-string-with-link-preserves-link-context",
        ),
        pytest.param(
            [LinkMarker("https://a.com"), _s(LinkMarker("https://b.com"), "abc")],
            [LinkMarker("https://a.com"), Color.NONE, "abc"],
            id="active-link-overrides-appended-links",
        ),
        pytest.param(
            [_s(NO_WRAP_START, "asd", NO_WRAP_END)],
            [NO_WRAP_START, Color.NONE, "asd", NO_WRAP_END],
            id="col-string-with-no-wraps",
        ),
        pytest.param(
            [_s("asd", NO_WRAP_START)],
            [Color.NONE, "asd"],
            id="col-string-with-no-wraps-made-empty",
        ),
        pytest.param(
            [_s(NO_WRAP_START, "asd")],
            [NO_WRAP_START, Color.NONE, "asd", NO_WRAP_END],
            id="col-string-with-unterminated-no-wraps",
        ),
        pytest.param(
            [NO_WRAP_START, _s("asd", "xyz")],
            [NO_WRAP_START, Color.NONE, "asd", "xyz"],
            id="col-string-in-no-wrap",
        ),
        pytest.param(
            [NO_WRAP_START, "x", _s(NO_WRAP_START, "asd", NO_WRAP_END), "y"],
            [NO_WRAP_START, Color.NONE, "x", "asd", "y"],
            id="col-string-with-no-wraps-in-no-wrap",
        ),
    ],
)
def test_extend(text, expected):
    assert _s(text)._parts == expected


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("", [""]),
        ("a", ["a"]),
        ("a\n", ["a", ""]),
        ("a\nb", ["a", "b"]),
        ("a\nb\n", ["a", "b", ""]),
        ("a\n\n", ["a", "", ""]),
        ("\n", ["", ""]),
        ("\n\n", ["", "", ""]),
        ("a\r\nb\rc\vd\v\r\ne", ["a", "b", "c", "d", "e"]),
        ("a\tb  \nc", ["a\tb  ", "c"]),
    ],
)
def test_splitlines(text, expected):
    lines = _s(text).splitlines()
    assert [str(line) for line in lines] == expected


def test_splitlines_keeps_the_newline_that_ended_a_line():
    lines = _s("a\r\nb\vc").splitlines()
    assert [line.explicit_newline for line in lines] == ["\r\n", "\v", ""]


def test_splitlines_preserves_colors():
    lines = _s(Color.FORE_RED, "a\nb").splitlines()
    assert [str(line) for line in lines] == ["a", "b"]
    assert Color.FORE_RED in lines[0]._parts
    # The color carries over to the next line, as it does for a wrapped line.
    assert lines[1].active_color == Color.FORE_RED
    assert lines[1]._parts[0] == Color.FORE_RED


@pytest.mark.parametrize(
    "text",
    [
        "",
        "\n",
        "a",
        "a\n",
        "a\nb",
        "a\n\nb\n",
        "  a\n  b",
        "a\tb  \nc",
        "a\r\nb\rc\vd",
        "word " * 300,
        ("word " * 300 + "\n") * 3,
    ],
)
def test_wrap_without_width_is_splitlines(text):
    wrapped = _s(Color.FORE_RED, text).wrap(None)
    split = _s(Color.FORE_RED, text).splitlines()

    assert [line._parts for line in wrapped] == [line._parts for line in split]
    assert [line.explicit_newline for line in wrapped] == [
        line.explicit_newline for line in split
    ]


def test_wrap_without_width_keeps_indent_and_newline_settings():
    wrapped = _s("a\nb").wrap(None, indent="> ", continuation_indent=". ")
    assert [str(line) for line in wrapped] == ["> a", ". b"]

    wrapped = _s("a\nb").wrap(None, preserve_newlines=False)
    assert [str(line) for line in wrapped] == ["a b"]


@pytest.mark.parametrize(
    ("text", "kwargs", "expect"),
    [
        pytest.param(
            "",
            {},
            [],
            id="empty",
        ),
        pytest.param(
            "foo bar",
            {},
            [Color.NONE, "foo bar"],
            id="simple",
        ),
        pytest.param(
            "`bar`",
            {},
            [NO_WRAP_START, Color.FORE_MAGENTA, "bar", NO_WRAP_END],
            id="code",
        ),
        pytest.param(
            "`--foo` `-10`",
            {},
            [
                NO_WRAP_START,
                Color.FORE_CYAN,
                "--foo",
                NO_WRAP_END,
                Color.NONE,
                " ",
                NO_WRAP_START,
                Color.FORE_MAGENTA,
                "-10",
                NO_WRAP_END,
            ],
            id="code-flags",
        ),
        pytest.param(
            "xx`bar`xx",
            {},
            [
                Color.NONE,
                "xx",
                NO_WRAP_START,
                Color.FORE_MAGENTA,
                "bar",
                NO_WRAP_END,
                Color.NONE,
                "xx",
            ],
            id="code",
        ),
        pytest.param(
            "``b`a```r`s``",
            {},
            [NO_WRAP_START, Color.FORE_MAGENTA, "b`a```r`s", NO_WRAP_END],
            id="code-multiple-backticks",
        ),
        pytest.param(
            "`` bar ``",
            {},
            [NO_WRAP_START, Color.FORE_MAGENTA, "bar", NO_WRAP_END],
            id="code-strip-space",
        ),
        pytest.param(
            "`` `bar` ``",
            {},
            [NO_WRAP_START, Color.FORE_MAGENTA, "`bar`", NO_WRAP_END],
            id="code-strip-space",
        ),
        pytest.param(
            "foo \\`bar\\`",
            {},
            [Color.NONE, "foo ", "`", "bar", "`"],
            id="escape-punct",
        ),
        pytest.param(
            "foo \\nbar\\n",
            {},
            [Color.NONE, "foo \\nbar\\n"],
            id="escape-non-punct",
        ),
        pytest.param(
            "xyz",
            {"default_color": Color.FORE_RED},
            [Color.FORE_RED, "xyz"],
            id="default-color",
        ),
        pytest.param(
            "xyz <c bold>abc <c green>def</c> ghi</c> zxy",
            {"default_color": Color.FORE_RED},
            [
                Color.FORE_RED,
                "xyz ",
                Color.FORE_RED | Color.STYLE_BOLD,
                "abc ",
                Color.FORE_GREEN | Color.STYLE_BOLD,
                "def",
                Color.FORE_RED | Color.STYLE_BOLD,
                " ghi",
                Color.FORE_RED,
                " zxy",
            ],
            id="color-tags",
        ),
        pytest.param(
            "xyz <c bold>abc <c green>def ghi zxy",
            {"default_color": Color.FORE_RED},
            [
                Color.FORE_RED,
                "xyz ",
                Color.FORE_RED | Color.STYLE_BOLD,
                "abc ",
                Color.FORE_GREEN | Color.STYLE_BOLD,
                "def ghi zxy",
            ],
            id="color-tags-unbalanced",
        ),
        pytest.param(
            "a</c>b",
            {"default_color": Color.FORE_RED},
            [Color.FORE_RED, "a", "b"],
            id="color-tags-extra-close",
        ),
    ],
)
def test_colorize(text, kwargs, expect, ctx):
    formatted = yuio.string.colorize(text, ctx=ctx, **kwargs)
    assert formatted._parts == expect


@pytest.mark.parametrize(
    ("text", "expect"),
    [
        pytest.param(
            "",
            "",
            id="empty",
        ),
        pytest.param(
            "foo bar",
            "foo bar",
            id="simple",
        ),
        pytest.param(
            "`bar`",
            "bar",
            id="code",
        ),
        pytest.param(
            "`--foo` `-10`",
            "--foo -10",
            id="code-flags",
        ),
        pytest.param(
            "xxbarxx",
            "xxbarxx",
            id="code",
        ),
        pytest.param(
            "``b`a```r`s``",
            "b`a```r`s",
            id="code-multiple-backticks",
        ),
        pytest.param(
            "`` bar ``",
            "bar",
            id="code-strip-space",
        ),
        pytest.param(
            "`` `bar` ``",
            "`bar`",
            id="code-strip-space",
        ),
        pytest.param(
            "foo \\`bar\\`",
            "foo `bar`",
            id="escape-punct",
        ),
        pytest.param(
            "foo \\nbar\\n",
            "foo \\nbar\\n",
            id="escape-non-punct",
        ),
        pytest.param(
            "xyz",
            "xyz",
            id="default-color",
        ),
        pytest.param(
            "xyz <c bold>abc <c green>def</c> ghi</c> zxy",
            "xyz abc def ghi zxy",
            id="color-tags",
        ),
        pytest.param(
            "xyz <c bold>abc <c green>def ghi zxy",
            "xyz abc def ghi zxy",
            id="color-tags-unbalanced",
        ),
    ],
)
def test_strip_color_tags(text, expect):
    assert yuio.string.strip_color_tags(text) == expect


@pytest.mark.parametrize(
    ("text", "args", "expect"),
    [
        pytest.param(
            [""],
            (),
            [],
            id="empty",
        ),
        pytest.param(
            [Color.NONE, "hello world!"],
            (),
            [Color.NONE, "hello world!"],
            id="no-args",
        ),
        pytest.param(
            [Color.NONE, "hello %%!"],
            (),
            [Color.NONE, "hello ", "%", "!"],
            id="percent-sign",
        ),
        pytest.param(
            ["hello %s %% %s!"],
            (1, 2),
            [Color.NONE, "hello ", "1", " ", "%", " ", "2", "!"],
            id="percent-sign-with-args",
        ),
        pytest.param(
            ["hello %s!"],
            "username",
            [Color.NONE, "hello ", "username", "!"],
            id="str",
        ),
        pytest.param(
            ["hello %r!"],
            "username",
            [Color.NONE, "hello ", "'username'", "!"],
            id="repr",
        ),
        pytest.param(
            ["hello %05.2f!"],
            1.5,
            [Color.NONE, "hello ", "01.50", "!"],
            id="float",
        ),
        pytest.param(
            ["hello %0*.*f!"],
            (5, 2, 1.5),
            [Color.NONE, "hello ", "01.50", "!"],
            id="float-dynamic-precision",
        ),
        pytest.param(
            ["hello %05.2lf!"],
            1.5,
            [Color.NONE, "hello ", "01.50", "!"],
            id="long-float",
        ),
        pytest.param(
            ["hello %s"],
            {"a": "b"},
            [Color.NONE, "hello ", "{", "'a'", ": ", "'b'", "}"],
            id="positional-with-mapping",
        ),
        pytest.param(
            ["hello %(a)s %s!"],
            {"a": "b"},
            [Color.NONE, "hello ", "b", " ", "{", "'a'", ": ", "'b'", "}", "!"],
            id="positional-and-named-with-mapping-str",
        ),
        pytest.param(
            ["hello %(a)s!"],
            {"a": "b"},
            [Color.NONE, "hello ", "b", "!"],
            id="named-str",
        ),
        pytest.param(
            ["hello %(a)d!"],
            {"a": 10},
            [Color.NONE, "hello ", "10", "!"],
            id="named-int",
        ),
        pytest.param(
            ["hello %(a)d %r!"],
            {"a": 10},
            [Color.NONE, "hello ", "10", " ", "{", "'a'", ": ", "10", "}", "!"],
            id="positional-and-named-with-mapping-repr",
        ),
        pytest.param(
            ["%10s"],
            "123",
            [Color.NONE, "       ", "123"],
            id="str-align-right",
        ),
        pytest.param(
            ["%-10s"],
            "123",
            [Color.NONE, "123", "       "],
            id="str-align-left",
        ),
        pytest.param(
            ["%10s"],
            "1234567890",
            [Color.NONE, "1234567890"],
            id="str-align-right-overflow",
        ),
        pytest.param(
            ["%-10s"],
            "1234567890",
            [Color.NONE, "1234567890"],
            id="str-align-left-overflow",
        ),
        pytest.param(
            ["%10.2s"],
            "123",
            [Color.NONE, "        ", "12"],
            id="str-align-left-and-cut",
        ),
        pytest.param(
            ["%-10.2s"],
            "123",
            [Color.NONE, "12", "        "],
            id="str-align-right-and-cut",
        ),
        pytest.param(
            ["%*s"],
            (10, "123"),
            [Color.NONE, "       ", "123"],
            id="str-align-left-dynamic",
        ),
        pytest.param(
            ["%*s"],
            (-10, "123"),
            [Color.NONE, "123", "       "],
            id="str-align-left-dynamic-neg",
        ),
        pytest.param(
            ["%-*s"],
            (-10, "123"),
            [Color.NONE, "123", "       "],
            id="str-align-right-dynamic",
        ),
        pytest.param(
            ["%*.*s"],
            (10, 2, "123"),
            [Color.NONE, "        ", "12"],
            id="str-align-right-dynamic-and-cut-dynamic",
        ),
        pytest.param(
            ["%*.*s"],
            (-10, 2, "123"),
            [Color.NONE, "12", "        "],
            id="str-align-right-dynamic-neg-and-cut-dynamic",
        ),
        pytest.param(
            ["%-*.*s"],
            (-10, 2, "123"),
            [Color.NONE, "12", "        "],
            id="str-align-left-dynamic-neg-and-cut-dynamic",
        ),
        pytest.param(
            ["%.*s"],
            (2, "123"),
            [Color.NONE, "12"],
            id="str-cut-dynamic",
        ),
        pytest.param(
            ["%10s"],
            _s("123"),
            [Color.NONE, "       ", "123"],
            id="str-align-left-col-string",
        ),
        pytest.param(
            ["%-10s"],
            _s("123"),
            [Color.NONE, "123", "       "],
            id="str-align-right-col-string",
        ),
        pytest.param(
            ["%10.2s"],
            _s("123"),
            [Color.NONE, "        ", "12"],
            id="str-align-left-and-cut-col-string",
        ),
        pytest.param(
            ["%-10.2s"],
            _s("123"),
            [Color.NONE, "12", "        "],
            id="str-align-right-and-cut-col-string",
        ),
        pytest.param(
            ["%*s"],
            (10, _s("123")),
            [Color.NONE, "       ", "123"],
            id="str-align-left-dynamic-col-string",
        ),
        pytest.param(
            ["%*s"],
            (-10, _s("123")),
            [Color.NONE, "123", "       "],
            id="str-align-left-dynamic-neg-col-string",
        ),
        pytest.param(
            ["%-*s"],
            (-10, _s("123")),
            [Color.NONE, "123", "       "],
            id="str-align-right-dynamic-col-string",
        ),
        pytest.param(
            ["%*.*s"],
            (10, 2, _s("123")),
            [Color.NONE, "        ", "12"],
            id="str-align-left-dynamic-and-cut-dynamic-col-string",
        ),
        pytest.param(
            ["%*.*s"],
            (-10, 2, _s("123")),
            [Color.NONE, "12", "        "],
            id="str-align-left-dynamic-neg-and-cut-dynamic-col-string",
        ),
        pytest.param(
            ["%-*.*s"],
            (-10, 2, _s("123")),
            [Color.NONE, "12", "        "],
            id="str-align-right-dynamic-neg-and-cut-dynamic-col-string",
        ),
        pytest.param(
            ["%.*s"],
            (2, _s("123")),
            [Color.NONE, "12"],
            id="str-cut-dynamic-col-string",
        ),
        pytest.param(
            ["%.*s"],
            (-2, _s("123")),
            [],
            id="str-cut-dynamic-neg-col-string",
        ),
        pytest.param(
            ["%.5s"],
            _s("123", "456"),
            [Color.NONE, "123", "45"],
            id="str-cut-col-string-multiple-parts",
        ),
        pytest.param(
            ["%.5s"],
            _s("123"),
            [Color.NONE, "123"],
            id="str-cut-col-string",
        ),
        pytest.param(
            ["%.5s"],
            _s("123", "4💥"),
            [Color.NONE, "123", "4", " "],
            id="str-cut-col-string-multiple-parts-wide-overflow",
        ),
        pytest.param(
            ["%.5s"],
            _s("123", "💥6"),
            [Color.NONE, "123", "💥"],
            id="str-cut-col-string-multiple-parts-wide",
        ),
        pytest.param(
            ["%.6r"],
            "1234💥",
            [Color.NONE, "'1234", " "],
            id="str-cut-wide-overflow",
        ),
        pytest.param(
            ["%.6r"],
            "123💥6",
            [Color.NONE, "'123💥"],
            id="str-cut-wide",
        ),
        pytest.param(
            [Color.STYLE_BOLD, "x %s y"],
            _s("foo", Color.FORE_RED, "bar"),
            [
                Color.STYLE_BOLD,
                "x ",
                "foo",
                Color.STYLE_BOLD | Color.FORE_RED,
                "bar",
                Color.STYLE_BOLD,
                " y",
            ],
            id="str-base-color",
        ),
        pytest.param(
            [Color.STYLE_BOLD, "x %.3s y"],
            _s("foo", Color.FORE_RED, "bar"),
            [
                Color.STYLE_BOLD,
                "x ",
                "foo",
                " y",
            ],
            id="str-base-color-cut",
        ),
        pytest.param(
            [Color.STYLE_BOLD, "x %.5s y"],
            _s("foo", Color.FORE_RED, "bar"),
            [
                Color.STYLE_BOLD,
                "x ",
                "foo",
                Color.STYLE_BOLD | Color.FORE_RED,
                "ba",
                Color.STYLE_BOLD,
                " y",
            ],
            id="str-base-color-cut",
        ),
        pytest.param(
            ["%d"],
            (
                yuio.string.WithBaseColor(
                    yuio.string.Printable(10), base_color=Color.FORE_BLUE
                )
            ),
            [Color.FORE_BLUE, "10"],
            id="non-str-format-with-base-color",
        ),
        pytest.param(
            _s(Color.STYLE_BOLD, "%d"),
            (
                yuio.string.WithBaseColor(
                    yuio.string.Printable(10), base_color=Color.FORE_BLUE
                )
            ),
            [Color.FORE_BLUE | Color.STYLE_BOLD, "10"],
            id="non-str-format-with-base-color",
        ),
        pytest.param(
            ["%d"],
            (
                yuio.string.WithBaseColor(
                    yuio.string.WithBaseColor(
                        yuio.string.Printable(10), base_color=Color.FORE_BLUE
                    ),
                    base_color=Color.STYLE_BOLD,
                )
            ),
            [Color.FORE_BLUE | Color.STYLE_BOLD, "10"],
            id="non-str-format-with-base-color-nested",
        ),
        pytest.param(
            ["%d"],
            (
                yuio.string.WithBaseColor(
                    yuio.string.WithBaseColor(
                        yuio.string.Printable(10), base_color=Color.FORE_BLUE
                    ),
                    base_color=Color.FORE_RED,
                )
            ),
            [Color.FORE_BLUE, "10"],
            id="non-str-format-with-base-color-nested",
        ),
    ],
)
def test_string_format(text, args, expect, ctx):
    formatted = _s(text).percent_format(args, ctx=ctx)
    assert formatted._parts == expect


@pytest.mark.parametrize(
    ("text", "args", "exc", "match"),
    [
        ("%-%", (), ValueError, r"unsupported format character '%'"),
        ("%s", (), TypeError, r"not enough arguments for format string"),
        ("%d", (), TypeError, r"not enough arguments for format string"),
        ("%s %s", {}, TypeError, r"not enough arguments for format string"),
        ("%s %d", {}, TypeError, r"not enough arguments for format string"),
        ("%*s", (), TypeError, r"not enough arguments for format string"),
        ("%.*s", (), TypeError, r"not enough arguments for format string"),
        ("%*s", ("a"), TypeError, r"\* wants int"),
        ("%*s", {}, TypeError, r"\* wants int"),
        ("%*.*s", ("a", 10), TypeError, r"\* wants int"),
        ("%*s", ("a", "x"), TypeError, r"\* wants int"),
        ("%.*s", ("a", "x"), TypeError, r"\* wants int"),
        ("%.*s", {}, TypeError, r"\* wants int"),
        ("%(x)s", 10, TypeError, r"format requires a mapping"),
        ("%(x)d", 10, TypeError, r"format requires a mapping"),
        (
            "",
            ("foo",),
            TypeError,
            r"not all arguments converted during string formatting",
        ),
        ("", "foo", TypeError, r"not all arguments converted during string formatting"),
    ],
)
def test_format_error(text, args, exc, match, ctx):
    with pytest.raises(exc, match=match):
        _s(text).percent_format(args, ctx=ctx)


@pytest.mark.parametrize(
    ("text", "width", "kwargs", "expect"),
    [
        pytest.param(
            [],
            15,
            {},
            [
                [],
            ],
            id="empty",
        ),
        pytest.param(
            [""],
            15,
            {},
            [
                [],
            ],
            id="empty",
        ),
        pytest.param(
            ["hello world!"],
            15,
            {},
            [
                [Color.NONE, "hello", " ", "world!"],
            ],
            id="single-part-no-wrap",
        ),
        pytest.param(
            ["hello world! 15"],
            15,
            {},
            [
                [Color.NONE, "hello", " ", "world!", " ", "15"],
            ],
            id="single-part-exact-fit",
        ),
        pytest.param(
            ["hello world! 👻"],
            15,
            {},
            [
                [Color.NONE, "hello", " ", "world!", " ", "👻"],
            ],
            id="single-part-exact-fit-wide-chars",
        ),
        pytest.param(
            ["hello world! this will wrap"],
            15,
            {},
            [
                [Color.NONE, "hello", " ", "world!"],
                [Color.NONE, "this", " ", "will", " ", "wrap"],
            ],
            id="single-part-wrap",
        ),
        pytest.param(
            ["hello world! 👻👻"],
            15,
            {},
            [
                [Color.NONE, "hello", " ", "world!"],
                [Color.NONE, "👻👻"],
            ],
            id="single-part-wrap-wide-chars",
        ),
        pytest.param(
            ["hello", " ", "world!"],
            15,
            {},
            [
                [Color.NONE, "hello", " ", "world!"],
            ],
            id="multi-parts-no-wrap",
        ),
        pytest.param(
            ["hello", " ", "world!", " ", "15"],
            15,
            {},
            [
                [Color.NONE, "hello", " ", "world!", " ", "15"],
            ],
            id="multi-parts-exact-fit",
        ),
        pytest.param(
            ["hello world!", " ", "👻"],
            15,
            {},
            [
                [Color.NONE, "hello", " ", "world!", " ", "👻"],
            ],
            id="multi-parts-exact-fit-wide-chars",
        ),
        pytest.param(
            ["hello", " ", "world!", " ", "this", " ", "will", " ", "wrap"],
            15,
            {},
            [
                [Color.NONE, "hello", " ", "world!"],
                [Color.NONE, "this", " ", "will", " ", "wrap"],
            ],
            id="multi-parts-wrap",
        ),
        pytest.param(
            ["hello", " ", "world!", " ", "👻👻"],
            15,
            {},
            [
                [Color.NONE, "hello", " ", "world!"],
                [Color.NONE, "👻👻"],
            ],
            id="multi-parts-wrap-wide-chars",
        ),
        pytest.param(
            ["wo", "rd wo", "rd"],
            7,
            {},
            [
                [Color.NONE, "wo", "rd", " ", "wo"],
                [Color.NONE, "rd"],
            ],
            id="multi-parts-wrap-at-part-boundary",
        ),
        pytest.param(
            ["wo", "rd wo", "rd"],
            5,
            {},
            [
                [Color.NONE, "wo", "rd"],
                [Color.NONE, "wo", "rd"],
            ],
            id="multi-parts-wrap-in-middle",
        ),
        pytest.param(
            ["this-will-wrap-on-hyphen"],
            15,
            {},
            [
                [Color.NONE, "this-", "will-", "wrap-"],
                [Color.NONE, "on-", "hyphen"],
            ],
            id="single-part-hyphens",
        ),
        pytest.param(
            ["this.will.not.wrap.on.dot.this.is.too.long"],
            15,
            {},
            [
                [Color.NONE, "this.will.not.w"],
                [Color.NONE, "rap.on.dot.this"],
                [Color.NONE, ".is.too.long"],
            ],
            id="single-part-dots",
        ),
        pytest.param(
            ["this.will.not.wrap.on.dot.this.is.too.long"],
            15,
            {"break_long_words": False},
            [
                [Color.NONE, "this.will.not.wrap.on.dot.this.is.too.long"],
            ],
            id="single-part-dots-dont-break-long-words-hide-overflow",
        ),
        pytest.param(
            ["this.will.not.", "wrap.on.hyphen.this.is.too.long"],
            15,
            {},
            [
                [Color.NONE, "this.will.not."],
                [Color.NONE, "wrap.on.hyphen."],
                [Color.NONE, "this.is.too.lon"],
                [Color.NONE, "g"],
            ],
            id="multi-parts-dots",
        ),
        pytest.param(
            ["newlines will\nbe\nhonored!"],
            15,
            {},
            [
                [Color.NONE, "newlines", " ", "will"],
                [Color.NONE, "be"],
                [Color.NONE, "honored!"],
            ],
            id="explicit-newlines-honored",
        ),
        pytest.param(
            ["newlines will\r\nbe\r\nhonored!"],
            15,
            {},
            [
                [Color.NONE, "newlines", " ", "will"],
                [Color.NONE, "be"],
                [Color.NONE, "honored!"],
            ],
            id="explicit-newlines-honored",
        ),
        pytest.param(
            ["newlines will\rbe\rhonored!"],
            15,
            {},
            [
                [Color.NONE, "newlines", " ", "will"],
                [Color.NONE, "be"],
                [Color.NONE, "honored!"],
            ],
            id="explicit-newlines-honored",
        ),
        pytest.param(
            ["newlines will\v\nbe\v\nhonored!"],
            15,
            {},
            [
                [Color.NONE, "newlines", " ", "will"],
                [Color.NONE, "be"],
                [Color.NONE, "honored!"],
            ],
            id="explicit-newlines-honored-vertical-tab-sequence",
        ),
        pytest.param(
            ["newlines will\v\r\nbe\v\r\nhonored!"],
            15,
            {},
            [
                [Color.NONE, "newlines", " ", "will"],
                [Color.NONE, "be"],
                [Color.NONE, "honored!"],
            ],
            id="explicit-newlines-honored-vertical-tab-sequence",
        ),
        pytest.param(
            ["newlines will\v\rbe\v\rhonored!"],
            15,
            {},
            [
                [Color.NONE, "newlines", " ", "will"],
                [Color.NONE, "be"],
                [Color.NONE, "honored!"],
            ],
            id="explicit-newlines-honored-vertical-tab-sequence",
        ),
        pytest.param(
            ["newlines will\vbe\vhonored!"],
            15,
            {},
            [
                [Color.NONE, "newlines", " ", "will"],
                [Color.NONE, "be"],
                [Color.NONE, "honored!"],
            ],
            id="explicit-newlines-honored-vertical-tab-single",
        ),
        pytest.param(
            ["newlines will\n\nbe honored!"],
            15,
            {},
            [
                [Color.NONE, "newlines", " ", "will"],
                [],
                [Color.NONE, "be", " ", "honored!"],
            ],
            id="explicit-newlines-honored-seq-line-breaks",
        ),
        pytest.param(
            ["newlines will\r\n\r\nbe honored!"],
            15,
            {},
            [
                [Color.NONE, "newlines", " ", "will"],
                [],
                [Color.NONE, "be", " ", "honored!"],
            ],
            id="explicit-newlines-honored-seq-line-breaks",
        ),
        pytest.param(
            ["newlines will\r\rbe honored!"],
            15,
            {},
            [
                [Color.NONE, "newlines", " ", "will"],
                [],
                [Color.NONE, "be", " ", "honored!"],
            ],
            id="explicit-newlines-honored-seq-line-breaks",
        ),
        pytest.param(
            ["newlines will\n\rbe honored!"],
            15,
            {},
            [
                [Color.NONE, "newlines", " ", "will"],
                [],
                [Color.NONE, "be", " ", "honored!"],
            ],
            id="explicit-newlines-honored-seq-line-breaks",
        ),
        pytest.param(
            ["newlines will\v\vbe honored!"],
            15,
            {},
            [
                [Color.NONE, "newlines", " ", "will"],
                [],
                [Color.NONE, "be", " ", "honored!"],
            ],
            id="explicit-newlines-honored-seq-line-breaks",
        ),
        pytest.param(
            ["newlines will\v\r\n\v\r\nbe honored!"],
            15,
            {},
            [
                [Color.NONE, "newlines", " ", "will"],
                [],
                [Color.NONE, "be", " ", "honored!"],
            ],
            id="explicit-newlines-honored-seq-line-breaks",
        ),
        pytest.param(
            ["newlines will\v\r\v\rbe honored!"],
            15,
            {},
            [
                [Color.NONE, "newlines", " ", "will"],
                [],
                [Color.NONE, "be", " ", "honored!"],
            ],
            id="explicit-newlines-honored-seq-line-breaks",
        ),
        pytest.param(
            ["newlines will\v\n\rbe honored!"],
            15,
            {},
            [
                [Color.NONE, "newlines", " ", "will"],
                [],
                [Color.NONE, "be", " ", "honored!"],
            ],
            id="explicit-newlines-honored-seq-line-breaks",
        ),
        pytest.param(
            ["break\n"],
            15,
            {},
            [
                [Color.NONE, "break"],
                [],
            ],
            id="explicit-newlines-honored-dangling-newline",
        ),
        pytest.param(
            ["newlines will\nnot be\nhonored!"],
            15,
            {"preserve_newlines": False},
            [
                [Color.NONE, "newlines", " ", "will"],
                [Color.NONE, "not", " ", "be", " ", "honored!"],
            ],
            id="explicit-newlines-not-honored",
        ),
        pytest.param(
            ["newlines will\v\nbe\v\nhonored!"],
            15,
            {"preserve_newlines": False},
            [
                [Color.NONE, "newlines", " ", "will"],
                [Color.NONE, "be"],
                [Color.NONE, "honored!"],
            ],
            id="explicit-newlines-not-honored-but-vertical-tab-creates-break-anyways",
        ),
        pytest.param(
            ["newlines will\v\r\nbe\v\r\nhonored!"],
            15,
            {"preserve_newlines": False},
            [
                [Color.NONE, "newlines", " ", "will"],
                [Color.NONE, "be"],
                [Color.NONE, "honored!"],
            ],
            id="explicit-newlines-not-honored-but-vertical-tab-creates-break-anyways",
        ),
        pytest.param(
            ["hello world!     this will wrap"],
            15,
            {},
            [
                [Color.NONE, "hello", " ", "world!"],
                [Color.NONE, "this", " ", "will", " ", "wrap"],
            ],
            id="multiple-spaces-collapsed-line-boundary",
        ),
        pytest.param(
            ["space before nl    \nis removed"],
            15,
            {},
            [
                [Color.NONE, "space", " ", "before", " ", "nl"],
                [Color.NONE, "is", " ", "removed"],
            ],
            id="multiple-spaces-collapsed-explicit-newline",
        ),
        pytest.param(
            ["space after nl\n    is kept"],
            15,
            {},
            [
                [Color.NONE, "space", " ", "after", " ", "nl"],
                [Color.NONE, "    ", "is", " ", "kept"],
            ],
            id="multiple-spaces-collapsed-explicit-newline-indent",
        ),
        pytest.param(
            ["hello\n\n\n\nworld!\r\n\r\n\r\rthis\n\n\n\n\nwill\n\n\n\n\nwrap"],
            15,
            {"preserve_spaces": False, "preserve_newlines": False},
            [
                [Color.NONE, "hello", " ", "world!"],
                [Color.NONE, "this", " ", "will", " ", "wrap"],
            ],
            id="multiple-spaces-collapsed-newlines-treated-as-spaces",
        ),
        pytest.param(
            ["hello   world!"],
            15,
            {"preserve_spaces": True},
            [
                [Color.NONE, "hello", "   ", "world!"],
            ],
            id="multiple-spaces-preserved",
        ),
        pytest.param(
            ["hello   world!"],
            15,
            {"preserve_spaces": False},
            [
                [Color.NONE, "hello", "   ", "world!"],
            ],
            id="multiple-spaces-preserved-when-no-line-boundary-happened",
        ),
        pytest.param(
            ["a  a a"],
            5,
            {},
            [
                [Color.NONE, "a", "  ", "a"],
                [Color.NONE, "a"],
            ],
            id="multiple-spaces-count-towards-line-width",
        ),
        pytest.param(
            ["Done.  Next step here"],
            20,
            {},
            [
                [Color.NONE, "Done.", "  ", "Next", " ", "step"],
                [Color.NONE, "here"],
            ],
            id="multiple-spaces-count-towards-line-width-long",
        ),
        pytest.param(
            ["hello             world!"],
            15,
            {"preserve_spaces": False},
            [
                [Color.NONE, "hello"],
                [Color.NONE, "world!"],
            ],
            id="multiple-spaces-collapsed-when-line-boundary-happened",
        ),
        pytest.param(
            ["hello     world!"],
            15,
            {"preserve_spaces": True},
            [
                [Color.NONE, "hello", "     "],
                [Color.NONE, "world!"],
            ],
            id="multiple-spaces-preserved-line-boundary",
        ),
        pytest.param(
            ["hello                    world"],
            15,
            {"preserve_spaces": True},
            [
                [Color.NONE, "hello", "          "],
                [Color.NONE, "          ", "world"],
            ],
            id="multiple-spaces-preserved-line-boundary-long",
        ),
        pytest.param(
            ["hello                    world"],
            15,
            {"preserve_spaces": True, "break_long_words": False},
            [
                [Color.NONE, "hello", "          "],
                [Color.NONE, "          ", "world"],
            ],
            id="multiple-spaces-preserved-line-boundary-long-dont-break-long-words",
        ),
        pytest.param(
            ["hello                    longlongworld"],
            15,
            {"preserve_spaces": True, "break_long_words": False},
            [
                [Color.NONE, "hello", "          "],
                [Color.NONE, "          "],
                [Color.NONE, "longlongworld"],
            ],
            id="multiple-spaces-preserved-line-boundary-long",
        ),
        pytest.param(
            ["hello\n\n\n\nworld!\r\n\r\n\r\rthis\n\n\n\n\nwill\n\n\n\n\nwrap"],
            15,
            {"preserve_spaces": True, "preserve_newlines": False},
            [
                [Color.NONE, "hello", " ", " ", " ", " ", "world!"],
                [Color.NONE, " ", " ", " ", " ", "this", " ", " ", " ", " ", " "],
                [Color.NONE, "will", " ", " ", " ", " ", " ", "wrap"],
            ],
            id="multiple-spaces-preserved-newlines-treated-as-spaces",
        ),
        pytest.param(
            [
                Color.FORE_MAGENTA,
                "usage: ",
                Color.NONE,
                Color.NONE,
                "app.py train",
                Color.NONE,
                Color.NONE,
                " ",
                Color.NONE,
                "[",
                Color.FORE_BLUE,
                "-h",
                Color.NONE,
                "]",
                Color.NONE,
                " ",
                Color.NONE,
                "[",
                Color.FORE_BLUE,
                "-v",
                Color.NONE,
                "]",
                Color.NONE,
                " [",
                Color.NONE,
                Color.FORE_BLUE,
                "--force-color",
                Color.NONE,
                " | ",
                Color.NONE,
                Color.FORE_BLUE,
                "--force-no-color",
                Color.NONE,
                "] ",
                Color.NONE,
                "[",
                Color.FORE_BLUE,
                "-o",
                Color.NONE,
                " ",
                Color.FORE_MAGENTA,
                "",
                Color.NONE,
                "{",
                Color.FORE_MAGENTA,
                "path",
                Color.NONE,
                "}",
                Color.FORE_MAGENTA,
                "",
                Color.NONE,
                "]",
                Color.NONE,
                " ",
                Color.NONE,
                Color.FORE_MAGENTA,
                "",
                Color.NONE,
                "<",
                Color.FORE_MAGENTA,
                "data",
                Color.NONE,
                ">",
                Color.FORE_MAGENTA,
                "",
            ],
            100,
            {},
            [
                [
                    Color.FORE_MAGENTA,
                    "usage:",
                    " ",
                    Color.NONE,
                    "app.py",
                    " ",
                    "train",
                    " ",
                    "[",
                    Color.FORE_BLUE,
                    "-h",
                    Color.NONE,
                    "]",
                    " ",
                    "[",
                    Color.FORE_BLUE,
                    "-v",
                    Color.NONE,
                    "]",
                    " ",
                    "[",
                    Color.FORE_BLUE,
                    "--force-",
                    "color",
                    Color.NONE,
                    " ",
                    "|",
                    " ",
                    Color.FORE_BLUE,
                    "--force-",
                    "no-",
                    "color",
                    Color.NONE,
                    "]",
                    " ",
                    "[",
                    Color.FORE_BLUE,
                    "-o",
                    Color.NONE,
                    " ",
                    "{",
                    Color.FORE_MAGENTA,
                    "path",
                    Color.NONE,
                    "}",
                    "]",
                    " ",
                    "<",
                    Color.FORE_MAGENTA,
                    "data",
                    Color.NONE,
                    ">",
                ]
            ],
            id="colors",
        ),
        pytest.param(
            [
                Color.FORE_MAGENTA,
                "usage: ",
                Color.NONE,
                Color.NONE,
                "app.py train",
                Color.NONE,
                Color.NONE,
                " ",
                Color.NONE,
                "[",
                Color.FORE_BLUE,
                "-h",
                Color.NONE,
                "]",
                Color.NONE,
                " ",
                Color.NONE,
                "[",
                Color.FORE_BLUE,
                "-v",
                Color.NONE,
                "]",
                Color.NONE,
                " [",
                Color.NONE,
                Color.FORE_BLUE,
                "--force-color",
                Color.NONE,
                " | ",
                Color.NONE,
                Color.FORE_BLUE,
                "--force-no-color",
                Color.NONE,
                "] ",
                Color.NONE,
                "[",
                Color.FORE_BLUE,
                "-o",
                Color.NONE,
                " ",
                Color.FORE_MAGENTA,
                "",
                Color.NONE,
                "{",
                Color.FORE_MAGENTA,
                "path",
                Color.NONE,
                "}",
                Color.FORE_MAGENTA,
                "",
                Color.NONE,
                "]",
                Color.NONE,
                " ",
                Color.NONE,
                Color.FORE_MAGENTA,
                "",
                Color.NONE,
                "<",
                Color.FORE_MAGENTA,
                "data",
                Color.NONE,
                ">",
                Color.FORE_MAGENTA,
                "",
            ],
            15,
            {},
            [
                [
                    Color.FORE_MAGENTA,
                    "usage:",
                    " ",
                    Color.NONE,
                    "app.py",
                ],
                [
                    Color.NONE,
                    "train",
                    " ",
                    "[",
                    Color.FORE_BLUE,
                    "-h",
                    Color.NONE,
                    "]",
                    " ",
                    "[",
                    Color.FORE_BLUE,
                    "-v",
                    Color.NONE,
                    "]",
                ],
                [
                    Color.NONE,
                    "[",
                    Color.FORE_BLUE,
                    "--force-",
                    "color",
                ],
                [
                    Color.NONE,
                    "|",
                    " ",
                    Color.FORE_BLUE,
                    "--force-",
                    "no-",
                ],
                [
                    Color.FORE_BLUE,
                    "color",
                    Color.NONE,
                    "]",
                    " ",
                    "[",
                    Color.FORE_BLUE,
                    "-o",
                    Color.NONE,
                    " ",
                    "{",
                ],
                [
                    Color.FORE_MAGENTA,
                    "path",
                    Color.NONE,
                    "}",
                    "]",
                    " ",
                    "<",
                    Color.FORE_MAGENTA,
                    "data",
                    Color.NONE,
                    ">",
                ],
            ],
            id="colors-wrap",
        ),
        pytest.param(
            [Color.FORE_RED, NO_WRAP_START, "foo bar baz"],
            15,
            {},
            [
                [Color.FORE_RED, "foo bar baz"],
            ],
            id="no-wrap-simple",
        ),
        pytest.param(
            [Color.FORE_RED, NO_WRAP_START, "foo\nbar"],
            5,
            {},
            [
                [Color.FORE_RED, "foo"],
                [Color.FORE_RED, "bar"],
            ],
            id="no-wrap-newline",
        ),
        pytest.param(
            [Color.FORE_RED, NO_WRAP_START, "foo\nbar"],
            5,
            {"preserve_newlines": False},
            [
                [Color.FORE_RED, "foo"],
                [Color.FORE_RED, "bar"],
            ],
            id="no-wrap-newline-preserved",
        ),
        pytest.param(
            [Color.FORE_RED, NO_WRAP_START, "foo     baz"],
            15,
            {},
            [
                [Color.FORE_RED, "foo     baz"],
            ],
            id="no-wrap-preserve-spaces",
        ),
        pytest.param(
            [Color.FORE_RED, NO_WRAP_START, "foo", "     ", "baz"],
            15,
            {},
            [
                [Color.FORE_RED, "foo", "     ", "baz"],
            ],
            id="no-wrap-preserve-spaces-multi-parts",
        ),
        pytest.param(
            [Color.FORE_RED, NO_WRAP_START, "foo bar baz"],
            7,
            {},
            [
                [Color.FORE_RED, "foo bar baz"],
            ],
            id="no-wrap-long",
        ),
        pytest.param(
            [Color.FORE_RED, NO_WRAP_START, "foo", " ", "bar", " ", "baz"],
            7,
            {},
            [
                [Color.FORE_RED, "foo", " ", "bar", " ", "baz"],
            ],
            id="no-wrap-long-multi-parts",
        ),
        pytest.param(
            [Color.FORE_RED, "xxx", NO_WRAP_START, "foo", " ", "bar", " ", "baz"],
            7,
            {},
            [
                [Color.FORE_RED, "xxx"],
                [Color.FORE_RED, "foo", " ", "bar", " ", "baz"],
            ],
            id="no-wrap-break-before",
        ),
        pytest.param(
            [
                Color.FORE_RED,
                "xxx",
                "yyy",
                NO_WRAP_START,
                "foo",
                " ",
                "bar",
                " ",
                "baz",
            ],
            7,
            {},
            [
                [Color.FORE_RED, "xxx", "yyy"],
                [Color.FORE_RED, "foo", " ", "bar", " ", "baz"],
            ],
            id="no-wrap-break-before",
        ),
        pytest.param(
            [Color.FORE_RED, "xxx", "yyy", NO_WRAP_START, "   "],
            7,
            {},
            [
                [Color.FORE_RED, "xxx", "yyy"],
                [Color.FORE_RED, "   "],
            ],
            id="no-wrap-break-before",
        ),
        pytest.param(
            [Color.FORE_RED, "xxx ", NO_WRAP_START, "foo", " ", "bar", " ", "baz"],
            7,
            {},
            [
                [Color.FORE_RED, "xxx"],
                [Color.FORE_RED, "foo", " ", "bar", " ", "baz"],
            ],
            id="no-wrap-break-before",
        ),
        pytest.param(
            [
                Color.FORE_RED,
                NO_WRAP_START,
                "xxx ",
                NO_WRAP_END,
                NO_WRAP_START,
                "foo",
                " ",
                "bar",
                " ",
                "baz",
            ],
            7,
            {},
            [
                [Color.FORE_RED, "xxx "],
                [Color.FORE_RED, "foo", " ", "bar", " ", "baz"],
            ],
            id="no-wrap-break-before",
        ),
        pytest.param(
            [
                Color.FORE_RED,
                NO_WRAP_START,
                " ",
                NO_WRAP_END,
                NO_WRAP_START,
                "foo",
                " ",
                "bar",
                " ",
                "baz",
            ],
            7,
            {},
            [
                [Color.FORE_RED, " "],
                [Color.FORE_RED, "foo", " ", "bar", " ", "baz"],
            ],
            id="no-wrap-break-before",
        ),
        pytest.param(
            [
                Color.FORE_RED,
                "xxx",
                NO_WRAP_START,
                " ",
                NO_WRAP_END,
                NO_WRAP_START,
                "foo",
                " ",
                "bar",
                " ",
                "baz",
            ],
            7,
            {},
            [
                [Color.FORE_RED, "xxx", " "],
                [Color.FORE_RED, "foo", " ", "bar", " ", "baz"],
            ],
            id="no-wrap-break-before",
        ),
        pytest.param(
            [Color.FORE_RED, Esc(" "), NO_WRAP_START, "foo", " ", "bar", " ", "baz"],
            7,
            {},
            [
                [Color.FORE_RED, " "],
                [Color.FORE_RED, "foo", " ", "bar", " ", "baz"],
            ],
            id="no-wrap-break-before",
        ),
        pytest.param(
            [
                Color.FORE_RED,
                "xxx",
                Esc(" "),
                NO_WRAP_START,
                "foo",
                " ",
                "bar",
                " ",
                "baz",
            ],
            7,
            {},
            [
                [Color.FORE_RED, "xxx", " "],
                [Color.FORE_RED, "foo", " ", "bar", " ", "baz"],
            ],
            id="no-wrap-break-before",
        ),
        pytest.param(
            [
                Color.FORE_RED,
                NO_WRAP_START,
                "foo",
                " ",
                Color.FORE_GREEN,
                "bar",
                " ",
                "baz",
                NO_WRAP_END,
                "xxx",
            ],
            7,
            {},
            [
                [Color.FORE_RED, "foo", " ", Color.FORE_GREEN, "bar", " ", "baz"],
                [Color.FORE_GREEN, "xxx"],
            ],
            id="no-wrap-break-after",
        ),
        pytest.param(
            [Color.FORE_RED, NO_WRAP_START, "foo bar baz"],
            7,
            {"break_long_nowrap_words": True},
            [
                [Color.FORE_RED, "foo bar"],
                [Color.FORE_RED, " baz"],
            ],
            id="no-wrap-break-long",
        ),
        pytest.param(
            [Color.FORE_RED, NO_WRAP_START, "foo", " ", "bar baz"],
            7,
            {"break_long_nowrap_words": True},
            [
                [Color.FORE_RED, "foo", " ", "bar"],
                [Color.FORE_RED, " baz"],
            ],
            id="no-wrap-break-long-multi-parts",
        ),
        pytest.param(
            [Color.FORE_RED, "xxx", NO_WRAP_START, "foo", " ", "bar"],
            7,
            {"break_long_nowrap_words": True},
            [
                [Color.FORE_RED, "xxx"],
                [Color.FORE_RED, "foo", " ", "bar"],
            ],
            id="no-wrap-break-long-multi-parts",
        ),
        pytest.param(
            [Color.FORE_RED, "xxx", NO_WRAP_START, "foo", " ", "bar", " baz"],
            7,
            {"break_long_nowrap_words": True},
            [
                [Color.FORE_RED, "xxx"],
                [Color.FORE_RED, "foo", " ", "bar"],
                [Color.FORE_RED, " baz"],
            ],
            id="no-wrap-break-long-multi-parts",
        ),
        pytest.param(
            [LinkMarker("https://a.com"), "hello world"],
            15,
            {},
            [
                [LinkMarker("https://a.com"), Color.NONE, "hello", " ", "world"],
            ],
            id="link-no-wrap",
        ),
        pytest.param(
            [LinkMarker("https://a.com"), "this will wrap and keep link"],
            15,
            {},
            [
                [
                    LinkMarker("https://a.com"),
                    Color.NONE,
                    "this",
                    " ",
                    "will",
                    " ",
                    "wrap",
                ],
                [
                    LinkMarker("https://a.com"),
                    Color.NONE,
                    "and",
                    " ",
                    "keep",
                    " ",
                    "link",
                ],
            ],
            id="link-wrap",
        ),
        pytest.param(
            [LinkMarker("https://a.com"), "link wrap indent"],
            10,
            {"continuation_indent": "  "},
            [
                [
                    LinkMarker("https://a.com"),
                    Color.NONE,
                    "link",
                    " ",
                    "wrap",
                ],
                [
                    NO_WRAP_START,
                    Color.NONE,
                    "  ",
                    NO_WRAP_END,
                    LinkMarker("https://a.com"),
                    "indent",
                ],
            ],
            id="link-wrap-indent-isolation",
        ),
        pytest.param(
            [Esc("xxx")],
            7,
            {},
            [
                [Color.NONE, "xxx"],
            ],
            id="esc",
        ),
        pytest.param(
            [Esc("a\nb")],
            7,
            {},
            [
                [Color.NONE, "a b"],
            ],
            id="esc-newline",
        ),
        pytest.param(
            [Esc("xxx xxx xxx")],
            7,
            {},
            [
                [Color.NONE, "xxx xxx xxx"],
            ],
            id="esc-long",
        ),
        pytest.param(
            ["yyy", Esc("xxx xxx xxx"), "zzz"],
            7,
            {},
            [
                [Color.NONE, "yyy"],
                [Color.NONE, "xxx xxx xxx"],
                [Color.NONE, "zzz"],
            ],
            id="esc-long-wrap",
        ),
        pytest.param(
            ["yyy", Esc("          "), "zzz"],
            7,
            {},
            [
                [Color.NONE, "yyy"],
                [Color.NONE, "          "],
                [Color.NONE, "zzz"],
            ],
            id="esc-long-space",
        ),
        pytest.param(
            [Esc("xxx xxx xxx")],
            7,
            {"preserve_spaces": True},
            [
                [Color.NONE, "xxx xxx xxx"],
            ],
            id="esc-long-preserve-spaces",
        ),
        pytest.param(
            ["yyy", Esc("xxx xxx xxx"), "zzz"],
            7,
            {"preserve_spaces": True},
            [
                [Color.NONE, "yyy"],
                [Color.NONE, "xxx xxx xxx"],
                [Color.NONE, "zzz"],
            ],
            id="esc-long-wrap-preserve-spaces",
        ),
        pytest.param(
            ["yyy", Esc("          "), "zzz"],
            7,
            {"preserve_spaces": True},
            [
                [Color.NONE, "yyy"],
                [Color.NONE, "          "],
                [Color.NONE, "zzz"],
            ],
            id="esc-long-space-preserve-spaces",
        ),
        pytest.param(
            [Esc("xxx xxx xxx")],
            7,
            {"break_long_nowrap_words": True},
            [
                [Color.NONE, "xxx xxx xxx"],
            ],
            id="esc-long-break-long-nowrap-words",
        ),
        pytest.param(
            ["yyy", Esc("xxx xxx xxx"), "zzz"],
            7,
            {"break_long_nowrap_words": True},
            [
                [Color.NONE, "yyy"],
                [Color.NONE, "xxx xxx xxx"],
                [Color.NONE, "zzz"],
            ],
            id="esc-long-wrap-break-long-nowrap-words",
        ),
        pytest.param(
            ["yyy", Esc("          "), "zzz"],
            7,
            {"break_long_nowrap_words": True},
            [
                [Color.NONE, "yyy"],
                [Color.NONE, "          "],
                [Color.NONE, "zzz"],
            ],
            id="esc-long-space-break-long-nowrap-words",
        ),
        pytest.param(
            [Esc("xxx xxx xxx")],
            7,
            {"break_long_nowrap_words": True, "preserve_spaces": True},
            [
                [Color.NONE, "xxx xxx xxx"],
            ],
            id="esc-long-break-long-nowrap-words-preserve-spaces",
        ),
        pytest.param(
            ["yyy", Esc("xxx xxx xxx"), "zzz"],
            7,
            {"break_long_nowrap_words": True, "preserve_spaces": True},
            [
                [Color.NONE, "yyy"],
                [Color.NONE, "xxx xxx xxx"],
                [Color.NONE, "zzz"],
            ],
            id="esc-long-wrap-break-long-nowrap-words-preserve-spaces",
        ),
        pytest.param(
            ["yyy", Esc("          "), "zzz"],
            7,
            {"break_long_nowrap_words": True, "preserve_spaces": True},
            [
                [Color.NONE, "yyy"],
                [Color.NONE, "          "],
                [Color.NONE, "zzz"],
            ],
            id="esc-long-space-break-long-nowrap-words-preserve-spaces",
        ),
        pytest.param(
            [NO_WRAP_START, Esc("xxx")],
            7,
            {},
            [
                [Color.NONE, "xxx"],
            ],
            id="esc-nowrap",
        ),
        pytest.param(
            [NO_WRAP_START, Esc("xxx xxx xxx")],
            7,
            {},
            [
                [Color.NONE, "xxx xxx xxx"],
            ],
            id="esc-long-nowrap",
        ),
        pytest.param(
            [NO_WRAP_START, "yyy", Esc("xxx xxx xxx"), "zzz"],
            7,
            {},
            [
                [Color.NONE, "yyy", "xxx xxx xxx", "zzz"],
            ],
            id="esc-long-wrap-nowrap",
        ),
        pytest.param(
            [NO_WRAP_START, "yyy", Esc("          "), "zzz"],
            7,
            {},
            [
                [Color.NONE, "yyy", "          ", "zzz"],
            ],
            id="esc-long-space-nowrap",
        ),
        pytest.param(
            [NO_WRAP_START, Esc("xxx")],
            7,
            {"break_long_nowrap_words": True},
            [
                [Color.NONE, "xxx"],
            ],
            id="esc-nowrap-break-long-nowrap-words",
        ),
        pytest.param(
            [NO_WRAP_START, Esc("xxx xxx xxx")],
            7,
            {"break_long_nowrap_words": True},
            [
                [Color.NONE, "xxx xxx xxx"],
            ],
            id="esc-long-nowrap-break-long-nowrap-words",
        ),
        pytest.param(
            [NO_WRAP_START, "yyy", Esc("xxx xxx xxx"), "zzz"],
            7,
            {"break_long_nowrap_words": True},
            [
                [Color.NONE, "yyy"],
                [Color.NONE, "xxx xxx xxx"],
                [Color.NONE, "zzz"],
            ],
            id="esc-long-wrap-nowrap-break-long-nowrap-words",
        ),
        pytest.param(
            [NO_WRAP_START, "yyy", Esc("          "), "zzz"],
            7,
            {"break_long_nowrap_words": True},
            [
                [Color.NONE, "yyy"],
                [Color.NONE, "          "],
                [Color.NONE, "zzz"],
            ],
            id="esc-long-space-nowrap-break-long-nowrap-words",
        ),
        pytest.param(
            ["single string"],
            100,
            {"indent": ">>"},
            [
                [
                    NO_WRAP_START,
                    Color.NONE,
                    ">>",
                    NO_WRAP_END,
                    "single",
                    " ",
                    "string",
                ],
            ],
            id="first-line-indent",
        ),
        pytest.param(
            ["single string"],
            100,
            {"continuation_indent": ">>"},
            [
                [Color.NONE, "single", " ", "string"],
            ],
            id="continuation-indent",
        ),
        pytest.param(
            ["single string"],
            13,
            {"indent": ">>", "continuation_indent": ".."},
            [
                [NO_WRAP_START, Color.NONE, ">>", NO_WRAP_END, "single"],
                [NO_WRAP_START, Color.NONE, "..", NO_WRAP_END, "string"],
            ],
            id="indent",
        ),
        pytest.param(
            ["single string"],
            13,
            {"indent": 2, "continuation_indent": 3},
            [
                [NO_WRAP_START, Color.NONE, "  ", NO_WRAP_END, "single"],
                [NO_WRAP_START, Color.NONE, "   ", NO_WRAP_END, "string"],
            ],
            id="indent-int",
        ),
        pytest.param(
            ["foo bar baz"],
            8,
            {"indent": ">>>", "continuation_indent": "|"},
            [
                [NO_WRAP_START, Color.NONE, ">>>", NO_WRAP_END, "foo"],
                [NO_WRAP_START, Color.NONE, "|", NO_WRAP_END, "bar", " ", "baz"],
            ],
            id="indent-different-widths",
        ),
        pytest.param(
            ["word werywerylongunbreakableword"],
            8,
            {"indent": ">>", "continuation_indent": ".."},
            [
                [NO_WRAP_START, Color.NONE, ">>", NO_WRAP_END, "word"],
                [NO_WRAP_START, Color.NONE, "..", NO_WRAP_END, "werywe"],
                [NO_WRAP_START, Color.NONE, "..", NO_WRAP_END, "rylong"],
                [NO_WRAP_START, Color.NONE, "..", NO_WRAP_END, "unbrea"],
                [NO_WRAP_START, Color.NONE, "..", NO_WRAP_END, "kablew"],
                [NO_WRAP_START, Color.NONE, "..", NO_WRAP_END, "ord"],
            ],
            id="indent-break-long-words",
        ),
        pytest.param(
            ["werywerylongunbreakableword"],
            8,
            {"indent": ">>>", "continuation_indent": "."},
            [
                [NO_WRAP_START, Color.NONE, ">>>", NO_WRAP_END, "weryw"],
                [NO_WRAP_START, Color.NONE, ".", NO_WRAP_END, "erylong"],
                [NO_WRAP_START, Color.NONE, ".", NO_WRAP_END, "unbreak"],
                [NO_WRAP_START, Color.NONE, ".", NO_WRAP_END, "ablewor"],
                [NO_WRAP_START, Color.NONE, ".", NO_WRAP_END, "d"],
            ],
            id="indent-different-widths-break-long-words",
        ),
        pytest.param(
            ["single string", "\nnext string"],
            13,
            {"indent": ">>", "continuation_indent": ".."},
            [
                [NO_WRAP_START, Color.NONE, ">>", NO_WRAP_END, "single"],
                [NO_WRAP_START, Color.NONE, "..", NO_WRAP_END, "string"],
                [NO_WRAP_START, Color.NONE, "..", NO_WRAP_END, "next", " ", "string"],
            ],
            id="indent-explicit-newline",
        ),
        pytest.param(
            ["a\n\nb"],
            13,
            {"indent": ">>", "continuation_indent": ".."},
            [
                [NO_WRAP_START, Color.NONE, ">>", NO_WRAP_END, "a"],
                [NO_WRAP_START, Color.NONE, "..", NO_WRAP_END],
                [NO_WRAP_START, Color.NONE, "..", NO_WRAP_END, "b"],
            ],
            id="indent-explicit-newline-empty",
        ),
        pytest.param(
            ["a\n"],
            13,
            {"indent": ">>", "continuation_indent": ".."},
            [
                [NO_WRAP_START, Color.NONE, ">>", NO_WRAP_END, "a"],
                [NO_WRAP_START, Color.NONE, "..", NO_WRAP_END],
            ],
            id="indent-explicit-newline-empty",
        ),
        pytest.param(
            ["\na"],
            13,
            {"indent": ">>", "continuation_indent": ".."},
            [
                [NO_WRAP_START, Color.NONE, ">>", NO_WRAP_END],
                [NO_WRAP_START, Color.NONE, "..", NO_WRAP_END, "a"],
            ],
            id="indent-explicit-newline-empty",
        ),
        pytest.param(
            ["\nwerywerylongunbreakableword"],
            13,
            {"indent": ">>", "continuation_indent": ".."},
            [
                [NO_WRAP_START, Color.NONE, ">>", NO_WRAP_END],
                [NO_WRAP_START, Color.NONE, "..", NO_WRAP_END, "werywerylon"],
                [NO_WRAP_START, Color.NONE, "..", NO_WRAP_END, "gunbreakabl"],
                [NO_WRAP_START, Color.NONE, "..", NO_WRAP_END, "eword"],
            ],
            id="indent-explicit-newline-empty",
        ),
        pytest.param(
            [Color.FORE_BLUE, "single string"],
            13,
            {
                "indent": _s(Color.FORE_MAGENTA, ">>"),
                "continuation_indent": _s(Color.FORE_BLUE, ".."),
            },
            [
                [
                    NO_WRAP_START,
                    Color.FORE_MAGENTA,
                    ">>",
                    NO_WRAP_END,
                    Color.FORE_BLUE,
                    "single",
                ],
                [
                    NO_WRAP_START,
                    Color.FORE_BLUE,
                    "..",
                    NO_WRAP_END,
                    "string",
                ],
            ],
            id="indent-colors",
        ),
        pytest.param(
            ["this.will.not.wrap.on.dot.this.is.too.long"],
            15,
            {"break_long_words": False, "overflow": ""},
            [
                [Color.NONE, "this.will.not.w"],
            ],
            id="ellipsis-long-word-empty",
        ),
        pytest.param(
            ["this.will.not.wrap.on.dot.this.is.too.long"],
            15,
            {"break_long_words": False, "overflow": "…"},
            [
                [Color.NONE, "this.will.not.…"],
            ],
            id="ellipsis-long-word",
        ),
        pytest.param(
            ["this.will.not.wrap.on.dot.this.is.too.long"],
            15,
            {"overflow": ""},
            [
                [Color.NONE, "this.will.not.w"],
                [Color.NONE, "rap.on.dot.this"],
                [Color.NONE, ".is.too.long"],
            ],
            id="ellipsis-long-word-break",
        ),
        pytest.param(
            ["some.very.long.word some.very.long.word"],
            15,
            {"break_long_words": False, "overflow": "…"},
            [
                [Color.NONE, "some.very.long…"],
                [Color.NONE, "some.very.long…"],
            ],
            id="ellipsis-long-word-consecutive-words",
        ),
        pytest.param(
            [Esc("some-long-esc-word")],
            7,
            {"break_long_words": False, "overflow": ""},
            [
                [],
            ],
            id="ellipsis-esc",
        ),
        pytest.param(
            [Esc("some-long-esc-word")],
            7,
            {"break_long_words": False, "overflow": "…"},
            [
                [Color.NONE, "…"],
            ],
            id="ellipsis-esc",
        ),
        pytest.param(
            ["word", Esc("some-long-esc-word")],
            7,
            {"break_long_words": False, "overflow": ""},
            [
                [Color.NONE, "word"],
            ],
            id="ellipsis-esc",
        ),
        pytest.param(
            ["word", Esc("some-long-esc-word")],
            7,
            {"break_long_words": False, "overflow": "…"},
            [
                [Color.NONE, "word", "…"],
            ],
            id="ellipsis-esc",
        ),
        pytest.param(
            ["word", Esc("some-long-esc-word"), Esc("some-long-esc-word")],
            7,
            {"break_long_words": False, "overflow": "…"},
            [
                [Color.NONE, "word", "…"],
            ],
            id="ellipsis-esc",
        ),
        pytest.param(
            ["word", Esc("some-long-esc-word"), Esc("some-long-esc-word"), "12"],
            7,
            {"break_long_words": False, "overflow": "…"},
            [
                [Color.NONE, "word", "…", "12"],
            ],
            id="ellipsis-esc",
        ),
        pytest.param(
            ["word\n", Esc("some-long-esc-word"), Esc("some-long-esc-word")],
            7,
            {"break_long_words": False, "overflow": "…"},
            [
                [Color.NONE, "word"],
                [Color.NONE, "…"],
            ],
            id="ellipsis-esc",
        ),
        pytest.param(
            ["word", Esc("some-long-esc-word"), "\n", Esc("some-long-esc-word")],
            7,
            {"break_long_words": False, "overflow": "…"},
            [
                [Color.NONE, "word", "…"],
                [Color.NONE, "…"],
            ],
            id="ellipsis-esc",
        ),
        pytest.param(
            [
                "word",
                Esc("some-long-esc-word"),
                "\n",
                Esc("some-long-esc-word"),
                "123",
                Esc("some-long-esc-word"),
            ],
            7,
            {"break_long_words": False, "overflow": "…"},
            [
                [Color.NONE, "word", "…"],
                [Color.NONE, "…", "123", "…"],
            ],
            id="ellipsis-esc",
        ),
        pytest.param(
            [
                "word",
                Esc("some-long-esc-word"),
                "\n",
                Esc("some-long-esc-word"),
                "123",
                Esc("esc-esc"),
            ],
            7,
            {"break_long_words": False, "overflow": "…"},
            [
                [Color.NONE, "word", "…"],
                [Color.NONE, "…", "123"],
                [Color.NONE, "esc-esc"],
            ],
            id="ellipsis-esc",
        ),
        pytest.param(
            ["1234567", Esc("some-long-esc-word")],
            7,
            {"break_long_words": False, "overflow": "…"},
            [[Color.NONE, "1234567"], [Color.NONE, "…"]],
            id="ellipsis-esc",
        ),
        pytest.param(
            ["1234567", Esc("some-long-esc-word"), Esc("some-long-esc-word-2")],
            7,
            {"break_long_words": False, "overflow": "…"},
            [
                [Color.NONE, "1234567"],
                [Color.NONE, "…"],
            ],
            id="ellipsis-esc",
        ),
        pytest.param(
            ["1234567", Esc("some-long-esc-word"), "long_word_2"],
            7,
            {"break_long_words": False, "overflow": "…"},
            [[Color.NONE, "1234567"], [Color.NONE, "…"], [Color.NONE, "long_w…"]],
            id="ellipsis-esc",
        ),
        pytest.param(
            ["word", Esc("some-long-esc-word"), "    x"],
            10,
            {"break_long_words": False, "overflow": "…"},
            [
                [Color.NONE, "word", "…", "    ", "x"],
            ],
            id="ellipsis-esc-indent",
        ),
        pytest.param(
            [NO_WRAP_START, "some long word"],
            7,
            {"overflow": ""},
            [
                [Color.NONE, "some lo"],
            ],
            id="no-wrap-ellipsis",
        ),
        pytest.param(
            [NO_WRAP_START, "some long word"],
            7,
            {"overflow": "~"},
            [
                [Color.NONE, "some l~"],
            ],
            id="no-wrap-ellipsis",
        ),
        pytest.param(
            ["word"],
            0,
            {},
            [
                [Color.NONE, "w"],
                [Color.NONE, "o"],
                [Color.NONE, "r"],
                [Color.NONE, "d"],
            ],
            id="not-enough-space",
        ),
        pytest.param(
            ["word"],
            0,
            {"overflow": ""},
            [[], [], [], []],
            id="not-enough-space-overflow",
        ),
        pytest.param(
            ["word"],
            0,
            {"overflow": "~"},
            [[]],
            id="not-enough-space-overflow-2",
        ),
    ],
)
def test_wrap(text, width, kwargs, expect):
    wrapped = _s(text).wrap(width, **kwargs)
    raw = [line._parts for line in wrapped]
    assert raw == expect


# No line here can exceed the width. No indent is passed, and breaking is
# enabled for both normal and no-wrap words, leaving `Esc` chunks as the only
# unbreakable words. The widest character and the only `Esc` chunk are two
# cells, matching the smallest width tested. The marker is one code point and
# one cell, and the corpus has no combining marks or other zero-width code
# points, so replacing a trailing character with it always frees at least the
# cell it costs.
@pytest.mark.parametrize("width", [2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 15, 20])
@pytest.mark.parametrize(
    "kwargs",
    [
        pytest.param({}, id="defaults"),
        pytest.param({"preserve_spaces": True}, id="preserve-spaces"),
        pytest.param({"preserve_newlines": False}, id="no-newlines"),
        pytest.param(
            {"preserve_spaces": True, "preserve_newlines": False},
            id="preserve-spaces-no-newlines",
        ),
        pytest.param({"overflow": "~"}, id="overflow"),
        pytest.param(
            {"preserve_spaces": True, "overflow": "~"}, id="preserve-spaces-overflow"
        ),
    ],
)
@pytest.mark.parametrize(
    "text",
    [
        pytest.param(["a  a a"], id="short-words"),
        pytest.param(["Done.  Next step here"], id="sentence"),
        pytest.param(["hello   world!  and  more"], id="space-runs"),
        pytest.param(["hello             world!"], id="long-space-run"),
        pytest.param(["  indented  first  line"], id="leading-spaces"),
        pytest.param(
            ["line one\n   indented  second  line"], id="indent-after-newline"
        ),
        pytest.param(["tabs\t\there  and\tspaces"], id="tabs"),
        pytest.param(["trailing  spaces   "], id="trailing-spaces"),
        pytest.param(["hard\vbreak  after  spaces"], id="vertical-tab"),
        pytest.param(
            [Color.FORE_RED, "red  words", Color.NONE, "  plain  words"], id="colors"
        ),
        pytest.param(
            [
                "link  ",
                LinkMarker("https://example.com"),
                "text  here",
                LinkMarker(None),
            ],
            id="links",
        ),
        pytest.param(
            [NO_WRAP_START, "no  wrap  region", NO_WRAP_END, "  tail  words"],
            id="no-wrap",
        ),
        pytest.param(["esc  ", Esc("<>"), "  after  esc"], id="esc"),
        pytest.param(["日本  語  text"], id="wide-characters"),
    ],
)
def test_wrap_never_exceeds_width(text, width, kwargs):
    wrapped = _s(text).wrap(width, break_long_nowrap_words=True, **kwargs)
    for line in wrapped:
        assert line.width <= width, f"{str(line)!r} is wider than {width}"


class _LineBudgetExceeded(BaseException):
    # Not an `Exception`: rendering catches those and turns them into an error
    # string, which would swallow the cap.
    pass


@pytest.fixture
def line_budget(monkeypatch):
    """
    Cap how many lines may be emitted across all wraps in this test.

    A layout that fails to terminate emits one line per pass, so the cap turns
    an unbounded allocation into a test failure.

    """

    def install(budget: int, /):
        flush = yuio.string._TextWrapper._flush_line
        emitted = 0

        def bounded_flush(self, *args, **kwargs):
            nonlocal emitted
            emitted += 1
            if emitted > budget:
                raise _LineBudgetExceeded(f"wrap emitted more than {budget} lines")
            return flush(self, *args, **kwargs)

        monkeypatch.setattr(yuio.string._TextWrapper, "_flush_line", bounded_flush)

    return install


def _render_errors(caplog: pytest.LogCaptureFixture) -> list[str]:
    # `ReprContext` catches rendering errors and returns them as the rendered
    # string, so a log record is the only other sign that rendering failed.
    return [
        record.getMessage()
        for record in caplog.records
        if record.levelno >= logging.ERROR
    ]


def test_wrap_lays_out_one_character_per_line_at_a_negative_width(line_budget):
    line_budget(32)

    wrapped = _s("hello").wrap(-1)

    assert [str(line) for line in wrapped] == ["h", "e", "l", "l", "o"]


@pytest.mark.parametrize(
    ("overflow", "expect"),
    [
        pytest.param(False, ["    a", "    b", "    c", "    "], id="no-marker"),
        pytest.param("", ["    ", "    ", "    ", "    "], id="empty-marker"),
    ],
)
@pytest.mark.parametrize("width", [-1, 0, 1, 2, 3, 4])
def test_wrap_keeps_indent_and_breaks_after_every_character_when_indent_leaves_no_room(
    width, overflow, expect, line_budget
):
    line_budget(32)

    wrapped = _s("abc").wrap(
        width, indent="    ", continuation_indent="    ", overflow=overflow
    )

    assert [str(line) for line in wrapped] == expect


@pytest.mark.parametrize("width", [-1, 0, 1])
def test_wrap_breaks_after_every_character_when_only_continuation_indent_is_too_wide(
    width, line_budget
):
    line_budget(32)

    wrapped = _s("ab").wrap(width, indent="", continuation_indent="    ")

    assert [str(line) for line in wrapped] == ["a", "    b", "    "]


@pytest.mark.parametrize(
    ("text", "indent", "continuation_indent", "expect"),
    [
        (
            _s(),
            _s(),
            _s(),
            [],
        ),
        (
            _s(""),
            _s(),
            _s(),
            [],
        ),
        (
            _s("abc"),
            _s(),
            _s(),
            [Color.NONE, "abc"],
        ),
        (
            _s("abc\n"),
            _s(),
            _s(),
            [Color.NONE, "abc\n"],
        ),
        (
            _s(),
            _s("1"),
            _s("2"),
            [],
        ),
        (
            _s(""),
            _s("1"),
            _s("2"),
            [],
        ),
        (
            _s("abc"),
            _s("1"),
            _s("2"),
            [NO_WRAP_START, Color.NONE, "1", NO_WRAP_END, "abc"],
        ),
        (
            _s("abc\n"),
            _s("1"),
            _s("2"),
            [NO_WRAP_START, Color.NONE, "1", NO_WRAP_END, "abc\n"],
        ),
        (
            _s("abc", "def"),
            _s("1"),
            _s("2"),
            [NO_WRAP_START, Color.NONE, "1", NO_WRAP_END, "abc", "def"],
        ),
        (
            _s("abc\ndef"),
            _s("1"),
            _s("2"),
            [
                NO_WRAP_START,
                Color.NONE,
                "1",
                NO_WRAP_END,
                "abc\n",
                NO_WRAP_START,
                "2",
                NO_WRAP_END,
                "def",
            ],
        ),
        (
            _s("abc\n", "def"),
            _s("1"),
            _s("2"),
            [
                NO_WRAP_START,
                Color.NONE,
                "1",
                NO_WRAP_END,
                "abc\n",
                NO_WRAP_START,
                "2",
                NO_WRAP_END,
                "def",
            ],
        ),
        (
            _s("abc", "\n", "def"),
            _s("1"),
            _s("2"),
            [
                NO_WRAP_START,
                Color.NONE,
                "1",
                NO_WRAP_END,
                "abc",
                "\n",
                NO_WRAP_START,
                "2",
                NO_WRAP_END,
                "def",
            ],
        ),
        (
            _s("abc\ndef\n"),
            4,
            None,
            [
                NO_WRAP_START,
                Color.NONE,
                "    ",
                NO_WRAP_END,
                "abc\n",
                NO_WRAP_START,
                "    ",
                NO_WRAP_END,
                "def\n",
            ],
        ),
        (
            _s("abc\ndef\n"),
            4,
            3,
            [
                NO_WRAP_START,
                Color.NONE,
                "    ",
                NO_WRAP_END,
                "abc\n",
                NO_WRAP_START,
                "   ",
                NO_WRAP_END,
                "def\n",
            ],
        ),
        (
            _s("abc\ndef\n"),
            _s("1"),
            _s("2"),
            [
                NO_WRAP_START,
                Color.NONE,
                "1",
                NO_WRAP_END,
                "abc\n",
                NO_WRAP_START,
                "2",
                NO_WRAP_END,
                "def\n",
            ],
        ),
        (
            _s("abc\r\ndef\r\n"),
            _s("1"),
            _s("2"),
            [
                NO_WRAP_START,
                Color.NONE,
                "1",
                NO_WRAP_END,
                "abc\r\n",
                NO_WRAP_START,
                "2",
                NO_WRAP_END,
                "def\r\n",
            ],
        ),
        (
            _s("abc\rdef\r"),
            _s("1"),
            _s("2"),
            [
                NO_WRAP_START,
                Color.NONE,
                "1",
                NO_WRAP_END,
                "abc\r",
                NO_WRAP_START,
                "2",
                NO_WRAP_END,
                "def\r",
            ],
        ),
        (
            _s("abc\v\ndef\v\n"),
            _s("1"),
            _s("2"),
            [
                NO_WRAP_START,
                Color.NONE,
                "1",
                NO_WRAP_END,
                "abc\v\n",
                NO_WRAP_START,
                "2",
                NO_WRAP_END,
                "def\v\n",
            ],
        ),
        (
            _s("abc\v\r\ndef\v\r\n"),
            _s("1"),
            _s("2"),
            [
                NO_WRAP_START,
                Color.NONE,
                "1",
                NO_WRAP_END,
                "abc\v\r\n",
                NO_WRAP_START,
                "2",
                NO_WRAP_END,
                "def\v\r\n",
            ],
        ),
        (
            _s("abc\v\rdef\v\r"),
            _s("1"),
            _s("2"),
            [
                NO_WRAP_START,
                Color.NONE,
                "1",
                NO_WRAP_END,
                "abc\v\r",
                NO_WRAP_START,
                "2",
                NO_WRAP_END,
                "def\v\r",
            ],
        ),
        (
            _s("abc\vdef\v"),
            _s("1"),
            _s("2"),
            [
                NO_WRAP_START,
                Color.NONE,
                "1",
                NO_WRAP_END,
                "abc\v",
                NO_WRAP_START,
                "2",
                NO_WRAP_END,
                "def\v",
            ],
        ),
        (
            _s("abc\ndef"),
            _s("1"),
            _s(),
            [NO_WRAP_START, Color.NONE, "1", NO_WRAP_END, "abc\n", "def"],
        ),
        (
            _s("abc\ndef"),
            _s(),
            _s("2"),
            [Color.NONE, "abc\n", NO_WRAP_START, "2", NO_WRAP_END, "def"],
        ),
        (
            _s("abc\ndef"),
            _s(Color.FORE_RED, "1"),
            _s(Color.FORE_BLUE, "2"),
            [
                NO_WRAP_START,
                Color.FORE_RED,
                "1",
                NO_WRAP_END,
                Color.NONE,
                "abc\n",
                NO_WRAP_START,
                Color.FORE_BLUE,
                "2",
                NO_WRAP_END,
                Color.NONE,
                "def",
            ],
        ),
        (
            _s(Color.FORE_YELLOW, "abc\ndef"),
            _s(Color.FORE_RED, "1"),
            _s(Color.FORE_BLUE, "2"),
            [
                NO_WRAP_START,
                Color.FORE_RED,
                "1",
                NO_WRAP_END,
                Color.FORE_YELLOW,
                "abc\n",
                NO_WRAP_START,
                Color.FORE_BLUE,
                "2",
                NO_WRAP_END,
                Color.FORE_YELLOW,
                "def",
            ],
        ),
        (
            _s("abc\n", Color.FORE_YELLOW, "def\nghi"),
            _s(Color.FORE_RED, "1"),
            _s(Color.FORE_BLUE, "2"),
            [
                NO_WRAP_START,
                Color.FORE_RED,
                "1",
                NO_WRAP_END,
                Color.NONE,
                "abc\n",
                NO_WRAP_START,
                Color.FORE_BLUE,
                "2",
                NO_WRAP_END,
                Color.FORE_YELLOW,
                "def\n",
                NO_WRAP_START,
                Color.FORE_BLUE,
                "2",
                NO_WRAP_END,
                Color.FORE_YELLOW,
                "ghi",
            ],
        ),
        (
            _s("abc", Color.FORE_YELLOW, "\ndef\nghi"),
            _s(Color.FORE_RED, "1"),
            _s(Color.FORE_BLUE, "2"),
            [
                NO_WRAP_START,
                Color.FORE_RED,
                "1",
                NO_WRAP_END,
                Color.NONE,
                "abc",
                Color.FORE_YELLOW,
                "\n",
                NO_WRAP_START,
                Color.FORE_BLUE,
                "2",
                NO_WRAP_END,
                Color.FORE_YELLOW,
                "def\n",
                NO_WRAP_START,
                Color.FORE_BLUE,
                "2",
                NO_WRAP_END,
                Color.FORE_YELLOW,
                "ghi",
            ],
        ),
        (
            _s(LinkMarker("https://a.com"), "abc\ndef"),
            _s(">>"),
            None,
            [
                NO_WRAP_START,
                Color.NONE,
                ">>",
                NO_WRAP_END,
                LinkMarker("https://a.com"),
                "abc\n",
                LinkMarker(None),
                NO_WRAP_START,
                ">>",
                NO_WRAP_END,
                LinkMarker("https://a.com"),
                "def",
            ],
        ),
    ],
)
def test_indent(text, indent, continuation_indent, expect):
    assert _join_consecutive_strings(
        text.indent(indent, continuation_indent)._parts
    ) == _join_consecutive_strings(expect)


class ColorfulObject:
    def __colorized_str__(self, ctx):
        return _s(Color.FORE_RED | Color.BACK_WHITE, "boop")

    def __colorized_repr__(self, ctx):
        return _s(Color.FORE_RED | Color.BACK_WHITE, "repr")


class NotSoColorfulObject:
    def __colorized_str__(self, ctx):
        return _s("foo")

    def __colorized_repr__(self, ctx):
        return _s("bar")


class ColorfulObjectBroken:
    def __colorized_str__(self, ctx):
        return 10

    def __colorized_repr__(self, ctx):
        return 10


class ColorfulObjectTheme:
    def __colorized_str__(self, ctx):
        return _s(ctx.theme.resolve_color("red") | Color.BACK_WHITE, "boop")

    def __colorized_repr__(self, ctx):
        return _s(ctx.theme.resolve_color("red") | Color.BACK_WHITE, "repr")


class ColorfulObjectError:
    def __colorized_str__(self, ctx):
        raise RuntimeError("something went wrong")

    def __colorized_repr__(self, ctx):
        raise RuntimeError("something went wrong")


class FallbackToStr:
    def __colorized_repr__(self, ctx):
        return _s("__colorized_repr__")

    def __str__(self):
        return "__str__"


class FallbackToColorizedRepr:
    def __colorized_repr__(self, ctx):
        return _s("__colorized_repr__")


class FallbackToRepr:
    def __repr__(self):
        return "__repr__"


class ColorfulObjectNested:
    def __colorized_str__(self, ctx):
        return _s("boop") + ctx.str("123")


class ColorfulObjectRecursive:
    def __colorized_str__(self, ctx):
        return _s("boop") + ctx.str(self)


class ColorfulObjectDeep:
    def __init__(self, depth: int) -> None:
        self.depth = depth

    def __colorized_str__(self, ctx):
        if self.depth == 0:
            return _s("boop")
        else:
            return str(self.depth) + " " + ctx.str(ColorfulObjectDeep(self.depth - 1))


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        pytest.param(
            None,
            [Color.NONE, "None"],
            id="none",
        ),
        pytest.param(
            "string",
            [Color.NONE, "string"],
            id="str",
        ),
        pytest.param(
            [1, 2, 3],
            [
                Color.NONE,
                "[1, 2, 3]",
            ],
            id="object",
        ),
        pytest.param(
            _s(Color.FORE_RED, "boop"),
            [
                Color.FORE_RED,
                "boop",
            ],
            id="colorized-str",
        ),
        pytest.param(
            ColorfulObject,
            [
                Color.NONE,
                "test.test_string.ColorfulObject",
            ],
            id="type",
        ),
        pytest.param(
            ColorfulObject(),
            [
                Color.FORE_RED | Color.BACK_WHITE,
                "boop",
            ],
            id="custom-impl",
        ),
        pytest.param(
            NotSoColorfulObject(),
            [
                Color.NONE,
                "foo",
            ],
            id="custom-impl-return-str",
        ),
        pytest.param(
            ColorfulObjectBroken(),
            [
                Color.STYLE_INVERSE | Color.FORE_RED,
                "TypeError: __colorized_str__ returned non-colorized-string (type int)",
            ],
            id="custom-impl-return-non-str",
        ),
        pytest.param(
            ColorfulObjectTheme(),
            [
                Color.FORE_RED | Color.BACK_WHITE,
                "boop",
            ],
            id="custom-impl-use-theme",
        ),
        pytest.param(
            ColorfulObjectError(),
            [
                Color.STYLE_INVERSE | Color.FORE_RED,
                "RuntimeError: something went wrong",
            ],
            id="error-in-impl",
        ),
        pytest.param(
            FallbackToStr(),
            [Color.NONE, "__str__"],
            id="fallback-to-str",
        ),
        pytest.param(
            FallbackToColorizedRepr(),
            [
                Color.NONE,
                "__colorized_repr__",
            ],
            id="fallback-to-colorized-repr",
        ),
        pytest.param(
            FallbackToRepr(),
            [Color.NONE, "__repr__"],
            id="fallback-to-repr",
        ),
        pytest.param(
            ColorfulObjectNested(),
            [
                Color.NONE,
                "boop123",
            ],
            id="nested-call",
        ),
        pytest.param(
            ColorfulObjectRecursive(),
            [Color.NONE, "boop", "..."],
            id="nested-recursive-call",
        ),
        pytest.param(
            ColorfulObjectDeep(10),
            [
                Color.NONE,
                "10 9 8 7 6 5 4 3 2 1 boop",
            ],
            id="str-does-not-affect-depth",
        ),
    ],
)
def test_colorized_str(value, expected, ctx):
    assert _join_consecutive_strings(
        ctx.str(value)._parts
    ) == _join_consecutive_strings(expected)


@dataclass
class DataClassEmpty:
    pass


@dataclass
class DataClass:
    x: int = 11
    y: str = "asd"


@dataclass
class DataClassWithCustomRepr:
    x: int = 11
    y: str = "asd"

    def __repr__(self) -> str:
        return "custom repr"


@dataclass
class DataClassWithLimitedRepr:
    x: int = 11
    y: str = dataclasses.field(default="asd", repr=False)


@dataclass(repr=False)
class DataClassWithNoRepr:
    x: int = 11
    y: str = "asd"


DATA_CLASS_WITH_NO_REPR = DataClassWithNoRepr()
DATA_CLASS_WITH_NO_REPR_REPR = repr(DATA_CLASS_WITH_NO_REPR)


class ListWithCustomRepr(list):  # type: ignore
    def __repr__(self) -> str:
        return "custom repr"


class RichReprEmpty:
    def __rich_repr__(self):
        if False:
            yield


class RichReprDidNotReturn:
    def __rich_repr__(self):
        pass


class RichReprBroken:
    def __rich_repr__(self):
        raise RuntimeError("something went wrong")


class RichRepr:
    def __rich_repr__(self):
        yield "pos"
        yield ("pos-x",)
        yield None, "pos2"
        yield None, "pos3", "default"
        yield None, "pos4", "pos4"
        yield "kw2", "kw-val-2"
        yield "kw3", "kw-val-3", "default"
        yield "kw4", "kw-val-4", "kw-val-4"
        yield 1, 2, 3, 4, 5


class RichReprAngular:
    def __rich_repr__(self):
        yield 1
        yield "x", 2

    __rich_repr__.angular = True  # type: ignore


class Str:
    def __init__(self, value) -> None:
        self.value = value

    def __colorized_repr__(self, ctx):
        return ctx.str(self.value)


@pytest.mark.parametrize(
    "highlighted",
    [True, False],
    ids=["highlighted", "plain"],
)
@pytest.mark.parametrize(
    ("value", "expected", "multiline", "max_depth"),
    [
        pytest.param(
            list,
            [
                Color.FORE_BLACK,
                "list",
            ],
            False,
            5,
            id="type",
        ),
        pytest.param(
            None,
            [Color.FORE_YELLOW, "None"],
            False,
            5,
            id="none",
        ),
        pytest.param(
            None,
            [Color.FORE_YELLOW, "None"],
            True,
            5,
            id="none-multiline",
        ),
        pytest.param(
            "string",
            [Color.FORE_GREEN, "'string'"],
            False,
            5,
            id="str",
        ),
        pytest.param(
            [1, 2, 3],
            [
                Color.FORE_CYAN,
                "[",
                Color.FORE_YELLOW,
                "1",
                Color.FORE_CYAN,
                ", ",
                Color.FORE_YELLOW,
                "2",
                Color.FORE_CYAN,
                ", ",
                Color.FORE_YELLOW,
                "3",
                Color.FORE_CYAN,
                "]",
            ],
            False,
            5,
            id="list",
        ),
        pytest.param(
            [1, 2, 3],
            [
                Color.FORE_CYAN,
                "[",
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
                Color.FORE_CYAN,
                ",",
                Color.NONE,
                "\n  ",
                Color.FORE_YELLOW,
                "3",
                Color.NONE,
                "\n",
                Color.FORE_CYAN,
                "]",
            ],
            True,
            5,
            id="list-multiline",
        ),
        pytest.param(
            [1, 2, 3],
            [
                Color.FORE_CYAN,
                "[",
                Color.FORE_WHITE,
                "...",
                Color.FORE_CYAN,
                "]",
            ],
            False,
            0,
            id="list-more",
        ),
        pytest.param(
            [1, 2, 3],
            [
                Color.FORE_CYAN,
                "[",
                Color.FORE_WHITE,
                "...",
                Color.FORE_CYAN,
                "]",
            ],
            True,
            0,
            id="list-more-multiline",
        ),
        pytest.param(
            DataClassEmpty(),
            [
                Color.FORE_BLACK,
                "DataClassEmpty",
                Color.FORE_CYAN,
                "()",
            ],
            False,
            5,
            id="dataclass-empty",
        ),
        pytest.param(
            DataClassEmpty(),
            [
                Color.FORE_BLACK,
                "DataClassEmpty",
                Color.FORE_CYAN,
                "()",
            ],
            True,
            5,
            id="dataclass-empty-multiline",
        ),
        pytest.param(
            DataClass(),
            [
                Color.FORE_BLACK,
                "DataClass",
                Color.FORE_CYAN,
                "(",
                Color.NONE,
                "x",
                Color.FORE_CYAN,
                "=",
                Color.FORE_YELLOW,
                "11",
                Color.FORE_CYAN,
                ", ",
                Color.NONE,
                "y",
                Color.FORE_CYAN,
                "=",
                Color.FORE_GREEN,
                "'asd'",
                Color.FORE_CYAN,
                ")",
            ],
            False,
            5,
            id="dataclass",
        ),
        pytest.param(
            DataClass(),
            [
                Color.FORE_BLACK,
                "DataClass",
                Color.FORE_CYAN,
                "(",
                Color.NONE,
                "\n  ",
                "x",
                Color.FORE_CYAN,
                "=",
                Color.FORE_YELLOW,
                "11",
                Color.FORE_CYAN,
                ",",
                Color.NONE,
                "\n  ",
                "y",
                Color.FORE_CYAN,
                "=",
                Color.FORE_GREEN,
                "'asd'",
                Color.NONE,
                "\n",
                Color.FORE_CYAN,
                ")",
            ],
            True,
            5,
            id="dataclass-multiline",
        ),
        pytest.param(
            DataClass(),
            [
                Color.FORE_BLACK,
                "DataClass",
                Color.FORE_CYAN,
                "(",
                Color.FORE_WHITE,
                "...",
                Color.FORE_CYAN,
                ")",
            ],
            False,
            0,
            id="dataclass-more",
        ),
        pytest.param(
            DataClass(),
            [
                Color.FORE_BLACK,
                "DataClass",
                Color.FORE_CYAN,
                "(",
                Color.FORE_WHITE,
                "...",
                Color.FORE_CYAN,
                ")",
            ],
            True,
            0,
            id="dataclass-more-multiline",
        ),
        pytest.param(
            DataClassWithCustomRepr(),
            [Color.NONE, "custom repr"],
            False,
            0,
            id="dataclass-custom-repr",
        ),
        pytest.param(
            DataClassWithLimitedRepr(),
            [
                Color.FORE_BLACK,
                "DataClassWithLimitedRepr",
                Color.FORE_CYAN,
                "(",
                Color.NONE,
                "x",
                Color.FORE_CYAN,
                "=",
                Color.FORE_YELLOW,
                "11",
                Color.FORE_CYAN,
                ")",
            ],
            False,
            5,
            id="dataclass-exclude-field",
        ),
        pytest.param(
            collections.defaultdict(int, {"a": 10}),
            [
                Color.FORE_BLACK,
                "defaultdict",
                Color.FORE_CYAN,
                "(",
                Color.FORE_BLACK,
                "int",
                Color.FORE_CYAN,
                ", {",
                Color.FORE_GREEN,
                "'a'",
                Color.FORE_CYAN,
                ": ",
                Color.FORE_YELLOW,
                "10",
                Color.FORE_CYAN,
                "})",
            ],
            False,
            5,
            id="defaultdict",
        ),
        pytest.param(
            collections.defaultdict(int, {"a": 10}),
            [
                Color.FORE_BLACK,
                "defaultdict",
                Color.FORE_CYAN,
                "(",
                Color.FORE_WHITE,
                "...",
                Color.FORE_CYAN,
                ")",
            ],
            False,
            0,
            id="defaultdict-more",
        ),
        pytest.param(
            collections.deque([1, 2, 3]),
            [
                Color.FORE_BLACK,
                "deque",
                Color.FORE_CYAN,
                "([",
                Color.FORE_YELLOW,
                "1",
                Color.FORE_CYAN,
                ", ",
                Color.FORE_YELLOW,
                "2",
                Color.FORE_CYAN,
                ", ",
                Color.FORE_YELLOW,
                "3",
                Color.FORE_CYAN,
                "])",
            ],
            False,
            5,
            id="deque",
        ),
        pytest.param(
            collections.deque([1, 2, 3]),
            [
                Color.FORE_BLACK,
                "deque",
                Color.FORE_CYAN,
                "(",
                Color.FORE_WHITE,
                "...",
                Color.FORE_CYAN,
                ")",
            ],
            False,
            0,
            id="deque-more",
        ),
        pytest.param(
            collections.deque([1, 2, 3], maxlen=10),
            [
                Color.FORE_BLACK,
                "deque",
                Color.FORE_CYAN,
                "([",
                Color.FORE_YELLOW,
                "1",
                Color.FORE_CYAN,
                ", ",
                Color.FORE_YELLOW,
                "2",
                Color.FORE_CYAN,
                ", ",
                Color.FORE_YELLOW,
                "3",
                Color.FORE_CYAN,
                "], ",
                Color.NONE,
                "maxlen",
                Color.FORE_CYAN,
                "=",
                Color.FORE_YELLOW,
                "10",
                Color.FORE_CYAN,
                ")",
            ],
            False,
            5,
            id="deque-maxlen",
        ),
        pytest.param(
            collections.deque([1, 2, 3]),
            [
                Color.FORE_BLACK,
                "deque",
                Color.FORE_CYAN,
                "(",
                Color.FORE_WHITE,
                "...",
                Color.FORE_CYAN,
                ")",
            ],
            False,
            0,
            id="deque-maxlen-more",
        ),
        pytest.param(
            collections.Counter([1, 2, 2, 3]),
            [
                Color.FORE_BLACK,
                "Counter",
                Color.FORE_CYAN,
                "({",
                Color.FORE_YELLOW,
                "1",
                Color.FORE_CYAN,
                ": ",
                Color.FORE_YELLOW,
                "1",
                Color.FORE_CYAN,
                ", ",
                Color.FORE_YELLOW,
                "2",
                Color.FORE_CYAN,
                ": ",
                Color.FORE_YELLOW,
                "2",
                Color.FORE_CYAN,
                ", ",
                Color.FORE_YELLOW,
                "3",
                Color.FORE_CYAN,
                ": ",
                Color.FORE_YELLOW,
                "1",
                Color.FORE_CYAN,
                "})",
            ],
            False,
            5,
            id="counter",
        ),
        pytest.param(
            collections.Counter([1, 2, 2, 3]),
            [
                Color.FORE_BLACK,
                "Counter",
                Color.FORE_CYAN,
                "({",
                Color.FORE_WHITE,
                "...",
                Color.FORE_CYAN,
                "})",
            ],
            False,
            0,
            id="counter-more",
        ),
        pytest.param(
            collections.UserList([1, 2, 3]),
            [
                Color.FORE_CYAN,
                "[",
                Color.FORE_YELLOW,
                "1",
                Color.FORE_CYAN,
                ", ",
                Color.FORE_YELLOW,
                "2",
                Color.FORE_CYAN,
                ", ",
                Color.FORE_YELLOW,
                "3",
                Color.FORE_CYAN,
                "]",
            ],
            False,
            5,
            id="user-list",
        ),
        pytest.param(
            collections.UserDict({"a": "b"}),
            [
                Color.FORE_CYAN,
                "{",
                Color.FORE_GREEN,
                "'a'",
                Color.FORE_CYAN,
                ": ",
                Color.FORE_GREEN,
                "'b'",
                Color.FORE_CYAN,
                "}",
            ],
            False,
            5,
            id="user-dict",
        ),
        pytest.param(
            {1, 2, 3},
            [
                Color.FORE_CYAN,
                "{",
                Color.FORE_YELLOW,
                "1",
                Color.FORE_CYAN,
                ", ",
                Color.FORE_YELLOW,
                "2",
                Color.FORE_CYAN,
                ", ",
                Color.FORE_YELLOW,
                "3",
                Color.FORE_CYAN,
                "}",
            ],
            False,
            5,
            id="set",
        ),
        pytest.param(
            frozenset([1, 2, 3]),
            [
                Color.FORE_BLACK,
                "frozenset",
                Color.FORE_CYAN,
                "({",
                Color.FORE_YELLOW,
                "1",
                Color.FORE_CYAN,
                ", ",
                Color.FORE_YELLOW,
                "2",
                Color.FORE_CYAN,
                ", ",
                Color.FORE_YELLOW,
                "3",
                Color.FORE_CYAN,
                "})",
            ],
            False,
            5,
            id="frozenset",
        ),
        pytest.param(
            (1, 2, 3),
            [
                Color.FORE_CYAN,
                "(",
                Color.FORE_YELLOW,
                "1",
                Color.FORE_CYAN,
                ", ",
                Color.FORE_YELLOW,
                "2",
                Color.FORE_CYAN,
                ", ",
                Color.FORE_YELLOW,
                "3",
                Color.FORE_CYAN,
                ")",
            ],
            False,
            5,
            id="tuple",
        ),
        pytest.param(
            {"a": "b"},
            [
                Color.FORE_CYAN,
                "{",
                Color.FORE_GREEN,
                "'a'",
                Color.FORE_CYAN,
                ": ",
                Color.FORE_GREEN,
                "'b'",
                Color.FORE_CYAN,
                "}",
            ],
            False,
            5,
            id="dict",
        ),
        pytest.param(
            {"a": "b"},
            [
                Color.FORE_CYAN,
                "{",
                Color.NONE,
                "\n  ",
                Color.FORE_GREEN,
                "'a'",
                Color.FORE_CYAN,
                ": ",
                Color.FORE_GREEN,
                "'b'",
                Color.NONE,
                "\n",
                Color.FORE_CYAN,
                "}",
            ],
            True,
            5,
            id="dict-multiline",
        ),
        pytest.param(
            {"a": "b", "x": 10},
            [
                Color.FORE_CYAN,
                "{",
                Color.FORE_GREEN,
                "'a'",
                Color.FORE_CYAN,
                ": ",
                Color.FORE_GREEN,
                "'b'",
                Color.FORE_CYAN,
                ", ",
                Color.FORE_GREEN,
                "'x'",
                Color.FORE_CYAN,
                ": ",
                Color.FORE_YELLOW,
                "10",
                Color.FORE_CYAN,
                "}",
            ],
            False,
            5,
            id="dict",
        ),
        pytest.param(
            {"a": "b", "x": 10},
            [
                Color.FORE_CYAN,
                "{",
                Color.NONE,
                "\n  ",
                Color.FORE_GREEN,
                "'a'",
                Color.FORE_CYAN,
                ": ",
                Color.FORE_GREEN,
                "'b'",
                Color.FORE_CYAN,
                ",",
                Color.NONE,
                "\n  ",
                Color.FORE_GREEN,
                "'x'",
                Color.FORE_CYAN,
                ": ",
                Color.FORE_YELLOW,
                "10",
                Color.NONE,
                "\n",
                Color.FORE_CYAN,
                "}",
            ],
            True,
            5,
            id="dict-2-multiline",
        ),
        pytest.param(
            {},
            [Color.FORE_CYAN, "{", "}"],
            False,
            5,
            id="dict-empty",
        ),
        pytest.param(
            {},
            [Color.FORE_CYAN, "{", "}"],
            True,
            5,
            id="dict-empty-multiline",
        ),
        pytest.param(
            {(1, 2): "123"},
            [
                Color.FORE_CYAN,
                "{(",
                Color.FORE_YELLOW,
                "1",
                Color.FORE_CYAN,
                ", ",
                Color.FORE_YELLOW,
                "2",
                Color.FORE_CYAN,
                "): ",
                Color.FORE_GREEN,
                "'123'",
                Color.FORE_CYAN,
                "}",
            ],
            False,
            5,
            id="dict-tuple-key",
        ),
        pytest.param(
            {(1, 2): "123"},
            [
                Color.FORE_CYAN,
                "{",
                Color.NONE,
                "\n  ",
                Color.FORE_CYAN,
                "(",
                Color.NONE,
                "\n    ",
                Color.FORE_YELLOW,
                "1",
                Color.FORE_CYAN,
                ",",
                Color.NONE,
                "\n    ",
                Color.FORE_YELLOW,
                "2",
                Color.NONE,
                "\n  ",
                Color.FORE_CYAN,
                "): ",
                Color.FORE_GREEN,
                "'123'",
                Color.NONE,
                "\n",
                Color.FORE_CYAN,
                "}",
            ],
            True,
            5,
            id="dict-tuple-key-multiline",
        ),
        pytest.param(
            {(1, 2): (3, 4)},
            [
                Color.FORE_CYAN,
                "{",
                Color.NONE,
                "\n  ",
                Color.FORE_CYAN,
                "(",
                Color.NONE,
                "\n    ",
                Color.FORE_YELLOW,
                "1",
                Color.FORE_CYAN,
                ",",
                Color.NONE,
                "\n    ",
                Color.FORE_YELLOW,
                "2",
                Color.NONE,
                "\n  ",
                Color.FORE_CYAN,
                "): (",
                Color.NONE,
                "\n    ",
                Color.FORE_YELLOW,
                "3",
                Color.FORE_CYAN,
                ",",
                Color.NONE,
                "\n    ",
                Color.FORE_YELLOW,
                "4",
                Color.NONE,
                "\n  ",
                Color.FORE_CYAN,
                ")",
                Color.NONE,
                "\n",
                Color.FORE_CYAN,
                "}",
            ],
            True,
            5,
            id="dict-tuple-key-value-multiline",
        ),
        pytest.param(
            ListWithCustomRepr([1, 2, 3]),
            [Color.NONE, "custom repr"],
            True,
            5,
            id="list-custom-repr",
        ),
        pytest.param(
            RichReprEmpty(),
            [
                Color.FORE_BLACK,
                "RichReprEmpty",
                Color.FORE_CYAN,
                "()",
            ],
            False,
            5,
            id="rich-repr-empty",
        ),
        pytest.param(
            RichReprEmpty(),
            [
                Color.FORE_BLACK,
                "RichReprEmpty",
                Color.FORE_CYAN,
                "()",
            ],
            True,
            5,
            id="rich-repr-empty-multiline",
        ),
        pytest.param(
            RichReprDidNotReturn(),
            [
                Color.FORE_BLACK,
                "RichReprDidNotReturn",
                Color.FORE_CYAN,
                "()",
            ],
            False,
            5,
            id="rich-repr-did-not-return",
        ),
        pytest.param(
            RichReprBroken(),
            [
                Color.STYLE_INVERSE | Color.FORE_RED,
                "RuntimeError: something went wrong",
            ],
            False,
            5,
            id="rich-repr-broken",
        ),
        pytest.param(
            RichRepr(),
            [
                Color.FORE_BLACK,
                "RichRepr",
                Color.FORE_CYAN,
                "(",
                Color.FORE_GREEN,
                "'pos'",
                Color.FORE_CYAN,
                ", ",
                Color.FORE_GREEN,
                "'pos-x'",
                Color.FORE_CYAN,
                ", ",
                Color.FORE_GREEN,
                "'pos2'",
                Color.FORE_CYAN,
                ", ",
                Color.FORE_GREEN,
                "'pos3'",
                Color.FORE_CYAN,
                ", ",
                Color.NONE,
                "kw2",
                Color.FORE_CYAN,
                "=",
                Color.FORE_GREEN,
                "'kw-val-2'",
                Color.FORE_CYAN,
                ", ",
                Color.NONE,
                "kw3",
                Color.FORE_CYAN,
                "=",
                Color.FORE_GREEN,
                "'kw-val-3'",
                Color.FORE_CYAN,
                ", (",
                Color.FORE_YELLOW,
                "1",
                Color.FORE_CYAN,
                ", ",
                Color.FORE_YELLOW,
                "2",
                Color.FORE_CYAN,
                ", ",
                Color.FORE_YELLOW,
                "3",
                Color.FORE_CYAN,
                ", ",
                Color.FORE_YELLOW,
                "4",
                Color.FORE_CYAN,
                ", ",
                Color.FORE_YELLOW,
                "5",
                Color.FORE_CYAN,
                "))",
            ],
            False,
            5,
            id="rich-repr",
        ),
        pytest.param(
            RichRepr(),
            [
                Color.FORE_BLACK,
                "RichRepr",
                Color.FORE_CYAN,
                "(",
                Color.NONE,
                "\n  ",
                Color.FORE_GREEN,
                "'pos'",
                Color.FORE_CYAN,
                ",",
                Color.NONE,
                "\n  ",
                Color.FORE_GREEN,
                "'pos-x'",
                Color.FORE_CYAN,
                ",",
                Color.NONE,
                "\n  ",
                Color.FORE_GREEN,
                "'pos2'",
                Color.FORE_CYAN,
                ",",
                Color.NONE,
                "\n  ",
                Color.FORE_GREEN,
                "'pos3'",
                Color.FORE_CYAN,
                ",",
                Color.NONE,
                "\n  ",
                "kw2",
                Color.FORE_CYAN,
                "=",
                Color.FORE_GREEN,
                "'kw-val-2'",
                Color.FORE_CYAN,
                ",",
                Color.NONE,
                "\n  ",
                "kw3",
                Color.FORE_CYAN,
                "=",
                Color.FORE_GREEN,
                "'kw-val-3'",
                Color.FORE_CYAN,
                ",",
                Color.NONE,
                "\n  ",
                Color.FORE_CYAN,
                "(",
                Color.NONE,
                "\n    ",
                Color.FORE_YELLOW,
                "1",
                Color.FORE_CYAN,
                ",",
                Color.NONE,
                "\n    ",
                Color.FORE_YELLOW,
                "2",
                Color.FORE_CYAN,
                ",",
                Color.NONE,
                "\n    ",
                Color.FORE_YELLOW,
                "3",
                Color.FORE_CYAN,
                ",",
                Color.NONE,
                "\n    ",
                Color.FORE_YELLOW,
                "4",
                Color.FORE_CYAN,
                ",",
                Color.NONE,
                "\n    ",
                Color.FORE_YELLOW,
                "5",
                Color.NONE,
                "\n  ",
                Color.FORE_CYAN,
                ")",
                Color.NONE,
                "\n",
                Color.FORE_CYAN,
                ")",
            ],
            True,
            5,
            id="rich-repr-multiline",
        ),
        pytest.param(
            RichRepr(),
            [
                Color.FORE_BLACK,
                "RichRepr",
                Color.FORE_CYAN,
                "(",
                Color.FORE_WHITE,
                "...",
                Color.FORE_CYAN,
                ")",
            ],
            False,
            0,
            id="rich-repr-more",
        ),
        pytest.param(
            RichReprAngular(),
            [
                Color.FORE_CYAN,
                "<",
                Color.FORE_BLACK,
                "RichReprAngular",
                Color.NONE,
                " ",
                Color.FORE_YELLOW,
                "1",
                Color.NONE,
                "x",
                Color.FORE_CYAN,
                "=",
                Color.FORE_YELLOW,
                "2",
                Color.FORE_CYAN,
                ">",
            ],
            False,
            5,
            id="rich-repr-angular",
        ),
        pytest.param(
            RichReprAngular(),
            [
                Color.FORE_CYAN,
                "<",
                Color.FORE_BLACK,
                "RichReprAngular",
                Color.NONE,
                " \n  ",
                Color.FORE_YELLOW,
                "1",
                Color.NONE,
                "\n  ",
                "x",
                Color.FORE_CYAN,
                "=",
                Color.FORE_YELLOW,
                "2",
                Color.NONE,
                "\n",
                Color.FORE_CYAN,
                ">",
            ],
            True,
            5,
            id="rich-repr-angular-multiline",
        ),
        pytest.param(
            RichReprAngular(),
            [
                Color.FORE_CYAN,
                "<",
                Color.FORE_BLACK,
                "RichReprAngular",
                Color.NONE,
                " ",
                Color.FORE_WHITE,
                "...",
                Color.FORE_CYAN,
                ">",
            ],
            False,
            0,
            id="rich-repr-angular-more",
        ),
        pytest.param(
            ColorfulObject(),
            [
                Color.FORE_RED | Color.BACK_WHITE,
                "repr",
            ],
            False,
            5,
            id="custom-repr",
        ),
        pytest.param(
            NotSoColorfulObject(),
            [
                Color.NONE,
                "bar",
            ],
            False,
            5,
            id="custom-impl-return-str",
        ),
        pytest.param(
            ColorfulObjectBroken(),
            [
                Color.STYLE_INVERSE | Color.FORE_RED,
                "TypeError: __colorized_repr__ returned non-colorized-string (type int)",
            ],
            False,
            5,
            id="custom-impl-return-non-str",
        ),
        pytest.param(
            ColorfulObjectTheme(),
            [
                Color.FORE_RED | Color.BACK_WHITE,
                "repr",
            ],
            False,
            5,
            id="custom-repr-use-theme",
        ),
        pytest.param(
            [ColorfulObject()],
            [
                Color.FORE_CYAN,
                "[",
                Color.FORE_RED | Color.BACK_WHITE,
                "repr",
                Color.FORE_CYAN,
                "]",
            ],
            False,
            5,
            id="custom-repr-in-container",
        ),
        pytest.param(
            [ColorfulObject()],
            [
                Color.FORE_CYAN,
                "[",
                Color.NONE,
                "\n  ",
                Color.FORE_RED | Color.BACK_WHITE,
                "repr",
                Color.NONE,
                "\n",
                Color.FORE_CYAN,
                "]",
            ],
            True,
            5,
            id="custom-repr-in-container-multiline",
        ),
        pytest.param(
            [Str([Str([Str([Str([10])])])])],
            [
                Color.FORE_CYAN,
                "[[",
                Color.FORE_WHITE,
                "...",
                Color.FORE_CYAN,
                "]]",
            ],
            False,
            1,
            id="str-does-not-reset-depth",
        ),
    ],
)
def test_colorized_repr(value, expected, multiline, highlighted, max_depth, ctx):
    if not highlighted:
        expected = _s(
            (
                part
                if isinstance(part, str) or part.back is not None or part.inverse
                else Color.NONE
            )
            for part in expected
        )._parts

    assert _join_consecutive_strings(
        ctx.repr(
            value,
            multiline=multiline,
            highlighted=highlighted,
            max_depth=max_depth,
        )._parts
    ) == _join_consecutive_strings(expected)


@yuio.string.repr_from_rich
class RFREmpty:
    def __rich_repr__(self):
        return []


@yuio.string.repr_from_rich  # type: ignore
class RFRNone:
    def __rich_repr__(self):
        pass


@yuio.string.repr_from_rich  # type: ignore
class RFRNoMethod:
    pass


@yuio.string.repr_from_rich
class RFRSimple:
    def __rich_repr__(self):
        yield "arg_0"
        yield None, "arg_1"
        yield "key", "value"
        yield "key_2", "value_2", "xxx"
        yield "key_3", "value_3", "value_3"
        yield 1, 2, 3, 4
        yield ()
        yield (10,)


@yuio.string.repr_from_rich
class RFRAngular:
    def __rich_repr__(self):
        yield "arg_0"
        yield None, "arg_1"
        yield "key", "value"
        yield "key_2", "value_2", "xxx"
        yield "key_3", "value_3", "value_3"
        yield 1, 2, 3, 4
        yield ()
        yield (10,)

    __rich_repr__.angular = True  # type: ignore


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (RFREmpty(), "RFREmpty()"),
        (RFRNone(), "RFRNone()"),
        (RFRNoMethod(), "RFRNoMethod()"),
        (
            RFRSimple(),
            "RFRSimple('arg_0', 'arg_1', key='value', key_2='value_2', (1, 2, 3, 4), (), 10)",
        ),
        (
            RFRAngular(),
            "<RFRAngular 'arg_0' 'arg_1' key='value' key_2='value_2' (1, 2, 3, 4) () 10>",
        ),
    ],
)
def test_repr_from_rich(value, expected):
    assert repr(value) == expected


def _join_consecutive_strings(l):
    r = []
    for x in l:
        if isinstance(x, str) and r and isinstance(r[-1], str):
            r[-1] += x
        else:
            r.append(x)
    return r


class TestFormat:
    _CASES = [
        (("",), [], ""),
        (("%s",), [Color.NONE, "%s"], "%s"),
        (("%s", 10), [Color.NONE, "10"], "10"),
        (("%s %r", 10, "asd"), [Color.NONE, "10 'asd'"], "10 'asd'"),
        (("%s", _s(Color.FORE_BLUE, "qux")), [Color.FORE_BLUE, "qux"], "qux"),
    ]

    @pytest.mark.parametrize(("args", "expected", "expected_str"), _CASES)
    def test_format(self, args, expected, expected_str, ctx):
        r = yuio.string.Format(*args)
        assert _join_consecutive_strings(ctx.str(r)) == _join_consecutive_strings(
            expected
        )
        assert repr(r) == f"Format({', '.join(map(repr, args))})"

    @pytest.mark.parametrize(("args", "expected", "expected_str"), _CASES)
    def test_format_str(self, args, expected, expected_str):
        r = yuio.string.Format(*args)
        assert str(r) == expected_str


class TestRepr:
    _CASES = [
        (None, {}, [Color.NONE, "None"], "None"),
        ("asd", {}, [Color.NONE, "'asd'"], "'asd'"),
        ([1, 2, "x\ny"], {}, [Color.NONE, "[1, 2, 'x\\ny']"], "[1, 2, 'x\\ny']"),
        (
            [1, 2, "x\ny"],
            {"multiline": True},
            [Color.NONE, "[\n  1,\n  2,\n  'x\\ny'\n]"],
            "[\n  1,\n  2,\n  'x\\ny'\n]",
        ),
        (
            [1, 2, "x\ny"],
            {"highlighted": True},
            [
                Color.FORE_CYAN,
                "[",
                Color.FORE_YELLOW,
                "1",
                Color.FORE_CYAN,
                ", ",
                Color.FORE_YELLOW,
                "2",
                Color.FORE_CYAN,
                ", ",
                Color.FORE_GREEN,
                "'x",
                Color.FORE_BLUE,
                "\\n",
                Color.FORE_GREEN,
                "y'",
                Color.FORE_CYAN,
                "]",
            ],
            "[1, 2, 'x\\ny']",
        ),
        (
            [1, 2, "x\ny"],
            {"highlighted": True, "multiline": True},
            [
                Color.FORE_CYAN,
                "[",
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
                Color.FORE_CYAN,
                ",",
                Color.NONE,
                "\n  ",
                Color.FORE_GREEN,
                "'x",
                Color.FORE_BLUE,
                "\\n",
                Color.FORE_GREEN,
                "y'",
                Color.NONE,
                "\n",
                Color.FORE_CYAN,
                "]",
            ],
            "[\n  1,\n  2,\n  'x\\ny'\n]",
        ),
    ]

    @pytest.mark.parametrize(("value", "kwargs", "expected", "expected_str"), _CASES)
    def test_repr(self, value, kwargs, expected, expected_str, ctx):
        r = yuio.string.Repr(value, **kwargs)
        assert _join_consecutive_strings(ctx.str(r)) == _join_consecutive_strings(
            expected
        )

    @pytest.mark.parametrize(("value", "kwargs", "expected", "expected_str"), _CASES)
    def test_repr_str(self, value, kwargs, expected, expected_str):
        r = yuio.string.Repr(value, **kwargs)
        assert str(r) == expected_str

    @pytest.mark.parametrize(
        ("value", "kwargs", "expected"),
        [
            (
                [1, 2, "x\ny"],
                {"highlighted": False},
                [Color.NONE, "[\n  1,\n  2,\n  'x\\ny'\n]"],
            ),
            (
                [1, 2, "x\ny"],
                {"multiline": False},
                [
                    Color.FORE_CYAN,
                    "[",
                    Color.FORE_YELLOW,
                    "1",
                    Color.FORE_CYAN,
                    ", ",
                    Color.FORE_YELLOW,
                    "2",
                    Color.FORE_CYAN,
                    ", ",
                    Color.FORE_GREEN,
                    "'x",
                    Color.FORE_BLUE,
                    "\\n",
                    Color.FORE_GREEN,
                    "y'",
                    Color.FORE_CYAN,
                    "]",
                ],
            ),
            (
                [1, 2, "x\ny"],
                {},
                [
                    Color.FORE_CYAN,
                    "[",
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
                    Color.FORE_CYAN,
                    ",",
                    Color.NONE,
                    "\n  ",
                    Color.FORE_GREEN,
                    "'x",
                    Color.FORE_BLUE,
                    "\\n",
                    Color.FORE_GREEN,
                    "y'",
                    Color.NONE,
                    "\n",
                    Color.FORE_CYAN,
                    "]",
                ],
            ),
        ],
    )
    def test_repr_hl(self, value, kwargs, expected, ctx):
        r = yuio.string.Repr(value, **kwargs)
        assert _join_consecutive_strings(
            ctx.str(r, multiline=True, highlighted=True)
        ) == _join_consecutive_strings(expected)


class TestTypeRepr:
    _CASES = [
        (None, {}, [Color.NONE, "None"], "None"),
        (list, {}, [Color.NONE, "list"], "list"),
        (list[int], {}, [Color.NONE, "list[int]"], "list[int]"),
        ("explanation", {}, [Color.NONE, "explanation"], "explanation"),
        (
            list[TestRepr],
            {"highlighted": True},
            [
                Color.FORE_BLACK,
                "list",
                Color.FORE_CYAN,
                "[",
                Color.NONE,
                "test.test_string.",
                Color.FORE_BLACK,
                "TestRepr",
                Color.FORE_CYAN,
                "]",
            ],
            "list[test.test_string.TestRepr]",
        ),
        (
            _t.Annotated[list[str], "description"],
            {"highlighted": True},
            [
                Color.NONE,
                "typing.",
                Color.FORE_BLACK,
                "Annotated",
                Color.FORE_CYAN,
                "[",
                Color.FORE_BLACK,
                "list",
                Color.FORE_CYAN,
                "[",
                Color.FORE_BLACK,
                "str",
                Color.FORE_CYAN,
                "],",
                Color.NONE,
                " ",
                Color.FORE_GREEN,
                "'description'",
                Color.FORE_CYAN,
                "]",
            ],
            "typing.Annotated[list[str], 'description']",
        ),
    ]

    _HL_CASES = [
        (list[int], {"highlighted": False}, [Color.NONE, "list[int]"], "list[int]"),
        ("explanation", {}, [Color.NONE, "explanation"], "explanation"),
        (
            list[TestRepr],
            {},
            [
                Color.FORE_BLACK,
                "list",
                Color.FORE_CYAN,
                "[",
                Color.NONE,
                "test.test_string.",
                Color.FORE_BLACK,
                "TestRepr",
                Color.FORE_CYAN,
                "]",
            ],
            "list[test.test_string.TestRepr]",
        ),
    ]

    @pytest.mark.parametrize(("value", "kwargs", "expected", "expected_str"), _CASES)
    def test_repr(self, value, kwargs, expected, expected_str, ctx):
        r = yuio.string.TypeRepr(value, **kwargs)
        assert _join_consecutive_strings(ctx.str(r)) == _join_consecutive_strings(
            expected
        )

    @pytest.mark.parametrize(("value", "kwargs", "expected", "expected_str"), _CASES)
    def test_repr_str(self, value, kwargs, expected, expected_str):
        r = yuio.string.TypeRepr(value, **kwargs)
        assert str(r) == expected_str

    @pytest.mark.parametrize(("value", "kwargs", "expected", "expected_str"), _HL_CASES)
    def test_repr_hl(self, value, kwargs, expected, expected_str, ctx):
        r = yuio.string.TypeRepr(value, **kwargs)
        assert _join_consecutive_strings(
            ctx.str(r, highlighted=True)
        ) == _join_consecutive_strings(expected)

    @pytest.mark.parametrize(("value", "kwargs", "expected", "expected_str"), _HL_CASES)
    def test_repr_hl_str(self, value, kwargs, expected, expected_str):
        r = yuio.string.TypeRepr(value, **kwargs)
        assert str(r) == expected_str


class TestJoinStr:
    _CASES = [
        ((), {}, [], ""),
        (
            ("foo", "bar"),
            {},
            [
                Color.FORE_MAGENTA,
                "foo",
                Color.NONE,
                ", ",
                Color.FORE_MAGENTA,
                "bar",
            ],
            "foo, bar",
        ),
        (
            ("foo", _s(Color.FORE_RED, "bar"), "baz"),
            {},
            [
                Color.FORE_MAGENTA,
                "foo",
                Color.NONE,
                ", ",
                Color.FORE_MAGENTA | Color.FORE_RED,
                "bar",
                Color.NONE,
                ", ",
                Color.FORE_MAGENTA,
                "baz",
            ],
            "foo, bar, baz",
        ),
        (
            ("foo", "bar", "baz"),
            {},
            [
                Color.FORE_MAGENTA,
                "foo",
                Color.NONE,
                ", ",
                Color.FORE_MAGENTA,
                "bar",
                Color.NONE,
                ", ",
                Color.FORE_MAGENTA,
                "baz",
            ],
            "foo, bar, baz",
        ),
        (
            ("foo", "bar", "baz"),
            {"color": None},
            [Color.NONE, "foo, bar, baz"],
            "foo, bar, baz",
        ),
        (
            ("foo", "bar", "baz"),
            {"color": Color.FORE_RED},
            [
                Color.FORE_RED,
                "foo",
                Color.NONE,
                ", ",
                Color.FORE_RED,
                "bar",
                Color.NONE,
                ", ",
                Color.FORE_RED,
                "baz",
            ],
            "foo, bar, baz",
        ),
        (
            ("foo", "bar"),
            {"sep": "; ", "sep_last": "; and ", "sep_two": " and "},
            [
                Color.FORE_MAGENTA,
                "foo",
                Color.NONE,
                " and ",
                Color.FORE_MAGENTA,
                "bar",
            ],
            "foo and bar",
        ),
        (
            ("foo", "bar", "baz"),
            {"sep": "; ", "sep_last": "; and ", "sep_two": " and "},
            [
                Color.FORE_MAGENTA,
                "foo",
                Color.NONE,
                "; ",
                Color.FORE_MAGENTA,
                "bar",
                Color.NONE,
                "; and ",
                Color.FORE_MAGENTA,
                "baz",
            ],
            "foo; bar; and baz",
        ),
        (
            ("foo", "bar", "baz", "qux", "duo"),
            {"sep": "; ", "sep_last": "; and ", "sep_two": " and "},
            [
                Color.FORE_MAGENTA,
                "foo",
                Color.NONE,
                "; ",
                Color.FORE_MAGENTA,
                "bar",
                Color.NONE,
                "; ",
                Color.FORE_MAGENTA,
                "baz",
                Color.NONE,
                "; ",
                Color.FORE_MAGENTA,
                "qux",
                Color.NONE,
                "; and ",
                Color.FORE_MAGENTA,
                "duo",
            ],
            "foo; bar; baz; qux; and duo",
        ),
        (
            (1, 2, 3, 4, 5),
            {"limit": 0},
            [
                Color.FORE_MAGENTA,
                "1",
                Color.NONE,
                ", ",
                Color.FORE_MAGENTA,
                "2",
                Color.NONE,
                ", ",
                Color.FORE_MAGENTA,
                "3",
                Color.NONE,
                ", ",
                Color.FORE_MAGENTA,
                "4",
                Color.NONE,
                ", ",
                Color.FORE_MAGENTA,
                "5",
            ],
            "1, 2, 3, 4, 5",
        ),
        (
            (1, 2, 3, 4, 5),
            {"limit": 1},
            [
                Color.FORE_MAGENTA,
                "1",
                Color.NONE,
                ", +4 more",
            ],
            "1, +4 more",
        ),
        (
            (1, 2, 3, 4, 5),
            {"limit": 2},
            [
                Color.FORE_MAGENTA,
                "1",
                Color.NONE,
                ", ",
                Color.FORE_MAGENTA,
                "2",
                Color.NONE,
                ", +3 more",
            ],
            "1, 2, +3 more",
        ),
        (
            (1, 2, 3, 4, 5),
            {"limit": 3},
            [
                Color.FORE_MAGENTA,
                "1",
                Color.NONE,
                ", ",
                Color.FORE_MAGENTA,
                "2",
                Color.NONE,
                ", ",
                Color.FORE_MAGENTA,
                "3",
                Color.NONE,
                ", +2 more",
            ],
            "1, 2, 3, +2 more",
        ),
        (
            (1, 2, 3, 4, 5),
            {"limit": 4},
            [
                Color.FORE_MAGENTA,
                "1",
                Color.NONE,
                ", ",
                Color.FORE_MAGENTA,
                "2",
                Color.NONE,
                ", ",
                Color.FORE_MAGENTA,
                "3",
                Color.NONE,
                ", ",
                Color.FORE_MAGENTA,
                "4",
                Color.NONE,
                ", ",
                Color.FORE_MAGENTA,
                "5",
            ],
            "1, 2, 3, 4, 5",
        ),
        (
            (1, 2, 3, 4, 5),
            {"limit": 5},
            [
                Color.FORE_MAGENTA,
                "1",
                Color.NONE,
                ", ",
                Color.FORE_MAGENTA,
                "2",
                Color.NONE,
                ", ",
                Color.FORE_MAGENTA,
                "3",
                Color.NONE,
                ", ",
                Color.FORE_MAGENTA,
                "4",
                Color.NONE,
                ", ",
                Color.FORE_MAGENTA,
                "5",
            ],
            "1, 2, 3, 4, 5",
        ),
        (
            (1, 2, 3, 4, 5),
            {"limit": 6},
            [
                Color.FORE_MAGENTA,
                "1",
                Color.NONE,
                ", ",
                Color.FORE_MAGENTA,
                "2",
                Color.NONE,
                ", ",
                Color.FORE_MAGENTA,
                "3",
                Color.NONE,
                ", ",
                Color.FORE_MAGENTA,
                "4",
                Color.NONE,
                ", ",
                Color.FORE_MAGENTA,
                "5",
            ],
            "1, 2, 3, 4, 5",
        ),
        (
            (1, 2, 3, 4, 5),
            {"limit": 2, "limit_msg": "... {n}"},
            [
                Color.FORE_MAGENTA,
                "1",
                Color.NONE,
                ", ",
                Color.FORE_MAGENTA,
                "2",
                Color.NONE,
                "... 3",
            ],
            "1, 2... 3",
        ),
    ]

    @pytest.mark.parametrize(("value", "kwargs", "expected", "expected_str"), _CASES)
    def test_join(self, value, kwargs, expected, expected_str, ctx):
        r = yuio.string.JoinStr(value, **kwargs)
        assert _join_consecutive_strings(ctx.str(r)) == _join_consecutive_strings(
            expected
        )

    @pytest.mark.parametrize(("value", "kwargs", "expected", "expected_str"), _CASES)
    def test_join_str(self, value, kwargs, expected, expected_str):
        r = yuio.string.JoinStr(value, **kwargs)
        assert str(r) == expected_str

    def test_and(self, ctx):
        r = yuio.string.And("", color=None)
        assert _join_consecutive_strings(ctx.str(r)) == []

        r = yuio.string.And("12", color=None)
        assert _join_consecutive_strings(ctx.str(r)) == [
            Color.NONE,
            "1 and 2",
        ]

        r = yuio.string.And("123", color=None)
        assert _join_consecutive_strings(ctx.str(r)) == [
            Color.NONE,
            "1, 2, and 3",
        ]

        r = yuio.string.And("12345", color=None, limit=3)
        assert _join_consecutive_strings(ctx.str(r)) == [
            Color.NONE,
            "1, 2, 3, and 2 more",
        ]

    def test_or(self, ctx):
        r = yuio.string.Or("", color=None)
        assert _join_consecutive_strings(ctx.str(r)) == []

        r = yuio.string.Or("12", color=None)
        assert _join_consecutive_strings(ctx.str(r)) == [
            Color.NONE,
            "1 or 2",
        ]

        r = yuio.string.Or("123", color=None)
        assert _join_consecutive_strings(ctx.str(r)) == [
            Color.NONE,
            "1, 2, or 3",
        ]

        r = yuio.string.Or("12345", color=None, limit=3)
        assert _join_consecutive_strings(ctx.str(r)) == [
            Color.NONE,
            "1, 2, 3, or 2 more",
        ]


class TestJoinRepr:
    _CASES = [
        ((), {}, [], ""),
        (
            ("foo", "bar"),
            {},
            [
                Color.FORE_MAGENTA,
                "'foo'",
                Color.NONE,
                ", ",
                Color.FORE_MAGENTA,
                "'bar'",
            ],
            "'foo', 'bar'",
        ),
        (
            ("foo", "bar", "baz"),
            {},
            [
                Color.FORE_MAGENTA,
                "'foo'",
                Color.NONE,
                ", ",
                Color.FORE_MAGENTA,
                "'bar'",
                Color.NONE,
                ", ",
                Color.FORE_MAGENTA,
                "'baz'",
            ],
            "'foo', 'bar', 'baz'",
        ),
        (
            ("foo", "bar", "baz"),
            {"color": None},
            [Color.NONE, "'foo', 'bar', 'baz'"],
            "'foo', 'bar', 'baz'",
        ),
        (
            ("foo", "bar", "baz"),
            {"color": Color.FORE_RED},
            [
                Color.FORE_RED,
                "'foo'",
                Color.NONE,
                ", ",
                Color.FORE_RED,
                "'bar'",
                Color.NONE,
                ", ",
                Color.FORE_RED,
                "'baz'",
            ],
            "'foo', 'bar', 'baz'",
        ),
        (
            ("foo", "bar"),
            {"sep": "; ", "sep_last": "; and ", "sep_two": " and "},
            [
                Color.FORE_MAGENTA,
                "'foo'",
                Color.NONE,
                " and ",
                Color.FORE_MAGENTA,
                "'bar'",
            ],
            "'foo' and 'bar'",
        ),
        (
            ("foo", "bar", "baz"),
            {"sep": "; ", "sep_last": "; and ", "sep_two": " and "},
            [
                Color.FORE_MAGENTA,
                "'foo'",
                Color.NONE,
                "; ",
                Color.FORE_MAGENTA,
                "'bar'",
                Color.NONE,
                "; and ",
                Color.FORE_MAGENTA,
                "'baz'",
            ],
            "'foo'; 'bar'; and 'baz'",
        ),
        (
            ("foo", "bar", "baz", "qux", "duo"),
            {"sep": "; ", "sep_last": "; and ", "sep_two": " and "},
            [
                Color.FORE_MAGENTA,
                "'foo'",
                Color.NONE,
                "; ",
                Color.FORE_MAGENTA,
                "'bar'",
                Color.NONE,
                "; ",
                Color.FORE_MAGENTA,
                "'baz'",
                Color.NONE,
                "; ",
                Color.FORE_MAGENTA,
                "'qux'",
                Color.NONE,
                "; and ",
                Color.FORE_MAGENTA,
                "'duo'",
            ],
            "'foo'; 'bar'; 'baz'; 'qux'; and 'duo'",
        ),
        (
            (1, 2, 3, 4, 5),
            {"limit": 0},
            [
                Color.FORE_MAGENTA,
                "1",
                Color.NONE,
                ", ",
                Color.FORE_MAGENTA,
                "2",
                Color.NONE,
                ", ",
                Color.FORE_MAGENTA,
                "3",
                Color.NONE,
                ", ",
                Color.FORE_MAGENTA,
                "4",
                Color.NONE,
                ", ",
                Color.FORE_MAGENTA,
                "5",
            ],
            "1, 2, 3, 4, 5",
        ),
        (
            (1, 2, 3, 4, 5),
            {"limit": 1},
            [
                Color.FORE_MAGENTA,
                "1",
                Color.NONE,
                ", +4 more",
            ],
            "1, +4 more",
        ),
        (
            (1, 2, 3, 4, 5),
            {"limit": 2},
            [
                Color.FORE_MAGENTA,
                "1",
                Color.NONE,
                ", ",
                Color.FORE_MAGENTA,
                "2",
                Color.NONE,
                ", +3 more",
            ],
            "1, 2, +3 more",
        ),
        (
            (1, 2, 3, 4, 5),
            {"limit": 3},
            [
                Color.FORE_MAGENTA,
                "1",
                Color.NONE,
                ", ",
                Color.FORE_MAGENTA,
                "2",
                Color.NONE,
                ", ",
                Color.FORE_MAGENTA,
                "3",
                Color.NONE,
                ", +2 more",
            ],
            "1, 2, 3, +2 more",
        ),
        (
            (1, 2, 3, 4, 5),
            {"limit": 4},
            [
                Color.FORE_MAGENTA,
                "1",
                Color.NONE,
                ", ",
                Color.FORE_MAGENTA,
                "2",
                Color.NONE,
                ", ",
                Color.FORE_MAGENTA,
                "3",
                Color.NONE,
                ", ",
                Color.FORE_MAGENTA,
                "4",
                Color.NONE,
                ", ",
                Color.FORE_MAGENTA,
                "5",
            ],
            "1, 2, 3, 4, 5",
        ),
        (
            (1, 2, 3, 4, 5),
            {"limit": 5},
            [
                Color.FORE_MAGENTA,
                "1",
                Color.NONE,
                ", ",
                Color.FORE_MAGENTA,
                "2",
                Color.NONE,
                ", ",
                Color.FORE_MAGENTA,
                "3",
                Color.NONE,
                ", ",
                Color.FORE_MAGENTA,
                "4",
                Color.NONE,
                ", ",
                Color.FORE_MAGENTA,
                "5",
            ],
            "1, 2, 3, 4, 5",
        ),
        (
            (1, 2, 3, 4, 5),
            {"limit": 6},
            [
                Color.FORE_MAGENTA,
                "1",
                Color.NONE,
                ", ",
                Color.FORE_MAGENTA,
                "2",
                Color.NONE,
                ", ",
                Color.FORE_MAGENTA,
                "3",
                Color.NONE,
                ", ",
                Color.FORE_MAGENTA,
                "4",
                Color.NONE,
                ", ",
                Color.FORE_MAGENTA,
                "5",
            ],
            "1, 2, 3, 4, 5",
        ),
        (
            (1, 2, 3, 4, 5),
            {"limit": 2, "limit_msg": "... {n}"},
            [
                Color.FORE_MAGENTA,
                "1",
                Color.NONE,
                ", ",
                Color.FORE_MAGENTA,
                "2",
                Color.NONE,
                "... 3",
            ],
            "1, 2... 3",
        ),
    ]

    @pytest.mark.parametrize(("value", "kwargs", "expected", "expected_str"), _CASES)
    def test_join(self, value, kwargs, expected, expected_str, ctx):
        r = yuio.string.JoinRepr(value, **kwargs)
        assert _join_consecutive_strings(ctx.str(r)) == _join_consecutive_strings(
            expected
        )

    @pytest.mark.parametrize(("value", "kwargs", "expected", "expected_str"), _CASES)
    def test_join_str(self, value, kwargs, expected, expected_str):
        r = yuio.string.JoinRepr(value, **kwargs)
        assert str(r) == expected_str

    def test_and(self, ctx):
        r = yuio.string.JoinRepr.and_("", color=None)
        assert _join_consecutive_strings(ctx.str(r)) == []

        r = yuio.string.JoinRepr.and_("12", color=None)
        assert _join_consecutive_strings(ctx.str(r)) == [
            Color.NONE,
            "'1' and '2'",
        ]

        r = yuio.string.JoinRepr.and_("123", color=None)
        assert _join_consecutive_strings(ctx.str(r)) == [
            Color.NONE,
            "'1', '2', and '3'",
        ]

        r = yuio.string.JoinRepr.and_("12345", color=None, limit=3)
        assert _join_consecutive_strings(ctx.str(r)) == [
            Color.NONE,
            "'1', '2', '3', and 2 more",
        ]

    def test_or(self, ctx):
        r = yuio.string.JoinRepr.or_("", color=None)
        assert _join_consecutive_strings(ctx.str(r)) == []

        r = yuio.string.JoinRepr.or_("12", color=None)
        assert _join_consecutive_strings(ctx.str(r)) == [
            Color.NONE,
            "'1' or '2'",
        ]

        r = yuio.string.JoinRepr.or_("123", color=None)
        assert _join_consecutive_strings(ctx.str(r)) == [
            Color.NONE,
            "'1', '2', or '3'",
        ]

        r = yuio.string.JoinRepr.or_("12345", color=None, limit=3)
        assert _join_consecutive_strings(ctx.str(r)) == [
            Color.NONE,
            "'1', '2', '3', or 2 more",
        ]


class TestStack:
    _CASES = [
        ((), [], ""),
        (("a"), [Color.NONE, "a"], "a"),
        (("a", "b"), [Color.NONE, "a\nb"], "a\nb"),
        (
            (_s(Color.FORE_RED, "a"), "x", _s(Color.FORE_GREEN, "b")),
            [
                Color.FORE_RED,
                "a",
                Color.NONE,
                "\n",
                "x",
                "\n",
                Color.FORE_GREEN,
                "b",
            ],
            "a\nx\nb",
        ),
    ]

    @pytest.mark.parametrize(("args", "expected", "expected_str"), _CASES)
    def test_join(self, args, expected, expected_str, ctx):
        r = yuio.string.Stack(*args)
        assert _join_consecutive_strings(ctx.str(r)) == _join_consecutive_strings(
            expected
        )

    @pytest.mark.parametrize(("args", "expected", "expected_str"), _CASES)
    def test_join_str(self, args, expected, expected_str):
        r = yuio.string.Stack(*args)
        assert str(r) == expected_str


class TestIndent:
    _CASES = [
        ("", {}, [], ""),
        (
            "foo\nbar",
            {},
            [
                NO_WRAP_START,
                Color.NONE,
                "  ",
                NO_WRAP_END,
                "foo\n",
                NO_WRAP_START,
                "  ",
                NO_WRAP_END,
                "bar",
            ],
            "  foo\n  bar",
        ),
        (
            "foo\nbar\n",
            {},
            [
                NO_WRAP_START,
                Color.NONE,
                "  ",
                NO_WRAP_END,
                "foo\n",
                NO_WRAP_START,
                "  ",
                NO_WRAP_END,
                "bar\n",
            ],
            "  foo\n  bar\n",
        ),
        (
            "foo\nbar\nbaz",
            {"indent": 4, "continuation_indent": 2},
            [
                NO_WRAP_START,
                Color.NONE,
                "    ",
                NO_WRAP_END,
                "foo\n",
                NO_WRAP_START,
                "  ",
                NO_WRAP_END,
                "bar\n",
                NO_WRAP_START,
                "  ",
                NO_WRAP_END,
                "baz",
            ],
            "    foo\n  bar\n  baz",
        ),
        (
            "foo\nbar\nbaz",
            {"indent": "> ", "continuation_indent": "| "},
            [
                NO_WRAP_START,
                Color.NONE,
                "> ",
                NO_WRAP_END,
                "foo\n",
                NO_WRAP_START,
                "| ",
                NO_WRAP_END,
                "bar\n",
                NO_WRAP_START,
                "| ",
                NO_WRAP_END,
                "baz",
            ],
            "> foo\n| bar\n| baz",
        ),
        (
            _s("abc\n", Color.FORE_YELLOW, "def\nghi"),
            {
                "indent": _s(Color.FORE_RED, "1"),
                "continuation_indent": _s(Color.FORE_BLUE, "2"),
            },
            [
                NO_WRAP_START,
                Color.FORE_RED,
                "1",
                NO_WRAP_END,
                Color.NONE,
                "abc\n",
                NO_WRAP_START,
                Color.FORE_BLUE,
                "2",
                NO_WRAP_END,
                Color.FORE_YELLOW,
                "def\n",
                NO_WRAP_START,
                Color.FORE_BLUE,
                "2",
                NO_WRAP_END,
                Color.FORE_YELLOW,
                "ghi",
            ],
            "1abc\n2def\n2ghi",
        ),
        (
            yuio.string.Wrap("Some paragraph that will be wrapped at 20 characters"),
            {"indent": ">>> "},
            [
                NO_WRAP_START,
                Color.NONE,
                ">>> Some paragraph\n>>> that will be\n>>> wrapped at 20\n>>> characters",
                NO_WRAP_END,
            ],
            None,
        ),
        (
            yuio.string.Wrap("Some paragraph that will be wrapped at 20 characters"),
            {"indent": ">>> ", "continuation_indent": "  "},
            [
                NO_WRAP_START,
                Color.NONE,
                ">>> Some paragraph\n  that will be\n  wrapped at 20\n  characters",
                NO_WRAP_END,
            ],
            None,
        ),
    ]

    @pytest.mark.parametrize(("value", "kwargs", "expected", "expected_str"), _CASES)
    def test_indent(self, value, kwargs, expected, expected_str, ctx):
        r = yuio.string.Indent(value, **kwargs)
        assert _join_consecutive_strings(ctx.str(r)) == _join_consecutive_strings(
            expected
        )

    @pytest.mark.parametrize(
        ("value", "kwargs", "expected", "expected_str"), _pinned_str(_CASES)
    )
    def test_indent_str(self, value, kwargs, expected, expected_str):
        r = yuio.string.Indent(value, **kwargs)
        assert str(r) == expected_str


class TestMd:
    _CASES = [
        (("",), {}, [], ""),
        (
            ("Hello, world!",),
            {},
            [NO_WRAP_START, Color.NONE, "Hello, world!", NO_WRAP_END],
            "Hello, world!",
        ),
        (
            ("# Hello, world!",),
            {},
            [
                NO_WRAP_START,
                Color(fore=Color.FORE_MAGENTA.fore, bold=False),
                "⣿ ",
                Color.STYLE_BOLD,
                "Hello, world!",
                Color.NONE,
                "\n",
                NO_WRAP_END,
            ],
            None,
        ),
        (
            ("# Hello, world!",),
            {"allow_headings": False},
            [NO_WRAP_START, Color.NONE, "Hello, world!", NO_WRAP_END],
            "Hello, world!",
        ),
        (
            ("Some paragraph that will be wrapped at 20 characters",),
            {},
            [
                NO_WRAP_START,
                Color.NONE,
                "Some paragraph that\nwill be wrapped at\n20 characters",
                NO_WRAP_END,
            ],
            None,
        ),
        (
            ("Some paragraph that will be wrapped at 10 characters",),
            {"width": 10},
            [
                NO_WRAP_START,
                Color.NONE,
                "Some\nparagraph\nthat will\nbe wrapped\nat 10\ncharacters",
                NO_WRAP_END,
            ],
            "Some\nparagraph\nthat will\nbe wrapped\nat 10\ncharacters",
        ),
        (
            ("    Code",),
            {},
            [
                NO_WRAP_START,
                Color.NONE,
                "Code",
                NO_WRAP_END,
            ],
            "Code",
        ),
        (
            ("    Code",),
            {"dedent": False},
            [
                NO_WRAP_START,
                Color.FORE_MAGENTA,
                "    ",
                Color.NONE,
                "Code",
                NO_WRAP_END,
            ],
            None,
        ),
    ]

    @pytest.mark.parametrize(("args", "kwargs", "expected", "expected_str"), _CASES)
    def test_md(self, args, kwargs, expected, expected_str, ctx):
        r = yuio.string.Md(*args, **kwargs)
        assert _join_consecutive_strings(ctx.str(r)) == _join_consecutive_strings(
            expected
        )

    @pytest.mark.parametrize(
        ("args", "kwargs", "expected", "expected_str"), _pinned_str(_CASES)
    )
    def test_md_str(self, args, kwargs, expected, expected_str):
        r = yuio.string.Md(*args, **kwargs)
        assert str(r) == expected_str

    @pytest.mark.parametrize("width", [1, 2, 3, 4, 5, 6, 7, 8, 9])
    @pytest.mark.parametrize(
        "md",
        [
            pytest.param("- z", id="bullet-list"),
            pytest.param("1. z", id="numbered-list"),
            pytest.param("> z", id="quote"),
            pytest.param("> y\n> > z\n", id="nested-quote"),
            pytest.param("# z", id="heading"),
            pytest.param("```\nz\n```\n", id="code-block"),
            pytest.param("z", id="paragraph"),
            pytest.param("```{note}\nz\n```\n", id="admonition"),
            pytest.param("> ```{note}\n> z\n> ```\n", id="quoted-admonition"),
        ],
    )
    def test_md_keeps_content_at_any_width(self, md, width, ctx, line_budget, caplog):
        line_budget(64)

        rendered = str(ctx.str(yuio.string.Md(md, width=width)))

        assert _render_errors(caplog) == []
        assert "z" in rendered


class TestRst:
    _CASES = [
        (("",), {}, [], ""),
        (
            ("Hello, world!",),
            {},
            [NO_WRAP_START, Color.NONE, "Hello, world!", NO_WRAP_END],
            "Hello, world!",
        ),
        (
            ("Hello, world!\n--------------",),
            {},
            [
                NO_WRAP_START,
                Color(fore=Color.FORE_MAGENTA.fore, bold=False),
                "⣿ ",
                Color.STYLE_BOLD,
                "Hello, world!",
                Color.NONE,
                "\n",
                NO_WRAP_END,
            ],
            None,
        ),
        (
            ("Hello, world!\n--------------",),
            {"allow_headings": False},
            [NO_WRAP_START, Color.NONE, "Hello, world!", NO_WRAP_END],
            "Hello, world!",
        ),
        (
            ("Some paragraph that will be wrapped at 20 characters",),
            {},
            [
                NO_WRAP_START,
                Color.NONE,
                "Some paragraph that\nwill be wrapped at\n20 characters",
                NO_WRAP_END,
            ],
            None,
        ),
        (
            ("Some paragraph that will be wrapped at 10 characters",),
            {"width": 10},
            [
                NO_WRAP_START,
                Color.NONE,
                "Some\nparagraph\nthat will\nbe wrapped\nat 10\ncharacters",
                NO_WRAP_END,
            ],
            "Some\nparagraph\nthat will\nbe wrapped\nat 10\ncharacters",
        ),
        (
            ("    Code",),
            {},
            [
                NO_WRAP_START,
                Color.NONE,
                "Code",
                NO_WRAP_END,
            ],
            "Code",
        ),
        (
            ("    Quote",),
            {"dedent": False},
            [
                NO_WRAP_START,
                Color.FORE_MAGENTA,
                ">   ",
                Color.NONE,
                "Quote",
                NO_WRAP_END,
            ],
            None,
        ),
    ]

    @pytest.mark.parametrize(("args", "kwargs", "expected", "expected_str"), _CASES)
    def test_rst(self, args, kwargs, expected, expected_str, ctx):
        r = yuio.string.Rst(*args, **kwargs)
        assert _join_consecutive_strings(ctx.str(r)) == _join_consecutive_strings(
            expected
        )

    @pytest.mark.parametrize(
        ("args", "kwargs", "expected", "expected_str"), _pinned_str(_CASES)
    )
    def test_rst_str(self, args, kwargs, expected, expected_str):
        r = yuio.string.Rst(*args, **kwargs)
        assert str(r) == expected_str

    @pytest.mark.parametrize("width", [1, 2, 3, 4, 5, 6, 7, 8, 9])
    @pytest.mark.parametrize(
        "rst",
        [
            pytest.param("- z", id="bullet-list"),
            pytest.param("1. z", id="numbered-list"),
            pytest.param("y\n\n   z\n", id="quote"),
            pytest.param("z\n-", id="heading"),
            pytest.param(".. code-block:: python\n\n   z\n", id="code-block"),
            pytest.param("z", id="paragraph"),
            pytest.param(".. note::\n\n   z\n", id="admonition"),
            pytest.param(
                ".. note::\n\n   .. tip::\n\n      z\n", id="nested-admonition"
            ),
        ],
    )
    def test_rst_keeps_content_at_any_width(self, rst, width, ctx, line_budget, caplog):
        line_budget(64)

        rendered = str(ctx.str(yuio.string.Rst(rst, width=width)))

        assert _render_errors(caplog) == []
        assert "z" in rendered


class TestHl:
    _CASES = [
        (("",), {}, [], ""),
        (
            ('{"foo": "bar"}',),
            {},
            [yuio.string.NO_WRAP_START, Color.NONE, '{"foo": "bar"}', NO_WRAP_END],
            '{"foo": "bar"}',
        ),
        (
            ('{"foo": "%s"}', "bar"),
            {},
            [yuio.string.NO_WRAP_START, Color.NONE, '{"foo": "bar"}', NO_WRAP_END],
            '{"foo": "bar"}',
        ),
        (
            ('  {"foo": "bar"}',),
            {},
            [yuio.string.NO_WRAP_START, Color.NONE, '{"foo": "bar"}', NO_WRAP_END],
            '{"foo": "bar"}',
        ),
        (
            ('  {"foo": "bar"}',),
            {"dedent": True},
            [yuio.string.NO_WRAP_START, Color.NONE, '{"foo": "bar"}', NO_WRAP_END],
            '{"foo": "bar"}',
        ),
    ]

    @pytest.mark.parametrize(("args", "kwargs", "expected", "expected_str"), _CASES)
    def test_hl(self, args, kwargs, expected, expected_str, ctx):
        r = yuio.string.Hl(*args, syntax="json", **kwargs)
        assert _join_consecutive_strings(ctx.str(r)) == _join_consecutive_strings(
            expected
        )

    @pytest.mark.parametrize(("args", "kwargs", "expected", "expected_str"), _CASES)
    def test_hl_str(self, args, kwargs, expected, expected_str):
        r = yuio.string.Hl(*args, syntax="json", **kwargs)
        assert str(r) == expected_str

    def test_non_string_syntax_raises_eagerly(self):
        class MyHighlighter:
            pass

        with pytest.raises(TypeError, match="syntax must be a syntax name"):
            yuio.string.Hl("code", syntax=MyHighlighter())  # type: ignore


class TestWrap:
    _CASES = [
        ("", {}, [], ""),
        (
            _s("foo", Color.FORE_RED, "bar"),
            {},
            [
                NO_WRAP_START,
                Color.NONE,
                "foo",
                Color.FORE_RED,
                "bar",
                NO_WRAP_END,
            ],
            "foobar",
        ),
        (
            "Some paragraph that will be wrapped at 20 characters",
            {},
            [
                NO_WRAP_START,
                Color.NONE,
                "Some paragraph that\nwill be wrapped at\n20 characters",
                NO_WRAP_END,
            ],
            None,
        ),
        (
            "Some paragraph that will be wrapped at 10 characters",
            {"width": 10},
            [
                NO_WRAP_START,
                Color.NONE,
                "Some\nparagraph\nthat will\nbe wrapped\nat 10\ncharacters",
                NO_WRAP_END,
            ],
            "Some\nparagraph\nthat will\nbe wrapped\nat 10\ncharacters",
        ),
        (
            yuio.string.Wrap("Some paragraph that will be wrapped at 20 characters"),
            {"indent": ">>> "},
            [
                NO_WRAP_START,
                Color.NONE,
                ">>> Some paragraph\n>>> that will be\n>>> wrapped at 20\n>>> characters",
                NO_WRAP_END,
            ],
            None,
        ),
        (
            yuio.string.Wrap("Some paragraph that will be wrapped at 20 characters"),
            {"indent": ">>> ", "continuation_indent": "  "},
            [
                NO_WRAP_START,
                Color.NONE,
                ">>> Some paragraph\n  that will be\n  wrapped at 20\n  characters",
                NO_WRAP_END,
            ],
            None,
        ),
        (
            "Foo\nBar",
            {"indent": 3, "continuation_indent": 4},
            [
                NO_WRAP_START,
                Color.NONE,
                "   Foo\n    Bar",
                NO_WRAP_END,
            ],
            "   Foo\n    Bar",
        ),
        (
            "foo_bar_baz_qux_duo",
            {"overflow": True, "break_long_words": False, "width": 10},
            [
                NO_WRAP_START,
                Color.NONE,
                "foo_bar_b…",
                NO_WRAP_END,
            ],
            None,
        ),
        (
            "foo_bar_baz_qux_duo",
            {"overflow": "!", "break_long_words": False, "width": 10},
            [
                NO_WRAP_START,
                Color.NONE,
                "foo_bar_b!",
                NO_WRAP_END,
            ],
            "foo_bar_b!",
        ),
    ]

    @pytest.mark.parametrize(("value", "kwargs", "expected", "expected_str"), _CASES)
    def test_wrap(self, value, kwargs, expected, expected_str, ctx):
        r = yuio.string.Wrap(value, **kwargs)
        assert _join_consecutive_strings(ctx.str(r)) == _join_consecutive_strings(
            expected
        )

    @pytest.mark.parametrize(
        ("value", "kwargs", "expected", "expected_str"), _pinned_str(_CASES)
    )
    def test_wrap_str(self, value, kwargs, expected, expected_str):
        r = yuio.string.Wrap(value, **kwargs)
        assert str(r) == expected_str


class TestUnlimitedWidth:
    def _ctx(self, ostream, width):
        return ReprContext(
            term=yuio.term.Term(ostream), theme=yuio.theme.Theme(), width=width
        )

    def test_a_bare_context_has_no_width(self, ostream):
        assert self._ctx(ostream, None).width is None

    def test_with_settings_none_means_unlimited(self, ostream):
        ctx = self._ctx(ostream, 20)
        with ctx.with_settings(width=None):
            assert ctx.width is None
        assert ctx.width == 20

    def test_with_settings_missing_inherits(self, ostream):
        ctx = self._ctx(ostream, 20)
        with ctx.with_settings(width=yuio.MISSING):
            assert ctx.width == 20

    def test_an_unlimited_wrap_is_one_line(self, ostream):
        ctx = self._ctx(ostream, None)
        text = "word " * 100
        assert str(ctx.str(yuio.string.Wrap(text.strip()))) == text.strip()

    def test_an_explicit_none_on_wrap_is_unlimited(self, ostream):
        ctx = self._ctx(ostream, 5)
        assert (
            str(ctx.str(yuio.string.Wrap("aaa bbb ccc", width=None))) == "aaa bbb ccc"
        )

    def test_an_unlimited_ruler_is_eighty_wide(self, ostream):
        ctx = self._ctx(ostream, None)
        assert len(str(ctx.str(yuio.string.Hr(middle="-")))) == 80

    def test_an_explicit_none_on_hr_is_eighty_wide(self, ostream):
        ctx = self._ctx(ostream, 20)
        assert len(str(ctx.str(yuio.string.Hr(middle="-", width=None)))) == 80

    def test_indent_under_unlimited_width_does_not_wrap(self, ostream):
        ctx = self._ctx(ostream, None)
        text = "word " * 50
        rendered = str(ctx.str(yuio.string.Indent(text.strip(), indent=2)))
        assert rendered == "  " + text.strip()

    def test_markdown_under_unlimited_width_does_not_wrap(self, ostream):
        ctx = self._ctx(ostream, None)
        text = "word " * 50
        rendered = str(ctx.str(yuio.string.Md(text.strip())))
        assert "\n" not in rendered

    def test_colorized_string_wraps_on_nothing_but_newlines_when_unlimited(self):
        lines = yuio.string.ColorizedString("a b\nc d").wrap(None)
        assert [str(line) for line in lines] == ["a b", "c d"]

    def test_a_dummy_context_is_eighty_wide(self):
        assert ReprContext.make_dummy().width is None


class TestWithBaseColor:
    _CASES = [
        ("", None, [], ""),
        ("", Color.FORE_RED, [], ""),
        ("foo", None, [Color.NONE, "foo"], "foo"),
        ("foo", Color.FORE_RED, [Color.FORE_RED, "foo"], "foo"),
        ("foo", "code", [Color.FORE_MAGENTA, "foo"], "foo"),
        (
            _s(Color.STYLE_BOLD, "bold", Color.FORE_RED, "red"),
            None,
            [Color.STYLE_BOLD, "bold", Color.FORE_RED, "red"],
            "boldred",
        ),
        (
            _s(Color.STYLE_BOLD, "bold", Color.FORE_RED, "red"),
            Color.FORE_RED,
            [Color.FORE_RED | Color.STYLE_BOLD, "bold", Color.FORE_RED, "red"],
            "boldred",
        ),
        (
            _s(Color.STYLE_BOLD, "bold", Color.FORE_RED, "red"),
            "code",
            [Color.FORE_MAGENTA | Color.STYLE_BOLD, "bold", Color.FORE_RED, "red"],
            "boldred",
        ),
    ]

    @pytest.mark.parametrize(("value", "color", "expected", "expected_str"), _CASES)
    def test_with_base_color(self, value, color, expected, expected_str, ctx):
        r = yuio.string.WithBaseColor(value, base_color=color)
        assert _join_consecutive_strings(ctx.str(r)) == _join_consecutive_strings(
            expected
        )

    @pytest.mark.parametrize(("value", "color", "expected", "expected_str"), _CASES)
    def test_with_base_color_str(self, value, color, expected, expected_str):
        r = yuio.string.WithBaseColor(value, base_color=color)
        assert str(r) == expected_str

    class TestLink:
        _CASES = [
            ("", "https://a.com", []),
            (
                "foo",
                "https://a.com",
                [LinkMarker("https://a.com"), Color.NONE, "foo"],
            ),
            (
                _s(Color.FORE_RED, "red"),
                "https://a.com",
                [LinkMarker("https://a.com"), Color.FORE_RED, "red"],
            ),
        ]

        @pytest.mark.parametrize(("value", "url", "expected"), _CASES)
        def test_link(self, value, url, expected, ctx):
            r = yuio.string.Link(value, url=url)
            assert _join_consecutive_strings(ctx.str(r)) == _join_consecutive_strings(
                expected
            )

        def test_link_str(self):
            # Plain `str()` has no link support, so the URL follows in brackets.
            assert str(yuio.string.Link("foo", url="https://a.com")) == (
                "foo [https://a.com]"
            )

        def test_link_no_colors(self, ostream):
            ctx = ReprContext(
                term=yuio.term.Term(ostream),
                theme=yuio.theme.Theme(),
                width=80,
            )
            r = yuio.string.Link("foo", url="https://a.com")
            # When colors/links are not supported, Link appends the URL in brackets.
            expected = [
                Color.NONE,
                "foo ",
                NO_WRAP_START,
                "[https://a.com]",
                NO_WRAP_END,
            ]
            assert _join_consecutive_strings(ctx.str(r)) == _join_consecutive_strings(
                expected
            )


class _BoxTheme(yuio.theme.Theme):
    rules = {"box[kind=a]": Color.FORE_BLUE, "box[kind=a] note": Color.FORE_RED}


def _drawn(color: Color) -> str:
    return color.as_code(yuio.term.ColorSupport.ANSI_TRUE)


class TestInScope:
    def test_renders_its_message_inside_the_scope(self):
        ctx = colored_ctx(_BoxTheme())
        node = ctx._scope
        msg = yuio.string.Format("y <c note>x</c>")
        text = ctx.str(yuio.string.InScope(msg, "box", kind="a"))
        assert color_at(text, "y") == _drawn(Color.FORE_BLUE)
        assert color_at(text, "x") == _drawn(Color.FORE_RED)
        assert ctx._scope is node

    def test_an_attribute_no_rule_tests_matches_nothing(self):
        text = colored_ctx(_BoxTheme()).str(yuio.string.InScope("y", "box", kind="b"))
        assert color_at(text, "y") == _drawn(Color.NONE)

    def test_a_number_format_applies_to_the_wrapped_number(self):
        value = yuio.string.InScope(yuio.string.Printable(2.55), "box", kind="a")
        text = colored_ctx(_BoxTheme()).str(yuio.string.Format("%6.1f", value))
        assert str(text) == "   2.5"
        assert color_at(text, "2.5") == _drawn(Color.FORE_BLUE)

    def test_str_is_the_plain_message(self):
        assert str(yuio.string.InScope("text", "box", kind="a")) == "text"

    def test_a_chain_of_scopes(self):
        class Theme(yuio.theme.Theme):
            rules = {
                "box[kind=a] > row[n=1]": Color.FORE_RED,
                "row[n=1]": Color.FORE_BLUE,
            }

        ctx = colored_ctx(Theme())
        for msg in [
            yuio.string.InScope("y", ("box", {"kind": "a"}), ("row", {"n": 1})),
            yuio.string.InScope(yuio.string.InScope("y", "row", n=1), "box", kind="a"),
        ]:
            assert color_at(ctx.str(msg), "y") == _drawn(Color.FORE_RED)
        text = ctx.str(yuio.string.InScope("y", "box", "row", n=1))
        assert color_at(text, "y") == _drawn(Color.FORE_BLUE)

    def test_repr_shows_the_arguments(self):
        assert (
            repr(yuio.string.InScope("y", ("box", {"kind": "a"}), "row"))
            == "InScope('y', ('box', {'kind': 'a'}), 'row')"
        )
        assert (
            repr(yuio.string.InScope("y", "box", "row", n=1))
            == "InScope('y', 'box', 'row', n=1)"
        )

    @pytest.mark.parametrize(("scopes", "attrs", "error"), BAD_SCOPES)
    def test_a_bad_scope_raises_when_the_wrapper_is_made(self, scopes, attrs, error):
        with pytest.raises(error):
            yuio.string.InScope("text", *scopes, **attrs)


class TestHr:
    _HR_KWARGS_1 = {
        "left_start": "<",
        "left_middle": "-",
        "left_end": ">",
        "middle": "~",
        "right_start": "[",
        "right_middle": "=",
        "right_end": "]",
    }
    _HR_KWARGS_2 = {
        "left_start": "<<",
        "left_middle": "@#",
        "left_end": ">>",
        "middle": "~^",
        "right_start": "[[",
        "right_middle": "=-",
        "right_end": "]]",
    }

    _CASES = [
        (
            "",
            {},
            [
                NO_WRAP_START,
                Color.FORE_MAGENTA,
                "────────────────────",
                NO_WRAP_END,
            ],
            None,
        ),
        (
            "foo",
            {},
            [
                NO_WRAP_START,
                Color.FORE_MAGENTA,
                "───────╴",
                Color.NONE,
                "foo",
                Color.FORE_MAGENTA,
                "╶────────",
                NO_WRAP_END,
            ],
            None,
        ),
        (
            "foo\nbar",
            {},
            [
                NO_WRAP_START,
                Color.FORE_MAGENTA,
                "───────╴",
                Color.NONE,
                "foo",
                Color.FORE_MAGENTA,
                "╶────────",
                Color.NONE,
                "\n",
                Color.FORE_MAGENTA,
                "───────╴",
                Color.NONE,
                "bar",
                Color.FORE_MAGENTA,
                "╶────────",
                NO_WRAP_END,
            ],
            None,
        ),
        (
            "foo",
            {"weight": 0},
            [
                NO_WRAP_START,
                Color.FORE_MAGENTA,
                "        ",
                Color.NONE,
                "foo",
                Color.FORE_MAGENTA,
                "         ",
                NO_WRAP_END,
            ],
            None,
        ),
        (
            "foo",
            {"weight": 2},
            [
                NO_WRAP_START,
                Color.FORE_MAGENTA,
                "━━━━━━━╸",
                Color.NONE,
                "foo",
                Color.FORE_MAGENTA,
                "╺━━━━━━━━",
                NO_WRAP_END,
            ],
            None,
        ),
        (
            "foo",
            {"width": 3},
            [
                NO_WRAP_START,
                Color.NONE,
                "foo",
                NO_WRAP_END,
            ],
            "foo",
        ),
        (
            "foo",
            {"width": 5},
            [
                NO_WRAP_START,
                Color.FORE_MAGENTA,
                "╴",
                Color.NONE,
                "foo",
                Color.FORE_MAGENTA,
                "╶",
                NO_WRAP_END,
            ],
            None,
        ),
        (
            "foo",
            {"width": 7},
            [
                NO_WRAP_START,
                Color.FORE_MAGENTA,
                "─╴",
                Color.NONE,
                "foo",
                Color.FORE_MAGENTA,
                "╶─",
                NO_WRAP_END,
            ],
            None,
        ),
        (
            "foobar",
            {"width": 7},
            [
                NO_WRAP_START,
                Color.NONE,
                "foobar",
                Color.FORE_MAGENTA,
                "╶",
                NO_WRAP_END,
            ],
            None,
        ),
        (
            "foobarbaz",
            {"width": 7},
            [
                NO_WRAP_START,
                Color.NONE,
                "foobar…",
                NO_WRAP_END,
            ],
            None,
        ),
        (
            "foobarbaz",
            {"width": 7, "overflow": ""},
            [
                NO_WRAP_START,
                Color.NONE,
                "foobarb",
                NO_WRAP_END,
            ],
            "foobarb",
        ),
        (
            "foobarbaz",
            {"width": 7, "overflow": False},
            [
                NO_WRAP_START,
                Color.NONE,
                "foobarbaz",
                NO_WRAP_END,
            ],
            "foobarbaz",
        ),
        (
            "",
            _HR_KWARGS_1,
            [
                NO_WRAP_START,
                Color.FORE_MAGENTA,
                "<~~~~~~~~~~~~~~~~~~]",
                NO_WRAP_END,
            ],
            None,
        ),
        (
            "foo",
            _HR_KWARGS_1,
            [
                NO_WRAP_START,
                Color.FORE_MAGENTA,
                "<------>",
                Color.NONE,
                "foo",
                Color.FORE_MAGENTA,
                "[=======]",
                NO_WRAP_END,
            ],
            None,
        ),
        (
            "",
            _HR_KWARGS_2,
            [
                NO_WRAP_START,
                Color.FORE_MAGENTA,
                "<<~^~^~^~^~^~^~^~^]]",
                NO_WRAP_END,
            ],
            None,
        ),
        (
            "",
            {**_HR_KWARGS_2, "width": 19},
            [
                NO_WRAP_START,
                Color.FORE_MAGENTA,
                "<<~^~^~^~^~^~^~^]] ",
                NO_WRAP_END,
            ],
            "<<~^~^~^~^~^~^~^]] ",
        ),
        (
            "",
            {**_HR_KWARGS_2, "width": 18},
            [
                NO_WRAP_START,
                Color.FORE_MAGENTA,
                "<<~^~^~^~^~^~^~^]]",
                NO_WRAP_END,
            ],
            "<<~^~^~^~^~^~^~^]]",
        ),
        (
            "",
            {**_HR_KWARGS_2, "width": 5},
            [
                NO_WRAP_START,
                Color.FORE_MAGENTA,
                "<<]] ",
                NO_WRAP_END,
            ],
            "<<]] ",
        ),
        (
            "",
            {**_HR_KWARGS_2, "width": 4},
            [
                NO_WRAP_START,
                Color.FORE_MAGENTA,
                "<<]]",
                NO_WRAP_END,
            ],
            "<<]]",
        ),
        (
            "",
            {**_HR_KWARGS_2, "width": 3},
            [
                NO_WRAP_START,
                Color.FORE_MAGENTA,
                "<< ",
                NO_WRAP_END,
            ],
            "<< ",
        ),
        (
            "",
            {**_HR_KWARGS_2, "width": 1},
            [
                NO_WRAP_START,
                Color.FORE_MAGENTA,
                " ",
                NO_WRAP_END,
            ],
            " ",
        ),
        (
            "foo",
            _HR_KWARGS_2,
            [
                NO_WRAP_START,
                Color.FORE_MAGENTA,
                "<<@#@#>>",
                Color.NONE,
                "foo",
                Color.FORE_MAGENTA,
                " [[=-=-]]",
                NO_WRAP_END,
            ],
            None,
        ),
        (
            "foo",
            {**_HR_KWARGS_2, "width": 19},
            [
                NO_WRAP_START,
                Color.FORE_MAGENTA,
                "<<@#@#>>",
                Color.NONE,
                "foo",
                Color.FORE_MAGENTA,
                "[[=-=-]]",
                NO_WRAP_END,
            ],
            "<<@#@#>>foo[[=-=-]]",
        ),
        (
            "foo",
            {**_HR_KWARGS_2, "width": 15},
            [
                NO_WRAP_START,
                Color.FORE_MAGENTA,
                "<<@#>>",
                Color.NONE,
                "foo",
                Color.FORE_MAGENTA,
                "[[=-]]",
                NO_WRAP_END,
            ],
            "<<@#>>foo[[=-]]",
        ),
        (
            "foo",
            {**_HR_KWARGS_2, "width": 11},
            [
                NO_WRAP_START,
                Color.FORE_MAGENTA,
                "<<>>",
                Color.NONE,
                "foo",
                Color.FORE_MAGENTA,
                "[[]]",
                NO_WRAP_END,
            ],
            "<<>>foo[[]]",
        ),
        (
            "foo",
            {**_HR_KWARGS_2, "width": 10},
            [
                NO_WRAP_START,
                Color.FORE_MAGENTA,
                ">> ",
                Color.NONE,
                "foo",
                Color.FORE_MAGENTA,
                "[[]]",
                NO_WRAP_END,
            ],
            ">> foo[[]]",
        ),
        (
            "foo",
            {**_HR_KWARGS_2, "width": 9},
            [
                NO_WRAP_START,
                Color.FORE_MAGENTA,
                ">> ",
                Color.NONE,
                "foo",
                Color.FORE_MAGENTA,
                " [[",
                NO_WRAP_END,
            ],
            ">> foo [[",
        ),
        (
            "foo",
            {**_HR_KWARGS_2, "width": 5},
            [
                NO_WRAP_START,
                Color.FORE_MAGENTA,
                " ",
                Color.NONE,
                "foo",
                Color.FORE_MAGENTA,
                " ",
                NO_WRAP_END,
            ],
            " foo ",
        ),
    ]

    @pytest.mark.parametrize(("value", "kwargs", "expected", "expected_str"), _CASES)
    def test_hr(self, value, kwargs, expected, expected_str, ctx):
        r = yuio.string.Hr(value, **kwargs)
        assert _join_consecutive_strings(ctx.str(r)) == _join_consecutive_strings(
            expected
        )

    @pytest.mark.parametrize(
        ("value", "kwargs", "expected", "expected_str"), _pinned_str(_CASES)
    )
    def test_hr_str(self, value, kwargs, expected, expected_str):
        r = yuio.string.Hr(value, **kwargs)
        assert str(r) == expected_str

    def test_hr_no_args(self, ctx):
        r = yuio.string.Hr()
        assert _join_consecutive_strings(ctx.str(r)) == _join_consecutive_strings(
            [NO_WRAP_START, Color.FORE_MAGENTA, "────────────────────", NO_WRAP_END]
        )


class TestPlural:
    @pytest.mark.parametrize(
        ("n", "one", "other", "kwargs", "expected"),
        [
            pytest.param(
                1,
                "item",
                None,
                {},
                "item",
                id="one-default-other",
            ),
            pytest.param(
                2,
                "item",
                None,
                {},
                "items",
                id="other-default-other",
            ),
            pytest.param(
                0,
                "item",
                None,
                {},
                "items",
                id="zero-default-other",
            ),
            pytest.param(
                1,
                "item",
                "items",
                {},
                "item",
                id="one-explicit-other",
            ),
            pytest.param(
                2,
                "item",
                "items",
                {},
                "items",
                id="other-explicit-other",
            ),
            pytest.param(
                1,
                "{n} item",
                "{n} items",
                {},
                "1 item",
                id="one-with-n",
            ),
            pytest.param(
                5,
                "{n} item",
                "{n} items",
                {},
                "5 items",
                id="other-with-n",
            ),
            pytest.param(
                -1,
                "item",
                "items",
                {},
                "item",
                id="negative-one",
            ),
            pytest.param(
                -5,
                "item",
                "items",
                {},
                "items",
                id="negative-other",
            ),
            pytest.param(
                1.0,
                "item",
                "items",
                {},
                "item",
                id="float-one",
            ),
            pytest.param(
                1.5,
                "item",
                "items",
                {},
                "items",
                id="float-other",
            ),
        ],
    )
    def test_plural(self, n, one, other, kwargs, expected, ctx):
        if other is None:
            r = yuio.string.Plural(n, one, **kwargs)
        else:
            r = yuio.string.Plural(n, one, other, **kwargs)
        assert str(r) == expected
        assert _join_consecutive_strings(
            ctx.str(r)._parts
        ) == _join_consecutive_strings([Color.NONE, expected])

    def test_plural_custom_key(self, ctx):
        # Lithuanian plural rules (simplified)
        lt_plural_key = lambda n: (
            "one"
            if n % 10 == 1 and not 11 <= n % 100 <= 19
            else "few"
            if 2 <= n % 10 <= 9 and not 11 <= n % 100 <= 19
            else "other"
        )

        r = yuio.string.Plural(
            1,
            one="{n} obuolys",
            few="{n} obuoliai",
            other="{n} obuolių",
            key=lt_plural_key,
        )
        assert str(r) == "1 obuolys"

        r = yuio.string.Plural(
            2,
            one="{n} obuolys",
            few="{n} obuoliai",
            other="{n} obuolių",
            key=lt_plural_key,
        )
        assert str(r) == "2 obuoliai"

        r = yuio.string.Plural(
            10,
            one="{n} obuolys",
            few="{n} obuoliai",
            other="{n} obuolių",
            key=lt_plural_key,
        )
        assert str(r) == "10 obuolių"


class TestOrdinal:
    @pytest.mark.parametrize(
        ("n", "expected"),
        [
            (1, "1st"),
            (2, "2nd"),
            (3, "3rd"),
            (4, "4th"),
            (5, "5th"),
            (10, "10th"),
            (11, "11th"),
            (12, "12th"),
            (13, "13th"),
            (21, "21st"),
            (22, "22nd"),
            (23, "23rd"),
            (24, "24th"),
            (100, "100th"),
            (101, "101st"),
            (102, "102nd"),
            (103, "103rd"),
            (111, "111th"),
            (112, "112th"),
            (113, "113th"),
        ],
    )
    def test_ordinal(self, n, expected, ctx):
        r = yuio.string.Ordinal(n)
        assert str(r) == expected
        assert _join_consecutive_strings(
            ctx.str(r)._parts
        ) == _join_consecutive_strings([Color.NONE, expected])


_RENDER_WITHOUT_THE_OUTPUT_LAYER = """
    import json
    import signal
    import sys
    import threading

    import yuio.string

    def sigcont():
        return repr(signal.getsignal(signal.SIGCONT)) if hasattr(signal, "SIGCONT") else None

    threads_before = sorted(t.name for t in threading.enumerate())
    sigcont_before = sigcont()

    rendered = str(yuio.string.Hr())

    print(json.dumps({
        "rendered": rendered,
        "output_layer_imported": "yuio.io" in sys.modules,
        "threads_before": threads_before,
        "threads_after": sorted(t.name for t in threading.enumerate()),
        "sigcont_before": sigcont_before,
        "sigcont_after": sigcont(),
    }))
    """


@pytest.fixture(scope="module")
def isolated(tmp_path_factory: pytest.TempPathFactory) -> dict[str, _t.Any]:
    return json.loads(
        run_isolated_snippet(
            _RENDER_WITHOUT_THE_OUTPUT_LAYER,
            tmp_path_factory.mktemp("render_without_the_output_layer"),
        )
    )


class TestStrWithoutTheOutputLayer:
    def test_renders_with_no_capabilities(self, isolated: dict[str, _t.Any]):
        # With no capabilities the ruler has no glyph, so it renders as spaces.
        assert isolated["rendered"] == " " * 80

    def test_does_not_import_the_output_layer(self, isolated: dict[str, _t.Any]):
        assert isolated["output_layer_imported"] is False

    def test_starts_no_thread(self, isolated: dict[str, _t.Any]):
        assert isolated["threads_after"] == isolated["threads_before"] == ["MainThread"]

    def test_installs_no_signal_handler(self, isolated: dict[str, _t.Any]):
        assert isolated["sigcont_after"] == isolated["sigcont_before"]


RED, GREEN, BLUE = Color.FORE_RED, Color.FORE_GREEN, Color.FORE_BLUE
BOLD, DIM = Color.STYLE_BOLD, Color.STYLE_DIM
PALETTE = {"red": RED, "green": GREEN, "blue": BLUE, "bold": BOLD, "dim": DIM}


def make_ctx(rules, /, *, colors=PALETTE, is_unicode=True):
    theme = type("Themed", (yuio.theme.Theme,), {"rules": rules, "colors": colors})()
    term = make_term(io.StringIO(), io.StringIO(), is_unicode=is_unicode)
    return yuio.string.ReprContext(term=term, theme=theme, width=80)


class TestScopes:
    def test_a_scope_opens_and_closes(self):
        ctx = make_ctx({"msg[tag=info]": "red"})
        assert ctx.get(COLOR) == Color.NONE
        with ctx.scope("msg", tag="info"):
            assert ctx.get(COLOR) == RED
        assert ctx.get(COLOR) == Color.NONE

    @pytest.mark.parametrize("name", ["term", "theme"])
    def test_a_context_keeps_its_terminal_and_theme(self, name):
        ctx = make_ctx({})
        with pytest.raises(AttributeError):
            setattr(ctx, name, getattr(make_ctx({}), name))

    def test_an_exception_closes_the_scope(self):
        ctx = make_ctx({"a": "red"})
        with pytest.raises(RuntimeError):
            with ctx.scope("a"):
                raise RuntimeError
        assert ctx.get(COLOR) == Color.NONE

    def test_an_integer_attribute_matches_its_text(self):
        ctx = make_ctx({"heading[level=1]": "red"})
        with ctx.scope("heading", level=1):
            assert ctx.get(COLOR) == RED

    def test_none_leaves_an_attribute_out(self):
        ctx = make_ctx({"option": "bold", "option[selected=no]": "red"})
        with ctx.scope("option"):
            bare = ctx._scope
        with ctx.scope("option", selected=None):
            assert ctx._scope is bare
            assert ctx.get(COLOR) == BOLD
        with ctx.scope("option", selected="no"):
            assert ctx.get(COLOR) == BOLD | RED

    def test_name_can_be_an_attribute(self):
        ctx = make_ctx({"role[name=kbd]": "red"})
        with ctx.scope("role", name="kbd"):
            assert ctx.get(COLOR) == RED

    @pytest.mark.parametrize("name", ["msg/text", "a B", "A"])
    def test_a_scope_name_must_be_a_name(self, name):
        ctx = make_ctx({})
        for _ in range(2):
            with pytest.raises(ValueError):
                with ctx.scope(name):
                    pass

    @pytest.mark.parametrize("attr", ["Tag", "a-b", "_x", "1a"])
    def test_an_attribute_name_must_be_an_attribute_name(self, attr):
        ctx = make_ctx({})
        with ctx.scope("msg"):
            outer = ctx._scope
            for _ in range(2):
                with pytest.raises(ValueError, match="attribute name"):
                    with ctx.scope("note", **{attr: "x"}):
                        pass
                assert ctx._scope is outer

    def test_an_odd_attribute_value_opens_a_scope_no_test_matches(self):
        ctx = make_ctx({"msg": "bold", "msg[tag=x]": "red"})
        with ctx.scope("msg", tag="a b]"):
            assert ctx.get(COLOR) == BOLD

    @pytest.mark.parametrize(
        ("scopes", "attrs", "one_by_one"),
        [
            ([], {}, []),
            (["a", "b"], {}, [("a", {}), ("b", {})]),
            (["a", "b"], {"x": 1}, [("a", {}), ("b", {"x": 1})]),
            (
                [("a", {"x": 1, "y": None}), RED, "b"],
                {},
                [("a", {"x": "1"}), (RED, {}), ("b", {})],
            ),
        ],
    )
    def test_each_scope_opens_inside_the_one_before(self, scopes, attrs, one_by_one):
        ctx = make_ctx({})
        for outer in [ctx, ctx.scope("z")]:
            nested = outer
            for scope, its_attrs in one_by_one:
                nested = nested.scope(scope, **its_attrs)
            assert outer.scope(*scopes, **attrs)._scope == nested._scope

    @pytest.mark.parametrize(("scopes", "attrs", "error"), BAD_SCOPES)
    def test_a_bad_scope_raises(self, scopes, attrs, error):
        ctx = make_ctx({})
        with pytest.raises(error):
            ctx.scope(*scopes, **attrs)

    @pytest.mark.parametrize("text", ["a b", "a  b"])
    def test_color_text_opens_each_name_inside_the_one_before(self, text):
        ctx = make_ctx({"a": "bold", "a > b": "red"})
        assert ctx.get_color(text) == BOLD | RED
        for msg in [
            yuio.string.WithBaseColor("x", base_color=text),
            yuio.string.JoinStr(["x"], color=text),
            yuio.string.Format(f"<c {text}>x</c>"),
        ]:
            assert color_at(ctx.str(msg), "x") == _drawn(BOLD | RED)
        res = yuio.string.colorize("x", ctx=ctx, default_color=text)
        assert color_at(res, "x") == _drawn(BOLD | RED)

    def test_a_color_is_laid_over_the_chain_and_selectors_do_not_see_it(self):
        ctx = make_ctx({"a": "bold", "a > b": "dim"})
        with ctx.scope("a").scope(RED):
            assert ctx.get(COLOR) == BOLD | RED
            with ctx.scope("b"):
                assert ctx.get(COLOR) == BOLD | RED | DIM

    def test_an_enum_member_is_tested_as_its_value(self):
        class Level(enum.IntEnum):
            ONE = 1

        ctx = make_ctx({"heading[level=1]": "red"})
        with ctx.scope("heading", level=Level.ONE):
            assert ctx.get(COLOR) == RED

    def test_get_color_reads_a_leaf_without_opening_it(self):
        ctx = make_ctx({"task marker": "red", "task": "bold"})
        with ctx.scope("task"):
            assert ctx.get_color("marker") == BOLD | RED
            assert ctx.get(COLOR) == BOLD
            assert ctx.get_color(GREEN) == BOLD | GREEN

    def test_a_scope_reads_slots_without_opening(self):
        rules = {
            "hl[syntax=x] flag": ["red", MARKER("▲ ", ascii="! ")],
            "hl": ["bold", MARKER("# ")],
        }
        for is_unicode, marker in [(True, "▲ "), (False, "! ")]:
            ctx = make_ctx(rules, is_unicode=is_unicode)
            key = ctx.cache_key
            hl = ctx.scope("hl", syntax="x")
            assert (hl.get(COLOR), hl.get(MARKER)) == (BOLD, "# ")
            assert hl.get_color("flag") == BOLD | RED
            assert hl.scope("flag").get(COLOR) == BOLD | RED
            assert hl.scope("flag").get(MARKER) == marker
            assert ctx.cache_key == key

    def test_a_scope_opens_and_reads_where_it_was_made(self):
        ctx = make_ctx({"a": "bold", "b": "red", "b a": "dim"})
        root = ctx.cache_key
        a = ctx.scope("a")
        with ctx.scope("b"):
            b = ctx.cache_key
            with a:
                assert ctx.get(COLOR) == a.get(COLOR) == BOLD
            assert ctx.cache_key == b
        assert ctx.cache_key == root

    def test_a_scope_opened_twice_closes_twice(self):
        ctx = make_ctx({"a": "bold"})
        root = ctx.cache_key
        a = ctx.scope("a")
        with a:
            with a:
                assert ctx.get(COLOR) == BOLD
            assert ctx.get(COLOR) == BOLD
        assert ctx.cache_key == root

    def test_get_reads_a_slot_in_the_terminals_form(self):
        rules = {"q": MARKER("▲ ", ascii="! ")}
        for is_unicode, expected in [(True, "▲ "), (False, "! ")]:
            ctx = make_ctx(rules, is_unicode=is_unicode)
            assert ctx.get(MARKER) == ""
            with ctx.scope("q"):
                assert ctx.get(MARKER) == expected

    @pytest.mark.parametrize(
        "spec", ["msg/text:info", "task/log", "log:info", "#ff8800", "bg#202020"]
    )
    def test_a_path_or_a_color_code_is_not_a_name(self, spec):
        ctx = make_ctx({})
        with pytest.raises(ValueError):
            ctx.get_color(spec)
        with pytest.raises(ValueError):
            with ctx.scope(spec):
                pass

    @pytest.mark.parametrize(
        "body",
        [
            "msg/text:info",
            "hl/flag:sh-usage",
            "1x",
            "Foo",
            "",
            "bold msg/text:info",
            "bold 1x",
            "bold Foo",
        ],
    )
    def test_a_tag_that_is_not_a_list_of_names_prints_as_written(self, body):
        ctx = make_ctx({})
        assert str(yuio.string.colorize(f"<c {body}>x</c>", ctx=ctx)) == f"<c {body}>x"
        assert yuio.string.strip_color_tags(f"<c {body}>x</c>") == f"<c {body}>x"

    def test_text_starting_with_c_after_an_angle_bracket_prints_as_written(self):
        ctx = make_ctx({})
        assert str(yuio.string.colorize("a <config> b</c>", ctx=ctx)) == "a <config> b"
        assert yuio.string.strip_color_tags("a <config> b</c>") == "a <config> b"

    @pytest.mark.parametrize("spec", ["#ff8800", "msg/text:info"])
    def test_a_color_code_or_path_where_a_color_is_named_raises(self, spec):
        ctx = make_ctx({})
        with pytest.raises(ValueError):
            yuio.string.colorize("x", ctx=ctx, default_color=spec)
        # `ctx.str` would render the error in place of the text.
        with pytest.raises(ValueError):
            yuio.string.WithBaseColor("x", base_color=spec).__colorized_str__(ctx)
        with pytest.raises(ValueError):
            yuio.string.JoinStr(["x"], color=spec).__colorized_str__(ctx)

    def test_loose_spacing_in_a_color_string_does_not_matter(self):
        ctx = make_ctx({})
        assert ctx.get_color(" bold  red ") == BOLD | RED
        assert ctx.get_color("bold\tred") == BOLD | RED
        assert ctx.get_color("") == Color.NONE
        assert ctx.get_color("  ") == Color.NONE
        assert str(yuio.string.colorize("<c  bold >x</c><c red>y</c>", ctx=ctx)) == "xy"
        assert str(yuio.string.colorize("<c bold  dim  red>z</c>", ctx=ctx)) == "z"

    def test_the_key_follows_the_chain_and_the_width(self):
        ctx = make_ctx({})
        root = ctx.cache_key
        hash(root)
        with ctx.scope("task", status="running"):
            running = ctx.cache_key
            assert running != root
        with ctx.scope("task", status="running"):
            assert ctx.cache_key == running
        with ctx.scope("task", status="done"):
            assert ctx.cache_key != running
        with ctx.with_settings(width=40):
            assert ctx.cache_key != root
        assert ctx.cache_key == root

    @pytest.mark.parametrize(
        "settings", [{"multiline": True}, {"highlighted": True}, {"max_depth": 1}]
    )
    def test_the_key_follows_the_repr_settings(self, settings):
        ctx = make_ctx({"num": "red"})
        value = [[1, 2], [3, 4]]
        key, text = ctx.cache_key, ctx.repr(value)
        with ctx.with_settings(**settings):
            assert ctx.repr(value) != text
            assert ctx.cache_key != key
        assert ctx.cache_key == key

    def test_the_key_follows_color_support(self, monkeypatch):
        monkeypatch.setattr(yuio.term, "detect_ci", lambda: False)
        plain, colored, same = (
            ReprContext.make_dummy(color_support=support)
            for support in (
                yuio.term.ColorSupport.NONE,
                yuio.term.ColorSupport.ANSI,
                yuio.term.ColorSupport.ANSI,
            )
        )
        link = yuio.string.Link("x", url="http://x.y")
        assert str(plain.str(link)) != str(colored.str(link))
        assert plain.cache_key != colored.cache_key
        assert colored.cache_key == same.cache_key

    def test_the_key_follows_unicode_support(self):
        first, second = ReprContext.make_dummy(), ReprContext.make_dummy()
        plain = ReprContext.make_dummy(is_unicode=False)
        with first.scope("q"), second.scope("q"), plain.scope("q"):
            assert first.cache_key == second.cache_key
            assert first.cache_key != plain.cache_key


class TestPlacement:
    @pytest.mark.parametrize("theme_type", [yuio.theme.DefaultTheme, _TestTheme])
    def test_at_the_root_the_place_adds_nothing(self, theme_type):
        ctx = ReprContext.make_dummy(theme=theme_type())
        assert ctx.get(COLOR) == Color.NONE
        assert list(ctx.str("x")) == [Color.NONE, "x"]

    def test_what_the_context_returns_is_laid_over_the_open_scope(self):
        ctx = make_ctx({"a": "bold"})
        with ctx.scope("a"):
            assert list(ctx.str(_s(RED, "r", Color.NONE, "n"))) == [
                BOLD | RED,
                "r",
                BOLD,
                "n",
            ]
            assert list(ctx.str(_s(RED, "r", GREEN, "g"))) == [
                BOLD | RED,
                "r",
                BOLD | GREEN,
                "g",
            ]
            kept, other = BOLD | RED, BOLD | GREEN
            parts = list(ctx.str(_s(kept, "a", other, "b", kept, "c", Color.NONE, "d")))
            assert parts == [kept, "a", other, "b", kept, "c", BOLD, "d"]
            assert list(ctx.repr("x")) == [BOLD, "'x'"]
            assert _join_consecutive_strings(ctx.convert("x", "s", "<3")) == [
                BOLD,
                "x  ",
            ]
            assert list(ctx.hl("x")) == [BOLD, "x"]
        with ctx.scope(GREEN):
            assert list(ctx.str("x")) == [GREEN, "x"]

    def test_helper_colors_open_names_or_take_a_color(self):
        ctx = make_ctx(
            {"a": "bold", "a red": "dim", "a code": "dim"},
            colors={**PALETTE, "code": GREEN},
        )

        def based(color):
            return list(ctx.str(yuio.string.WithBaseColor("x", base_color=color)))

        with ctx.scope("a"):
            assert based("red") == [BOLD | RED | DIM, "x"]
            assert based(GREEN) == [BOLD | GREEN, "x"]
            assert based(None) == [BOLD, "x"]
            joined = list(ctx.str(yuio.string.JoinStr(["a", "b"])))
        assert joined == [BOLD | GREEN | DIM, "a", BOLD, ", ", BOLD | GREEN | DIM, "b"]
        arg = yuio.string.WithBaseColor(yuio.string.Printable(10), base_color="red")
        assert list(_s("%d").percent_format(arg, ctx)) == [RED, "10"]

    def test_an_argument_renders_with_the_color_of_its_position(self):
        ctx = make_ctx({}, colors={**PALETTE, "note": GREEN, "code": BOLD})
        joined = yuio.string.Format("<c note>%s</c>", yuio.string.Or(["a", "b"]))
        number = yuio.string.Format(
            "<c note>%d</c>",
            yuio.string.WithBaseColor(yuio.string.Printable(1), base_color="bold"),
        )
        with ctx.scope(RED):
            assert list(ctx.str(joined)) == [
                GREEN | BOLD,
                "a",
                GREEN,
                " or ",
                GREEN | BOLD,
                "b",
            ]
            assert list(ctx.str(number)) == [GREEN | BOLD, "1"]

    def test_an_argument_renders_over_the_color_of_its_part(self):
        ctx = make_ctx({"a": "blue"}, colors={**PALETTE, "code": BOLD})
        number = yuio.string.WithBaseColor(yuio.string.Printable(3), base_color="bold")
        with ctx.scope("a"):
            joined = _s(RED, "%s").percent_format((yuio.string.Or(["x", "y"]),), ctx)
            numbered = _s(RED, "%d").percent_format((number,), ctx)
        assert list(joined) == [RED | BOLD, "x", RED, " or ", RED | BOLD, "y"]
        assert list(numbered) == [RED | BOLD, "3"]

    def test_a_scope_opened_inside_a_helper_color_sits_in_its_chain(self):
        ctx = make_ctx({"note z": "dim"}, colors={**PALETTE, "note": GREEN})

        class Child:
            def __colorized_str__(self, ctx):
                with ctx.scope("z"):
                    return _s(ctx.get(COLOR), "z")

        based = yuio.string.WithBaseColor(Child(), base_color="note")
        assert list(ctx.str(based)) == [GREEN | DIM, "z"]
        joined = yuio.string.JoinStr([Child()], color="note")
        assert list(ctx.str(joined)) == [GREEN | DIM, "z"]

    def test_text_appended_to_the_result_takes_the_color_of_the_place(self):
        ctx = make_ctx({"a": "bold"})
        with ctx.scope("a"):
            res = ctx.str(yuio.string.Format("<c red>x</c>"))
        res.append_str("y")
        assert list(res) == [BOLD | RED, "x", BOLD, "y"]

    def test_text_appended_after_a_link_is_outside_it(self):
        ctx = make_ctx({"a": "bold"})
        link = yuio.string.Link("l", url="https://a.com")
        with ctx.scope("a"):
            alone = ctx.str(link)
            joined = ctx.str(yuio.string.JoinStr(["x", link], color=None))
        for res in (alone, joined):
            res.append_str("y")
            assert list(res)[-2:] == [LinkMarker(None), "y"]

    def test_a_line_broken_before_a_link_ends_with_no_space(self):
        ctx = make_ctx({"a": "bold"})
        link = yuio.string.Link(yuio.string.Format("`code_span`"), url="https://a.com")
        wrap = yuio.string.Wrap(yuio.string.Format("aaaa bbbb %s", link), width=14)
        with ctx.scope("a"):
            lines = str(ctx.str(wrap)).split("\n")
        assert lines == ["aaaa bbbb", "code_span"]


class TestColorizeScopes:
    def test_a_tag_renders_its_arguments_with_its_scopes_open(self):
        rules = {"msg[tag=info]": "bold", "msg[tag=info] note": "dim"}
        ctx = make_ctx(rules, colors={**PALETTE, "note": GREEN})
        seen = []

        class Obj:
            def __colorized_str__(self, ctx):
                seen.append(ctx.get(COLOR))
                return _s(RED, "r", Color.NONE, "n")

        with ctx.scope("msg", tag="info"):
            note = ctx.get_color("note")
            parts = list(yuio.string.colorize("<c note>got %s</c>", Obj(), ctx=ctx))
        assert note == BOLD | GREEN | DIM
        assert seen == [note]
        assert parts == [note, "got ", note | RED, "r", note, "n"]

    def test_tags_open_scopes(self):
        ctx = make_ctx(
            {"msg[tag=info]": "blue", "msg note": "bold"},
            colors={**PALETTE, "note": GREEN},
        )

        def drawn(text, *args):
            return list(yuio.string.colorize(text, *args, ctx=ctx))

        assert drawn("<c note>n</c>") == [GREEN, "n"]
        with ctx.scope("msg", tag="info"):
            assert drawn("<c note>n</c>") == [GREEN | BOLD, "n"]
            assert drawn("a <c red>%s</c>", "x") == [BLUE, "a ", RED, "x"]

    def test_spans_arguments_and_failures(self):
        ctx = make_ctx({}, colors={**PALETTE, "code": GREEN})
        root, seen = ctx._scope, []

        class Obj:
            def __colorized_str__(self, ctx):
                seen.append(ctx.get(COLOR))
                return _s("o")

        yuio.string.colorize("`%s`", Obj(), ctx=ctx)
        assert seen == [GREEN]
        assert (
            str(yuio.string.colorize("<c red>%s</c> `%s` %s", 1, 2, 3, ctx=ctx))
            == "1 2 3"
        )
        assert str(yuio.string.colorize("100%%", ctx=ctx)) == "100%%"
        assert str(yuio.string.colorize(r"100\% of %s", "x", ctx=ctx)) == "100% of x"
        with pytest.raises(TypeError, match="not all arguments converted"):
            yuio.string.colorize("<c red>%s</c>", 1, 2, ctx=ctx)
        with pytest.raises(TypeError):
            yuio.string.colorize("<c red>%d</c>", "x", ctx=ctx)
        yuio.string.colorize("<c red><c bold>x", ctx=ctx, default_color="dim")
        assert ctx._scope is root
        assert list(yuio.string.colorize("x", ctx=ctx, default_color="red")) == [
            RED,
            "x",
        ]
        assert list(yuio.string.colorize("x", ctx=ctx, default_color=GREEN)) == [
            GREEN,
            "x",
        ]

    def test_a_scope_opened_inside_a_tag_sits_in_the_tags_chain(self):
        ctx = make_ctx(
            {"note z": "dim", "code z": "bold"},
            colors={**PALETTE, "note": GREEN, "code": BLUE},
        )

        class Child:
            def __colorized_str__(self, ctx):
                with ctx.scope("z"):
                    return _s(ctx.get(COLOR), "z")

        def drawn(text, *args, **kwargs):
            return list(yuio.string.colorize(text, *args, ctx=ctx, **kwargs))

        assert drawn("<c note>%s</c>", Child()) == [GREEN | DIM, "z"]
        assert drawn("`%s`", Child()) == [NO_WRAP_START, BLUE | BOLD, "z", NO_WRAP_END]
        assert drawn("%s", Child(), default_color="note") == [GREEN | DIM, "z"]
        assert drawn("<c note><c z>x</c></c>") == [GREEN | DIM, "x"]

    def test_a_tag_with_thousands_of_names_prints_its_text(self):
        ctx = make_ctx({"q": "bold"})
        text = "<c " + "red " * 5000 + ">x</c>y"
        with ctx.scope("q"):
            assert list(yuio.string.colorize(text, ctx=ctx)) == [
                BOLD | RED,
                "x",
                BOLD,
                "y",
            ]

    @pytest.mark.parametrize("tag", ["<c red>", "<c red bold dim>"])
    def test_unclosed_tags_open_a_limited_number_of_scopes(self, tag):
        ctx = make_ctx({})

        def depth(n_tags):
            seen = []

            class Obj:
                def __colorized_str__(self, ctx):
                    seen.append(len(ctx._scope.path))
                    return _s("x")

            res = yuio.string.colorize(tag * n_tags + "%s", Obj(), ctx=ctx)
            assert str(res) == "x"
            return seen[0]

        assert depth(200) == depth(400)

    def test_tags_past_the_scope_limit_still_pair_with_closing_tags(self):
        ctx = make_ctx({})
        text = "<c red>" * 200 + "a" + "</c>" * 199 + "b</c>c"
        res = yuio.string.colorize(text, ctx=ctx)
        assert list(res) == [RED, "a", "b", Color.NONE, "c"]

    def test_the_scope_limit_leaves_room_for_tags_inside_open_scopes(self):
        ctx = make_ctx({})
        with ctx.scope(*["q"] * 200):
            assert list(yuio.string.colorize("<c red>x</c>", ctx=ctx)) == [RED, "x"]


@dataclass
class _Point:
    x: int


class TestReprScopes:
    RULES = {
        "hl": "bold",
        "hl[syntax=repr] punct": "red",
        "hl[syntax=repr] type": "blue",
        "hl[syntax=repr] param": "green",
    }

    def test_repr_tokens_are_leaves_of_hl_syntax_repr(self):
        assert list(make_ctx(self.RULES).repr(_Point(1), highlighted=True)) == [
            BOLD | BLUE,
            "_Point",
            BOLD | RED,
            "(",
            BOLD | GREEN,
            "x",
            BOLD | RED,
            "=",
            BOLD,
            "1",
            BOLD | RED,
            ")",
        ]
        parts = yuio.string.colorize(
            "<c red>%#r</c>", [], ctx=make_ctx({"hl[syntax=repr] punct": "bold"})
        )
        assert _join_consecutive_strings(parts) == [RED | BOLD, "[]"]

    def test_a_string_the_highlighter_keeps_is_not_changed(self):
        # Every part has the scope's bold, so only the color after them could change.
        kept = _s([RED | BOLD, "x", GREEN])

        class Keeping(yuio.hl.SyntaxHighlighter):
            def _highlight_code(self, code, ctx, /, *, syntax):
                return kept

        ctx = make_ctx({"a": "bold"})
        ctx._hl = Keeping()
        with ctx.scope("a"):
            assert list(ctx.hl("x", highlighted=True)) == [RED | BOLD, "x"]
        assert list(kept + "y") == [RED | BOLD, "x", GREEN, "y"]

    def test_a_nested_colorized_object_is_drawn_in_the_place(self):
        ctx, seen = make_ctx(self.RULES), []

        class Probe:
            def __colorized_repr__(self, ctx):
                seen.append(ctx.get(COLOR))
                return _s("p")

        assert list(ctx.repr([Probe()], highlighted=True)) == [
            BOLD | RED,
            "[",
            Color.NONE,
            "p",
            BOLD | RED,
            "]",
        ]
        assert seen == [Color.NONE]

    def test_a_multiline_line_break_takes_the_hl_color(self):
        parts = list(make_ctx({"hl": "bold"}).repr([1], multiline=True))
        assert parts == [Color.NONE, "[", BOLD, "\n", "  ", "1", "\n", "]"]


class TestRulerAndOverflow:
    PARTS = RulerParts(
        left_start="<",
        left_middle="-",
        left_end="[",
        middle="=",
        right_start="]",
        right_middle="~",
        right_end=">",
    )

    def test_a_ruler_reads_its_parts_and_color_under_hr_weight(self):
        ctx = make_ctx({"hr": "red", "hr[weight=3]": RULER(self.PARTS), "q": "bold"})

        def drawn(*args, **kwargs):
            return list(ctx.str(yuio.string.Hr(*args, **kwargs)))

        assert drawn(weight=3, width=6) == [NO_WRAP_START, RED, "<====>", NO_WRAP_END]
        assert drawn(weight=3, width=6, middle="*") == [
            NO_WRAP_START,
            RED,
            "<****>",
            NO_WRAP_END,
        ]
        assert drawn(weight=9, width=3) == [NO_WRAP_START, RED, "   ", NO_WRAP_END]
        with ctx.scope("q"):
            assert drawn("ab", weight=3, width=10) == [
                NO_WRAP_START,
                BOLD | RED,
                "<--[",
                BOLD,
                "ab",
                BOLD | RED,
                "]~~>",
                NO_WRAP_END,
            ]
        rule = RULER(RulerParts(middle="━"), ascii=RulerParts(middle="="))
        ascii_ctx = make_ctx({"hr[weight=3]": rule}, is_unicode=False)
        assert str(ascii_ctx.str(yuio.string.Hr(weight=3, width=4))) == "===="

    def test_a_bool_or_enum_weight_names_a_ruler_like_any_other(self):
        class Weight(enum.IntEnum):
            HEAVY = 3

        ctx = make_ctx({"hr[weight=3]": RULER(self.PARTS)})
        assert str(ctx.str(yuio.string.Hr("T", weight=True, width=5))) == "  T  "
        assert str(ctx.str(yuio.string.Hr(weight=Weight.HEAVY, width=6))) == "<====>"

    @pytest.mark.parametrize(("is_unicode", "mark"), [(True, "…"), (False, "~")])
    def test_wrap_hr_and_an_ellipsis_read_overflow(self, is_unicode, mark):
        ctx = make_ctx({"*": OVERFLOW("…", ascii="~")}, is_unicode=is_unicode)
        wrap = yuio.string.Wrap(
            "foo_bar_baz", overflow=True, break_long_words=False, width=5
        )
        assert str(ctx.str(wrap)) == "foo_" + mark
        assert str(ctx.str(yuio.string.Hr("foo_bar_baz", width=5))) == "foo_" + mark
        assert str(ctx.str(yuio.desc.Ellipsis())) == mark


class TestMakeDummy:
    def test_with_no_theme_everything_is_unset(self):
        ctx = yuio.string.ReprContext.make_dummy()
        assert type(ctx.theme) is yuio.theme.Theme
        assert ctx.get_color("note") == Color.NONE
        assert ctx.get(MARKER) == ""
        assert ctx.width is None

    def test_a_theme_is_adapted_for_the_described_terminal(self):
        theme = yuio.theme.DefaultTheme()
        ctx = yuio.string.ReprContext.make_dummy(
            theme=theme,
            color_support=yuio.term.ColorSupport.ANSI_TRUE,
            palette=make_palette(),
        )
        assert ctx.theme is not theme
        assert ctx.term.color_support is yuio.term.ColorSupport.ANSI_TRUE
        assert ctx.theme.resolve_color("low_priority_color_a") == Color.fore_from_hex(
            "#655151"
        )
        assert theme.resolve_color("low_priority_color_a") == Color.FORE_NORMAL_DIM

    def test_an_ascii_terminal_reads_ascii_forms(self):
        theme = type(
            "Themed", (yuio.theme.Theme,), {"rules": {"q": MARKER("▲ ", ascii="! ")}}
        )()
        ctx = yuio.string.ReprContext.make_dummy(theme=theme, is_unicode=False)
        with ctx.scope("q"):
            assert ctx.get(MARKER) == "! "

    def test_a_color_set_on_one_dummys_theme_stays_there(self):
        ctx_a = yuio.string.ReprContext.make_dummy()
        ctx_b = yuio.string.ReprContext.make_dummy()
        assert ctx_a.theme is not ctx_b.theme
        ctx_a.theme.set_color("note", Color.FORE_RED)
        assert ctx_a.theme.resolve_color("note") == Color.FORE_RED
        for ctx in [ctx_b, yuio.string.ReprContext.make_dummy()]:
            assert ctx.theme.resolve_color("note") == Color.NONE
            assert ctx.get_color("note") == Color.NONE

    def test_a_rule_added_to_one_dummys_theme_stays_there(self):
        ctx_a = yuio.string.ReprContext.make_dummy()
        ctx_b = yuio.string.ReprContext.make_dummy()
        assert ctx_a.theme is not ctx_b.theme
        ctx_a.theme.add_rule("note", Color.FORE_RED)
        on_a = yuio.string.ReprContext(term=ctx_a.term, theme=ctx_a.theme)
        assert on_a.get_color("note") == Color.FORE_RED
        for ctx in [ctx_b, yuio.string.ReprContext.make_dummy()]:
            assert ctx.get_color("note") == Color.NONE

    def test_an_invalid_color_code_raises_on_each_dummys_theme(self):
        for ctx in [ReprContext.make_dummy(), ReprContext.make_dummy()]:
            with pytest.raises(yuio.theme.ThemeError, match="#zzzzzz"):
                ctx.theme.resolve_color("#zzzzzz")
