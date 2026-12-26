import datetime
import enum
import math
import os.path
import pathlib
import re
import subprocess
import sys
from dataclasses import dataclass
from decimal import Decimal
from fractions import Fraction

import jsonschema
import pytest

import yuio.color
import yuio.complete
import yuio.desc
import yuio.json_schema
import yuio.parse
import yuio.secret
import yuio.string
import yuio.theme
import yuio.ty
import yuio.widget

from .conftest import color_at, colored_ctx

import typing
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import typing_extensions as _t
else:
    from yuio import _typing as _t


class TestStrParsingContext:
    @pytest.mark.parametrize(
        ("s", "delim", "expected", "maxsplit"),
        [
            ("", None, [], -1),
            ("", ",", [("", 0, 0)], -1),
            ("asd", None, [("asd", 0, 3)], -1),
            ("asd dsa", None, [("asd", 0, 3), ("dsa", 4, 7)], -1),
            ("  asd  dsa  ", None, [("asd", 2, 5), ("dsa", 7, 10)], -1),
            ("asd  dsa  ", None, [("asd", 0, 3), ("dsa", 5, 8)], -1),
            ("  asd  dsa", None, [("asd", 2, 5), ("dsa", 7, 10)], -1),
            ("asd", None, [("asd", 0, 3)], 0),
            ("asd  ", None, [("asd  ", 0, 5)], 0),
            ("  asd", None, [("asd", 2, 5)], 0),
            ("  asd  ", None, [("asd  ", 2, 7)], 0),
            ("  asd", None, [("asd", 2, 5)], 1),
            ("asd  ", None, [("asd", 0, 3)], 1),
            ("  asd  ", None, [("asd", 2, 5)], 1),
            ("  asd  dsa   ", None, [("asd", 2, 5), ("dsa   ", 7, 13)], 1),
            ("  asd  dsa", None, [("asd", 2, 5), ("dsa", 7, 10)], 2),
            ("a,b,c", ",", [("a,b,c", 0, 5)], 0),
            ("a,b,c", ",", [("a", 0, 1), ("b,c", 2, 5)], 1),
            ("a,b,c", ",", [("a", 0, 1), ("b", 2, 3), ("c", 4, 5)], -1),
            (
                ",a,,b,",
                ",",
                [("", 0, 0), ("a", 1, 2), ("", 3, 3), ("b", 4, 5), ("", 6, 6)],
                -1,
            ),
        ],
    )
    def test_split(self, s, delim, expected, maxsplit):
        ctx = yuio.parse.StrParsingContext(s)

        results = [
            (ctx.value, ctx.start, ctx.end)
            for ctx in ctx.split(delim, maxsplit=maxsplit)
        ]
        assert results == expected

        raw_results = [res[0] for res in results]
        assert raw_results == s.split(delim, maxsplit=maxsplit), (
            "should match built-in str.split"
        )

    @pytest.mark.parametrize(
        ("s", "chars", "expected"),
        [
            ("", None, ("", 0, 0)),
            ("asd", None, ("asd", 0, 3)),
            (" asd ", None, ("asd", 1, 4)),
            ("\n\tasd  ", None, ("asd", 2, 5)),
            ("   ", None, ("", 3, 3)),
            ("", ".,", ("", 0, 0)),
            ("asd", ".,", ("asd", 0, 3)),
            (".,.asd.,.", ".,", ("asd", 3, 6)),
            (".,.", ".,", ("", 3, 3)),
        ],
    )
    def test_strip(self, s, chars, expected):
        ctx = yuio.parse.StrParsingContext(s)
        strip = ctx.strip(chars)
        result = (strip.value, strip.start, strip.end)
        assert result == expected
        assert strip.value == ctx.value.strip(chars)

    @pytest.mark.parametrize(
        ("s", "expected"),
        [
            ("", ("", 0, 0)),
            ("asd", ("asd", 0, 3)),
            (" asd ", ("asd", 1, 4)),
            ("\n\tasd  ", ("asd", 2, 5)),
            ("   ", ("   ", 0, 3)),
        ],
    )
    def test_strip_if_not_spaces(self, s, expected):
        ctx = yuio.parse.StrParsingContext(s)
        strip = ctx.strip_if_non_space()
        result = (strip.value, strip.start, strip.end)
        assert result == expected


class TestConfigParsingContext:
    def test_descend(self):
        ctx = yuio.parse.ConfigParsingContext(1)

        assert ctx.value == 1
        assert ctx.key is None
        assert ctx.desc is None
        assert ctx.parent is None

        ctx2 = ctx.descend(2, "k2", "d2")

        assert ctx2.value == 2
        assert ctx2.key == "k2"
        assert ctx2.desc == "d2"
        assert ctx2.parent is ctx

    def test_make_path(self):
        ctx = yuio.parse.ConfigParsingContext(1)

        assert ctx.make_path() == []
        ctx2 = ctx.descend(2, "k2", "d2")
        assert ctx2.make_path() == [("k2", "d2")]
        ctx3 = ctx2.descend(3, "k3")
        assert ctx3.make_path() == [("k2", "d2"), ("k3", None)]
        ctx4 = ctx3.descend(3, "k4")
        assert ctx4.make_path() == [("k2", "d2"), ("k3", None), ("k4", None)]


@pytest.mark.parametrize(
    ("s", "pos", "expected_s", "expected_pos"),
    [
        ("", (0, 0), '""', (1, 1)),
        ("asd", (0, 0), '"asd"', (1, 1)),
        ("asd", (0, 3), '"asd"', (1, 4)),
        ("asd", (3, 3), '"asd"', (4, 4)),
        ("asd\ndsa", (0, 3), '"asd\\ndsa"', (1, 4)),
        ("asd\ndsa", (0, 4), '"asd\\ndsa"', (1, 6)),
        ("asd\ndsa", (4, 6), '"asd\\ndsa"', (6, 8)),
    ],
)
def test_repr_and_adjust_pos(s, pos, expected_s, expected_pos):
    s2, pos2 = yuio.parse._repr_and_adjust_pos(s, pos)
    assert s2 == expected_s
    assert pos2 == expected_pos


@pytest.mark.parametrize(
    ("path", "expected"),
    [
        ([], ""),
        ([("foo", None)], "$.foo"),
        ([("_foo", None)], "$._foo"),
        ([("-foo", None)], "$['-foo']"),
        ([("foo", None), ("bar", None)], "$.foo.bar"),
        ([("foo", None), (10, None)], "$.foo[10]"),
        ([("f\no", None), (10, None)], "$['f\\no'][10]"),
        ([("foo", "desc")], "desc"),
        ([("foo", "desc %(key)s")], "desc foo"),
        ([("foo", "desc %(key)r")], "desc 'foo'"),
        ([("x", None), ("foo", "desc %(key)r")], "$.x, desc 'foo'"),
        ([(10, None), ("foo", "desc %(key)r")], "$[10], desc 'foo'"),
        ([("foo", "desc %(key)r"), ("x", None)], "$.<desc 'foo'>.x"),
    ],
)
def test_path_renderer(path, expected, ctx):
    assert str(ctx.str(yuio.parse._PathRenderer(path))) == expected


@pytest.mark.parametrize(("as_cli"), [True, False])
@pytest.mark.parametrize(
    ("code", "pos", "a", "b"),
    [
        (
            "code",
            (0, 4),
            "> code",
            "  ~~~~",
        ),
        (
            "code",
            (2, 3),
            "> code",
            "    ~",
        ),
        (
            "some very long code very long indeed",
            (0, 36),
            "> some very long ...",
            "  ~~~~~~~~~~~~~~~~~~",
        ),
        (
            "some very long code very long indeed",
            (15, 36),
            "> ...code very lo...",
            "     ~~~~~~~~~~~~~~~",
        ),
        (
            "some very long code very long indeed",
            (3, 36),
            "> some very long ...",
            "     ~~~~~~~~~~~~~~~",
        ),
        (
            "some very long code very long indeed",
            (0, 9),
            "> some very long ...",
            "  ~~~~~~~~~",
        ),
        (
            "some very long code very long indeed",
            (3, 12),
            "> some very long ...",
            "     ~~~~~~~~~",
        ),
        (
            "some very long code very long indeed",
            (5, 17),
            "> ...very long co...",
            "     ~~~~~~~~~~~~",
        ),
        (
            "some very long code very long indeed",
            (25, 36),
            "> ...ery long indeed",
            "         ~~~~~~~~~~~",
        ),
        (
            "some very long code very long indeed",
            (5, 14),
            "> some very long ...",
            "       ~~~~~~~~~",
        ),
        (
            "some very long code very long indeed",
            (25, 33),
            "> ...ery long indeed",
            "         ~~~~~~~~",
        ),
        (
            "some very long code",
            (5, 9),
            "> some very long ...",
            "       ~~~~",
        ),
    ],
)
def test_code_renderer(code, pos, a, b, as_cli, ctx):
    if as_cli:
        a = "$ " + a[2:]
    col = ctx.str(yuio.parse._CodeRenderer(code, pos, as_cli=as_cli))
    assert str(col) == a + "\n" + b


class TestErrorMessages:
    def test_code_is_not_truncated_without_a_width(self, ctx):
        ctx.width = None
        parser = yuio.parse.List(yuio.parse.Int())
        code = "10 xx 30 and quite a few more values after the faulty one"

        with pytest.raises(yuio.parse.ParsingError) as exc_info:
            parser.parse(code)

        rendered = str(ctx.str(exc_info.value))
        assert code in rendered
        assert "..." not in rendered

    def test_code(self):
        parser = yuio.parse.List(yuio.parse.Int())
        with pytest.raises(
            yuio.parse.ParsingError,
            match=re.escape("> \"10 xx 30\"\n      ~~\nCan't parse 'xx' as int"),
        ):
            parser.parse("10 xx 30")

    def test_path(self):
        parser = yuio.parse.List(yuio.parse.Int())
        with pytest.raises(
            yuio.parse.ParsingError,
            match=re.escape("In $[1]:\n  Expected int, got str: '20'"),
        ):
            parser.parse_config([10, "20", 30])


class TestStr:
    def test_basics(self):
        parser = yuio.parse.Str()
        assert not parser.supports_parse_many()
        assert parser.get_nargs() == 1
        assert parser.options() is None
        assert not parser.is_secret()
        with pytest.raises(RuntimeError):
            assert parser.parse_many(["1", "2", "3"])
        assert parser.describe().is_discardable()
        assert str(parser.describe()) == "<str>"
        assert parser.describe_value("foo") == "foo"

    def test_json_schema(self):
        parser = yuio.parse.Str()
        assert (
            parser.to_json_schema(yuio.json_schema.JsonSchemaContext())
            == yuio.json_schema.String()
        )
        assert parser.to_json_value("asd") == "asd"

    def test_parse(self):
        parser = yuio.parse.Str()
        assert parser.parse("Test") == "Test"
        assert parser.parse(" Test ") == " Test "
        assert parser.parse_config("Test") == "Test"
        with pytest.raises(yuio.parse.ParsingError, match=r"Expected str"):
            parser.parse_config(10)

    def test_lower(self):
        parser = yuio.parse.Lower(yuio.parse.Str())
        assert parser.parse("Test") == "test"
        assert parser.parse("Test") == "test"
        assert parser.parse("ῼ") == "ῳ"
        assert parser.parse_config("Test") == "test"
        with pytest.raises(yuio.parse.ParsingError, match=r"Expected str"):
            parser.parse_config(10)

    def test_casefold(self):
        parser = yuio.parse.CaseFold(yuio.parse.Str())
        assert parser.parse("Test") == "test"
        assert parser.parse("Test") == "test"
        assert parser.parse("ῼ") == "ωι"
        assert parser.parse_config("Test") == "test"
        with pytest.raises(yuio.parse.ParsingError, match=r"Expected str"):
            parser.parse_config(10)

    def test_upper(self):
        parser = yuio.parse.Upper(yuio.parse.Str())
        assert parser.parse("Test") == "TEST"
        assert parser.parse("Test") == "TEST"
        assert parser.parse_config("Test") == "TEST"
        with pytest.raises(yuio.parse.ParsingError, match=r"Expected str"):
            parser.parse_config(10)

    def test_strip(self):
        parser = yuio.parse.Strip(yuio.parse.Str())
        assert parser.parse("Test  ") == "Test"
        assert parser.parse("  Test") == "Test"
        assert parser.parse_config("  Test  ") == "Test"
        with pytest.raises(yuio.parse.ParsingError, match=r"Expected str"):
            parser.parse_config(10)

    def test_regex(self):
        parser = yuio.parse.Regex(yuio.parse.Str(), r"^a|b$")
        assert parser.parse("a") == "a"
        assert parser.parse("b") == "b"
        with pytest.raises(
            yuio.parse.ParsingError, match=r"Value doesn't match regex \^a\|b\$"
        ):
            parser.parse("foo")

    def test_regex_compiled(self):
        parser = yuio.parse.Regex(yuio.parse.Str(), re.compile(r"^a|b$"))
        assert parser.parse("a") == "a"
        assert parser.parse("b") == "b"
        with pytest.raises(
            yuio.parse.ParsingError, match=r"Value doesn't match regex \^a\|b\$"
        ):
            parser.parse("foo")

    def test_many(self):
        parser = yuio.parse.Str()
        with pytest.raises(RuntimeError, match=r"unable to parse multiple values"):
            parser.parse_many([])

    def test_from_type_hint(self):
        parser = yuio.parse.from_type_hint(str)
        assert parser.parse("Test") == "Test"

    def test_from_type_hint_annotated(self):
        parser = yuio.parse.from_type_hint(_t.Annotated[str, yuio.parse.Str()])
        assert parser.parse("  Test  ") == "  Test  "

    def test_from_type_hint_annotated_strip(self):
        parser = yuio.parse.from_type_hint(
            _t.Annotated[str, yuio.parse.Str(), yuio.parse.Strip()]
        )
        assert parser.parse("  Test  ") == "Test"

    def test_from_type_hint_annotated_wrong_type(self):
        with pytest.raises(
            TypeError,
            match=(
                "annotating int with Str conflicts with default "
                "parser for this type, which is Int."
            ),
        ):
            yuio.parse.from_type_hint(_t.Annotated[int, yuio.parse.Str()])

    def test_from_type_hint_annotated_shadowing(self):
        with pytest.raises(
            TypeError,
            match=r"annotating a type with Str will override all previous annotations",
        ):
            yuio.parse.from_type_hint(
                _t.Annotated[str, yuio.parse.Str(), yuio.parse.Str()]
            )


class TestInt:
    def test_basics(self):
        parser = yuio.parse.Int()
        assert not parser.supports_parse_many()
        assert parser.get_nargs() == 1
        assert parser.options() is None
        assert not parser.is_secret()
        with pytest.raises(RuntimeError):
            assert parser.parse_many(["1", "2", "3"])
        assert parser.describe().is_discardable()
        assert str(parser.describe()) == "<int>"
        assert parser.describe_value(10) == "10"

    def test_json_schema(self):
        parser = yuio.parse.Int()
        assert (
            parser.to_json_schema(yuio.json_schema.JsonSchemaContext())
            == yuio.json_schema.Integer()
        )
        assert parser.to_json_value(10) == 10

    def test_parse(self):
        parser = yuio.parse.Int()
        assert parser.parse("1") == 1
        assert parser.parse("0x10") == 16
        assert parser.parse("0o10") == 8
        assert parser.parse("0b10") == 2
        assert parser.parse("-1") == -1
        assert parser.parse("-0x10") == -16
        assert parser.parse("-0o10") == -8
        assert parser.parse("-0b10") == -2
        assert parser.parse("  -  1  ") == -1
        assert parser.parse("  -  0x10  ") == -16
        assert parser.parse("  -  0o10  ") == -8
        assert parser.parse("  -  0b10  ") == -2
        assert parser.parse_config(1) == 1
        assert parser.parse_config(1.0) == 1
        with pytest.raises(yuio.parse.ParsingError, match=r"Can't parse"):
            parser.parse("x")
        with pytest.raises(yuio.parse.ParsingError, match=r"Can't parse"):
            parser.parse("0x-10")
        with pytest.raises(yuio.parse.ParsingError, match=r"Can't parse"):
            parser.parse("0x 10")
        with pytest.raises(yuio.parse.ParsingError, match=r"Can't parse"):
            parser.parse("--10")
        with pytest.raises(yuio.parse.ParsingError, match=r"Expected int"):
            parser.parse_config(1.5)
        with pytest.raises(yuio.parse.ParsingError, match=r"Expected int"):
            parser.parse_config("x")

    def test_from_type_hint(self):
        assert isinstance(yuio.parse.from_type_hint(int), yuio.parse.Int)

    def test_from_type_hint_annotated(self):
        parser = yuio.parse.from_type_hint(_t.Annotated[int, yuio.parse.Int()])
        assert parser.parse("1") == 1

    def test_from_type_hint_annotated_wrong_type(self):
        with pytest.raises(
            TypeError,
            match=(
                "annotating str with Int conflicts with default "
                "parser for this type, which is Str."
            ),
        ):
            yuio.parse.from_type_hint(_t.Annotated[str, yuio.parse.Int()])

    def test_from_type_hint_annotated_shadowing(self):
        with pytest.raises(
            TypeError,
            match=r"annotating a type with Int will override all previous annotations",
        ):
            yuio.parse.from_type_hint(
                _t.Annotated[int, yuio.parse.Int(), yuio.parse.Int()]
            )


class TestFloat:
    def test_basics(self):
        parser = yuio.parse.Float()
        assert not parser.supports_parse_many()
        assert parser.get_nargs() == 1
        assert parser.options() is None
        assert not parser.is_secret()
        with pytest.raises(RuntimeError):
            assert parser.parse_many(["1", "2", "3"])
        assert parser.describe().is_discardable()
        assert str(parser.describe()) == "<float>"
        assert parser.describe_value(10.5) == "10.5"

    def test_json_schema(self):
        parser = yuio.parse.Float()
        assert (
            parser.to_json_schema(yuio.json_schema.JsonSchemaContext())
            == yuio.json_schema.Number()
        )
        assert parser.to_json_value(10.5) == 10.5

    def test_parse(self):
        parser = yuio.parse.Float()
        assert parser.parse("1.5") == 1.5
        assert parser.parse("-10") == -10.0
        assert parser.parse("2e9") == 2e9
        assert parser.parse_config(1.0) == 1.0
        assert parser.parse_config(1.5) == 1.5
        with pytest.raises(yuio.parse.ParsingError, match=r"Can't parse"):
            parser.parse("x")
        with pytest.raises(yuio.parse.ParsingError, match=r"Expected float"):
            parser.parse_config("x")

    def test_from_type_hint(self):
        assert isinstance(yuio.parse.from_type_hint(float), yuio.parse.Float)

    def test_from_type_hint_annotated(self):
        parser = yuio.parse.from_type_hint(_t.Annotated[float, yuio.parse.Float()])
        assert parser.parse("1.5") == 1.5

    def test_from_type_hint_annotated_wrong_type(self):
        with pytest.raises(
            TypeError,
            match=(
                "annotating int with Float conflicts with default "
                "parser for this type, which is Int."
            ),
        ):
            yuio.parse.from_type_hint(_t.Annotated[int, yuio.parse.Float()])

    def test_from_type_hint_annotated_shadowing(self):
        with pytest.raises(
            TypeError,
            match=r"annotating a type with Float will override all previous annotations",
        ):
            yuio.parse.from_type_hint(
                _t.Annotated[float, yuio.parse.Float(), yuio.parse.Float()]
            )


class TestBool:
    def test_basics(self):
        parser = yuio.parse.Bool()
        assert not parser.supports_parse_many()
        assert parser.get_nargs() == 1
        assert parser.options() == [
            yuio.widget.Option(
                value=True,
                display_text="yes",
                display_text_prefix="",
                display_text_suffix="",
                comment=None,
                color_tag="none",
            ),
            yuio.widget.Option(
                value=False,
                display_text="no",
                display_text_prefix="",
                display_text_suffix="",
                comment=None,
                color_tag="none",
            ),
        ]
        assert not parser.is_secret()
        with pytest.raises(RuntimeError):
            assert parser.parse_many(["1", "2", "3"])
        assert str(parser.describe()) == "{yes|no}"
        assert parser.describe_value(True) == "yes"
        assert parser.describe_value(False) == "no"

    def test_json_schema(self):
        parser = yuio.parse.Bool()
        assert (
            parser.to_json_schema(yuio.json_schema.JsonSchemaContext())
            == yuio.json_schema.Boolean()
        )
        assert parser.to_json_value(True)

    def test_parse(self):
        parser = yuio.parse.Bool()
        assert parser.parse("y") is True
        assert parser.parse("yes") is True
        assert parser.parse("yEs") is True
        assert parser.parse("n") is False
        assert parser.parse("no") is False
        assert parser.parse("nO") is False
        with pytest.raises(yuio.parse.ParsingError, match=r"yes, no, true, or false"):
            parser.parse("Meh")
        assert parser.parse_config(True) is True
        assert parser.parse_config(False) is False
        with pytest.raises(yuio.parse.ParsingError, match=r"Expected bool"):
            parser.parse_config("x")

    def test_from_type_hint(self):
        assert isinstance(yuio.parse.from_type_hint(bool), yuio.parse.Bool)

    def test_from_type_hint_annotated(self):
        parser = yuio.parse.from_type_hint(_t.Annotated[bool, yuio.parse.Bool()])
        assert parser.parse("yes") is True

    def test_from_type_hint_annotated_wrong_type(self):
        with pytest.raises(
            TypeError,
            match=(
                "annotating int with Bool conflicts with default "
                "parser for this type, which is Int."
            ),
        ):
            yuio.parse.from_type_hint(_t.Annotated[int, yuio.parse.Bool()])

    def test_from_type_hint_annotated_shadowing(self):
        with pytest.raises(
            TypeError,
            match=r"annotating a type with Bool will override all previous annotations",
        ):
            yuio.parse.from_type_hint(
                _t.Annotated[bool, yuio.parse.Bool(), yuio.parse.Bool()]
            )


class TestEnum:
    class Cuteness(enum.Enum):
        #: Cats!
        CATS = "Cats"
        #: Dogs!
        DOGS = "Dogs"
        #: Sharkie!
        BLAHAJ = ":3"

    class CutenessInline(enum.Enum):
        __yuio_doc_inline__ = True

        #: Cats!
        CATS = "Cats"
        #: Dogs!
        DOGS = "Dogs"
        #: Sharkie!
        BLAHAJ = ":3"

    class Colors(enum.IntEnum):
        RED = 31
        GREEN = 32
        BLUE = 34

    class ColorsByName(enum.IntEnum):
        __yuio_by_name__ = True

        RED = 31
        GREEN = 32
        BLUE = 34

    class LongComments(enum.IntEnum):
        #: Long comment
        #: that spans multiple lines.
        LONG = 1
        #: Longer comment
        #: that spans multiple lines...
        #:
        #: And has a second paragraph.
        LONGER = 2

    def test_basics_by_value(self):
        parser = yuio.parse.Enum(self.Cuteness)
        assert not parser.supports_parse_many()
        assert parser.get_nargs() == 1
        assert parser.options() == [
            yuio.widget.Option(
                value=self.Cuteness.CATS,
                display_text="Cats",
                display_text_prefix="",
                display_text_suffix="",
                comment="Cats!",
                color_tag="none",
            ),
            yuio.widget.Option(
                value=self.Cuteness.DOGS,
                display_text="Dogs",
                display_text_prefix="",
                display_text_suffix="",
                comment="Dogs!",
                color_tag="none",
            ),
            yuio.widget.Option(
                value=self.Cuteness.BLAHAJ,
                display_text=":3",
                display_text_prefix="",
                display_text_suffix="",
                comment="Sharkie!",
                color_tag="none",
            ),
        ]
        assert not parser.is_secret()
        with pytest.raises(RuntimeError):
            assert parser.parse_many(["1", "2", "3"])
        assert str(parser.describe()) == "{Cats|Dogs|:3}"
        assert parser.describe_value(self.Cuteness.BLAHAJ) == ":3"

    def test_basics_by_name(self):
        parser = yuio.parse.Enum(self.Cuteness, by_name=True)
        assert not parser.supports_parse_many()
        assert parser.get_nargs() == 1
        assert not parser.is_secret()
        with pytest.raises(RuntimeError):
            assert parser.parse_many(["1", "2", "3"])
        assert str(parser.describe()) == "{CATS|DOGS|BLAHAJ}"
        assert parser.describe_value(self.Cuteness.BLAHAJ) == "BLAHAJ"

    def test_json_schema_by_value(self):
        parser = yuio.parse.Enum(self.Cuteness)
        ctx = yuio.json_schema.JsonSchemaContext()
        res = parser.to_json_schema(ctx)
        assert isinstance(res, yuio.json_schema.Ref)
        assert res.ref == "#/$defs/test.test_parse.TestEnum.Cuteness"
        assert res.name == "test.test_parse.TestEnum.Cuteness"
        schema: _t.Any = ctx.render(res)
        validator = jsonschema.Draft7Validator(schema)
        validator.validate("Cats")
        validator.validate("Dogs")
        validator.validate(":3")
        with pytest.raises(jsonschema.ValidationError):
            validator.validate("what?")
        with pytest.raises(jsonschema.ValidationError):
            validator.validate("DOGS")
        assert parser.to_json_value(self.Cuteness.BLAHAJ) == ":3"

    def test_json_schema_by_name(self):
        parser = yuio.parse.Enum(self.Cuteness, by_name=True)
        ctx = yuio.json_schema.JsonSchemaContext()
        res = parser.to_json_schema(ctx)
        assert isinstance(res, yuio.json_schema.Ref)
        assert res.ref == "#/$defs/test.test_parse.TestEnum.Cuteness"
        assert res.name == "test.test_parse.TestEnum.Cuteness"
        schema: _t.Any = ctx.render(res)
        validator = jsonschema.Draft7Validator(schema)
        validator.validate("CATS")
        validator.validate("DOGS")
        validator.validate("BLAHAJ")
        with pytest.raises(jsonschema.ValidationError):
            validator.validate("what?")
        with pytest.raises(jsonschema.ValidationError):
            validator.validate("Dogs")
        assert parser.to_json_value(self.Cuteness.BLAHAJ) == "BLAHAJ"

    def test_json_schema_name_clash(self):
        ctx = yuio.json_schema.JsonSchemaContext()
        parser = yuio.parse.Enum(self.Cuteness)
        res = parser.to_json_schema(ctx)
        assert isinstance(res, yuio.json_schema.Ref)
        assert res.ref == "#/$defs/test.test_parse.TestEnum.Cuteness"
        assert res.name == "test.test_parse.TestEnum.Cuteness"

        parser = yuio.parse.Enum(self.Cuteness, by_name=True)
        res = parser.to_json_schema(ctx)
        assert isinstance(res, yuio.json_schema.Ref)
        assert res.ref == "#/$defs/test.test_parse.TestEnum.Cuteness2"
        assert res.name == "test.test_parse.TestEnum.Cuteness2"

        parser = yuio.parse.Enum(self.Cuteness, to_dash_case=True)
        res = parser.to_json_schema(ctx)
        assert isinstance(res, yuio.json_schema.Ref)
        assert res.ref == "#/$defs/test.test_parse.TestEnum.Cuteness3"
        assert res.name == "test.test_parse.TestEnum.Cuteness3"

        parser = yuio.parse.Enum(self.Cuteness)
        res = parser.to_json_schema(ctx)
        assert isinstance(res, yuio.json_schema.Ref)
        assert res.ref == "#/$defs/test.test_parse.TestEnum.Cuteness"
        assert res.name == "test.test_parse.TestEnum.Cuteness"

    def test_json_schema_inline(self):
        parser = yuio.parse.Enum(self.Cuteness, doc_inline=True)
        assert parser.to_json_schema(
            yuio.json_schema.JsonSchemaContext()
        ) == yuio.json_schema.Enum(
            ["Cats", "Dogs", ":3"], ["Cats!", "Dogs!", "Sharkie!"]
        )

    def test_json_schema_inline_magic(self):
        parser = yuio.parse.Enum(self.CutenessInline)
        assert parser.to_json_schema(
            yuio.json_schema.JsonSchemaContext()
        ) == yuio.json_schema.Enum(
            ["Cats", "Dogs", ":3"], ["Cats!", "Dogs!", "Sharkie!"]
        )

    def test_json_schema_trim_comments(self):
        parser = yuio.parse.Enum(self.LongComments, by_name=True, doc_inline=True)
        assert parser.to_json_schema(
            yuio.json_schema.JsonSchemaContext()
        ) == yuio.json_schema.Enum(
            ["LONG", "LONGER"],
            [
                "Long comment\nthat spans multiple lines.",
                "Longer comment\nthat spans multiple lines...",
            ],
        )

    def test_by_value(self):
        parser = yuio.parse.Enum(self.Cuteness)
        assert parser.parse("CATS") is self.Cuteness.CATS
        assert parser.parse("DOGS") is self.Cuteness.DOGS
        assert parser.parse_config("Cats") is self.Cuteness.CATS
        assert parser.parse_config(self.Cuteness.CATS) is self.Cuteness.CATS
        with pytest.raises(yuio.parse.ParsingError):
            parser.parse_config("CATS")
        assert parser.parse("dogs") is self.Cuteness.DOGS
        assert parser.parse(":3") is self.Cuteness.BLAHAJ
        with pytest.raises(yuio.parse.ParsingError):
            parser.parse("Unchi")
        with pytest.raises(
            yuio.parse.ParsingError, match=r"Can't parse 10 as Cuteness"
        ):
            parser.parse_config(10)

    def test_by_value_non_strings(self):
        parser = yuio.parse.Enum(self.Colors)
        assert parser.parse("31") is self.Colors.RED
        assert parser.parse("32") is self.Colors.GREEN
        assert parser.parse_config(31) is self.Colors.RED
        assert parser.parse_config(32) is self.Colors.GREEN
        assert parser.parse_config(self.Colors.BLUE) is self.Colors.BLUE
        with pytest.raises(yuio.parse.ParsingError):
            parser.parse_config(15)
        with pytest.raises(yuio.parse.ParsingError):
            parser.parse_config(False)
        with pytest.raises(yuio.parse.ParsingError):
            parser.parse_config("RED")

    def test_by_value_non_strings_to_dash_case(self):
        # to_dash_case should ignore non-strings.
        parser = yuio.parse.Enum(self.Colors, to_dash_case=True)
        assert parser.parse("31") is self.Colors.RED
        assert parser.parse("32") is self.Colors.GREEN
        assert parser.parse_config(31) is self.Colors.RED
        assert parser.parse_config(32) is self.Colors.GREEN
        assert parser.parse_config(self.Colors.BLUE) is self.Colors.BLUE
        with pytest.raises(yuio.parse.ParsingError):
            parser.parse_config(15)
        with pytest.raises(yuio.parse.ParsingError):
            parser.parse_config(False)
        with pytest.raises(yuio.parse.ParsingError):
            parser.parse_config("RED")

    def test_by_name(self):
        parser = yuio.parse.Enum(self.Colors, by_name=True)
        assert parser.parse("RED") is self.Colors.RED
        assert parser.parse("GREEN") is self.Colors.GREEN
        assert parser.parse_config("RED") is self.Colors.RED
        assert parser.parse_config(self.Colors.RED) is self.Colors.RED
        assert parser.parse("green") is self.Colors.GREEN
        assert parser.parse("Blue") is self.Colors.BLUE
        with pytest.raises(yuio.parse.ParsingError):
            parser.parse("Color of a beautiful sunset")
        with pytest.raises(yuio.parse.ParsingError, match=r"Can't parse 10 as Colors"):
            parser.parse_config(10)

        assert str(parser.describe()) == "{RED|GREEN|BLUE}"
        assert parser.describe_value(self.Colors.RED) == "RED"

    def test_by_name_magic(self):
        parser = yuio.parse.Enum(self.ColorsByName)
        assert parser.parse("RED") is self.ColorsByName.RED
        assert parser.parse("RED") is self.ColorsByName.RED
        assert parser.parse_config("RED") is self.ColorsByName.RED
        assert parser.parse_config(self.ColorsByName.RED) is self.ColorsByName.RED
        assert parser.parse("green") is self.ColorsByName.GREEN
        assert parser.parse("Blue") is self.ColorsByName.BLUE
        with pytest.raises(yuio.parse.ParsingError):
            parser.parse("Color of a beautiful sunset")
        with pytest.raises(
            yuio.parse.ParsingError, match=r"Can't parse 10 as ColorsByName"
        ):
            parser.parse_config(10)

        assert str(parser.describe()) == "{RED|GREEN|BLUE}"
        assert parser.describe_value(self.ColorsByName.RED) == "RED"

    def test_to_dash_case(self):
        class Colors(enum.Enum):
            RED = "RED"
            GREEN_FORE = "GREEN_FORE"
            GREEN_BACK = "GREEN_BACK"

        parser = yuio.parse.Enum(Colors, to_dash_case=True)
        assert parser.parse("green-fore") is Colors.GREEN_FORE

    def test_to_dash_case_magic(self):
        class Colors(enum.Enum):
            __yuio_to_dash_case__ = True

            RED = "RED"
            GREEN_FORE = "GREEN_FORE"
            GREEN_BACK = "GREEN_BACK"

        parser = yuio.parse.Enum(Colors)
        assert parser.parse("green-fore") is Colors.GREEN_FORE

    def test_short(self):
        class Colors(enum.Enum):
            RED = "RED"
            GREEN_FORE = "GREEN_FORE"
            GREEN_BACK = "GREEN_BACK"

        parser = yuio.parse.Enum(Colors)
        assert parser.parse("R") is Colors.RED
        assert parser.parse("r") is Colors.RED
        with pytest.raises(
            yuio.parse.ParsingError,
            match=r"possible candidates are GREEN_FORE or GREEN_BACK",
        ):
            parser.parse("G")
        assert parser.parse("GREEN_F") is Colors.GREEN_FORE
        with pytest.raises(yuio.parse.ParsingError, match=r"Can't parse 'r' as Colors"):
            parser.parse_config("r")

    def test_from_type_hint(self):
        parser = yuio.parse.from_type_hint(self.Cuteness)
        assert isinstance(parser, yuio.parse.Enum)
        assert parser.parse(":3") is self.Cuteness.BLAHAJ

    def test_partial(self):
        parser = yuio.parse.Enum()
        with pytest.raises(TypeError, match=r"Enum requires an inner parser"):
            parser.parse("asd")  # type: ignore

        parser = yuio.parse.Enum(by_name=True)
        with pytest.raises(TypeError, match=r"Enum requires an inner parser"):
            parser.parse("asd")  # type: ignore

    def test_from_type_hint_annotated(self):
        parser = yuio.parse.from_type_hint(
            _t.Annotated[self.Cuteness, yuio.parse.Enum()]
        )
        assert parser.parse(":3") is self.Cuteness.BLAHAJ

    def test_from_type_hint_annotated_wrong_type(self):
        with pytest.raises(
            TypeError,
            match=(
                "annotating int with Enum conflicts with default "
                "parser for this type, which is Int."
            ),
        ):
            yuio.parse.from_type_hint(_t.Annotated[int, yuio.parse.Enum()])

    def test_from_type_hint_annotated_shadowing(self):
        with pytest.raises(
            TypeError,
            match=r"annotating a type with Enum will override all previous annotations",
        ):
            yuio.parse.from_type_hint(
                _t.Annotated[self.Cuteness, yuio.parse.Enum(), yuio.parse.Enum()]
            )

    def test_from_type_hint_annotated_non_partial(self):
        with pytest.raises(
            TypeError,
            match=r"don't provide inner parser when using Enum with type annotations",
        ):
            yuio.parse.from_type_hint(
                _t.Annotated[self.Colors, yuio.parse.Enum(self.Colors)]
            )

    def test_options(self):
        parser = yuio.parse.Enum(self.LongComments, by_name=True)
        options = list(parser.options())
        assert options == [
            yuio.widget.Option(
                value=self.LongComments.LONG,
                display_text="LONG",
                comment="Long comment...",
            ),
            yuio.widget.Option(
                value=self.LongComments.LONGER,
                display_text="LONGER",
                comment="Longer comment...",
            ),
        ]


class TestLiteral:
    def test_basics_string(self):
        literal = yuio.parse.Literal("a", "b", "c")
        assert literal.parse("a") == "a"
        assert literal.parse("b") == "b"
        assert literal.parse("c") == "c"

    def test_basics_int(self):
        literal = yuio.parse.Literal(1, 2, 3)
        assert literal.parse("1") == 1
        assert literal.parse("2") == 2
        assert literal.parse("3") == 3

    def test_basics_mixed_types(self):
        literal = yuio.parse.Literal("a", 1, True)
        assert literal.parse("a") == "a"
        assert literal.parse("1") == 1
        assert literal.parse("true") is True

    def test_parse_invalid_value(self):
        literal = yuio.parse.Literal("a", "b", "c")
        with pytest.raises(yuio.parse.ParsingError):
            literal.parse("d")

    def test_parse_config_valid(self):
        literal = yuio.parse.Literal("a", "b", "c")
        assert literal.parse_config("a") == "a"
        assert literal.parse_config("b") == "b"
        assert literal.parse_config("c") == "c"

    def test_parse_config_invalid(self):
        literal = yuio.parse.Literal("a", "b", "c")
        with pytest.raises(yuio.parse.ParsingError):
            literal.parse_config("d")

    def test_json_schema_strings(self):
        literal = yuio.parse.Literal("a", "b", "c")
        schema = literal.to_json_schema(yuio.json_schema.JsonSchemaContext())
        assert schema.render() == {"enum": ["a", "b", "c"]}

    def test_json_schema_ints(self):
        literal = yuio.parse.Literal(1, 2, 3)
        schema = literal.to_json_schema(yuio.json_schema.JsonSchemaContext())
        assert schema.render() == {"enum": [1, 2, 3]}

    def test_json_schema_mixed(self):
        literal = yuio.parse.Literal("a", 1, True)
        schema = literal.to_json_schema(yuio.json_schema.JsonSchemaContext())
        assert schema.render() == {"enum": ["a", 1, True]}

    def test_describe(self):
        literal = yuio.parse.Literal("a", "b", "c")
        assert str(literal.describe()) == "{a|b|c}"

    def test_describe_value(self):
        literal = yuio.parse.Literal("a", "b", "c")
        assert literal.describe_value("a") == "a"
        assert literal.describe_value("b") == "b"

    def test_options(self):
        literal = yuio.parse.Literal("a", "b", "c")
        options = literal.options()
        assert options is not None
        assert len(options) == 3

    def test_supports_parse_many(self):
        literal = yuio.parse.Literal("a", "b", "c")
        assert not literal.supports_parse_many()

    def test_check_type(self):
        literal = yuio.parse.Literal("a", "b", "c")
        assert literal.check_type("a")
        assert literal.check_type("b")
        assert not literal.check_type(1)

    def test_from_type_hint(self):
        parser = yuio.parse.from_type_hint(_t.Literal["a", "b", "c"])
        assert parser.parse("a") == "a"
        assert parser.parse("b") == "b"

    def test_single_literal(self):
        literal = yuio.parse.Literal("only")
        assert literal.parse("only") == "only"
        with pytest.raises(yuio.parse.ParsingError):
            literal.parse("other")

    def test_bool_literals(self):
        literal = yuio.parse.Literal(True, False)
        assert literal.parse("true") is True
        assert literal.parse("false") is False

    def test_json_value_conversion(self):
        literal = yuio.parse.Literal("a", "b")
        assert literal.to_json_value("a") == "a"
        assert literal.to_json_value("b") == "b"

    def test_enum_to_dash_case_magic(self):
        class Colors(enum.Enum):
            __yuio_to_dash_case__ = True

            RED = "RED"
            GREEN_FORE = "GREEN_FORE"
            GREEN_BACK = "GREEN_BACK"

        literal = yuio.parse.Literal(Colors.GREEN_FORE, Colors.GREEN_BACK)
        assert literal.parse("green-fore") is Colors.GREEN_FORE
        assert literal.parse("green-back") is Colors.GREEN_BACK

    def test_enum_by_name_and_to_dash_case_magic(self):
        class LogLevel(enum.Enum):
            __yuio_by_name__ = True
            __yuio_to_dash_case__ = True  # noqa: PIE796

            DEBUG_VERBOSE = 0
            INFO = 1

        literal = yuio.parse.Literal(LogLevel.DEBUG_VERBOSE, LogLevel.INFO)
        assert literal.parse("debug-verbose") is LogLevel.DEBUG_VERBOSE
        assert literal.to_json_value(LogLevel.DEBUG_VERBOSE) == "debug-verbose"


class TestDecimal:
    def test_basics(self):
        parser = yuio.parse.Decimal()
        assert not parser.supports_parse_many()
        assert parser.get_nargs() == 1
        assert parser.options() is None
        assert not parser.is_secret()
        with pytest.raises(RuntimeError):
            assert parser.parse_many(["1", "2", "3"])
        assert parser.describe().is_discardable()
        assert str(parser.describe()) == "<decimal>"
        assert parser.describe_value(Decimal(10)) == "10"

    def test_json_schema(self):
        parser = yuio.parse.Decimal()
        ctx = yuio.json_schema.JsonSchemaContext()
        res = parser.to_json_schema(ctx)
        assert isinstance(res, yuio.json_schema.Ref)
        assert res.ref == "#/$defs/Decimal"
        assert res.name == "Decimal"
        schema: _t.Any = ctx.render(res)
        validator = jsonschema.Draft7Validator(schema)
        validator.validate(10)
        validator.validate(10.5)
        validator.validate("NaN")
        validator.validate("sNaN")
        validator.validate("-10e2")
        with pytest.raises(jsonschema.ValidationError):
            validator.validate("what?")
        assert parser.to_json_value(Decimal(10)) == "10"

    def test_parse(self):
        parser = yuio.parse.Decimal()
        assert parser.parse("1.5") == Decimal("1.5")
        assert parser.parse("-10") == Decimal(-10)
        assert parser.parse_config(1.0) == Decimal("1.0")
        assert parser.parse_config("1.5") == Decimal("1.5")
        with pytest.raises(yuio.parse.ParsingError, match=r"Can't parse"):
            parser.parse("x")
        with pytest.raises(yuio.parse.ParsingError, match=r"Can't parse"):
            parser.parse_config("x")
        with pytest.raises(
            yuio.parse.ParsingError, match=r"Expected int, float, or str, got list"
        ):
            parser.parse_config([])

    def test_from_type_hint(self):
        assert isinstance(yuio.parse.from_type_hint(Decimal), yuio.parse.Decimal)

    def test_from_type_hint_annotated(self):
        parser = yuio.parse.from_type_hint(_t.Annotated[Decimal, yuio.parse.Decimal()])
        assert parser.parse("1.5") == 1.5

    def test_from_type_hint_annotated_wrong_type(self):
        with pytest.raises(
            TypeError,
            match=(
                "annotating int with Decimal conflicts with default "
                "parser for this type, which is Int."
            ),
        ):
            yuio.parse.from_type_hint(_t.Annotated[int, yuio.parse.Decimal()])

    def test_from_type_hint_annotated_shadowing(self):
        with pytest.raises(
            TypeError,
            match=r"annotating a type with Decimal will override all previous annotations",
        ):
            yuio.parse.from_type_hint(
                _t.Annotated[Decimal, yuio.parse.Decimal(), yuio.parse.Decimal()]
            )


class TestFraction:
    def test_basics(self):
        parser = yuio.parse.Fraction()
        assert not parser.supports_parse_many()
        assert parser.get_nargs() == 1
        assert parser.options() is None
        assert not parser.is_secret()
        with pytest.raises(RuntimeError):
            assert parser.parse_many(["1", "2", "3"])
        assert parser.describe().is_discardable()
        assert str(parser.describe()) == "<fraction>"
        assert parser.describe_value(Fraction(10)) == "10"

    def test_json_schema(self):
        parser = yuio.parse.Fraction()
        ctx = yuio.json_schema.JsonSchemaContext()
        res = parser.to_json_schema(ctx)
        assert isinstance(res, yuio.json_schema.Ref)
        assert res.ref == "#/$defs/Fraction"
        assert res.name == "Fraction"
        schema: _t.Any = ctx.render(res)
        validator = jsonschema.Draft7Validator(schema)
        validator.validate(10)
        validator.validate(10.5)
        validator.validate("NaN")
        validator.validate("1/2")
        validator.validate("-1/2")
        validator.validate("-10e2")
        with pytest.raises(jsonschema.ValidationError):
            validator.validate("what?")
        assert parser.to_json_value(Fraction("2/3")) == "2/3"

    def test_parse(self):
        parser = yuio.parse.Fraction()
        assert parser.parse("1/3") == Fraction("1/3")
        assert parser.parse("-10") == Fraction("-10")
        assert parser.parse_config(1.0) == Fraction("1.0")
        assert parser.parse_config("1/3") == Fraction("1/3")
        assert parser.parse_config([2, 5]) == Fraction("2/5")
        with pytest.raises(yuio.parse.ParsingError, match=r"Can't parse"):
            parser.parse("x")
        with pytest.raises(yuio.parse.ParsingError, match=r"division by zero"):
            parser.parse("1/0")
        with pytest.raises(yuio.parse.ParsingError, match=r"Can't parse"):
            parser.parse_config("x")
        with pytest.raises(
            yuio.parse.ParsingError,
            match=r"Expected int, float, str, or a tuple of two ints, got list",
        ):
            parser.parse_config([])
        with pytest.raises(
            yuio.parse.ParsingError, match=r"Can't parse 1/0 as fraction"
        ):
            parser.parse_config([1, 0])
        with pytest.raises(
            yuio.parse.ParsingError, match=r"Can't parse 1/nan as fraction"
        ):
            parser.parse_config([1, math.nan])
        with pytest.raises(
            yuio.parse.ParsingError, match=r"Can't parse nan as fraction"
        ):
            parser.parse_config(math.nan)

    def test_from_type_hint(self):
        assert isinstance(yuio.parse.from_type_hint(Fraction), yuio.parse.Fraction)

    def test_from_type_hint_annotated(self):
        parser = yuio.parse.from_type_hint(
            _t.Annotated[Fraction, yuio.parse.Fraction()]
        )
        assert parser.parse("1.5") == 1.5

    def test_from_type_hint_annotated_wrong_type(self):
        with pytest.raises(
            TypeError,
            match=(
                "annotating int with Fraction conflicts with default "
                "parser for this type, which is Int."
            ),
        ):
            yuio.parse.from_type_hint(_t.Annotated[int, yuio.parse.Fraction()])

    def test_from_type_hint_annotated_shadowing(self):
        with pytest.raises(
            TypeError,
            match=r"annotating a type with Fraction will override all previous annotations",
        ):
            yuio.parse.from_type_hint(
                _t.Annotated[Fraction, yuio.parse.Fraction(), yuio.parse.Fraction()]
            )


class TestJson:
    def test_basics(self):
        parser = yuio.parse.Json()
        assert not parser.supports_parse_many()
        assert parser.get_nargs() == 1
        assert parser.options() is None
        assert not parser.is_secret()
        with pytest.raises(RuntimeError):
            assert parser.parse_many(["1", "2", "3"])
        assert parser.describe().is_discardable()
        assert str(parser.describe()) == "<json>"
        assert parser.describe_value({"a": 0}) == "{'a': 0}"

    def test_unstructured(self):
        parser = yuio.parse.Json()
        assert parser.parse("[1, 2, 3]") == [1, 2, 3]
        assert parser.parse_config([1, 2, 3]) == [1, 2, 3]
        assert parser.parse_config("[1, 2, 3]") == "[1, 2, 3]"
        with pytest.raises(
            yuio.parse.ParsingError, match=r"Can't parse 'x' as JsonValue"
        ):
            parser.parse("x")
        assert isinstance(
            yuio.parse.from_type_hint(yuio.json_schema.JsonValue), yuio.parse.Json
        )
        assert (
            parser.to_json_schema(yuio.json_schema.JsonSchemaContext())
            == yuio.json_schema.Any()
        )
        assert parser.to_json_value([1, {"a": 0}]) == [1, {"a": 0}]

    def test_structured(self):
        parser = yuio.parse.Json(yuio.parse.List(yuio.parse.Int()))
        assert parser.parse("[1, 2, 3]") == [1, 2, 3]
        assert parser.parse_config([1, 2, 3]) == [1, 2, 3]
        with pytest.raises(
            yuio.parse.ParsingError, match=r"Can't parse 'x' as JsonValue"
        ):
            parser.parse("x")
        with pytest.raises(yuio.parse.ParsingError, match=r"Expected int, got float"):
            parser.parse("[1.5]")
        with pytest.raises(yuio.parse.ParsingError, match=r"Expected list, got str"):
            parser.parse_config("[1, 2, 3]")
        assert parser.to_json_schema(
            yuio.json_schema.JsonSchemaContext()
        ) == yuio.json_schema.Array(yuio.json_schema.Integer())
        assert parser.to_json_value([1, 2, 3]) == [1, 2, 3]
        with pytest.raises(TypeError):
            parser.to_json_value([1, {"a": 10}])

    def test_from_type_hint_annotated_unstructured(self):
        parser = yuio.parse.from_type_hint(
            _t.Annotated[yuio.json_schema.JsonValue, yuio.parse.Json()]
        )
        assert parser.parse("1.5") == 1.5

    def test_from_type_hint_annotated_structured(self):
        parser = yuio.parse.from_type_hint(_t.Annotated[list[int], yuio.parse.Json()])
        assert parser.parse("[1, 2, 3]") == [1, 2, 3]
        assert parser.parse_config([1, 2, 3]) == [1, 2, 3]
        with pytest.raises(
            yuio.parse.ParsingError, match=r"Can't parse 'x' as JsonValue"
        ):
            parser.parse("x")
        with pytest.raises(yuio.parse.ParsingError, match=r"Expected list, got str"):
            parser.parse_config("[1, 2, 3]")

    def test_from_type_hint_annotated_shadowing(self):
        parser = yuio.parse.from_type_hint(
            _t.Annotated[
                yuio.json_schema.JsonValue, yuio.parse.Json(), yuio.parse.Json()
            ]
        )
        assert parser.parse("[1, 2, 3]") == [1, 2, 3]
        assert parser.parse_config([1, 2, 3]) == [1, 2, 3]

    def test_from_type_hint_annotated_unstructured_non_partial(self):
        with pytest.raises(
            TypeError,
            match=r"don't provide inner parser when using Json with type annotations",
        ):
            yuio.parse.from_type_hint(
                _t.Annotated[
                    yuio.json_schema.JsonValue, yuio.parse.Json(yuio.parse.Int())
                ]
            )

    def test_from_type_hint_annotated_structured_non_partial(self):
        with pytest.raises(
            TypeError,
            match=r"don't provide inner parser when using Json with type annotations",
        ):
            yuio.parse.from_type_hint(
                _t.Annotated[int, yuio.parse.Json(yuio.parse.Int())]
            )


class TestDateTime:
    def test_basics(self):
        parser = yuio.parse.DateTime()
        assert not parser.supports_parse_many()
        assert parser.get_nargs() == 1
        assert parser.options() is None
        assert not parser.is_secret()
        with pytest.raises(RuntimeError):
            assert parser.parse_many(["1", "2", "3"])
        assert str(parser.describe()) == "YYYY-MM-DD[ HH:MM:SS]"
        assert (
            parser.describe_value(datetime.datetime(2025, 1, 1))
            == "2025-01-01 00:00:00"
        )

    def test_json_schema(self):
        parser = yuio.parse.DateTime()
        ctx = yuio.json_schema.JsonSchemaContext()
        res = parser.to_json_schema(ctx)
        assert isinstance(res, yuio.json_schema.Ref)
        assert res.ref == "#/$defs/DateTime"
        assert res.name == "DateTime"
        schema: _t.Any = ctx.render(res)
        validator = jsonschema.Draft7Validator(schema)
        validator.validate("2025-01-01 15:00")
        validator.validate("20250101T15:00")
        validator.validate("2025-W10-2")
        with pytest.raises(jsonschema.ValidationError):
            validator.validate("what?")
        with pytest.raises(jsonschema.ValidationError):
            validator.validate("2025W10-2")
        with pytest.raises(jsonschema.ValidationError):
            validator.validate(10)
        assert (
            parser.to_json_value(datetime.datetime(2025, 1, 1, 15))
            == "2025-01-01 15:00:00"
        )

    def test_parse(self):
        parser = yuio.parse.DateTime()

        assert parser.parse("2007-01-02T10:00:05.001") == datetime.datetime(
            2007, 1, 2, 10, 0, 5, 1000
        )
        assert parser.parse("2007-01-02 10:00:05.001") == datetime.datetime(
            2007, 1, 2, 10, 0, 5, 1000
        )
        assert parser.parse_config("2007-01-02T10:00:05.001") == datetime.datetime(
            2007, 1, 2, 10, 0, 5, 1000
        )
        assert parser.parse_config(
            datetime.datetime(2007, 1, 2, 10, 0, 5, 1000)
        ) == datetime.datetime(2007, 1, 2, 10, 0, 5, 1000)
        with pytest.raises(yuio.parse.ParsingError, match=r"Can't parse"):
            parser.parse("2007 01 02")
        with pytest.raises(yuio.parse.ParsingError, match=r"Expected str"):
            parser.parse_config(10)

    def test_from_type_hint(self):
        assert isinstance(
            yuio.parse.from_type_hint(datetime.datetime), yuio.parse.DateTime
        )

    def test_from_type_hint_annotated(self):
        parser = yuio.parse.from_type_hint(
            _t.Annotated[datetime.datetime, yuio.parse.DateTime()]
        )
        assert parser.parse("2007-01-02 10:00:05.001") == datetime.datetime(
            2007, 1, 2, 10, 0, 5, 1000
        )

    def test_from_type_hint_annotated_wrong_type(self):
        with pytest.raises(
            TypeError,
            match=(
                "annotating int with DateTime conflicts with default "
                "parser for this type, which is Int."
            ),
        ):
            yuio.parse.from_type_hint(_t.Annotated[int, yuio.parse.DateTime()])

    def test_from_type_hint_annotated_shadowing(self):
        with pytest.raises(
            TypeError,
            match=r"annotating a type with DateTime will override all previous annotations",
        ):
            yuio.parse.from_type_hint(
                _t.Annotated[
                    datetime.datetime, yuio.parse.DateTime(), yuio.parse.DateTime()
                ]
            )


class TestDate:
    def test_basics(self):
        parser = yuio.parse.Date()
        assert not parser.supports_parse_many()
        assert parser.get_nargs() == 1
        assert parser.options() is None
        assert not parser.is_secret()
        with pytest.raises(RuntimeError):
            assert parser.parse_many(["1", "2", "3"])
        assert str(parser.describe()) == "YYYY-MM-DD"
        assert parser.describe_value(datetime.date(2025, 1, 1)) == "2025-01-01"

    def test_json_schema(self):
        parser = yuio.parse.Date()
        ctx = yuio.json_schema.JsonSchemaContext()
        res = parser.to_json_schema(ctx)
        assert isinstance(res, yuio.json_schema.Ref)
        assert res.ref == "#/$defs/Date"
        assert res.name == "Date"
        schema: _t.Any = ctx.render(res)
        validator = jsonschema.Draft7Validator(schema)
        validator.validate("2025-01-01")
        validator.validate("20250101")
        validator.validate("2025-W10-2")
        with pytest.raises(jsonschema.ValidationError):
            validator.validate("what?")
        with pytest.raises(jsonschema.ValidationError):
            validator.validate("2025W10-2")
        with pytest.raises(jsonschema.ValidationError):
            validator.validate(10)
        assert parser.to_json_value(datetime.date(2025, 1, 1)) == "2025-01-01"

    def test_parse(self):
        parser = yuio.parse.Date()

        assert parser.parse("2007-01-02") == datetime.date(2007, 1, 2)
        assert parser.parse_config("2007-01-02") == datetime.date(2007, 1, 2)
        assert parser.parse_config(datetime.date(2007, 1, 2)) == datetime.date(
            2007, 1, 2
        )
        assert parser.parse_config(datetime.datetime(2007, 1, 2)) == datetime.date(
            2007, 1, 2
        )
        with pytest.raises(yuio.parse.ParsingError, match=r"Can't parse"):
            parser.parse("2007 01 02")
        with pytest.raises(yuio.parse.ParsingError, match=r"Expected str"):
            parser.parse_config(10)
        with pytest.raises(yuio.parse.ParsingError, match=r"Expected str"):
            parser.parse_config(datetime.time(10, 1))

    def test_from_type_hint(self):
        assert isinstance(yuio.parse.from_type_hint(datetime.date), yuio.parse.Date)

    def test_from_type_hint_annotated(self):
        parser = yuio.parse.from_type_hint(
            _t.Annotated[datetime.date, yuio.parse.Date()]
        )
        assert parser.parse("2007-01-02") == datetime.date(2007, 1, 2)

    def test_from_type_hint_annotated_wrong_type(self):
        with pytest.raises(
            TypeError,
            match=(
                "annotating int with Date conflicts with default "
                "parser for this type, which is Int."
            ),
        ):
            yuio.parse.from_type_hint(_t.Annotated[int, yuio.parse.Date()])

    def test_from_type_hint_annotated_shadowing(self):
        with pytest.raises(
            TypeError,
            match=r"annotating a type with Date will override all previous annotations",
        ):
            yuio.parse.from_type_hint(
                _t.Annotated[datetime.date, yuio.parse.Date(), yuio.parse.Date()]
            )


class TestTime:
    def test_basics(self):
        parser = yuio.parse.Time()
        assert not parser.supports_parse_many()
        assert parser.get_nargs() == 1
        assert parser.options() is None
        assert not parser.is_secret()
        with pytest.raises(RuntimeError):
            assert parser.parse_many(["1", "2", "3"])
        assert str(parser.describe()) == "HH:MM:SS"
        assert parser.describe_value(datetime.time()) == "00:00:00"

    def test_json_schema(self):
        parser = yuio.parse.Time()
        ctx = yuio.json_schema.JsonSchemaContext()
        res = parser.to_json_schema(ctx)
        assert isinstance(res, yuio.json_schema.Ref)
        assert res.ref == "#/$defs/Time"
        assert res.name == "Time"
        schema: _t.Any = ctx.render(res)
        validator = jsonschema.Draft7Validator(schema)
        validator.validate("15:00")
        validator.validate("15:00:00.123432Z")
        validator.validate("15:00:00-02")
        with pytest.raises(jsonschema.ValidationError):
            validator.validate("what?")
        with pytest.raises(jsonschema.ValidationError):
            validator.validate("15:00:00-02Z")
        with pytest.raises(jsonschema.ValidationError):
            validator.validate(10)
        assert parser.to_json_value(datetime.time(15, 00)) == "15:00:00"

    def test_parse(self):
        parser = yuio.parse.Time()

        assert parser.parse("10:05") == datetime.time(10, 5)
        assert parser.parse_config("10:05") == datetime.time(10, 5)
        assert parser.parse_config(datetime.time(10, 5)) == datetime.time(10, 5)
        assert parser.parse_config(
            datetime.datetime(2007, 1, 2, 12, 30, 5)
        ) == datetime.time(12, 30, 5)
        with pytest.raises(yuio.parse.ParsingError, match=r"Can't parse"):
            parser.parse("10?05")
        with pytest.raises(yuio.parse.ParsingError, match=r"Expected str"):
            parser.parse_config(10)
        with pytest.raises(yuio.parse.ParsingError, match=r"Expected str"):
            parser.parse_config(datetime.date(1996, 1, 1))

    def test_from_type_hint(self):
        assert isinstance(yuio.parse.from_type_hint(datetime.time), yuio.parse.Time)

    def test_from_type_hint_annotated(self):
        parser = yuio.parse.from_type_hint(
            _t.Annotated[datetime.time, yuio.parse.Time()]
        )
        assert parser.parse("10:00:05.001") == datetime.time(10, 0, 5, 1000)

    def test_from_type_hint_annotated_wrong_type(self):
        with pytest.raises(
            TypeError,
            match=(
                "annotating int with Time conflicts with default "
                "parser for this type, which is Int."
            ),
        ):
            yuio.parse.from_type_hint(_t.Annotated[int, yuio.parse.Time()])

    def test_from_type_hint_annotated_shadowing(self):
        with pytest.raises(
            TypeError,
            match=r"annotating a type with Time will override all previous annotations",
        ):
            yuio.parse.from_type_hint(
                _t.Annotated[datetime.time, yuio.parse.Time(), yuio.parse.Time()]
            )


class TestTimeDelta:
    def test_basics(self):
        parser = yuio.parse.TimeDelta()
        assert not parser.supports_parse_many()
        assert parser.get_nargs() == 1
        assert parser.options() is None
        assert not parser.is_secret()
        with pytest.raises(RuntimeError):
            assert parser.parse_many(["1", "2", "3"])
        assert str(parser.describe()) == "[+|-]HH:MM:SS"
        assert parser.describe_value(datetime.timedelta(hours=10)) == "10:00:00"

    def test_json_schema(self):
        parser = yuio.parse.TimeDelta()
        ctx = yuio.json_schema.JsonSchemaContext()
        res = parser.to_json_schema(ctx)
        assert isinstance(res, yuio.json_schema.Ref)
        assert res.ref == "#/$defs/TimeDelta"
        assert res.name == "TimeDelta"
        schema: _t.Any = ctx.render(res)
        validator = jsonschema.Draft7Validator(schema)
        validator.validate("1day")
        validator.validate("-1 day")
        validator.validate("2 weeks 1 day 15:00:00")
        with pytest.raises(jsonschema.ValidationError):
            validator.validate("what?")
        with pytest.raises(jsonschema.ValidationError):
            validator.validate("2 weeks 1 day,")
        with pytest.raises(jsonschema.ValidationError):
            validator.validate(", 15:00:00")
        with pytest.raises(jsonschema.ValidationError):
            validator.validate(10)
        assert parser.to_json_value(datetime.timedelta(1, 25)) == "1 day, 0:00:25"

    def test_parse(self):
        parser = yuio.parse.TimeDelta()

        assert parser.parse("1w") == datetime.timedelta(weeks=1)
        assert parser.parse("1week") == datetime.timedelta(weeks=1)
        assert parser.parse("5weeks") == datetime.timedelta(weeks=5)
        assert parser.parse("2d") == datetime.timedelta(days=2)
        assert parser.parse("1day") == datetime.timedelta(days=1)
        assert parser.parse("3days") == datetime.timedelta(days=3)
        assert parser.parse("5s") == datetime.timedelta(seconds=5)
        assert parser.parse("1sec") == datetime.timedelta(seconds=1)
        assert parser.parse("2second") == datetime.timedelta(seconds=2)
        assert parser.parse("3secs") == datetime.timedelta(seconds=3)
        assert parser.parse("4seconds") == datetime.timedelta(seconds=4)
        assert parser.parse("5m") == datetime.timedelta(minutes=5)
        assert parser.parse("1min") == datetime.timedelta(minutes=1)
        assert parser.parse("2minute") == datetime.timedelta(minutes=2)
        assert parser.parse("3mins") == datetime.timedelta(minutes=3)
        assert parser.parse("4minutes") == datetime.timedelta(minutes=4)
        assert parser.parse("5h") == datetime.timedelta(hours=5)
        assert parser.parse("1h") == datetime.timedelta(hours=1)
        assert parser.parse("1hr") == datetime.timedelta(hours=1)
        assert parser.parse("2hour") == datetime.timedelta(hours=2)
        assert parser.parse("3hrs") == datetime.timedelta(hours=3)
        assert parser.parse("4hours") == datetime.timedelta(hours=4)
        assert parser.parse("5ms") == datetime.timedelta(milliseconds=5)
        assert parser.parse("5l") == datetime.timedelta(milliseconds=5)
        assert parser.parse("1milli") == datetime.timedelta(milliseconds=1)
        assert parser.parse("2millis") == datetime.timedelta(milliseconds=2)
        assert parser.parse("3millisecond") == datetime.timedelta(milliseconds=3)
        assert parser.parse("4milliseconds") == datetime.timedelta(milliseconds=4)
        assert parser.parse("5us") == datetime.timedelta(microseconds=5)
        assert parser.parse("5u") == datetime.timedelta(microseconds=5)
        assert parser.parse("1micro") == datetime.timedelta(microseconds=1)
        assert parser.parse("2micros") == datetime.timedelta(microseconds=2)
        assert parser.parse("3microsecond") == datetime.timedelta(microseconds=3)
        assert parser.parse("4microseconds") == datetime.timedelta(microseconds=4)

        assert parser.parse("1d5secs") == datetime.timedelta(1, 5)
        assert parser.parse("1d 5secs") == datetime.timedelta(1, 5)
        assert parser.parse("-1d5secs") == -datetime.timedelta(1, 5)
        assert parser.parse("- 1d 5secs") == -datetime.timedelta(1, 5)

        assert parser.parse("10:00:01") == datetime.timedelta(hours=10, seconds=1)
        assert parser.parse("-10:00:01") == datetime.timedelta(hours=-10, seconds=-1)

        assert parser.parse("1d 05:00") == datetime.timedelta(days=1, hours=5)
        assert parser.parse("+1d +05:00") == datetime.timedelta(days=1, hours=5)
        assert parser.parse("-1d 05:00") == datetime.timedelta(days=-1, hours=5)
        assert parser.parse("-1d +05:00") == datetime.timedelta(days=-1, hours=5)
        assert parser.parse("-1d -05:00") == datetime.timedelta(days=-1, hours=-5)
        assert parser.parse("-1d2h +05:00") == datetime.timedelta(days=-1, hours=-2 + 5)

        assert parser.parse("1d, +5:00") == datetime.timedelta(days=1, hours=5)

        with pytest.raises(yuio.parse.ParsingError, match=r"empty timedelta"):
            parser.parse("")

        with pytest.raises(yuio.parse.ParsingError, match=r"Can't parse"):
            parser.parse("-")

        with pytest.raises(yuio.parse.ParsingError, match=r"Can't parse"):
            parser.parse("00:00,")

        with pytest.raises(yuio.parse.ParsingError, match=r"Can't parse"):
            parser.parse(",00:00")

        with pytest.raises(yuio.parse.ParsingError, match=r"Can't parse"):
            parser.parse("00")

        with pytest.raises(yuio.parse.ParsingError, match=r"Can't parse"):
            parser.parse("1 megasecond")

        assert parser.parse_config("10:00:01") == datetime.timedelta(
            hours=10, seconds=1
        )
        assert parser.parse_config(
            datetime.timedelta(hours=10, seconds=1)
        ) == datetime.timedelta(hours=10, seconds=1)
        with pytest.raises(yuio.parse.ParsingError, match=r"Expected str, got int: 10"):
            parser.parse_config(10)

    def test_from_type_hint(self):
        assert isinstance(
            yuio.parse.from_type_hint(datetime.timedelta), yuio.parse.TimeDelta
        )

    def test_from_type_hint_annotated(self):
        parser = yuio.parse.from_type_hint(
            _t.Annotated[datetime.timedelta, yuio.parse.TimeDelta()]
        )
        assert parser.parse("01:00") == datetime.timedelta(hours=1)

    def test_from_type_hint_annotated_wrong_type(self):
        with pytest.raises(
            TypeError,
            match=(
                "annotating int with TimeDelta conflicts with default "
                "parser for this type, which is Int."
            ),
        ):
            yuio.parse.from_type_hint(_t.Annotated[int, yuio.parse.TimeDelta()])

    def test_from_type_hint_annotated_shadowing(self):
        with pytest.raises(
            TypeError,
            match=r"annotating a type with TimeDelta will override all previous annotations",
        ):
            yuio.parse.from_type_hint(
                _t.Annotated[
                    datetime.timedelta, yuio.parse.TimeDelta(), yuio.parse.TimeDelta()
                ]
            )


class TestSeconds:
    def test_basics(self):
        parser = yuio.parse.Seconds()
        assert not parser.describe().is_discardable()
        assert str(parser.describe()) == "<seconds>"
        assert parser.describe_value(datetime.timedelta(seconds=1.5)) == "1.5"


class TestPath:
    def test_basics(self):
        parser = yuio.parse.Path()
        assert not parser.supports_parse_many()
        assert parser.get_nargs() == 1
        assert parser.options() is None
        assert not parser.is_secret()
        with pytest.raises(RuntimeError):
            assert parser.parse_many(["1", "2", "3"])
        assert parser.describe().is_discardable()
        assert str(parser.describe()) == "<path>"
        assert parser.describe_value(pathlib.Path("/")) == os.path.sep

        parser = yuio.parse.Path(extensions=[".toml"])
        assert str(parser.describe()) == "<*.toml>"
        parser = yuio.parse.Path(extensions=[".toml", ".yaml"])
        assert str(parser.describe()) == "{<*.toml>|<*.yaml>}"

    def test_json_schema(self):
        parser = yuio.parse.Path()
        assert (
            parser.to_json_schema(yuio.json_schema.JsonSchemaContext())
            == yuio.json_schema.String()
        )
        assert parser.to_json_value(pathlib.Path("path")) == "path"

    def test_parse(self):
        parser = yuio.parse.Path()
        assert parser.parse("/a/s/d") == pathlib.Path("/a/s/d").resolve().absolute()
        assert parser.parse("/a/s/d/..") == pathlib.Path("/a/s").resolve().absolute()
        assert parser.parse("a/s/d") == pathlib.Path("a/s/d").resolve().absolute()
        assert parser.parse("./a/s/./d") == pathlib.Path("a/s/d").resolve().absolute()
        assert (
            parser.parse("~/a")
            == pathlib.Path(os.path.expanduser("~/a")).resolve().absolute()
        )
        assert (
            parser.parse_config("/a/s/d") == pathlib.Path("/a/s/d").resolve().absolute()
        )
        assert (
            parser.parse_config("/a/s/d/..")
            == pathlib.Path("/a/s").resolve().absolute()
        )
        assert (
            parser.parse_config("a/s/d") == pathlib.Path("a/s/d").resolve().absolute()
        )
        assert (
            parser.parse_config("./a/s/./d")
            == pathlib.Path("a/s/d").resolve().absolute()
        )
        assert (
            parser.parse_config("~/a")
            == pathlib.Path(os.path.expanduser("~/a")).resolve().absolute()
        )
        with pytest.raises(yuio.parse.ParsingError, match=r"Expected str"):
            parser.parse_config(10)

    def test_extensions(self):
        parser = yuio.parse.Path(extensions=[".cfg", ".txt"])
        assert (
            parser.parse("/a/s/d.cfg")
            == pathlib.Path("/a/s/d.cfg").resolve().absolute()
        )
        assert (
            parser.parse("/a/s/d.txt")
            == pathlib.Path("/a/s/d.txt").resolve().absolute()
        )
        with pytest.raises(
            yuio.parse.ParsingError, match=r"should have extension \.cfg or \.txt"
        ):
            parser.parse("file.sql")

    def test_from_type_hint(self):
        assert isinstance(yuio.parse.from_type_hint(pathlib.Path), yuio.parse.Path)

    def test_from_type_hint_annotated(self):
        parser = yuio.parse.from_type_hint(
            _t.Annotated[pathlib.Path, yuio.parse.Path()]
        )
        assert parser.parse("/a/s/d") == pathlib.Path("/a/s/d").resolve().absolute()

    def test_from_type_hint_annotated_extensions(self):
        parser = yuio.parse.from_type_hint(
            _t.Annotated[pathlib.Path, yuio.parse.Path(extensions=[".x"])]
        )
        assert parser.parse("/a/s/d.x") == pathlib.Path("/a/s/d.x").resolve().absolute()
        with pytest.raises(yuio.parse.ParsingError, match=r"should have extension \.x"):
            parser.parse("file.y")

    def test_from_type_hint_annotated_wrong_type(self):
        with pytest.raises(
            TypeError,
            match=(
                "annotating int with Path conflicts with default "
                "parser for this type, which is Int."
            ),
        ):
            yuio.parse.from_type_hint(_t.Annotated[int, yuio.parse.Path()])

    def test_from_type_hint_annotated_shadowing(self):
        with pytest.raises(
            TypeError,
            match=r"annotating a type with Path will override all previous annotations",
        ):
            yuio.parse.from_type_hint(
                _t.Annotated[pathlib.Path, yuio.parse.Path(), yuio.parse.Path()]
            )


class TestExistingPath:
    def test_parse(self, tmpdir):
        tmpdir.join("file.cfg").write("hi!")

        parser = yuio.parse.ExistingPath()
        with pytest.raises(yuio.parse.ParsingError, match=r"doesn't exist"):
            parser.parse(tmpdir.join("file2.cfg").strpath)
        assert (
            str(parser.parse(tmpdir.join("file.cfg").strpath))
            == tmpdir.join("file.cfg").strpath
        )

    def test_from_type_hint_annotated(self):
        parser = yuio.parse.from_type_hint(
            _t.Annotated[pathlib.Path, yuio.parse.ExistingPath()]
        )
        assert isinstance(parser, yuio.parse.ExistingPath)


class TestNonExistentPath:
    def test_parse(self, tmpdir):
        tmpdir.join("file.cfg").write("hi!")

        parser = yuio.parse.NonExistentPath()
        with pytest.raises(yuio.parse.ParsingError, match=r"already exists"):
            parser.parse(tmpdir.join("file.cfg").strpath)
        assert (
            str(parser.parse(tmpdir.join("file2.cfg").strpath))
            == tmpdir.join("file2.cfg").strpath
        )

    def test_from_type_hint_annotated(self):
        parser = yuio.parse.from_type_hint(
            _t.Annotated[pathlib.Path, yuio.parse.NonExistentPath()]
        )
        assert isinstance(parser, yuio.parse.NonExistentPath)


class TestFile:
    def test_parse(self, tmpdir):
        tmpdir.join("file.cfg").write("hi!")

        parser = yuio.parse.File()
        assert (
            str(parser.parse(tmpdir.join("file.cfg").strpath))
            == tmpdir.join("file.cfg").strpath
        )
        assert (
            str(parser.parse(tmpdir.join("file.txt").strpath))
            == tmpdir.join("file.txt").strpath
        )
        with pytest.raises(yuio.parse.ParsingError, match=r"is not a file"):
            parser.parse(tmpdir.strpath)

        parser = yuio.parse.File(extensions=[".cfg", ".txt"])
        assert (
            str(parser.parse(tmpdir.join("file.cfg").strpath))
            == tmpdir.join("file.cfg").strpath
        )
        assert (
            str(parser.parse(tmpdir.join("file.txt").strpath))
            == tmpdir.join("file.txt").strpath
        )
        with pytest.raises(
            yuio.parse.ParsingError, match=r"should have extension \.cfg or \.txt"
        ):
            parser.parse(tmpdir.join("file.sql").strpath)

    def test_from_type_hint_annotated(self):
        parser = yuio.parse.from_type_hint(
            _t.Annotated[pathlib.Path, yuio.parse.File()]
        )
        assert isinstance(parser, yuio.parse.File)


class TestExistingFile:
    def test_parse(self, tmpdir):
        tmpdir.join("file.cfg").write("hi!")

        parser = yuio.parse.ExistingFile()
        assert (
            str(parser.parse(tmpdir.join("file.cfg").strpath))
            == tmpdir.join("file.cfg").strpath
        )
        with pytest.raises(yuio.parse.ParsingError, match=r"doesn't exist"):
            parser.parse(tmpdir.join("file.txt").strpath)
        with pytest.raises(yuio.parse.ParsingError, match=r"is not a file"):
            parser.parse(tmpdir.strpath)

        parser = yuio.parse.ExistingFile(extensions=[".cfg"])
        with pytest.raises(
            yuio.parse.ParsingError, match=r"should have extension \.cfg"
        ):
            parser.parse(tmpdir.join("file.sql").strpath)

    def test_from_type_hint_annotated(self):
        parser = yuio.parse.from_type_hint(
            _t.Annotated[pathlib.Path, yuio.parse.ExistingFile()]
        )
        assert isinstance(parser, yuio.parse.ExistingFile)


class TestNonExistentFile:
    def test_parse(self, tmpdir):
        tmpdir.join("file.cfg").write("hi!")

        parser = yuio.parse.NonExistentFile()
        assert (
            str(parser.parse(tmpdir.join("file.txt").strpath))
            == tmpdir.join("file.txt").strpath
        )
        with pytest.raises(yuio.parse.ParsingError, match=r"already exists"):
            parser.parse(tmpdir.join("file.cfg").strpath)

    def test_completes_files(self):
        assert isinstance(yuio.parse.NonExistentFile().completer(), yuio.complete.File)

    def test_from_type_hint_annotated(self):
        parser = yuio.parse.from_type_hint(
            _t.Annotated[pathlib.Path, yuio.parse.NonExistentFile()]
        )
        assert isinstance(parser, yuio.parse.NonExistentFile)


class TestDir:
    def test_parse(self, tmpdir):
        tmpdir.join("file.cfg").write("hi!")

        parser = yuio.parse.Dir()
        assert str(parser.parse("~")) == os.path.expanduser("~")
        assert str(parser.parse(tmpdir.strpath)) == tmpdir.strpath
        assert (
            str(parser.parse(tmpdir.join("subdir").strpath))
            == tmpdir.join("subdir").strpath
        )
        with pytest.raises(yuio.parse.ParsingError, match=r"is not a directory"):
            parser.parse(tmpdir.join("file.cfg").strpath)

    def test_from_type_hint_annotated(self):
        parser = yuio.parse.from_type_hint(_t.Annotated[pathlib.Path, yuio.parse.Dir()])
        assert isinstance(parser, yuio.parse.Dir)


class TestExistingDir:
    def test_parse(self, tmpdir):
        tmpdir.join("file.cfg").write("hi!")

        parser = yuio.parse.ExistingDir()
        assert str(parser.parse(tmpdir.strpath)) == tmpdir.strpath
        with pytest.raises(yuio.parse.ParsingError, match=r"doesn't exist"):
            parser.parse(tmpdir.join("subdir").strpath)
        with pytest.raises(yuio.parse.ParsingError, match=r"is not a directory"):
            parser.parse(tmpdir.join("file.cfg").strpath)

    def test_from_type_hint_annotated(self):
        parser = yuio.parse.from_type_hint(
            _t.Annotated[pathlib.Path, yuio.parse.ExistingDir()]
        )
        assert isinstance(parser, yuio.parse.ExistingDir)


class TestNonExistentDir:
    def test_parse(self, tmpdir):
        parser = yuio.parse.NonExistentDir()
        assert (
            str(parser.parse(tmpdir.join("subdir").strpath))
            == tmpdir.join("subdir").strpath
        )
        with pytest.raises(yuio.parse.ParsingError, match=r"already exists"):
            parser.parse(tmpdir.strpath)

    def test_completes_directories(self):
        assert isinstance(yuio.parse.NonExistentDir().completer(), yuio.complete.Dir)

    def test_from_type_hint_annotated(self):
        parser = yuio.parse.from_type_hint(
            _t.Annotated[pathlib.Path, yuio.parse.NonExistentDir()]
        )
        assert isinstance(parser, yuio.parse.NonExistentDir)


class TestPathAliases:
    @pytest.mark.parametrize(
        "name", ["ExistingDir", "NonExistentDir", "ExistingFile", "NonExistentFile"]
    )
    def test_an_alias_resolves_to_its_parser(self, name):
        parser = yuio.parse.from_type_hint(getattr(yuio.ty, name))
        assert isinstance(parser, getattr(yuio.parse, name))


class TestGitRepo:
    def test_parse(self, tmpdir):
        tmpdir.join("file.cfg").write("hi!")

        parser = yuio.parse.GitRepo()
        with pytest.raises(yuio.parse.ParsingError, match=r"is not a git repository"):
            parser.parse(tmpdir.strpath)
        with pytest.raises(yuio.parse.ParsingError, match=r"doesn't exist"):
            parser.parse(tmpdir.join("subdir").strpath)
        with pytest.raises(yuio.parse.ParsingError, match=r"is not a directory"):
            parser.parse(tmpdir.join("file.cfg").strpath)

        tmpdir.join(".git").mkdir()

        assert str(parser.parse(tmpdir.strpath)) == tmpdir.strpath

    def test_from_type_hint_annotated(self):
        parser = yuio.parse.from_type_hint(
            _t.Annotated[pathlib.Path, yuio.parse.GitRepo()]
        )
        assert isinstance(parser, yuio.parse.GitRepo)


class TestBound:
    def test_api(self):
        with pytest.raises(TypeError, match=r"lower and lower_inclusive"):
            yuio.parse.Bound(yuio.parse.Int(), lower=0, lower_inclusive=1)
        with pytest.raises(TypeError, match=r"upper and upper_inclusive"):
            yuio.parse.Bound(yuio.parse.Int(), upper=0, upper_inclusive=1)

    def test_empty_bounds(self):
        parser = yuio.parse.Bound(yuio.parse.Int())
        assert parser.parse("0") == 0
        assert parser.parse("-10") == -10
        assert parser.parse("10") == 10

    def test_gt(self):
        parser = yuio.parse.Gt(yuio.parse.Int(), 0)
        assert parser.parse("10") == 10
        with pytest.raises(yuio.parse.ParsingError, match=r"should be greater than 0"):
            parser.parse("-1")
        with pytest.raises(yuio.parse.ParsingError, match=r"should be greater than 0"):
            parser.parse("0")

    def test_ge(self):
        parser = yuio.parse.Ge(yuio.parse.Int(), 0)
        assert parser.parse("10") == 10
        assert parser.parse("0") == 0
        with pytest.raises(
            yuio.parse.ParsingError, match=r"should be greater than or equal to 0"
        ):
            parser.parse("-1")

    def test_lt(self):
        parser = yuio.parse.Lt(yuio.parse.Int(), 10)
        assert parser.parse("5") == 5
        with pytest.raises(yuio.parse.ParsingError, match=r"should be lesser than 10"):
            parser.parse("10")
        with pytest.raises(yuio.parse.ParsingError, match=r"should be lesser than 10"):
            parser.parse("11")

    def test_le(self):
        parser = yuio.parse.Le(yuio.parse.Int(), 10)
        assert parser.parse("5") == 5
        assert parser.parse("10") == 10
        with pytest.raises(
            yuio.parse.ParsingError, match=r"should be lesser than or equal to 10"
        ):
            parser.parse("11")

    def test_range_inclusive(self):
        parser = yuio.parse.Bound(
            yuio.parse.Int(), lower_inclusive=0, upper_inclusive=5
        )
        assert parser.parse("0") == 0
        assert parser.parse("2") == 2
        assert parser.parse("5") == 5
        with pytest.raises(
            yuio.parse.ParsingError, match=r"should be greater than or equal to 0"
        ):
            parser.parse("-1")
        with pytest.raises(
            yuio.parse.ParsingError, match=r"should be lesser than or equal to 5"
        ):
            parser.parse("6")

    def test_range_non_inclusive(self):
        parser = yuio.parse.Bound(yuio.parse.Int(), lower=0, upper=5)
        assert parser.parse("2") == 2
        with pytest.raises(yuio.parse.ParsingError, match=r"should be greater than 0"):
            parser.parse("0")
        with pytest.raises(yuio.parse.ParsingError, match=r"should be lesser than 5"):
            parser.parse("5")

    def test_partial(self):
        parser = yuio.parse.Bound()
        with pytest.raises(TypeError, match=r"Bound requires an inner parser"):
            parser.parse("asd")  # type: ignore

    def test_from_type_hint_annotated(self):
        parser = yuio.parse.from_type_hint(
            _t.Annotated[int, yuio.parse.Bound(lower_inclusive=0, upper=10)]
        )
        assert parser.parse("0") == 0
        assert parser.parse("9") == 9
        with pytest.raises(yuio.parse.ParsingError, match=r"should be lesser than 10"):
            parser.parse("10")

    def test_from_type_hint_annotated_combine(self):
        parser = yuio.parse.from_type_hint(
            _t.Annotated[
                int, yuio.parse.Bound(lower_inclusive=0), yuio.parse.Bound(upper=10)
            ]
        )
        assert parser.parse("0") == 0
        assert parser.parse("9") == 9
        with pytest.raises(yuio.parse.ParsingError, match=r"should be lesser than 10"):
            parser.parse("10")

    def test_from_type_hint_annotated_non_partial(self):
        with pytest.raises(
            TypeError,
            match=r"don't provide inner parser when using Bound with type annotations",
        ):
            yuio.parse.from_type_hint(
                _t.Annotated[int, yuio.parse.Bound(yuio.parse.Int())]
            )

    def test_gt_annotated(self):
        parser = yuio.parse.from_type_hint(_t.Annotated[int, yuio.parse.Gt(0)])
        assert parser.parse("10") == 10
        with pytest.raises(yuio.parse.ParsingError, match=r"should be greater than 0"):
            parser.parse("-1")
        with pytest.raises(yuio.parse.ParsingError, match=r"should be greater than 0"):
            parser.parse("0")
        with pytest.raises(TypeError):
            yuio.parse.from_type_hint(
                _t.Annotated[int, yuio.parse.Gt(yuio.parse.Int(), 0, 0)]  # type: ignore
            )

    def test_ge_annotated(self):
        parser = yuio.parse.from_type_hint(_t.Annotated[int, yuio.parse.Ge(0)])
        assert parser.parse("10") == 10
        assert parser.parse("0") == 0
        with pytest.raises(
            yuio.parse.ParsingError, match=r"should be greater than or equal to 0"
        ):
            parser.parse("-1")
        with pytest.raises(TypeError):
            yuio.parse.from_type_hint(
                _t.Annotated[int, yuio.parse.Ge(yuio.parse.Int(), 0, 0)]  # type: ignore
            )

    def test_lt_annotated(self):
        parser = yuio.parse.from_type_hint(_t.Annotated[int, yuio.parse.Lt(10)])
        assert parser.parse("5") == 5
        with pytest.raises(yuio.parse.ParsingError, match=r"should be lesser than 10"):
            parser.parse("10")
        with pytest.raises(yuio.parse.ParsingError, match=r"should be lesser than 10"):
            parser.parse("11")
        with pytest.raises(TypeError):
            yuio.parse.from_type_hint(
                _t.Annotated[int, yuio.parse.Lt(yuio.parse.Int(), 10, 0)]  # type: ignore
            )

    def test_le_annotated(self):
        parser = yuio.parse.from_type_hint(_t.Annotated[int, yuio.parse.Le(10)])
        assert parser.parse("5") == 5
        assert parser.parse("10") == 10
        with pytest.raises(
            yuio.parse.ParsingError, match=r"should be lesser than or equal to 10"
        ):
            parser.parse("11")
        with pytest.raises(TypeError):
            yuio.parse.from_type_hint(
                _t.Annotated[int, yuio.parse.Le(yuio.parse.Int(), 10, 0)]  # type: ignore
            )

    def test_len_bound_json_schema_inclusive(self):
        parser = yuio.parse.LenBound(
            yuio.parse.List(yuio.parse.Int()),
            lower_inclusive=2,
            upper_inclusive=5,
        )
        ctx = yuio.json_schema.JsonSchemaContext()
        res = parser.to_json_schema(ctx)
        schema = ctx.render(res)
        validator = jsonschema.Draft7Validator(schema)
        validator.validate([1, 2], schema)
        validator.validate([1, 2, 3, 4, 5], schema)
        with pytest.raises(jsonschema.ValidationError):
            validator.validate([1], schema)
        with pytest.raises(jsonschema.ValidationError):
            validator.validate([1, 2, 3, 4, 5, 6], schema)

    def test_len_bound_json_schema_exclusive(self):
        parser = yuio.parse.LenBound(
            yuio.parse.List(yuio.parse.Int()),
            lower=1,
            upper=5,
        )
        ctx = yuio.json_schema.JsonSchemaContext()
        res = parser.to_json_schema(ctx)
        schema = ctx.render(res)
        validator = jsonschema.Draft7Validator(schema)
        validator.validate([1, 2], schema)
        validator.validate([1, 2, 3, 4], schema)
        with pytest.raises(jsonschema.ValidationError):
            validator.validate([1], schema)
        with pytest.raises(jsonschema.ValidationError):
            validator.validate([1, 2, 3, 4, 5], schema)

    def test_len_bound_json_schema_lower_only(self):
        parser = yuio.parse.LenBound(
            yuio.parse.List(yuio.parse.Int()),
            lower_inclusive=1,
        )
        ctx = yuio.json_schema.JsonSchemaContext()
        res = parser.to_json_schema(ctx)
        schema = ctx.render(res)
        validator = jsonschema.Draft7Validator(schema)
        validator.validate([1], schema)
        validator.validate([1, 2, 3, 4, 5], schema)
        with pytest.raises(jsonschema.ValidationError):
            validator.validate([], schema)

    def test_len_bound_json_schema_upper_only(self):
        parser = yuio.parse.LenBound(
            yuio.parse.List(yuio.parse.Int()),
            upper_inclusive=3,
        )
        ctx = yuio.json_schema.JsonSchemaContext()
        res = parser.to_json_schema(ctx)
        schema = ctx.render(res)
        validator = jsonschema.Draft7Validator(schema)
        validator.validate([], schema)
        validator.validate([1, 2, 3], schema)
        with pytest.raises(jsonschema.ValidationError):
            validator.validate([1, 2, 3, 4], schema)

    def test_len_bound_json_schema_no_bounds(self):
        parser = yuio.parse.LenBound(yuio.parse.List(yuio.parse.Int()))
        ctx = yuio.json_schema.JsonSchemaContext()
        res = parser.to_json_schema(ctx)
        schema = ctx.render(res)
        validator = jsonschema.Draft7Validator(schema)
        validator.validate([], schema)
        validator.validate([1, 2, 3], schema)

    def test_len_bound_json_schema_string(self):
        parser = yuio.parse.LenBound(
            yuio.parse.Str(),
            lower_inclusive=2,
            upper_inclusive=5,
        )
        ctx = yuio.json_schema.JsonSchemaContext()
        res = parser.to_json_schema(ctx)
        schema = ctx.render(res)
        validator = jsonschema.Draft7Validator(schema)
        validator.validate("ab", schema)
        validator.validate("abcde", schema)
        with pytest.raises(jsonschema.ValidationError):
            validator.validate("a", schema)
        with pytest.raises(jsonschema.ValidationError):
            validator.validate("abcdef", schema)

    def test_len_gt_json_schema(self):
        parser = yuio.parse.LenGt(yuio.parse.List(yuio.parse.Int()), 2)
        ctx = yuio.json_schema.JsonSchemaContext()
        res = parser.to_json_schema(ctx)
        schema = ctx.render(res)
        validator = jsonschema.Draft7Validator(schema)
        validator.validate([1, 2, 3], schema)
        with pytest.raises(jsonschema.ValidationError):
            validator.validate([1, 2], schema)

    def test_len_lt_json_schema(self):
        parser = yuio.parse.LenLt(yuio.parse.List(yuio.parse.Int()), 3)
        ctx = yuio.json_schema.JsonSchemaContext()
        res = parser.to_json_schema(ctx)
        schema = ctx.render(res)
        validator = jsonschema.Draft7Validator(schema)
        validator.validate([1, 2], schema)
        with pytest.raises(jsonschema.ValidationError):
            validator.validate([1, 2, 3], schema)


class TestOneOf:
    def test_parse(self):
        parser = yuio.parse.OneOf(yuio.parse.Str(), ["qux", "duo"])
        assert parser.parse("qux") == "qux"
        assert parser.parse("duo") == "duo"
        with pytest.raises(yuio.parse.ParsingError, match=r"should be 'qux' or 'duo'"):
            parser.parse("foo")
        with pytest.raises(yuio.parse.ParsingError, match=r"should be 'qux' or 'duo'"):
            parser.parse("Qux")
        with pytest.raises(yuio.parse.ParsingError, match=r"should be 'qux' or 'duo'"):
            parser.parse("Duo")

    def test_partial(self):
        parser = yuio.parse.OneOf([])
        with pytest.raises(TypeError, match=r"OneOf requires an inner parser"):
            parser.parse("asd")  # type: ignore

    def test_one_of_combined_with_lower(self):
        parser = yuio.parse.OneOf(yuio.parse.Lower(yuio.parse.Str()), ["qux", "duo"])
        assert parser.parse("Qux") == "qux"
        assert parser.parse("Duo") == "duo"

    def test_from_type_hint_annotated(self):
        parser = yuio.parse.from_type_hint(
            _t.Annotated[str, yuio.parse.OneOf(["qux", "duo"])]
        )
        assert parser.parse("qux") == "qux"
        assert parser.parse("duo") == "duo"
        with pytest.raises(yuio.parse.ParsingError, match=r"should be 'qux' or 'duo'"):
            parser.parse("foo")
        with pytest.raises(yuio.parse.ParsingError, match=r"should be 'qux' or 'duo'"):
            parser.parse("Qux")
        with pytest.raises(yuio.parse.ParsingError, match=r"should be 'qux' or 'duo'"):
            parser.parse("Duo")

    def test_from_type_hint_annotated_combined_with_lower(self):
        parser = yuio.parse.from_type_hint(
            _t.Annotated[
                str,
                yuio.parse.Str(),
                yuio.parse.Lower(),
                yuio.parse.OneOf(["qux", "duo"]),
            ]
        )
        assert parser.parse("Qux") == "qux"
        assert parser.parse("Duo") == "duo"

    def test_from_type_hint_annotated_non_partial(self):
        with pytest.raises(
            TypeError,
            match=r"don't provide inner parser when using OneOf with type annotations",
        ):
            yuio.parse.from_type_hint(
                _t.Annotated[int, yuio.parse.OneOf(yuio.parse.Int(), [1, 2, 3])]
            )


class TestMap:
    @dataclass
    class Wrapper:
        value: _t.Any

    def test_basics(self):
        parser = yuio.parse.Map(
            yuio.parse.Int(), TestMap.Wrapper, lambda wrapped: wrapped.value
        )
        assert not parser.supports_parse_many()
        assert parser.get_nargs() == 1
        assert parser.options() is None
        assert not parser.is_secret()
        with pytest.raises(RuntimeError):
            assert parser.parse_many(["1", "2", "3"])
        assert parser.describe().is_discardable()
        assert str(parser.describe()) == "<int>"
        assert parser.describe_value(TestMap.Wrapper(10)) == "10"

    def test_secret(self):
        parser = yuio.parse.Map(yuio.parse.Secret(yuio.parse.Str()), lambda x: x)
        assert parser.is_secret()

    def test_basics_collection(self):
        parser = yuio.parse.Map(
            yuio.parse.List(yuio.parse.Int()),
            TestMap.Wrapper,
            lambda wrapped: wrapped.value,
        )
        assert parser.supports_parse_many()
        assert parser.get_nargs() == "*"
        assert parser.options() is None
        assert parser.parse_many(["1", "2", "3"]) == TestMap.Wrapper([1, 2, 3])
        assert str(parser.describe()) == "<int>[ ...]"
        assert parser.describe_value(TestMap.Wrapper([])) == ""

    def test_same_type(self):
        parser = yuio.parse.Map(yuio.parse.Int(), lambda x: x * 2)
        assert parser.describe_value(20) == "20"

        parser = yuio.parse.Map(yuio.parse.Int(), lambda x: x * 2, lambda x: x // 2)
        assert parser.describe_value(20) == "10"

    def test_json_schema(self):
        parser = yuio.parse.Map(yuio.parse.Bool(), lambda x: not x, lambda x: not x)
        assert (
            parser.to_json_schema(yuio.json_schema.JsonSchemaContext())
            == yuio.json_schema.Boolean()
        )
        assert not parser.to_json_value(True)

    def test_options(self):
        class E(enum.Enum):
            pass

        parser = yuio.parse.Map(yuio.parse.Enum(E), lambda x: x)
        assert parser.options() == []

        class E(enum.Enum):
            FOO = "foo"

        parser = yuio.parse.Map(yuio.parse.Enum(E), lambda x: x)
        assert parser.options() == [
            yuio.widget.Option(
                value=E.FOO,
                display_text="foo",
                display_text_prefix="",
                display_text_suffix="",
                comment=None,
                color_tag="none",
            ),
        ]

    def test_parse(self):
        parser = yuio.parse.Map(yuio.parse.Int(), lambda x: x * 2)
        assert parser.parse("2") == 4
        with pytest.raises(yuio.parse.ParsingError, match=r"Can't parse"):
            parser.parse("foo")

    def test_partial(self):
        parser = yuio.parse.Map(lambda x: x)
        with pytest.raises(TypeError, match=r"Map requires an inner parser"):
            parser.parse("asd")  # type: ignore

    def test_from_type_hint_annotated(self):
        parser = yuio.parse.from_type_hint(
            _t.Annotated[int, yuio.parse.Map[int, int](lambda x: x * 2)]
        )
        assert parser.parse("2") == 4
        with pytest.raises(yuio.parse.ParsingError, match=r"Can't parse"):
            parser.parse("foo")

    def test_from_type_hint_annotated_non_partial(self):
        with pytest.raises(
            TypeError,
            match=r"don't provide inner parser when using Map with type annotations",
        ):
            yuio.parse.from_type_hint(
                _t.Annotated[int, yuio.parse.Map(yuio.parse.Int(), lambda x: x)]
            )


class TestApply:
    def test_basics(self):
        parser = yuio.parse.Apply(yuio.parse.Int(), lambda x: None)
        assert not parser.supports_parse_many()
        assert parser.get_nargs() == 1
        assert not parser.is_secret()
        with pytest.raises(RuntimeError):
            assert parser.parse_many(["1", "2", "3"])
        assert parser.describe().is_discardable()
        assert str(parser.describe()) == "<int>"
        assert parser.describe_value(10) == "10"

    def test_secret(self):
        parser = yuio.parse.Apply(yuio.parse.Secret(yuio.parse.Str()), lambda x: None)
        assert parser.is_secret()

    def test_basics_collection(self):
        parser = yuio.parse.Apply(yuio.parse.List(yuio.parse.Int()), lambda x: None)
        assert parser.supports_parse_many()
        assert parser.get_nargs() == "*"
        assert parser.parse_many(["1", "2", "3"]) == [1, 2, 3]
        assert str(parser.describe()) == "<int>[ ...]"
        assert parser.describe_value([]) == ""

    def test_json_schema(self):
        parser = yuio.parse.Apply(yuio.parse.Int(), lambda x: None)
        assert (
            parser.to_json_schema(yuio.json_schema.JsonSchemaContext())
            == yuio.json_schema.Integer()
        )
        assert parser.to_json_value(10) == 10

    def test_options(self):
        class E(enum.Enum):
            pass

        parser = yuio.parse.Apply(yuio.parse.Enum(E), lambda x: None)
        assert parser.options() == []

        class E(enum.Enum):
            FOO = "foo"

        parser = yuio.parse.Apply(yuio.parse.Enum(E), lambda x: None)
        assert parser.options() == [
            yuio.widget.Option(
                value=E.FOO,
                display_text="foo",
                display_text_prefix="",
                display_text_suffix="",
                comment=None,
                color_tag="none",
            ),
        ]

    def test_parse(self):
        value = None

        def fn(x):
            nonlocal value
            value = x
            return x * 2

        parser = yuio.parse.Apply(yuio.parse.Int(), fn)
        assert parser.parse("2") == 2
        assert value == 2

        value = None

        with pytest.raises(yuio.parse.ParsingError, match=r"Can't parse"):
            parser.parse("foo")
        assert value is None

    def test_partial(self):
        parser = yuio.parse.Apply(print)
        with pytest.raises(TypeError, match=r"Apply requires an inner parser"):
            parser.parse("asd")  # type: ignore

    def test_from_type_hint_annotated(self):
        value = None

        def fn(x):
            nonlocal value
            value = x
            return x * 2

        parser = yuio.parse.from_type_hint(_t.Annotated[int, yuio.parse.Apply(fn)])
        assert parser.parse("2") == 2
        assert value == 2

    def test_from_type_hint_annotated_non_partial(self):
        with pytest.raises(
            TypeError,
            match=r"don't provide inner parser when using Apply with type annotations",
        ):
            yuio.parse.from_type_hint(
                _t.Annotated[int, yuio.parse.Apply(yuio.parse.Int(), lambda x: None)]
            )


class TestSimpleCollections:
    @pytest.fixture(
        params=[
            (yuio.parse.List, list),
            (yuio.parse.Set, set),
            (yuio.parse.FrozenSet, frozenset),
        ]
    )
    def test_params(self, request):
        return request.param

    def test_parse(self, test_params):
        parser_cls, ctor = test_params

        parser = parser_cls(yuio.parse.Int())
        assert parser.supports_parse_many()
        assert parser.get_nargs() == "*"
        assert parser.options() is None
        assert not parser.is_secret()
        assert parser.parse("1 2 3") == ctor([1, 2, 3])
        assert parser.parse_config([1, 2, 3]) == ctor([1, 2, 3])
        assert parser.parse_many(["1", "2", "3"]) == ctor([1, 2, 3])
        assert str(parser.describe()) == "<int>[ ...]"
        assert parser.describe_value(ctor([1, 2, 3])) == "1 2 3"

        with pytest.raises(yuio.parse.ParsingError, match=r"Expected .*?, got int"):
            parser.parse_config(123)

    def test_secret(self, test_params):
        parser_cls, _ = test_params

        parser = parser_cls(yuio.parse.Secret(yuio.parse.Int()))
        assert parser.is_secret()

    def test_json_schema(self, test_params):
        parser_cls, ctor = test_params
        parser = parser_cls(yuio.parse.Int())
        assert parser.to_json_schema(
            yuio.json_schema.JsonSchemaContext()
        ) == yuio.json_schema.Array(
            yuio.json_schema.Integer(), unique_items=issubclass(ctor, (set, frozenset))
        )
        assert parser.to_json_value(ctor([1, 2, 3])) == [1, 2, 3]

    def test_delim(self, test_params):
        parser_cls, ctor = test_params

        parser = parser_cls(yuio.parse.Int(), delimiter=",")
        assert parser.supports_parse_many()
        assert parser.get_nargs() == "*"
        assert parser.parse("1, 2, 3") == ctor([1, 2, 3])
        assert parser.parse_config([1, 2, 3]) == ctor([1, 2, 3])
        assert parser.parse_many(["1", "2", "3"]) == ctor([1, 2, 3])
        assert str(parser.describe()) == "<int>[,...]"
        assert parser.describe_value(ctor([1, 2, 3])) == "1,2,3"

    def test_partial(self, test_params):
        parser_cls, _ = test_params

        parser = parser_cls()
        with pytest.raises(TypeError, match=r"requires an inner parser"):
            parser.parse("asd")

    def test_from_type_hint_annotated(self, test_params):
        parser_cls, ctor = test_params
        parser = yuio.parse.from_type_hint(_t.Annotated[ctor[int], parser_cls()])
        assert parser.parse("1 2 3") == ctor([1, 2, 3])
        parser = yuio.parse.from_type_hint(
            _t.Annotated[ctor[int], parser_cls(delimiter=",")]
        )
        assert parser.parse("1, 2, 3") == ctor([1, 2, 3])

    def test_from_type_hint_annotated_shadows(self, test_params):
        parser_cls, ctor = test_params
        with pytest.raises(
            TypeError,
            match=r"annotating a type with .*? will override all previous annotations",
        ):
            yuio.parse.from_type_hint(
                _t.Annotated[ctor[int], parser_cls(), parser_cls()]
            )

    def test_from_type_hint_annotated_wrong_type(self, test_params):
        parser_cls, _ = test_params
        with pytest.raises(
            TypeError,
            match=(
                "annotating int with .*? conflicts with "
                "default parser for this type, which is Int."
            ),
        ):
            yuio.parse.from_type_hint(_t.Annotated[int, parser_cls()])

    def test_from_type_hint_annotated_non_partial(self, test_params):
        parser_cls, ctor = test_params
        with pytest.raises(
            TypeError,
            match=r"don't provide inner parser when using .*? with type annotations",
        ):
            yuio.parse.from_type_hint(
                _t.Annotated[ctor[int], parser_cls(yuio.parse.Int())]
            )


class TestDict:
    def test_json_schema(self):
        parser = yuio.parse.Dict(yuio.parse.Str(), yuio.parse.Int())
        assert parser.to_json_schema(
            yuio.json_schema.JsonSchemaContext()
        ) == yuio.json_schema.Dict(
            yuio.json_schema.String(), yuio.json_schema.Integer()
        )
        assert parser.to_json_value({"x": 1}) == {"x": 1}

        parser = yuio.parse.Dict(yuio.parse.Int(), yuio.parse.Str())
        assert parser.to_json_schema(
            yuio.json_schema.JsonSchemaContext()
        ) == yuio.json_schema.Dict(
            yuio.json_schema.Integer(), yuio.json_schema.String()
        )
        assert parser.to_json_value({1: "x"}) == [[1, "x"]]

    def test_json_schema_len_bound_str_key(self):
        parser = yuio.parse.Dict(
            yuio.parse.LenBound(yuio.parse.Str(), lower=0),
            yuio.parse.Int(),
        )
        ctx = yuio.json_schema.JsonSchemaContext()
        res = parser.to_json_schema(ctx)
        schema = ctx.render(res)
        validator = jsonschema.Draft7Validator(schema)
        validator.validate({"a": 1, "b": 2}, schema)
        with pytest.raises(jsonschema.ValidationError):
            validator.validate({"": 1}, schema)
        with pytest.raises(jsonschema.ValidationError):
            validator.validate("not a dict", schema)

    def test_secret(self):
        parser = yuio.parse.Dict(
            yuio.parse.Secret(yuio.parse.Str()),
            yuio.parse.Str(),
        )
        assert parser.is_secret()

        parser = yuio.parse.Dict(
            yuio.parse.Str(),
            yuio.parse.Secret(yuio.parse.Str()),
        )
        assert parser.is_secret()

    def test_parse(self):
        parser = yuio.parse.Dict(yuio.parse.Int(), yuio.parse.Str())
        assert parser.supports_parse_many()
        assert parser.get_nargs() == "*"
        assert parser.options() is None
        assert not parser.is_secret()
        assert parser.parse("1:a 2:b") == {1: "a", 2: "b"}
        assert parser.parse_config({1: "a", 2: "b"}) == {1: "a", 2: "b"}
        assert parser.parse_config([(1, "a"), (2, "b")]) == {1: "a", 2: "b"}
        assert parser.parse_many(["1:a", "2:b"]) == {1: "a", 2: "b"}
        assert str(parser.describe()) == "<int>:<str>[ ...]"
        assert parser.describe_value({1: "a", 2: "b"}) == "1:a 2:b"

        with pytest.raises(
            yuio.parse.ParsingError, match=r"Expected dict or list, got int"
        ):
            parser.parse_config(123)
        with pytest.raises(yuio.parse.ParsingError, match=r"Expected int, got str"):
            parser.parse_config({"x": "y"})

    def test_delim(self):
        parser = yuio.parse.Dict(
            yuio.parse.Int(), yuio.parse.Str(), delimiter=",", pair_delimiter="-"
        )
        assert parser.supports_parse_many()
        assert parser.get_nargs() == "*"
        assert parser.parse("1-a, 2-b") == {1: "a", 2: "b"}
        assert parser.parse_many(["1-a", "2-b"]) == {1: "a", 2: "b"}
        assert str(parser.describe()) == "<int>-<str>[,...]"
        assert parser.describe_value({1: "a", 2: "b"}) == "1-a,2-b"

    def test_partial(self):
        parser = yuio.parse.Dict()
        with pytest.raises(TypeError, match=r"requires an inner parser"):
            parser.parse("asd")  # type: ignore
        parser = yuio.parse.Dict(yuio.parse.Int())  # type: ignore
        with pytest.raises(TypeError, match=r"requires an inner parser"):
            parser.parse("asd")

    def test_from_type_hint_annotated(self):
        parser = yuio.parse.from_type_hint(
            _t.Annotated[dict[int, str], yuio.parse.Dict()]
        )
        assert parser.parse("1:a 2:b") == {1: "a", 2: "b"}
        parser = yuio.parse.from_type_hint(
            _t.Annotated[
                dict[int, str], yuio.parse.Dict(delimiter=",", pair_delimiter="-")
            ]
        )
        assert parser.parse("1-a,2-b") == {1: "a", 2: "b"}

    def test_from_type_hint_annotated_shadows(self):
        with pytest.raises(
            TypeError,
            match=r"annotating a type with Dict will override all previous annotations",
        ):
            yuio.parse.from_type_hint(
                _t.Annotated[dict[int, str], yuio.parse.Dict(), yuio.parse.Dict()]
            )

    def test_from_type_hint_annotated_wrong_type(self):
        with pytest.raises(
            TypeError,
            match=(
                "annotating int with Dict conflicts with "
                "default parser for this type, which is Int."
            ),
        ):
            yuio.parse.from_type_hint(_t.Annotated[int, yuio.parse.Dict()])

    def test_from_type_hint_annotated_non_partial(self):
        with pytest.raises(
            TypeError,
            match=r"don't provide inner parser when using Dict with type annotations",
        ):
            yuio.parse.from_type_hint(
                _t.Annotated[
                    dict[str, int],
                    yuio.parse.Dict(yuio.parse.Str(), yuio.parse.Int()),
                ]
            )


class TestTuple:
    def test_json_schema(self):
        parser = yuio.parse.Tuple(yuio.parse.Str(), yuio.parse.Int(), yuio.parse.Bool())
        assert parser.to_json_schema(
            yuio.json_schema.JsonSchemaContext()
        ) == yuio.json_schema.Tuple(
            [
                yuio.json_schema.String(),
                yuio.json_schema.Integer(),
                yuio.json_schema.Boolean(),
            ]
        )
        assert parser.to_json_value(("x", -5, True)) == ["x", -5, True]

    def test_basics(self):
        parser = yuio.parse.Tuple(yuio.parse.Int())
        assert parser.supports_parse_many()
        assert parser.get_nargs() == 1
        assert parser.options() is None
        assert not parser.is_secret()
        assert parser.parse_many(["1"]) == (1,)
        assert str(parser.describe()) == "<int>"
        assert parser.describe_value((10,)) == "10"

        parser = yuio.parse.Tuple(yuio.parse.Int(), yuio.parse.Str())
        assert parser.supports_parse_many()
        assert parser.get_nargs() == 2
        assert parser.options() is None
        assert parser.parse_many(["1", "x"]) == (1, "x")
        assert str(parser.describe()) == "<int> <str>"
        assert parser.describe_value((10, "x")) == "10 x"

        parser = yuio.parse.Tuple(yuio.parse.Int(), yuio.parse.Str(), yuio.parse.Bool())
        assert parser.supports_parse_many()
        assert parser.get_nargs() == 3
        assert parser.options() is None
        assert parser.parse_many(["1", "x", "no"]) == (1, "x", False)
        assert str(parser.describe()) == "<int> <str> {yes|no}"
        assert parser.describe_value((10, "x", False)) == "10 x no"

    def test_secret(self):
        parser = yuio.parse.Tuple(yuio.parse.Secret(yuio.parse.Str()))
        assert parser.is_secret()
        parser = yuio.parse.Tuple(
            yuio.parse.Int(), yuio.parse.Str(), yuio.parse.Secret(yuio.parse.Str())
        )
        assert parser.is_secret()

    def test_parse(self):
        parser = yuio.parse.Tuple(yuio.parse.Int())
        assert parser.parse("1") == (1,)
        assert parser.parse_config([1]) == (1,)
        assert parser.parse_config([1.0]) == (1,)
        assert parser.parse_many(["1"]) == (1,)
        with pytest.raises(yuio.parse.ParsingError, match=r"Can't parse"):
            parser.parse("1 2 3")
        with pytest.raises(yuio.parse.ParsingError, match=r"Can't parse"):
            parser.parse("foo")
        with pytest.raises(
            yuio.parse.ParsingError, match=r"Expected list or tuple, got int"
        ):
            parser.parse_config(5)
        with pytest.raises(yuio.parse.ParsingError, match=r"Expected int, got str"):
            parser.parse_config(["5"])
        with pytest.raises(yuio.parse.ParsingError, match=r"Expected 1 element, got 0"):
            parser.parse("")
        with pytest.raises(yuio.parse.ParsingError, match=r"Expected 1 element, got 2"):
            parser.parse_config([1, 2])
        with pytest.raises(yuio.parse.ParsingError, match=r"Expected 1 element, got 2"):
            parser.parse_many(["1", "2"])

        parser = yuio.parse.Tuple(yuio.parse.Str(), yuio.parse.Str())
        assert parser.parse("1 2") == ("1", "2")
        assert parser.parse("x y z") == ("x", "y z")
        assert parser.parse_config(["x", "y"]) == ("x", "y")
        assert parser.parse_many(["x", "y"]) == ("x", "y")
        with pytest.raises(
            yuio.parse.ParsingError, match=r"Expected 2 elements, got 1"
        ):
            parser.parse("x")

    def test_delim(self):
        parser = yuio.parse.Tuple(yuio.parse.Str(), yuio.parse.Str(), delimiter=",")
        assert parser.parse("1, 2") == ("1", " 2")
        assert parser.parse("x, y, z") == ("x", " y, z")
        assert parser.parse_config(["x", "y"]) == ("x", "y")
        assert parser.parse_many(["x", "y"]) == ("x", "y")

    def test_partial(self):
        parser = yuio.parse.Tuple()
        with pytest.raises(TypeError, match=r"requires an inner parser"):
            parser.parse("asd")  # type: ignore

    def test_from_type_hint_annotated(self):
        parser = yuio.parse.from_type_hint(
            _t.Annotated[tuple[int, str], yuio.parse.Tuple()]
        )
        assert parser.parse("1 a") == (1, "a")
        parser = yuio.parse.from_type_hint(
            _t.Annotated[tuple[int, str], yuio.parse.Tuple(delimiter=",")]
        )
        assert parser.parse("1,a") == (1, "a")

    def test_from_type_hint_annotated_shadows(self):
        with pytest.raises(
            TypeError,
            match=r"annotating a type with Tuple will override all previous annotations",
        ):
            yuio.parse.from_type_hint(
                _t.Annotated[tuple[int, str], yuio.parse.Tuple(), yuio.parse.Tuple()]
            )

    def test_from_type_hint_annotated_wrong_type(self):
        with pytest.raises(
            TypeError,
            match=(
                r"annotating list(\[int\])? with Tuple conflicts with "
                r"default parser for this type, which is List\."
            ),
        ):
            yuio.parse.from_type_hint(_t.Annotated[list[int], yuio.parse.Tuple()])

    def test_from_type_hint_annotated_non_partial(self):
        with pytest.raises(
            TypeError,
            match=r"don't provide inner parser when using Tuple with type annotations",
        ):
            yuio.parse.from_type_hint(
                _t.Annotated[
                    tuple[str, int],
                    yuio.parse.Tuple(yuio.parse.Str(), yuio.parse.Int()),
                ]
            )


class TestOptional:
    def test_basics(self):
        parser = yuio.parse.Optional(yuio.parse.Int())
        assert not parser.supports_parse_many()
        assert parser.get_nargs() == 1
        assert parser.options() is None
        assert not parser.is_secret()
        with pytest.raises(RuntimeError):
            assert parser.parse_many(["1", "2", "3"])
        assert parser.describe().is_discardable()
        assert str(parser.describe()) == "<int>"
        assert parser.describe_value(10) == "10"
        assert parser.describe_value(None) == "<none>"

    def test_secret(self):
        parser = yuio.parse.Optional(yuio.parse.Secret(yuio.parse.Str()))
        assert parser.is_secret()

    def test_json_schema(self):
        parser = yuio.parse.Optional(yuio.parse.Int())
        assert parser.to_json_schema(
            yuio.json_schema.JsonSchemaContext()
        ) == yuio.json_schema.AnyOf(
            [yuio.json_schema.Integer(), yuio.json_schema.Null()]
        )
        assert parser.to_json_value(None) is None
        assert parser.to_json_value(10) == 10

    def test_json_schema_inner_accepts_null(self):
        parser = yuio.parse.Optional(yuio.parse.Json())
        ctx = yuio.json_schema.JsonSchemaContext()
        schema: _t.Any = ctx.render(parser.to_json_schema(ctx))
        validator = jsonschema.Draft7Validator(schema)
        validator.validate(None)
        validator.validate({"a": 1})

    def test_basics_collection(self):
        parser = yuio.parse.Optional(yuio.parse.List(yuio.parse.Int()))
        assert parser.supports_parse_many()
        assert parser.get_nargs() == "*"
        assert parser.parse_many(["1", "2", "3"]) == [1, 2, 3]
        assert str(parser.describe()) == "<int>[ ...]"
        assert parser.describe_value([]) == ""
        assert parser.describe_value(None) == "<none>"

    def test_options(self):
        class E(enum.Enum):
            pass

        parser = yuio.parse.Optional(yuio.parse.Enum(E))
        assert parser.options() == []

        class E(enum.Enum):
            FOO = "foo"

        parser = yuio.parse.Optional(yuio.parse.Enum(E))
        assert parser.options() == [
            yuio.widget.Option(
                value=E.FOO,
                display_text="foo",
                display_text_prefix="",
                display_text_suffix="",
                comment=None,
                color_tag="none",
            ),
        ]

    def test_parse(self):
        parser = yuio.parse.Optional(yuio.parse.Int())
        assert parser.parse("1") == 1
        assert parser.parse_config(1) == 1
        assert parser.parse_config(None) is None
        assert parser.supports_parse_many() is False

    def test_partial(self):
        parser = yuio.parse.Optional()
        with pytest.raises(TypeError, match=r"requires an inner parser"):
            parser.parse("asd")  # type: ignore

    def test_from_type_hint_annotated(self):
        parser = yuio.parse.from_type_hint(
            _t.Annotated[list[int], yuio.parse.Optional()]
        )
        assert parser.parse_config(None) is None
        assert parser.parse_config([1, 2, 3]) == [1, 2, 3]

    def test_from_type_hint_annotated_non_partial(self):
        with pytest.raises(
            TypeError,
            match=r"don't provide inner parser when using .*? with type annotations",
        ):
            yuio.parse.from_type_hint(
                _t.Annotated[int, yuio.parse.Optional(yuio.parse.Int())]
            )


class TestUnion:
    def test_basics(self):
        parser = yuio.parse.Union(yuio.parse.Int(), yuio.parse.Str())
        assert not parser.supports_parse_many()
        assert parser.get_nargs() == 1
        with pytest.raises(RuntimeError):
            assert parser.parse_many(["1", "2", "3"])
        assert str(parser.describe()) == "{<int>|<str>}"
        assert parser.describe_value(10) == "10"

    def test_secret(self):
        parser = yuio.parse.Union(
            yuio.parse.Secret(yuio.parse.Str()),
        )
        assert parser.is_secret()
        parser = yuio.parse.Union(
            yuio.parse.Secret(yuio.parse.Str()),
            yuio.parse.Int(),
        )
        assert parser.is_secret()
        parser = yuio.parse.Union(
            yuio.parse.Int(),
            yuio.parse.Secret(yuio.parse.Str()),
        )
        assert parser.is_secret()

    def test_json_schema(self):
        parser = yuio.parse.Union(
            yuio.parse.Map(yuio.parse.Int(), lambda x: x * 2, lambda x: x // 2),
            yuio.parse.Date(),
            yuio.parse.Str(),
        )
        res = parser.to_json_schema(yuio.json_schema.JsonSchemaContext())
        assert isinstance(res, yuio.json_schema.AnyOf)
        assert len(res.items) == 3
        assert isinstance(res.items[0], yuio.json_schema.Integer)
        assert isinstance(res.items[1], yuio.json_schema.Ref)
        assert isinstance(res.items[2], yuio.json_schema.String)
        assert parser.to_json_value("10") == "10"
        assert parser.to_json_value(datetime.date(2024, 1, 1)) == "2024-01-01"
        assert parser.to_json_value(10) == 5

    def test_json_schema_overlapping_items(self):
        parser = yuio.parse.Union(yuio.parse.Int(), yuio.parse.Float())
        ctx = yuio.json_schema.JsonSchemaContext()
        schema: _t.Any = ctx.render(parser.to_json_schema(ctx))
        validator = jsonschema.Draft7Validator(schema)
        validator.validate(10)
        validator.validate(10.5)
        with pytest.raises(jsonschema.ValidationError):
            validator.validate("10")

    def test_options(self):
        class E(enum.Enum):
            pass

        parser = yuio.parse.Union(yuio.parse.Enum(E))
        assert parser.options() is None

        class E(enum.Enum):
            FOO = "foo"

        parser = yuio.parse.Union(yuio.parse.Enum(E))
        assert parser.options() == [
            yuio.widget.Option(
                value=E.FOO,
                display_text="foo",
                display_text_prefix="",
                display_text_suffix="",
                comment=None,
                color_tag="none",
            ),
        ]

        class E2(enum.Enum):
            BAR = "bar"

        parser = yuio.parse.Union(yuio.parse.Enum(E), yuio.parse.Enum(E2))
        assert parser.options() == [
            yuio.widget.Option(
                value=E.FOO,
                display_text="foo",
                display_text_prefix="",
                display_text_suffix="",
                comment=None,
                color_tag="none",
            ),
            yuio.widget.Option(
                value=E2.BAR,
                display_text="bar",
                display_text_prefix="",
                display_text_suffix="",
                comment=None,
                color_tag="none",
            ),
        ]

        # `Str` has no closed set of options, so neither does the union.
        parser = yuio.parse.Union(yuio.parse.Enum(E), yuio.parse.Str())
        assert parser.options() is None

    def test_parse(self):
        parser = yuio.parse.Union(
            yuio.parse.Int(), yuio.parse.OneOf(yuio.parse.Str(), ["foo", "bar"])
        )

        assert parser.parse("10") == 10
        assert parser.parse("foo") == "foo"
        with pytest.raises(yuio.parse.ParsingError, match=r"Can't parse 'baz'"):
            parser.parse("baz")

        assert parser.parse_config(10) == 10
        assert parser.parse_config("foo") == "foo"
        with pytest.raises(yuio.parse.ParsingError, match=r"Can't parse 'baz'"):
            parser.parse_config("baz")

    def test_partial(self):
        parser = yuio.parse.Union()
        with pytest.raises(TypeError, match=r"requires an inner parser"):
            parser.parse("asd")  # type: ignore

    def test_from_type_hint_annotated(self):
        parser = yuio.parse.from_type_hint(_t.Annotated[int | str, yuio.parse.Union()])
        assert parser.parse("10") == 10
        assert parser.parse("foo") == "foo"

    def test_from_type_hint_annotated_wrong_type(self):
        with pytest.raises(
            TypeError,
            match=(
                "annotating int with Union conflicts with default "
                "parser for this type, which is Int."
            ),
        ):
            yuio.parse.from_type_hint(_t.Annotated[int, yuio.parse.Union()])

    def test_from_type_hint_annotated_non_partial(self):
        with pytest.raises(
            TypeError,
            match=r"don't provide inner parser when using .*? with type annotations",
        ):
            yuio.parse.from_type_hint(
                _t.Annotated[
                    int | str,
                    yuio.parse.Union(yuio.parse.Int(), yuio.parse.Str()),
                ]
            )


class TestWithMeta:
    def test_basics(self):
        parser = yuio.parse.WithMeta(yuio.parse.Int(), desc="desc")
        assert not parser.supports_parse_many()
        assert parser.get_nargs() == 1
        assert parser.options() is None
        assert not parser.is_secret()
        with pytest.raises(RuntimeError):
            assert parser.parse_many(["1", "2", "3"])
        assert str(parser.describe()) == "desc"
        assert parser.describe_value(10) == "10"

    def test_secret(self):
        parser = yuio.parse.WithMeta(yuio.parse.Secret(yuio.parse.Str()), desc="...")
        assert parser.is_secret()

    def test_json_schema(self):
        parser = yuio.parse.WithMeta(yuio.parse.Int(), desc="desc")
        assert (
            parser.to_json_schema(yuio.json_schema.JsonSchemaContext())
            == yuio.json_schema.Integer()
        )
        assert parser.to_json_value(10) == 10

    def test_options(self):
        class E(enum.Enum):
            pass

        parser = yuio.parse.WithMeta(yuio.parse.Enum(E))
        assert parser.options() == []

        class E(enum.Enum):
            FOO = "foo"

        parser = yuio.parse.WithMeta(yuio.parse.Enum(E))
        assert parser.options() == [
            yuio.widget.Option(
                value=E.FOO,
                display_text="foo",
                display_text_prefix="",
                display_text_suffix="",
                comment=None,
                color_tag="none",
            ),
        ]

    def test_parse(self):
        parser = yuio.parse.WithMeta(yuio.parse.Int(), desc="desc")
        assert parser.parse("1") == 1
        assert parser.parse_config(1) == 1

    def test_from_type_hint_annotated(self):
        parser = yuio.parse.from_type_hint(
            _t.Annotated[int, yuio.parse.WithMeta(desc="desc")]
        )
        assert str(parser.describe()) == "desc"

    def test_from_type_hint_annotated_not_partial(self):
        with pytest.raises(
            TypeError,
            match=(
                "don't provide inner parser when using WithMeta with type annotations"
            ),
        ):
            yuio.parse.from_type_hint(
                _t.Annotated[str, yuio.parse.WithMeta(yuio.parse.Int(), desc="desc")]
            )


class TestSecret:
    def test_basics(self):
        parser = yuio.parse.Secret(yuio.parse.Str())
        assert not parser.supports_parse_many()
        assert parser.get_nargs() == 1
        assert parser.options() is None
        assert parser.is_secret()
        with pytest.raises(RuntimeError):
            assert parser.parse_many(["1", "2", "3"])
        assert parser.describe().is_discardable()
        assert str(parser.describe()) == "<secret>"
        assert parser.describe_value(10) == "***"

    def test_describe_hides_the_inner_parser(self):
        assert yuio.parse.Secret(
            yuio.parse.OneOf(yuio.parse.Str(), ["a", "b"])
        ).describe() == yuio.desc.Metavar("<secret>", discardable=True)
        assert (
            str(yuio.parse.List(yuio.parse.Secret(yuio.parse.Str())).describe())
            == "<secret>[ ...]"
        )

    def test_from_type_hint(self):
        parser = yuio.parse.from_type_hint(yuio.parse.SecretString)
        assert isinstance(parser, yuio.parse.Secret)
        assert isinstance(parser._inner_raw, yuio.parse.Str)
        with pytest.raises(TypeError, match=r"SecretValue requires type arguments"):
            yuio.parse.from_type_hint(yuio.parse.SecretValue)

    def test_options(self):
        class E(enum.Enum):
            pass

        parser = yuio.parse.Secret(yuio.parse.Enum(E))
        assert parser.options() is None

        class E(enum.Enum):
            FOO = "foo"

        parser = yuio.parse.Secret(yuio.parse.Enum(E))
        assert parser.options() is None

    def test_parse(self):
        parser = yuio.parse.Secret(yuio.parse.Int())

        assert parser.parse("10") == yuio.secret.SecretValue(10)
        with pytest.raises(
            yuio.parse.ParsingError,
            check=lambda e: "xxx" not in str(e) and e.raw is None,
        ):
            parser.parse("xxx")

    def test_parse_config(self):
        parser = yuio.parse.Secret(yuio.parse.Int())

        assert parser.parse_config(10) == yuio.secret.SecretValue(10)
        with pytest.raises(
            yuio.parse.ParsingError,
            check=lambda e: "xxx" not in str(e) and e.raw is None,
            match=r"^Expected int, got str$",
        ):
            parser.parse_config("xxx")

    def test_parse_many(self):
        parser = yuio.parse.Secret(yuio.parse.List(yuio.parse.Int()))

        assert parser.parse("10 11 12") == yuio.secret.SecretValue([10, 11, 12])
        with pytest.raises(
            yuio.parse.ParsingError,
            check=lambda e: "xxx" not in str(e) and e.raw is None,
            match=r"^Can't parse value as int$",
        ):
            parser.parse("xxx")

        assert parser.parse_many(["10", "11", "12"]) == yuio.secret.SecretValue(
            [10, 11, 12]
        )
        with pytest.raises(
            yuio.parse.ParsingError,
            check=lambda e: "xxx" not in str(e) and e.raw is None,
            match=r"^Can't parse value as int$",
        ):
            parser.parse_many(["10", "xxx", "12"])

    def test_list_of_secrets(self):
        parser = yuio.parse.List(yuio.parse.Secret(yuio.parse.Int()))
        assert parser.is_secret()
        assert parser.parse("10 11 12") == [
            yuio.secret.SecretValue(10),
            yuio.secret.SecretValue(11),
            yuio.secret.SecretValue(12),
        ]

        with pytest.raises(
            yuio.parse.ParsingError,
            check=lambda e: "xxx" not in str(e) and e.raw is None,
            match=r"^Can't parse value as int$",
        ):
            parser.parse("xxx")

        with pytest.raises(
            yuio.parse.ParsingError,
            check=lambda e: "xxx" not in str(e) and e.raw is None,
            match=r"^Can't parse value as int$",
        ):
            parser.parse_many(["10", "xxx", "12"])

        with pytest.raises(
            yuio.parse.ParsingError,
            check=lambda e: "xxx" not in str(e) and e.raw is None,
            match=r"^In \$\[1\]:\n  Expected int, got str$",
        ):
            parser.parse_config([10, "xxx", 12])


def test_value_parser_default_is_a_discardable_metavar():
    assert yuio.parse.Str().describe() == yuio.desc.Metavar("<str>", discardable=True)
    assert yuio.parse.Int().describe().is_discardable()


def test_custom_metavars_are_not_discardable():
    assert yuio.parse.Seconds().describe() == yuio.desc.Metavar("<seconds>")
    assert yuio.parse.WithMeta(
        yuio.parse.Str(), desc="<commit>"
    ).describe() == yuio.desc.Metavar("<commit>")
    assert yuio.parse.WithMeta(
        yuio.parse.Str(), desc="HH:MM:SS"
    ).describe() == yuio.desc.Text("HH:MM:SS")


def test_with_meta_accepts_a_node():
    node = yuio.desc.Choice(("a", "b"))
    assert yuio.parse.WithMeta(yuio.parse.Str(), desc=node).describe() is node


def test_unsigned_time_deltas_describe_as_a_time_of_day():
    import yuio.ty

    for hint in (yuio.ty.PosTimeDelta, yuio.ty.NonNegTimeDelta):
        desc = yuio.parse.from_type_hint(hint).describe()
        assert desc == yuio.parse.Time().describe()
        assert str(desc) == "HH:MM:SS"


@pytest.mark.parametrize(
    "parser",
    [
        yuio.parse.Date(),
        yuio.parse.Time(),
        yuio.parse.DateTime(),
        yuio.parse.TimeDelta(),
    ],
)
def test_date_patterns_are_kept_whole_or_dropped(parser: yuio.parse.Parser[object]):
    ctx = yuio.string.ReprContext.make_dummy()
    desc = parser.describe()
    assert desc.truncate(ctx, len(str(desc))) is desc
    assert desc.truncate(ctx, len(str(desc)) - 1) == yuio.desc.Ellipsis()


def test_an_empty_label_forwards_to_the_inner_parser():
    assert yuio.parse.WithMeta(
        yuio.parse.Int(), desc=""
    ).describe() == yuio.desc.Metavar("<int>", discardable=True)


def test_union_completer_labels_groups_with_descriptions():
    completer = yuio.parse.Union(
        yuio.parse.Path(), yuio.parse.Literal("a", "b")
    ).completer()
    assert isinstance(completer, yuio.complete.Alternative)
    assert [label for label, _ in completer._completers] == ["<path>", "{a|b}"]


def test_long_value_lists_in_errors_are_capped():
    one_of = yuio.parse.OneOf(yuio.parse.Str(), [f"v{i:02}" for i in range(20)])
    with pytest.raises(yuio.parse.ParsingError) as excinfo:
        one_of.parse("x")
    msg = str(excinfo.value)
    assert "'v09'" in msg
    assert "'v10'" not in msg
    assert "or 10 more" in msg

    console = enum.Enum("Console", [f"C{i:02}" for i in range(15)])
    with pytest.raises(yuio.parse.ParsingError) as excinfo:
        yuio.parse.Enum(console).parse("x")
    msg = str(excinfo.value)
    assert "10" in msg
    assert "11" not in msg
    assert "or 5 more" in msg


def test_short_one_of_is_a_choice():
    assert yuio.parse.OneOf(
        yuio.parse.Str(), ["a", "b"]
    ).describe() == yuio.desc.Choice(("a", "b"))
    assert (
        str(
            yuio.parse.Union(
                yuio.parse.OneOf(yuio.parse.Str(), ["a", "b"]), yuio.parse.Int()
            ).describe()
        )
        == "{a|b|<int>}"
    )


def test_one_of_lists_every_value():
    regions = [f"region-{i:02}" for i in range(10)]
    assert (
        str(yuio.parse.OneOf(yuio.parse.Str(), regions).describe())
        == "{" + "|".join(regions) + "}"
    )
    assert yuio.parse.OneOf(
        yuio.parse.Literal("a", "b"), []
    ).describe() == yuio.desc.Choice(())
    assert (
        str(
            yuio.parse.Union(
                yuio.parse.OneOf(yuio.parse.Literal("a", "b"), []), yuio.parse.Str()
            ).describe()
        )
        == "<str>"
    )


def test_single_member_union_forwards_to_its_member():
    assert yuio.parse.Union(yuio.parse.Str()).describe().is_discardable()
    assert str(yuio.parse.Union(yuio.parse.Str()).describe()) == "<str>"


class _DescribeColor(enum.Enum):
    RED = "red"
    GREEN = "green"


class _DescribeEmpty(enum.Enum):
    pass


@pytest.mark.parametrize(
    "parser",
    [
        yuio.parse.Str(),
        yuio.parse.Lower(yuio.parse.Str()),
        yuio.parse.Upper(yuio.parse.Str()),
        yuio.parse.CaseFold(yuio.parse.Str()),
        yuio.parse.Strip(yuio.parse.Str()),
        yuio.parse.Regex(yuio.parse.Str(), r"^a|b$"),
        yuio.parse.Int(),
        yuio.parse.Float(),
        yuio.parse.Bool(),
        yuio.parse.Enum(_DescribeColor),
        yuio.parse.Enum(_DescribeEmpty),
        yuio.parse.Literal("a", "b"),
        yuio.parse.Literal(),
        yuio.parse.Decimal(),
        yuio.parse.Fraction(),
        yuio.parse.Json(),
        yuio.parse.DateTime(),
        yuio.parse.Date(),
        yuio.parse.Time(),
        yuio.parse.TimeDelta(),
        yuio.parse.Seconds(),
        yuio.parse.Path(),
        yuio.parse.Path(extensions=[".toml"]),
        yuio.parse.Path(extensions=[]),
        yuio.parse.ExistingPath(),
        yuio.parse.NonExistentPath(),
        yuio.parse.File(),
        yuio.parse.Dir(),
        yuio.parse.GitRepo(),
        yuio.parse.Gt(yuio.parse.Int(), 0),
        yuio.parse.LenBound(yuio.parse.Str(), lower_inclusive=1),
        yuio.parse.OneOf(yuio.parse.Str(), ["a", "b"]),
        yuio.parse.OneOf(yuio.parse.Str(), []),
        yuio.parse.Map(yuio.parse.Int(), lambda x: x),
        yuio.parse.Apply(yuio.parse.Int(), lambda x: None),
        yuio.parse.List(yuio.parse.Int()),
        yuio.parse.Set(yuio.parse.Int()),
        yuio.parse.FrozenSet(yuio.parse.Int()),
        yuio.parse.Dict(yuio.parse.Int(), yuio.parse.Str()),
        yuio.parse.Tuple(yuio.parse.Int(), yuio.parse.Str()),
        yuio.parse.Optional(yuio.parse.Int()),
        yuio.parse.Union(yuio.parse.Int(), yuio.parse.Str()),
        yuio.parse.WithMeta(yuio.parse.Int(), desc="desc"),
        yuio.parse.WithMeta(yuio.parse.Int(), desc=""),
        yuio.parse.Secret(yuio.parse.Str()),
    ],
)
def test_describe_is_never_empty(parser):
    assert str(parser.describe())


class TestPostValidateNoStrandedAbstracts:
    def test_no_parser_subclass_is_abstract_for_post_validate(self):
        import inspect

        import yuio.config
        import yuio.git
        import yuio.parse

        stranded = []
        for mod in (yuio.parse, yuio.config, yuio.git):
            for _name, obj in inspect.getmembers(mod, inspect.isclass):
                if not issubclass(obj, yuio.parse.Parser):
                    continue
                abstracts = getattr(obj, "__abstractmethods__", ())
                # Skip abstract bases (still abstract on the structural
                # parse_config_with_ctx); we only care about concrete leaves
                # that should be instantiable but are stranded on
                # post_validate_with_ctx alone.
                if "parse_config_with_ctx" in abstracts:
                    continue
                if "post_validate_with_ctx" in abstracts:
                    stranded.append(f"{obj.__module__}.{obj.__qualname__}")
        assert stranded == [], f"abstract leaves: {stranded}"


class TestMapPostValidate:
    def test_uses_rev_to_invert(self):
        # Map's _rev is called and the inner sees the un-mapped value.
        seen: list[object] = []

        class Capture(yuio.parse.ValueParser[int]):
            def __init__(self):
                super().__init__(int)

            def parse_with_ctx(self, ctx, /) -> int:
                return int(ctx.value)

            def parse_config_with_ctx(self, ctx, /) -> int:
                return int(ctx.value)  # type: ignore[arg-type]

            def to_json_schema(self, ctx, /):
                return yuio.json_schema.Integer()

            def to_json_value(self, value, /):
                return value  # type: ignore[return-value]

            def post_validate_with_ctx(self, ctx, value, /):
                seen.append(value)

        # Map: parsed value = inner_value * 2; rev = value // 2
        parser = yuio.parse.Map(Capture(), lambda x: x * 2, lambda x: x // 2)
        parser.post_validate(20)
        # Map.post_validate_with_ctx invokes _rev(20) = 10, passes 10 to inner.
        assert seen == [10]

    def test_rev_none_passes_value_through(self):
        # Map without rev: value passed to inner as-is.
        seen: list[object] = []

        class Capture(yuio.parse.ValueParser[int]):
            def __init__(self):
                super().__init__(int)

            def parse_with_ctx(self, ctx, /) -> int:
                return int(ctx.value)

            def parse_config_with_ctx(self, ctx, /) -> int:
                return int(ctx.value)  # type: ignore[arg-type]

            def to_json_schema(self, ctx, /):
                return yuio.json_schema.Integer()

            def to_json_value(self, value, /):
                return value  # type: ignore[return-value]

            def post_validate_with_ctx(self, ctx, value, /):
                seen.append(value)

        parser = yuio.parse.Map(Capture(), lambda x: x * 2)
        parser.post_validate(20)
        # Map has no rev -> passes the outer value (20) directly to inner's
        # post_validate.
        assert seen == [20]


class _IntLeaf(yuio.parse.ValueParser[int]):
    """Test-only Int leaf with a no-op post_validate_with_ctx override.

    Used by Phase 2 tests where the real Int still lacks the ValueParser default
    (added in Phase 3). After Phase 3 lands the ValueParser default we can keep
    using this helper or migrate tests to plain Int.
    """

    def __init__(self):
        super().__init__(int)

    def parse_with_ctx(self, ctx, /) -> int:
        return int(ctx.value)

    def parse_config_with_ctx(self, ctx, /) -> int:
        if not isinstance(ctx.value, int) or isinstance(ctx.value, bool):
            raise yuio.parse.ParsingError.type_mismatch(ctx.value, int, ctx=ctx)
        return ctx.value

    def to_json_schema(self, ctx, /):
        return yuio.json_schema.Integer()

    def to_json_value(self, value, /):
        return value  # type: ignore[return-value]

    def post_validate_with_ctx(self, ctx, value, /):
        if not self.check_type(value):
            raise self._type_error(value)


class _StrLeaf(yuio.parse.ValueParser[str]):
    """Test-only Str leaf with a no-op post_validate_with_ctx override."""

    def __init__(self):
        super().__init__(str)

    def parse_with_ctx(self, ctx, /) -> str:
        return ctx.value

    def parse_config_with_ctx(self, ctx, /) -> str:
        if not isinstance(ctx.value, str):
            raise yuio.parse.ParsingError.type_mismatch(ctx.value, str, ctx=ctx)
        return ctx.value

    def to_json_schema(self, ctx, /):
        return yuio.json_schema.String()

    def to_json_value(self, value, /):
        return value  # type: ignore[return-value]

    def post_validate_with_ctx(self, ctx, value, /):
        if not self.check_type(value):
            raise self._type_error(value)


class TestApplyPostValidate:
    def test_apply_does_not_re_run_fn(self):
        n_calls = [0]

        def f(v: int) -> None:
            n_calls[0] += 1

        parser = yuio.parse.Apply(_IntLeaf(), f)
        parser.parse_config(10)  # parse-time: should run f once
        assert n_calls == [1]

        parser.post_validate(10)  # post-validate-time: must NOT re-run f
        assert n_calls == [1]

    def test_validating_parser_inherits(self):
        # Confirm ValidatingParser doesn't re-run _validate either.
        class _V(yuio.parse.ValidatingParser[int]):
            # `ClassVar` must come from `typing` (not `yuio._typing`) due to
            # a dataclass bug — dataclass only recognizes `typing.ClassVar`.
            calls: typing.ClassVar[int] = 0

            def _validate(self, value: int, /) -> None:
                type(self).calls += 1

        parser = _V(_IntLeaf())
        parser.parse_config(10)
        assert _V.calls == 1
        parser.post_validate(10)
        assert _V.calls == 1


class TestOptionalPostValidate:
    def test_none_short_circuits(self):
        called = []

        class _V(yuio.parse.ValidatingParser[int]):
            def _validate(self, value: int, /) -> None:
                pass

            def post_validate_with_ctx(self, ctx, value, /):
                called.append(value)

        parser = yuio.parse.Optional(_V(_IntLeaf()))
        parser.post_validate(None)
        assert called == []

    def test_non_none_delegates(self):
        called = []

        class _V(yuio.parse.ValidatingParser[int]):
            def _validate(self, value: int, /) -> None:
                pass

            def post_validate_with_ctx(self, ctx, value, /):
                called.append(value)

        parser = yuio.parse.Optional(_V(_IntLeaf()))
        parser.post_validate(5)
        assert called == [5]


class TestUnionPostValidate:
    def test_dispatches_to_matching_member(self):
        seen: list[object] = []

        class CaptureInt(yuio.parse.ValueParser[int]):
            def __init__(self):
                super().__init__(int)

            def parse_with_ctx(self, ctx, /) -> int:
                return int(ctx.value)

            def parse_config_with_ctx(self, ctx, /) -> int:
                if not isinstance(ctx.value, int) or isinstance(ctx.value, bool):
                    raise yuio.parse.ParsingError.type_mismatch(ctx.value, int, ctx=ctx)
                return ctx.value

            def to_json_schema(self, ctx, /):
                return yuio.json_schema.Integer()

            def to_json_value(self, value, /):
                return value  # type: ignore[return-value]

            def post_validate_with_ctx(self, ctx, value, /):
                if not self.check_type(value):
                    raise self._type_error(value)
                seen.append(("int", value))

        class CaptureStr(yuio.parse.ValueParser[str]):
            def __init__(self):
                super().__init__(str)

            def parse_with_ctx(self, ctx, /) -> str:
                return ctx.value

            def parse_config_with_ctx(self, ctx, /) -> str:
                if not isinstance(ctx.value, str):
                    raise yuio.parse.ParsingError.type_mismatch(ctx.value, str, ctx=ctx)
                return ctx.value

            def to_json_schema(self, ctx, /):
                return yuio.json_schema.String()

            def to_json_value(self, value, /):
                return value  # type: ignore[return-value]

            def post_validate_with_ctx(self, ctx, value, /):
                if not self.check_type(value):
                    raise self._type_error(value)
                seen.append(("str", value))

        parser = yuio.parse.Union(CaptureInt(), CaptureStr())
        parser.post_validate(42)
        parser.post_validate("hi")
        assert seen == [("int", 42), ("str", "hi")]

    def test_unhandled_type_raises(self):
        parser = yuio.parse.Union(_IntLeaf(), _StrLeaf())
        with pytest.raises(TypeError):
            parser.post_validate(3.14)


class TestWithMetaPostValidate:
    def test_delegates(self):
        called = []

        class _V(yuio.parse.ValidatingParser[int]):
            def _validate(self, value: int, /) -> None:
                pass

            def post_validate_with_ctx(self, ctx, value, /):
                called.append(value)

        parser = yuio.parse.WithMeta(_V(_IntLeaf()), desc="number")
        parser.post_validate(7)
        assert called == [7]


class TestJsonPostValidate:
    def test_no_inner_is_noop(self):
        yuio.parse.Json().post_validate({"any": "value"})

    def test_with_inner_delegates(self):
        seen = []

        class Cap(yuio.parse.ValidatingParser[int]):
            def _validate(self, v: int, /) -> None:
                pass

            def post_validate_with_ctx(self, ctx, value, /):
                seen.append(value)

        yuio.parse.Json(Cap(_IntLeaf())).post_validate(3)
        assert seen == [3]


class TestSecretPostValidate:
    def test_error_does_not_leak_value(self):
        class RaiseInPost(yuio.parse.ValidatingParser[str]):
            def _validate(self, v: str, /) -> None:
                pass  # parse-time noop

            def post_validate_with_ctx(self, ctx, value, /):
                raise yuio.parse.ParsingError(
                    "leak: %r",
                    value,
                    fallback_msg="secret data invalid",
                )

        parser = yuio.parse.Secret(RaiseInPost(_StrLeaf()))
        secret_value = parser.parse_config("hunter2")
        with pytest.raises(yuio.parse.ParsingError) as exc_info:
            parser.post_validate(secret_value)
        assert "hunter2" not in str(exc_info.value)
        assert "secret data invalid" in str(exc_info.value)


class TestCollectionPostValidate:
    def test_list_recurses_with_index_context(self):
        seen_paths: list[list[tuple[_t.Any, str | None]]] = []

        class Cap(yuio.parse.ValueParser[int]):
            def __init__(self):
                super().__init__(int)

            def parse_with_ctx(self, ctx, /) -> int:
                return int(ctx.value)

            def parse_config_with_ctx(self, ctx, /) -> int:
                if not isinstance(ctx.value, int) or isinstance(ctx.value, bool):
                    raise yuio.parse.ParsingError.type_mismatch(ctx.value, int, ctx=ctx)
                return ctx.value

            def to_json_schema(self, ctx, /):
                return yuio.json_schema.Integer()

            def to_json_value(self, value, /):
                return value  # type: ignore[return-value]

            def post_validate_with_ctx(self, ctx, value, /):
                seen_paths.append(ctx.make_path())

        parser = yuio.parse.List(Cap())
        parser.post_validate([10, 20, 30])
        assert seen_paths == [[(0, None)], [(1, None)], [(2, None)]]

    def test_error_in_element_attaches_index_path(self):
        class Boom(yuio.parse.ValueParser[int]):
            def __init__(self):
                super().__init__(int)

            def parse_with_ctx(self, ctx, /) -> int:
                return int(ctx.value)

            def parse_config_with_ctx(self, ctx, /) -> int:
                if not isinstance(ctx.value, int) or isinstance(ctx.value, bool):
                    raise yuio.parse.ParsingError.type_mismatch(ctx.value, int, ctx=ctx)
                return ctx.value

            def to_json_schema(self, ctx, /):
                return yuio.json_schema.Integer()

            def to_json_value(self, value, /):
                return value  # type: ignore[return-value]

            def post_validate_with_ctx(self, ctx, value, /):
                if value == 99:
                    raise yuio.parse.ParsingError("nope", ctx=ctx)

        parser = yuio.parse.List(Boom())
        with pytest.raises(yuio.parse.ParsingError) as exc_info:
            parser.post_validate([1, 99, 3])
        assert exc_info.value.path == [(1, None)]


class TestTuplePostValidate:
    def test_zips_parsers_with_items_and_descends_by_index(self):
        seen: list[tuple[int, list[tuple[_t.Any, str | None]]]] = []

        class CapInt(yuio.parse.ValueParser[int]):
            def __init__(self):
                super().__init__(int)

            def parse_with_ctx(self, ctx, /) -> int:
                return int(ctx.value)

            def parse_config_with_ctx(self, ctx, /) -> int:
                if not isinstance(ctx.value, int) or isinstance(ctx.value, bool):
                    raise yuio.parse.ParsingError.type_mismatch(ctx.value, int, ctx=ctx)
                return ctx.value

            def to_json_schema(self, ctx, /):
                return yuio.json_schema.Integer()

            def to_json_value(self, value, /):
                return value  # type: ignore[return-value]

            def post_validate_with_ctx(self, ctx, value, /):
                seen.append((0, ctx.make_path()))

        class CapStr(yuio.parse.ValueParser[str]):
            def __init__(self):
                super().__init__(str)

            def parse_with_ctx(self, ctx, /) -> str:
                return ctx.value

            def parse_config_with_ctx(self, ctx, /) -> str:
                if not isinstance(ctx.value, str):
                    raise yuio.parse.ParsingError.type_mismatch(ctx.value, str, ctx=ctx)
                return ctx.value

            def to_json_schema(self, ctx, /):
                return yuio.json_schema.String()

            def to_json_value(self, value, /):
                return value  # type: ignore[return-value]

            def post_validate_with_ctx(self, ctx, value, /):
                seen.append((1, ctx.make_path()))

        parser = yuio.parse.Tuple(CapInt(), CapStr())
        parser.post_validate((1, "two"))
        assert seen == [(0, [(0, None)]), (1, [(1, None)])]


class TestDictPostValidate:
    def test_dict_pair_descend(self):
        seen_key_paths: list[list[tuple[_t.Any, str | None]]] = []
        seen_val_paths: list[list[tuple[_t.Any, str | None]]] = []

        class CapK(yuio.parse.ValueParser[str]):
            def __init__(self):
                super().__init__(str)

            def parse_with_ctx(self, ctx, /) -> str:
                return ctx.value

            def parse_config_with_ctx(self, ctx, /) -> str:
                if not isinstance(ctx.value, str):
                    raise yuio.parse.ParsingError.type_mismatch(ctx.value, str, ctx=ctx)
                return ctx.value

            def to_json_schema(self, ctx, /):
                return yuio.json_schema.String()

            def to_json_value(self, value, /):
                return value  # type: ignore[return-value]

            def post_validate_with_ctx(self, ctx, value, /):
                seen_key_paths.append(ctx.make_path())

        class CapV(yuio.parse.ValueParser[int]):
            def __init__(self):
                super().__init__(int)

            def parse_with_ctx(self, ctx, /) -> int:
                return int(ctx.value)

            def parse_config_with_ctx(self, ctx, /) -> int:
                if not isinstance(ctx.value, int) or isinstance(ctx.value, bool):
                    raise yuio.parse.ParsingError.type_mismatch(ctx.value, int, ctx=ctx)
                return ctx.value

            def to_json_schema(self, ctx, /):
                return yuio.json_schema.Integer()

            def to_json_value(self, value, /):
                return value  # type: ignore[return-value]

            def post_validate_with_ctx(self, ctx, value, /):
                seen_val_paths.append(ctx.make_path())

        parser = yuio.parse.Dict(CapK(), CapV())
        parser.post_validate({"a": 1, "b": 2})
        # Each pair: key gets desc "key of element #N", value gets the resolved
        # key. Dict iteration order is insertion-stable in CPython, so we can
        # assert deterministic shape.
        assert seen_key_paths == [
            [(0, "key of element #%(key)r")],
            [(1, "key of element #%(key)r")],
        ]
        assert seen_val_paths == [[("a", None)], [("b", None)]]


def test_type_checks_still_raise_under_optimized_python():
    code = (
        "import yuio.parse\n"
        "for call in (\n"
        "    lambda: yuio.parse.Int().describe_value('x'),\n"
        "    lambda: yuio.parse.Int().to_json_value('x'),\n"
        "    lambda: yuio.parse.Int().post_validate('x'),\n"
        "    lambda: yuio.parse.List(yuio.parse.Int()).to_json_value('x'),\n"
        "):\n"
        "    try:\n"
        "        call()\n"
        "    except TypeError:\n"
        "        print('raised')\n"
    )
    res = subprocess.run(
        [sys.executable, "-O", "-c", code], check=False, capture_output=True, text=True
    )
    assert res.returncode == 0, res.stderr
    assert res.stdout.split() == ["raised"] * 4


def test_the_input_widget_help_holds_the_description_node():
    node = yuio.parse.Int().describe()
    widget = yuio.parse.Int().widget(yuio.MISSING, node, None)
    assert widget.help_data.groups["Input Format"] == [([], node)]


class TestTypeArguments:
    @pytest.mark.parametrize(
        ("hint", "message"),
        [
            (list, r"^list requires 1 type argument, got 0$"),
            (list[int, str], r"^list requires 1 type argument, got 2$"),
            (set, r"^set requires 1 type argument, got 0$"),
            (frozenset, r"^frozenset requires 1 type argument, got 0$"),
            (dict[str], r"^dict requires 2 type arguments, got 1$"),
            (tuple, r"^tuple requires type arguments$"),
            (_t.Literal, r"^typing.Literal requires arguments$"),
        ],
    )
    def test_a_generic_with_the_wrong_number_of_arguments_says_so(
        self, hint: object, message: str
    ):
        with pytest.raises(TypeError, match=message):
            yuio.parse.from_type_hint(hint)

    def test_an_empty_tuple_is_still_a_tuple(self):
        assert isinstance(yuio.parse.from_type_hint(tuple[()]), yuio.parse.Tuple)


class TestTypeAliasType:
    def test_a_plain_alias_converts_to_its_value(self):
        alias = _t.TypeAliasType("Count", int)
        parser = yuio.parse.from_type_hint(alias)
        assert isinstance(parser, yuio.parse.Int)

    def test_a_parametrized_alias_substitutes_its_arguments(self):
        A = _t.TypeVar("A")
        alias = _t.TypeAliasType("Pair", tuple[A, A], type_params=(A,))
        assert repr(yuio.parse.from_type_hint(alias[int])) == "Tuple(Int, Int)"

    def test_substitution_follows_the_alias_parameter_order(self):
        A = _t.TypeVar("A")
        B = _t.TypeVar("B")
        alias = _t.TypeAliasType("Swapped", tuple[B, A], type_params=(A, B))
        assert repr(yuio.parse.from_type_hint(alias[int, str])) == "Tuple(Str, Int)"

    def test_an_alias_of_a_bare_parameter_converts_to_the_argument(self):
        A = _t.TypeVar("A")
        alias = _t.TypeAliasType("Id", A, type_params=(A,))
        assert isinstance(yuio.parse.from_type_hint(alias[int]), yuio.parse.Int)

    def test_an_alias_nested_in_an_alias_is_substituted_too(self):
        A = _t.TypeVar("A")
        pair = _t.TypeAliasType("Pair", tuple[A, A], type_params=(A,))
        nested = _t.TypeAliasType("Nested", list[pair[A]], type_params=(A,))
        assert repr(yuio.parse.from_type_hint(nested[int])) == "List(Tuple(Int, Int))"

    def test_a_missing_argument_takes_the_parameter_default(self):
        T = _t.TypeVar("T", default=int)
        alias = _t.TypeAliasType("Items", list[T], type_params=(T,))
        assert repr(yuio.parse.from_type_hint(alias)) == "List(Int)"
        assert repr(yuio.parse.from_type_hint(alias[str])) == "List(Str)"

    def test_a_default_may_refer_to_an_earlier_parameter(self):
        A = _t.TypeVar("A")
        B = _t.TypeVar("B", default=list[A])
        alias = _t.TypeAliasType("Pair", tuple[A, B], type_params=(A, B))
        assert repr(yuio.parse.from_type_hint(alias[int])) == "Tuple(Int, List(Int))"

    def test_a_default_may_be_an_earlier_parameter_itself(self):
        A = _t.TypeVar("A")
        B = _t.TypeVar("B", default=A)
        alias = _t.TypeAliasType("Pair", tuple[A, B], type_params=(A, B))
        assert repr(yuio.parse.from_type_hint(alias[int])) == "Tuple(Int, Int)"

    def test_a_default_of_none_is_a_default(self):
        T = _t.TypeVar("T", default=None)
        alias = _t.TypeAliasType("Maybe", int | T, type_params=(T,))
        assert repr(yuio.parse.from_type_hint(alias)) == "Optional(Int)"

    def test_a_bare_generic_alias_without_defaults_names_the_alias(self):
        A = _t.TypeVar("A")
        alias = _t.TypeAliasType("Pair", tuple[A, A], type_params=(A,))
        with pytest.raises(TypeError, match=r"Pair takes 1 type argument"):
            yuio.parse.from_type_hint(alias)

    def test_too_many_arguments_name_the_alias(self):
        A = _t.TypeVar("A")
        alias = _t.TypeAliasType("Pair", tuple[A, A], type_params=(A,))
        with pytest.raises(TypeError, match=r"Pair takes 1 type argument, got 2"):
            yuio.parse.from_type_hint(alias[int, str])

    @pytest.mark.skipif(
        sys.version_info < (3, 11), reason="generic aliases can't unpack before 3.11"
    )
    def test_too_few_arguments_for_a_type_var_tuple_alias_name_the_alias(self):
        A = _t.TypeVar("A")
        B = _t.TypeVar("B")
        Ts = _t.TypeVarTuple("Ts")
        alias = _t.TypeAliasType(
            "Row", tuple[A, _t.Unpack[Ts], B], type_params=(A, Ts, B)
        )
        with pytest.raises(TypeError, match=r"Row takes at least 2 type arguments"):
            yuio.parse.from_type_hint(alias[int])

    @pytest.mark.skipif(
        sys.version_info < (3, 12), reason="the type statement needs 3.12"
    )
    def test_a_type_statement_alias_converts_like_a_constructed_one(self):
        ns: dict[str, object] = {}
        exec("type UserId = int\ntype Pair[T] = tuple[T, T]", ns)  # noqa: S102
        assert isinstance(yuio.parse.from_type_hint(ns["UserId"]), yuio.parse.Int)
        pair = _t.cast(_t.Any, ns["Pair"])
        assert repr(yuio.parse.from_type_hint(pair[str])) == "Tuple(Str, Str)"

    @pytest.mark.skipif(
        sys.version_info < (3, 11), reason="generic aliases can't unpack before 3.11"
    )
    def test_a_type_var_tuple_packs_the_remaining_arguments(self):
        K = _t.TypeVar("K")
        Ts = _t.TypeVarTuple("Ts")
        row = _t.TypeAliasType("Row", tuple[_t.Unpack[Ts]], type_params=(Ts,))
        assert repr(yuio.parse.from_type_hint(row[int, str])) == "Tuple(Int, Str)"
        table = _t.TypeAliasType(
            "Table", dict[K, tuple[_t.Unpack[Ts]]], type_params=(K, Ts)
        )
        assert (
            repr(yuio.parse.from_type_hint(table[str, int, int]))
            == "Dict(_DictElementParser(Str, Tuple(Int, Int)))"
        )


class TestRegisterTypeHintConversion:
    @pytest.fixture(autouse=True)
    def isolated_registry(self, monkeypatch: pytest.MonkeyPatch):
        monkeypatch.setattr(
            yuio.parse,
            "_FROM_TYPE_HINT_CALLBACKS",
            list(yuio.parse._FROM_TYPE_HINT_CALLBACKS),
        )

    def test_the_most_recent_converter_for_a_type_wins(self):
        class Foo: ...

        marker = yuio.parse.Str()
        yuio.parse.register_type_hint_conversion(
            lambda ty, *_: yuio.parse.Int() if ty is Foo else None
        )
        yuio.parse.register_type_hint_conversion(
            lambda ty, *_: marker if ty is Foo else None
        )
        assert yuio.parse.from_type_hint(Foo) is marker


class TestRegisterTypeHintConversionFor:
    @pytest.fixture(autouse=True)
    def isolated_registry(self, monkeypatch: pytest.MonkeyPatch):
        monkeypatch.setattr(
            yuio.parse,
            "_FROM_TYPE_HINT_CALLBACKS",
            list(yuio.parse._FROM_TYPE_HINT_CALLBACKS),
        )

    def test_a_registered_class_converts_through_its_callback(self):
        class Foo: ...

        marker = yuio.parse.Str()
        yuio.parse.register_type_hint_conversion_for(Foo, lambda *_: marker)
        assert yuio.parse.from_type_hint(Foo) is marker

    def test_a_registered_generic_class_receives_its_arguments(self):
        T = _t.TypeVar("T")

        class Box(_t.Generic[T]): ...

        seen: list[tuple[object, tuple[object, ...]]] = []

        def cb(ty, origin, args):
            seen.append((origin, args))
            return yuio.parse.Str()

        yuio.parse.register_type_hint_conversion_for(Box, cb)
        yuio.parse.from_type_hint(Box[int])
        assert seen == [(Box, (int,))]

    def test_an_unrelated_type_does_not_reach_the_callback(self):
        class Foo: ...

        yuio.parse.register_type_hint_conversion_for(Foo, lambda *_: yuio.parse.Str())
        assert isinstance(yuio.parse.from_type_hint(int), yuio.parse.Int)

    def test_uses_delim_lets_the_callback_pick_nested_delimiters(self):
        T = _t.TypeVar("T")

        class Bag(_t.Generic[T]): ...

        seen: list[str | None] = []

        def cb(ty, origin, args):
            seen.append(yuio.parse.suggest_delim_for_type_hint_conversion())
            return yuio.parse.from_type_hint(args[0])

        yuio.parse.register_type_hint_conversion_for(Bag, cb, uses_delim=True)
        yuio.parse.from_type_hint(Bag[Bag[int]])
        assert seen == [None, ","]

    def test_a_converter_registered_for_an_alias_wins_over_unwrapping(self):
        alias = _t.TypeAliasType("UserId", int)
        marker = yuio.parse.Str()
        yuio.parse.register_type_hint_conversion_for(alias, lambda *_: marker)
        assert yuio.parse.from_type_hint(alias) is marker

    def test_a_converter_for_a_built_in_type_replaces_the_built_in_parser(self):
        marker = yuio.parse.Str()
        yuio.parse.register_type_hint_conversion_for(int, lambda *_: marker)
        assert yuio.parse.from_type_hint(int) is marker

    def test_registering_a_type_again_replaces_its_earlier_converter(self):
        class Foo: ...

        marker = yuio.parse.Str()
        yuio.parse.register_type_hint_conversion_for(Foo, lambda *_: yuio.parse.Int())
        yuio.parse.register_type_hint_conversion_for(Foo, lambda *_: marker)
        assert yuio.parse.from_type_hint(Foo) is marker

    def test_it_decorates_the_callback_and_returns_it(self):
        class Foo: ...

        marker = yuio.parse.Str()

        @yuio.parse.register_type_hint_conversion_for(Foo)
        def cb(ty, origin, args):
            return marker

        assert yuio.parse.from_type_hint(Foo) is marker
        assert cb(Foo, None, ()) is marker


class TestRecursiveTypeHint:
    @pytest.mark.skipif(
        sys.version_info < (3, 12), reason="the type statement needs 3.12"
    )
    def test_a_self_referencing_alias_names_itself_in_the_error(self):
        ns: dict[str, object] = {}
        exec("type Json = dict[str, Json] | list[Json] | str", ns)  # noqa: S102
        with pytest.raises(TypeError, match=r"recursive type Json is not supported"):
            yuio.parse.from_type_hint(ns["Json"])

    @pytest.mark.skipif(
        sys.version_info < (3, 12), reason="the type statement needs 3.12"
    )
    def test_a_parametrized_alias_reaching_itself_names_the_parametrization(self):
        ns: dict[str, object] = {}
        exec("type Nested[T] = list[Nested[T]] | T", ns)  # noqa: S102
        nested = _t.cast(_t.Any, ns["Nested"])
        with pytest.raises(TypeError, match=r"recursive type Nested\[int\]"):
            yuio.parse.from_type_hint(nested[int])

    def test_an_undeclared_type_variable_is_reported_as_unsupported(self):
        T = _t.TypeVar("T")
        alias = _t.TypeAliasType("Bad", list[T])
        with pytest.raises(TypeError, match=r"unsupported type ~T"):
            yuio.parse.from_type_hint(alias)


_C = yuio.color.Color
_N, _MUTED, _NONE = _C.FORE_NORMAL, _C.FORE_NORMAL_DIM, _C.NONE
_RED, _B = _C.FORE_RED, _C.STYLE_BOLD


def _code(color: yuio.color.Color) -> str:
    return color.as_code(yuio.color.ColorSupport.ANSI_TRUE)


def _parse_error(parse):
    with pytest.raises(yuio.parse.ParsingError) as excinfo:
        parse()
    return colored_ctx().str(excinfo.value)


class TestDefaultColors:
    @pytest.mark.parametrize(
        ("needle", "color"),
        [
            ("> ", _MUTED),
            ('"10', _N),
            ("xx", _RED | _B),
            ("~", _RED | _B),
            ("Can't parse", _NONE),
        ],
    )
    def test_source_echo(self, needle, color):
        text = _parse_error(lambda: yuio.parse.List(yuio.parse.Int()).parse("10 xx 30"))
        assert color_at(text, needle) == _code(color)

    @pytest.mark.parametrize(
        ("needle", "color"), [("$", _N | _B), (".", _MUTED | _B), ("key", _N | _B)]
    )
    def test_config_path(self, needle, color):
        parser = yuio.parse.Dict(yuio.parse.Str(), yuio.parse.Int())
        text = _parse_error(lambda: parser.parse_config({"key": "x"}))
        assert color_at(text, needle) == _code(color)

    def test_a_described_key_keeps_the_surrounding_color(self):
        path = [("x", None), ("foo", "key of element #%(key)r")]
        text = colored_ctx().str(
            yuio.string.Format("In `%s`:", yuio.parse._PathRenderer(path))
        )
        assert color_at(text, "x,") == _code(_N | _B)
        assert color_at(text, ", ") == _code(_MUTED | _B)
        assert color_at(text, "key of") == _code(_B)


class _EchoTheme(yuio.theme.Theme):
    rules = {
        "echo > marker": yuio.color.Color.FORE_BLUE,
        "echo > hl[syntax=text]": yuio.color.Color.FORE_GREEN,
        "echo hl[syntax=text] error": yuio.color.Color.FORE_MAGENTA,
        "echo > error": yuio.color.Color.FORE_RED,
        "hl[syntax=repr]": yuio.color.Color.FORE_YELLOW,
        "hl[syntax=repr] punct": yuio.color.Color.FORE_CYAN,
    }


class TestEchoScopes:
    def test_the_source_echo_opens_its_parts(self):
        text = colored_ctx(_EchoTheme()).str(
            yuio.parse._CodeRenderer("10 xx 30", (3, 5))
        )
        assert color_at(text, "> ") == _code(yuio.color.Color.FORE_BLUE)
        assert color_at(text, "10") == _code(yuio.color.Color.FORE_GREEN)
        assert color_at(text, "xx") == _code(yuio.color.Color.FORE_MAGENTA)
        assert color_at(text, "~") == _code(yuio.color.Color.FORE_RED)

    def test_the_command_line_echo_reads_the_same_marker_and_underline(self):
        echo = yuio.parse._CodeRenderer("prog --x", (5, 8), as_cli=True)
        text = colored_ctx(_EchoTheme()).str(echo)
        assert color_at(text, "$ ") == _code(yuio.color.Color.FORE_BLUE)
        assert color_at(text, "~") == _code(yuio.color.Color.FORE_RED)

    def test_a_config_path_is_highlighted_as_a_repr(self):
        path = yuio.parse._PathRenderer([("a", None), (1, None)])
        text = colored_ctx(_EchoTheme()).str(path)
        assert color_at(text, "$") == _code(yuio.color.Color.FORE_YELLOW)
        assert color_at(text, ".") == _code(yuio.color.Color.FORE_CYAN)
        assert color_at(text, "a") == _code(yuio.color.Color.FORE_YELLOW)
        assert color_at(text, "[") == _code(yuio.color.Color.FORE_CYAN)
