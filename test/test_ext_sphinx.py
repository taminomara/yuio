import pytest

# The test group has Sphinx only on Python 3.14 and newer.
pytest.importorskip("sphinx")

from sphinx.application import Sphinx

CONF_PY = """
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))

extensions = ["yuio.ext.sphinx"]
"""

CONDITIONAL_DIRECTIVES = """
Conditional directives
======================

.. if-sphinx::

   OnlySphinx

.. if-not-sphinx::

   OnlyCli

.. if-opt-doc::

   OptDocOutside

.. if-not-opt-doc::

   OutsideWithoutOptDoc

.. cli:command:: mycmd

   .. if-opt-doc::

      OptDocInside

   .. if-not-opt-doc::

      InsideWithoutOptDoc

.. cut-if-not-sphinx::

AfterCut
"""

SHORT_HELP_MODULE = '''
import yuio.config


class ShortHelpConfig(yuio.config.Config):
    __yuio_short_help__ = True

    socket: str = "localhost"
    """
    First paragraph of the socket help.

    Second paragraph of the socket help.
    """
'''

SHORT_HELP = """
Short help
==========

.. cli:autoobject:: short_help_module.ShortHelpConfig
   :name: config
"""

SINGLE_FIELD = """
Single field
============

.. cli:autoobject:: short_help_module.ShortHelpConfig.socket
"""


def build_text(root, pages: dict[str, str], modules: dict[str, str] | None = None):
    src = root / "src"
    src.mkdir()
    (src / "conf.py").write_text(CONF_PY)
    for name, content in pages.items():
        (src / f"{name}.rst").write_text(content)
    for name, content in (modules or {}).items():
        (src / f"{name}.py").write_text(content)

    app = Sphinx(
        str(src),
        str(src),
        str(root / "out"),
        str(root / "doctrees"),
        "text",
        status=None,
        warning=None,
    )
    app.build()

    out = root / "out"
    return {path.stem: path.read_text() for path in out.glob("*.txt")}


def test_extension_loads_in_a_second_app(tmp_path_factory):
    for i in range(2):
        root = tmp_path_factory.mktemp(f"reload{i}")
        assert build_text(root, {"index": "Title\n=====\n\nBody"})["index"]


@pytest.fixture(scope="module")
def conditional_directives_output(tmp_path_factory):
    root = tmp_path_factory.mktemp("directives")
    return build_text(root, {"index": CONDITIONAL_DIRECTIVES})["index"]


@pytest.fixture(scope="module")
def short_help_output(tmp_path_factory):
    root = tmp_path_factory.mktemp("short_help")
    return build_text(
        root,
        {"index": SHORT_HELP},
        {"short_help_module": SHORT_HELP_MODULE},
    )["index"]


class TestConditionalDirectives:
    """Tests for directives whose meaning inverts between CLI and Sphinx."""

    def test_if_sphinx_content_is_kept(self, conditional_directives_output):
        assert "OnlySphinx" in conditional_directives_output

    def test_if_not_sphinx_content_is_dropped(self, conditional_directives_output):
        assert "OnlyCli" not in conditional_directives_output

    def test_if_opt_doc_content_is_kept_inside_a_cli_object(
        self, conditional_directives_output
    ):
        assert "OptDocInside" in conditional_directives_output

    def test_if_opt_doc_content_is_dropped_outside_a_cli_object(
        self, conditional_directives_output
    ):
        assert "OptDocOutside" not in conditional_directives_output

    def test_if_not_opt_doc_content_is_dropped_inside_a_cli_object(
        self, conditional_directives_output
    ):
        assert "InsideWithoutOptDoc" not in conditional_directives_output

    def test_if_not_opt_doc_content_is_kept_outside_a_cli_object(
        self, conditional_directives_output
    ):
        assert "OutsideWithoutOptDoc" in conditional_directives_output

    def test_cut_does_not_truncate_the_document(self, conditional_directives_output):
        assert "AfterCut" in conditional_directives_output


class TestShortHelp:
    """`__yuio_short_help__` cuts help for the CLI, but never for Sphinx."""

    def test_first_paragraph_is_rendered(self, short_help_output):
        assert "First paragraph of the socket help." in short_help_output

    def test_paragraphs_past_the_first_are_rendered(self, short_help_output):
        assert "Second paragraph of the socket help." in short_help_output


def test_a_single_config_field_is_documented(tmp_path):
    output = build_text(
        tmp_path, {"index": SINGLE_FIELD}, {"short_help_module": SHORT_HELP_MODULE}
    )["index"]
    assert 'socket: string = "localhost"' in output
    assert "First paragraph of the socket help." in output
