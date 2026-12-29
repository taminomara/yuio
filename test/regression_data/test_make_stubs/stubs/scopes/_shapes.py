import abc


class Item: ...


class Node: ...


class Runner(abc.ABC):
    @abc.abstractmethod
    def _run(self): ...
