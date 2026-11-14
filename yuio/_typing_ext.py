# Yuio project, MIT license.
#
# https://github.com/taminomara/yuio/
#
# You're free to copy this file to your project and edit it for your needs,
# just keep this copyright line please :3

# pyright: reportDeprecated=false
# ruff: noqa: F403, F405, I002

from __future__ import annotations

import abc as _abc
import re as _re
import types as _types

import typing as _typing
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import typing_extensions as _t
else:
    from yuio import _typing as _t


def is_union(origin):
    return origin is _t.Union or origin is _types.UnionType


# `typing_extensions` ships its own `TypeAliasType` on 3.12 and 3.13,
# while the `type` statement creates the `typing` one.
_TYPE_ALIAS_TYPES = tuple(
    {
        cls
        for cls in (
            getattr(_typing, "TypeAliasType", None),
            getattr(_t, "TypeAliasType", None),
        )
        if cls is not None
    }
)


def is_type_alias(ty):
    return isinstance(ty, _TYPE_ALIAS_TYPES)


def substitute_type_alias(alias, args):
    # The aliased value with `alias[args]` filled into its type parameters.
    params = alias.__type_params__
    if len(args) != len(params):
        raise TypeError(
            f"{alias.__name__} takes {len(params)} type arguments, got {len(args)}"
        )
    value = alias.__value__
    mapping = dict(zip(params, args))
    if isinstance(value, _typing.TypeVar):
        return mapping[value]
    if value_params := getattr(value, "__parameters__", ()):
        return value[tuple(mapping[param] for param in value_params)]
    return value


if TYPE_CHECKING:
    StrRePattern: _t.TypeAlias = _re.Pattern[str]
    StrReMatch: _t.TypeAlias = _re.Match[str]

else:
    try:
        StrRePattern = _re.Pattern[str]
        StrReMatch = _re.Match[str]
    except TypeError:
        StrRePattern = _re.Pattern
        StrReMatch = _re.Match


try:
    from typing import type_repr  # type: ignore
except ImportError:

    def type_repr(obj: _t.Any) -> str:
        # Better `type_repr` for older pythons.
        if origin := _t.get_origin(obj):
            return type_repr(origin) + type_repr(_t.get_args(obj))
        if isinstance(obj, (type, _types.FunctionType, _types.BuiltinFunctionType)):
            if obj.__module__ == "builtins":
                return obj.__qualname__
            return f"{obj.__module__}.{obj.__qualname__}"
        if obj is ...:
            return "..."
        if isinstance(obj, _types.FunctionType):
            return obj.__name__
        if isinstance(obj, tuple):
            # Special case for `repr` of types with `ParamSpec`:
            return "[" + ", ".join(type_repr(t) for t in obj) + "]"
        return repr(obj)


_T_contra = _t.TypeVar("_T_contra", contravariant=True)


class SupportsLt(_t.Protocol[_T_contra]):
    """
    Protocol for objects that can be compared to each other.

    """

    @_abc.abstractmethod
    def __lt__(self, other: _T_contra, /) -> bool: ...
