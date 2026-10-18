.. _cookbook-print-to-file:

Print formatted text to file
============================

    Printing formatted text to file or terminal while respecting terminal width
    or other settings.

While working with CLIs, it is important to separate user-facing messages from
program's output.

For most use cases, this is easy: user-facing messages go to :mod:`yuio.io`, which
sends them to ``stderr``, while program output goes to :func:`print`
or :data:`sys.stdout`.

This way, users can redirect ``stdout`` to a file while still seeing ``stderr``
in their terminal.

Complications arise when we want to print formatted content as program's output:
we have to face several scenarios:

1.  User wants to see program's output in the terminal:

    .. code-block:: console

        $ app

    In this case, we want to format it according to the terminal's capabilities.

2.  User piped program's output to a pager:

    .. code-block:: console

        $ app | less -R

    In this case, we'd also like to format it according to the terminal's capabilities.
    However, we can't know output's destination: will it end up in a terminal,
    some text processing utility, or a file?

3.  User redirected output to a file:

    .. code-block:: console

        $ app > output.txt

    From our app's perspective, this case looks exactly like case #2: all we know is
    that output is redirected, but we don't know where it goes.

4.  Our program has a distinct option for specifying output:

    .. code-block:: console

        $ app -o output.txt

    In this case, we need to format output for a file, choosing reasonable text width
    and other settings.

Here's how Yuio handles these scenarios, and how we can control its default behavior.

.. invisible-code-block: python

    import yuio.io


Case 1: output goes to a terminal
---------------------------------

In this case, we can use :data:`yuio.io.stdout`, the built-in channel over
the program's standard output:

.. code-block:: python

    result = ...
    yuio.io.stdout.info(result)

Here, ``result`` will be automatically formatted according
to terminal's capabilities.


Cases 2 and 3: output is redirected
-----------------------------------

When the user redirects the program's output, Yuio assumes it goes to a file.
Colors are off and messages are not wrapped. Pass ``width=`` to
a :class:`~yuio.io.MessageChannel` to wrap them.

To get colors anyway, the user can set the ``FORCE_COLOR`` environment variable
or pass :flag:`--color`:

.. code-block:: console

    $ app --color | less -R

These apply to the program's own standard streams. A channel you build over
a file stays plain unless you pass ``color_support=``.


Case 4: dedicated option for output file
----------------------------------------

If your program has its own option for the output file, set up
a :class:`~yuio.io.MessageChannel` over that file to format the output.
:meth:`~yuio.io.MessageChannel.from_stream` builds one over any output stream.

Here's how we can do this:

.. literalinclude:: /../../examples/cookbook/print_to_file.py
    :language: python

The file is plain: neither :flag:`--color` nor the color environment variables
affect it. Pass ``color_support=True`` to
:meth:`~yuio.io.MessageChannel.from_stream` to color it anyway.

A channel over a file writes only to that file. :class:`yuio.io.SuspendOutput`
doesn't pause it, so a question on the terminal never stalls the file.

Each channel has its own lock. Use one channel per file if its messages must
not interleave.
