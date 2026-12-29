# Generated from pkg/m.py.

import typing as _t
import pkg.base
from pkg.base import Base

__all__ = ["A", "B", "C", "D"]

@_t.final
class A(Base, _yuio_sealed=True): ...

@_t.final
class B(pkg.base.Base, _yuio_sealed=True): ...

@_t.final
class C(pkg.base.Free): ...

@_t.final
class D(pkg.base._Middle, _yuio_sealed=True): ...
