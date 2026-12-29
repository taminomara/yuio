import typing as _t

__all__ = ["chain", "check", "fail", "get", "load", "numbers", "run", "save"]


def load(path, /, *args, sep: str = ",", **kwargs) -> None: ...


def save(x: int):
    return x


def numbers():
    yield 1


def run(x: int):
    def inner():
        return 1

    inner()


@_t.overload
def get(x: int) -> int: ...
@_t.overload
def get(x: str) -> str: ...
def get(x):
    return x


def _hidden(x):
    return x


def chain():
    yield from [1]


def fail(message: str):
    raise ValueError(message)


def check(x: int):
    if x:
        return
    raise ValueError()
