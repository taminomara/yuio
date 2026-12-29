import typing as _t

__all__ = ["measure"]


class _Sized(_t.Protocol):
    _length: int
    _size = 0

    def _resize(self, size) -> None: ...


def measure(x: _Sized) -> None: ...
