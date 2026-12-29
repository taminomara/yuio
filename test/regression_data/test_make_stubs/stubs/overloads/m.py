import typing as _t

__all__ = ["get"]


@_t.overload
def get(x: int) -> int: ...
@_t.overload
def get(x: str) -> str: ...
def get(x):
    """
    Get it.

    """

    return x
