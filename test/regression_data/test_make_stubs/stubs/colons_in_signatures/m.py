import typing as _t

__all__ = ["f", "g", "h"]


def f(key: _t.Callable[[int], int] = lambda x: x, sep: str = ":") -> int:
    return 1


def g(
    a: dict[str, int],  # why: because
    b: str = "):",
) -> _t.Literal["a:b"]:
    """Do: it."""
    return "a:b"


def h(x: int = [1, 2, 3][1:][0]) -> None: return None
