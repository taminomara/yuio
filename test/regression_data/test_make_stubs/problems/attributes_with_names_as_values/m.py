import typing as _t

__all__ = ["Box"]


def _run() -> None: ...


class _Item: ...


@_t.final
class Box:
    Item = _Item
    go = _run

    def __init__(self, stop: int) -> None:
        self.run = _run
        self.item = _Item
        self.stop = stop
        self.key = _t.TypeVar("Key")

    def stop(self) -> None: ...
