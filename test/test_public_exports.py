"""Verify every public name in every public module is in `__all__`.

A module is public unless a part of its path starts with `_` (`__init__.py`
excepted). A name needs listing unless it starts with `_`, is a submodule,
a `TypeVar` or `ParamSpec`, or comes from an import of something outside
the package.
"""

from __future__ import annotations

import ast
import importlib
import pathlib
import types
from collections.abc import Iterator

import pytest

from typing import ParamSpec, TypeVar

PACKAGE = "yuio"
# Module-scope names allowed outside `__all__`.
OBJ_ALLOWLIST = ["commit_id", "version_tuple", "version", "TYPE_CHECKING", "GROUP"]
# Subpackages that import an optional dependency.
OPTIONAL_DEPS = {"ext/sphinx": "sphinx"}

PACKAGE_ROOT = pathlib.Path(__file__).resolve().parent.parent / PACKAGE
PACKAGE_FILES = [
    file
    for file in sorted(PACKAGE_ROOT.rglob("*.py"))
    if not any(
        part.startswith("_") and part != "__init__.py"
        for part in file.relative_to(PACKAGE_ROOT).parts
    )
]


def _in_package(module: str) -> bool:
    return module == PACKAGE or module.startswith(PACKAGE + ".")


def _module_level(node: ast.AST) -> Iterator[ast.AST]:
    for child in ast.iter_child_nodes(node):
        if not isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            yield child
            yield from _module_level(child)


def _foreign_names(file: pathlib.Path) -> set[str]:
    names = set()
    for node in _module_level(ast.parse(file.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            names.update(
                alias.asname or alias.name.partition(".")[0]
                for alias in node.names
                if not _in_package(alias.name)
            )
        elif isinstance(node, ast.ImportFrom) and not (
            node.level or _in_package(node.module or "")
        ):
            names.update(alias.asname or alias.name for alias in node.names)
    return names


def _import(file: pathlib.Path) -> types.ModuleType:
    rel = file.relative_to(PACKAGE_ROOT)
    for prefix, dep in OPTIONAL_DEPS.items():
        if rel.as_posix().startswith(prefix + "/"):
            pytest.importorskip(dep)
    parts = rel.with_suffix("").parts
    if parts[-1] == "__init__":
        parts = parts[:-1]
    return importlib.import_module(".".join((PACKAGE, *parts)))


_IDS = [str(file.relative_to(PACKAGE_ROOT)) for file in PACKAGE_FILES]


@pytest.mark.parametrize("file", PACKAGE_FILES, ids=_IDS)
def test_export_consistency(file: pathlib.Path):
    module = _import(file)
    if not hasattr(module, "__all__"):
        raise AssertionError(
            f"public module {module.__name__} missing attribute __all__"
        )
    skip = set(module.__all__) | set(OBJ_ALLOWLIST) | _foreign_names(file)
    missing = {
        name
        for name, value in module.__dict__.items()
        if not name.startswith("_")
        and name not in skip
        and not isinstance(value, (types.ModuleType, TypeVar, ParamSpec))
    }
    if missing:
        raise AssertionError(
            "some items are missing from __all__: "
            + ", ".join(map(repr, sorted(missing)))
        )


@pytest.mark.parametrize("file", PACKAGE_FILES, ids=_IDS)
def test_no_stale_exports(file: pathlib.Path):
    module = _import(file)
    # `hasattr`, not `vars`: `stderr` and `stdout` come from `__getattr__`.
    stale = [
        name for name in getattr(module, "__all__", []) if not hasattr(module, name)
    ]

    if stale:
        raise AssertionError(
            "some items in __all__ don't exist: " + ", ".join(map(repr, stale))
        )
