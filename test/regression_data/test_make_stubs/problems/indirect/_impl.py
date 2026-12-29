import typing as _t
import yuio._typing_ext as _tx

T = _t.TypeVar("T")


@_tx.sealed
class Closed(_t.Generic[T]): ...
