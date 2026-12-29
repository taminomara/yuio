from __future__ import annotations

import ast
import importlib
import importlib.util
import pathlib
import shutil
import subprocess
import sys
import textwrap
import types
from collections.abc import Iterator
from importlib.machinery import SourceFileLoader

import pytest
from pytest_regressions.file_regression import FileRegressionFixture

import typing
import yuio._typing
from typing import Any

ROOT = pathlib.Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "scripts" / "make_stubs"
CASES = ROOT / "test" / "regression_data" / "test_make_stubs"


def text(source: str) -> str:
    return textwrap.dedent(source).lstrip("\n")


def write_package(root: pathlib.Path, files: dict[str, str]) -> None:
    for name, source in {"__init__.py": "__all__ = []\n", **files}.items():
        file = root / "pkg" / name
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(text(source), encoding="utf-8")


def make_stubs(
    src: pathlib.Path | str, out: pathlib.Path | str, cwd: pathlib.Path
) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, SCRIPT, src, out],
        cwd=cwd,
        check=False,
        capture_output=True,
        encoding="utf-8",
    )


@pytest.mark.parametrize(
    "case",
    sorted(m.parent.relative_to(CASES).as_posix() for m in CASES.glob("*/*/m.py")),
)
def test_golden_files(
    case: str, tmp_path: pathlib.Path, file_regression: FileRegressionFixture
):
    """
    Each folder has a package, stubs that it gets and everything that's printed.

    """

    golden = CASES / case
    outputs = ("*.pyi", "output.txt")
    shutil.copytree(golden, tmp_path / "pkg", ignore=shutil.ignore_patterns(*outputs))
    (tmp_path / "pkg" / "__init__.py").write_text("__all__ = []\n")

    result = make_stubs("pkg", "out", tmp_path)

    has_problems = case.startswith("problems/")
    assert result.returncode == (1 if has_problems else 0), result.stderr
    out = tmp_path / "out"
    actual = {
        file.relative_to(out): file.read_text(encoding="utf-8")
        for file in out.rglob("*.pyi")
        if file != out / "__init__.pyi"
    }
    if output := result.stdout + result.stderr:
        actual[pathlib.Path("output.txt")] = output
    expected = {f.relative_to(golden) for name in outputs for f in golden.rglob(name)}
    assert expected <= actual.keys()
    for file, contents in actual.items():
        file_regression.check(
            contents,
            encoding="utf-8",
            basename=(case / file.with_suffix("")).as_posix(),
            extension=file.suffix,
        )


def test_source_must_be_a_package(tmp_path: pathlib.Path):
    result = make_stubs("pkg", "out", tmp_path)

    assert result.stderr.endswith("error: pkg is not a package\n")
    assert result.returncode == 2


def test_problems_leave_old_stubs_alone(tmp_path: pathlib.Path):
    write_package(tmp_path, {"m.py": "__all__ = ['x']\nx = 1\n"})
    out = tmp_path / "out"
    out.mkdir()
    (out / "m.pyi").write_text("old")

    assert make_stubs("pkg", "out", tmp_path).returncode == 1
    assert {f.name: f.read_text() for f in out.iterdir()} == {"m.pyi": "old"}


def test_byte_order_mark(tmp_path: pathlib.Path):
    write_package(tmp_path, {"m.py": "\ufeff__all__ = []\n"})

    assert make_stubs("pkg", "out", tmp_path).returncode == 0
    assert (tmp_path / "out" / "m.pyi").read_bytes().decode() == text("""
        # Generated from pkg/m.py.

        __all__ = []
    """)


def test_absolute_paths_from_another_folder(tmp_path: pathlib.Path):
    write_package(tmp_path, {"sub/__init__.py": "__all__ = []\n", "_private.py": ""})
    cwd = tmp_path / "elsewhere"
    cwd.mkdir()

    result = make_stubs(tmp_path / "pkg", tmp_path / "new" / "out", cwd)

    assert (result.returncode, result.stderr) == (0, "")
    out = tmp_path / "new" / "out"
    assert {f.relative_to(out).as_posix() for f in out.rglob("*") if f.is_file()} == {
        "__init__.pyi",
        "sub/__init__.pyi",
    }
    assert (out / "sub" / "__init__.pyi").read_text() == text("""
        # Generated from pkg/sub/__init__.py.

        __all__ = []
    """)


@pytest.fixture(scope="module")
def stubbed(tmp_path_factory: pytest.TempPathFactory) -> pathlib.Path:
    """Folder with yuio that has stubs, like the installed one."""

    root = tmp_path_factory.mktemp("stubbed")
    ignore = shutil.ignore_patterns("__pycache__")
    shutil.copytree(ROOT / "yuio", root / "yuio", ignore=ignore)
    result = make_stubs("yuio", root / "yuio", ROOT)
    assert (result.returncode, result.stderr) == (0, "")
    return root


def test_yuio(stubbed: pathlib.Path):
    assert (stubbed / "yuio" / "io.pyi").is_file()


@pytest.mark.parametrize(
    ("code", "expect"),
    [
        pytest.param(
            """
            import yuio.parse
            class Name(yuio.parse.Str): ...
            """,
            {
                "pyright": [(2, "reportCallIssue"), (2, "reportGeneralTypeIssues")],
                "ty": [(2, "missing-argument")],
                "pyrefly": [(2, "missing-argument")],
            },
            id="subclass-sealed",
        ),
        pytest.param(
            """
            import yuio.string
            class Url(yuio.string.Link): ...
            """,
            {
                "pyright": [(2, "reportGeneralTypeIssues")],
                "ty": [(2, "subclass-of-final-class")],
                "pyrefly": [(2, "invalid-inheritance")],
            },
            id="subclass-final",
        ),
        pytest.param(
            """
            import yuio.io
            yuio.io._streams_wrapped
            yuio.io.Task("x")._yuio_internal__widget
            """,
            {
                "pyright": [
                    (2, "reportAttributeAccessIssue"),
                    (3, "reportAttributeAccessIssue"),
                ],
                "ty": [(2, "missing-attribute"), (3, "missing-attribute")],
                "pyrefly": [(2, "missing-attribute"), (3, "missing-attribute")],
            },
            id="use-internal",
        ),
        pytest.param(
            """
            import yuio.widget
            yuio.widget.RenderContext(1, 2)
            """,
            {
                "pyright": [(2, "reportCallIssue")],
                "ty": [(2, "missing-argument"), (2, "too-many-positional-arguments")],
                "pyrefly": [
                    (2, "bad-argument-count"),
                    (2, "unexpected-positional-argument"),
                ],
            },
            id="create-internal",
        ),
        pytest.param(
            """
            from yuio import MISSING
            MISSING = 1
            """,
            {
                "pyright": [(2, "reportGeneralTypeIssues")],
                "ty": [(2, "invalid-assignment")],
                # pyrefly doesn't report it.
            },
            id="assign-final",
        ),
    ],
)
def test_misuse_is_an_error(assert_types, stubbed: pathlib.Path, code, expect):
    assert_types(code, expect=expect, root=stubbed)


def test_extending_yuio_is_allowed(assert_types, stubbed: pathlib.Path):
    assert_types(
        """
        import yuio.config
        import yuio.exec
        import yuio.io
        import yuio.parse
        import yuio.widget

        class Task(yuio.io.Task):
            def go(self) -> None:
                self._request_update()

        class TaskWidget(yuio.widget.Task):
            def _draw_task_progressbar(self, rc: yuio.widget.RenderContext) -> None:
                if self._progress is not None:
                    rc.write(f"{self._progress:.0%}")

        class ExecError(yuio.exec.ExecError): ...
        class ParsingError(yuio.parse.ParsingError): ...

        class Config(yuio.config.IncludableConfig):
            name: str = "x"

        Config()
        Config(name="y", include=["a.toml"])
        yuio.config.IncludableConfig()

        yuio.io.stderr.warning("hi")
        """,
        root=stubbed,
    )


@pytest.fixture(scope="module")
def script() -> types.ModuleType:
    loader = SourceFileLoader("make_stubs", str(SCRIPT))
    spec = importlib.util.spec_from_loader(loader.name, loader)
    assert spec
    module = importlib.util.module_from_spec(spec)
    # Dataclasses look for their module there.
    with pytest.MonkeyPatch.context() as patch:
        patch.setitem(sys.modules, loader.name, module)
        patch.setattr(sys, "dont_write_bytecode", True)
        loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def scopes(script: types.ModuleType) -> list[tuple[Any, Any]]:
    """Modules and classes as the script sees them, each with the one from Python."""

    result = []
    package = script.Package(ROOT / "yuio")
    has_sphinx = importlib.util.find_spec("sphinx")
    for module in package.modules.values():
        name = str(module.full_name)
        if has_sphinx or not name.startswith("yuio.ext.sphinx"):
            importlib.import_module(name)
            for scope in (module, *module.classes):
                if real := python_object(scope):
                    result.append((scope, real))
    return result


def python_object(symbol: Any) -> Any:
    """The object that a symbol stands for, or `None` if only type checkers know it."""

    parts = list(symbol.full_name.parts)
    if parts[0] == "typing_extensions":
        # At runtime, yuio takes most of these names from its own module.
        is_from_yuio = len(parts) == 1 or hasattr(yuio._typing, parts[1])
        parts[:1] = ["yuio", "_typing"] if is_from_yuio else ["typing"]
    for i in range(len(parts), 0, -1):
        try:
            found: Any = importlib.import_module(".".join(parts[:i]))
        except ImportError:
            continue
        for part in parts[i:]:
            found = getattr(found, part, None)
        return found
    return None


def test_base_classes_are_the_same_as_in_python(scopes: list[tuple[Any, Any]]):
    classes = {
        real: scope
        for scope, real in scopes
        if isinstance(real, type)
        and f"{real.__module__}.{real.__qualname__}" == str(scope.full_name)
    }
    assert len(classes) > 300

    wrong = {}
    for real, scope in classes.items():
        theirs = [classes[base] for base in real.__mro__ if base in classes]
        if scope.mro != theirs:
            found = scope.mro, theirs
            wrong[str(scope.full_name)] = [
                [str(x.full_name) for x in mro] for mro in found
            ]
    assert not wrong


def test_markers_are_the_same_as_in_python(
    script: types.ModuleType, scopes: list[tuple[Any, Any]]
):
    markers = {
        script.FINAL_DECORATOR: "__final__",
        script.OPEN: "__yuio_open__",
        script.SEALED: "__yuio_sealed__",
        script.INTERNAL_INIT: "__yuio_internal_init__",
    }
    seen = set()
    for scope, real in scopes:
        if isinstance(real, type):
            ours = markers.keys() & set(scope.decorators)
            theirs = {name for name, attr in markers.items() if attr in vars(real)}
            assert ours == theirs, scope.full_name
            seen |= ours
    assert seen == markers.keys()


def test_all_field_functions_are_known(
    script: types.ModuleType, scopes: list[tuple[Any, Any]]
):
    functions = {
        f"{function.__module__}.{function.__qualname__}"
        for _, real in scopes
        for function in getattr(real, "__dataclass_transform__", {}).get(
            "field_specifiers", ()
        )
    }

    assert functions
    assert functions <= set(map(str, script.FIELD_FUNCTIONS))


def named_types(script: types.ModuleType, node: ast.stmt) -> Iterator[Any]:
    """Names in annotations, base classes and decorators of a definition."""

    parts = [*getattr(node, "decorator_list", ()), *getattr(node, "bases", ())]
    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
        parts += [
            *(x.annotation for x in ast.walk(node.args) if isinstance(x, ast.arg))
        ]
        parts.append(node.returns)
    elif isinstance(node, ast.AnnAssign):
        parts.append(node.annotation)
    for part in filter(None, parts):
        for expression in ast.walk(part):
            if name := script.DottedName.from_node(expression):
                yield name


def test_names_mean_the_same_as_in_python(
    script: types.ModuleType, scopes: list[tuple[Any, Any]]
):
    checked = 0
    wrong = []
    for scope, real in scopes:
        module = vars(sys.modules[str(scope.module.full_name)])
        for node in dict.fromkeys(binding.node for binding in scope.bindings):
            for name in named_types(script, node):
                try:
                    theirs = eval(str(name), dict(module), dict(vars(real)))
                except (AttributeError, NameError):
                    # Only type checkers know this name.
                    continue
                if theirs is typing:
                    # The script looks up names from both modules in one place.
                    theirs = yuio._typing
                symbol = scope.resolve(name)
                ours = python_object(symbol) if symbol else None
                checked += 1
                if ours is not theirs and ours != theirs:
                    where = f"{scope.full_name}:{node.lineno}: {name}"
                    wrong.append((where, ours, theirs))
    assert checked > 5000
    assert not wrong


def test_public_names_are_the_same_as_in_python(scopes: list[tuple[Any, Any]]):
    for scope, real in scopes:
        if isinstance(real, types.ModuleType) and scope.is_public:
            assert sorted(scope.exports) == sorted(real.__all__), scope.full_name
