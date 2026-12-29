# Yuio project, MIT license.
#
# https://github.com/taminomara/yuio/
#
# You're free to copy this file to your project and edit it for your needs,
# just keep this copyright line please :3

"""
Controlling visual aspects of Yuio with themes.

Theme base class
----------------

The overall look and feel of a Yuio application is declared
in a :class:`Theme` object:

.. autoclass:: Theme

    .. automethod:: for_term

    .. automethod:: __copy__

    .. autoattribute:: progress_bar_width

    .. autoattribute:: spinner_update_rate_ms

    .. autoattribute:: colors

    .. automethod:: set_color

    .. autoattribute:: rules

    .. automethod:: add_rule

    .. automethod:: resolve_color

    .. automethod:: check

.. type:: RuleValue
    :canonical: str | ~yuio.color.Color | SlotValue[~typing.Any, ~typing.Any] | ~typing.Sequence[str | ~yuio.color.Color | SlotValue[~typing.Any, ~typing.Any]]

    What a rule in :attr:`Theme.rules` can set: one value, or several.
    A plain string or a :class:`~yuio.color.Color` sets the color slot.


Default theme
-------------

Use the following loader to create an instance of the default theme:

.. autofunction:: load

.. autoclass:: BaseTheme

.. autoclass:: DefaultTheme


Scopes, rules and slots
-----------------------

Code that renders output can open *scopes* around its work, such as ``report``
or ``row[status=failed]``: a name with optional attributes. The scopes open
at one moment form a chain, outermost first. A theme's :attr:`~Theme.rules`
match chains of scopes with selectors, and give the innermost scope a color
and values for *slots*: typed properties, such as the marker before a heading.
Rendering code opens scopes and reads slots through its context,
see :meth:`ReprContext.scope <yuio.string.ReprContext.scope>`
and :meth:`ReprContext.get <yuio.string.ReprContext.get>`. The scopes Yuio opens
are listed in :ref:`builtin-scopes`, and the slots it reads
in :ref:`builtin-slots`.

**Example:**

.. code-block:: python

    class MyTheme(yuio.theme.DefaultTheme):
        rules = {
            "report": "bold",
            "report > row[status=failed]": [
                "red",
                yuio.theme.MARKER("✗ ", ascii="x "),
            ],
        }

.. invisible-code-block: python

    import yuio.string

    ctx = yuio.string.ReprContext.make_dummy(theme=MyTheme())

Code that renders a report with this theme reads:

.. code-block:: python

    with ctx.scope("report").scope("row", status="failed"):
        marker = ctx.get(yuio.theme.MARKER)  # "✗ ", or "x " without Unicode
        color = ctx.get(yuio.theme.COLOR)  # bold red

.. invisible-code-block: python

    assert marker == "✗ "
    assert color == yuio.color.Color.STYLE_BOLD | yuio.color.Color.FORE_RED

To render one value of a message inside a scope, wrap it
in :class:`yuio.string.InScope`; for a widget, use :class:`yuio.widget.InScope`.

Names of scopes and colors are lowercase: a letter, then letters, digits,
``-`` or ``_``. A selector is a list of parts, each matching one scope:

-   a part is a name, or ``*`` for any scope, followed by attribute tests
    such as ``[status=failed]``;
-   parts are separated by spaces, meaning "anywhere inside",
    or by ``>``, meaning "directly inside";
-   the last part matches the innermost scope.

An attribute name is a lowercase letter, then lowercase letters, digits
or ``_``. A test's value is letters, digits, ``_``, ``:`` or ``-``; a scope
whose attribute value has other characters opens as usual, but no test
matches that attribute.

A rule gives color text, a :class:`~yuio.color.Color`, a :class:`SlotValue`
made by calling a slot, or a list of them. Color text is color names
from :attr:`~Theme.colors` and color codes (``#rrggbb`` for a foreground,
``bg#rrggbb`` for a background), separated by spaces; it and
a :class:`~yuio.color.Color` stand for calling :data:`COLOR` with them.
In a list, all of them stand for one call, which lays them over each other
in order, unless a call of :data:`COLOR` splits them. If a list sets a slot twice,
the last value wins, and the theme warns with :class:`ThemeWarning`.

When several rules match a scope, the one with more conditions ranks higher;
each name and each attribute test in a selector is a condition. Among rules
with as many conditions, the one written later ranks higher, and rules
of a derived class are written after those of its bases.

-   A scope's color is the colors of all matching rules laid over each other,
    from the lowest rank to the highest, and laid over the color
    of the enclosing scope. A scope whose name is a color name
    of :attr:`~Theme.colors` also takes that color, ranked below every rule
    written with a condition. A lone ``*`` rule matches inner scopes too,
    so there the color it sets covers the color of the enclosing scope.
-   A slot reads as the value of the highest-ranked rule that sets it,
    or as the slot's :attr:`~Slot.unset` value when no rule does.
    A :class:`StackingSlot` and an :class:`InheritingSlot` combine values instead.
-   A slot that holds text has one text for terminals that show Unicode, and one
    for those that don't, and reads as the text for its terminal. A value that has
    only one of them takes the other from the next-ranked rule that has it.

.. autoclass:: Scope()

    .. automethod:: scope

    .. automethod:: get_color

    .. automethod:: get

.. autoclass:: ThemeError

.. autoclass:: ThemeWarning

.. autoclass:: RecursiveThemeWarning


Slots
~~~~~

.. autoclass:: Slot

    .. autoattribute:: name

    .. autoproperty:: unset

    .. automethod:: __call__

    .. automethod:: resolve

.. autoclass:: ThemeResolver

    .. autoattribute:: is_unicode

    .. automethod:: resolve_color

.. autoclass:: StackingSlot

    .. automethod:: stack

.. autoclass:: InheritingSlot

    .. automethod:: inherit

.. autoclass:: SlotValue

    .. autoattribute:: slot

    .. autoattribute:: value

.. autoclass:: TextVariants

    .. autoattribute:: unicode

    .. autoattribute:: ascii

    .. automethod:: get

.. autoclass:: TextSlot

    .. automethod:: __call__

.. autoclass:: CharSlot

    .. automethod:: __call__

.. autoclass:: FramesSlot

    .. automethod:: __call__

.. autoclass:: RulerSlot

    .. automethod:: __call__

.. autoclass:: RulerParts

    .. autoattribute:: left_start

    .. autoattribute:: left_middle

    .. autoattribute:: left_end

    .. autoattribute:: middle

    .. autoattribute:: right_start

    .. autoattribute:: right_middle

    .. autoattribute:: right_end

.. autoclass:: GradientSlot

    .. automethod:: __call__

.. autoclass:: ColorSlot

    .. automethod:: __call__

.. autodata:: COLOR


.. _builtin-slots:

Built-in slots
~~~~~~~~~~~~~~

Yuio's components read these slots, each in the scope listed under "Read in",
so a rule that sets one names that scope. A value draws in the color
of the leaf scope listed under "Colored with", opened inside the scope
it was read in.

.. list-table::
    :header-rows: 1

    *   - Slot
        - Kind
        - Read in
        - Colored with
    *   - :data:`yuio.theme.COLOR`
        - :class:`ColorSlot`
        - ``*``
        - the scope itself
    *   - :data:`yuio.theme.MARKER`
        - :class:`TextSlot`
        - ``msg``, ``heading``, ``question``, ``task``, ``pane``, ``item``,
          ``quote``, ``codeblock``, ``title``, ``body``, ``input``,
          ``option[active=yes]``, ``help-menu``, and the innermost scope given
          to :class:`~yuio.widget.Line` or :class:`~yuio.widget.Text`
        - ``marker``
    *   - :data:`yuio.theme.CHECK_MARK`
        - :class:`TextSlot`
        - ``option[selected=yes]``, ``option[selected=no]``
        - ``marker``
    *   - :data:`yuio.theme.KEY_LABEL`
        - :class:`TextSlot`
        - ``kbd``
        - the scope itself, without ``key``, inside ``action``
    *   - :data:`yuio.theme.SEPARATOR`
        - :class:`TextSlot`
        - ``role``
        - ``sep``
    *   - :data:`yuio.theme.BREAK`
        - :class:`TextSlot`
        - ``break``
        - the scope itself
    *   - :data:`yuio.theme.OVERFLOW`
        - :class:`CharSlot`
        - ``*``
        - the scope itself, as part of the text it ends; ``punct``
          in :class:`yuio.desc.Ellipsis`
    *   - :data:`yuio.theme.SPINNER`
        - :class:`FramesSlot`
        - ``task``
        - ``marker``
    *   - :data:`yuio.theme.SPINNER_STATIC`
        - :class:`CharSlot`
        - ``task``
        - ``marker``
    *   - :data:`yuio.theme.BAR_START`
        - :class:`TextSlot`
        - ``bar``
        - the scope itself
    *   - :data:`yuio.theme.BAR_END`
        - :class:`TextSlot`
        - ``bar``
        - the scope itself
    *   - :data:`yuio.theme.BAR_DONE`
        - :class:`CharSlot`
        - ``bar``
        - ``done``
    *   - :data:`yuio.theme.BAR_PENDING`
        - :class:`CharSlot`
        - ``bar``
        - ``pending``
    *   - :data:`yuio.theme.BAR_TRANSITION`
        - :class:`FramesSlot`
        - ``bar``
        - ``done``
    *   - :data:`yuio.theme.GRADIENT`
        - :class:`GradientSlot`
        - ``done``, ``pending``
        - laid over the scope itself
    *   - :data:`yuio.theme.RULER`
        - :class:`RulerSlot`
        - ``hr``
        - the scope itself

.. autodata:: MARKER

.. autodata:: CHECK_MARK

.. autodata:: KEY_LABEL

.. autodata:: SEPARATOR

.. autodata:: BREAK

.. autodata:: OVERFLOW

.. autodata:: SPINNER

.. autodata:: SPINNER_STATIC

.. autodata:: BAR_START

.. autodata:: BAR_END

.. autodata:: BAR_DONE

.. autodata:: BAR_PENDING

.. autodata:: BAR_TRANSITION

.. autodata:: GRADIENT

.. autodata:: RULER


.. _builtin-scopes:

Built-in scopes
---------------

Yuio's components open the scopes below around what they draw. Content
that a component renders inside itself sits under that component's chain.
For example, an argument of a log message formatted with ``%#r`` is under
``log[level=…] field[name=colMessage] hl[syntax=repr]``, while the other
fields of a log record are colored by their ``field`` but not rendered
inside it; and a message in a task's pane is under ``task pane msg[tag=…]``.

In the trees below, a line holds one scope, or several sibling scopes separated
by two spaces, and two spaces of indentation show a scope opened directly
inside the one above. ``name[attr]`` is a scope that carries the attribute
``attr``, and ``name[attr=value]`` one that always carries that value.
A line ``*`` under a scope marks that it holds rendered content of any kind,
such as a message's text or a document's blocks.

An attribute value that is not letters, digits, ``_``, ``:`` or ``-``,
such as the syntax ``c++``, still opens its scope, but no selector can test it.


Messages
~~~~~~~~

:func:`yuio.io.info` and the other message functions draw a message inside
``msg``, and so does :func:`yuio.io.raw` given a ``tag``. The message's
:data:`MARKER` draws before it:

.. code-block:: text

    msg[tag]
      *
      marker

.. list-table::
    :header-rows: 1

    *   - Attribute
        - Values
    *   - ``msg[tag]``
        - ``info``, ``warning``, ``success``, ``error``, ``failure``,
          or the ``tag`` given to :func:`yuio.io.raw`


Headings
~~~~~~~~

:func:`yuio.io.heading` draws a heading inside ``heading``, with its
:data:`MARKER` before it. Documents and command-line help draw their
headings in the same scope:

.. code-block:: text

    heading[level]
      *
      marker

.. list-table::
    :header-rows: 1

    *   - Attribute
        - Values
    *   - ``heading[level]``
        - the ``level`` given to :func:`yuio.io.heading`, ``1`` by default,
          or a document heading's level, from ``1``; absent wherever else
          ``heading`` opens, such as in command-line help and its usage line,
          an error's help, the help menu and a traceback


Questions
~~~~~~~~~

:func:`yuio.io.ask` and :func:`yuio.io.wait_for_user` draw a question inside
``question``, with its :data:`MARKER` before it. When they run a widget,
``question`` opens inside ``widget``, and the line that reports an answer
the widget can't parse opens ``msg[tag=error]`` inside ``question``:

.. code-block:: text

    question
      *
      marker  default  answer
      details
        *
      hint
        *
      msg[tag=error]
        *
        marker


Rulers
~~~~~~

:func:`yuio.io.hr` and :class:`yuio.string.Hr` draw a ruler from the parts
of :data:`RULER`, in the color of ``hr``. The text in the middle renders
outside it:

.. code-block:: text

    hr[weight]

.. list-table::
    :header-rows: 1

    *   - Attribute
        - Values
    *   - ``hr[weight]``
        - the ``weight`` given to :func:`yuio.io.hr` or :class:`yuio.string.Hr`,
          ``1`` by default; :class:`DefaultTheme` draws rulers for ``1`` and ``2``


Tasks
~~~~~

A :class:`yuio.io.Task` draws inside ``task``. A running task shows its
progress bar inside ``bar``, or a frame of :data:`SPINNER`; any other task
shows :data:`SPINNER_STATIC`, and a task printed as text shows its
:data:`MARKER`. ``aside`` holds the task's comment, and ``more`` is the row
that counts hidden tasks. Messages of a :class:`yuio.io.LogTask` render
inside ``pane``, after the pane's :data:`MARKER`:

.. code-block:: text

    task[status]
      *
      marker  sep  progress  aside  more
      bar
        done  pending
      pane
        *
        marker

.. list-table::
    :header-rows: 1

    *   - Attribute
        - Values
    *   - ``task[status]``
        - ``pending``, ``running``, ``done`` or ``error``, the task's
          :class:`~yuio.widget.Task.Status`; absent around a pane
          and the row of hidden tasks


Logging
~~~~~~~

:class:`yuio.io.Formatter` formats a log record inside ``log``, and colors
each field with the ``field`` of its name inside it. The color tags
of the format render inside ``log``, and the arguments of ``%(colMessage)s``
inside its ``field``:

.. code-block:: text

    log[level]
      *
      field[name]
        *

.. list-table::
    :header-rows: 1

    *   - Attribute
        - Values
    *   - ``log[level]``
        - the record's level name in lower case, such as ``info``
    *   - ``field[name]``
        - the name of a log record attribute, such as ``asctime``,
          or ``colMessage``


Tracebacks
~~~~~~~~~~

The highlighter for the ``tb`` syntax draws a traceback inside ``traceback``,
and each frame's lines inside ``frame``. Messages that print an exception
and :class:`yuio.io.Formatter` use it. A frame's code is highlighted
as Python, and the line that marks the failing code draws in ``error``:

.. code-block:: text

    hl[syntax=tb]
      traceback
        heading  message
        frame[origin]
          path  lineno  func  error  hl[syntax=py]

.. list-table::
    :header-rows: 1

    *   - Attribute
        - Values
    *   - ``frame[origin]``
        - ``lib`` for a frame whose file's path has a ``lib/python…``,
          ``lib64/python…`` or ``lib/site-packages`` directory, as the standard
          library and installed packages have on Linux and macOS; ``usr`` for
          any other


Highlighted code
~~~~~~~~~~~~~~~~

:meth:`SyntaxHighlighter.highlight <yuio.hl.SyntaxHighlighter.highlight>`
draws code inside ``hl``. Each token opens a scope inside it, and each ``/``
step of a token's name opens a scope inside the one before, so ``str/esc``
is ``esc`` inside ``str``. A state with a :attr:`~yuio.hl.State.base_color`
opens its tokens inside the base's scopes, so an escape in a JSON string
is ``str str esc``. The built-in highlighters use these tokens:

.. code-block:: text

    hl[syntax]
      kwd  comment  punct  key  anchor  prog  flag
      metavar  meta  added  removed  error
      str
        esc  prefix
      lit
        builtin  date
        num
          dec  hex  oct  bin
      type
        builtin  user
      doctest_marker
        start  continue

Usage lines and the hints of values draw under ``hl[syntax=sh-usage]``,
and :class:`~yuio.string.ReprContext` draws a highlighted value, such as
a ``%#r`` argument, under ``hl[syntax=repr]``, where it highlights the repr
of a plain value as Python; a multiline value, such as a ``%+r`` argument,
takes the color of ``hl[syntax=repr]`` from its first line break. Each reads
these leaves too:

.. code-block:: text

    hl[syntax=sh-usage]
      prog  flag  metavar  value  punct  str

    hl[syntax=repr]
      type  punct  param  more  space

.. list-table::
    :header-rows: 1

    *   - Attribute
        - Values
    *   - ``hl[syntax]``
        - the highlighter's canonical name: ``py``, ``sh``, ``sh-usage``,
          ``json``, ``toml``, ``yaml``, ``diff``, ``tb`` or ``text``; ``repr``
          for highlighted and multiline values; the syntax a code block names
          when no highlighter knows it


Documents
~~~~~~~~~

:class:`yuio.doc.Formatter` draws a document inside ``doc``; :func:`yuio.io.md`,
:func:`yuio.io.rst` and command-line help use it. Each block opens a scope,
and the block's glyph, such as a bullet or a footnote's label, draws
in ``marker`` inside it; a thematic break draws its :data:`BREAK` in ``break``.
Links, roles and the other inline spans open scopes in the text
of a paragraph, a heading or an admonition's title:

.. code-block:: text

    doc
      heading[level]
        *
        marker
      paragraph
        *
        link
          *
        role[name]
          *
          accelerator  variable  sep  code
      list
        item
          *
          marker
      quote
        *
        marker
      admonition[kind]
        title
          *
          marker
        body
          *
          marker
      codeblock
        marker  hl[syntax]
      footnote
        *
        marker
      break

A role that no handler knows opens ``code`` inside it, and
:class:`DefaultTheme` has no rule for ``role`` alone, so a theme restyles
such roles with ``role code``.

.. list-table::
    :header-rows: 1

    *   - Attribute
        - Values
    *   - ``heading[level]``
        - the heading's level, from ``1``
    *   - ``admonition[kind]``
        - the admonition's type, such as ``note``, ``warning``
          or ``versionadded``
    *   - ``role[name]``
        - the role's name, such as ``flag``, ``code`` or ``cli:cmd``


Widgets
~~~~~~~

:meth:`Widget.run <yuio.widget.Widget.run>` opens ``widget`` once, around
everything the widget draws. :class:`~yuio.widget.InScope` opens the scopes it is
given around another widget. :class:`~yuio.widget.Line`
and :class:`~yuio.widget.Text` given ``marker=True`` draw the open
scope's :data:`MARKER` before their text, and a :class:`~yuio.widget.Grid` given
``checkable=True`` draws a :data:`CHECK_MARK` before each option.
The help bar and the help menu read each key's :data:`KEY_LABEL`
in ``kbd[key]``:

.. code-block:: text

    widget
      *
      marker
      input
        marker  placeholder  esc  error
      search
        input
      grid
        empty
        option[active][selected][kind]
          marker  prefix  suffix
          aside
            punct
        status
          number
      help-bar
        kbd[key]  sep
        action
          *
          kbd  sep
        hint
          *
      help-menu
        kbd[key]  marker  heading  empty
        action
          *
          kbd  sep
      question
        *

.. list-table::
    :header-rows: 1

    *   - Attribute
        - Values
    *   - ``option[active]``
        - ``yes`` on the option under the cursor, absent on the others
    *   - ``option[selected]``
        - ``yes`` on a selected option, ``no`` on an option that can be ticked
          and isn't, absent on the others
    *   - ``option[kind]``
        - the option's :attr:`~yuio.widget.Option.color_tag`, absent when it has
          none; completions of files use ``file``, ``dir``, ``exec``,
          ``symlink``, ``socket``, ``pipe``, ``block_device`` and ``char_device``,
          and corrected spellings ``original`` and ``corrected``
    *   - ``kbd[key]``
        - ``ctrl``, ``alt`` or ``shift`` for a modifier, the name
          of a :class:`~yuio.widget.Key` in lower case, such as ``enter``
          or ``arrow_up``, ``space``, or a character


Command-line help
~~~~~~~~~~~~~~~~~

The help of a :class:`yuio.app.App` draws inside ``cli-help`` as a document,
with blocks of its own: the usage line, section headings, and a row for each
option, argument and subcommand. A row holds the item's help, and ``tail``
its aliases and default value; ``more`` counts the global options left out:

.. code-block:: text

    cli-help
      doc
        usage
          heading  hl[syntax=sh-usage]
        heading
          *
          marker
        row
          *
          hl[syntax=sh-usage]
          tail
            hl[syntax=sh-usage]
            code
              hl[syntax=repr]
        more


Command-line errors
~~~~~~~~~~~~~~~~~~~

A :class:`yuio.cli.ArgumentError` draws inside ``cli-error``: it echoes
the command line inside ``echo``, reports the error in messages, and shows
the option's help inside ``help``:

.. code-block:: text

    cli-error
      echo
        marker  hl[syntax=sh-usage]  error
      msg[tag=failure]
        *
        msg[tag=error]
      msg[tag=error]
        *
      help
        *
        heading  hl[syntax=sh-usage]  doc  tail

A :class:`yuio.parse.ParsingError` that knows where its input failed echoes
the input inside ``echo`` too, wherever it is printed:

.. code-block:: text

    echo
      marker  error
      hl[syntax=text]
        error


Spans
~~~~~

These scopes open wherever text is formatted. In a message or a format
string, a backtick span opens ``code``, or ``flag`` when it holds a flag;
in a document it is the role ``code``, or ``literal`` for single backticks
in reStructuredText. An inline color tag opens the scopes it names. Documents
open ``em`` and ``strong``. ``error`` marks an offending span, such as the part
of an input that failed to parse. Every block's glyph draws in ``marker``.
:class:`DefaultTheme`'s rule for ``marker`` reaches them all, and the rules
for a block's own marker, such as ``heading > marker``, are laid over it:

.. code-block:: text

    code
      *
    flag  path  kbd  note  em  strong  gui  error  marker


.. _color-names:

Color names
-----------

.. _common-tags:

Common tags
~~~~~~~~~~~

:class:`BaseTheme` defines colors that you can use in inline color tags
and as scope names:

-   ``code``: inline code,
-   ``note``: inline highlighting,
-   ``strong``: strong emphasis,
-   ``em``: emphasis,
-   ``path``: file paths,
-   ``flag``: CLI flags,
-   ``kbd``: keyboard keys,
-   ``gui``: names of GUI elements,
-   ``bold``, ``b``: font style,
-   ``dim``, ``d``: font style,
-   ``italic``, ``i``: font style,
-   ``underline``, ``u``: font style,
-   ``inverse``: swap foreground and background colors,
-   ``regular``: no font style; turns off styles the enclosing scope has,
-   ``normal``: normal foreground,
-   ``muted``: muted foreground (see :attr:`~yuio.color.Color.FORE_NORMAL_DIM`),
-   ``black``, ``red``, ``green``, ``yellow``, ``blue``, ``magenta``, ``cyan``,
    ``white``: foreground.

.. note::

    We don't define tags for backgrounds because there's no way to tell
    which foreground/background combination will be readable and which will not.
    Prefer ``inverse`` when you need to add a background.

.. _main-colors:

Main colors
~~~~~~~~~~~

:class:`DefaultTheme` defines *main colors*, which you can override by subclassing:

-   ``heading_color``: for headings,
-   ``primary_color``: for main text,
-   ``accent_color``, ``accent_color_2``: for visually highlighted elements,
-   ``secondary_color``: for visually dimmed elements,
-   ``error_color``: for everything that indicates an error,
-   ``warning_color``: for everything that indicates a warning,
-   ``success_color``: for everything that indicates a success,
-   ``critical_color``: for critical or internal errors,
-   ``low_priority_color_a``: for auxiliary elements such as help widget,
-   ``low_priority_color_b``: for auxiliary elements such as help widget,
    even lower priority.

.. _term-colors:

Terminal colors
~~~~~~~~~~~~~~~

:class:`DefaultTheme` defines :samp:`term_{name}` for each color
of the terminal's palette: ``term_background``, ``term_foreground``,
``term_black``, ``term_bright_black``, ``term_red``, ``term_bright_red``,
``term_green``, ``term_bright_green``, ``term_yellow``, ``term_bright_yellow``,
``term_blue``, ``term_bright_blue``, ``term_magenta``, ``term_bright_magenta``,
``term_cyan``, ``term_bright_cyan``, ``term_white`` and ``term_bright_white``.
Its :meth:`~Theme.for_term` sets them on a true-color terminal that reported
its palette; elsewhere they set no color. They give an exact color where one
is needed, as in a :data:`GRADIENT`.

"""

from __future__ import annotations

import abc
import contextvars
import copy
import dataclasses
import functools
import os
import pathlib
import re
import warnings
from dataclasses import dataclass
from enum import IntFlag

import yuio.color
import yuio.term
import yuio.util

import yuio._typing_ext as _tx
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import yuio.parse  # noqa: TC004

    import typing_extensions as _t
else:
    from yuio import _typing as _t

__all__ = [
    "BAR_DONE",
    "BAR_END",
    "BAR_PENDING",
    "BAR_START",
    "BAR_TRANSITION",
    "BREAK",
    "CHECK_MARK",
    "COLOR",
    "GRADIENT",
    "KEY_LABEL",
    "MARKER",
    "OVERFLOW",
    "RULER",
    "SEPARATOR",
    "SPINNER",
    "SPINNER_STATIC",
    "BaseTheme",
    "CharSlot",
    "ColorSlot",
    "DefaultTheme",
    "FramesSlot",
    "GradientSlot",
    "InheritingSlot",
    "RecursiveThemeWarning",
    "RuleValue",
    "RulerParts",
    "RulerSlot",
    "Scope",
    "Slot",
    "SlotValue",
    "StackingSlot",
    "TableJunction",
    "TextSlot",
    "TextVariants",
    "Theme",
    "ThemeError",
    "ThemeResolver",
    "ThemeWarning",
    "load",
]

T = _t.TypeVar("T")
K = _t.TypeVar("K")
V = _t.TypeVar("V")


@_tx.open
class ThemeWarning(yuio.YuioWarning):
    """
    A problem in a theme or a theme file that doesn't stop the program.

    """


@_tx.open
class RecursiveThemeWarning(ThemeWarning):
    """
    Color names of a theme refer to each other in a loop.

    """


@_tx.open
class ThemeError(ValueError):
    """
    A mistake in a theme, raised where the theme is written, by :meth:`~Theme.check`
    when it finds a loop, or by :meth:`~Theme.resolve_color` for malformed color text.

    """


_NAME = r"[a-z][a-z0-9_-]*"
_ATTR_NAME = r"[a-z][a-z0-9_]*"
_NAME_RE = re.compile(_NAME)
_ATTR_NAME_RE = re.compile(_ATTR_NAME)
_SELECTOR_HEAD_RE = re.compile(rf"({_NAME})|\*")
_SELECTOR_ATTR_RE = re.compile(rf"\[({_ATTR_NAME})=([A-Za-z0-9_:-]+)\]")
_SELECTOR_COMBINATOR_RE = re.compile(r"\s*>\s*|\s+")
_COLOR_CODE_RE = re.compile(r"(bg)?(#[0-9a-fA-F]{6})")
_LINE_BREAK_RE = re.compile(r"[\r\n\v]")
_NAME_HINT = "a name is lowercase letters, digits, `_` and `-`, starting with a letter"
_ATTR_NAME_HINT = (
    "an attribute name is lowercase letters, digits and `_`, starting with a letter"
)


_Attrs: _t.TypeAlias = tuple[tuple[str, str], ...]


@dataclass(frozen=True, slots=True)
class _Compound:
    # A name or `*`, with the attributes the scope must have.
    name: str | None
    attrs: _Attrs
    # Written after `>`: its scope is directly inside the previous compound's scope.
    direct_child: bool = False


_Selector: _t.TypeAlias = tuple[_Compound, ...]


def _parse_selector(text: str, /) -> _Selector:
    if not isinstance(text, str):
        raise ThemeError(f"invalid selector {text!r}: it is not a string")
    selector = text.strip()
    if not selector:
        raise ThemeError(f"invalid selector {text!r}: it is empty")

    compounds: list[_Compound] = []
    direct_child = False
    pos = 0
    while True:
        if not (head := _SELECTOR_HEAD_RE.match(selector, pos)):
            rest = selector[pos:]
            where = f"at {rest!r}" if rest else "at the end"
            raise ThemeError(
                f"invalid selector {text!r}: expected a name or `*` {where}"
            )
        pos = head.end()
        attrs: list[tuple[str, str]] = []
        while attr := _SELECTOR_ATTR_RE.match(selector, pos):
            attrs.append((attr[1], attr[2]))
            pos = attr.end()
        compounds.append(_Compound(head[1], tuple(sorted(attrs)), direct_child))

        if pos == len(selector):
            return tuple(compounds)
        elif selector[pos] == "[":
            raise ThemeError(
                f"invalid selector {text!r}: expected `[name=value]` "
                f"at {selector[pos:]!r}"
            )
        elif combinator := _SELECTOR_COMBINATOR_RE.match(selector, pos):
            direct_child = ">" in combinator[0]
            pos = combinator.end()
        else:
            raise ThemeError(
                f"invalid selector {text!r}: unexpected {selector[pos:]!r}"
            )


def _specificity(selector: _Selector, /) -> int:
    # How many names and attributes a selector tests.
    return sum(
        (compound.name is not None) + len(compound.attrs) for compound in selector
    )


def _parse_color_text(text: str, /) -> tuple[yuio.color.Color | str, ...]:
    items: list[yuio.color.Color | str] = []
    for word in text.split():
        if _is_name(word):
            items.append(word)
        elif code := _COLOR_CODE_RE.fullmatch(word):
            if code[1]:
                items.append(yuio.color.Color.back_from_hex(code[2]))
            else:
                items.append(yuio.color.Color.fore_from_hex(code[2]))
        elif "#" in word:
            raise ThemeError(
                f"invalid color text {text!r}: {word!r} is not `#rrggbb` or `bg#rrggbb`"
            )
        else:
            raise ThemeError(
                f"invalid color text {text!r}: {word!r} is not a name; {_NAME_HINT}"
            )
    return tuple(items)


def _is_name(text: str, /) -> bool:
    return _NAME_RE.fullmatch(text) is not None


def _check_text(what: str, text: str, /, *, ascii_only: bool = False) -> None:
    if _LINE_BREAK_RE.search(text):
        raise ThemeError(f"invalid {what} {text!r}: it has a line break")
    if ascii_only and not text.isascii():
        raise ThemeError(f"invalid {what} {text!r}: it is not plain ASCII")


def _check_char(what: str, text: str, /, *, ascii_only: bool = False) -> None:
    _check_text(what, text, ascii_only=ascii_only)
    if text and (width := yuio.util.line_width(text)) != 1:
        raise ThemeError(f"invalid {what} {text!r}: it is {width} cells wide, not 1")


def _check_ruler(what: str, parts: RulerParts, /, *, ascii_only: bool = False) -> None:
    for field in dataclasses.fields(parts):
        _check_text(
            f"{what} {field.name}", getattr(parts, field.name), ascii_only=ascii_only
        )


def _parse_colors(*colors: object) -> tuple[yuio.color.Color | str, ...]:
    items: list[yuio.color.Color | str] = []
    for color in colors:
        if isinstance(color, yuio.color.Color):
            items.append(color)
        elif isinstance(color, str):
            items += _parse_color_text(color)
        else:
            raise ThemeError(f"invalid color {color!r}: expected color text or a Color")
    return tuple(items)


@_t.final
@_tx.internal_init
class ThemeResolver:
    """
    What a slot can look up to resolve a value: colors of the theme, and whether
    the terminal shows Unicode.

    The theme makes it and passes it to :meth:`Slot.resolve`.

    """

    __slots__ = ("_colors", "is_unicode")

    is_unicode: bool
    """
    Whether the terminal shows Unicode.

    """

    def __init__(
        self, colors: _t.Mapping[str, yuio.color.Color], is_unicode: bool, /
    ) -> None:
        self._colors = colors
        self.is_unicode = is_unicode

    def resolve_color(
        self, items: tuple[yuio.color.Color | str, ...], /
    ) -> yuio.color.Color:
        """
        Lay colors over each other in order, looking up color names in the theme.

        :param items:
            colors and color names, such as ``COLOR("bold red").value``.
        :returns:
            the finished color.

        """

        color = yuio.color.Color.NONE
        for item in items:
            if isinstance(item, yuio.color.Color):
                color |= item
            else:
                color |= self._colors.get(item, yuio.color.Color.NONE)
        return color


@_tx.open
class Slot(abc.ABC, _t.Generic[V, T]):
    """
    A typed property that theme rules set on scopes, such as a marker glyph.

    Rules hold values of type `V`, and a theme turns them into the `T` that reads
    return.

    To make a new kind of slot, subclass :class:`Slot`, :class:`StackingSlot`
    or :class:`InheritingSlot`, and define :attr:`~Slot.unset`,
    :meth:`~Slot.__call__` and :meth:`~Slot.resolve`.
    Slots are told apart by identity, so a kind must not override ``__eq__``
    or ``__hash__``; write a dataclass kind with ``eq=False`` and a `name` field.
    A copy of a slot is the slot itself. Slots can't be pickled.

    :param name:
        name of the slot for messages, usually that of the variable that holds it.

    """

    name: str
    """
    Name of the slot for messages.

    """

    def __init__(self, name: str, /) -> None:
        self.name = name

    @property
    @abc.abstractmethod
    def unset(self) -> T:
        """
        What a read returns when no rule sets this slot.

        """

        raise NotImplementedError()

    @abc.abstractmethod
    def __call__(self, *args: _t.Any, **kwargs: _t.Any) -> SlotValue[V, T]:
        """
        Make a value for theme rules.

        Each kind takes its own arguments, and checks them here, where the theme
        is written.

        :returns:
            a value for theme rules.
        :raises:
            :class:`ThemeError` if the arguments don't fit this kind of slot.

        """

        raise NotImplementedError()

    @abc.abstractmethod
    def resolve(
        self,
        value: V,
        resolver: ThemeResolver,
        /,
    ) -> T:
        """
        Turn what rules hold into what a read returns.

        The theme caches the result, so it must depend on the arguments alone.

        :param value:
            value from a rule, or what :meth:`StackingSlot.stack`
            and :meth:`InheritingSlot.inherit` made of several.
        :param resolver:
            looks up colors in the theme, and knows whether the terminal shows
            Unicode.
        :returns:
            the value for reads, `value` itself for a kind that needs neither.

        """

        raise NotImplementedError()

    @_t.override
    def __repr__(self) -> str:
        return f"<{type(self).__name__} {self.name}>"

    @_t.final
    @_t.override
    def __eq__(self, other: object, /) -> bool:
        return self is other

    @_t.final
    @_t.override
    def __hash__(self) -> int:
        return object.__hash__(self)

    def __copy__(self) -> _t.Self:
        return self

    def __deepcopy__(self, memo: dict[int, object], /) -> _t.Self:
        return self

    @_t.override
    def __reduce__(self) -> _t.NoReturn:
        raise TypeError(f"cannot pickle {self!r}: slots can't be pickled")


@_tx.open
class StackingSlot(Slot[V, T], _t.Generic[V, T]):
    """
    A slot that combines the values of every rule that matches a scope.

    """

    @abc.abstractmethod
    def stack(self, lower: V, higher: V, /) -> V:
        """
        Combine values of two rules that match the same scope.

        Return a new value and leave the arguments unchanged: values are shared
        between scopes and threads.

        :param lower:
            value of the lower-ranked rule.
        :param higher:
            value of the higher-ranked rule.
        :returns:
            the combined value.

        """

        raise NotImplementedError()


@_tx.open
class InheritingSlot(Slot[V, T], _t.Generic[V, T]):
    """
    A slot whose value on a scope combines with its value on the enclosing scope.

    A lone ``*`` rule matches every scope, so its value combines once more
    at each level of the chain. For :data:`COLOR`, the only built-in inheriting
    slot, it covers what an enclosing scope set: if ``*`` is red and ``msg`` is
    bold blue, a scope inside ``msg`` that no other rule matches is bold red.

    """

    @abc.abstractmethod
    def inherit(self, outer: V, own: V, /) -> V:
        """
        Combine a scope's own value with the value of the enclosing scope.

        Return a new value and leave the arguments unchanged: values are shared
        between scopes and threads.

        :param outer:
            value on the enclosing scope.
        :param own:
            value on this scope.
        :returns:
            the combined value.

        """

        raise NotImplementedError()


@_t.final
@dataclass(frozen=True, slots=True)
class SlotValue(_t.Generic[V, T]):
    """
    A value for theme rules, made by calling a slot.

    """

    slot: Slot[V, T]
    """
    Slot that the value is for.

    """

    value: V
    """
    What the rule holds, see :meth:`Slot.resolve`.

    """


@_t.final
@dataclass(frozen=True, slots=True)
class TextVariants(_t.Generic[T]):
    """
    A text for terminals that show Unicode, and one for those that don't.

    Rules hold it for slots that read as text, such as :class:`TextSlot`.

    """

    unicode: T | None
    """
    Text for terminals that show Unicode, or :data:`None` if there is none.

    """

    ascii: T | None
    """
    Plain ASCII text for other terminals, or :data:`None` if there is none.

    """

    def get(self, is_unicode: bool, /) -> T | None:
        """
        Pick the text for a terminal.

        :param is_unicode:
            whether the terminal shows Unicode.
        :returns:
            the text, or :data:`None` if there is none.

        """

        return self.unicode if is_unicode else self.ascii


class _TextVariantsSlot(StackingSlot[TextVariants[T], T], _t.Generic[T]):
    # Reads as the text for the terminal. A value takes the text it lacks
    # from lower rules.

    @_t.override
    def resolve(
        self,
        value: TextVariants[T],
        resolver: ThemeResolver,
        /,
    ) -> T:
        text = value.get(resolver.is_unicode)
        return self.unset if text is None else text

    @_t.override
    def stack(
        self, lower: TextVariants[T], higher: TextVariants[T], /
    ) -> TextVariants[T]:
        return TextVariants(
            lower.unicode if higher.unicode is None else higher.unicode,
            lower.ascii if higher.ascii is None else higher.ascii,
        )


@_t.final
class TextSlot(_TextVariantsSlot[str]):
    """
    A slot that holds one line of text, such as a marker before a heading.

    It reads as ``""`` when no rule sets it.

    """

    @property
    @_t.override
    def unset(self) -> str:
        return ""

    @_t.override
    def __call__(
        self, value: str | None, /, *, ascii: str | None = None
    ) -> SlotValue[TextVariants[str], str]:
        """
        Make a value for theme rules.

        :param value:
            text without line breaks; ``""`` means no text here, and :data:`None`
            leaves the text for terminals that show Unicode to the next-ranked rule.
        :param ascii:
            plain ASCII text for terminals that don't show Unicode. Without it,
            such terminals read `value` if it is plain ASCII, and the next-ranked rule
            otherwise.
        :returns:
            a value for theme rules.
        :raises:
            :class:`ThemeError` if a text has a line break, or `ascii`
            is not plain ASCII.

        """

        if value is not None:
            _check_text("text", value)
            if ascii is None and value.isascii():
                ascii = value
        if ascii is not None:
            _check_text("ASCII text", ascii, ascii_only=True)
        return SlotValue(self, TextVariants(value, ascii))


@_t.final
class CharSlot(_TextVariantsSlot[str]):
    """
    A slot that holds one character cell or nothing, such as the symbol
    that ends cut text.

    It reads as ``""`` when no rule sets it.

    """

    @property
    @_t.override
    def unset(self) -> str:
        return ""

    @_t.override
    def __call__(
        self, value: str | None, /, *, ascii: str | None = None
    ) -> SlotValue[TextVariants[str], str]:
        """
        Make a value for theme rules.

        :param value:
            text one cell wide and without line breaks, or ``""`` for nothing here;
            :data:`None` leaves the text for terminals that show Unicode
            to the next-ranked rule.
        :param ascii:
            plain ASCII text for terminals that don't show Unicode, one cell wide
            or ``""``. Without it, such terminals read `value` if it is plain ASCII,
            and the next-ranked rule otherwise.
        :returns:
            a value for theme rules.
        :raises:
            :class:`ThemeError` if a text has a line break or is neither ``""``
            nor one cell wide, or `ascii` is not plain ASCII.

        """

        if value is not None:
            _check_char("character", value)
            if ascii is None and value.isascii():
                ascii = value
        if ascii is not None:
            _check_char("ASCII character", ascii, ascii_only=True)
        return SlotValue(self, TextVariants(value, ascii))


@_t.final
class FramesSlot(_TextVariantsSlot[_t.Sequence[str]]):
    """
    A slot that holds frames of an animation, such as a spinner.

    It reads as a tuple of frames, empty when no rule sets it.

    :param name:
        see :class:`Slot`.
    :param width:
        if given, every frame must be this many cells wide.

    """

    def __init__(self, name: str, /, *, width: int | None = None) -> None:
        super().__init__(name)
        self._width = width

    @property
    @_t.override
    def unset(self) -> _t.Sequence[str]:
        return ()

    @_t.override
    def __call__(
        self,
        value: _t.Sequence[str] | None,
        /,
        *,
        ascii: _t.Sequence[str] | None = None,
    ) -> SlotValue[TextVariants[_t.Sequence[str]], _t.Sequence[str]]:
        """
        Make a value for theme rules.

        :param value:
            frames without line breaks, all of one width. A string gives one frame
            per character, and :data:`None` leaves the frames for terminals that show
            Unicode to the next-ranked rule.
        :param ascii:
            plain ASCII frames for terminals that don't show Unicode. Without them,
            such terminals read `value` if it is plain ASCII, and the next-ranked rule
            otherwise.
        :returns:
            a value for theme rules.
        :raises:
            :class:`ThemeError` if a frame has a line break, frames differ in width
            or don't have the width this slot requires, or `ascii` is not plain ASCII.

        """

        frames = ascii_frames = None
        if value is not None:
            frames = self._check("frame", value)
            if all(frame.isascii() for frame in frames):
                ascii_frames = frames
        if ascii is not None:
            ascii_frames = self._check("ASCII frame", ascii, ascii_only=True)
        return SlotValue(self, TextVariants(frames, ascii_frames))

    def _check(
        self, what: str, value: _t.Sequence[str], /, *, ascii_only: bool = False
    ) -> tuple[str, ...]:
        frames = tuple(value)
        for frame in frames:
            _check_text(what, frame, ascii_only=ascii_only)
        widths = {yuio.util.line_width(frame) for frame in frames}
        if len(widths) > 1:
            raise ThemeError(f"invalid {what}s {frames!r}: they differ in width")
        if self._width is not None and widths - {self._width}:
            raise ThemeError(
                f"invalid {what}s {frames!r}: they are {widths.pop()} cells wide, "
                f"not {self._width}"
            )
        return frames


@_t.final
@dataclass(frozen=True, slots=True)
class RulerParts:
    """
    Parts of a horizontal ruler, see :class:`yuio.string.Hr`.

    .. raw:: html

        <div class="highlight-text notranslate">
        <div class="highlight">
        <pre class="ascii-graphics">
            <span class="k"><------>message<------></span>
            │└┬───┘│       │└┬───┘│
            │ │    │       │ │   right_end
            │ │    │       │ └ right_middle
            │ │    │       └ right_start
            │ │    └ left_end
            │ └ left_middle
            └ left_start

            <span class="k"><---------------------></span>
            │└┬──────────────────┘│
            │ middle             right_end
            └ left_start
        </pre>
        </div>
        </div>

    """

    left_start: str = ""
    """
    Start of the ruler to the left of the message.

    """

    left_middle: str = ""
    """
    Filler of the ruler to the left of the message.

    """

    left_end: str = ""
    """
    End of the ruler to the left of the message.

    """

    middle: str = ""
    """
    Filler of the ruler when there is no message.

    """

    right_start: str = ""
    """
    Start of the ruler to the right of the message.

    """

    right_middle: str = ""
    """
    Filler of the ruler to the right of the message.

    """

    right_end: str = ""
    """
    End of the ruler to the right of the message.

    """


@_t.final
class RulerSlot(_TextVariantsSlot[RulerParts]):
    """
    A slot that holds parts of a horizontal ruler.

    It reads as :class:`RulerParts`, with every part empty when no rule sets it.

    """

    @property
    @_t.override
    def unset(self) -> RulerParts:
        return RulerParts()

    @_t.override
    def __call__(
        self, value: RulerParts | None, /, *, ascii: RulerParts | None = None
    ) -> SlotValue[TextVariants[RulerParts], RulerParts]:
        """
        Make a value for theme rules.

        :param value:
            parts without line breaks; :data:`None` leaves the parts for terminals
            that show Unicode to the next-ranked rule. A part left out is empty,
            not taken from another rule.
        :param ascii:
            plain ASCII parts for terminals that don't show Unicode. Without them,
            such terminals read `value` if it is plain ASCII, and the next-ranked rule
            otherwise.
        :returns:
            a value for theme rules.
        :raises:
            :class:`ThemeError` if a part has a line break, or `ascii`
            is not plain ASCII.

        """

        if value is not None:
            _check_ruler("ruler part", value)
            parts = dataclasses.astuple(value)
            if ascii is None and all(part.isascii() for part in parts):
                ascii = value
        if ascii is not None:
            _check_ruler("ASCII ruler part", ascii, ascii_only=True)
        return SlotValue(self, TextVariants(value, ascii))


@_t.final
class GradientSlot(
    Slot[
        tuple[tuple[yuio.color.Color | str, ...], tuple[yuio.color.Color | str, ...]],
        tuple[yuio.color.Color, yuio.color.Color],
    ]
):
    """
    A slot that holds colors at both ends of a gradient.

    It reads as ``(Color.NONE, Color.NONE)`` when no rule sets it.

    """

    @property
    @_t.override
    def unset(self) -> tuple[yuio.color.Color, yuio.color.Color]:
        return yuio.color.Color.NONE, yuio.color.Color.NONE

    @_t.override
    def __call__(
        self, start: str | yuio.color.Color, end: str | yuio.color.Color, /
    ) -> SlotValue[
        tuple[tuple[yuio.color.Color | str, ...], tuple[yuio.color.Color | str, ...]],
        tuple[yuio.color.Color, yuio.color.Color],
    ]:
        """
        Make a value for theme rules.

        :param start:
            color at the start, or color text; ``""`` sets no color.
        :param end:
            color at the end, or color text; ``""`` sets no color.
        :returns:
            a value for theme rules.
        :raises:
            :class:`ThemeError` if color text is malformed.

        """

        return SlotValue(self, (_parse_colors(start), _parse_colors(end)))

    @_t.override
    def resolve(
        self,
        value: tuple[
            tuple[yuio.color.Color | str, ...], tuple[yuio.color.Color | str, ...]
        ],
        resolver: ThemeResolver,
        /,
    ) -> tuple[yuio.color.Color, yuio.color.Color]:
        start, end = value
        return resolver.resolve_color(start), resolver.resolve_color(end)


@_t.final
class ColorSlot(
    StackingSlot[tuple[yuio.color.Color | str, ...], yuio.color.Color],
    InheritingSlot[tuple[yuio.color.Color | str, ...], yuio.color.Color],
):
    """
    Kind of :data:`COLOR`, the slot that holds a scope's color.

    Colors of every rule that matches a scope are laid over each other, and the result
    is laid over the color of the enclosing scope.

    """

    @property
    @_t.override
    def unset(self) -> yuio.color.Color:
        return yuio.color.Color.NONE

    @_t.override
    def __call__(
        self, *colors: str | yuio.color.Color
    ) -> SlotValue[tuple[yuio.color.Color | str, ...], yuio.color.Color]:
        """
        Make a value for theme rules.

        In a rule, plain color text and :class:`~yuio.color.Color` objects stand
        for one call with all of them, unless a written-out call splits them.

        :param colors:
            color text or :class:`~yuio.color.Color` objects, each laid over the one
            before.
        :returns:
            a value for theme rules.
        :raises:
            :class:`ThemeError` if color text is malformed.

        """

        return SlotValue(self, _parse_colors(*colors))

    @_t.override
    def resolve(
        self,
        value: tuple[yuio.color.Color | str, ...],
        resolver: ThemeResolver,
        /,
    ) -> yuio.color.Color:
        return resolver.resolve_color(value)

    @_t.override
    def stack(
        self,
        lower: tuple[yuio.color.Color | str, ...],
        higher: tuple[yuio.color.Color | str, ...],
        /,
    ) -> tuple[yuio.color.Color | str, ...]:
        return lower + higher

    @_t.override
    def inherit(
        self,
        outer: tuple[yuio.color.Color | str, ...],
        own: tuple[yuio.color.Color | str, ...],
        /,
    ) -> tuple[yuio.color.Color | str, ...]:
        return outer + own


COLOR: _t.Final[ColorSlot] = ColorSlot("COLOR")
"""
Color of a scope.

"""

MARKER: _t.Final[TextSlot] = TextSlot("MARKER")
"""
Text that marks the start of an element, such as a heading, a list item,
a task or a prompt.

"""

CHECK_MARK: _t.Final[TextSlot] = TextSlot("CHECK_MARK")
"""
Text that shows whether an option of a multiselect menu is selected.

"""

KEY_LABEL: _t.Final[TextSlot] = TextSlot("KEY_LABEL")
"""
Text that names a key in a widget's help, such as ``"↑"`` for the up arrow.

"""

SEPARATOR: _t.Final[TextSlot] = TextSlot("SEPARATOR")
"""
Text between parts of a menu selection, such as ``" → "``.

"""

BREAK: _t.Final[TextSlot] = TextSlot("BREAK")
"""
Text that draws a thematic break in a document.

"""

OVERFLOW: _t.Final[CharSlot] = CharSlot("OVERFLOW")
"""
Character that ends text cut to fit its width, such as ``"…"``.

"""

SPINNER: _t.Final[FramesSlot] = FramesSlot("SPINNER")
"""
Frames of the spinner a running task shows.

"""

SPINNER_STATIC: _t.Final[CharSlot] = CharSlot("SPINNER_STATIC")
"""
Character a task shows in place of the spinner when it is not running.

"""

BAR_START: _t.Final[TextSlot] = TextSlot("BAR_START")
"""
Text before a progress bar.

"""

BAR_END: _t.Final[TextSlot] = TextSlot("BAR_END")
"""
Text after a progress bar.

"""

BAR_DONE: _t.Final[CharSlot] = CharSlot("BAR_DONE")
"""
Character that fills the done part of a progress bar.

"""

BAR_PENDING: _t.Final[CharSlot] = CharSlot("BAR_PENDING")
"""
Character that fills the pending part of a progress bar.

"""

BAR_TRANSITION: _t.Final[FramesSlot] = FramesSlot("BAR_TRANSITION", width=1)
"""
Characters for the cell between the done and pending parts of a progress bar,
from the most filled to the least filled. With no frames, there is no such cell.

"""

GRADIENT: _t.Final[GradientSlot] = GradientSlot("GRADIENT")
"""
Colors at both ends of a progress bar. Its done and pending parts each read
this slot and draw their cells in the colors between the two ends.

"""

RULER: _t.Final[RulerSlot] = RulerSlot("RULER")
"""
Parts of a horizontal ruler.

"""


RuleValue: _t.TypeAlias = (
    str
    | yuio.color.Color
    | SlotValue[_t.Any, _t.Any]
    | _t.Sequence[str | yuio.color.Color | SlotValue[_t.Any, _t.Any]]
)
"""
What a rule in :attr:`Theme.rules` can set: one value, or several.
A plain string or a :class:`~yuio.color.Color` sets the color slot.

"""


@dataclass(frozen=True, slots=True)
class _Rule:
    # Empty for a tint's rule, which only its own scope has.
    selector: _Selector
    # What the rule sets on the scopes it matches.
    values: _t.Mapping[Slot[_t.Any, _t.Any], SlotValue[_t.Any, _t.Any]]


@dataclass(slots=True)
class _Block:
    colors: dict[str, tuple[yuio.color.Color | str, ...]] = dataclasses.field(
        default_factory=dict
    )
    rules: list[_Rule] = dataclasses.field(default_factory=list)


def _parse_rule(where: str, selector: str, value: object, /) -> _Rule:
    # `where` starts the warning, which points at the caller's caller.
    compounds = _parse_selector(selector)
    if isinstance(value, (list, tuple)):
        declarations = value
    elif isinstance(value, (str, yuio.color.Color, SlotValue)):
        declarations = (value,)
    else:
        raise ThemeError(
            f"invalid rule value {value!r}: expected color text, a Color, "
            "a slot value or a list of them"
        )
    # Plain colors since the last `COLOR(...)`, which are one value together.
    colors: list[yuio.color.Color | str] = []
    values: dict[Slot[_t.Any, _t.Any], SlotValue[_t.Any, _t.Any]] = {}
    for declaration in declarations:
        if isinstance(declaration, (str, yuio.color.Color)):
            colors.append(declaration)
            declaration = COLOR(*colors)
            is_set = COLOR in values and len(colors) == 1
        elif isinstance(declaration, SlotValue):
            is_set = declaration.slot in values
            if declaration.slot is COLOR:
                colors.clear()
        else:
            raise ThemeError(
                f"invalid rule value {value!r}: {declaration!r} is not color text, "
                "a Color or a slot value"
            )
        slot = declaration.slot
        if is_set:
            warnings.warn(
                f"{where}: `{slot.name}` is set twice, "
                f"to {values[slot].value!r} and to {declaration.value!r}; "
                "the last value wins",
                ThemeWarning,
                stacklevel=3,
            )
        values[slot] = declaration
    return _Rule(compounds, values)


def _parse_named_color(
    name: object, value: object, /
) -> tuple[yuio.color.Color | str, ...]:
    if not isinstance(name, str):
        raise ThemeError(f"invalid color name {name!r}: expected a string")
    elif not _is_name(name):
        raise ThemeError(f"invalid color name {name!r}: {_NAME_HINT}")
    return _parse_colors(value)


class _RankedRule(_t.NamedTuple):
    specificity: int
    # Position in compile order, which no other rule of the theme has.
    order: int
    rule: _Rule

    @_t.override
    def __hash__(self) -> int:
        return self.order


# A rule, and the index of its selector's compound that the next scope may match.
_PendingRule: _t.TypeAlias = tuple[_RankedRule, int]


def _resolve_color_names(
    texts: _t.Mapping[str, tuple[yuio.color.Color | str, ...]], strict: bool, /
) -> tuple[dict[str, yuio.color.Color], list[str]]:
    # Colors of every name, resolved in table order, and the loops found:
    # a name that refers back to one being resolved adds nothing.
    colors: dict[str, yuio.color.Color] = {}
    loops: list[str] = []

    def resolve(name: str, path: tuple[str, ...]) -> yuio.color.Color:
        if (color := colors.get(name)) is not None:
            return color
        if name in path:
            loop = " -> ".join((*path[path.index(name) :], name))
            if strict:
                raise ThemeError(f"color names refer to each other in a loop: {loop}")
            loops.append(loop)
            return yuio.color.Color.NONE
        color = yuio.color.Color.NONE
        for item in texts[name]:
            if isinstance(item, yuio.color.Color):
                color |= item
            elif item in texts:
                color |= resolve(item, (*path, name))
        colors[name] = color
        return color

    for name in texts:
        resolve(name, ())
    return colors, loops


class _CompiledTheme:
    # A theme's tables merged in rank order.
    # With `strict`, a loop of color names raises instead of being listed in `loops`.

    def __init__(
        self,
        blocks: _t.Iterable[_Block],
        /,
        *,
        strict: bool = False,
    ) -> None:
        texts: dict[str, tuple[yuio.color.Color | str, ...]] = {}
        rules: list[_Rule] = []
        for block in blocks:
            texts.update(block.colors)
            rules += block.rules
        self.colors: dict[str, yuio.color.Color]
        self.loops: list[str]
        self.colors, self.loops = _resolve_color_names(texts, strict)
        # For terminals without Unicode and with it, by `is_unicode`.
        self.resolvers: tuple[ThemeResolver, ThemeResolver] = (
            ThemeResolver(self.colors, False),
            ThemeResolver(self.colors, True),
        )
        # A scope named like a color takes that color, ranked below written rules
        # of the same specificity.
        implicit = [
            _Rule((_Compound(name, ()),), {COLOR: COLOR(name)}) for name in texts
        ]
        # Rules by the name in their first compound.
        self.rules_by_name: dict[str, list[_PendingRule]] = {}
        # Rules whose first compound is `*`.
        self.wildcard_rules: list[_PendingRule] = []
        for order, rule in enumerate(implicit + rules):
            ranked = _RankedRule(_specificity(rule.selector), order, rule)
            if (name := rule.selector[0].name) is None:
                self.wildcard_rules.append((ranked, 0))
            else:
                self.rules_by_name.setdefault(name, []).append((ranked, 0))
        # The scope that a name or a tint opens in another scope; without arguments,
        # the scope of a context that has none open.
        self.get_scope: _t.Callable[..., _CompiledScope] = functools.lru_cache(
            maxsize=_SCOPE_CACHE_SIZE
        )(functools.partial(_CompiledScope, self))

    def __deepcopy__(self, memo: dict[int, object], /) -> _t.Self:
        # Nothing in it changes, so copies of a theme share it.
        return self

    def match(
        self, pending: _t.Collection[_PendingRule], name: str | None, attrs: _Attrs, /
    ) -> tuple[tuple[_Rule, ...], _t.Collection[_PendingRule]]:
        # Rules that match a scope, lowest rank first, and rules pending inside it.
        # `pending` are those of its parent.
        named = () if name is None else self.rules_by_name.get(name, ())
        matched: list[_RankedRule] = []
        pending_inside: set[_PendingRule] = set()
        for ranked, index in [*named, *self.wildcard_rules, *pending]:
            selector = ranked.rule.selector
            compound = selector[index]
            # A compound after a space can match any scope further in.
            if index and not compound.direct_child:
                pending_inside.add((ranked, index))
            if _compound_matches(compound, name, attrs):
                if index + 1 < len(selector):
                    pending_inside.add((ranked, index + 1))
                else:
                    matched.append(ranked)
        return tuple(ranked.rule for ranked in sorted(matched)), pending_inside


# How many scopes a theme keeps for reuse.
_SCOPE_CACHE_SIZE = 4096

# What the `scope` methods take: a name, a name with attributes, or a color.
_ScopeArg: _t.TypeAlias = (
    str | yuio.color.Color | tuple[str, _t.Mapping[str, str | int | None]]
)

# Name and attributes of a scope, or a color laid over the scope before it, which
# selectors don't see.
_PathItem: _t.TypeAlias = tuple[str, _Attrs] | yuio.color.Color
# The open scopes, outermost first.
_Path: _t.TypeAlias = tuple[_PathItem, ...]


def _parse_scopes(
    scopes: _t.Sequence[_ScopeArg], attrs: _t.Mapping[str, str | int | None], /
) -> list[_PathItem]:
    # What scopes add to the path they are opened in. Doesn't check names.
    items: list[_PathItem] = []
    for scope in scopes:
        if isinstance(scope, str):
            items.append((scope, ()))
        elif isinstance(scope, tuple):
            name, its_attrs = scope
            items.append((name, _parse_attrs(its_attrs)))
        elif isinstance(scope, yuio.color.Color):
            items.append(scope)
        else:
            raise TypeError(
                "expected a scope name, a tuple of a name and attributes, or a color, "
                f"got {scope!r}"
            )
    if attrs:
        if not scopes or not isinstance(name := scopes[-1], str):
            raise TypeError("scope attributes need a scope name before them")
        items[-1] = name, _parse_attrs(attrs)
    return items


def _parse_attrs(attrs: _t.Mapping[str, str | int | None], /) -> _Attrs:
    items: list[tuple[str, str]] = []
    for attr, value in attrs.items():
        if isinstance(value, bool):
            raise TypeError(
                f"invalid value {value!r} for scope attribute {attr!r}: "
                "use `yes` or `no` instead of a bool"
            )
        if value is not None:
            # Unlike `str`, gives the value of an `IntEnum` member on Python 3.10.
            items.append((attr, f"{value}"))
    return tuple(sorted(items))


def _check_scopes(
    scopes: _t.Sequence[_ScopeArg], attrs: _t.Mapping[str, str | int | None], /
) -> None:
    # Raise what opening the scopes would raise.
    for item in _parse_scopes(scopes, attrs):
        if not isinstance(item, yuio.color.Color):
            _check_names(*item)


def _check_names(name: str, attrs: _Attrs, /) -> None:
    if not _is_name(name):
        raise ValueError(f"invalid scope name {name!r}: {_NAME_HINT}")
    for attr, _ in attrs:
        if not _ATTR_NAME_RE.fullmatch(attr):
            raise ValueError(
                f"invalid attribute name {attr!r} of scope {name!r}: {_ATTR_NAME_HINT}"
            )


class _CompiledScope:
    # The innermost scope of a path, and what slots read on it.

    __slots__ = (
        "_found",
        "_values",
        "compiled",
        "parent",
        "path",
        "pending",
        "rules",
    )

    def __init__(
        self,
        compiled: _CompiledTheme,
        opened_in: _CompiledScope | None = None,
        item: _PathItem | None = None,
        /,
    ) -> None:
        self.compiled: _CompiledTheme = compiled
        self.path: _Path
        # The scope that slots inherit from, `None` when no scope is open. A tint has
        # the parent of the scope it is laid over.
        self.parent: _CompiledScope | None
        # Rules that match this scope, lowest rank first.
        self.rules: tuple[_Rule, ...]
        # Rules that scopes opened here can go on matching.
        self.pending: _t.Collection[_PendingRule]
        if opened_in is None or item is None:
            self.path = ()
            self.parent = None
            # A lone `*` applies with no scope open, but a `*` before other compounds
            # needs a real scope.
            self.rules, _ = compiled.match((), None, ())
            self.pending = ()
        elif isinstance(item, yuio.color.Color):
            self.path = (*opened_in.path, item)
            self.parent = opened_in.parent
            self.rules = (*opened_in.rules, _Rule((), {COLOR: COLOR(item)}))
            self.pending = opened_in.pending
        else:
            _check_names(*item)
            self.path = (*opened_in.path, item)
            self.parent = opened_in
            self.rules, self.pending = compiled.match(opened_in.pending, *item)
        # What rules hold for a slot here, before it is resolved.
        self._found: dict[Slot[_t.Any, _t.Any], _t.Any] = {}
        # What reads return, by `is_unicode`.
        self._values: tuple[
            dict[Slot[_t.Any, _t.Any], _t.Any], dict[Slot[_t.Any, _t.Any], _t.Any]
        ] = ({}, {})

    # Equal paths make equal scopes, so one made again after it left the cache
    # still finds its cached children.

    @_t.override
    def __eq__(self, other: object, /) -> bool:
        if not isinstance(other, _CompiledScope):
            return NotImplemented
        return self.compiled is other.compiled and self.path == other.path

    @_t.override
    def __hash__(self) -> int:
        return hash(self.path)

    def inside(self, items: _t.Iterable[_PathItem], /) -> _CompiledScope:
        scope = self
        for item in items:
            scope = self.compiled.get_scope(scope, item)
        return scope

    def inside_color(self, color: str | yuio.color.Color | None, /) -> _CompiledScope:
        # A string is names separated by spaces, each a scope of its own.
        if color is None:
            return self
        if isinstance(color, str):
            return self.inside([(name, ()) for name in color.split()])
        return self.inside([color])

    def get(self, slot: Slot[_t.Any, T], is_unicode: bool, /) -> T:
        values = self._values[is_unicode]
        try:
            return values[slot]
        except KeyError:
            pass
        found = self._find(slot)
        if found is yuio.MISSING:
            value = slot.unset
        else:
            value = slot.resolve(found, self.compiled.resolvers[is_unicode])
        # Threads that read a slot at once store equal values.
        values[slot] = value
        return value

    def _find(self, slot: Slot[V, _t.Any], /) -> V | yuio.Missing:
        # `MISSING` when nothing sets the slot here.
        try:
            return self._found[slot]
        except KeyError:
            pass
        found: V | yuio.Missing = yuio.MISSING
        if isinstance(slot, StackingSlot):
            for rule in self.rules:
                if slot in rule.values:
                    higher = rule.values[slot].value
                    found = (
                        higher if found is yuio.MISSING else slot.stack(found, higher)
                    )
        else:
            for rule in reversed(self.rules):
                if slot in rule.values:
                    found = rule.values[slot].value
                    break
        if isinstance(slot, InheritingSlot) and self.parent is not None:
            outer = self.parent._find(slot)
            if outer is not yuio.MISSING:
                found = outer if found is yuio.MISSING else slot.inherit(outer, found)
        self._found[slot] = found
        return found

    def get_color(
        self, spec: str | yuio.color.Color, is_unicode: bool, /
    ) -> yuio.color.Color:
        if isinstance(spec, yuio.color.Color):
            return self.get(COLOR, is_unicode) | spec
        return self.inside_color(spec).get(COLOR, is_unicode)


# Shared by every theme without colors and rules.
_EMPTY_THEME: _t.Final = _CompiledTheme(())


def _compound_matches(compound: _Compound, name: str | None, attrs: _Attrs, /) -> bool:
    if compound.name is not None and compound.name != name:
        return False
    return all(attr in attrs for attr in compound.attrs)


@_t.final
@_tx.internal_init
class Scope:
    """
    A scope of a theme, made by the ``scope`` method of a context.

    Read slots on it, make scopes inside it, or open it with a ``with`` statement.
    Leaving the block, even with an exception, returns to the scope that was open
    before.

    A scope stays where it was made: it opens there and reads there, whatever was
    opened since. So make it in the ``with`` statement that opens it, and open
    nested scopes as one:

    .. code-block:: python

        with ctx.scope("help-menu", "action"):
            ...

        with ctx.scope("task", status="done").scope("bar"):
            ...

    """

    __slots__ = ("_context", "_opened_from", "_scope")

    def __init__(self, context: _StyleContext, scope: _CompiledScope, /) -> None:
        self._context = context
        self._scope = scope
        # Scopes to return to, one for each block this scope is open in.
        self._opened_from: list[_CompiledScope] = []

    def __enter__(self) -> None:
        self._opened_from.append(self._context._scope)
        self._context._scope = self._scope

    def __exit__(self, *_: object) -> None:
        self._context._scope = self._opened_from.pop()

    @_t.overload
    def scope(
        self,
        *scopes: str | yuio.color.Color | tuple[str, _t.Mapping[str, str | int | None]],
    ) -> Scope: ...
    @_t.overload
    def scope(self, name: str, /, *names: str, **attrs: str | int | None) -> Scope: ...
    def scope(self, *scopes: _ScopeArg, **attrs: str | int | None) -> Scope:
        """
        Make a scope inside this one,
        see :meth:`ReprContext.scope <yuio.string.ReprContext.scope>`.

        """

        scope = self._scope.inside(_parse_scopes(scopes, attrs))
        return Scope(self._context, scope)

    def get_color(self, spec: str | yuio.color.Color, /) -> yuio.color.Color:
        """
        Read the color of a scope inside this one,
        see :meth:`ReprContext.get_color <yuio.string.ReprContext.get_color>`.

        """

        return self._scope.get_color(spec, self._context._is_unicode)

    def get(self, slot: Slot[_t.Any, T], /) -> T:
        """
        Read a slot on this scope,
        see :meth:`ReprContext.get <yuio.string.ReprContext.get>`.

        """

        return self._scope.get(slot, self._context._is_unicode)


class _StyleContext:
    # Holds the open scope. A context belongs to one thread; compiled scopes
    # are shared.

    def __init__(self, theme: Theme, is_unicode: bool, /) -> None:
        compiled: _CompiledTheme = theme._yuio_internal__get_compiled()
        self._scope = compiled.get_scope()
        self._is_unicode = is_unicode

    @_t.overload
    def scope(
        self,
        *scopes: str | yuio.color.Color | tuple[str, _t.Mapping[str, str | int | None]],
    ) -> Scope: ...
    @_t.overload
    def scope(self, name: str, /, *names: str, **attrs: str | int | None) -> Scope: ...
    def scope(self, *scopes: _ScopeArg, **attrs: str | int | None) -> Scope:
        """
        Make a scope inside the open one, to open it or to read slots on it.

        :param scopes:
            scopes to make, each directly inside the one before: a name, or a tuple
            of a name and its attributes. A :class:`~yuio.color.Color` is laid over
            the color of the scope before it; selectors and slots other
            than :data:`~yuio.theme.COLOR` don't see it.
        :param attrs:
            attributes of the last scope, when all scopes are given as names.
            Selectors can test them. A value is converted with :func:`format`,
            and :data:`None` leaves the attribute out.
        :returns:
            the last scope. Until it is opened, it changes nothing in the context.
        :raises:
            :class:`ValueError` if a name is not a scope or attribute name,
            :class:`TypeError` if `attrs` don't follow a name, or if an attribute
            value is a :class:`bool`; spell on and off states ``"yes"``
            and ``"no"``.
        :example:
            ::

                with ctx.scope("heading", level=1):
                    marker = ctx.get(yuio.theme.MARKER)

                label = ctx.scope("kbd", key="enter").get(yuio.theme.KEY_LABEL)

                with ctx.scope(("task", {"status": "done"}), "bar"):
                    ...

        """

        return Scope(self, self._scope.inside(_parse_scopes(scopes, attrs)))

    def _color_scope(self, color: str | yuio.color.Color | None, /) -> Scope:
        # The scope that text rendered in this color opens.
        return Scope(self, self._scope.inside_color(color))

    def get_color(self, spec: str | yuio.color.Color, /) -> yuio.color.Color:
        """
        Read the color of a scope inside the open one: ``get_color("a b")`` is
        ``scope("a", "b").get(COLOR)``.

        :param spec:
            names of scopes separated by spaces, each directly inside the one
            before, or a :class:`~yuio.color.Color`, as in :meth:`scope`.
        :returns:
            the finished color.
        :raises:
            :class:`ValueError` if a word of `spec` is not a name.

        """

        return self._scope.get_color(spec, self._is_unicode)

    def get(self, slot: Slot[_t.Any, T], /) -> T:
        """
        Read a slot on the open scope.

        ``get(COLOR)`` is the finished color of the open scope. Slots that hold text
        read as the text for this terminal.

        :param slot:
            a slot, such as :data:`~yuio.theme.COLOR`.
        :returns:
            the value theme rules give the slot on the open scope,
            or the slot's :attr:`~yuio.theme.Slot.unset` value if no rule does.

        """

        return self._scope.get(slot, self._is_unicode)

    @property
    def cache_key(self) -> _t.Hashable:
        """
        A key that differs when the open scopes or the terminal's Unicode
        support differ.

        Keep it beside text rendered in this context, and render the text again
        when the key differs. Keys are compared for equality only.

        """

        return self._scope.compiled, self._scope.path, self._is_unicode


_COLOR_NAMES = [
    "background",
    "foreground",
    "black",
    "bright_black",
    "red",
    "bright_red",
    "green",
    "bright_green",
    "yellow",
    "bright_yellow",
    "blue",
    "bright_blue",
    "magenta",
    "bright_magenta",
    "cyan",
    "bright_cyan",
    "white",
    "bright_white",
]


@_t.final
class _ImmutableDict(_t.Mapping[K, V], _t.Generic[K, V]):
    def __init__(self, data: dict[K, V], attr: str):
        self._data = data
        self._attr = attr

    @_t.override
    def items(self) -> _t.ItemsView[K, V]:
        return self._data.items()

    @_t.override
    def keys(self) -> _t.KeysView[K]:
        return self._data.keys()

    @_t.override
    def values(self) -> _t.ValuesView[V]:
        return self._data.values()

    @_t.override
    def __len__(self) -> int:
        return len(self._data)

    @_t.override
    def __getitem__(self, key: K) -> V:
        return self._data[key]

    @_t.override
    def __iter__(self) -> _t.Iterator[K]:
        return iter(self._data)

    @_t.override
    def __contains__(self, key: object) -> bool:
        return key in self._data

    @_t.override
    def __repr__(self) -> str:
        return repr(self._data)

    def __setitem__(self, key: K, item: V) -> _t.NoReturn:
        raise TypeError(f"Theme.{self._attr} is immutable")

    def __delitem__(self, key: K) -> _t.NoReturn:
        raise TypeError(f"Theme.{self._attr} is immutable")


@_t.final
class _ReadOnlyDescriptor:
    def __set_name__(self, owner: object, attr: str):
        self._attr = attr
        self._private_name = f"_yuio_internal__{attr}"

    def __get__(
        self, instance: object | None, owner: type[object] | None = None
    ) -> _t.Any:
        if instance is None:  # pragma: no cover
            return self
        # Read on a theme class, `instance` is that class.
        cls = instance if isinstance(instance, type) else type(instance)
        return cls.__dict__[self._private_name]

    def __set__(self, instance: object, value: _t.Any) -> _t.NoReturn:
        raise TypeError(f"Theme.{self._attr} is immutable")

    def __delete__(self, instance: object) -> _t.NoReturn:
        raise TypeError(f"Theme.{self._attr} is immutable")


# The theme class whose `__init__` or `for_term` runs in this context.
_running_class: contextvars.ContextVar[type[Theme] | None] = contextvars.ContextVar(
    "_running_class", default=None
)


def _running_as(
    cls: type[Theme], method: _t.Callable[..., T], /
) -> _t.Callable[..., T]:
    @functools.wraps(method)
    def wrapped(*args: _t.Any, **kwargs: _t.Any) -> T:
        token = _running_class.set(cls)
        try:
            return method(*args, **kwargs)
        finally:
            _running_class.reset(token)

    return wrapped


class _ThemeMeta(type):
    # `Theme.colors` goes through `_ThemeMeta.__dict__["colors"]`, and
    # `theme.colors` through `Theme.__dict__["colors"]`, which `__new__` puts
    # into every theme class. Both return `Theme.__dict__["_yuio_internal__colors"]`:
    # the table written in that class's namespace. `rules` works the same way.
    # `Theme.__dict__["_yuio_internal__block"]` is a `_Block` with both tables parsed.

    locals()["colors"] = _ReadOnlyDescriptor()
    locals()["rules"] = _ReadOnlyDescriptor()

    def __new__(
        mcs, name: str, bases: tuple[type, ...], ns: dict[str, _t.Any], **kwargs: _t.Any
    ) -> _ThemeMeta:
        # Parse the class's tables, so a mistake fails where the class is written.
        qualname = ns.get("__qualname__", name)
        block = _Block()
        colors = ns.pop("colors", {})
        if not isinstance(colors, _t.Mapping):
            raise ThemeError(
                f"{qualname}.colors: expected a mapping of color names to colors, "
                f"not {type(colors).__name__}"
            )
        for key, value in colors.items():
            try:
                block.colors[key] = _parse_named_color(key, value)
            except ThemeError as e:
                raise ThemeError(f"{qualname}.colors[{key!r}]: {e}") from None
        rules = ns.pop("rules", {})
        if not isinstance(rules, _t.Mapping):
            raise ThemeError(
                f"{qualname}.rules: expected a mapping of selectors to rule values, "
                f"not {type(rules).__name__}"
            )
        for selector, value in rules.items():
            where = f"{qualname}.rules[{selector!r}]"
            try:
                block.rules.append(_parse_rule(where, selector, value))
            except ThemeError as e:
                raise ThemeError(f"{where}: {e}") from None
        ns["_yuio_internal__block"] = block
        ns["_yuio_internal__colors"] = _ImmutableDict(dict(colors), "colors")
        ns["_yuio_internal__rules"] = _ImmutableDict(dict(rules), "rules")
        ns["colors"] = _ReadOnlyDescriptor()
        ns["rules"] = _ReadOnlyDescriptor()

        # Create metaclass instance.
        cls = super().__new__(mcs, name, bases, ns, **kwargs)

        # What `__init__` and `for_term` add to a theme ranks with this class.
        theme_cls = _t.cast("type[Theme]", cls)
        if init := cls.__dict__.get("__init__", None):
            setattr(cls, "__init__", _running_as(theme_cls, init))  # noqa: B010
        if for_term := cls.__dict__.get("for_term", None):

            @functools.wraps(for_term)
            def _checked_for_term(self, *args, **kwargs):
                result = for_term(self, *args, **kwargs)
                if result is self or not isinstance(result, Theme):
                    raise TypeError(
                        f"{cls.__name__}.for_term must return a copy of the theme, "
                        f"such as the result of super().for_term(term, palette)"
                    )
                return result

            setattr(cls, "for_term", _running_as(theme_cls, _checked_for_term))  # noqa: B010

        return cls


@_tx.open
class Theme(metaclass=_ThemeMeta):
    """
    Base class for Yuio themes.

    A theme can be read from any thread at any time. Changing it is not
    thread-safe, so don't change a theme after handing it to Yuio. A rendering
    context, and any context made from it, belongs to one thread at a time.

    """

    progress_bar_width: int = 15
    """
    Width of a progress bar for :class:`yuio.io.Task`.

    """

    spinner_update_rate_ms: int = 200
    """
    How often the spinner pattern changes.

    """

    colors: _t.Mapping[str, str | yuio.color.Color] = {}
    """
    Colors of this theme class, each mapping a color name to color text
    or a :class:`~yuio.color.Color`.

    Color text is color names and color codes (``#rrggbb`` for a foreground,
    ``bg#rrggbb`` for a background), separated by spaces; each one is laid over
    the ones before it. Every color name is also a scope name: a scope named
    like a color takes that color.

    For example:

    .. code-block:: python

        colors = {
            "heading_color": "bold",
            "error_color": "red",
            "error_heading_color": "heading_color error_color",
        }

    Here, ``error_heading_color`` is bold and red.

    A malformed name or value, or a table that is not a mapping, raises
    :class:`ThemeError` when the class is created.

    Read on a theme class, this is the table that class wrote, without the colors
    of its bases; a color it writes replaces a base's color of the same name.
    Read on a theme object, it is the table of the object's class. It is immutable;
    use :meth:`~Theme.set_color` to set a color on a theme object.

    """

    rules: _t.Mapping[str, RuleValue] = {}
    """
    Rules of this theme class, each mapping a selector to what the scopes
    it matches get: color text, a :class:`~yuio.color.Color`,
    a :class:`SlotValue`, or a list of them.

    A malformed selector or value, or a table that is not a mapping, raises
    :class:`ThemeError` when the class is created.

    Read on a theme class, this is the table that class wrote, without the rules
    of its bases. Read on a theme object, it is the table of the object's class.
    It is immutable; use :meth:`~Theme.add_rule` to add a rule to a theme object.

    """

    # Colors and rules set on this object, under the class whose `__init__`
    # or `for_term` set them, or under `None` when set from anywhere else.
    _yuio_internal__added: dict[type[Theme] | None, _Block] | None = None

    _yuio_internal__compiled: _CompiledTheme | None = None

    def __copy__(self) -> _t.Self:
        """
        Copy this theme, as :func:`copy.copy` does.

        Colors set with :meth:`~Theme.set_color` and rules added
        with :meth:`~Theme.add_rule` are copied, so setting or adding more
        on the copy leaves the original intact. Any other attribute is shared
        between the two. Override this method to copy your own state.

        """

        theme = object.__new__(type(self))
        vars(theme).update(vars(self))
        if self._yuio_internal__added is not None:
            theme._yuio_internal__added = {
                cls: _Block(dict(block.colors), list(block.rules))
                for cls, block in self._yuio_internal__added.items()
            }
        return theme

    def for_term(
        self,
        term: yuio.term.Term,
        palette: yuio.term.TerminalPalette | None,
        /,
    ) -> _t.Self:
        """
        Return the theme adjusted for use on a particular terminal.

        This method gives the theme a chance to inspect the terminal and its
        palette, and adjust its colors to fit the destination.

        :param term:
            destination the theme is for.
        :param palette:
            colors the terminal reported, if it was asked and it answered;
            see :func:`yuio.io.setup` and
            :func:`yuio.term.query_terminal_palette`.
        :returns:
            a copy of this theme, optionally with adjusted values.

        :example:

            .. code-block:: python

                class MyTheme(yuio.theme.DefaultTheme):
                    def for_term(self, term, palette, /):
                        theme = super().for_term(term, palette)
                        if palette is not None:
                            theme.set_color(
                                "accent_color",
                                yuio.color.Color(fore=palette.magenta),
                            )
                        return theme

        """

        return copy.copy(self)

    def set_color(self, name: str, color: str | yuio.color.Color, /) -> None:
        """
        Set a color on this theme object, as if it were written
        in :attr:`~Theme.colors`.

        A color set from ``__init__`` or ``for_term`` counts as written after
        the table of the class whose method is running, so a derived class
        that writes the same name replaces it. A color set from anywhere else
        replaces the colors of every class.

        :param name:
            color name.
        :param color:
            color text or a :class:`~yuio.color.Color`.
        :raises ThemeError:
            if the name or the color is malformed.

        """

        try:
            text = _parse_named_color(name, color)
        except ThemeError as e:
            raise ThemeError(f"set_color({name!r}): {e}") from None
        self._yuio_internal__added_block().colors[name] = text
        self._yuio_internal__compiled = None

    def add_rule(self, selector: str, value: RuleValue, /) -> None:
        """
        Add a rule to this theme object, as if it were written in :attr:`~Theme.rules`.

        A rule added from ``__init__`` or ``for_term`` counts as written after
        the table of the class whose method is running. A rule added from anywhere
        else counts as written after the rules of every class.

        :param selector:
            selector of the scopes the rule applies to.
        :param value:
            color text, a :class:`~yuio.color.Color`, a :class:`SlotValue`,
            or a list of them.
        :raises ThemeError:
            if the selector or the value is malformed.

        """

        where = f"add_rule({selector!r})"
        try:
            rule = _parse_rule(where, selector, value)
        except ThemeError as e:
            raise ThemeError(f"{where}: {e}") from None
        self._yuio_internal__added_block().rules.append(rule)
        self._yuio_internal__compiled = None

    def resolve_color(self, color: str, /) -> yuio.color.Color:
        """
        Read a color by name.

        If color names refer to each other in a loop, the name that closes
        the loop adds nothing, and the theme warns about it
        with ``RecursiveThemeWarning`` when it is first used.

        :param color:
            color names and color codes (``#rrggbb`` for a foreground,
            ``bg#rrggbb`` for a background), separated by spaces. Each one
            is laid over the ones before it. A name the theme doesn't define
            adds nothing.
        :returns:
            the finished color.
        :raises ThemeError:
            if a word of `color` is neither a name nor a color code.

        """

        # A color doesn't depend on the terminal, so either resolver will do.
        resolver, _ = self._yuio_internal__get_compiled().resolvers
        return resolver.resolve_color(_parse_color_text(color))

    def _yuio_internal__added_block(self) -> _Block:
        cls = _running_class.get()
        if cls is not None and not isinstance(self, cls):
            cls = None
        if self._yuio_internal__added is None:
            self._yuio_internal__added = {}
        return self._yuio_internal__added.setdefault(cls, _Block())

    def _yuio_internal__blocks(self) -> list[_Block]:
        # In compile order: for each theme class, base first, its table and then
        # what its methods set on this object; last, what was set from elsewhere.
        added = self._yuio_internal__added or {}
        blocks: list[_Block | None] = []
        for base in reversed(type(self).__mro__):
            if issubclass(base, Theme):
                blocks += [base.__dict__["_yuio_internal__block"], added.get(base)]
        blocks.append(added.get(None))
        return [
            block
            for block in blocks
            if block is not None and (block.colors or block.rules)
        ]

    def _yuio_internal__get_compiled(self) -> _CompiledTheme:
        if (compiled := self._yuio_internal__compiled) is None:
            blocks = self._yuio_internal__blocks()
            compiled = _CompiledTheme(blocks) if blocks else _EMPTY_THEME
            # Stored first, so code that shows a warning can use this theme.
            self._yuio_internal__compiled = compiled
            for loop in compiled.loops:
                warnings.warn(
                    f"color names refer to each other in a loop: {loop}",
                    RecursiveThemeWarning,
                )
        return compiled

    def check(self) -> None:
        """
        Check that no color names of this theme refer to each other in a loop.

        This method resolves every color of the theme, so call it from unit tests
        of your application. It never warns and leaves the theme as it was.
        To check the colors a ``for_term`` sets, check the theme it returns.

        :raises ThemeError:
            for the first loop, naming its colors in order,
            such as ``a -> b -> c -> a``.

        """

        _CompiledTheme(self._yuio_internal__blocks(), strict=True)


@_tx.open
class BaseTheme(Theme):
    """
    This theme defines :ref:`common colors <common-tags>` that are commonly used
    in :ref:`inline color tags <color-tags>`.

    """

    colors = {
        #
        # Common tags
        # -----------
        "code": "bold",
        "note": "cyan",
        "strong": "note",
        "em": "italic",
        "path": "underline",
        "flag": "note",
        "kbd": "note",
        "gui": "kbd",
        #
        # Styles
        # ------
        "bold": yuio.color.Color.STYLE_BOLD,
        "b": "bold",
        "dim": yuio.color.Color.STYLE_DIM,
        "d": "dim",
        "italic": yuio.color.Color.STYLE_ITALIC,
        "i": "italic",
        "underline": yuio.color.Color.STYLE_UNDERLINE,
        "u": "underline",
        "inverse": yuio.color.Color.STYLE_INVERSE,
        "regular": yuio.color.Color.STYLE_NORMAL,
        #
        # Foreground
        # ----------
        # Note: we don't have tags for background because it's impossible to guarantee
        # that they'll work nicely with whatever foreground you choose. Prefer using
        # `inverse` instead.
        "normal": yuio.color.Color.FORE_NORMAL,
        "muted": yuio.color.Color.FORE_NORMAL_DIM,
        "black": yuio.color.Color.FORE_BLACK,
        "red": yuio.color.Color.FORE_RED,
        "green": yuio.color.Color.FORE_GREEN,
        "yellow": yuio.color.Color.FORE_YELLOW,
        "blue": yuio.color.Color.FORE_BLUE,
        "magenta": yuio.color.Color.FORE_MAGENTA,
        "cyan": yuio.color.Color.FORE_CYAN,
        "white": yuio.color.Color.FORE_WHITE,
    }


@_tx.open
class DefaultTheme(BaseTheme):
    """
    Default Yuio theme. Adapts for terminal background color,
    if one can be detected.

    This theme defines :ref:`main colors <main-colors>`, which you can override
    by subclassing. Its rules are written in terms of the main colors where
    they can be, so overriding a main color restyles every scope that uses it.

    """

    colors: _t.Mapping[str, str | yuio.color.Color] = {
        "note": "accent_color_2",
        #
        # Main settings
        # -------------
        # This section controls the overall theme look.
        # Most likely you'll want to change accent colors from here.
        "heading_color": "bold primary_color",
        "primary_color": "normal",
        "accent_color": "magenta",
        "accent_color_2": "cyan",
        "secondary_color": "muted",
        "error_color": "red",
        "warning_color": "yellow",
        "success_color": "green",
        "critical_color": "inverse error_color",
        "low_priority_color_a": "muted",
        "low_priority_color_b": "muted",
        #
        # Terminal palette
        # ----------------
        **{f"term_{name}": yuio.color.Color.NONE for name in _COLOR_NAMES},
    }
    """
    The :ref:`main colors <main-colors>`, the :ref:`terminal colors <term-colors>`,
    and ``note`` in the second accent color.

    """

    rules = {
        #
        # Highlighted code
        # ----------------
        "hl": "primary_color",
        "kwd": "bold",
        "str": "yellow",
        "str esc": "accent_color",
        "punct": "secondary_color",
        "comment": "green",
        "lit": "blue",
        "type": "cyan",
        "key": "bold",
        "anchor": "accent_color",
        "prog": "bold underline",
        "meta": "accent_color",
        "added": "green",
        "removed": "red",
        "error": "bold error_color",
        "doctest_marker": "accent_color",
        "doctest_marker continue": "secondary_color",
        "hl[syntax=sh-usage] metavar": "bold",
        "hl[syntax=sh-usage] value": "normal",
        #
        # Tracebacks
        # ----------
        "traceback heading": "bold error_color",
        "traceback message": "bold error_color",
        "frame[origin=lib]": "dim",
        "frame > func": "accent_color",
        "frame > lineno": "accent_color",
        # Unlike elsewhere, `path` isn't underlined and `error` isn't bold in a frame.
        "frame > path": ["accent_color", yuio.color.Color(underline=False)],
        "frame > error": ["error_color", yuio.color.Color(bold=False)],
        #
        # Markers and headings
        # --------------------
        "marker": "secondary_color",
        "heading": "heading_color",
        "heading[level=1]": ["accent_color", MARKER("⣿ ", ascii="# ")],
        "heading > marker": "heading_color accent_color",
        #
        # Messages
        # --------
        "msg[tag=info]": "primary_color",
        "msg[tag=warning]": "warning_color",
        "msg[tag=error]": "error_color",
        "msg[tag=success]": "heading_color success_color",
        "msg[tag=failure]": "heading_color error_color",
        # A message's marker isn't bold, but stays dim in a task's pane.
        "msg[tag=success] > marker": yuio.color.Color(bold=False),
        "msg[tag=failure] > marker": yuio.color.Color(bold=False),
        #
        # Log messages
        # ------------
        "log field[name=name]": "dim accent_color_2",
        **{
            f"log field[name={f}]": "dim"
            for f in (
                "pathname",
                "filename",
                "module",
                "lineno",
                "funcName",
                "created",
                "asctime",
                "msecs",
                "relativeCreated",
                "thread",
                "threadName",
                "taskName",
                "process",
                "processName",
            )
        },
        **{f"log field[name={f}]": "heading_color" for f in ("levelname", "levelno")},
        **{
            f"log[level={level}] field[name={f}]": color
            for f in ("levelname", "levelno")
            for level, color in (
                ("critical", "critical_color"),
                ("error", "error_color"),
                ("warning", "warning_color"),
                ("info", "success_color"),
                ("debug", "dim"),
            )
        },
        **{f"log field[name={f}]": "primary_color" for f in ("message", "colMessage")},
        **{
            f"log[level={level}] field[name={f}]": color
            for f in ("message", "colMessage")
            for level, color in (("critical", "bold error_color"), ("debug", "dim"))
        },
        #
        # Documents
        # ---------
        "break": ["secondary_color", BREAK("╌╌╌╌╌╌╌╌", ascii="--------")],
        "list > item": MARKER("•   ", ascii="*   "),
        "quote": MARKER(">   "),
        "codeblock": MARKER("    "),
        "admonition title": "heading_color blue",
        "admonition > title > marker": yuio.color.Color(bold=False),
        "admonition body": ["blue", MARKER("    ")],
        "admonition[kind=attention] > title": "warning_color",
        "admonition[kind=attention] > body": "warning_color",
        "admonition[kind=caution] > title": "warning_color",
        "admonition[kind=caution] > body": "warning_color",
        "admonition[kind=danger] > title": "error_color",
        "admonition[kind=danger] > body": "error_color",
        "admonition[kind=error] > title": "error_color",
        "admonition[kind=error] > body": "error_color",
        "admonition[kind=hint] > title": "success_color",
        "admonition[kind=hint] > body": "success_color",
        "admonition[kind=important] > title": "warning_color",
        "admonition[kind=important] > body": "warning_color",
        "admonition[kind=seealso] > title": "success_color",
        "admonition[kind=seealso] > body": "success_color",
        "admonition[kind=tip] > title": "success_color",
        "admonition[kind=tip] > body": "success_color",
        "admonition[kind=warning] > title": "warning_color",
        "admonition[kind=warning] > body": "warning_color",
        "admonition[kind=versionadded] > title": "success_color",
        "admonition[kind=versionadded] > body": "success_color",
        "admonition[kind=versionchanged] > title": "warning_color",
        "admonition[kind=versionchanged] > body": "warning_color",
        "admonition[kind=deprecated] > title": "error_color",
        "admonition[kind=deprecated] > body": "error_color",
        "admonition[kind=definition] > title": "primary_color",
        "admonition[kind=definition] > body": "primary_color",
        "admonition[kind=field] > title": "primary_color",
        "admonition[kind=field] > body": "primary_color",
        "admonition[kind=unknown-dir] > title": "primary_color",
        "admonition[kind=unknown-dir] > body": "primary_color",
        #
        # Document roles
        # --------------
        "role[name=footnote]": "secondary_color",
        "role[name=flag]": "flag",
        "role[name=code]": "code",
        "role[name=literal]": "em",
        "role[name=math]": "em",
        "role[name=abbr]": "em",
        "role[name=command]": "em",
        "role[name=dfn]": "em",
        "role[name=mailheader]": "em",
        "role[name=makevar]": "em",
        "role[name=mimetype]": "em",
        "role[name=newsgroup]": "em",
        "role[name=program]": "flag",
        "role[name=regexp]": "code",
        "role[name=cve]": "em",
        "role[name=cwe]": "em",
        "role[name=pep]": "em",
        "role[name=rfc]": "em",
        "role[name=manpage]": "em",
        "role[name=any]": "em",
        "role[name=doc]": "em",
        "role[name=download]": "em",
        "role[name=envvar]": "code",
        "role[name=keyword]": "em",
        "role[name=numref]": "em",
        "role[name=option]": "flag",
        "role[name=cmdoption]": "flag",
        "role[name=ref]": "em",
        "role[name=term]": "em",
        "role[name=token]": "em",
        "role[name=eq]": "em",
        "role[name=kbd]": "kbd",
        "role[name=guilabel]": "note",
        "role[name=guilabel] > accelerator": "underline",
        "role[name=menuselection]": ["note", SEPARATOR(" → ", ascii="->")],
        "role[name=menuselection] > accelerator": "underline",
        "role[name=file]": "path",
        "role[name=file] > variable": "italic",
        "role[name=samp]": "code",
        "role[name=samp] > variable": "italic",
        "role[name=cli:cfg]": "code",
        "role[name=cli:field]": "code",
        "role[name=cli:obj]": "code",
        "role[name=cli:env]": "code",
        "role[name=cli:any]": "code",
        "role[name=cli:cmd]": "flag",
        "role[name=cli:flag]": "flag",
        "role[name=cli:arg]": "flag",
        "role[name=cli:opt]": "flag",
        "role[name=cli:cli]": "flag",
        #
        # Command line
        # ------------
        "cli-error help": "green",
        # `heading` sets a foreground, which would hide the note's green.
        "cli-error help heading": "green",
        "cli-help heading": ["green", MARKER("")],
        "cli-help tail": "dim",
        "cli-help > doc > more": "secondary_color",
        # A default value sets no foreground, so the note's green would reach it.
        "cli-error help tail": "primary_color dim",
        #
        # Widgets
        # -------
        "widget": "primary_color",
        "widget > marker": "accent_color",
        #
        # Questions
        # ---------
        "question": ["heading_color", MARKER("> ")],
        # The question is bold; its marker, its error line and its details are not.
        "question > marker": "regular secondary_color",
        "question > msg[tag=error]": ["regular error_color", MARKER("▲ ", ascii="! ")],
        "question > msg[tag=error] > marker": "secondary_color",
        "question details": "regular secondary_color",
        "question default": "code",
        "question answer": "code",
        #
        # Inputs
        # ------
        "input": MARKER("> "),
        "search input": MARKER("/ "),
        "input > marker": "accent_color",
        "input esc": "white",
        "input error": "bold underline error_color",
        "input placeholder": "secondary_color",
        #
        # Grids and options
        # -----------------
        # Kind, then tick, then cursor: rules with as many conditions apply in the order
        # written, so the option under the cursor loses its kind color, and a ticked
        # option shows the tick's. A kind's bold reaches neither the option under the
        # cursor nor the marks and brackets.
        "option[kind=dir]": "blue",
        "option[kind=exec]": "red",
        "option[kind=symlink]": "magenta",
        "option[kind=socket]": "green",
        "option[kind=pipe]": "yellow",
        "option[kind=block_device]": "cyan bold",
        "option[kind=char_device]": "yellow bold",
        "option[selected=yes]": ["accent_color_2 bold", CHECK_MARK("◉ ", ascii="* ")],
        "option[active=yes]": ["regular accent_color", MARKER("> ")],
        "option[selected=no]": CHECK_MARK("○ ", ascii="- "),
        "option[active=yes][selected=yes]": "bold",
        "option marker": "regular primary_color",
        "option[selected=yes] marker": "accent_color_2 bold",
        "option[active=yes] marker": "accent_color",
        "option[active=yes][selected=yes] marker": "bold",
        "option prefix": "primary_color",
        "option[selected=yes] prefix": "accent_color_2 bold",
        "option[active=yes] prefix": "accent_color",
        "option[active=yes][selected=yes] prefix": "bold",
        "option suffix": "primary_color",
        "option[selected=yes] suffix": "accent_color_2 bold",
        "option[active=yes] suffix": "accent_color",
        "option[active=yes][selected=yes] suffix": "bold",
        "option aside": "accent_color_2",
        "option[kind=original] aside": "success_color",
        "option[kind=corrected] aside": "error_color",
        "option[selected=yes] aside": "accent_color_2",
        "option aside punct": "regular secondary_color",
        "option[selected=yes] aside punct": "bold",
        "grid > empty": "accent_color",
        "grid status": "low_priority_color_b",
        "grid status number": "low_priority_color_a",
        #
        # Widget help
        # -----------
        "help-bar > action": "low_priority_color_b",
        "help-bar > hint": "low_priority_color_a",
        # Mutes a description in the help bar: `hl` colors it with one condition, its
        # tokens with up to three (`hl[syntax=sh-usage] metavar`).
        "help-bar hint hl": "regular low_priority_color_a",
        "widget help-bar hint hl *": "regular low_priority_color_a",
        "help-bar > action > kbd": "low_priority_color_a",
        "help-bar > sep": "low_priority_color_b",
        "help-bar > action > sep": "low_priority_color_b",
        "help-menu": MARKER(":", ascii=""),
        "help-menu > marker": "accent_color",
        "help-menu > empty": "accent_color",
        "help-menu > heading": "heading_color",
        "help-menu > action > sep": "secondary_color",
        "kbd[key=alt]": KEY_LABEL("M-"),
        "kbd[key=ctrl]": KEY_LABEL("C-"),
        "kbd[key=shift]": KEY_LABEL("S-"),
        "kbd[key=enter]": KEY_LABEL("ret"),
        "kbd[key=escape]": KEY_LABEL("esc"),
        "kbd[key=insert]": KEY_LABEL("ins"),
        "kbd[key=delete]": KEY_LABEL("del"),
        "kbd[key=backspace]": KEY_LABEL("bsp"),
        "kbd[key=tab]": KEY_LABEL("tab"),
        "kbd[key=home]": KEY_LABEL("home"),
        "kbd[key=end]": KEY_LABEL("end"),
        "kbd[key=page_up]": KEY_LABEL("pgup"),
        "kbd[key=page_down]": KEY_LABEL("pgdn"),
        "kbd[key=arrow_up]": KEY_LABEL("↑", ascii="up"),
        "kbd[key=arrow_down]": KEY_LABEL("↓", ascii="down"),
        "kbd[key=arrow_left]": KEY_LABEL("←", ascii="left"),
        "kbd[key=arrow_right]": KEY_LABEL("→", ascii="right"),
        "kbd[key=space]": KEY_LABEL("␣", ascii="space"),
        "kbd[key=f1]": KEY_LABEL("f1"),
        "kbd[key=f2]": KEY_LABEL("f2"),
        "kbd[key=f3]": KEY_LABEL("f3"),
        "kbd[key=f4]": KEY_LABEL("f4"),
        "kbd[key=f5]": KEY_LABEL("f5"),
        "kbd[key=f6]": KEY_LABEL("f6"),
        "kbd[key=f7]": KEY_LABEL("f7"),
        "kbd[key=f8]": KEY_LABEL("f8"),
        "kbd[key=f9]": KEY_LABEL("f9"),
        "kbd[key=f10]": KEY_LABEL("f10"),
        "kbd[key=f11]": KEY_LABEL("f11"),
        "kbd[key=f12]": KEY_LABEL("f12"),
        #
        # Tasks and progress bars
        # -----------------------
        "task": ["heading_color", MARKER("> "), SPINNER_STATIC("⣿", ascii=">")],
        "task[status=running]": SPINNER("⣤⣤⣤⠶⠛⠛⠛⠶", ascii="|||/-\\"),
        "task > marker": "heading_color accent_color",
        "task[status=running] > marker": "accent_color",
        "task[status=done] > marker": "success_color",
        "task[status=error] > marker": "error_color",
        # `task` is bold; its parts are not.
        "task > sep": "regular secondary_color",
        "task > progress": "regular secondary_color",
        "task > aside": "regular primary_color",
        "task > bar": [
            "regular secondary_color",
            BAR_START("", ascii="["),
            BAR_END("", ascii="]"),
            BAR_DONE("■", ascii="-"),
            BAR_PENDING("□", ascii=" "),
            BAR_TRANSITION("", ascii=">"),
        ],
        "task > bar > done": [
            "accent_color",
            GRADIENT("term_bright_blue", "term_bright_magenta"),
        ],
        "task > bar > pending": "secondary_color",
        "task > pane": ["regular dim secondary_color", MARKER(" │  ", ascii=" |  ")],
        "task > more": "regular secondary_color",
        #
        # Rulers and cut text
        # -------------------
        "*": OVERFLOW("…", ascii="~"),
        "hr": "secondary_color",
        "hr[weight=1]": RULER(
            RulerParts(
                left_start="─",
                left_middle="─",
                left_end="╴",
                middle="─",
                right_start="╶",
                right_middle="─",
                right_end="─",
            ),
            ascii=RulerParts(
                left_start="-",
                left_middle="-",
                left_end=" ",
                middle="-",
                right_start=" ",
                right_middle="-",
                right_end="-",
            ),
        ),
        "hr[weight=2]": RULER(
            RulerParts(
                left_start="━",
                left_middle="━",
                left_end="╸",
                middle="━",
                right_start="╺",
                right_middle="━",
                right_end="━",
            ),
            ascii=RulerParts(
                left_start="=",
                left_middle="=",
                left_end=" ",
                middle="=",
                right_start=" ",
                right_middle="=",
                right_end="=",
            ),
        ),
    }

    @_t.override
    def for_term(
        self,
        term: yuio.term.Term,
        palette: yuio.term.TerminalPalette | None,
        /,
    ) -> _t.Self:
        theme = super().for_term(term, palette)

        if palette is None:
            return theme

        # Gradients look bad in other modes.
        if term.supports_colors_true:
            for name in _COLOR_NAMES:
                theme.set_color(
                    f"term_{name}", yuio.color.Color(fore=getattr(palette, name))
                )

        if palette.lightness == yuio.term.Lightness.UNKNOWN:
            return theme

        background = palette.background
        foreground = palette.foreground

        if palette.lightness is yuio.term.Lightness.DARK:
            theme.set_color(
                "low_priority_color_a",
                yuio.color.Color(
                    fore=foreground.match_luminosity(background.lighten(0.30))
                ),
            )
            theme.set_color(
                "low_priority_color_b",
                yuio.color.Color(
                    fore=foreground.match_luminosity(background.lighten(0.25))
                ),
            )
        else:
            theme.set_color(
                "low_priority_color_a",
                yuio.color.Color(
                    fore=foreground.match_luminosity(background.darken(0.30))
                ),
            )
            theme.set_color(
                "low_priority_color_b",
                yuio.color.Color(
                    fore=foreground.match_luminosity(background.darken(0.25))
                ),
            )

        return theme


def load() -> Theme:
    """
    Load the base theme: a :class:`DefaultTheme`, or the theme described by
    the file at ``YUIO_THEME_PATH``.

    The file's ``colors`` sets colors by name with :meth:`Theme.set_color`,
    so they replace what the theme's classes and their ``for_term`` set.
    Entries of the files listed in ``include`` come first, and the including
    file's own entries replace them. An entry that is not a color name with
    color text is skipped with a ``ThemeWarning``, and the rest still apply.

    """

    # NOTE: loading themes from json is beta, don't use it yet.

    if not (path := os.environ.get("YUIO_THEME_PATH")):
        return DefaultTheme()

    import yuio.config
    import yuio.parse

    class ThemeData(yuio.config.Config):
        include: list[str] | str | None = None
        progress_bar_width: _t.Annotated[int, yuio.parse.Ge(0)] | None = None
        spinner_update_rate_ms: _t.Annotated[int, yuio.parse.Ge(0)] | None = None
        colors: dict[str, yuio.parse.JsonValue] = yuio.config.field(
            default={},
            merge=lambda l, r: {**l, **r},
        )

    seen = set()
    stack = [pathlib.Path(path)]
    loaded_partials = []
    while stack:
        path = stack.pop()
        if not path.exists():
            warnings.warn(f"theme file {path} does not exist", ThemeWarning)
            continue
        if not path.is_file():
            warnings.warn(f"theme file {path} is not a file", ThemeWarning)
            continue
        # Includes are read next to `path`: a file link counts apart from its target,
        # a folder link doesn't.
        if (key := path.parent.resolve() / path.name) in seen:
            continue
        seen.add(key)
        try:
            loaded = ThemeData.load_from_json_file(path, ignore_unknown_fields=True)
        except yuio.parse.ParsingError as e:
            warnings.warn(str(e), ThemeWarning)
            continue
        loaded_partials.append(loaded)
        include = loaded.include
        if isinstance(include, str):
            include = [include]
        if include:
            stack.extend([path.parent / new_path for new_path in include])

    theme_data = ThemeData()
    for partial in reversed(loaded_partials):
        theme_data.update(partial)

    theme = DefaultTheme()

    if theme_data.progress_bar_width is not None:
        theme.progress_bar_width = theme_data.progress_bar_width
    if theme_data.spinner_update_rate_ms is not None:
        theme.spinner_update_rate_ms = theme_data.spinner_update_rate_ms

    for k, v in theme_data.colors.items():
        try:
            theme.set_color(k, v)  # type: ignore
        except ThemeError as e:
            warnings.warn(f"theme file entry colors[{k!r}]: {e}", ThemeWarning)

    return theme


class TableJunction(IntFlag):
    WEST = 1 << 0
    WEST_ALT = 1 << 1
    SOUTH = 1 << 2
    SOUTH_ALT = 1 << 3
    EAST = 1 << 4
    EAST_ALT = 1 << 5
    NORTH = 1 << 6
    NORTH_ALT = 1 << 7
    ALT_STYLE = 1 << 8

    @_t.override
    def __repr__(self) -> str:
        res = "".join(
            [
                ["", "n", "", "N"][
                    bool(self & self.NORTH) + 2 * bool(self & self.NORTH_ALT)
                ],
                ["", "e", "", "E"][
                    bool(self & self.EAST) + 2 * bool(self & self.EAST_ALT)
                ],
                ["", "s", "", "S"][
                    bool(self & self.SOUTH) + 2 * bool(self & self.SOUTH_ALT)
                ],
                ["", "w", "", "W"][
                    bool(self & self.WEST) + 2 * bool(self & self.WEST_ALT)
                ],
                ["-", "="][bool(self & self.ALT_STYLE)],
            ]
        )
        return f"<{self.__class__.__name__} {res}>"


# fmt: off
_TABLE_SYMBOLS_UNICODE: dict[int, str] = {
    0x000: " ", 0x040: "╵", 0x0C0: "╹", 0x010: "╶", 0x050: "└", 0x0D0: "┖", 0x030: "╺",
    0x070: "┕", 0x0F0: "┗", 0x001: "╴", 0x041: "┘", 0x0C1: "┚", 0x011: "─", 0x051: "┴",
    0x0D1: "┸", 0x031: "╼", 0x071: "┶", 0x0F1: "┺", 0x003: "╸", 0x043: "┙", 0x0C3: "┛",
    0x013: "╾", 0x053: "┵", 0x0D3: "┹", 0x033: "━", 0x073: "┷", 0x0F3: "┻", 0x004: "╷",
    0x044: "│", 0x0C4: "╿", 0x014: "┌", 0x054: "├", 0x0D4: "┞", 0x034: "┍", 0x074: "┝",
    0x0F4: "┡", 0x005: "┐", 0x045: "┤", 0x0C5: "┦", 0x015: "┬", 0x055: "┼", 0x0D5: "╀",
    0x035: "┮", 0x075: "┾", 0x0F5: "╄", 0x007: "┑", 0x047: "┥", 0x0C7: "┩", 0x017: "┭",
    0x057: "┽", 0x0D7: "╃", 0x037: "┯", 0x077: "┿", 0x0F7: "╇", 0x00C: "╻", 0x04C: "╽",
    0x0CC: "┃", 0x01C: "┎", 0x05C: "┟", 0x0DC: "┠", 0x03C: "┏", 0x07C: "┢", 0x0FC: "┣",
    0x00D: "┒", 0x04D: "┧", 0x0CD: "┨", 0x01D: "┰", 0x05D: "╁", 0x0DD: "╂", 0x03D: "┲",
    0x07D: "╆", 0x0FD: "╊", 0x00F: "┓", 0x04F: "┪", 0x0CF: "┫", 0x01F: "┱", 0x05F: "╅",
    0x0DF: "╉", 0x03F: "┳", 0x07F: "╈", 0x0FF: "╋", 0x100: " ", 0x140: "╵", 0x1C0: "║",
    0x110: "╶", 0x150: "└", 0x1D0: "╙", 0x130: "═", 0x170: "╘", 0x1F0: "╚", 0x101: "╴",
    0x141: "┘", 0x1C1: "╜", 0x111: "─", 0x151: "┴", 0x1D1: "╨", 0x131: "═", 0x171: "╧",
    0x1F1: "╩", 0x103: "╸", 0x143: "╛", 0x1C3: "╝", 0x113: "═", 0x153: "╧", 0x1D3: "╩",
    0x133: "═", 0x173: "╧", 0x1F3: "╩", 0x104: "╷", 0x144: "│", 0x1C4: "║", 0x114: "┌",
    0x154: "├", 0x1D4: "╟", 0x134: "╒", 0x174: "╞", 0x1F4: "╠", 0x105: "┐", 0x145: "┤",
    0x1C5: "╢", 0x115: "┬", 0x155: "┼", 0x1D5: "╫", 0x135: "╤", 0x175: "╪", 0x1F5: "╬",
    0x107: "╕", 0x147: "╡", 0x1C7: "╣", 0x117: "╤", 0x157: "╪", 0x1D7: "╬", 0x137: "╤",
    0x177: "╪", 0x1F7: "╬", 0x10C: "║", 0x14C: "║", 0x1CC: "║", 0x11C: "╓", 0x15C: "╟",
    0x1DC: "╟", 0x13C: "╔", 0x17C: "╠", 0x1FC: "╠", 0x10D: "╖", 0x14D: "╢", 0x1CD: "╢",
    0x11D: "╥", 0x15D: "╫", 0x1DD: "╫", 0x13D: "╦", 0x17D: "╬", 0x1FD: "╬", 0x10F: "╗",
    0x14F: "╣", 0x1CF: "╣", 0x11F: "╦", 0x15F: "╬", 0x1DF: "╬", 0x13F: "╦", 0x17F: "╬",
    0x1FF: "╬",
}
# fmt: on

# fmt: off
_TABLE_SYMBOLS_ASCII: dict[int, str] = {
    0x000: " ", 0x040: "+", 0x0C0: "+", 0x010: "+", 0x050: "+", 0x0D0: "+", 0x030: "+",
    0x070: "+", 0x0F0: "+", 0x001: "+", 0x041: "+", 0x0C1: "+", 0x011: "-", 0x051: "+",
    0x0D1: "+", 0x031: "+", 0x071: "+", 0x0F1: "+", 0x003: "+", 0x043: "+", 0x0C3: "+",
    0x013: "+", 0x053: "+", 0x0D3: "+", 0x033: "=", 0x073: "+", 0x0F3: "+", 0x004: "+",
    0x044: "|", 0x0C4: "+", 0x014: "+", 0x054: "+", 0x0D4: "+", 0x034: "+", 0x074: "+",
    0x0F4: "+", 0x005: "+", 0x045: "+", 0x0C5: "+", 0x015: "+", 0x055: "+", 0x0D5: "+",
    0x035: "+", 0x075: "+", 0x0F5: "+", 0x007: "+", 0x047: "+", 0x0C7: "+", 0x017: "+",
    0x057: "+", 0x0D7: "+", 0x037: "+", 0x077: "+", 0x0F7: "+", 0x00C: "+", 0x04C: "+",
    0x0CC: "|", 0x01C: "+", 0x05C: "+", 0x0DC: "+", 0x03C: "+", 0x07C: "+", 0x0FC: "+",
    0x00D: "+", 0x04D: "+", 0x0CD: "+", 0x01D: "+", 0x05D: "+", 0x0DD: "+", 0x03D: "+",
    0x07D: "+", 0x0FD: "+", 0x00F: "+", 0x04F: "+", 0x0CF: "+", 0x01F: "+", 0x05F: "+",
    0x0DF: "+", 0x03F: "+", 0x07F: "+", 0x0FF: "+", 0x100: " ", 0x140: "+", 0x1C0: "#",
    0x110: "+", 0x150: "+", 0x1D0: "#", 0x130: "#", 0x170: "#", 0x1F0: "#", 0x101: "+",
    0x141: "+", 0x1C1: "#", 0x111: "-", 0x151: "+", 0x1D1: "#", 0x131: "#", 0x171: "#",
    0x1F1: "#", 0x103: "#", 0x143: "#", 0x1C3: "#", 0x113: "#", 0x153: "#", 0x1D3: "#",
    0x133: "*", 0x173: "#", 0x1F3: "#", 0x104: "+", 0x144: "|", 0x1C4: "#", 0x114: "+",
    0x154: "+", 0x1D4: "#", 0x134: "#", 0x174: "#", 0x1F4: "#", 0x105: "+", 0x145: "+",
    0x1C5: "#", 0x115: "+", 0x155: "+", 0x1D5: "#", 0x135: "#", 0x175: "#", 0x1F5: "#",
    0x107: "#", 0x147: "#", 0x1C7: "#", 0x117: "#", 0x157: "#", 0x1D7: "#", 0x137: "#",
    0x177: "#", 0x1F7: "#", 0x10C: "#", 0x14C: "#", 0x1CC: "*", 0x11C: "#", 0x15C: "#",
    0x1DC: "#", 0x13C: "#", 0x17C: "#", 0x1FC: "#", 0x10D: "#", 0x14D: "#", 0x1CD: "#",
    0x11D: "#", 0x15D: "#", 0x1DD: "#", 0x13D: "#", 0x17D: "#", 0x1FD: "#", 0x10F: "#",
    0x14F: "#", 0x1CF: "#", 0x11F: "#", 0x15F: "#", 0x1DF: "#", 0x13F: "#", 0x17F: "#",
    0x1FF: "#",
}
# fmt: on
