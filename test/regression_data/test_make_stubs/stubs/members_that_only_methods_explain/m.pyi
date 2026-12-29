# Generated from pkg/m.py.

import abc

__all__ = ["Reader"]

class Reader(abc.ABC):
    count: int

    @classmethod
    def open(cls) -> None: ...

    @abc.abstractmethod
    def read(self) -> None: ...
