Themes
======

    Customizing Yuio's appearance.


Create and install a theme class
--------------------------------

All visual settings live in :class:`yuio.theme.Theme`. Create a new class
that derives from :class:`yuio.theme.DefaultTheme`:

.. code-block:: python

    import yuio.theme

    class Theme(yuio.theme.DefaultTheme):
        ...

In a Yuio app, set :attr:`App.theme <yuio.app.App.theme>`. Without an app, pass
a theme instance to :func:`yuio.io.setup`:

.. tab-set::

    .. tab-item:: App

        .. code-block:: python

            import yuio.app

            @yuio.app.app
            def main():
                ...

            main.theme = Theme()

    .. tab-item:: Setup

        .. code-block:: python

            yuio.io.setup(theme=Theme())


Configure colors
----------------

Set up accent color
~~~~~~~~~~~~~~~~~~~

The easiest way to customize default theme is to change main colors:

.. literalinclude:: /../../examples/docs/themes_accent_colors.py
    :language: python
    :lines: 6-12

.. vhs-inline::
    :width: 480
    :height: 240

    Set FontSize 35
    Source "docs/source/_tapes/_config.tape"
    Env "YUIO_THEME_PATH" "docs/source/_tapes/theme_custom.json"
    Type "python examples/docs/themes_accent_colors.py"
    Enter
    Wait
    Sleep 1s


Add new color tags
~~~~~~~~~~~~~~~~~~

Any item added to :class:`Theme.colors <yuio.theme.Theme.colors>` will be available
for use as color tag:

.. literalinclude:: /../../examples/docs/themes_tags.py
    :language: python
    :lines: 5-12
    :emphasize-lines: 3,8

.. vhs-inline::
    :width: 480
    :height: 240

    Set FontSize 35
    Source "docs/source/_tapes/_config.tape"
    Env "YUIO_THEME_PATH" "docs/source/_tapes/theme_custom.json"
    Type "python examples/docs/themes_tags.py"
    Enter
    Sleep 6s


Restyle one place
~~~~~~~~~~~~~~~~~

Everything Yuio draws opens *scopes*, such as ``msg[tag=warning]`` around
a warning or ``heading[level=1]`` around a first-level heading.
:attr:`Theme.rules <yuio.theme.Theme.rules>` match them with selectors
and give them colors:

.. code-block:: python

    class Theme(yuio.theme.DefaultTheme):
        rules = {
            "msg[tag=warning]": "magenta",
            "heading[level=1]": "underline",
            "admonition[kind=note] > title": "magenta",
        }

A selector lists scopes from the outermost to the one it styles: a space
means "anywhere inside", ``>`` means "directly inside", and ``[name=value]``
tests an attribute. When several rules match a scope, the one with more names
and tests ranks higher; between rules with as many, the later one does,
and a class's rules come after its bases'. The colors of all matching rules
stack, the higher over the lower, on top of the color of the enclosing scope.

The first two rules use selectors of :class:`~yuio.theme.DefaultTheme`'s own
rules, and come later, so they rank higher: warnings turn from yellow
to magenta, and a first-level heading keeps its bold accent color and gains
an underline. The third rule has more conditions than the default
``admonition title``, so it recolors the titles of notes only.

See every scope Yuio opens, and its attributes, in
:ref:`built-in scopes reference <builtin-scopes>`.

.. invisible-code-block: python

    import yuio.color
    import yuio.string

    ctx = yuio.string.ReprContext.make_dummy(theme=Theme())
    with ctx.scope("msg", tag="warning"):
        assert ctx.get(yuio.theme.COLOR) == yuio.color.Color.FORE_MAGENTA
    with ctx.scope("heading", level=1):
        assert ctx.get(yuio.theme.COLOR) == (
            yuio.color.Color.STYLE_BOLD
            | yuio.color.Color.FORE_MAGENTA
            | yuio.color.Color.STYLE_UNDERLINE
        )


Set colors dynamically
~~~~~~~~~~~~~~~~~~~~~~

Override :meth:`Theme.for_term <yuio.theme.Theme.for_term>` to set colors for one
destination. It receives the :class:`~yuio.term.Term` that messages will go to.
It also receives a :class:`~yuio.term.TerminalPalette` with the colors that
terminal reports, or :data:`None` if it reported none. Return the copy that
``super().for_term(...)`` gives you:

.. literalinclude:: /../../examples/docs/themes_dynamic_colors.py
    :language: python

.. vhs-inline::
    :width: 480
    :height: 240

    Set FontSize 35
    Source "docs/source/_tapes/_config.tape"
    Env "YUIO_THEME_PATH" "docs/source/_tapes/theme_custom.json"
    Type "python examples/docs/themes_dynamic_colors.py"
    Enter
    Sleep 6s


Configure decorations
---------------------

Decorations, such as the marker before a message or the frames of a spinner,
are values of *slots*. A rule sets a slot to a value made by calling the slot,
alone or in a list with a color; ``ascii=`` gives the form a terminal without
Unicode shows. See every slot Yuio reads, and the scope it is read in,
in :ref:`built-in slots reference <builtin-slots>`.

Message markers
~~~~~~~~~~~~~~~

.. literalinclude:: /../../examples/docs/themes_message_decorations.py
    :language: python
    :lines: 5-9

.. vhs-inline::
    :width: 480
    :height: 240

    Set FontSize 35
    Source "docs/source/_tapes/_config.tape"
    Type "python examples/docs/themes_message_decorations.py"
    Enter
    Sleep 6s


Progress bars and spinners
~~~~~~~~~~~~~~~~~~~~~~~~~~

.. literalinclude:: /../../examples/docs/themes_progress_bars.py
    :language: python
    :lines: 6-19

.. vhs-inline::
    :width: 480
    :height: 240

    Set FontSize 35
    Source "docs/source/_tapes/_config.tape"
    Type "python examples/docs/themes_progress_bars.py"
    Enter
    Wait
    Sleep 1s
