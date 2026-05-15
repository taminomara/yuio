.. _cookbook-concurrent-tasks:

Tasks in concurrent and async environments
==========================================

    Driving :class:`~yuio.io.Task` from a thread pool or an :mod:`asyncio`
    event loop.

When work happens in another thread or coroutine, you usually want to keep
showing a single task tree to the user. Yuio gives you two tools for this:

-   :func:`yuio.io.current_task` returns the innermost task active in the
    current execution context (thread or asyncio task);
-   :func:`yuio.io.copy_current_context` captures the current set of
    :mod:`contextvars` (including the active task) and runs a callable
    inside that snapshot. Use it at the *submission* boundary of a thread
    pool.

For asyncio code, you don't need :func:`~yuio.io.copy_current_context` at all:
:func:`asyncio.create_task` and :func:`asyncio.gather` copy the ambient
context to each spawned coroutine for you. Standard threads — including
:class:`concurrent.futures.ThreadPoolExecutor` workers in older Python
versions — do not, which is why the helper exists.

.. invisible-code-block: python

    import asyncio
    import time
    from concurrent.futures import ThreadPoolExecutor, as_completed

    import yuio.io


Sequential recap
----------------

The simplest case: iterate a sized collection with
:meth:`~yuio.io.Task.iter`.

.. skip: next

.. code-block:: python

    with yuio.io.Task("Processing") as task:
        for item in task.iter(items):
            handle(item)


Unsized iterables and ``total=``
--------------------------------

Concurrent code often produces iterators whose length is known up front
but isn't reported by ``len()`` — for example
:func:`concurrent.futures.as_completed`. Pass ``total=`` so the progress
bar can render correctly:

.. skip: next

.. code-block:: python

    with yuio.io.Task("Pinging hosts") as task:
        with ThreadPoolExecutor() as pool:
            futures = [pool.submit(ping, host) for host in hosts]
            for fut in task.iter(
                as_completed(futures), total=len(futures), unit=" hosts"
            ):
                fut.result()


Thread pool with per-worker subtasks
------------------------------------

If each worker should get its own sub-:class:`~yuio.io.Task` attached to
the outer one, wrap your callable with
:func:`~yuio.io.copy_current_context` *at the submitting site*. The
outer task is then current inside the worker, so a plain
``with yuio.io.Task(...)`` there auto-nests under it:

.. literalinclude:: /../../examples/cookbook/concurrent_tasks.py
    :language: python
    :pyobject: install_with_subtasks

.. code-annotations::

    1.  :class:`~yuio.io.Task` automatically picks up its parent.

    2.  We use :func:`~yuio.io.copy_current_context` to propagate current task
        to a pool's thread.

    3.  Arguments for ``install_one``.

    4.  :func:`concurrent.futures.as_completed` returns an iterator
        that yields tasks as soon as they finish.

    5.  Since :func:`concurrent.futures.as_completed` is an iterator,
        it doesn't know its own length, so we have to pass `total`
        explicitly.


The capture happens when :func:`~yuio.io.copy_current_context` is called,
not when the wrapped function runs. Always wrap at the submit boundary,
so the worker inherits the context that was active at submission time.
If you need to refer to the outer task explicitly (e.g. to call
:meth:`~yuio.io.Task.comment` on it), retrieve it inside the worker via
:func:`~yuio.io.current_task`.


Asyncio
-------

:class:`~yuio.io.Task` is a plain (synchronous) context manager — its
entry and exit don't await anything, so use it with a regular ``with``
inside ``async def``. :func:`asyncio.gather` copies contextvars to each
spawned task, so a nested ``with yuio.io.Task(...)`` inside a worker
auto-attaches to whichever task was current at the gather site:

.. literalinclude:: /../../examples/cookbook/concurrent_tasks.py
    :language: python
    :pyobject: install_async

.. code-annotations::

    1.  :class:`~yuio.io.Task` automatically picks up its parent.

    2.  :func:`concurrent.futures.as_completed` returns an iterator
        that yields tasks as soon as they finish.

    3.  Since :func:`asyncio.as_completed` is an iterator,
        it doesn't know its own length, so we have to pass `total`
        explicitly.


Polling and bounded waits
-------------------------

Sometimes you just need to wait — either for a fixed duration, or until
some external condition becomes true (with a timeout). Yuio offers a few
helpers for these patterns.

The simplest case is a fixed-duration wait that shows progress to the
user. :func:`yuio.io.wait` (and its asyncio sibling
:func:`yuio.io.async_wait`) creates a task, drives the progress bar to
the requested duration, then exits:

.. skip: next

.. code-block:: python

    yuio.io.wait(5)                       # default heading: "Waiting"
    yuio.io.wait(5, "Cooling down")       # custom heading

For the polling-until-ready pattern, use
:meth:`Task.iter_time() <yuio.io.Task.iter_time>` (or
:meth:`~yuio.io.Task.async_iter_time`). It yields on a fixed cadence and
clamps the final tick to your requested timeout, so an ``else`` branch
runs only when the timeout actually expires:

.. literalinclude:: /../../examples/cookbook/polling.py
    :language: python
    :pyobject: wait_for_service_sync

.. code-annotations::

    1.  The :class:`~yuio.io.Task` shows polling progress to the user.

    2.  :meth:`~yuio.io.Task.iter_time` updates progress automatically
        and yields ticks aligned to wall-clock time.

    3.  If the loop completes without a ``break``, the timeout has
        elapsed.

The same pattern works in :mod:`asyncio` with
:meth:`~yuio.io.Task.async_iter_time`:

.. literalinclude:: /../../examples/cookbook/polling.py
    :language: python
    :pyobject: wait_for_service_async

.. code-annotations::

    1.  Use ``async for`` with :meth:`~yuio.io.Task.async_iter_time`. It
        uses :func:`asyncio.sleep` between ticks, so the event loop can
        run other tasks while you wait.

.. note::

    Ticks are aligned to wall-clock time relative to the loop's start.
    If the body of one iteration runs longer than the tick interval, the
    next tick fires at the next aligned moment rather than immediately,
    and intermediate ticks are skipped — you won't get a burst of
    rapid catch-up yields after a slow poll. This keeps reported
    progress meaningful even when the body of the loop jitters.


Why threads need the helper but asyncio doesn't
-----------------------------------------------

:mod:`asyncio` integrates with :mod:`contextvars` at the framework level:
every call to :func:`asyncio.create_task` (and therefore
:func:`asyncio.gather`) copies the current context to the spawned task.
The plain threading model has no such hook — a worker thread starts from
the executor's pristine context. :func:`~yuio.io.copy_current_context`
plugs that gap by capturing the submitter's context and using
:meth:`Context.run() <contextvars.Context.run>` inside the worker.


Full example
------------

.. dropdown:: Full example

    .. literalinclude:: /../../examples/cookbook/concurrent_tasks.py
        :language: python
