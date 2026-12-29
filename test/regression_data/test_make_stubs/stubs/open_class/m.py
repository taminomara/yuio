import abc
import yuio._typing_ext as _tx

__all__ = ["Base", "Child"]


@_tx.open
class Base(abc.ABC):
    """
    Base.

    """

    __slots__ = ("_a",)

    #: Not in the stub.
    speed: int = 3

    def __init__(self, a: int, /) -> None:
        self._a: int = a
        """
        Given value.

        """
        self.name: str = "x"
        """
        Name.

        """
        self.speed = a
        """
        Speed.

        """
        self._yuio_internal__cache = None

    @property
    def size(self) -> int:
        return 1

    @abc.abstractmethod
    def _run(self) -> None:
        """
        Run.

        """

    def _yuio_internal__go(self) -> None: ...

    def __init_subclass__(cls, **kwargs: object) -> None:
        super().__init_subclass__(**kwargs)


@_tx.open
class Child(Base):
    def _run(self) -> None:
        print(1)
