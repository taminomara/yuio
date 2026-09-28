Interacting with user
=====================

    Everything about :mod:`yuio.io` and Yuio's interactive capabilities.


Printing messages
-----------------

Yuio offers a :mod:`logging`-like functions to print messages:

.. tab-set::
    :sync-group: formatting-method

    .. tab-item:: Printf-style formatting
        :sync: printf

        .. literalinclude:: /../../examples/docs/io_printing.py
            :language: python

    .. tab-item:: Template strings
        :sync: template

        .. literalinclude:: /../../examples/docs/io_printing_t.py
            :language: python

.. vhs-inline::
    :width: 480
    :height: 240

    Set FontSize 35
    Source "docs/source/_tapes/_config.tape"
    Type "python examples/docs/io_printing.py"
    Enter
    Sleep 6s

These functions accept format strings that can have :ref:`color tags <color-tags>`
and backticks:

.. tab-set::
    :sync-group: formatting-method

    .. tab-item:: Printf-style formatting
        :sync: printf

        .. literalinclude:: /../../examples/docs/io_colors.py
            :language: python
            :lines: 4-
            :dedent:

        .. code-annotations::

            1.  See full list of tags in :ref:`yuio.theme <common-tags>`.

    .. tab-item:: Template strings
        :sync: template

        .. literalinclude:: /../../examples/docs/io_colors_t.py
            :language: python
            :lines: 4-
            :dedent:

        .. code-annotations::

            1.  See full list of tags in :ref:`yuio.theme <common-tags>`.


Pretty-printing Python objects
------------------------------

Yuio supports `rich repr protocol`__, which enables you to pretty-print
Python objects. Pretty-printing is controlled through format flags for ``%r``
and ``%s``, as well as through formatting flags for template strings:

__ https://rich.readthedocs.io/en/stable/pretty.html#rich-repr-protocol

.. tab-set::
    :sync-group: formatting-method

    .. tab-item:: Printf-style formatting
        :sync: printf

        -   ``#`` enables colors in repr (i.e. ``%#r``);
        -   ``+`` splits repr into multiple lines (i.e. ``%+r``, ``%#+r``).

        .. literalinclude:: /../../examples/docs/io_repr.py
            :language: python
            :emphasize-lines: 13

    .. tab-item:: Template strings
        :sync: template

        -   ``#`` enables colors in repr (i.e. ``{var:#}``);
        -   ``+`` splits repr into multiple lines (i.e. ``{var:+}``, ``{var:#+}``);
        -   these flags work when you format strings or :ref:`colorable objects <pretty-protocol>`:
            you'll have to explicitly convert objects of other types to strings
            by specifying conversion operator, i.e. ``{var!r:#}``.

        .. literalinclude:: /../../examples/docs/io_repr_t.py
            :language: python
            :emphasize-lines: 13

.. vhs-inline::
    :width: 480
    :height: 240

    Set FontSize 35
    Source "docs/source/_tapes/_config.tape"
    Type "python examples/docs/io_repr.py"
    Enter
    Sleep 6s


``", ".join(map(repr, values))``
--------------------------------

You often need to print lists joined by some separator. Yuio provides
:class:`~yuio.string.JoinStr`, :class:`~yuio.string.JoinRepr`,
:class:`~yuio.string.And`, and :class:`~yuio.string.Or` to help with this task:

.. tab-set::
    :sync-group: formatting-method

    .. tab-item:: Printf-style formatting
        :sync: printf

        .. literalinclude:: /../../examples/docs/io_join.py
            :language: python
            :lines: 6-11
            :dedent:

        .. code-annotations::

            1.  You can pass multiple color tags in the same string, just separate
                them with spaces.

    .. tab-item:: Template strings
        :sync: template

        .. literalinclude:: /../../examples/docs/io_join_t.py
            :language: python
            :lines: 6-10
            :dedent:

        .. code-annotations::

            1.  You can pass multiple color tags in the same string, just separate
                them with spaces.

.. vhs-inline::
    :width: 480
    :height: 240

    Set FontSize 35
    Source "docs/source/_tapes/_config.tape"
    Type "python examples/docs/io_join.py"
    Enter
    Sleep 6s


RST and Markdown
----------------

Yuio also supports basic RST and Markdown formatting. It's mostly used for generating
CLI help, but you can print messages with it as well:

.. tab-set::
    :sync-group: docs-lang

    .. tab-item:: RST
        :sync: rst

        .. literalinclude:: /../../examples/docs/io_rst.py
            :language: python
            :lines: 6-26
            :dedent:

        .. vhs-inline::
            :width: 480
            :height: 240

            Source "docs/source/_tapes/_config.tape"
            Type "python examples/docs/io_rst.py 2>&1 | less -R"
            Enter
            Sleep 1s
            Down@1s 6
            Sleep 4s

    .. tab-item:: Markdown
        :sync: markdown

        .. literalinclude:: /../../examples/docs/io_markdown.py
            :language: python
            :lines: 6-24
            :dedent:

        .. vhs-inline::
            :width: 480
            :height: 240

            Source "docs/source/_tapes/_config.tape"
            Type "python examples/docs/io_markdown.py 2>&1 | less -R"
            Enter
            Sleep 1s
            Down@1s 6
            Sleep 4s


Highlighting code
-----------------

Yuio supports simple :doc:`code highlighting <../../internals/hl>`:

.. literalinclude:: /../../examples/docs/io_hl.py
    :language: python
    :lines: 6-15
    :dedent:

.. code-annotations::

    1.  See full list of supported languages in :mod:`yuio.hl`.

.. vhs-inline::
    :width: 480
    :height: 240

    Set FontSize 35
    Source "docs/source/_tapes/_config.tape"
    Type "python examples/docs/io_hl.py"
    Enter
    Sleep 6s


Querying user input
-------------------

You can use :func:`yuio.io.ask` to get data from the user. It's like :func:`input`,
but automatically parses the user input, and can use different widgets based
on the expected value's type:

.. literalinclude:: /../../examples/docs/io_querying.py
    :language: python
    :lines: 1-16

.. code-annotations::

    1.  We use :class:`~enum.Enum` so that Yuio knows which values to expect.
        It will change input widget accordingly.
    2.  :func:`~yuio.io.ask` accepts type parameter which determines its result.
        Default is :class:`str`.

The prompt you get depends on where the question goes. A widget needs a terminal
on both the input and the output side, and it needs color support (widgets draw
with the same control sequences). Otherwise you get a plain line prompt. When
a parser accepts a fixed set of values, the plain prompt lists all of them, so
:flag:`--no-color` or ``NO_COLOR`` in the environment turns off the widget but
keeps the choices visible.

.. vhs-inline::
    :width: 480
    :height: 240

    Set FontSize 35
    Source "docs/source/_tapes/_config.tape"
    Type "python examples/docs/io_querying.py"
    Enter
    Sleep 1s
    Type "Miku"
    Sleep 500ms
    Enter
    Sleep 500ms
    Down
    Sleep 500ms
    Enter
    Sleep 6s

.. _is-anyone-there:

Is anyone there?
----------------

:func:`yuio.io.ask` is for talking to users, not for reading data, so it only
asks when the run is interactive. Yuio decides this once per process, and
:func:`yuio.io.interactive` returns the result. A run is interactive when all
of these hold:

-   no continuous integration environment was detected,
-   a console is attached (only Windows can run without one),
-   :data:`sys.stdin` is a terminal,
-   :data:`sys.stderr` is a terminal,
-   and both are the same device.

:data:`sys.stdout` is not checked. Data goes to stdout and messages go to
stderr, so ``prog > config.yaml`` keeps prompting.

``prog 2>log`` is not interactive: questions are not asked,
:func:`yuio.io.wait_for_user` doesn't wait, and :func:`yuio.io.edit` and
:func:`yuio.io.shell` raise. This mirrors :flag:`--color`: colors are off under
``prog 2>log``, and :flag:`--color` turns them back on. :flag:`--interactive`
does the same for questions.

In an interactive run, the prompt goes to stderr and the answer is read from
the same terminal. You can't send a question anywhere else.

In a non-interactive run, the question is not asked and stdin is not read.
:func:`yuio.io.ask` returns its ``default``, or raises
:class:`~yuio.io.UserIoError` if there is none. :func:`yuio.io.wait_for_user`
returns at once. ``default_interactive`` is not used here: it is the value the
prompt offers and :kbd:`enter` accepts. A question with only
``default_interactive`` is still asked in an interactive run, and still raises
in a non-interactive one.


Saying why a question wasn't asked
----------------------------------

When :func:`yuio.io.ask` skips a question, it prints one line with the
question, the value it used, and the reason. This is an ordinary message, not
a log record, so you don't need :flag:`-v` to see it. The reason is the first
of these that applies:

``interactive mode is turned off``
    :flag:`--no-interactive` was given.

``no console is attached``
    Windows only.

``a continuous integration environment was detected``
    See :func:`yuio.term.detect_ci`.

``the input stream is not a terminal``
    ``prog < answers.txt``, or a wrapper that redirects :data:`sys.stdin`.

``the output stream is not a terminal``
    ``prog 2>log``, or anything else that captures the program's messages.

``the input and the output streams are different devices``
    :data:`sys.stdin` and :data:`sys.stderr` are terminals, but not the same one.

A question that was asked but got no input reports ``the input stream ran out``
and uses the same ``default``. This is what :kbd:`Ctrl+D` at a plain line prompt
does. A widget binds :kbd:`Ctrl+D` to accepting the answer instead.

If the answer is secret, the line says a default was used but doesn't show it,
since the default may itself be a credential. If there is no ``default``, nothing
is printed and :class:`~yuio.io.UserIoError` is raised with the same reason.


Overriding the detection
------------------------

:flag:`--interactive` and :flag:`--no-interactive` override the detection, the
way :flag:`--color` overrides color detection. Yuio finds them by scanning the
command line before argument parsing, so they also apply to output printed
before a parser exists. The scan stops at ``--`` and never consumes the token
after a flag. :flag:`--interactive` accepts a joined value: ``true``, ``false``,
``1``, ``0``, ``y``, ``n``, ``yes``, or ``no``. :flag:`--no-interactive` takes
no value.

:flag:`--no-interactive` asks nothing, whatever the streams are: every question
returns its ``default`` or raises.

:flag:`--interactive` asks even when the run was detected as non-interactive.
It moves the question, and only the question (the prompt, the record of the
answer, and any parse errors), to the terminal from :func:`yuio.term.get_tty`,
so the prompt doesn't end up in the file :data:`sys.stderr` was redirected to.
Ordinary messages stay where they were.

.. warning::

    :func:`yuio.term.get_tty` returns :data:`None` if there is no controlling
    terminal, or if its input and output sides are different devices. Then a
    forced question stays on stderr, redirect included: the prompt is written
    to stderr and the answer is read from stdin. Run
    ``prog 2>log --interactive`` in a container with no controlling terminal,
    and the prompt goes into ``log`` while the answer is read from a stream
    nobody is typing at.
    For a secret question, the account or host named in the prompt goes into
    ``log`` too, and if echo can't be turned off on that stream, so does the
    warning about it. Passing :flag:`--interactive` means you take
    responsibility for this.

:func:`yuio.io.edit` and :func:`yuio.io.shell` decide this the same way and
use the same streams. The child process needs real file descriptors to
inherit, so if the streams have none, they raise :class:`~yuio.io.UserIoError`
even where a question would have gone ahead.

.. note::

    Whether or not the run is interactive, give users other ways to provide
    values: configs, CLI arguments, passwords via environment variables, etc.


Asking from the background
--------------------------

When a backgrounded program needs an answer, it prints a line naming the ``fg``
command that resumes it, then stops itself. The line goes to the same terminal
as the question, and :class:`yuio.io.SuspendOutput` doesn't hold it back.
:func:`yuio.io.edit` prints the same line before handing the terminal to an
editor.

The program only stops if the question goes to its controlling terminal, held
by a shell in this session, since that is the terminal ``fg`` resumes it on. A
question going to a log file or to a second terminal doesn't stop the program,
and neither does a terminal that no shell holds. The stream the answer is read
from has to be a terminal too. The rule above guarantees that, except under
:flag:`--interactive`: a run that reads its answer from a file doesn't stop.

.. warning::

    Under :flag:`--interactive` in a detected continuous integration
    environment, a backgrounded question neither prints the line nor stops.
    CI detection clears the terminal flags on every terminal Yuio resolves
    from a stream, and both the line and the stop depend on those flags. The
    read still reaches the terminal, so the program gets a ``SIGTTIN`` and
    stops with nothing on screen saying how to resume it.

    :func:`yuio.io.edit` and :func:`yuio.io.shell` behave the same way.

Being in the background doesn't skip the question. A backgrounded run with both
streams on the terminal is interactive: it stops, prints the ``fg`` command,
and asks once you bring it forward.


Indicating progress
-------------------

Suppose you have some long-running job, and you want to indicate that it is running.
:class:`yuio.io.Task` to the rescue:

.. literalinclude:: /../../examples/docs/io_task.py
    :language: python
    :lines: 7-8
    :dedent:

And if the job can report its progress, we can even show a progressbar:

.. literalinclude:: /../../examples/docs/io_progress.py
    :language: python
    :lines: 9-14
    :dedent:

.. code-annotations::

    1.  :class:`~yuio.io.Task` has lots of helper methods on it.

        For example, this code can be simplified using
        :meth:`Task.iter() <yuio.io.Task.iter>` instead of :func:`enumerate`.

.. vhs-inline::
    :width: 480
    :height: 240

    Set FontSize 35
    Source "docs/source/_tapes/_config.tape"
    Type "python examples/docs/io_progress.py"
    Enter
    Sleep 12s


Opening an external editor
--------------------------

You know how when you run :flag:`git commit`, it opens an editor and asks you to edit
a commit message? Yuio can do the same:

.. literalinclude:: /../../examples/docs/io_edit.py
    :language: python
    :lines: 6-12
    :dedent:

.. code-annotations::

    1.  All lines that start with this marker will be removed after editing.

:func:`yuio.io.shell` does the same for a sub-shell. Both launch a child only
when the run is interactive, by the rule :ref:`above <is-anyone-there>`, and
raise :class:`~yuio.io.UserIoError` otherwise, ``prog 2>log`` included. Both
give the child the terminal on all three of its streams, so a full-screen
editor works and reports its own errors on screen, even when the program
writes its result to a file.


Logging
-------

The app will automatically perform a basic logging configuration on startup.
The logging level will depend on how many :flag:`-v` flags are given,
from ``WARNING`` to ``DEBUG``:

.. literalinclude:: /../../examples/docs/io_logging.py
    :language: python
    :emphasize-lines: 4,8-9

This is how verbose output will look like:

.. vhs-inline::
    :width: 480
    :height: 240

    Source "docs/source/_tapes/_config.tape"
    Type "python examples/docs/io_logging.py -vv"
    Enter
    Sleep 6s

If you want to configure logging yourself, set :attr:`yuio.app.App.setup_logging`
to :data:`False`, and use :class:`yuio.io.Handler` to send logs to :data:`~sys.stderr`:

.. literalinclude:: /../../examples/docs/io_logging_manual.py
    :language: python
    :emphasize-lines: 9,10,11,12,17


Suspending output
-----------------

Sometimes you need to pause your program's output. Most often this happens
when you want to hand IO control to a subprocess. :class:`yuio.io.SuspendOutput`
does just that:

.. literalinclude:: /../../examples/docs/io_suspend.py
    :language: python
    :lines: 7-8
    :emphasize-lines: 2
    :dedent:


.. tip::

    :mod:`yuio.exec` provides a simple wrapper around :mod:`subprocess` that captures
    both ``stdout`` and ``stderr`` and can forward them, line by line, to a logger or
    any :class:`message channel <yuio.io.MessageChannelBase>`. By default, ``stderr``
    is mirrored to the ``yuio.exec`` logger; redirect either stream by passing
    ``stdout=``/``stderr=`` with a handler, a list of handlers, or
    a :func:`yuio.exec.with_prefix` wrapper.


:class:`yuio.io.SuspendOutput` pauses output that goes through Yuio's task
display: messages sent through :data:`yuio.io.stderr` or :data:`yuio.io.stdout`
when they go to the terminal that tasks are drawn on, and anything written to
:data:`sys.stdout` or :data:`sys.stderr` while those streams are wrapped,
whether by :func:`print` or by a :class:`yuio.io.MessageChannel` over a wrapped
stream. Records printed by a :class:`yuio.io.Handler` always go through the
task display, so a pause holds log records even when it doesn't hold
:data:`yuio.io.stderr`. Everything else keeps flowing, such as messages from
a :class:`yuio.io.MessageChannel` over a log file. To print past the pause, use
the :attr:`~yuio.io.SuspendOutput.stderr` and
:attr:`~yuio.io.SuspendOutput.stdout` attributes of
the :class:`yuio.io.SuspendOutput` instance.

Here's a more comprehensive example:

.. literalinclude:: /../../examples/docs/io_suspend_complex.py
    :language: python
    :lines: 1-19
    :emphasize-lines: 13,15

.. vhs-inline::
    :width: 480
    :height: 240

    Source "docs/source/_tapes/_config.tape"
    Type "python examples/docs/io_suspend_complex.py"
    Enter
    Sleep 6s
