import pathlib
import re

import pytest

pytest.importorskip("sphinx")

from sphinx.application import Sphinx

EXTENSIONS = pathlib.Path(__file__).parents[1] / "docs/source/_extensions"

INDEX = """
.. autoclass:: yuio.git.TagParser

.. autoclass:: yuio.parse.Parser

.. autoclass:: yuio.parse.Str

.. autoclass:: yuio.parse.Seconds

.. autoclass:: yuio.string.ReprContext

.. autoclass:: yuio.complete.CompletionCollector

.. autoclass:: yuio.widget.Task

   .. autoclass:: yuio.widget.Task.Status

.. autoclass:: builtins.object

.. py:class:: yuio.parse.Missing(x)
"""

SIGNATURES = """
final class yuio.git.TagParser
class yuio.parse.Parser
sealed class yuio.parse.Str
final class yuio.parse.Seconds
final class yuio.string.ReprContext
sealed class yuio.complete.CompletionCollector
class yuio.widget.Task(msg: str, /, *args: Any, comment: str | None = None)
class Status(*values)
class builtins.object
class yuio.parse.Missing(x)
"""


def test_class_signatures(tmp_path: pathlib.Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.syspath_prepend(EXTENSIONS)
    (tmp_path / "index.rst").write_text(INDEX)

    Sphinx(
        tmp_path,
        None,
        tmp_path / "out",
        tmp_path / "doctrees",
        "text",
        confoverrides={
            "extensions": ["sphinx.ext.autodoc", "yuio_objects"],
            "autodoc_typehints_format": "short",
        },
        status=None,
    ).build()

    text = (tmp_path / "out" / "index.txt").read_text(encoding="utf-8")
    signatures = re.findall(
        r"^ *((?:\w+ )?class [\w.]+(?:\(.*\))?)$", text, re.MULTILINE
    )
    assert signatures == SIGNATURES.strip().splitlines()
