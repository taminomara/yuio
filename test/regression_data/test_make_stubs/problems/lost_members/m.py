import typing as _t
import yuio._typing_ext as _tx

__all__ = ["Base", "Child", "Documented"]


@_tx.open
class Base:
    limit: int = 1

    @property
    def size(self) -> int: ...

    def stop(self) -> None: ...


@_t.final
class Child(Base):
    if _t.TYPE_CHECKING:
        from decimal import Decimal

    limit = 2
    size = 3
    stop = None

    def get(self) -> Decimal: ...


@_t.final
class Documented(Base):
    limit = 2
    """Limit."""
