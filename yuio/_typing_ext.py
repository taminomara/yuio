# Yuio project, MIT license.
#
# https://github.com/taminomara/yuio/
#
# You're free to copy this file to your project and edit it for your needs,
# just keep this copyright line please :3

# pyright: reportDeprecated=false

from __future__ import annotations

import abc as _abc
import re as _re
import sys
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
    return _fill_type_params(alias.__value__, _bind_type_params(alias, args))


def _is_type_var_tuple(param):
    return isinstance(param, _TYPE_VAR_TUPLE_TYPES)


def _bind_type_params(alias, args):
    # Each parameter gets an argument, its default, or, for a `TypeVarTuple`,
    # the arguments the parameters after it leave over.
    params = alias.__type_params__
    rest = list(args)
    bound = {}
    for i, param in enumerate(params):
        if _is_type_var_tuple(param):
            n = len(rest) - (len(params) - i - 1)
            if n < 0:
                raise _arity_error(alias, args)
            bound[param], rest = tuple(rest[:n]), rest[n:]
        elif rest:
            bound[param] = rest.pop(0)
        else:
            default = getattr(param, "__default__", _t.NoDefault)
            if default is _t.NoDefault:
                raise _arity_error(alias, args)
            bound[param] = _fill_type_params(default, bound)
    if rest:
        raise _arity_error(alias, args)
    return bound


def _fill_type_params(hint, bound):
    # `hint` with its bound type parameters replaced; an unbound one stays.
    if isinstance(hint, _typing.TypeVar):
        return bound.get(hint, hint)
    params = getattr(hint, "__parameters__", ())
    if not params:
        return hint
    filled = []
    for param in params:
        if _is_type_var_tuple(param):
            filled.extend(bound.get(param, (_t.Unpack[param],)))
        else:
            filled.append(bound.get(param, param))
    return hint[tuple(filled)]


def _arity_error(alias, args):
    params = alias.__type_params__
    n = sum(not _is_type_var_tuple(p) for p in params)
    bound = "at least " if n < len(params) else ""
    return TypeError(
        f"{alias.__name__} takes {bound}{n} type argument{'s' if n != 1 else ''}, "
        f"got {len(args)}"
    )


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


if sys.version_info >= (3, 14):
    from string.templatelib import Interpolation, Template
else:

    class Interpolation:
        value: object
        expression: str
        conversion: _t.Literal["a", "r", "s"] | None
        format_spec: str

        def __class_getitem__(cls, item: _t.Any) -> type[_t.Self]:
            return cls

    class Template:
        strings: tuple[str, ...]
        interpolations: tuple[Interpolation, ...]

    Interpolation.__module__ = "string.templatelib"
    Template.__module__ = "string.templatelib"


_T_contra = _t.TypeVar("_T_contra", contravariant=True)


class SupportsLt(_t.Protocol[_T_contra]):
    """
    Protocol for objects that can be compared to each other.

    """

    @_abc.abstractmethod
    def __lt__(self, other: _T_contra, /) -> bool: ...


_ClassT = _t.TypeVar("_ClassT", bound=type)


# Subclasses inherit the attributes set below, so look for them in `vars(cls)`.
def sealed(cls: _ClassT) -> _ClassT:
    """
    Only yuio subclasses this class.

    """

    cls.__yuio_sealed__ = True  # type: ignore
    return cls


def open(cls: _ClassT) -> _ClassT:
    """
    Users may subclass this class.

    """

    cls.__yuio_open__ = True  # type: ignore
    return cls


def internal_init(cls: _ClassT) -> _ClassT:
    """
    Only yuio creates instances of this class.

    """

    cls.__yuio_internal_init__ = True  # type: ignore
    return cls
