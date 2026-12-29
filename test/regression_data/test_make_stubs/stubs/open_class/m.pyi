# Generated from pkg/m.py.

import abc

__all__ = ["Base", "Child"]

class Base(abc.ABC):
    """
    Base.

    """

    _a: int
    """
    Given value.

    """

    name: str
    """
    Name.

    """

    speed: int = 3
    """
    Speed.

    """

    def __init__(self, a: int, /) -> None: ...

    @property
    def size(self) -> int: ...

    @abc.abstractmethod
    def _run(self) -> None:
        """
        Run.

        """

    def __init_subclass__(cls, **kwargs: object) -> None: ...

class Child(Base):
    def _run(self) -> None: ...
