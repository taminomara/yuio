.. _cookbook-log-tasks:

Log-tail tasks
==============

    Showing a rolling pane of recent log lines while a task runs.

For tasks that produce ongoing output -- a long deploy, a subprocess
tail, a batch loop -- use :class:`~yuio.io.LogTask`. It exposes a
:attr:`~yuio.io.LogTask.channel` property, a
:class:`~yuio.io.MessageChannelBase` whose message methods (``info``,
``warning``, ...) route messages into a fixed-size pane below the task
heading instead of scrolling past:

.. skip: next

.. code-block:: python

    with yuio.io.LogTask("Deploying", max_lines=5) as t:
        for host in hosts:
            t.channel.info("connecting to %s", host)
            try:
                deploy(host)
                t.channel.success("%s done", host)
            except Exception as e:
                t.channel.error("failed: %s", e)

The pane keeps the last ``max_lines`` entries; older lines roll off
as new ones arrive.


Non-interactive fall-back
-------------------------

The channel writes to the same place as :func:`~yuio.io.info` /
:func:`~yuio.io.warning` / ...; the widget only decides where on that
destination a message lands. When widgets aren't displayed (redirected
output, CI logs, ``--quiet`` modes), the lines scroll past as ordinary
messages instead of collecting in a pane. Nothing is silently dropped.


Streaming subprocess output into the pane
-----------------------------------------

:func:`yuio.exec.exec` accepts a per-line handler for each of its
streams. Because the channel's methods (``info``, ``warning``, ...) are
themselves per-line callables, you can wire a subprocess straight into
the pane without an intermediate buffer:

.. skip: next

.. code-block:: python

    with yuio.io.LogTask("Building", max_lines=10) as t:
        yuio.exec.exec(
            "make", "build",
            stdout=t.channel.info,
            stderr=t.channel.warning,
        )

Each line the subprocess writes appears in the pane as it arrives,
and the captured streams are still returned in the
:class:`~yuio.exec.ExecResult`. Pass a list of handlers to fan out --
for example, ``stdout=[t.channel.info, logging.getLogger("build").debug]``
streams to both the pane and a logger.

When the subprocess produces noisy output you want to hide from the
pane but keep in the captured result, pass ``stdout=None`` (or
``stderr=None``) to suppress forwarding without disabling capture.


Customizing the pane decoration
-------------------------------

Messages in the pane render inside the scope ``task pane``: its color lies
under each line, below the message's own color, and its
:data:`~yuio.theme.MARKER` starts each line of a message's text (``" │  "``,
and ``" |  "`` without Unicode). Customize both with rules in your theme;
the marker draws in the color of the ``marker`` scope inside the pane,
so it takes a rule of its own:

.. code-block:: python

    import yuio.theme

    class MyTheme(yuio.theme.DefaultTheme):
        rules = {
            "task > pane": [yuio.theme.MARKER("▎ ", ascii="| "), "blue dim"],
            "task > pane > marker": "blue dim",
        }

.. invisible-code-block: python

    import yuio.color
    import yuio.string

    for is_unicode, marker in [(True, "▎ "), (False, "| ")]:
        ctx = yuio.string.ReprContext.make_dummy(theme=MyTheme(), is_unicode=is_unicode)
        with ctx.scope("task", "pane"):
            assert ctx.get(yuio.theme.MARKER) == marker
            for color in (ctx.get(yuio.theme.COLOR), ctx.get_color("marker")):
                assert (color.fore, color.dim) == (yuio.color.Color.FORE_BLUE.fore, True)
