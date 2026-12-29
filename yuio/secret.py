# Yuio project, MIT license.
#
# https://github.com/taminomara/yuio/
#
# You're free to copy this file to your project and edit it for your needs,
# just keep this copyright line please :3

"""
Utility types for working with secret data.

Using these types ensures that their values don't end up in error messages
or logs. This also causes :func:`yuio.io.ask` to use special widgets that don't
print entered text:

.. vhs:: /_tapes/secrets.tape
    :alt: Demonstration of the `ask` function with secret data.
    :width: 480
    :height: 240

.. autoclass:: SecretValue
    :members:

.. type:: SecretString
    :canonical: SecretValue[str]

    Convenience alias for secret strings.

"""

from __future__ import annotations

from dataclasses import dataclass

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import typing_extensions as _t
else:
    from yuio import _typing as _t

__all__ = [
    "SecretString",
    "SecretValue",
]

T_co = _t.TypeVar("T_co", covariant=True)


@_t.final
@dataclass(frozen=True, unsafe_hash=True, slots=True)
class SecretValue(_t.Generic[T_co]):
    """
    A simple wrapper that prevents inner value from accidentally leaking to logs
    or messages: it returns ``"***"`` when converted to string via
    :class:`str() <str>` or :func:`repr`.

    """

    data: T_co
    """
    Secret data.

    """

    @_t.override
    def __str__(self) -> str:
        return "***"

    @_t.override
    def __repr__(self) -> str:
        return f"{self.__class__.__name__}(***)"


SecretString: _t.TypeAlias = SecretValue[str]
"""
Convenience alias for secret string.

"""
