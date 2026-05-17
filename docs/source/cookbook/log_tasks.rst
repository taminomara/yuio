.. _cookbook-log-tasks:

Log-tail tasks
==============

    Showing a rolling pane of recent log lines while a task runs.

For tasks that produce ongoing output -- a long deploy, a subprocess
tail, a batch loop -- use :class:`~yuio.io.LogTask`. It exposes a
:attr:`~yuio.io.LogTask.channel` property whose
:class:`~yuio.io.MessageChannel` API (:meth:`~yuio.io.MessageChannel.info`,
:meth:`~yuio.io.MessageChannel.warning`, ...) routes messages into a
fixed-size pane below the task heading instead of scrolling past:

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

When the program is run in a context where widgets aren't displayed
(redirected output, CI logs, ``--quiet`` modes), the channel routes
the same calls through the standard :class:`~yuio.io.MessageChannel`
output (the same pipeline used by :func:`~yuio.io.info` /
:func:`~yuio.io.warning` / ...), so messages still land in the log
stream -- nothing is silently dropped.


Customizing the pane decoration
-------------------------------

Each line is prefixed with the ``task/log`` decoration (``"│ "`` in
unicode themes, ``"| "`` in ascii). Customize via your theme:

.. skip: next

.. code-block:: python

    class MyTheme(yuio.theme.DefaultTheme):
        msg_decorations_unicode = {"task/log": "▎ "}
        colors = {"task/log": "blue dim"}
