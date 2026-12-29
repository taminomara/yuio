import yuio._typing_ext as _tx

__all__ = ["Box"]


@_tx.open
class Box:
    @property
    def _size(self) -> int:
        """Size."""

    @_size.setter
    def _size(self, value: int) -> None: ...

    @_size.deleter
    def _size(self) -> None: ...
