import collections.abc
import importlib.metadata
import importlib.resources.abc
import os.path
import xml.dom.minidom

__all__ = ["load"]


def load(
    x: importlib.metadata.Distribution, path: os.PathLike[str]
) -> importlib.resources.Package: ...
