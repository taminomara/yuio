import typing as _t
import yuio._typing_ext as _tx

@_tx.sealed
class Base:
    def __init__(self):
        self.size = _t.cast(_t.Any, 1)
