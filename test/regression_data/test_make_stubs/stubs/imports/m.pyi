# Generated from pkg/m.py.

import importlib.metadata
import importlib.resources.abc
import os.path

__all__ = ["load"]

def load(
    x: importlib.metadata.Distribution, path: os.PathLike[str]
) -> importlib.resources.Package: ...
