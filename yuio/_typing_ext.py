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


_NO_DEFAULT = getattr(_t, "NoDefault", None)

_TYPE_VAR_TUPLE_TYPES = tuple(
    {
        cls
        for cls in (
            getattr(_typing, "TypeVarTuple", None),
            getattr(_t, "TypeVarTuple", None),
        )
        if cls is not None
    }
)


def substitute_type_alias(alias, args):
    # The aliased value with `alias[args]` filled into its type parameters.
    params = alias.__type_params__
    packs = [i for i, p in enumerate(params) if isinstance(p, _TYPE_VAR_TUPLE_TYPES)]
    if packs:
        # A `TypeVarTuple` takes whatever the other parameters leave over.
        (k,) = packs
        n_tail = len(params) - k - 1
        if len(args) < len(params) - 1:
            raise TypeError(
                f"{alias.__name__} takes at least {len(params) - 1} type arguments, "
                f"got {len(args)}"
            )
        mapping = dict(zip(params[:k], args[:k]))
        mapping[params[k]] = args[k : len(args) - n_tail]
        mapping.update(zip(params[k + 1 :], args[len(args) - n_tail :]))
    else:
        if len(args) > len(params):
            raise TypeError(
                f"{alias.__name__} takes {len(params)} type argument"
                f"{'s' if len(params) != 1 else ''}, got {len(args)}"
            )
        mapping = dict(zip(params, args))
        for param in params[len(args) :]:
            default = getattr(param, "__default__", _NO_DEFAULT)
            if default is _NO_DEFAULT or default is None:
                raise TypeError(
                    f"{alias.__name__} takes {len(params)} type argument"
                    f"{'s' if len(params) != 1 else ''}, got {len(args)}"
                )
            if default_params := getattr(default, "__parameters__", ()):
                default = default[tuple(mapping[p] for p in default_params)]
            mapping[param] = default
    value = alias.__value__
    if isinstance(value, _typing.TypeVar):
        return mapping[value]
    if value_params := getattr(value, "__parameters__", ()):
        filled = []
        for param in value_params:
            if isinstance(param, _TYPE_VAR_TUPLE_TYPES):
                filled.extend(mapping[param])
            else:
                filled.append(mapping[param])
        return value[tuple(filled)]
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
