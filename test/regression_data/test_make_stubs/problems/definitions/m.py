import os
import sys
import typing as _t

__all__ = ["Menu", "Twice", "absent", "in_except", "in_if", "in_loop", "load"]
__all__ += ["in_with"]

if sys.version_info >= (3, 14):
    from string.templatelib import Template as _Template
else:
    class _Template: ...

if os.name == "nt":
    def in_if() -> None: ...

try:
    import json
except ImportError:
    def in_except() -> None: ...

for in_loop in range(3):
    pass

with open(os.devnull) as in_with:
    pass


@_t.final
class Twice: ...


@_t.final
class Twice:
    def __init__(self) -> None: ...

    def __init__(self, x: int) -> None: ...


def load(
    x: _Template, y: _Missing, z: _t.Literal["r"], *, mode: "a b" = "r"
) -> "dict[str, _Gone]": ...


@_t.final
class Menu:
    if os.name == "nt":
        size: int = 1

    def get(self) -> int: ...

    def get(self, x: int) -> int: ...

    @property
    def name(self) -> str: ...

    @name.setter
    def name(self, value: str) -> None: ...


from os import sep


def sep() -> None: ...


__all__ += ["sep"]
