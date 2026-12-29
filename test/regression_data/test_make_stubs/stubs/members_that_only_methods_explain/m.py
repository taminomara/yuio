import abc
import typing as _t
import yuio._typing_ext as _tx

__all__ = ["Reader"]


@_tx.open
class Reader(abc.ABC):
    @classmethod
    def open(cls) -> None:
        cls.count: int = 0

    @abc.abstractmethod
    def read(self):
        raise NotImplementedError()
