import pathlib
import re

import pytest

import yuio
import yuio.cli
import yuio.color
import yuio.config
import yuio.desc
import yuio.parse
import yuio.rst
import yuio.string
import yuio.term
import yuio.theme

from .conftest import TestTheme as _TestTheme
from .conftest import color_at, colored_ctx, terminal_kinds

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import typing_extensions as _t
else:
    from yuio import _typing as _t


def make_command(
    name: str = "test",
    options: _t.Collection[yuio.cli.Option[_t.Any]] | None = None,
    subcommands: dict[str, yuio.cli.Command[_t.Any] | yuio.cli.LazyCommand[_t.Any]]
    | None = None,
    subcommand_required: bool = False,
    dest: str = "",
    ns_dest: str = "",
) -> yuio.cli.Command[dict[str, _t.Any]]:
    return yuio.cli.Command(
        name=name,
        desc="",
        help="",
        usage="",
        epilog="",
        options=list(options or []),
        subcommands=subcommands or {},
        subcommand_required=subcommand_required,
        ns_ctor=dict,
        dest=dest,
        ns_dest=ns_dest,
    )


def str_option(
    flags: list[str] | yuio.Positional | None = None,
    dest: str = "name",
    required: bool = False,
    **kwargs,
) -> yuio.cli.ParseOneOption[str]:
    return yuio.cli.ParseOneOption(
        flags=["--name"] if flags is None else flags,
        parser=yuio.parse.Str(),
        required=required,
        dest=dest,
        **kwargs,
    )


def int_option(
    flags: list[str] | yuio.Positional | None = None,
    dest: str = "count",
    metavar: str = "<n>",
    required: bool = False,
    **kwargs,
) -> yuio.cli.ParseOneOption[int]:
    return yuio.cli.ParseOneOption(
        flags=["--count"] if flags is None else flags,
        parser=yuio.parse.Int(),
        required=required,
        dest=dest,
        **kwargs,
    )


def float_option(
    flags: list[str] | yuio.Positional | None = None,
    dest: str = "value",
    required: bool = False,
    **kwargs,
) -> yuio.cli.ParseOneOption[float]:
    return yuio.cli.ParseOneOption(
        flags=["--value"] if flags is None else flags,
        parser=yuio.parse.Float(),
        required=required,
        dest=dest,
        **kwargs,
    )


def bool_option(
    pos_flags: list[str] | None = None,
    neg_flags: list[str] | None = None,
    dest: str = "verbose",
    required: bool = False,
    **kwargs,
) -> yuio.cli.BoolOption:
    return yuio.cli.BoolOption(
        pos_flags=["--verbose", "-v"] if pos_flags is None else pos_flags,
        neg_flags=["--no-verbose"] if neg_flags is None else neg_flags,
        required=required,
        dest=dest,
        **kwargs,
    )


def store_true_option(
    flags: list[str] | None = None,
    dest: str = "flag",
    required: bool = False,
    **kwargs,
) -> yuio.cli.StoreTrueOption:
    return yuio.cli.StoreTrueOption(
        flags=["--flag"] if flags is None else flags,
        required=required,
        dest=dest,
        **kwargs,
    )


def store_false_option(
    flags: list[str] | None = None,
    dest: str = "flag",
    required: bool = False,
    **kwargs,
) -> yuio.cli.StoreFalseOption:
    return yuio.cli.StoreFalseOption(
        flags=["--no-flag"] if flags is None else flags,
        required=required,
        dest=dest,
        **kwargs,
    )


def count_option(
    flags: list[str] | None = None,
    dest: str = "verbosity",
    required: bool = False,
    **kwargs,
) -> yuio.cli.CountOption:
    return yuio.cli.CountOption(
        flags=["-v", "--verbose"] if flags is None else flags,
        required=required,
        dest=dest,
        **kwargs,
    )


def list_option(
    flags: list[str] | yuio.Positional | None = None,
    dest: str = "files",
    nargs: yuio.cli.NArgs = "+",
    allow_no_args: bool = True,
    required: bool = False,
    **kwargs,
) -> yuio.cli.ParseManyOption[list[str]]:
    opt = yuio.cli.ParseManyOption(
        flags=["--files"] if flags is None else flags,
        parser=yuio.parse.List(yuio.parse.Str()),
        required=required,
        dest=dest,
        **kwargs,
    )
    opt.nargs = nargs  # Override parser's nargs for tests.
    opt.allow_no_args = allow_no_args
    return opt


def tuple_option(
    *parsers: yuio.parse.Parser[_t.Any],
    flags: list[str] | yuio.Positional | None = None,
    dest: str = "coords",
    required: bool = False,
    **kwargs,
) -> yuio.cli.ParseManyOption[_t.Any]:
    if not parsers:
        parsers = (yuio.parse.Int(), yuio.parse.Int())
    return yuio.cli.ParseManyOption(
        flags=["--coords"] if flags is None else flags,
        parser=yuio.parse.Tuple(*parsers),
        required=required,
        dest=dest,
        **kwargs,
    )


def const_option(
    const: _t.Any,
    flags: list[str] | None = None,
    dest: str = "const",
    required: bool = False,
    **kwargs,
) -> yuio.cli.StoreConstOption[_t.Any]:
    return yuio.cli.StoreConstOption(
        flags=["--const"] if flags is None else flags,
        const=const,
        required=required,
        dest=dest,
        **kwargs,
    )


def parse_args(
    options: _t.Collection[yuio.cli.Option[_t.Any]] | None = None,
    args: list[str] | None = None,
    subcommands: dict[str, yuio.cli.Command[_t.Any] | yuio.cli.LazyCommand[_t.Any]]
    | None = None,
    subcommand_required: bool = False,
    dest: str = "",
    ns_dest: str = "",
    allow_abbrev: bool = False,
) -> dict[str, _t.Any]:
    command = make_command(
        options=options,
        subcommands=subcommands,
        subcommand_required=subcommand_required,
        dest=dest,
        ns_dest=ns_dest,
    )
    parser = yuio.cli.CliParser(
        command, allow_abbrev=allow_abbrev, help_parser=yuio.rst.RstParser()
    )
    return parser.parse(args or [])


class TestBoolOption:
    @pytest.mark.parametrize(
        ("args", "expected"),
        [
            (["--verbose"], True),
            (["--no-verbose"], False),
            (["--verbose=true"], True),
            (["--verbose=false"], False),
            (["-v=true"], True),
            (["-v=false"], False),
        ],
    )
    def test_bool_variants(self, args, expected):
        ns = parse_args([bool_option()], args)
        assert ns["verbose"] is expected

    def test_explicit_value_with_negative_flag_raises(self):
        with pytest.raises(yuio.cli.ArgumentError):
            parse_args([bool_option()], ["--no-verbose=false"])

    def test_implicit_value_with_short_flag_raises(self):
        with pytest.raises(yuio.cli.ArgumentError):
            parse_args([bool_option()], ["-vfalse"])


class TestStoreConstOption:
    def test_const_value(self):
        ns = parse_args([const_option("json", ["--json"], "format")], ["--json"])
        assert ns["format"] == "json"

    def test_merge_const(self):
        option = yuio.cli.StoreConstOption(
            flags=["--add"],
            const=["item"],
            merge=lambda old, new: old + new,
            required=False,
            dest="items",
        )
        ns = parse_args([option], ["--add", "--add"])
        assert ns["items"] == ["item", "item"]


class TestStoreTrueAndFalse:
    def test_store_true(self):
        ns = parse_args([store_true_option(["--debug"], "debug")], ["--debug"])
        assert ns["debug"] is True

    def test_store_false(self):
        ns = parse_args([store_false_option(["--no-cache"], "cache")], ["--no-cache"])
        assert ns["cache"] is False


class TestCountOption:
    @pytest.mark.parametrize(
        ("args", "expected"),
        [
            (["-v"], 1),
            (["-v", "-v", "-v"], 3),
            (["-vvv"], 3),
        ],
    )
    def test_count_variants(self, args, expected):
        ns = parse_args([count_option(["-v"])], args)
        assert ns["verbosity"] == expected


class TestParseOneOption:
    @pytest.mark.parametrize(
        ("args", "expected"),
        [
            (["--name", "Alice"], "Alice"),
            (["--name=Bob"], "Bob"),
        ],
    )
    def test_basic(self, args, expected):
        ns = parse_args([str_option()], args)
        assert ns["name"] == expected

    def test_int_parsing(self):
        ns = parse_args([int_option(["--count", "-c"])], ["--count", "42"])
        assert ns["count"] == 42

    @pytest.mark.parametrize(
        ("args", "expected"),
        [
            (["-n", "Charlie"], "Charlie"),
            (["-nDavid"], "David"),
            (["-n=David"], "David"),
        ],
    )
    def test_short_flag_variants(self, args, expected):
        ns = parse_args([str_option(["-n"])], args)
        assert ns["name"] == expected

    def test_merge_function(self):
        option = int_option(merge=lambda old, new: old + new)
        ns = parse_args([option], ["--count", "10", "--count", "5"])
        assert ns["count"] == 15

    @pytest.mark.parametrize(
        ("args", "expected"),
        [
            (["10"], 10),
            ([], None),
        ],
    )
    def test_optional_positional(self, args, expected):
        ns = parse_args([int_option(yuio.POSITIONAL, default=None)], args)
        assert ns.get("count") == expected


class TestParseManyOption:
    @pytest.mark.parametrize(
        ("args", "expected"),
        [
            (["--files", "a.txt", "b.txt", "c.txt"], ["a.txt", "b.txt", "c.txt"]),
            (["--files=a.txt b.txt c.txt"], ["a.txt", "b.txt", "c.txt"]),
        ],
    )
    def test_basic(self, args, expected):
        ns = parse_args([list_option(nargs="+", allow_no_args=True)], args)
        assert ns["files"] == expected

    @pytest.mark.parametrize(
        ("args", "expected"),
        [
            (["-f", "a.txt", "b.txt", "c.txt"], ["a.txt", "b.txt", "c.txt"]),
            (["-f=a.txt b.txt c.txt"], ["a.txt", "b.txt", "c.txt"]),
            (["-fa.txt b.txt c.txt"], ["a.txt", "b.txt", "c.txt"]),
        ],
    )
    def test_short_flag_variants(self, args, expected):
        ns = parse_args([list_option(["-f"], nargs="+", allow_no_args=True)], args)
        assert ns["files"] == expected

    def test_merge_function(self):
        option = list_option(merge=lambda old, new: old + new)
        ns = parse_args([option], ["--files", "a.txt", "--files", "b.txt", "c.txt"])
        assert ns["files"] == ["a.txt", "b.txt", "c.txt"]

    @pytest.mark.parametrize(
        ("args", "expected"),
        [
            ([], None),
            (["10", "20"], (10, 20)),
        ],
    )
    def test_optional_positional(self, args, expected):
        ns = parse_args([tuple_option(flags=yuio.POSITIONAL, default=None)], args)
        assert ns.get("coords") == expected


class TestMutuallyExclusiveGroups:
    @pytest.fixture
    def mutex_options(self):
        group = yuio.config.MutuallyExclusiveGroup()
        return [
            store_true_option(["--json"], "json", mutex_group=group),
            store_true_option(["--xml"], "xml", mutex_group=group),
        ]

    @pytest.fixture
    def mutex_options_required_group(self):
        group = yuio.config.MutuallyExclusiveGroup(required=True)
        return [
            store_true_option(["--json"], "json", mutex_group=group),
            store_true_option(["--xml"], "xml", mutex_group=group),
        ]

    def test_mutually_exclusive_raises(self, mutex_options):
        with pytest.raises(yuio.cli.ArgumentError):
            parse_args(mutex_options, ["--json", "--xml"])

    def test_single_from_group_allowed(self, mutex_options):
        ns = parse_args(mutex_options, ["--json"])
        assert ns["json"] is True
        assert "xml" not in ns

    def test_none_from_group_allowed(self, mutex_options):
        ns = parse_args(mutex_options, [])
        assert "json" not in ns
        assert "xml" not in ns

    def test_single_from_required_mutex_group_allowed(
        self, mutex_options_required_group
    ):
        ns = parse_args(mutex_options_required_group, ["--json"])
        assert ns["json"] is True
        assert "xml" not in ns

    def test_required_mutex_group_raises(self, mutex_options_required_group):
        with pytest.raises(
            yuio.cli.ArgumentError,
            match=r"Either --json or --xml must be provided",
        ):
            parse_args(mutex_options_required_group, [])

    def test_positionals_cant_have_mutex_groups(self):
        group = yuio.config.MutuallyExclusiveGroup()
        options = [
            str_option(yuio.POSITIONAL, mutex_group=group),
        ]
        with pytest.raises(
            TypeError,
            match=r"positional arguments can't appear in mutually exclusive groups",
        ):
            parse_args(options, [])


class TestShortFlagCombinations:
    def test_combined_short_flags(self):
        options = [
            store_true_option(["-l"], "long"),
            store_true_option(["-a"], "all"),
            store_true_option(["-h"], "human"),
        ]
        ns = parse_args(options, ["-lah"])
        assert ns["long"] is True
        assert ns["all"] is True
        assert ns["human"] is True

    def test_combined_bool_flags(self):
        options = [
            bool_option(["-l"], [], "long"),
            bool_option(["-a"], [], "all"),
            bool_option(["-h"], [], "human"),
        ]
        ns = parse_args(options, ["-lah"])
        assert ns["long"] is True
        assert ns["all"] is True
        assert ns["human"] is True

    @pytest.mark.parametrize(
        ("args", "expected_output", "expected_verbose"),
        [
            (["-vo", "out.txt"], "out.txt", True),
            (["-voout.txt"], "out.txt", True),
            (["-vo=out.txt"], "out.txt", True),
            (["-ov"], "v", None),
        ],
    )
    def test_combined_with_argument_variants(
        self, args, expected_verbose, expected_output
    ):
        options = [
            store_true_option(["-v"], "verbose"),
            str_option(["-o"], "output"),
        ]
        ns = parse_args(options, args)
        assert ns.get("verbose") is expected_verbose
        assert ns["output"] == expected_output


class TestNumericArguments:
    def test_negative_number_as_positional(self):
        opt = yuio.cli.ParseManyOption(
            flags=yuio.POSITIONAL,
            parser=yuio.parse.List(yuio.parse.Int()),
            required=False,
            dest="numbers",
        )
        ns = parse_args([opt], ["-42", "-0x42", "-0o42", "-0b11"])
        assert ns["numbers"] == [-42, -0x42, -0o42, -0b11]

    def test_float_as_positional(self):
        ns = parse_args([float_option(yuio.POSITIONAL, "number")], ["-3.14"])
        assert ns["number"] == -3.14

    def test_negative_number_as_flag(self):
        opt = yuio.cli.ParseManyOption(
            flags=["--numbers"],
            parser=yuio.parse.List(yuio.parse.Int()),
            required=False,
            dest="numbers",
        )
        ns = parse_args([opt], ["--numbers", "-42", "-0x42", "-0o42", "-0b11"])
        assert ns["numbers"] == [-42, -0x42, -0o42, -0b11]

    def test_float_as_flag(self):
        ns = parse_args([float_option(["--number"], "number")], ["--number", "-3.14"])
        assert ns["number"] == -3.14

    def test_flag_takes_precedence_over_negative_numbers(self):
        options = [
            list_option(yuio.POSITIONAL, "numbers", nargs="+", allow_no_args=True),
            const_option(2, ["-4"], "meaning"),
        ]
        ns = parse_args(options, ["-4"])
        assert ns["meaning"] == 2
        assert ns["numbers"] == []


class TestCliParserBasic:
    def test_empty_args(self):
        ns = parse_args()
        assert ns == {}

    def test_unknown_flag_error(self):
        with pytest.raises(yuio.cli.ArgumentError):
            parse_args([], ["--unknown"])

    def test_required_flag_missing(self):
        with pytest.raises(yuio.cli.ArgumentError):
            parse_args([str_option(required=True)], [])

    def test_multiple_options(self):
        options = [
            str_option(["--name"], "name"),
            int_option(["--age"], "age"),
        ]
        ns = parse_args(options, ["--name", "Eve", "--age", "30"])
        assert ns["name"] == "Eve"
        assert ns["age"] == 30


class TestFlagAbbreviation:
    @pytest.mark.parametrize(
        ("args", "expected"),
        [
            (["--verb", "yes"], "yes"),
            (["--verb=yes"], "yes"),
        ],
    )
    def test_abbreviation_works(self, args, expected):
        ns = parse_args([str_option(["--verbose"], "verbose")], args, allow_abbrev=True)
        assert ns["verbose"] == expected

    def test_ambiguous_abbreviation_error(self):
        options = [
            store_true_option(["--verbose"], "verbose"),
            store_true_option(["--version"], "version"),
        ]
        with pytest.raises(yuio.cli.ArgumentError):
            parse_args(options, ["--ver"], allow_abbrev=True)

    def test_abbreviation_raises_if_disabled(self):
        options = [str_option(["--verbose"], "verbose")]
        with pytest.raises(yuio.cli.ArgumentError):
            parse_args(options, ["--verb"], allow_abbrev=False)


class TestPositionalArguments:
    def test_positional_argument(self):
        ns = parse_args([str_option(yuio.POSITIONAL, "file")], ["input.txt"])
        assert ns["file"] == "input.txt"

    def test_unexpected_positional_error(self):
        with pytest.raises(yuio.cli.ArgumentError):
            parse_args([], ["unexpected"])


class TestNargs:
    @pytest.mark.parametrize(
        ("nargs", "allow_no_args", "args", "expected"),
        [
            ("+", True, [], []),
            ("+", True, ["a.txt"], ["a.txt"]),
            ("+", True, ["a.txt", "b.txt", "c.txt"], ["a.txt", "b.txt", "c.txt"]),
            ("+", False, ["a.txt"], ["a.txt"]),
            ("+", False, ["a.txt", "b.txt", "c.txt"], ["a.txt", "b.txt", "c.txt"]),
        ],
    )
    def test_nargs_and_allow_no_args(self, nargs, allow_no_args, args, expected):
        ns = parse_args(
            [
                list_option(
                    yuio.POSITIONAL, "files", nargs=nargs, allow_no_args=allow_no_args
                )
            ],
            args,
        )
        assert ns["files"] == expected

    def test_nargs_plus_requires_one(self):
        with pytest.raises(yuio.cli.ArgumentError):
            parse_args(
                [list_option(yuio.POSITIONAL, "files", nargs="+", allow_no_args=False)],
                [],
            )

    def test_nargs_integer_exact_count(self):
        ns = parse_args([tuple_option(flags=yuio.POSITIONAL)], ["10", "20"])
        assert ns["coords"] == (10, 20)

    def test_nargs_integer_too_few_arguments(self):
        option = list_option(
            yuio.POSITIONAL,
            "files",
            nargs=3,
            allow_no_args=False,
        )
        with pytest.raises(yuio.cli.ArgumentError):
            parse_args([option], ["10", "20"])

    def test_nargs_integer_too_few_arguments_allow_no_arguments(self):
        option = list_option(
            yuio.POSITIONAL,
            "files",
            nargs=3,
            allow_no_args=True,
        )
        with pytest.raises(yuio.cli.ArgumentError):
            parse_args([option], ["10", "20"])

    @pytest.mark.parametrize(
        ("args", "expected"),
        [
            ([], []),
            (["myconfig.yaml"], ["myconfig.yaml"]),
        ],
    )
    def test_nargs_allow_no_args_1(self, args, expected):
        ns = parse_args(
            [
                list_option(
                    nargs=1, allow_no_args=True, dest="config", flags=yuio.POSITIONAL
                )
            ],
            args,
        )
        assert ns["config"] == expected

    @pytest.mark.parametrize(
        ("args", "expected"),
        [
            ([], []),
            (["a.yaml", "b.yaml", "c.yaml"], ["a.yaml", "b.yaml", "c.yaml"]),
        ],
    )
    def test_nargs_allow_no_args_n(self, args, expected):
        ns = parse_args(
            [
                list_option(
                    nargs=3, allow_no_args=True, dest="config", flags=yuio.POSITIONAL
                )
            ],
            args,
        )
        assert ns["config"] == expected


class TestNargsFlag:
    @pytest.mark.parametrize(
        ("nargs", "allow_no_args", "args", "expected"),
        [
            ("+", True, ["--files"], []),
            ("+", True, ["--files", "a.txt"], ["a.txt"]),
            (
                "+",
                True,
                ["--files", "a.txt", "b.txt", "c.txt"],
                ["a.txt", "b.txt", "c.txt"],
            ),
            ("+", False, ["--files", "a.txt"], ["a.txt"]),
            (
                "+",
                False,
                ["--files", "a.txt", "b.txt", "c.txt"],
                ["a.txt", "b.txt", "c.txt"],
            ),
        ],
    )
    def test_nargs_and_allow_no_args(self, nargs, allow_no_args, args, expected):
        ns = parse_args([list_option(nargs=nargs, allow_no_args=allow_no_args)], args)
        assert ns["files"] == expected

    def test_nargs_plus_requires_one(self):
        with pytest.raises(yuio.cli.ArgumentError):
            parse_args([list_option(nargs="+", allow_no_args=False)], ["--files"])

    def test_nargs_integer_exact_count(self):
        ns = parse_args([tuple_option()], ["--coords", "10", "20"])
        assert ns["coords"] == (10, 20)

    def test_nargs_integer_too_few_arguments(self):
        option = tuple_option(
            yuio.parse.Int(),
            yuio.parse.Int(),
            yuio.parse.Int(),
        )
        with pytest.raises(yuio.cli.ArgumentError):
            parse_args([option], ["--files", "10", "20"])

    @pytest.mark.parametrize(
        ("args", "expected"),
        [
            (["--files"], []),
            (["--files", "myconfig.yaml"], ["myconfig.yaml"]),
        ],
    )
    def test_nargs_allow_no_args(self, args, expected):
        ns = parse_args([list_option(nargs=1, allow_no_args=True)], args)
        assert ns["files"] == expected


class TestFlagsAndPositionalsInteraction:
    @pytest.mark.parametrize(
        "args",
        [
            ["myfile.txt", "--verbose"],
            ["--verbose", "myfile.txt"],
        ],
    )
    def test_positional_and_flag_order(self, args):
        options = [
            str_option(yuio.POSITIONAL, "input"),
            store_true_option(["--verbose"], "verbose"),
        ]
        ns = parse_args(options, args)
        assert ns["input"] == "myfile.txt"
        assert ns["verbose"] is True

    def test_flag_with_value_between_positionals(self):
        options = [
            str_option(yuio.POSITIONAL, "source"),
            str_option(yuio.POSITIONAL, "dest"),
            str_option(["--format"], "format"),
        ]
        ns = parse_args(options, ["input.txt", "--format", "json", "output.txt"])
        assert ns["source"] == "input.txt"
        assert ns["dest"] == "output.txt"
        assert ns["format"] == "json"

    def test_multiple_positionals_different_nargs(self):
        options = [
            str_option(yuio.POSITIONAL, "cmd"),
            list_option(yuio.POSITIONAL, "args", nargs="+", allow_no_args=True),
        ]
        ns = parse_args(options, ["run", "arg1", "arg2"])
        assert ns["cmd"] == "run"
        assert ns["args"] == ["arg1", "arg2"]

    @pytest.mark.parametrize(
        ("args", "expected"),
        [
            (
                ["output.txt", "input1.txt", "input2.txt"],
                {"dest": "output.txt", "files": ["input1.txt", "input2.txt"]},
            ),
            (
                ["--format", "json", "output.txt", "input1.txt", "input2.txt"],
                {
                    "dest": "output.txt",
                    "files": ["input1.txt", "input2.txt"],
                    "format": "json",
                },
            ),
            (
                ["--protocol", "smtp", "output.txt", "input1.txt", "input2.txt"],
                {
                    "dest": "output.txt",
                    "files": ["input1.txt", "input2.txt"],
                    "protocol": ["smtp"],
                },
            ),
            (
                ["--protocol", "--", "output.txt", "input1.txt", "input2.txt"],
                {
                    "dest": "output.txt",
                    "files": ["input1.txt", "input2.txt"],
                    "protocol": [],
                },
            ),
            (
                ["--protocol=smtp", "output.txt", "input1.txt", "input2.txt"],
                {
                    "dest": "output.txt",
                    "files": ["input1.txt", "input2.txt"],
                    "protocol": ["smtp"],
                },
            ),
            (
                [
                    "--protocol",
                    "--coords",
                    "10",
                    "20",
                    "output.txt",
                    "input1.txt",
                    "input2.txt",
                ],
                {
                    "dest": "output.txt",
                    "files": ["input1.txt", "input2.txt"],
                    "protocol": [],
                    "coords": (10, 20),
                },
            ),
            (
                [
                    "--configs",
                    "--patches",
                    "a.patch",
                    "b.patch",
                    "--",
                    "output.txt",
                    "input1.txt",
                    "input2.txt",
                ],
                {
                    "dest": "output.txt",
                    "files": ["input1.txt", "input2.txt"],
                    "patches": ["a.patch", "b.patch"],
                    "configs": [],
                },
            ),
            (
                [
                    "--configs",
                    "main.cfg",
                    "--patches",
                    "a.patch",
                    "b.patch",
                    "--",
                    "output.txt",
                    "input1.txt",
                    "input2.txt",
                ],
                {
                    "dest": "output.txt",
                    "files": ["input1.txt", "input2.txt"],
                    "patches": ["a.patch", "b.patch"],
                    "configs": ["main.cfg"],
                },
            ),
        ],
    )
    def test_positionals_and_flags_interactions(self, args, expected):
        options = [
            str_option(yuio.POSITIONAL, "dest"),
            list_option(yuio.POSITIONAL),
            str_option(["--format"], "format"),  # Nargs 1
            tuple_option(),  # Nargs 2
            list_option(["--configs"], "configs"),  # Nargs *
            list_option(["--patches"], "patches", nargs="+"),  # Nargs +
            list_option(
                ["--protocol"], "protocol", nargs=1, allow_no_args=True
            ),  # Nargs ?
        ]
        ns = parse_args(options, args)
        assert ns == expected


class TestDoubleDash:
    def test_double_dash_separates_flags_from_positionals(self):
        options = [
            store_true_option(["--verbose"], "verbose"),
            list_option(yuio.POSITIONAL, "files", nargs="+", allow_no_args=True),
        ]
        ns = parse_args(options, ["--", "--verbose", "-x", "file.txt"])
        assert "verbose" not in ns
        assert ns["files"] == ["--verbose", "-x", "file.txt"]


class TestUnknownFlags:
    @pytest.mark.parametrize(
        ("flags", "args", "match"),
        [
            (["-l", "-a", "-h"], ["-laUh"], r"Unknown flag.*-U"),
            (["-a"], ["-xa"], r"Unknown flag.*-x"),
            (["-a", "-b"], ["-abz"], r"Unknown flag.*-z"),
        ],
    )
    def test_unknown_flag_in_group(self, flags, args, match):
        options = [store_true_option([f], f"opt_{f[-1]}") for f in flags]
        with pytest.raises(yuio.cli.ArgumentError, match=match):
            parse_args(options, args)


class TestEdgeCases:
    @pytest.mark.parametrize(
        ("args", "expected"),
        [
            (["--config=key=value"], "key=value"),
            (["-c=key=value"], "key=value"),
            (["--name="], ""),
            (["--value=-5"], "-5"),
        ],
    )
    def test_special_values(self, args, expected):
        flag = args[0].split("=")[0]
        ns = parse_args([str_option([flag], "dest")], args)
        assert ns["dest"] == expected


class TestSubcommands:
    @pytest.fixture
    def sub_with_flag(self):
        sub_opt = str_option(["--sub-flag"], "sub_flag")
        return make_command(name="sub", options=[sub_opt])

    def test_subcommand_parsing(self, sub_with_flag):
        ns = parse_args(
            subcommands={"sub": sub_with_flag},
            subcommand_required=True,
            dest="subcommand",
            ns_dest="sub_ns",
            args=["sub", "--sub-flag", "value"],
        )
        assert ns["subcommand"] == "sub"
        assert ns["sub_ns"]["sub_flag"] == "value"

    def test_unknown_subcommand_error(self, sub_with_flag):
        with pytest.raises(yuio.cli.ArgumentError):
            parse_args(
                subcommands={"sub": sub_with_flag},
                subcommand_required=True,
                dest="subcommand",
                ns_dest="sub_ns",
                args=["unknown"],
            )

    def test_parent_flags_after_subcommand(self):
        parent_opt = store_true_option(["--parent-flag"], "parent_flag")
        subcommand = make_command(name="sub")
        ns = parse_args(
            options=[parent_opt],
            subcommands={"sub": subcommand},
            subcommand_required=True,
            dest="subcommand",
            ns_dest="sub_ns",
            args=["sub", "--parent-flag"],
        )
        assert ns["subcommand"] == "sub"
        assert ns["parent_flag"] is True

    def test_two_level_subcommands(self):
        inner_sub = make_command(
            name="inner", options=[str_option(["--inner"], "inner")]
        )
        outer_sub = make_command(
            name="outer",
            options=[str_option(["--outer"], "outer")],
            subcommands={"inner": inner_sub},
            subcommand_required=True,
            dest="inner_cmd",
            ns_dest="inner_ns",
        )
        ns = parse_args(
            options=[store_true_option(["--root"], "root")],
            subcommands={"outer": outer_sub},
            subcommand_required=True,
            dest="outer_cmd",
            ns_dest="outer_ns",
            args=["--root", "outer", "--outer", "oval", "inner", "--inner", "ival"],
        )
        assert ns["root"] is True
        assert ns["outer_cmd"] == "outer"
        assert ns["outer_ns"]["outer"] == "oval"
        assert ns["outer_ns"]["inner_cmd"] == "inner"
        assert ns["outer_ns"]["inner_ns"]["inner"] == "ival"


class TestRequiredAndShadowedFlags:
    def test_shadowed_flag_generates_warning(self):
        parent_opt = str_option(["--name"], "parent_name")
        sub_opt = str_option(["--name"], "sub_name")
        subcommand = make_command(name="sub", options=[sub_opt])
        command = make_command(
            options=[parent_opt],
            subcommands={"sub": subcommand},
            subcommand_required=True,
            dest="subcommand",
            ns_dest="sub_ns",
        )
        parser = yuio.cli.CliParser(
            command, allow_abbrev=False, help_parser=yuio.rst.RstParser()
        )
        with pytest.warns(yuio.cli.CliWarning, match="shadows"):
            ns = parser.parse(["sub", "--name", "value"])
        assert ns["sub_ns"]["sub_name"] == "value"

    def test_required_flag_missing(self):
        required_opt = yuio.cli.ParseOneOption(
            flags=["--required"],
            parser=yuio.parse.Str(),
            required=True,
            dest="required",
        )
        command = make_command(
            options=[required_opt],
            subcommand_required=True,
            dest="subcommand",
            ns_dest="sub_ns",
        )

        parser = yuio.cli.CliParser(
            command, allow_abbrev=False, help_parser=yuio.rst.RstParser()
        )
        with pytest.raises(yuio.cli.ArgumentError, match="required"):
            parser.parse([])

    @pytest.mark.parametrize(
        "args",
        [
            ["--required", "value", "sub"],
            ["sub", "--required", "value"],
        ],
        ids=["before_subcommand", "after_subcommand"],
    )
    def test_required_flag_provided_at_various_positions(self, args):
        required_opt = yuio.cli.ParseOneOption(
            flags=["--required"],
            parser=yuio.parse.Str(),
            required=True,
            dest="required",
        )
        subcommand = make_command(name="sub")
        command = make_command(
            options=[required_opt],
            subcommands={"sub": subcommand},
            subcommand_required=True,
            dest="subcommand",
            ns_dest="sub_ns",
        )

        parser = yuio.cli.CliParser(
            command, allow_abbrev=False, help_parser=yuio.rst.RstParser()
        )
        ns = parser.parse(args)
        assert ns["required"] == "value"
        assert ns["subcommand"] == "sub"

    def test_required_flag_shadowed_still_requires_parent(self):
        parent_opt = yuio.cli.ParseOneOption(
            flags=["--name"],
            parser=yuio.parse.Str(),
            required=True,
            dest="parent_name",
        )
        sub_opt = yuio.cli.ParseOneOption(
            flags=["--name"],
            parser=yuio.parse.Str(),
            required=False,
            dest="sub_name",
        )
        subcommand = make_command(name="sub", options=[sub_opt])
        command = make_command(
            options=[parent_opt],
            subcommands={"sub": subcommand},
            subcommand_required=True,
            dest="subcommand",
            ns_dest="sub_ns",
        )

        parser = yuio.cli.CliParser(
            command, allow_abbrev=False, help_parser=yuio.rst.RstParser()
        )
        with (
            pytest.warns(yuio.cli.CliWarning, match="shadows"),
            pytest.raises(yuio.cli.ArgumentError, match="required"),
        ):
            parser.parse(["sub", "--name", "value"])

        with (
            pytest.warns(yuio.cli.CliWarning, match="shadows"),
            pytest.raises(yuio.cli.ArgumentError, match="required"),
        ):
            parser.parse(["sub"])

    def test_required_parent_flag_satisfied_before_shadow(self):
        parent_opt = yuio.cli.ParseOneOption(
            flags=["--name"],
            parser=yuio.parse.Str(),
            required=True,
            dest="parent_name",
        )
        sub_opt = yuio.cli.ParseOneOption(
            flags=["--name"],
            parser=yuio.parse.Str(),
            required=False,
            dest="sub_name",
        )
        subcommand = make_command(name="sub", options=[sub_opt])
        command = make_command(
            options=[parent_opt],
            subcommands={"sub": subcommand},
            subcommand_required=True,
            dest="subcommand",
            ns_dest="sub_ns",
        )

        parser = yuio.cli.CliParser(
            command, allow_abbrev=False, help_parser=yuio.rst.RstParser()
        )
        with pytest.warns(yuio.cli.CliWarning, match="shadows"):
            ns = parser.parse(["--name", "parent_value", "sub", "--name", "sub_value"])
        assert ns["parent_name"] == "parent_value"
        assert ns["sub_ns"]["sub_name"] == "sub_value"

    def test_required_subcommand_flag_missing(self):
        sub_opt = yuio.cli.ParseOneOption(
            flags=["--required-sub"],
            parser=yuio.parse.Str(),
            required=True,
            dest="required_sub",
        )
        subcommand = make_command(name="sub", options=[sub_opt])
        command = make_command(
            subcommands={"sub": subcommand},
            subcommand_required=True,
            dest="subcommand",
            ns_dest="sub_ns",
        )

        parser = yuio.cli.CliParser(
            command, allow_abbrev=False, help_parser=yuio.rst.RstParser()
        )
        with pytest.raises(yuio.cli.ArgumentError, match="required"):
            parser.parse(["sub"])

    def test_required_subcommand_flag_provided(self):
        sub_opt = yuio.cli.ParseOneOption(
            flags=["--required-sub"],
            parser=yuio.parse.Str(),
            required=True,
            dest="required_sub",
        )
        subcommand = make_command(name="sub", options=[sub_opt])
        command = make_command(
            subcommands={"sub": subcommand},
            subcommand_required=True,
            dest="subcommand",
            ns_dest="sub_ns",
        )

        parser = yuio.cli.CliParser(
            command, allow_abbrev=False, help_parser=yuio.rst.RstParser()
        )
        ns = parser.parse(["sub", "--required-sub", "value"])
        assert ns["sub_ns"]["required_sub"] == "value"

    def test_multiple_required_flags_all_missing(self):
        opt1 = yuio.cli.ParseOneOption(
            flags=["--req1"],
            parser=yuio.parse.Str(),
            required=True,
            dest="req1",
        )
        opt2 = yuio.cli.ParseOneOption(
            flags=["--req2"],
            parser=yuio.parse.Str(),
            required=True,
            dest="req2",
        )
        command = make_command(options=[opt1, opt2])

        parser = yuio.cli.CliParser(
            command, allow_abbrev=False, help_parser=yuio.rst.RstParser()
        )
        with pytest.raises(yuio.cli.ArgumentError, match="required"):
            parser.parse([])

    def test_multiple_required_flags_one_missing(self):
        opt1 = yuio.cli.ParseOneOption(
            flags=["--req1"],
            parser=yuio.parse.Str(),
            required=True,
            dest="req1",
        )
        opt2 = yuio.cli.ParseOneOption(
            flags=["--req2"],
            parser=yuio.parse.Str(),
            required=True,
            dest="req2",
        )
        command = make_command(
            options=[opt1, opt2],
        )

        parser = yuio.cli.CliParser(
            command, allow_abbrev=False, help_parser=yuio.rst.RstParser()
        )
        with pytest.raises(yuio.cli.ArgumentError, match="required"):
            parser.parse(["--req1", "val1"])

    def test_multiple_required_flags_all_provided(self):
        opt1 = yuio.cli.ParseOneOption(
            flags=["--req1"],
            parser=yuio.parse.Str(),
            required=True,
            dest="req1",
        )
        opt2 = yuio.cli.ParseOneOption(
            flags=["--req2"],
            parser=yuio.parse.Str(),
            required=True,
            dest="req2",
        )
        command = make_command(
            options=[opt1, opt2],
        )

        parser = yuio.cli.CliParser(
            command, allow_abbrev=False, help_parser=yuio.rst.RstParser()
        )
        ns = parser.parse(["--req1", "val1", "--req2", "val2"])
        assert ns["req1"] == "val1"
        assert ns["req2"] == "val2"

    def test_required_subcommand_flag_not_checked_when_subcommand_not_used(self):
        sub_opt = yuio.cli.ParseOneOption(
            flags=["--required-sub"],
            parser=yuio.parse.Str(),
            required=True,
            dest="required_sub",
        )
        subcommand = make_command(name="sub", options=[sub_opt])
        command = make_command(
            subcommands={"sub": subcommand},
            subcommand_required=False,  # Subcommand is optional
            dest="subcommand",
            ns_dest="sub_ns",
        )

        parser = yuio.cli.CliParser(
            command, allow_abbrev=False, help_parser=yuio.rst.RstParser()
        )
        # No subcommand given - should succeed even though sub has required flag
        ns = parser.parse([])
        assert "subcommand" not in ns

    def test_required_subcommand_flag_not_checked_when_different_subcommand_used(self):
        sub1_opt = yuio.cli.ParseOneOption(
            flags=["--required-in-sub1"],
            parser=yuio.parse.Str(),
            required=True,
            dest="required_in_sub1",
        )
        sub1 = make_command(name="sub1", options=[sub1_opt])
        sub2 = make_command(name="sub2")  # No required flags

        command = make_command(
            subcommands={"sub1": sub1, "sub2": sub2},
            subcommand_required=True,
            dest="subcommand",
            ns_dest="sub_ns",
        )

        parser = yuio.cli.CliParser(
            command, allow_abbrev=False, help_parser=yuio.rst.RstParser()
        )
        # Using sub2 - should succeed even though sub1 has required flag
        ns = parser.parse(["sub2"])
        assert ns["subcommand"] == "sub2"


class TestOptionalVsRequiredSubcommands:
    def test_required_subcommand_missing_error(self):
        subcommand = make_command(name="sub")
        command = make_command(
            subcommands={"sub": subcommand},
            subcommand_required=True,
            dest="subcommand",
            ns_dest="sub_ns",
        )

        parser = yuio.cli.CliParser(
            command, allow_abbrev=False, help_parser=yuio.rst.RstParser()
        )
        with pytest.raises(yuio.cli.ArgumentError):
            parser.parse([])

    def test_required_subcommand_provided(self):
        subcommand = make_command(name="sub")
        command = make_command(
            subcommands={"sub": subcommand},
            subcommand_required=True,
            dest="subcommand",
            ns_dest="sub_ns",
        )

        parser = yuio.cli.CliParser(
            command, allow_abbrev=False, help_parser=yuio.rst.RstParser()
        )
        ns = parser.parse(["sub"])
        assert ns["subcommand"] == "sub"

    def test_optional_subcommand_not_provided(self):
        root_opt = yuio.cli.StoreTrueOption(
            flags=["--flag"],
            required=False,
            dest="flag",
        )
        subcommand = make_command(name="sub")
        command = make_command(
            options=[root_opt],
            subcommands={"sub": subcommand},
            subcommand_required=False,  # Optional
            dest="subcommand",
            ns_dest="sub_ns",
        )

        parser = yuio.cli.CliParser(
            command, allow_abbrev=False, help_parser=yuio.rst.RstParser()
        )
        ns = parser.parse(["--flag"])
        assert ns["flag"] is True
        assert "subcommand" not in ns

    def test_optional_subcommand_provided(self):
        root_opt = yuio.cli.StoreTrueOption(
            flags=["--flag"],
            required=False,
            dest="flag",
        )
        subcommand = make_command(name="sub")
        command = make_command(
            options=[root_opt],
            subcommands={"sub": subcommand},
            subcommand_required=False,
            dest="subcommand",
            ns_dest="sub_ns",
        )

        parser = yuio.cli.CliParser(
            command, allow_abbrev=False, help_parser=yuio.rst.RstParser()
        )
        ns = parser.parse(["--flag", "sub"])
        assert ns["flag"] is True
        assert ns["subcommand"] == "sub"

    def test_optional_subcommand_with_flags_after(self):
        root_opt = yuio.cli.StoreTrueOption(
            flags=["--root"],
            required=False,
            dest="root",
        )
        sub_opt = yuio.cli.StoreTrueOption(
            flags=["--sub"],
            required=False,
            dest="sub",
        )
        subcommand = make_command(name="cmd", options=[sub_opt])
        command = make_command(
            options=[root_opt],
            subcommands={"cmd": subcommand},
            subcommand_required=False,
            dest="subcommand",
            ns_dest="sub_ns",
        )

        parser = yuio.cli.CliParser(
            command, allow_abbrev=False, help_parser=yuio.rst.RstParser()
        )
        ns = parser.parse(["cmd", "--sub", "--root"])
        assert ns["root"] is True
        assert ns["subcommand"] == "cmd"
        assert ns["sub_ns"]["sub"] is True

    def test_multiple_subcommands_one_required(self):
        sub1 = make_command(name="build")
        sub2 = make_command(name="test")
        sub3 = make_command(name="deploy")
        command = make_command(
            subcommands={"build": sub1, "test": sub2, "deploy": sub3},
            subcommand_required=True,
            dest="action",
            ns_dest="action_ns",
        )

        parser = yuio.cli.CliParser(
            command, allow_abbrev=False, help_parser=yuio.rst.RstParser()
        )

        ns = parser.parse(["build"])
        assert ns["action"] == "build"

        parser = yuio.cli.CliParser(
            command, allow_abbrev=False, help_parser=yuio.rst.RstParser()
        )
        ns = parser.parse(["test"])
        assert ns["action"] == "test"

        parser = yuio.cli.CliParser(
            command, allow_abbrev=False, help_parser=yuio.rst.RstParser()
        )
        ns = parser.parse(["deploy"])
        assert ns["action"] == "deploy"

    def test_subcommand_aliases(self):
        sub = make_command(name="build")
        # Same command under multiple names
        command = make_command(
            subcommands={"build": sub, "b": sub},
            subcommand_required=True,
            dest="action",
            ns_dest="action_ns",
        )

        parser = yuio.cli.CliParser(
            command, allow_abbrev=False, help_parser=yuio.rst.RstParser()
        )
        ns = parser.parse(["build"])
        assert ns["action"] == "build"

        parser = yuio.cli.CliParser(
            command, allow_abbrev=False, help_parser=yuio.rst.RstParser()
        )
        ns = parser.parse(["b"])
        assert ns["action"] == "build"  # Should resolve to canonical name

    def test_nested_optional_subcommands(self):
        inner = make_command(name="inner")
        outer = make_command(
            name="outer",
            subcommands={"inner": inner},
            subcommand_required=False,  # Inner is optional
            dest="inner_cmd",
            ns_dest="inner_ns",
        )
        command = make_command(
            subcommands={"outer": outer},
            subcommand_required=False,  # Outer is also optional
            dest="outer_cmd",
            ns_dest="outer_ns",
        )

        parser = yuio.cli.CliParser(
            command, allow_abbrev=False, help_parser=yuio.rst.RstParser()
        )
        # No subcommand
        ns = parser.parse([])
        assert "outer_cmd" not in ns

        # Just outer
        parser = yuio.cli.CliParser(
            command, allow_abbrev=False, help_parser=yuio.rst.RstParser()
        )
        ns = parser.parse(["outer"])
        assert ns["outer_cmd"] == "outer"
        assert "inner_cmd" not in ns["outer_ns"]

        # Both outer and inner
        parser = yuio.cli.CliParser(
            command, allow_abbrev=False, help_parser=yuio.rst.RstParser()
        )
        ns = parser.parse(["outer", "inner"])
        assert ns["outer_cmd"] == "outer"
        assert ns["outer_ns"]["inner_cmd"] == "inner"

    def test_required_inner_optional_outer_subcommand(self):
        inner = make_command(name="inner")
        outer = make_command(
            name="outer",
            subcommands={"inner": inner},
            subcommand_required=True,  # Inner is required when outer is used
            dest="inner_cmd",
            ns_dest="inner_ns",
        )
        command = make_command(
            subcommands={"outer": outer},
            subcommand_required=False,  # Outer is optional
            dest="outer_cmd",
            ns_dest="outer_ns",
        )

        parser = yuio.cli.CliParser(
            command, allow_abbrev=False, help_parser=yuio.rst.RstParser()
        )
        # No subcommand - OK since outer is optional
        ns = parser.parse([])
        assert "outer_cmd" not in ns

        # Just outer without inner - should fail
        parser = yuio.cli.CliParser(
            command, allow_abbrev=False, help_parser=yuio.rst.RstParser()
        )
        with pytest.raises(yuio.cli.ArgumentError):
            parser.parse(["outer"])

        # Both outer and inner - OK
        parser = yuio.cli.CliParser(
            command, allow_abbrev=False, help_parser=yuio.rst.RstParser()
        )
        ns = parser.parse(["outer", "inner"])
        assert ns["outer_cmd"] == "outer"
        assert ns["outer_ns"]["inner_cmd"] == "inner"


class TestSubcommandEdgeCases:
    def test_subcommand_with_same_name_as_flag_value(self):
        flag_opt = yuio.cli.ParseOneOption(
            flags=["--mode"],
            parser=yuio.parse.Str(),
            required=False,
            dest="mode",
        )
        subcommand = make_command(name="run")
        command = make_command(
            options=[flag_opt],
            subcommands={"run": subcommand},
            subcommand_required=True,
            dest="cmd",
            ns_dest="cmd_ns",
        )

        parser = yuio.cli.CliParser(
            command, allow_abbrev=False, help_parser=yuio.rst.RstParser()
        )
        # --mode takes "fast" as argument, "run" is subcommand
        ns = parser.parse(["--mode", "fast", "run"])
        assert ns["mode"] == "fast"
        assert ns["cmd"] == "run"

    def test_subcommand_with_positional_before_it(self):
        pos_opt = yuio.cli.ParseOneOption(
            flags=yuio.POSITIONAL,
            parser=yuio.parse.Str(),
            required=False,
            dest="config",
        )
        subcommand = make_command(name="run")
        command = make_command(
            options=[pos_opt],
            subcommands={"run": subcommand},
            subcommand_required=True,
            dest="cmd",
            ns_dest="cmd_ns",
        )

        parser = yuio.cli.CliParser(
            command, allow_abbrev=False, help_parser=yuio.rst.RstParser()
        )
        ns = parser.parse(["config.yaml", "run"])
        assert ns["config"] == "config.yaml"
        assert ns["cmd"] == "run"

    def test_double_dash_before_subcommand(self):
        flag_opt = yuio.cli.StoreTrueOption(
            flags=["--flag"],
            required=False,
            dest="flag",
        )
        subcommand = make_command(name="--weird-name")
        # This is a weird edge case - subcommand name starts with --
        command = make_command(
            options=[flag_opt],
            subcommands={"--weird-name": subcommand},
            subcommand_required=True,
            dest="cmd",
            ns_dest="cmd_ns",
        )

        parser = yuio.cli.CliParser(
            command, allow_abbrev=False, help_parser=yuio.rst.RstParser()
        )
        # Using -- to force "--weird-name" to be treated as positional/subcommand
        ns = parser.parse(["--", "--weird-name"])
        assert ns["cmd"] == "--weird-name"


class TestMalformedFlags:
    @pytest.mark.parametrize(
        ("flag", "expected"),
        [
            ("-a", True),
            ("-Z", True),
            ("-0", True),
            ("--verbose", False),
            ("--my-flag", False),
        ],
    )
    def test_is_short_valid_flags(self, flag, expected):
        yuio.cli._check_flag(flag)
        assert yuio.cli._is_short(flag) is expected

    @pytest.mark.parametrize(
        ("flag", "match"),
        [
            ("noflag", "should start with"),
            ("-", "too short"),
            ("-!", "invalid short flag"),
            ("--", "invalid short flag"),
            ("--flag!", "invalid long flag"),
        ],
    )
    def test_is_short_invalid_flags(self, flag, match):
        with pytest.raises(TypeError, match=match):
            yuio.cli._check_flag(flag)


class TestConfigNamespace:
    def test_config_namespace_basic(self):
        class TestConfig(yuio.config.Config):
            name: str = ""
            count: int = 0
            knonw: int

        config = TestConfig()  # type: ignore
        ns = yuio.cli.ConfigNamespace(config)
        assert ns.config is config
        assert "name" not in ns
        assert "count" not in ns
        ns["name"] = "test"
        ns["count"] = 42
        assert config.name == "test"
        assert config.count == 42
        assert ns["name"] == "test"
        assert "name" in ns
        assert "known" not in ns
        assert "unknown" not in ns

    def test_config_namespace_nested(self):
        class InnerConfig(yuio.config.Config):
            count: int = 0

        class TestConfig(yuio.config.Config):
            name: str = ""
            inner: InnerConfig

        config = TestConfig()  # type: ignore
        ns = yuio.cli.ConfigNamespace(config)
        assert ns.config is config
        assert "inner.count" not in ns
        assert "inner.unknown" not in ns
        ns["inner.count"] = 42
        assert config.inner.count == 42
        assert ns["inner.count"] == 42
        assert "inner.count" in ns
        assert "inner.unknown" not in ns


class TestHelperFunctions:
    @pytest.mark.parametrize(
        ("input", "expected"),
        [
            ("simple", "simple"),
            ("with spaces", "'with spaces'"),
            ("with\0spaces", "'with spaces'"),
            ("", "''"),
            ("it's", "'it'\"'\"'s'"),
        ],
    )
    def test_quote(self, input, expected):
        assert yuio.cli._quote(input) == expected


class TestMetavarNodes:
    AB = yuio.desc.Tuple((yuio.desc.Metavar("<a>"), yuio.desc.Metavar("<b>")), " ")
    INTS = yuio.desc.List(yuio.desc.Metavar("<int>"), None)

    @pytest.mark.parametrize(
        ("metavar", "n", "expected"),
        [
            (yuio.desc.Metavar("<n>"), 0, yuio.desc.Metavar("<n>")),
            (yuio.desc.Text(""), 0, yuio.desc.Metavar("<argument>")),
            ((), 0, yuio.desc.Metavar("<argument>")),
            (AB.items, 1, yuio.desc.Metavar("<b>")),
            (AB.items, 5, yuio.desc.Metavar("<b>")),
            (AB, 1, AB),
            (INTS, 0, INTS),
        ],
    )
    def test_nth_metavar_indexes_and_clamps(self, metavar, n, expected):
        opt = int_option()
        opt.metavar = metavar
        assert opt.nth_metavar(n) == expected

    @pytest.mark.parametrize(
        ("parser", "expected"),
        [
            (yuio.parse.List(yuio.parse.Int()), " [<int> ...]"),
            (
                yuio.parse.LenBound(
                    yuio.parse.List(yuio.parse.Int()),
                    lower_inclusive=3,
                    upper_inclusive=3,
                ),
                " <int> <int> <int>",
            ),
            (
                yuio.parse.LenBound(
                    yuio.parse.List(yuio.parse.Int()),
                    lower_inclusive=1,
                    upper_inclusive=1,
                ),
                " <int>",
            ),
            (
                yuio.parse.LenBound(
                    yuio.parse.List(
                        yuio.parse.Tuple(
                            yuio.parse.Int(), yuio.parse.Str(), delimiter=":"
                        )
                    ),
                    lower_inclusive=2,
                    upper_inclusive=2,
                ),
                " <int>:<str> <int>:<str>",
            ),
            (yuio.parse.Tuple(yuio.parse.Int(), yuio.parse.Str()), " <int> <str>"),
        ],
    )
    def test_many_valued_option_names_its_arguments(self, parser, expected):
        opt = yuio.cli.ParseManyOption(flags=["--x"], dest="x", parser=parser)
        ctx = yuio.string.ReprContext.make_dummy()
        assert str(opt.format_metavar(ctx)) == expected

    def test_tuple_parser_names_each_argument(self):
        opt = yuio.cli.ParseManyOption(
            flags=["--pair"],
            dest="pair",
            parser=yuio.parse.Tuple(yuio.parse.Int(), yuio.parse.Str()),
        )
        assert opt.nth_metavar(0) == yuio.desc.Metavar("<int>", discardable=True)
        assert opt.nth_metavar(1) == yuio.desc.Metavar("<str>", discardable=True)

    METAVAR_C = yuio.color.Color.FORE_RED
    PUNCT_C = yuio.color.Color.FORE_CYAN
    STR_C = yuio.color.Color.FORE_GREEN
    VALUE_C = yuio.color.Color.FORE_BLUE

    @pytest.fixture
    def ctx(self) -> yuio.string.ReprContext:
        theme = yuio.theme.Theme()
        theme.add_rule("hl[syntax=sh-usage] metavar", self.METAVAR_C)
        theme.add_rule("hl[syntax=sh-usage] punct", self.PUNCT_C)
        theme.add_rule("hl[syntax=sh-usage] str", self.STR_C)
        theme.add_rule("hl[syntax=sh-usage] value", self.VALUE_C)
        return yuio.string.ReprContext.make_dummy(theme=theme)

    def test_a_string_description_from_an_old_parser_still_renders(self, ctx):
        class OldStr(yuio.parse.Str):
            def describe(self):  # type: ignore[override]
                return "<thing>"

        class OldList(yuio.parse.List[str]):
            def describe(self):  # type: ignore[override]
                return "<things>"

        one = yuio.cli.ParseOneOption(flags=["--x"], dest="x", parser=OldStr())
        assert str(one.format_metavar(ctx)) == " <thing>"
        many = yuio.cli.ParseManyOption(
            flags=["--xs"], dest="xs", parser=OldList(yuio.parse.Str())
        )
        assert str(many.format_metavar(ctx)) == " [<things> ...]"
        assert many.format_alias_flags(ctx, all=True)

    def test_argument_errors_name_the_metavar(self):
        with pytest.raises(yuio.cli.ArgumentError) as excinfo:
            parse_args([int_option(yuio.POSITIONAL, required=True)], [])
        assert "Missing required positional <int>" in str(excinfo.value)

        pair = yuio.cli.ParseManyOption(
            flags=yuio.POSITIONAL,
            dest="pair",
            parser=yuio.parse.Tuple(yuio.parse.Int(), yuio.parse.Str()),
        )
        with pytest.raises(yuio.cli.ArgumentError) as excinfo:
            parse_args([pair], ["1"])
        assert "Missing required positional <str>" in str(excinfo.value)

    def test_a_wide_metavar_is_capped_in_help(self, ctx):
        values = tuple(f"value-{i:02}" for i in range(20))
        opt = yuio.cli.ParseOneOption(
            flags=["--x"],
            dest="x",
            parser=yuio.parse.OneOf(yuio.parse.Str(), values),
        )
        text = str(opt.format_metavar(ctx))
        assert text.endswith("|…}")
        assert yuio.string.line_width(text) <= 51

    def test_a_free_form_metavar_renders_as_one_value_token(self, ctx):
        opt = int_option()
        opt.metavar = yuio.desc.Desc.of("<a> <b>")
        parts = list(opt.format_metavar(ctx))
        assert parts == [
            self.PUNCT_C,
            " ",
            yuio.string.NO_WRAP_START,
            self.VALUE_C,
            "<a> <b>",
            yuio.string.NO_WRAP_END,
        ]

    def test_help_all_alias_renders_the_value_as_a_colorized_node(self, ctx):
        opt = yuio.cli.ParseManyOption(
            flags=["--xs"],
            dest="xs",
            parser=yuio.parse.List(yuio.parse.Int(), delimiter=","),
        )
        aliases = opt.format_alias_flags(ctx, all=True)
        assert aliases
        alias = aliases[-1]
        assert isinstance(alias, tuple)
        parts = list(alias[0])
        assert parts[parts.index("'") :] == [
            "'",
            yuio.string.NO_WRAP_START,
            self.METAVAR_C,
            "<int>",
            yuio.string.NO_WRAP_END,
            self.PUNCT_C,
            "[",
            self.VALUE_C,
            ",",
            self.PUNCT_C,
            "...]",
            self.STR_C,
            "'",
        ]
        assert parts[parts.index("'") - 1] == self.STR_C

    def test_many_valued_option_stores_a_node(self):
        opt = yuio.cli.ParseManyOption(
            flags=["--xs"],
            dest="xs",
            parser=yuio.parse.WithMeta(yuio.parse.List(yuio.parse.Int()), desc="xs"),
        )
        assert opt.nth_metavar(0) == yuio.desc.Text("xs")

    @pytest.mark.parametrize(
        ("parser", "expected"),
        [
            (
                yuio.parse.List(yuio.parse.Int()),
                yuio.desc.Metavar("<int>", discardable=True),
            ),
            (
                yuio.parse.Dict(yuio.parse.Str(), yuio.parse.Int()),
                yuio.desc.Tuple(
                    (
                        yuio.desc.Metavar("<str>", discardable=True),
                        yuio.desc.Metavar("<int>", discardable=True),
                    ),
                    ":",
                ),
            ),
        ],
    )
    def test_collect_option_stores_one_element(self, parser, expected):
        opt = yuio.cli.CollectOption(flags=["--f"], dest="f", parser=parser)
        assert opt.nth_metavar(0) == expected


def _color_before(parts, needle):
    return next(
        p
        for p in reversed(parts[: parts.index(needle)])
        if isinstance(p, yuio.color.Color)
    )


class TestErrorTags:
    @pytest.mark.parametrize("kind", list(terminal_kinds()))
    def test_a_flag_in_an_error_keeps_its_color(self, kind):
        support, palette = terminal_kinds()[kind]
        theme = yuio.theme.DefaultTheme()
        ctx = yuio.string.ReprContext.make_dummy(
            theme=theme, color_support=support, palette=palette
        )
        error = yuio.cli.ArgumentError("Unknown flag <c flag>%s</c>", "--x")
        drawn = _color_before(list(ctx.str(error.to_colorable())), "--x")
        # The message's failure and error colors, then the flag.
        assert drawn == ctx.theme.resolve_color("heading_color error_color flag")

    @pytest.mark.parametrize(
        ("options", "args", "flag"),
        [
            pytest.param(
                [int_option(["--num"], "num")], ["--num", "x"], "--num", id="bad-value"
            ),
            pytest.param(
                [str_option(["--req"], "req", required=True)], [], "--req", id="missing"
            ),
        ],
    )
    def test_a_parsing_error_names_its_flag_in_the_flag_color(
        self, options, args, flag
    ):
        ctx = yuio.string.ReprContext.make_dummy(
            theme=yuio.theme.DefaultTheme(),
            color_support=yuio.term.ColorSupport.ANSI_TRUE,
        )
        with pytest.raises(yuio.cli.ArgumentError) as error:
            parse_args(options, args)
        parts = list(ctx.str(error.value.to_colorable()))
        # The message names the flag after the echoed command line does.
        last = len(parts) - 1 - parts[::-1].index(flag)
        assert parts[last - 1] == ctx.theme.resolve_color(
            "heading_color error_color flag"
        )

    @pytest.mark.parametrize(
        ("theme_type", "names"),
        [
            (yuio.theme.DefaultTheme, "heading_color error_color primary_color bold"),
            (_TestTheme, "bold red"),
        ],
    )
    def test_a_metavar_in_an_error_keeps_its_color_with_no_tag(self, theme_type, names):
        ctx = yuio.string.ReprContext.make_dummy(theme=theme_type())
        node = yuio.cli._CappedMetavar(yuio.desc.Metavar("<int>"))
        error = yuio.cli.ArgumentError("Missing required positional %s", node)
        assert _color_before(
            list(ctx.str(error.to_colorable())), "<int>"
        ) == ctx.theme.resolve_color(names)

    def test_listed_missing_positionals_are_not_drawn_as_code(self):
        ctx = yuio.string.ReprContext.make_dummy(theme=_TestTheme())
        pair = yuio.cli.ParseManyOption(
            flags=yuio.POSITIONAL,
            dest="pair",
            parser=yuio.parse.Tuple(
                yuio.parse.Int(), yuio.parse.Str(), yuio.parse.Int()
            ),
        )
        with pytest.raises(yuio.cli.ArgumentError) as error:
            parse_args([pair], ["1"])
        parts = list(ctx.str(error.value.to_colorable()))
        assert _color_before(parts, "<str>") == ctx.theme.resolve_color("bold red")

    def test_no_tag_in_the_package_names_a_color_path(self):
        root = pathlib.Path(yuio.__file__).parent
        pattern = re.compile(r"<c [^>]*[/:@][^>]*>")
        hits = [
            f"{path.relative_to(root)}: {tag}"
            for path in root.rglob("*.py")
            if "_dist" not in path.parts
            for tag in pattern.findall(path.read_text(encoding="utf-8"))
        ]
        assert hits == []

    @pytest.mark.parametrize(
        ("theme_type", "words", "note"),
        [
            (yuio.theme.DefaultTheme, ["Count", "one"], yuio.color.Color.FORE_GREEN),
            # Under the test theme, the note and the help tail have no color
            # of their own.
            (_TestTheme, ["Count", "one", "Default:"], yuio.color.Color.NONE),
        ],
    )
    def test_the_help_note_keeps_its_color_in_a_colored_message(
        self, theme_type, words, note
    ):
        ctx = yuio.string.ReprContext.make_dummy(
            theme=theme_type(), color_support=yuio.term.ColorSupport.ANSI_TRUE
        )
        option = int_option(help="Count of things.\n\n-   one", default=1)
        usage = yuio.cli._ShortUsageFormatter(yuio.rst.RstParser(), None, option)
        tint = yuio.color.Color.FORE_CYAN
        with ctx.scope(tint):
            parts = list(ctx.str(yuio.string.InScope(usage, "cli-error")))
        for word in words:
            assert _color_before(parts, word) == tint | note, word


_C = yuio.color.Color
_N, _MUTED, _NONE = _C.FORE_NORMAL, _C.FORE_NORMAL_DIM, _C.NONE
_GREEN, _CYAN, _RED = _C.FORE_GREEN, _C.FORE_CYAN, _C.FORE_RED
_B, _D, _U = _C.STYLE_BOLD, _C.STYLE_DIM, _C.STYLE_UNDERLINE


def _code(color: yuio.color.Color) -> str:
    return color.as_code(yuio.color.ColorSupport.ANSI_TRUE)


def _sample_command():
    count = int_option(["-c", "--count", "--number"], default=5, help="How many.")
    file = str_option(yuio.POSITIONAL, dest="file", help="Input file.")
    return make_command(
        "prog", options=[count, file], subcommands={"sub": make_command("sub")}
    )


def _help_screen(ctx):
    formatter = yuio.cli._HelpFormatter(yuio.rst.RstParser())
    formatter.add_command("prog", _sample_command(), [])
    return ctx.str(formatter)


def _help_screen_with_hidden_options(ctx):
    formatter = yuio.cli._HelpFormatter(yuio.rst.RstParser())
    formatter.add_command("prog", _sample_command(), [str_option(["--global"])])
    return ctx.str(formatter)


def _argument_error(ctx, command, args, *, allow_abbrev=False):
    parser = yuio.cli.CliParser(
        command, allow_abbrev=allow_abbrev, help_parser=yuio.rst.RstParser()
    )
    with pytest.raises(yuio.cli.ArgumentError) as excinfo:
        parser.parse(args)
    return ctx.str(excinfo.value)


def _mutex_command(*, required):
    group = yuio.cli.MutuallyExclusiveGroup(required=required)
    return make_command(
        "prog",
        options=[
            str_option(["--alpha"], dest="a", mutex_group=group),
            str_option(["--beta"], dest="b", mutex_group=group),
        ],
    )


class TestDefaultColors:
    @pytest.mark.parametrize(
        ("needle", "nth", "color"),
        [
            ("Usage:", 0, _GREEN | _B),
            ("prog", 0, _N | _B | _U),
            ("[", 0, _MUTED),
            ("-c", 0, _CYAN),
            ("<int>", 0, _N | _B),
            ("<subcommand>", 0, _N | _B),
            ("...", 0, _N | _B),
            ("Arguments:", 0, _GREEN | _B),
            ("<str>", 1, _N | _B),
            ("Input file.", 0, _NONE),
            ("sub\n", 0, _CYAN),
            ("Options:", 0, _GREEN | _B),
            ("-c", 1, _CYAN),
            (", ", 0, _MUTED),
            ("<int>", 1, _N | _B),
            ("Alias: ", 0, _N | _D),
            ("--number", 0, _CYAN | _D),
            ("Default: ", 0, _N | _D),
            ("5.", 0, _N | _B | _D),
        ],
    )
    def test_help_screen(self, needle, nth, color):
        assert color_at(_help_screen(colored_ctx()), needle, nth) == _code(color)

    @pytest.mark.parametrize(
        ("needle", "nth", "color"),
        [
            ("$ ", 0, _MUTED),
            ("--count", 0, _CYAN),
            ("x f", 0, _RED | _B),
            ("~", 0, _RED | _B),
            ("Error in flag", 0, _RED | _B),
            ("--count", 1, _CYAN | _B),
            ("<int>", 0, _N | _B),
            ("Can't parse", 0, _RED),
            ("'x'", 0, _RED | _B),
            ("Help: ", 0, _GREEN | _B),
            ("--count", 2, _CYAN),
            (", ", 1, _MUTED),
            ("<int>", 1, _N | _B),
            ("How many.", 0, _GREEN),
            ("Alias: ", 0, _N | _D),
            ("--number", 0, _CYAN | _D),
            ("5.", 0, _N | _B | _D),
        ],
    )
    def test_argument_error(self, needle, nth, color):
        text = _argument_error(colored_ctx(), _sample_command(), ["--count", "x", "f"])
        assert color_at(text, needle, nth) == _code(color)

    def test_the_note_on_hidden_global_options_is_muted(self):
        text = _help_screen_with_hidden_options(colored_ctx())
        assert color_at(text, "+1 global option,") == _code(_MUTED)

    def test_candidates_look_like_the_unknown_flag(self):
        command = make_command(
            "prog",
            options=[
                int_option(["--count"], dest="a"),
                int_option(["--counter"], dest="b"),
            ],
        )
        text = _argument_error(colored_ctx(), command, ["--cou"], allow_abbrev=True)
        assert color_at(text, "--cou", 1) == _code(_CYAN | _B)
        assert color_at(text, "--counter") == _code(_CYAN | _B)
        assert color_at(text, " or ") == _code(_RED | _B)

    def test_missing_positionals_look_like_metavars(self):
        pair = yuio.cli.ParseManyOption(
            flags=yuio.POSITIONAL,
            dest="pair",
            parser=yuio.parse.Tuple(
                yuio.parse.Int(), yuio.parse.Str(), yuio.parse.Int()
            ),
        )
        text = _argument_error(
            colored_ctx(), make_command("prog", options=[pair]), ["1"]
        )
        assert color_at(text, "Missing") == _code(_RED | _B)
        assert color_at(text, "<str>") == _code(_N | _B)

    @pytest.mark.parametrize(
        "make_option",
        [
            lambda: int_option(["--level"], dest="level", default_desc="three"),
            lambda: bool_option(default_desc="three"),
            lambda: yuio.cli.CountOption(
                flags=["-q"], dest="quiet", default_desc="three"
            ),
        ],
        ids=["parser", "bool", "count"],
    )
    def test_a_described_default_is_drawn_as_code(self, make_option):
        formatter = yuio.cli._HelpFormatter(yuio.rst.RstParser())
        formatter.add_command("prog", make_command("prog", options=[make_option()]), [])
        assert color_at(colored_ctx().str(formatter), "three.") == _code(_N | _B | _D)

    @pytest.mark.parametrize(
        ("make_command_", "args", "needle", "nth", "color"),
        [
            (
                lambda: make_command("prog", options=[yuio.cli.HelpOption()]),
                ["--help=foo"],
                "all",
                0,
                _CYAN,
            ),
            (
                lambda: make_command("prog", subcommands={"sub": make_command("sub")}),
                ["zzz"],
                "sub",
                2,
                _CYAN,
            ),
            (lambda: _mutex_command(required=True), [], "--alpha", 0, _CYAN | _B),
        ],
        ids=["help-scope", "subcommand", "mutex"],
    )
    def test_listed_values_look_like_flags(
        self, make_command_, args, needle, nth, color
    ):
        text = _argument_error(colored_ctx(), make_command_(), args)
        assert color_at(text, needle, nth) == _code(color)


class _ErrorTheme(yuio.theme.Theme):
    rules = {
        "cli-error msg[tag=failure]": yuio.color.Color.FORE_YELLOW
        | yuio.color.Color.STYLE_BOLD,
        "cli-error msg[tag=error]": yuio.color.Color.FORE_RED,
        "cli-error echo > marker": yuio.color.Color.FORE_BLUE,
        "cli-error help": yuio.color.Color.FORE_GREEN,
        "cli-error help heading": yuio.color.Color.FORE_MAGENTA,
        "cli-error help hl flag": yuio.color.Color.FORE_CYAN,
    }


class TestErrorScopes:
    def test_an_error_with_a_location_opens_its_parts(self):
        text = _argument_error(
            colored_ctx(_ErrorTheme()), _sample_command(), ["--count", "x", "f"]
        )
        assert color_at(text, "$ ") == _code(_C.FORE_BLUE)
        assert color_at(text, "Error in flag") == _code(_C.FORE_YELLOW | _B)
        assert color_at(text, "Can't parse") == _code(_C.FORE_RED)
        assert color_at(text, "Help: ") == _code(_C.FORE_MAGENTA)
        assert color_at(text, "--count", 2) == _code(_C.FORE_CYAN)
        assert color_at(text, "How many.") == _code(_C.FORE_GREEN)

    def test_a_message_without_a_location_sits_inside_failure(self):
        command = make_command("prog", options=[int_option(["--count"])])
        text = _argument_error(colored_ctx(_ErrorTheme()), command, ["--x"])
        assert color_at(text, "Unknown flag") == _code(_C.FORE_RED | _B)

    def test_an_error_in_a_positional_names_it(self):
        command = make_command(
            "prog",
            options=[
                yuio.cli.ParseOneOption(
                    flags=yuio.POSITIONAL,
                    parser=yuio.parse.WithMeta(yuio.parse.Int(), desc=f"<{name}>"),
                    dest=name,
                )
                for name in ("src", "dst")
            ],
        )
        text = _argument_error(colored_ctx(_ErrorTheme()), command, ["1", "x"])
        assert "Error in <dst>:\n  Can't parse 'x' as int" in str(text)
        assert color_at(text, "Error in") == _code(_C.FORE_YELLOW | _B)
        assert color_at(text, "Can't parse") == _code(_C.FORE_RED)

    def test_an_error_in_a_subcommand_points_at_its_name(self):
        text = _argument_error(colored_ctx(), _sample_command(), ["f", "nope"])
        assert str(text).splitlines() == [
            "$ prog f nope",
            "         ~~~~",
            "Error in <subcommand>:",
            "  Unknown subcommand nope, can be sub",
        ]

    def test_an_unexpected_positional_has_no_heading(self):
        text = _argument_error(colored_ctx(), make_command("prog"), ["x"])
        assert "Unexpected positional" in str(text)
        assert "Error in" not in str(text)

    @pytest.mark.parametrize(
        ("flag", "metavar", "path", "heading"),
        [
            (None, None, "a", "Error in $.a:"),
            (None, "<x>", "a", "Error in <x>, in $.a:"),
            ("--x", "<x>", "a", "Error in flag --x, in <x>, in $.a:"),
        ],
        ids=["path", "argument-and-path", "all"],
    )
    def test_the_heading_lists_every_known_place(self, flag, metavar, path, heading):
        error = yuio.cli.ArgumentError(
            "bad value",
            flag=flag and yuio.cli.Flag(flag, 0),
            arguments=metavar
            and yuio.cli.Argument(
                "v",
                index=0,
                pos=0,
                metavar=yuio.desc.Text(metavar),
                flag=None,
            ),
            path=[(path, None)],
        )
        assert str(colored_ctx().str(error)).splitlines() == [heading, "  bad value"]

    def test_the_place_inside_a_value_draws_as_a_flag(self):
        class FlagTheme(yuio.theme.Theme):
            rules = {"cli-error msg[tag=failure] > flag": yuio.color.Color.FORE_CYAN}

        error = yuio.cli.ArgumentError(
            "bad value", flag=yuio.cli.Flag("--x", 0), path=[("a", None)]
        )
        text = colored_ctx(FlagTheme()).str(error)
        assert str(text).splitlines()[0] == "Error in flag --x, in $.a:"
        assert color_at(text, "$.a") == _code(_C.FORE_CYAN)


class _HelpTheme(yuio.theme.Theme):
    rules = {
        "cli-help heading": yuio.color.Color.FORE_RED,
        "cli-help usage hl flag": yuio.color.Color.FORE_BLUE,
        "cli-help row hl flag": yuio.color.Color.FORE_MAGENTA,
        "cli-help row paragraph": yuio.color.Color.FORE_GREEN,
        "cli-help tail": yuio.color.Color.STYLE_DIM,
        "cli-help tail code": yuio.color.Color.FORE_YELLOW,
        # Last, so it would win the tie with `cli-help heading` if it matched.
        "heading[level=1]": [yuio.color.Color.FORE_CYAN, yuio.theme.MARKER("# ")],
    }


class TestHelpScopes:
    def test_help_screen_parts_take_their_rules(self):
        text = _help_screen(colored_ctx(_HelpTheme()))
        assert "Options:" in str(text).splitlines()
        assert color_at(text, "Usage:") == _code(_C.FORE_RED)
        assert color_at(text, "Options:") == _code(_C.FORE_RED)
        assert color_at(text, "-c", 0) == _code(_C.FORE_BLUE)
        assert color_at(text, "-c", 1) == _code(_C.FORE_MAGENTA)
        assert color_at(text, "How many.") == _code(_C.FORE_GREEN)
        assert color_at(text, "Alias: ") == _code(_D)
        assert color_at(text, "5.") == _code(_C.FORE_YELLOW | _D)

    @pytest.mark.parametrize("is_unicode", [True, False])
    def test_heading_and_level_markers_do_not_reach_help_sections(self, is_unicode):
        class MarkerTheme(yuio.theme.DefaultTheme):
            # After `cli-help heading`, so a rule that tied with it would win.
            rules = {
                "heading": yuio.theme.MARKER("## "),
                "heading[level=1]": yuio.theme.MARKER("# "),
            }

        ctx = yuio.string.ReprContext.make_dummy(
            theme=MarkerTheme(), is_unicode=is_unicode
        )
        lines = str(_help_screen(ctx)).splitlines()
        assert "Options:" in lines
        assert "Arguments:" in lines

    def test_an_uncolored_metavar_override_takes_the_usage_color(self):
        class Plain(yuio.cli.ParseOneOption[int]):
            def format_metavar(self, ctx, /):
                return yuio.string.ColorizedString(" <n>")

        class UsageTheme(yuio.theme.Theme):
            rules = {"cli-help usage hl": yuio.color.Color.FORE_BLUE}

        option = Plain(flags=["--n"], dest="n", parser=yuio.parse.Int(), required=True)
        formatter = yuio.cli._HelpFormatter(yuio.rst.RstParser())
        formatter.add_command("prog", make_command("prog", options=[option]), [])
        text = colored_ctx(UsageTheme()).str(formatter)
        assert color_at(text, " <n>") == _code(_C.FORE_BLUE)

    @pytest.mark.parametrize(
        "needle", ["Input file.", "Runs the sub command.", "Advanced options."]
    )
    def test_every_kind_of_row_opens_row(self, needle):
        class RowTheme(yuio.theme.Theme):
            rules = {"cli-help row paragraph": yuio.color.Color.FORE_GREEN}

        group = yuio.cli.HelpGroup("Advanced", help="Advanced options.", collapse=True)
        sub = make_command("sub")
        sub.help = "Runs the sub command."
        command = make_command(
            "prog",
            options=[
                str_option(yuio.POSITIONAL, dest="file", help="Input file."),
                str_option(["--deep"], dest="deep", help_group=group),
            ],
            subcommands={"sub": sub},
        )
        formatter = yuio.cli._HelpFormatter(yuio.rst.RstParser())
        formatter.add_command("prog", command, [])
        text = colored_ctx(RowTheme()).str(formatter)
        assert color_at(text, needle) == _code(_C.FORE_GREEN)

    @pytest.mark.parametrize(
        ("rule", "needle", "nth"),
        [
            ("usage > hl > metavar", "<int>", 0),
            ("usage > hl > metavar", "<subcommand>", 0),
            ("row > hl > metavar", "<str>", 1),
            ("row > hl > metavar", "<int>", 1),
            ("tail > hl > metavar", "<int>", 2),
            ("tail > hl > value", "true", 0),
        ],
    )
    def test_a_metavar_draws_directly_inside_the_usage_scope(self, rule, needle, nth):
        class ChildTheme(yuio.theme.Theme):
            rules = {rule: yuio.color.Color.FORE_RED}

        xs = yuio.cli.ParseManyOption(
            flags=["--xs"],
            dest="xs",
            parser=yuio.parse.List(yuio.parse.Int(), delimiter=","),
            help="Numbers.",
        )
        file = str_option(yuio.POSITIONAL, dest="file", help="Input file.")
        command = make_command(
            "prog",
            options=[file, xs, bool_option(help="Talk more.")],
            subcommands={"sub": make_command("sub")},
        )
        formatter = yuio.cli._HelpFormatter(yuio.rst.RstParser(), all=True)
        formatter.add_command("prog", command, [])
        text = colored_ctx(ChildTheme()).str(formatter)
        assert color_at(text, needle, nth) == _code(_C.FORE_RED)

    def test_a_usage_text_is_highlighted_with_the_program_name(self):
        command = make_command("prog", options=[int_option(["--n"], dest="n")])
        command.usage = "%(prog)s [--n N]"
        formatter = yuio.cli._HelpFormatter(yuio.rst.RstParser())
        formatter.add_command("prog", command, [])

        class UsageTheme(yuio.theme.Theme):
            rules = {
                "cli-help usage > hl[syntax=sh-usage] > flag": yuio.color.Color.FORE_RED
            }

        text = colored_ctx(UsageTheme()).str(formatter)
        assert str(text).splitlines()[0] == "Usage: prog [--n N]"
        assert color_at(text, "--n") == _code(_C.FORE_RED)

    @pytest.mark.parametrize(
        ("required", "usage"),
        [
            (True, "Usage: prog (--alpha <str>|--beta <str>)"),
            (False, "Usage: prog [--alpha <str>|--beta <str>]"),
        ],
    )
    def test_a_mutex_group_in_the_usage_line(self, required, usage):
        class UsageTheme(yuio.theme.Theme):
            rules = {
                "cli-help usage > hl > punct": yuio.color.Color.FORE_BLUE,
                "cli-help usage > hl > flag": yuio.color.Color.FORE_RED,
            }

        formatter = yuio.cli._HelpFormatter(yuio.rst.RstParser())
        formatter.add_command("prog", _mutex_command(required=required), [])
        text = colored_ctx(UsageTheme()).str(formatter)
        assert str(text).splitlines()[0] == usage
        for punct in (usage[len("Usage: prog ")], "|", usage[-1]):
            assert color_at(text, punct) == _code(_C.FORE_BLUE)
        for flag in ("--alpha", "--beta"):
            assert color_at(text, flag) == _code(_C.FORE_RED)

    def test_uncolored_usage_in_a_mutex_group_takes_the_usage_color(self):
        class Plain(yuio.cli.ParseOneOption[str]):
            def format_metavar(self, ctx, /):
                return yuio.string.ColorizedString(" <s>")

        class UsageTheme(yuio.theme.Theme):
            rules = {"cli-help usage hl": yuio.color.Color.FORE_BLUE}

        option = Plain(
            flags=["--s"],
            dest="s",
            parser=yuio.parse.Str(),
            mutex_group=yuio.cli.MutuallyExclusiveGroup(),
        )
        formatter = yuio.cli._HelpFormatter(yuio.rst.RstParser())
        formatter.add_command("prog", make_command("prog", options=[option]), [])
        text = colored_ctx(UsageTheme()).str(formatter)
        assert color_at(text, " <s>") == _code(_C.FORE_BLUE)

    def test_the_note_on_hidden_global_options_draws_in_more(self):
        class MoreTheme(yuio.theme.Theme):
            rules = {"cli-help > doc > more": yuio.color.Color.FORE_RED}

        text = _help_screen_with_hidden_options(colored_ctx(MoreTheme()))
        assert color_at(text, "+1 global option,") == _code(_C.FORE_RED)

    def test_a_heading_marker_is_drawn_before_each_section(self):
        class MarkerTheme(yuio.theme.Theme):
            rules = {"cli-help heading": yuio.theme.MARKER("> ")}

        lines = str(_help_screen(colored_ctx(MarkerTheme()))).splitlines()
        assert "> Options:" in lines
        assert "> Arguments:" in lines


class _HookTheme(yuio.theme.Theme):
    rules = {
        "hl[syntax=sh-usage] flag": yuio.color.Color.FORE_MAGENTA,
        "hl[syntax=sh-usage] punct": yuio.color.Color.FORE_BLUE,
    }


class TestHookScopes:
    # Hooks called with no scope open read their tokens under the
    # `hl[syntax=sh-usage]` they open.
    FLAG = _code(yuio.color.Color.FORE_MAGENTA)
    PUNCT = _code(yuio.color.Color.FORE_BLUE)

    def test_an_alias_flag(self):
        option = int_option(["-c", "--count", "--number"])
        (alias,) = option.format_alias_flags(colored_ctx(_HookTheme()))
        assert isinstance(alias, yuio.string.ColorizedString)
        assert color_at(alias, "--number") == self.FLAG

    def test_a_bool_alias(self):
        option = bool_option(["--verbose", "--loud"], ["--no-verbose"])
        aliases = option.format_alias_flags(colored_ctx(_HookTheme()))
        assert aliases
        (alias,) = aliases
        assert isinstance(alias, yuio.string.ColorizedString)
        assert str(alias) == "--loud"
        assert color_at(alias, "--loud") == self.FLAG

    def test_a_bool_alias_with_a_value(self):
        aliases = bool_option().format_alias_flags(colored_ctx(_HookTheme()), all=True)
        assert aliases
        alias = aliases[-1]
        assert isinstance(alias, yuio.string.ColorizedString)
        assert color_at(alias, "--verbose=") == self.FLAG
        assert color_at(alias, "=") == self.PUNCT

    def test_a_delimited_alias(self):
        option = yuio.cli.ParseManyOption(
            flags=["--xs"],
            dest="xs",
            parser=yuio.parse.List(yuio.parse.Int(), delimiter=","),
        )
        aliases = option.format_alias_flags(colored_ctx(_HookTheme()), all=True)
        assert aliases
        alias = aliases[-1]
        assert isinstance(alias, tuple)
        assert color_at(alias[0], "--xs") == self.FLAG
        assert color_at(alias[0], "=") == self.PUNCT

    def test_a_count_metavar(self):
        option = yuio.cli.CountOption(flags=["-q"], dest="quiet")
        assert color_at(option.format_metavar(colored_ctx(_HookTheme())), "...") == (
            self.FLAG
        )

    @pytest.mark.parametrize(
        "value",
        [
            yuio.cli.Argument("1", 0, 0, yuio.desc.Metavar("<int>"), None),
            yuio.cli._CappedMetavar(yuio.desc.Metavar("<int>")),
        ],
        ids=["argument", "capped"],
    )
    def test_a_metavar_in_an_error_draws_directly_inside_the_usage_scope(self, value):
        class ChildTheme(yuio.theme.Theme):
            rules = {"cli-error > hl > metavar": yuio.color.Color.FORE_RED}

        text = colored_ctx(ChildTheme()).str(yuio.string.InScope(value, "cli-error"))
        assert color_at(text, "<int>") == _code(_C.FORE_RED)

    def test_a_flag_named_in_an_error(self):
        text = colored_ctx(_HookTheme()).str(yuio.cli.Flag("--x", 0))
        assert color_at(text, "--x") == self.FLAG
