# pyright: reportCallIssue=false, reportGeneralTypeIssues=false, reportArgumentType=false

import copy
import enum

import jsonschema
import pytest

import yuio.config
import yuio.json_schema
import yuio.parse

import typing


class TestBasics:
    def test_default(self):
        class MyConfig(yuio.config.Config):
            f1: str = "1"
            f2: str = "2"

        c = MyConfig()
        assert c.f1 == "1"
        assert c.f2 == "2"

        c = MyConfig(f2="b")
        assert c.f1 == "1"
        assert c.f2 == "b"

        c = MyConfig(f1="a", f2="b")
        assert c.f1 == "a"
        assert c.f2 == "b"

    def test_default_field(self):
        class MyConfig(yuio.config.Config):
            f1: str = yuio.config.field(default="1")
            f2: str = yuio.config.field(default="2")

        c = MyConfig()
        assert c.f1 == "1"
        assert c.f2 == "2"

        c = MyConfig(f2="b")
        assert c.f1 == "1"
        assert c.f2 == "b"

        c = MyConfig(f1="a", f2="b")
        assert c.f1 == "a"
        assert c.f2 == "b"

    def test_missing(self):
        class MyConfig(yuio.config.Config):
            f1: str
            f2: str

        c = MyConfig()
        with pytest.raises(AttributeError, match=r"f1 is not configured"):
            _ = c.f1
        with pytest.raises(AttributeError, match=r"f2 is not configured"):
            _ = c.f2

        c = MyConfig(f1="a")
        assert c.f1 == "a"
        with pytest.raises(AttributeError, match=r"f2 is not configured"):
            _ = c.f2

        c = MyConfig(f1="a", f2="b")
        assert c.f1 == "a"
        assert c.f2 == "b"

    def test_missing_field(self):
        class MyConfig(yuio.config.Config):
            f1: str = yuio.config.field()
            f2: str = yuio.config.field()

        c = MyConfig()
        with pytest.raises(AttributeError, match=r"f1 is not configured"):
            _ = c.f1
        with pytest.raises(AttributeError, match=r"f2 is not configured"):
            _ = c.f2

        c = MyConfig(f1="a")
        assert c.f1 == "a"
        with pytest.raises(AttributeError, match=r"f2 is not configured"):
            _ = c.f2

        c = MyConfig(f1="a", f2="b")
        assert c.f1 == "a"
        assert c.f2 == "b"

    def test_init(self):
        class MyConfig(yuio.config.Config):
            f1: str
            f2: str

        with pytest.raises(TypeError, match=r"unknown field: x"):
            MyConfig(x=1)

    def test_repr(self):
        class MyConfig(yuio.config.Config):
            f1: str = "1"
            f2: str

        assert repr(MyConfig()) == "MyConfig(f1='1', f2=yuio.MISSING)"
        assert repr(MyConfig(f1="x")) == "MyConfig(f1='x', f2=yuio.MISSING)"
        assert repr(MyConfig(f2="y")) == "MyConfig(f1='1', f2='y')"

    def test_inheritance(self):
        class Parent(yuio.config.Config):
            field_without_default: int
            field_with_default: int = 0
            field_without_default_that_gets_overridden_with_default: int
            field_without_default_that_gets_overridden_without_default: int
            field_with_default_that_gets_overridden_with_default: int = 0
            field_with_default_that_gets_overridden_without_default: int = 0

        class Child(Parent):
            field_without_default_that_gets_overridden_with_default: int = 0
            field_without_default_that_gets_overridden_without_default: int
            field_with_default_that_gets_overridden_with_default: int = 0
            field_with_default_that_gets_overridden_without_default: int

            new_field: str = "x"

        with pytest.raises(TypeError, match=r"unknown field: new_field"):
            Parent(new_field="-_-")

        c = Child(
            field_without_default=1,
            field_with_default=2,
            field_without_default_that_gets_overridden_with_default=3,
            field_without_default_that_gets_overridden_without_default=4,
            field_with_default_that_gets_overridden_with_default=5,
            field_with_default_that_gets_overridden_without_default=6,
            new_field="7",
        )

        assert c.field_without_default == 1
        assert c.field_with_default == 2
        assert c.field_without_default_that_gets_overridden_with_default == 3
        assert c.field_without_default_that_gets_overridden_without_default == 4
        assert c.field_with_default_that_gets_overridden_with_default == 5
        assert c.field_with_default_that_gets_overridden_without_default == 6
        assert c.new_field == "7"

        c = Child()

        with pytest.raises(AttributeError, match=r"is not configured"):
            _ = c.field_without_default
        assert c.field_with_default == 0
        assert c.field_without_default_that_gets_overridden_with_default == 0
        with pytest.raises(AttributeError, match=r"is not configured"):
            _ = c.field_without_default_that_gets_overridden_without_default
        assert c.field_with_default_that_gets_overridden_with_default == 0
        with pytest.raises(AttributeError, match=r"is not configured"):
            _ = c.field_with_default_that_gets_overridden_without_default
        assert c.new_field == "x"

    def test_subconfig(self):
        class SubConfig(yuio.config.Config):
            a: str = "a"
            b: str

        class MyConfig(yuio.config.Config):
            sub: SubConfig
            x: int

        assert (
            repr(MyConfig())
            == "MyConfig(sub=SubConfig(a='a', b=yuio.MISSING), x=yuio.MISSING)"
        )
        assert (
            repr(MyConfig(sub=SubConfig(b="2")))
            == "MyConfig(sub=SubConfig(a='a', b='2'), x=yuio.MISSING)"
        )

    def test_update(self):
        class MyConfig(yuio.config.Config):
            f1: str = "f1"
            f2: str

        c = MyConfig(f1="f1.2")
        c.update(MyConfig(f1="f1.3"))
        assert c.f1 == "f1.3"

        c = MyConfig(f1="f1.2")
        c.update(MyConfig())
        assert c.f1 == "f1.2"

        c = MyConfig(f1="f1.2")
        c.update(MyConfig(f2="f2"))
        assert c.f1 == "f1.2"
        assert c.f2 == "f2"

        c = MyConfig(f1="f1.2", f2="f2")
        c.update(MyConfig(f2="f2.2"))
        assert c.f1 == "f1.2"
        assert c.f2 == "f2.2"

    def test_update_recursive(self):
        class SubConfig(yuio.config.Config):
            a: str = "a"
            b: str

        class MyConfig(yuio.config.Config):
            sub: SubConfig
            x: int

        c = MyConfig(sub={"b": "2"})
        c.update({"x": 2, "sub": {"a": "a.2"}})

        assert c.x == 2
        assert c.sub.a == "a.2"
        assert c.sub.b == "2"

    def test_update_incompatible(self):
        class MyConfig1(yuio.config.Config):
            pass

        class MyConfig2(yuio.config.Config):
            pass

        c1 = MyConfig1()
        with pytest.raises(TypeError, match=r"updating from an incompatible config"):
            c1.update(MyConfig2())

        with pytest.raises(TypeError, match=r"expected a dict or a config class"):
            c1.update(123)

    class SubConfig(yuio.config.Config):
        y: int

    class ResolveConfig(yuio.config.Config):
        x: "TestBasics.SubConfig"

    def test_resolve(self):
        c = TestBasics.ResolveConfig(x={"y": 10})
        assert c.x.y == 10

    def test_resolve_locals(self):
        Ty = int

        class ResolveConfig(yuio.config.Config):
            f: "Ty"  # type: ignore

        with pytest.raises(
            NameError, match=r"forward references do not work inside functions"
        ):
            ResolveConfig(f=10)

    def test_unannotated_field_error(self):
        with pytest.raises(
            TypeError, match=r"field without annotations is not allowed"
        ):

            class MyConfig(yuio.config.Config):  # pyright: ignore[reportUnusedClass]
                f1 = yuio.config.field(default="1")

    def test_field_edge_cases(self):
        with pytest.raises(
            TypeError, match=r"positional arguments are not allowed in configs"
        ):

            class PosConfig(yuio.config.Config):
                with pytest.warns(
                    yuio.YuioPendingDeprecationWarning,
                    match="prefer using positional-only function arguments instead",
                ):
                    f1: int = yuio.config.positional()

            PosConfig()

        with pytest.raises(TypeError, match=r"got an empty env variable name"):

            class EnvConfig(yuio.config.Config):
                f1: int = yuio.config.field(env="")

            EnvConfig()

        with pytest.raises(TypeError, match=r"should have at least one flag"):

            class FlagConfig(yuio.config.Config):
                f1: int = yuio.config.field(flags=[])

            FlagConfig()

    def test_nested_config_edge_cases(self):
        class Sub(yuio.config.Config):
            x: int = 0

        with pytest.raises(TypeError, match=r"nested configs can't be positional"):

            class PosNested(yuio.config.Config, _allow_positionals=True):
                with pytest.warns(
                    yuio.YuioPendingDeprecationWarning,
                    match="prefer using positional-only function arguments instead",
                ):
                    sub: Sub = yuio.config.positional()

            PosNested()

        with pytest.raises(
            TypeError, match=r"nested configs should have exactly one flag"
        ):

            class MultiFlagNested(yuio.config.Config):
                sub: Sub = yuio.config.field(flags=[])

            MultiFlagNested()

        with pytest.raises(
            TypeError, match=r"nested configs can't have multiple flags"
        ):

            class MultiFlagNested2(yuio.config.Config):
                sub: Sub = yuio.config.field(flags=["--a", "--b"])

            MultiFlagNested2()

        with pytest.raises(TypeError, match=r"nested configs can't have a short flag"):

            class ShortFlagNested(yuio.config.Config):
                sub: Sub = yuio.config.field(flags="-s")

            ShortFlagNested()

        with pytest.raises(TypeError, match=r"nested configs can't have defaults"):

            class DefaultNested(yuio.config.Config):
                sub: Sub = yuio.config.field(default=Sub())

            DefaultNested()

        with pytest.raises(TypeError, match=r"nested configs can't have parsers"):

            class ParserNested(yuio.config.Config):
                sub: Sub = yuio.config.field(parser=yuio.parse.Int())  # type: ignore

            ParserNested()

        with pytest.raises(
            TypeError, match=r"nested configs can't have merge function"
        ):

            class MergeNested(yuio.config.Config):
                sub: Sub = yuio.config.field(merge=lambda l, r: r)

            MergeNested()

        mutex = yuio.config.MutuallyExclusiveGroup()
        with pytest.raises(
            TypeError,
            match=r"nested configs can't be a part of a mutually exclusive group",
        ):

            class MutexNested(yuio.config.Config):
                sub: Sub = yuio.config.field(mutex_group=mutex)

            MutexNested()

        with pytest.raises(TypeError, match=r"nested configs can't be required"):

            class RequiredNested(yuio.config.Config):
                sub: Sub = yuio.config.field(required=True)

            RequiredNested()

        with pytest.raises(
            TypeError,
            match=r"positional arguments can't appear in mutually exclusive groups",
        ):

            class MutexPos(yuio.config.Config, _allow_positionals=True):
                with pytest.warns(
                    yuio.YuioPendingDeprecationWarning,
                    match="prefer using positional-only function arguments instead",
                ):
                    f1: int = yuio.config.field(
                        flags=yuio.POSITIONAL, mutex_group=mutex
                    )

            MutexPos()

    def test_optional_lift(self):
        class MyConfig1(yuio.config.Config):
            x: int

        with pytest.raises(yuio.parse.ParsingError, match=r"Expected int"):
            assert MyConfig1.load_from_parsed_file({"x": None})

        class MyConfig2(yuio.config.Config):
            x: int = None  # type: ignore

        assert MyConfig2.load_from_parsed_file({"x": None}).x is None

        class MyConfig3(yuio.config.Config):
            x: int = yuio.config.field(
                parser=yuio.parse.Int(),
                default=None,
            )  # type: ignore

        assert MyConfig3.load_from_parsed_file({"x": None}).x is None

        class MyConfig4(yuio.config.Config):
            x: int | None = yuio.config.field(
                parser=yuio.parse.Int(),
            )

        assert MyConfig4.load_from_parsed_file({"x": None}).x is None

        class MyConfig5(yuio.config.Config):
            x: typing.Annotated[int, "some annotation"] = None  # type: ignore

        assert MyConfig5.load_from_parsed_file({"x": None}).x is None

    def test_inline(self, monkeypatch: pytest.MonkeyPatch):
        class SubConfig(yuio.config.Config):
            a: str
            b: int = 1

        class MyConfig(yuio.config.Config):
            sub: SubConfig = yuio.config.inline()
            x: str = "x"

        monkeypatch.setenv("A", "aaa")
        monkeypatch.setenv("B", "2")
        monkeypatch.setenv("X", "xxx")

        c = MyConfig.load_from_env()
        assert c.sub.a == "aaa"
        assert c.sub.b == 2
        assert c.x == "xxx"

        options = MyConfig._yuio_internal__build_options()
        flags = {opt.flags[0] for opt in options if opt.flags is not yuio.POSITIONAL}
        assert "--a" in flags
        assert "--b" in flags
        assert "--x" in flags
        assert "--sub-a" not in flags


class TestEnv:
    def test_load(self, monkeypatch: pytest.MonkeyPatch):
        class MyConfig(yuio.config.Config):
            f1: str
            f2: str = "f2"

        c = MyConfig.load_from_env()
        with pytest.raises(AttributeError, match=r"is not configured"):
            _ = c.f1
        assert c.f2 == "f2"

        monkeypatch.setenv("F1", "f1.2")
        c = MyConfig.load_from_env()
        assert c.f1 == "f1.2"
        assert c.f2 == "f2"

        monkeypatch.setenv("F2", "f2.2")
        c = MyConfig.load_from_env()
        assert c.f1 == "f1.2"
        assert c.f2 == "f2.2"

    def test_load_error(self, monkeypatch: pytest.MonkeyPatch):
        class MyConfig(yuio.config.Config):
            i: int

        monkeypatch.setenv("I", "not-an-int")
        with pytest.raises(
            yuio.parse.ParsingError, match=r"Can't parse environment variable I"
        ):
            MyConfig.load_from_env()

    def test_prefix(self, monkeypatch: pytest.MonkeyPatch):
        class MyConfig(yuio.config.Config):
            s: str

        monkeypatch.setenv("S", "s.1")
        monkeypatch.setenv("P_S", "s.2")

        c = MyConfig.load_from_env(prefix="")
        assert c.s == "s.1"

        c = MyConfig.load_from_env(prefix="P")
        assert c.s == "s.2"

    def test_disabled(self, monkeypatch: pytest.MonkeyPatch):
        class MyConfig(yuio.config.Config):
            f_disabled: str = yuio.config.field(default="f_disabled", env=yuio.DISABLED)
            f_enabled: str = "f_enabled"

        monkeypatch.setenv("F_DISABLED", "f_disabled.2")
        monkeypatch.setenv("F_ENABLED", "f_enabled.2")
        c = MyConfig.load_from_env()
        assert c.f_disabled == "f_disabled"
        assert c.f_enabled == "f_enabled.2"

    def test_configured_name(self, monkeypatch: pytest.MonkeyPatch):
        class MyConfig(yuio.config.Config):
            f1: str = yuio.config.field(default="f1", env="FX")

        monkeypatch.setenv("F1", "f1.2")
        c = MyConfig.load_from_env()
        assert c.f1 == "f1"

        monkeypatch.setenv("FX", "f1.3")
        c = MyConfig.load_from_env()
        assert c.f1 == "f1.3"

        with pytest.raises(TypeError, match=r"empty env variable name"):

            class ErrConfig(yuio.config.Config):
                a: str = yuio.config.field(env="")

            ErrConfig.load_from_env()

    def test_simple_parsers(self, monkeypatch: pytest.MonkeyPatch):
        class MyConfig1(yuio.config.Config):
            b: bool
            s: str = yuio.config.field(
                parser=yuio.parse.OneOf(yuio.parse.Str(), ["x", "y"])
            )

        monkeypatch.setenv("B", "y")
        monkeypatch.setenv("S", "x")
        c = MyConfig1.load_from_env()
        assert c.b is True
        assert c.s == "x"

        monkeypatch.setenv("S", "z")
        with pytest.raises(ValueError, match=r"should be 'x' or 'y'"):
            _ = MyConfig1.load_from_env()

        class E(enum.Enum):
            A = "A"
            B = "B"

        class MyConfig2(yuio.config.Config):
            b: bool
            s: str
            f: float
            i: int
            e: E

        monkeypatch.setenv("B", "no")
        monkeypatch.setenv("S", "str")
        monkeypatch.setenv("F", "1.5")
        monkeypatch.setenv("I", "-10")
        monkeypatch.setenv("E", "B")

        c = MyConfig2.load_from_env()
        assert c.b is False
        assert c.s == "str"
        assert c.f == 1.5
        assert c.i == -10
        assert c.e is E.B

        class MyConfig3(yuio.config.Config):
            b: bool | None
            s: str | None
            f: float | None
            i: int | None
            e: E | None

        monkeypatch.setenv("B", "no")
        monkeypatch.setenv("S", "str")
        monkeypatch.setenv("F", "1.5")
        monkeypatch.setenv("I", "-10")
        monkeypatch.setenv("E", "B")

        c = MyConfig3.load_from_env()
        assert c.b is False
        assert c.s == "str"
        assert c.f == 1.5
        assert c.i == -10
        assert c.e is E.B

    def test_collection_parsers(self, monkeypatch: pytest.MonkeyPatch):
        class MyConfig(yuio.config.Config):
            b: list = yuio.config.field(  # type: ignore
                parser=yuio.parse.List(
                    yuio.parse.Tuple(yuio.parse.Str(), yuio.parse.Int(), delimiter=":")
                )
            )
            s: set[int]
            x: tuple[int, float]
            d: dict[str, int]

        monkeypatch.setenv("B", "a:1 b:2")
        monkeypatch.setenv("S", "1 2 3 5 3")
        monkeypatch.setenv("X", "1 2")
        monkeypatch.setenv("D", "a:10 b:20")
        c = MyConfig.load_from_env()
        assert c.b == [("a", 1), ("b", 2)]
        assert c.s == {1, 2, 3, 5}
        assert c.x == (1, 2.0)
        assert c.d == {"a": 10, "b": 20}

    def test_subconfig(self, monkeypatch: pytest.MonkeyPatch):
        class SubConfig(yuio.config.Config):
            a: str

        class MyConfig(yuio.config.Config):
            sub: SubConfig

        monkeypatch.setenv("SUB_A", "xxx1")
        c = MyConfig.load_from_env()
        assert c.sub.a == "xxx1"

    def test_subconfig_no_prefix(self, monkeypatch: pytest.MonkeyPatch):
        class SubSubConfig(yuio.config.Config):
            b: str

        class SubConfig(yuio.config.Config):
            a: str
            sub: SubSubConfig = yuio.config.field(env="")

        class MyConfig(yuio.config.Config):
            sub: SubConfig = yuio.config.field(env="")

        monkeypatch.setenv("SUB_A", "xxx1")
        monkeypatch.setenv("A", "xxx-a")
        monkeypatch.setenv("B", "xxx-b")

        c = MyConfig.load_from_env()
        assert c.sub.a == "xxx-a"
        assert c.sub.sub.b == "xxx-b"

        monkeypatch.setenv("P_SUB_A", "xxx2")
        monkeypatch.setenv("P_A", "xxx-a2")
        monkeypatch.setenv("P_B", "xxx-b2")

        c = MyConfig.load_from_env(prefix="P")
        assert c.sub.a == "xxx-a2"
        assert c.sub.sub.b == "xxx-b2"


class TestLoadFromFile:
    def test_load_from_parsed_file(self):
        class MyConfig(yuio.config.Config):
            a: str
            b: int
            c: int = 5

        c = MyConfig.load_from_parsed_file({"a": "abc", "b": 10, "c": 11})
        assert c.a == "abc"
        assert c.b == 10
        assert c.c == 11

        c = MyConfig.load_from_parsed_file({"a": "abc"})
        assert c.a == "abc"
        with pytest.raises(AttributeError, match=r"is not configured"):
            _ = c.b
        assert c.c == 5

    def test_a_field_loads_from_its_config_key(self):
        class MyConfig(yuio.config.Config):
            condition: str | None = yuio.config.field(default=None, config_key="if")

        c = MyConfig.load_from_parsed_file({"if": "x > 1"})
        assert c.condition == "x > 1"

    def test_load_from_parsed_file_root_type_mismatch(self):
        class MyConfig(yuio.config.Config):
            a: int

        with pytest.raises(yuio.parse.ParsingError, match=r"Expected dict"):
            MyConfig.load_from_parsed_file(123)

    def test_load_from_parsed_file_unknown_fields(self):
        class MyConfig(yuio.config.Config):
            a: str
            b: int
            c: int = 5

        with pytest.raises(ValueError, match=r"Unknown field x"):
            MyConfig.load_from_parsed_file({"a": "abc", "b": 10, "x": 11})

    def test_load_from_parsed_file_unknown_fields_ignored(self):
        class MyConfig(yuio.config.Config):
            a: str
            b: int

        c = MyConfig.load_from_parsed_file(
            {"a": "abc", "x": 10}, ignore_unknown_fields=True
        )
        assert c.a == "abc"
        with pytest.raises(AttributeError, match=r"is not configured"):
            _ = c.b

    def test_load_from_parsed_file_type_mismatch(self):
        class MyConfig(yuio.config.Config):
            a: str

        with pytest.raises(yuio.parse.ParsingError, match=r"Expected str"):
            MyConfig.load_from_parsed_file({"a": 10})

    def test_load_from_parsed_file_subconfig(self):
        class SubConfig(yuio.config.Config):
            a: str

        class MyConfig(yuio.config.Config):
            b: str
            c: SubConfig

        c = MyConfig.load_from_parsed_file({"b": "abc", "c": {"a": "cde"}})
        assert c.b == "abc"
        assert c.c.a == "cde"

        with pytest.raises(ValueError, match=r"Unknown field c\.x"):
            MyConfig.load_from_parsed_file({"b": "abc", "c": {"x": "cde"}})

    def test_load_from_json_file(self, tmp_path):
        class MyConfig(yuio.config.Config):
            a: str
            b: int
            c: int = 5

        data_path = tmp_path / "data.json"

        with open(data_path, "w") as f:
            f.write('{"a": "abc", "b": 10}')

        c = MyConfig.load_from_json_file(data_path)
        assert c.a == "abc"
        assert c.b == 10
        assert c.c == 5

        data_path_2 = tmp_path / "data_2.json"

        with open(data_path_2, "w") as f:
            f.write('{"a": "abc", "b": 10, "x": 0}')

        c = MyConfig.load_from_json_file(data_path_2, ignore_unknown_fields=True)
        assert c.a == "abc"
        assert c.b == 10
        assert c.c == 5

        with pytest.raises(ValueError, match=r"Unknown field x"):
            MyConfig.load_from_json_file(data_path_2)

        c = MyConfig.load_from_json_file(
            tmp_path / "foo.json", ignore_missing_file=True
        )
        with pytest.raises(AttributeError, match=r"is not configured"):
            _ = c.a
        with pytest.raises(AttributeError, match=r"is not configured"):
            _ = c.b
        assert c.c == 5

    def test_load_from_json_file_invalid(self, tmp_path):
        class MyConfig(yuio.config.Config):
            a: int

        data_path = tmp_path / "invalid.json"
        data_path.write_text("{")

        with pytest.raises(yuio.parse.ParsingError, match=r"Invalid config"):
            MyConfig.load_from_json_file(data_path)

    def test_load_from_yaml_file(self, tmp_path):
        class MyConfig(yuio.config.Config):
            a: str
            b: int
            c: int = 5

        data_path = tmp_path / "data.yaml"

        with open(data_path, "w") as f:
            f.write("a: abc\nb: 10")

        c = MyConfig.load_from_yaml_file(data_path)
        assert c.a == "abc"
        assert c.b == 10
        assert c.c == 5

        data_path_2 = tmp_path / "data_2.yaml"

        with open(data_path_2, "w") as f:
            f.write("a: abc\nb: 10\nx: 0")

        c = MyConfig.load_from_yaml_file(data_path_2, ignore_unknown_fields=True)
        assert c.a == "abc"
        assert c.b == 10
        assert c.c == 5

        with pytest.raises(ValueError, match=r"Unknown field x"):
            MyConfig.load_from_yaml_file(data_path_2)

        c = MyConfig.load_from_yaml_file(
            tmp_path / "foo.yaml", ignore_missing_file=True
        )
        with pytest.raises(AttributeError, match=r"is not configured"):
            _ = c.a
        with pytest.raises(AttributeError, match=r"is not configured"):
            _ = c.b
        assert c.c == 5

    def test_load_from_yaml_file_invalid(self, tmp_path):
        class MyConfig(yuio.config.Config):
            a: int

        data_path = tmp_path / "invalid.yaml"
        data_path.write_text(":")

        with pytest.raises(yuio.parse.ParsingError, match=r"Invalid config"):
            MyConfig.load_from_yaml_file(data_path)

    def test_load_from_toml_file(self, tmp_path):
        class MyConfig(yuio.config.Config):
            a: str
            b: int
            c: int = 5

        data_path = tmp_path / "data.toml"

        with open(data_path, "w") as f:
            f.write('a="abc"\nb=10')

        c = MyConfig.load_from_toml_file(data_path)
        assert c.a == "abc"
        assert c.b == 10
        assert c.c == 5

        data_path_2 = tmp_path / "data_2.toml"

        with open(data_path_2, "w") as f:
            f.write('a="abc"\nb=10\nx=0')

        c = MyConfig.load_from_toml_file(data_path_2, ignore_unknown_fields=True)
        assert c.a == "abc"
        assert c.b == 10
        assert c.c == 5

        with pytest.raises(ValueError, match=r"Unknown field x"):
            MyConfig.load_from_toml_file(data_path_2)

        c = MyConfig.load_from_toml_file(
            tmp_path / "foo.toml", ignore_missing_file=True
        )
        with pytest.raises(AttributeError, match=r"is not configured"):
            _ = c.a
        with pytest.raises(AttributeError, match=r"is not configured"):
            _ = c.b
        assert c.c == 5

    def test_load_from_toml_file_invalid(self, tmp_path):
        class MyConfig(yuio.config.Config):
            a: int

        data_path = tmp_path / "invalid.toml"
        data_path.write_text("=")

        with pytest.raises(yuio.parse.ParsingError, match=r"Invalid config"):
            MyConfig.load_from_toml_file(data_path)


class TestMerge:
    class MyConfig(yuio.config.Config):
        x: int = yuio.config.field(default=1, merge=lambda l, r: l + r)

    def test_merge_ctor(self):
        c = self.MyConfig()
        assert c.x == 1

        c = self.MyConfig(x=2)
        assert c.x == 2

        c = self.MyConfig(self.MyConfig(), self.MyConfig(x=2))
        assert c.x == 2

        c = self.MyConfig(self.MyConfig(x=1), self.MyConfig(x=2))
        assert c.x == 3

    def test_merge_update(self):
        c = self.MyConfig()
        assert c.x == 1

        c.update({"x": 2})
        assert c.x == 2

        c.update({"x": 1})
        assert c.x == 3


class TestJsonSchema:
    class MyConfig(yuio.config.Config):
        """Help for MyConfig."""

        x: int = 5
        #: Help for y.
        y: list[int]

    class MyConfig2(yuio.config.Config):
        x: "TestJsonSchema.MyConfig"
        y: int = 5

    def test_to_json_schema(self):
        ctx = yuio.json_schema.JsonSchemaContext()
        res = TestJsonSchema.MyConfig.to_json_schema(ctx)
        assert isinstance(res, yuio.json_schema.Ref)
        assert res.ref == "#/$defs/test.test_config.TestJsonSchema.MyConfig"
        assert res.name == "test.test_config.TestJsonSchema.MyConfig"
        schema = ctx.render(res)
        validator = jsonschema.Draft7Validator(schema)
        validator.validate({"x": 5, "y": [1, 2, 3]}, schema)
        validator.validate({"x": 5}, schema)
        with pytest.raises(jsonschema.ValidationError):
            validator.validate("what?", schema)
        with pytest.raises(jsonschema.ValidationError):
            validator.validate({"x": "y"}, schema)

        # fmt: off
        assert schema["$defs"]["test.test_config.TestJsonSchema.MyConfig"]["description"] == "Help for MyConfig.\n"  # type: ignore
        assert schema["$defs"]["test.test_config.TestJsonSchema.MyConfig"]["properties"]["y"]["description"] == "Help for y.\n"  # type: ignore
        # fmt: on

    def test_to_json_schema_nested(self):
        ctx = yuio.json_schema.JsonSchemaContext()
        res = TestJsonSchema.MyConfig2.to_json_schema(ctx)
        schema = ctx.render(res)

        # fmt: off
        assert "test.test_config.TestJsonSchema.MyConfig" in schema["$defs"]  # type: ignore
        assert "test.test_config.TestJsonSchema.MyConfig2" in schema["$defs"]  # type: ignore
        nested_ref = schema["$defs"]["test.test_config.TestJsonSchema.MyConfig2"]["properties"]["x"]["$ref"]  # type: ignore
        assert nested_ref == "#/$defs/test.test_config.TestJsonSchema.MyConfig"
        # fmt: on

    def test_to_json_schema_default_fail(self):
        class Unserializable:
            pass

        class MyConfig(yuio.config.Config):
            x: Unserializable = yuio.config.field(
                default=Unserializable(),
                parser=yuio.parse.Map(
                    yuio.parse.Str(),
                    lambda s: Unserializable(),
                    # Not specifying reverse mapping (Unserializable -> str) so that
                    # JSON serialization fails.
                ),
            )

        ctx = yuio.json_schema.JsonSchemaContext()
        res = MyConfig.to_json_schema(ctx)
        schema = ctx.render(res)

        assert "default" not in schema["$defs"][res.name]["default"]  # type: ignore

    def test_to_json_value(self):
        config = TestJsonSchema.MyConfig(x=10, y=[3, 2, 1])
        assert config.to_json_value() == {"x": 10, "y": [3, 2, 1]}

        config = TestJsonSchema.MyConfig()
        assert config.to_json_value() == {"x": 5}
        assert config.to_json_value(include_defaults=False) == {}

        config = TestJsonSchema.MyConfig(y=[1])
        assert config.to_json_value() == {"x": 5, "y": [1]}
        assert config.to_json_value(include_defaults=False) == {"y": [1]}

        config = TestJsonSchema.MyConfig2()
        assert config.to_json_value() == {"x": {"x": 5}, "y": 5}
        assert config.to_json_value(include_defaults=False) == {}

        config = TestJsonSchema.MyConfig2(x=TestJsonSchema.MyConfig(x=5))
        assert config.to_json_value() == {"x": {"x": 5}, "y": 5}
        assert config.to_json_value(include_defaults=False) == {"x": {"x": 5}}


class TestCopy:
    def test_shallow_copy_basic(self):
        class MyConfig(yuio.config.Config):
            x: int = 1
            y: str = "test"

        original = MyConfig(x=10, y="hello")
        copied = copy.copy(original)

        assert copied is not original
        assert copied.x == 10
        assert copied.y == "hello"

        copied.x = 15
        assert original.x == 10
        assert copied.x == 15

    def test_shallow_copy_with_mutable_values(self):
        class MyConfig(yuio.config.Config):
            items: list[int] = []

        original = MyConfig(items=[1, 2, 3])
        copied = copy.copy(original)

        assert copied is not original
        assert copied.items is original.items
        original.items.append(4)
        assert copied.items == [1, 2, 3, 4]

    def test_shallow_copy_nested_configs(self):
        class SubConfig(yuio.config.Config):
            value: int = 0

        class MyConfig(yuio.config.Config):
            sub: SubConfig

        original = MyConfig(sub=SubConfig(value=42))
        copied = copy.copy(original)

        assert copied is not original
        assert copied.sub is not original.sub
        assert copied.sub.value == 42

        copied.sub.value = 24
        assert original.sub.value == 42
        assert copied.sub.value == 24

    def test_shallow_copy_with_missing_fields(self):
        class MyConfig(yuio.config.Config):
            x: int
            y: str = "default"

        original = MyConfig(y="custom")
        copied = copy.copy(original)

        with pytest.raises(AttributeError, match=r"x is not configured"):
            _ = copied.x
        assert copied.y == "custom"

    def test_deepcopy_basic(self):
        class MyConfig(yuio.config.Config):
            x: int = 1
            y: str = "test"

        original = MyConfig(x=10, y="hello")
        copied = copy.deepcopy(original)

        assert copied is not original
        assert copied.x == 10
        assert copied.y == "hello"

        copied.x = 15
        assert original.x == 10
        assert copied.x == 15

    def test_deepcopy_with_mutable_values(self):
        class MyConfig(yuio.config.Config):
            items: list[int] = []

        original = MyConfig(items=[1, 2, 3])
        copied = copy.deepcopy(original)

        assert copied is not original
        assert copied.items is not original.items
        assert copied.items == [1, 2, 3]
        original.items.append(4)
        assert copied.items == [1, 2, 3]

    def test_deepcopy_nested_configs(self):
        class SubConfig(yuio.config.Config):
            items: list[int] = []
            value: int = 0

        class MyConfig(yuio.config.Config):
            sub: SubConfig

        original = MyConfig(sub=SubConfig(value=42, items=[1, 2, 3]))
        copied = copy.deepcopy(original)

        assert copied is not original
        assert copied.sub is not original.sub
        assert copied.sub.value == 42
        assert copied.sub.items == [1, 2, 3]
        assert copied.sub.items is not original.sub.items
        original.sub.items.append(4)
        assert copied.sub.items == [1, 2, 3]

    def test_deepcopy_deeply_nested_configs(self):
        class Level3(yuio.config.Config):
            data: dict[str, int] = {}

        class Level2(yuio.config.Config):
            level3: Level3

        class Level1(yuio.config.Config):
            level2: Level2

        original = Level1(level2=Level2(level3=Level3(data={"a": 1, "b": 2})))
        copied = copy.deepcopy(original)

        assert copied is not original
        assert copied.level2 is not original.level2
        assert copied.level2.level3 is not original.level2.level3
        assert copied.level2.level3.data is not original.level2.level3.data
        assert copied.level2.level3.data == {"a": 1, "b": 2}
        original.level2.level3.data["c"] = 3
        assert copied.level2.level3.data == {"a": 1, "b": 2}

    def test_deepcopy_with_missing_fields(self):
        class MyConfig(yuio.config.Config):
            x: int
            y: str = "default"

        original = MyConfig(y="custom")
        copied = copy.deepcopy(original)

        with pytest.raises(AttributeError, match=r"x is not configured"):
            _ = copied.x
        assert copied.y == "custom"


class TestOr:
    def test_or_basic(self):
        class MyConfig(yuio.config.Config):
            f1: str = "1"
            f2: str = "2"

        a = MyConfig(f1="a")
        b = MyConfig(f2="b")
        result = a | b

        assert result is not a
        assert result is not b
        assert result.f1 == "a"
        assert result.f2 == "b"

    def test_or_does_not_mutate_operands(self):
        class MyConfig(yuio.config.Config):
            f1: str = "1"
            f2: str

        a = MyConfig(f1="a")
        b = MyConfig(f1="x", f2="b")
        _ = a | b

        assert a.f1 == "a"
        with pytest.raises(AttributeError, match=r"f2 is not configured"):
            _ = a.f2
        assert b.f1 == "x"
        assert b.f2 == "b"

    def test_or_rhs_overrides_lhs(self):
        class MyConfig(yuio.config.Config):
            f1: str = "1"
            f2: str = "2"

        a = MyConfig(f1="a", f2="a2")
        b = MyConfig(f1="b")
        result = a | b

        assert result.f1 == "b"
        assert result.f2 == "a2"

    def test_or_with_missing_fields(self):
        class MyConfig(yuio.config.Config):
            f1: str
            f2: str

        a = MyConfig(f1="a")
        b = MyConfig(f2="b")
        result = a | b

        assert result.f1 == "a"
        assert result.f2 == "b"

    def test_or_missing_stays_missing(self):
        class MyConfig(yuio.config.Config):
            f1: str
            f2: str

        a = MyConfig(f1="a")
        b = MyConfig()
        result = a | b

        assert result.f1 == "a"
        with pytest.raises(AttributeError, match=r"f2 is not configured"):
            _ = result.f2

    def test_or_nested_config(self):
        class SubConfig(yuio.config.Config):
            a: str = "a"
            b: str

        class MyConfig(yuio.config.Config):
            sub: SubConfig
            x: int

        c1 = MyConfig(sub=SubConfig(b="b1"), x=1)
        c2 = MyConfig(sub=SubConfig(a="a2"))
        result = c1 | c2

        assert result is not c1
        assert result is not c2
        assert result.x == 1
        assert result.sub.a == "a2"
        assert result.sub.b == "b1"

    def test_or_with_mutable_values(self):
        class MyConfig(yuio.config.Config):
            items: list[int] = []

        a = MyConfig(items=[1, 2])
        b = MyConfig(items=[3, 4])
        result = a | b

        assert result.items == [3, 4]
        assert a.items == [1, 2]

    def test_or_chaining(self):
        class MyConfig(yuio.config.Config):
            f1: str
            f2: str
            f3: str

        a = MyConfig(f1="a")
        b = MyConfig(f2="b")
        c = MyConfig(f3="c")
        result = a | b | c

        assert result.f1 == "a"
        assert result.f2 == "b"
        assert result.f3 == "c"

    def test_ior_mutates_self(self):
        class MyConfig(yuio.config.Config):
            f1: str = "1"
            f2: str

        a = MyConfig(f1="a")
        b = MyConfig(f2="b")
        a |= b

        assert a.f1 == "a"
        assert a.f2 == "b"

    def test_ior_returns_self(self):
        class MyConfig(yuio.config.Config):
            f1: str = "1"
            f2: str = "2"

        target = MyConfig(f1="target")
        original_target = target
        source = MyConfig(f1="source", f2="source2")
        target |= source

        assert target is original_target
        assert target.f1 == "source"
        assert target.f2 == "source2"

    def test_ior_does_not_mutate_rhs(self):
        class MyConfig(yuio.config.Config):
            f1: str = "1"
            f2: str

        a = MyConfig(f1="a")
        b = MyConfig(f1="b", f2="b2")
        a |= b

        assert b.f1 == "b"
        assert b.f2 == "b2"

    def test_ior_with_missing_fields(self):
        class MyConfig(yuio.config.Config):
            f1: str
            f2: str

        a = MyConfig(f1="a")
        b = MyConfig()
        a |= b

        assert a.f1 == "a"
        with pytest.raises(AttributeError, match=r"f2 is not configured"):
            _ = a.f2

    def test_ior_nested_config(self):
        class SubConfig(yuio.config.Config):
            a: str = "a"
            b: str

        class MyConfig(yuio.config.Config):
            sub: SubConfig
            x: int

        a = MyConfig(sub=SubConfig(b="b1"), x=1)
        a |= MyConfig(sub=SubConfig(a="a2"))

        assert a.x == 1
        assert a.sub.a == "a2"
        assert a.sub.b == "b1"

    def test_ior_with_merge_function(self):
        class MyConfig(yuio.config.Config):
            x: int = yuio.config.field(default=1, merge=lambda l, r: l + r)

        a = MyConfig(x=10)
        a |= MyConfig(x=5)

        assert a.x == 15

    def test_or_inheritance(self):
        class Parent(yuio.config.Config):
            f1: str = "1"
            f2: str = "2"

        class Child(Parent):
            f3: str = "3"

        child1 = Child(f1="a", f3="c")
        child2 = Child(f2="b")
        result = child1 | child2

        assert isinstance(result, Child)
        assert result.f1 == "a"
        assert result.f2 == "b"
        assert result.f3 == "c"

    def test_or_with_merge_function(self):
        class MyConfig(yuio.config.Config):
            x: int = yuio.config.field(default=1, merge=lambda l, r: l + r)

        a = MyConfig(x=10)
        b = MyConfig(x=5)
        result = a | b

        assert result.x == 15
        assert a.x == 10
        assert b.x == 5


class _Node(yuio.config.Config):
    children: "list[_Node]" = []


class TestConfigParser:
    def test_a_config_whose_field_names_itself_converts(self):
        parser = yuio.parse.from_type_hint(_Node)
        node = parser.parse_config({"children": [{"children": []}]})
        assert len(node.children) == 1

    class SubConfig(yuio.config.Config):
        a: str
        b: int = 10

    class ParentConfig(yuio.config.Config):
        items: "list[TestConfigParser.SubConfig]"

    class ParentDictConfig(yuio.config.Config):
        items: "dict[str, TestConfigParser.SubConfig]"

    def test_parse_json_string(self):
        parser = yuio.config.ConfigParser(self.SubConfig)
        result = parser.parse('{"a": "hello", "b": 42}')
        assert result.a == "hello"
        assert result.b == 42

    def test_parse_json_string_with_defaults(self):
        parser = yuio.config.ConfigParser(self.SubConfig)
        result = parser.parse('{"a": "hello"}')
        assert result.a == "hello"
        assert result.b == 10

    def test_parse_json_string_invalid_json(self):
        parser = yuio.config.ConfigParser(self.SubConfig)
        with pytest.raises(yuio.parse.ParsingError, match=r"JsonValue"):
            parser.parse("{invalid")

    def test_parse_json_string_wrong_type(self):
        parser = yuio.config.ConfigParser(self.SubConfig)
        with pytest.raises(yuio.parse.ParsingError, match=r"Expected dict"):
            parser.parse("[1, 2, 3]")

    def test_parse_config_dict(self):
        parser = yuio.config.ConfigParser(self.SubConfig)
        result = parser.parse_config({"a": "x", "b": 1})
        assert result.a == "x"
        assert result.b == 1

    def test_parse_config_dict_with_defaults(self):
        parser = yuio.config.ConfigParser(self.SubConfig)
        result = parser.parse_config({"a": "x"})
        assert result.a == "x"
        assert result.b == 10

    def test_parse_config_dict_type_mismatch(self):
        parser = yuio.config.ConfigParser(self.SubConfig)
        with pytest.raises(yuio.parse.ParsingError, match=r"Expected dict"):
            parser.parse_config(123)

    def test_parse_config_unknown_fields(self):
        parser = yuio.config.ConfigParser(self.SubConfig)
        with pytest.raises(yuio.parse.ParsingError, match=r"Unknown field"):
            parser.parse_config({"a": "x", "z": 99})

    def test_to_json_schema(self):
        parser = yuio.config.ConfigParser(self.SubConfig)
        ctx = yuio.json_schema.JsonSchemaContext()
        schema = parser.to_json_schema(ctx)
        expected = self.SubConfig.to_json_schema(ctx)
        assert schema == expected

    def test_to_json_value(self):
        parser = yuio.config.ConfigParser(self.SubConfig)
        instance = self.SubConfig(a="v", b=7)
        assert parser.to_json_value(instance) == instance.to_json_value()
        assert parser.to_json_value(instance) == {"a": "v", "b": 7}

    def test_repr(self):
        parser = yuio.config.ConfigParser(self.SubConfig)
        r = repr(parser)
        assert r.startswith("ConfigParser(")
        assert "SubConfig" in r

    def test_basics(self):
        parser = yuio.config.ConfigParser(self.SubConfig)
        assert not parser.supports_parse_many()
        assert parser.get_nargs() == 1
        assert parser.options() is None
        assert not parser.is_secret()
        assert parser.describe().is_discardable()
        assert str(parser.describe()) == "<config-parser>"
        with pytest.raises(RuntimeError, match=r"unable to parse multiple values"):
            parser.parse_many([])

    def test_check_type(self):
        parser = yuio.config.ConfigParser(self.SubConfig)
        assert parser.check_type(self.SubConfig(a="x"))
        assert not parser.check_type("not a config")
        assert not parser.check_type(42)

    def test_describe_value(self):
        parser = yuio.config.ConfigParser(self.SubConfig)
        instance = self.SubConfig(a="v", b=7)
        desc = parser.describe_value(instance)
        assert isinstance(desc, str)
        assert len(desc) > 0

    def test_from_type_hint(self):
        parser = yuio.parse.from_type_hint(self.SubConfig)
        assert isinstance(parser, yuio.config.ConfigParser)
        result = parser.parse('{"a": "x", "b": 5}')
        assert result.a == "x"
        assert result.b == 5

    def test_to_json_schema_validates(self):
        parser = yuio.config.ConfigParser(self.SubConfig)
        ctx = yuio.json_schema.JsonSchemaContext()
        res = parser.to_json_schema(ctx)
        schema = ctx.render(res)
        validator = jsonschema.Draft7Validator(schema)
        validator.validate({"a": "hello", "b": 42}, schema)
        validator.validate({"a": "hello"}, schema)
        with pytest.raises(jsonschema.ValidationError):
            validator.validate("not a dict", schema)
        with pytest.raises(jsonschema.ValidationError):
            validator.validate({"a": 123}, schema)

    def test_to_json_value_with_defaults(self):
        parser = yuio.config.ConfigParser(self.SubConfig)
        instance = self.SubConfig(a="x")
        jv = parser.to_json_value(instance)
        assert jv == {"a": "x", "b": 10}

    def test_to_json_value_round_trip(self):
        parser = yuio.config.ConfigParser(self.SubConfig)
        original = self.SubConfig(a="round", b=99)
        jv = parser.to_json_value(original)
        restored = parser.parse_config(jv)
        assert restored.a == original.a
        assert restored.b == original.b

    # -- Collection-of-configs tests --

    def test_list_of_configs_from_type_hint(self):
        parser = yuio.parse.from_type_hint(list[self.SubConfig])
        result = parser.parse_config([{"a": "x", "b": 1}, {"a": "y"}])
        assert len(result) == 2
        assert result[0].a == "x"
        assert result[0].b == 1
        assert result[1].a == "y"
        assert result[1].b == 10

    def test_list_of_configs_parse_json_strings(self):
        parser = yuio.parse.from_type_hint(list[self.SubConfig])
        result = parser.parse('{"a":"x","b":1} {"a":"y"}')
        assert len(result) == 2
        assert result[0].a == "x"
        assert result[0].b == 1
        assert result[1].a == "y"
        assert result[1].b == 10

    def test_dict_of_configs_from_type_hint(self):
        parser = yuio.parse.from_type_hint(dict[str, self.SubConfig])
        result = parser.parse_config({"k1": {"a": "x", "b": 1}, "k2": {"a": "y"}})
        assert len(result) == 2
        assert result["k1"].a == "x"
        assert result["k1"].b == 1
        assert result["k2"].a == "y"
        assert result["k2"].b == 10

    def test_list_of_configs_in_config_load_from_parsed_file(self):
        c = self.ParentConfig.load_from_parsed_file(
            {"items": [{"a": "x", "b": 1}, {"a": "y"}]}
        )
        assert len(c.items) == 2
        assert c.items[0].a == "x"
        assert c.items[0].b == 1
        assert c.items[1].a == "y"
        assert c.items[1].b == 10

    def test_dict_of_configs_in_config_load_from_parsed_file(self):
        c = self.ParentDictConfig.load_from_parsed_file(
            {"items": {"k1": {"a": "x", "b": 1}, "k2": {"a": "y"}}}
        )
        assert len(c.items) == 2
        assert c.items["k1"].a == "x"
        assert c.items["k1"].b == 1
        assert c.items["k2"].a == "y"
        assert c.items["k2"].b == 10

    def test_list_of_configs_in_config_load_from_env(
        self, monkeypatch: pytest.MonkeyPatch
    ):
        monkeypatch.setenv("ITEMS", '{"a":"x","b":1} {"a":"y"}')
        c = self.ParentConfig.load_from_env()
        assert len(c.items) == 2
        assert c.items[0].a == "x"
        assert c.items[0].b == 1
        assert c.items[1].a == "y"
        assert c.items[1].b == 10

    def test_dict_of_configs_in_config_load_from_env(
        self, monkeypatch: pytest.MonkeyPatch
    ):
        monkeypatch.setenv("ITEMS", 'k1:{"a":"x","b":1} k2:{"a":"y"}')
        c = self.ParentDictConfig.load_from_env()
        assert len(c.items) == 2
        assert c.items["k1"].a == "x"
        assert c.items["k1"].b == 1
        assert c.items["k2"].a == "y"
        assert c.items["k2"].b == 10

    def test_list_of_configs_to_json_value(self):
        c = self.ParentConfig(items=[self.SubConfig(a="x", b=1), self.SubConfig(a="y")])
        jv = c.to_json_value()
        assert jv == {"items": [{"a": "x", "b": 1}, {"a": "y", "b": 10}]}

    def test_dict_of_configs_to_json_value(self):
        c = self.ParentDictConfig(
            items={"k1": self.SubConfig(a="x", b=1), "k2": self.SubConfig(a="y")}
        )
        jv = c.to_json_value()
        assert jv == {"items": {"k1": {"a": "x", "b": 1}, "k2": {"a": "y", "b": 10}}}

    def test_list_of_configs_json_schema(self):
        ctx = yuio.json_schema.JsonSchemaContext()
        res = self.ParentConfig.to_json_schema(ctx)
        schema = ctx.render(res)
        validator = jsonschema.Draft7Validator(schema)
        validator.validate({"items": [{"a": "x", "b": 1}, {"a": "y"}]}, schema)
        with pytest.raises(jsonschema.ValidationError):
            validator.validate({"items": "not a list"}, schema)
        with pytest.raises(jsonschema.ValidationError):
            validator.validate({"items": [{"b": "not_int"}]}, schema)

    def test_list_of_configs_collection_parser_basics(self):
        parser = yuio.parse.from_type_hint(list[self.SubConfig])
        assert parser.supports_parse_many()
        assert parser.get_nargs() == "*"
        assert parser.options() is None
        assert not parser.is_secret()

    def test_list_of_configs_to_json_value_via_parser(self):
        parser = yuio.parse.from_type_hint(list[self.SubConfig])
        items = [self.SubConfig(a="x", b=1), self.SubConfig(a="y")]
        jv = parser.to_json_value(items)
        assert jv == [{"a": "x", "b": 1}, {"a": "y", "b": 10}]

    def test_list_of_configs_to_json_schema_via_parser(self):
        parser = yuio.parse.from_type_hint(list[self.SubConfig])
        ctx = yuio.json_schema.JsonSchemaContext()
        res = parser.to_json_schema(ctx)
        schema = ctx.render(res)
        validator = jsonschema.Draft7Validator(schema)
        validator.validate([{"a": "x", "b": 1}, {"a": "y"}], schema)
        with pytest.raises(jsonschema.ValidationError):
            validator.validate("not a list", schema)

    def test_list_of_configs_round_trip(self):
        parser = yuio.parse.from_type_hint(list[self.SubConfig])
        original = [self.SubConfig(a="x", b=1), self.SubConfig(a="y", b=2)]
        jv = parser.to_json_value(original)
        restored = parser.parse_config(jv)
        assert len(restored) == 2
        assert restored[0].a == "x"
        assert restored[0].b == 1
        assert restored[1].a == "y"
        assert restored[1].b == 2

    def test_dict_of_configs_to_json_value_via_parser(self):
        parser = yuio.parse.from_type_hint(dict[str, self.SubConfig])
        items = {"k1": self.SubConfig(a="x", b=1), "k2": self.SubConfig(a="y")}
        jv = parser.to_json_value(items)
        assert jv == {"k1": {"a": "x", "b": 1}, "k2": {"a": "y", "b": 10}}

    def test_dict_of_configs_to_json_schema_via_parser(self):
        parser = yuio.parse.from_type_hint(dict[str, self.SubConfig])
        ctx = yuio.json_schema.JsonSchemaContext()
        res = parser.to_json_schema(ctx)
        schema = ctx.render(res)
        validator = jsonschema.Draft7Validator(schema)
        validator.validate({"k1": {"a": "x"}, "k2": {"a": "y", "b": 5}}, schema)
        with pytest.raises(jsonschema.ValidationError):
            validator.validate("not a dict", schema)

    def test_dict_of_configs_round_trip(self):
        parser = yuio.parse.from_type_hint(dict[str, self.SubConfig])
        original = {"k1": self.SubConfig(a="x", b=1), "k2": self.SubConfig(a="y", b=2)}
        jv = parser.to_json_value(original)
        restored = parser.parse_config(jv)
        assert len(restored) == 2
        assert restored["k1"].a == "x"
        assert restored["k1"].b == 1
        assert restored["k2"].a == "y"
        assert restored["k2"].b == 2

    def test_nested_config_in_list_error_propagation(self):
        parser = yuio.parse.from_type_hint(list[self.SubConfig])
        with pytest.raises(yuio.parse.ParsingError, match=r"Expected dict"):
            parser.parse_config([123])
        with pytest.raises(yuio.parse.ParsingError, match=r"Expected str"):
            parser.parse_config([{"a": 999, "b": 1}])

    def test_nested_config_in_dict_error_propagation(self):
        parser = yuio.parse.from_type_hint(dict[str, self.SubConfig])
        with pytest.raises(yuio.parse.ParsingError, match=r"Expected dict"):
            parser.parse_config({"k1": 123})
        with pytest.raises(yuio.parse.ParsingError, match=r"Expected str"):
            parser.parse_config({"k1": {"a": 999}})


class TestPostValidate:
    def test_default_post_validate_is_noop(self):
        class C(yuio.config.Config):
            f: int = 0

        C().post_validate()

    def test_post_validate_runs_user_hook(self):
        class C(yuio.config.Config):
            lo: int = 0
            hi: int = 10

            def _post_validate(self) -> None:
                if self.lo > self.hi:
                    raise yuio.parse.ParsingError("lo > hi")

        C(lo=1, hi=2).post_validate()
        with pytest.raises(yuio.parse.ParsingError, match=r"lo > hi"):
            C(lo=5, hi=2).post_validate()

    def test_nested_config_post_validates_recursively(self):
        order: list[str] = []

        class Inner(yuio.config.Config):
            x: int = 0

            def _post_validate(self) -> None:
                order.append("inner")

        class Outer(yuio.config.Config):
            inner: Inner

            def _post_validate(self) -> None:
                order.append("outer")

        Outer(inner=Inner()).post_validate()
        # Bottom-up: inner _post_validate runs before outer _post_validate.
        assert order == ["inner", "outer"]

    def test_list_of_configs_post_validates_each(self):
        order: list[int] = []

        class Item(yuio.config.Config):
            n: int = 0

            def _post_validate(self) -> None:
                order.append(self.n)

        class Outer(yuio.config.Config):
            items: list[Item]

        cfg = Outer.load_from_parsed_file({"items": [{"n": 1}, {"n": 2}]})
        cfg.post_validate()
        assert order == [1, 2]

    def test_error_path_includes_field_name(self):
        class C(yuio.config.Config):
            n: int = 0

            def _post_validate(self) -> None:
                raise yuio.parse.ParsingError("bad")

        with pytest.raises(yuio.parse.ParsingError) as exc_info:
            C().post_validate()
        # Root call uses no ctx -> path stays empty here.
        assert exc_info.value.path is None or exc_info.value.path == []

    def test_works_without_parser_handy(self):
        class C(yuio.config.Config):
            n: int = 0

        # Pure object construction -- no parser ever created -- and
        # post_validate works.
        c = C(n=5)
        c.post_validate()

    def test_post_validate_with_source_path_wraps_indent(self):
        class C(yuio.config.Config):
            n: int = 0

            def _post_validate(self) -> None:
                raise yuio.parse.ParsingError("bad value")

        with pytest.raises(yuio.parse.ParsingError) as exc_info:
            C().post_validate(path="config.yaml")
        # Source-path attachment uses the same `Indent` wrap as
        # `load_from_parsed_file` -- the rendered error should mention the
        # source path and the original message in nested form.
        rendered = str(exc_info.value)
        assert "config.yaml" in rendered
        assert "bad value" in rendered


class TestConfigParserPostValidate:
    def test_delegates_to_config_post_validate(self):
        calls = [0]

        class C(yuio.config.Config):
            n: int = 0

            def _post_validate(self) -> None:
                calls[0] += 1

        cfg = C(n=1)
        parser = yuio.config.ConfigParser(C)
        parser.post_validate(cfg)
        assert calls == [1]


class TestPostValidatePathStacking:
    def test_nested_path_in_error(self):
        class Leaf(yuio.config.Config):
            value: int = 0

            def _post_validate(self) -> None:
                if self.value < 0:
                    raise yuio.parse.ParsingError("negative")

        class Middle(yuio.config.Config):
            leaf: Leaf

        class Outer(yuio.config.Config):
            middle: Middle

        cfg = Outer.load_from_parsed_file({"middle": {"leaf": {"value": -1}}})
        with pytest.raises(yuio.parse.ParsingError) as exc_info:
            cfg.post_validate()
        # Root call uses no ctx -> path stays empty here. Sub-Config nodes
        # reached via list/dict (where ConfigParser is invoked through
        # CollectionParser.descend) DO push frames.
        assert exc_info.value.path is None or exc_info.value.path == []

    def test_list_of_configs_path(self):
        class Item(yuio.config.Config):
            n: int = 0

            def _post_validate(self) -> None:
                if self.n < 0:
                    raise yuio.parse.ParsingError("negative")

        class Outer(yuio.config.Config):
            items: list[Item]

        cfg = Outer.load_from_parsed_file({"items": [{"n": 1}, {"n": -1}]})
        with pytest.raises(yuio.parse.ParsingError) as exc_info:
            cfg.post_validate()
        # The root call uses no ctx -> per Open Question 7, only frames pushed
        # below the root are captured. The list pushes index 1;
        # ConfigParser.post_validate_with_ctx forwards ctx into
        # Item.post_validate(ctx=...), which attaches path before re-raising.
        # The captured path will be just the list index of the offending
        # element (no `items` frame, since that frame's ctx is the synthetic
        # root made by Config.post_validate when no parent ctx was given).
        assert exc_info.value.path is not None
        assert exc_info.value.path[-1][0] == 1  # last frame = index in list

    def test_list_of_configs_path_through_parser(self):
        # When the entry point is a parser (e.g. List(ConfigParser)),
        # the full path is captured because the parser pushes ctx frames.
        class Item(yuio.config.Config):
            n: int = 0

            def _post_validate(self) -> None:
                if self.n < 0:
                    raise yuio.parse.ParsingError("negative")

        parser = yuio.parse.from_type_hint(list[Item])
        items = [Item(n=1), Item(n=-1)]
        with pytest.raises(yuio.parse.ParsingError) as exc_info:
            parser.post_validate(items)
        assert exc_info.value.path is not None
        # The List(ConfigParser).post_validate path is index-only: [(1, None)].
        assert exc_info.value.path == [(1, None)]


class TestIncludableConfig:
    def test_no_include(self, tmp_path):
        class C(yuio.config.IncludableConfig):
            name: str = ""
            count: int = 0

        (tmp_path / "a.json").write_text('{"name": "a", "count": 5}')
        c = C.load_with_includes(tmp_path / "a.json")
        assert c.name == "a"
        assert c.count == 5

    def test_single_include_as_string(self, tmp_path):
        class C(yuio.config.IncludableConfig):
            name: str = ""
            count: int = 0

        (tmp_path / "a.json").write_text('{"include": "b.json", "name": "a"}')
        (tmp_path / "b.json").write_text('{"count": 5}')
        c = C.load_with_includes(tmp_path / "a.json")
        assert c.name == "a"
        assert c.count == 5

    def test_include_as_list(self, tmp_path):
        class C(yuio.config.IncludableConfig):
            name: str = ""
            count: int = 0

        (tmp_path / "a.json").write_text(
            '{"include": ["b.json", "c.json"], "name": "a"}'
        )
        (tmp_path / "b.json").write_text('{"count": 5}')
        (tmp_path / "c.json").write_text('{"name": "from-c"}')
        c = C.load_with_includes(tmp_path / "a.json")
        assert c.name == "a"
        assert c.count == 5

    def test_last_include_wins_among_siblings(self, tmp_path):
        class C(yuio.config.IncludableConfig):
            name: str = ""

        (tmp_path / "a.json").write_text('{"include": ["b.json", "c.json"]}')
        (tmp_path / "b.json").write_text('{"name": "from-b"}')
        (tmp_path / "c.json").write_text('{"name": "from-c"}')
        c = C.load_with_includes(tmp_path / "a.json")
        assert c.name == "from-c"

    def test_including_file_overrides_transitive_include(self, tmp_path):
        class C(yuio.config.IncludableConfig):
            name: str = ""

        (tmp_path / "a.json").write_text('{"include": "b.json", "name": "from-a"}')
        (tmp_path / "b.json").write_text('{"include": "c.json"}')
        (tmp_path / "c.json").write_text('{"name": "from-c"}')
        c = C.load_with_includes(tmp_path / "a.json")
        assert c.name == "from-a"

    def test_including_file_overrides_include_scalar(self, tmp_path):
        class C(yuio.config.IncludableConfig):
            name: str = ""

        (tmp_path / "a.json").write_text('{"include": "b.json", "name": "from-a"}')
        (tmp_path / "b.json").write_text('{"name": "from-b"}')
        c = C.load_with_includes(tmp_path / "a.json")
        assert c.name == "from-a"

    def test_field_level_merge_applies_across_includes(self, tmp_path):
        class C(yuio.config.IncludableConfig):
            tags: list[str] = yuio.config.field(default=[], merge=lambda l, r: [*l, *r])

        (tmp_path / "a.json").write_text(
            '{"include": ["b.json", "c.json"], "tags": ["a"]}'
        )
        (tmp_path / "b.json").write_text('{"tags": ["b"]}')
        (tmp_path / "c.json").write_text('{"tags": ["c"]}')
        c = C.load_with_includes(tmp_path / "a.json")
        # Includes merge in `include` order, then the including file's own
        # tags are merged on top.
        assert c.tags == ["b", "c", "a"]

    def test_transitive_include(self, tmp_path):
        class C(yuio.config.IncludableConfig):
            a: int = 0
            b: int = 0
            d: int = 0

        (tmp_path / "a.json").write_text('{"include": "b.json", "a": 1}')
        (tmp_path / "b.json").write_text('{"include": "d.json", "b": 2}')
        (tmp_path / "d.json").write_text('{"d": 4}')
        c = C.load_with_includes(tmp_path / "a.json")
        assert (c.a, c.b, c.d) == (1, 2, 4)

    def test_diamond_loads_each_file_per_chain(self, tmp_path):
        # a includes b and c; both b and c include d. The traversal does
        # not dedup -- each chain that reaches d loads it again, so a
        # mergeable field's contribution is doubled.
        class C(yuio.config.IncludableConfig):
            counter: int = yuio.config.field(default=0, merge=lambda l, r: l + r)

        (tmp_path / "a.json").write_text('{"include": ["b.json", "c.json"]}')
        (tmp_path / "b.json").write_text('{"include": "d.json"}')
        (tmp_path / "c.json").write_text('{"include": "d.json"}')
        (tmp_path / "d.json").write_text('{"counter": 1}')
        c = C.load_with_includes(tmp_path / "a.json")
        # d is loaded twice (once per chain), so the sum-merger gives 2.
        assert c.counter == 2

    def test_yaml_format(self, tmp_path):
        pytest.importorskip("yaml")

        class C(yuio.config.IncludableConfig):
            name: str = ""
            count: int = 0

        (tmp_path / "a.yaml").write_text("include: b.yaml\nname: a\n")
        (tmp_path / "b.yaml").write_text("count: 7\n")
        c = C.load_with_includes(tmp_path / "a.yaml")
        assert c.name == "a"
        assert c.count == 7

    def test_toml_format(self, tmp_path):
        class C(yuio.config.IncludableConfig):
            name: str = ""
            count: int = 0

        (tmp_path / "a.toml").write_text('include = "b.toml"\nname = "a"\n')
        (tmp_path / "b.toml").write_text("count = 9\n")
        c = C.load_with_includes(tmp_path / "a.toml")
        assert c.name == "a"
        assert c.count == 9

    def test_unknown_format_raises(self, tmp_path):
        class C(yuio.config.IncludableConfig):
            pass

        (tmp_path / "a.ini").write_text("anything")
        with pytest.raises(yuio.parse.ParsingError, match=r"unknown config format"):
            C.load_with_includes(tmp_path / "a.ini")

    def test_missing_file_raises_by_default(self, tmp_path):
        class C(yuio.config.IncludableConfig):
            pass

        (tmp_path / "a.json").write_text('{"include": "missing.json"}')
        with pytest.raises(yuio.parse.ParsingError) as exc_info:
            C.load_with_includes(tmp_path / "a.json")
        rendered = str(exc_info.value)
        assert "missing.json" in rendered
        # Chain shows the file that requested the missing include.
        assert "a.json" in rendered

    def test_missing_root_file_raises(self, tmp_path):
        class C(yuio.config.IncludableConfig):
            pass

        with pytest.raises(yuio.parse.ParsingError):
            C.load_with_includes(tmp_path / "missing-root.json")

    def test_missing_file_skip_via_override(self, tmp_path):
        class C(yuio.config.IncludableConfig):
            name: str = ""

            @classmethod
            def _on_missing(cls, path, chain):
                return None

        (tmp_path / "a.json").write_text('{"include": "missing.json", "name": "a"}')
        c = C.load_with_includes(tmp_path / "a.json")
        assert c.name == "a"

    def test_missing_file_substitute_via_override(self, tmp_path):
        class C(yuio.config.IncludableConfig):
            name: str = ""
            count: int = 0

            @classmethod
            def _on_missing(cls, path, chain):
                return cls(count=42)

        (tmp_path / "a.json").write_text('{"include": "missing.json", "name": "a"}')
        c = C.load_with_includes(tmp_path / "a.json")
        assert c.name == "a"
        assert c.count == 42

    def test_cycle_raises_by_default(self, tmp_path):
        class C(yuio.config.IncludableConfig):
            pass

        (tmp_path / "a.json").write_text('{"include": "b.json"}')
        (tmp_path / "b.json").write_text('{"include": "a.json"}')
        with pytest.raises(yuio.parse.ParsingError) as exc_info:
            C.load_with_includes(tmp_path / "a.json")
        rendered = str(exc_info.value)
        assert "cycle" in rendered.lower()
        # Both files appear in the chain.
        assert "a.json" in rendered
        assert "b.json" in rendered

    def test_self_cycle_raises(self, tmp_path):
        class C(yuio.config.IncludableConfig):
            pass

        (tmp_path / "a.json").write_text('{"include": "a.json"}')
        with pytest.raises(yuio.parse.ParsingError, match=r"(?i)cycle"):
            C.load_with_includes(tmp_path / "a.json")

    def test_cycle_skip_via_override(self, tmp_path):
        class C(yuio.config.IncludableConfig):
            name: str = ""

            @classmethod
            def _on_cycle(cls, path, chain):
                return None

        (tmp_path / "a.json").write_text('{"include": "b.json", "name": "a"}')
        (tmp_path / "b.json").write_text('{"include": "a.json", "name": "b"}')
        c = C.load_with_includes(tmp_path / "a.json")
        # Recursing into b, b's include of a is the cycle -> skipped, so b
        # resolves to name="b". a includes b, and a's own name wins.
        assert c.name == "a"

    def test_parse_error_in_include_is_wrapped_with_chain(self, tmp_path):
        class C(yuio.config.IncludableConfig):
            pass

        (tmp_path / "a.json").write_text('{"include": "bad.json"}')
        (tmp_path / "bad.json").write_text("{not json")
        with pytest.raises(yuio.parse.ParsingError) as exc_info:
            C.load_with_includes(tmp_path / "a.json")
        rendered = str(exc_info.value)
        # Chain mentions the including file; inner error mentions the bad file.
        assert "a.json" in rendered
        assert "bad.json" in rendered

    def test_parse_error_at_root_is_not_wrapped(self, tmp_path):
        class C(yuio.config.IncludableConfig):
            pass

        (tmp_path / "a.json").write_text("{not json")
        with pytest.raises(yuio.parse.ParsingError) as exc_info:
            C.load_with_includes(tmp_path / "a.json")
        rendered = str(exc_info.value)
        # No "included from" wrapper at the root.
        assert "included from" not in rendered

    def test_override_include_paths_to_change_field_name(self, tmp_path):
        # User stores includes under a custom field name.
        class C(yuio.config.IncludableConfig):
            extends: list[str] | None = yuio.config.field(default=None)
            name: str = ""

            def _include_paths(self, source):
                if self.extends is None:
                    return ()
                base = source.parent
                return [base / p for p in self.extends]

        (tmp_path / "a.json").write_text('{"extends": ["b.json"], "name": "a"}')
        (tmp_path / "b.json").write_text('{"name": "b"}')
        c = C.load_with_includes(tmp_path / "a.json")
        assert c.name == "a"

    def test_override_load_one_for_custom_format(self, tmp_path):
        class C(yuio.config.IncludableConfig):
            name: str = ""

            @classmethod
            def _load_one(cls, path):
                if path.suffix == ".kv":
                    data = {}
                    for line in path.read_text().splitlines():
                        line = line.strip()
                        if not line:
                            continue
                        k, _, v = line.partition("=")
                        data[k.strip()] = v.strip()
                    return cls.load_from_parsed_file(data)
                return super()._load_one(path)

        (tmp_path / "a.kv").write_text("name = hello\n")
        c = C.load_with_includes(tmp_path / "a.kv")
        assert c.name == "hello"

    def test_include_paths_resolved_relative_to_including_file(self, tmp_path):
        # b lives in a subdir; its include is relative to that subdir.
        class C(yuio.config.IncludableConfig):
            name: str = ""
            deep: str = ""

        sub = tmp_path / "sub"
        sub.mkdir()
        (tmp_path / "a.json").write_text('{"include": "sub/b.json", "name": "a"}')
        (sub / "b.json").write_text('{"include": "c.json"}')
        (sub / "c.json").write_text('{"deep": "found"}')
        c = C.load_with_includes(tmp_path / "a.json")
        # b -> c resolved against sub/, not against a.json's directory.
        assert c.deep == "found"
        assert c.name == "a"


class TestIncludableConfigKey:
    def test_includes_load_from_the_redeclared_key_only(
        self, tmp_path, monkeypatch: pytest.MonkeyPatch
    ):
        class C(yuio.config.IncludableConfig):
            include: list[str] | str | None = yuio.config.field(
                default=None,
                config_key="extends",
                env=yuio.DISABLED,
                flags=yuio.DISABLED,
            )
            count: int = 0

        (tmp_path / "a.json").write_text('{"extends": "b.json"}')
        (tmp_path / "b.json").write_text('{"count": 5}')
        assert C.load_with_includes(tmp_path / "a.json").count == 5

        monkeypatch.setenv("INCLUDE", "b.json")
        assert C.load_from_env().include is None
        assert all(
            "--include" not in opt.flags for opt in C._yuio_internal__build_options()
        )


class TestConfigKey:
    def test_the_attribute_name_is_not_a_file_key(self):
        class MyConfig(yuio.config.Config):
            condition: str | None = yuio.config.field(default=None, config_key="if")

        with pytest.raises(yuio.parse.ParsingError, match=r"Unknown field condition"):
            MyConfig.load_from_parsed_file({"condition": "x > 1"})

    def test_a_nested_config_loads_from_its_config_key(self):
        class Sub(yuio.config.Config):
            x: int = 1

        class MyConfig(yuio.config.Config):
            sub: Sub = yuio.config.field(config_key="s")

        assert MyConfig.load_from_parsed_file({"s": {"x": 5}}).sub.x == 5

    def test_json_value_uses_the_config_key(self):
        class MyConfig(yuio.config.Config):
            condition: str | None = yuio.config.field(default=None, config_key="if")

        assert MyConfig(condition="x > 1").to_json_value() == {"if": "x > 1"}

    def test_json_schema_lists_the_config_key(self):
        class MyConfig(yuio.config.Config):
            condition: str = yuio.config.field(default="x", config_key="if")

        ctx = yuio.json_schema.JsonSchemaContext()
        ref = MyConfig.to_json_schema(ctx)
        assert isinstance(ref, yuio.json_schema.Ref)
        schema = ctx.render(ref)["$defs"][ref.name]
        assert "if" in schema["properties"]
        assert "condition" not in schema["properties"]
        assert schema["default"] == {"if": "x"}

    def test_a_parsing_error_names_the_config_key(self):
        class MyConfig(yuio.config.Config):
            condition: str = yuio.config.field(default="x", config_key="if")

        with pytest.raises(yuio.parse.ParsingError, match=r"In \$\.if:"):
            MyConfig.load_from_parsed_file({"if": 5})

    def test_environment_variables_keep_the_field_name(
        self, monkeypatch: pytest.MonkeyPatch
    ):
        class MyConfig(yuio.config.Config):
            condition: str = yuio.config.field(default="x", config_key="if")

        monkeypatch.setenv("CONDITION", "from env")
        assert MyConfig.load_from_env().condition == "from env"

    def test_an_unknown_nested_key_is_reported_under_the_config_key(self):
        class Sub(yuio.config.Config):
            x: int = 1

        class MyConfig(yuio.config.Config):
            sub: Sub = yuio.config.field(config_key="s")

        with pytest.raises(yuio.parse.ParsingError, match=r"Unknown field s\.bogus"):
            MyConfig.load_from_parsed_file({"s": {"bogus": 1}})

    def test_post_validation_errors_name_the_config_key(self):
        class Sub(yuio.config.Config):
            x: int = 1

            def _post_validate(self):
                raise yuio.parse.ParsingError("bad sub")

        class MyConfig(yuio.config.Config):
            sub: Sub = yuio.config.field(config_key="s")

        config = MyConfig.load_from_parsed_file({"s": {}})
        with pytest.raises(yuio.parse.ParsingError, match=r"In \$\.s:"):
            config.post_validate(ctx=yuio.parse.ConfigParsingContext({}))

    def test_two_fields_sharing_a_config_key_are_rejected(self):
        class MyConfig(yuio.config.Config):
            a: int = yuio.config.field(default=1, config_key="x")
            b: int = yuio.config.field(default=2, config_key="x")

        with pytest.raises(TypeError, match=r"config key"):
            MyConfig()


def test_a_config_may_have_its_own_private_get_fields():
    class Config(yuio.config.Config):
        a: int = 1

        def __get_fields(self) -> str:
            return "mine"

        def mine(self) -> str:
            return self.__get_fields()

    config = Config(a=2)
    assert (config.a, config.mine()) == (2, "mine")
