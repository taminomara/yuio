__all__ = ["show"]


class _Item: ...


class _Menu:
    def first(self) -> _Item: ...


def show(menu: _Menu) -> None: ...
