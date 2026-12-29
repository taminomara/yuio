import yuio._typing_ext as _tx

__all__ = ["Hook"]


def _parse(x):
    return x


class _Formatter:
    LIMIT = 3
    _cache = {}

    def __init__(self, parser) -> None:
        self.parser = parser
        self._size = 1

    def width(self):
        return 1

    def _hidden(self, x):
        return x


@_tx.open
class Hook:
    def _run(self, x):
        """Run."""

        return x

    def _yuio_internal__run(self, x):
        return x
