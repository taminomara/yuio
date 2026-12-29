__all__ = ["a", "b", "c", "d"]


def a() -> int:  # pyright: ignore[reportReturnType]
    pass


def b() -> int:  # ty: ignore[invalid-return-type]
    pass


def c() -> int:  # pyrefly: ignore[bad-return]
    pass


def d() -> int:  # A comment for people.
    return 1
