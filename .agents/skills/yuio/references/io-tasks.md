# Tasks & Progress

Module anchor: `yuio.io` — `Task`, `LogTask`, `TaskBase`, `SuspendOutput`,
`wait`/`async_wait`, `current_task`, `copy_current_context` are all defined
here (none are re-exports). The widget layer they draw through lives in
`yuio.widget` — `Task`, `LogTask`, `Widget`, `RenderContext`.

## Task basics

```python
Task(msg, /, *args, comment=None, persistent=False,
     initial_status=Task.Status.RUNNING, parent=yuio.MISSING)
```

- `msg` is positional-only; `*args` `%`-format it. Two `@overload` signatures
  gate this at type-check time only: `msg: LiteralString` allows `*args` (an
  anti-injection guard against building the format string from untrusted
  data), `msg: str` takes none. The concrete runtime `__init__` accepts
  `*args` unconditionally regardless of whether `msg` is a literal —
  `Task(dynamic_msg, arg)` runs fine; only a type checker flags it.
- `comment`, `persistent`, `initial_status`, `parent` are keyword-only.
- `persistent=False` (default): the task auto-detaches from the tree on
  `DONE`/`ERROR`; pass `persistent=True` to keep it visible after it finishes
  (call `TaskBase.detach()` yourself to hide it later).
- `parent`: if omitted (`yuio.MISSING`), the task attaches to whatever
  `current_task()` returns at construction time. Pass `parent=None` explicitly
  to force a root task regardless of what's currently active, or pass another
  `Task` to attach under it directly.
- `Task.Status` is `yuio.widget.Task.Status` (`DONE`/`ERROR`/`RUNNING`/
  `PENDING`) — there is no `yuio.io.Status`.
- Use as a context manager: `__enter__` calls `running()`; `__exit__` calls
  `done()` on clean exit or `error()` if an exception propagated.

```python
with yuio.io.Task("Processing input") as t:
    t.progress(0.3)
```

Status/progress API: `set_status(Task.Status.X)` plus convenience
`running()`/`pending()`/`done()`/`error()`; `comment(comment, /, *args)`
(`%`-formats `*args`, shown after the progress readout).

## Progress reporting

```python
task.progress(progress, /, *, ndigits=2)               # 0..1 fraction, or None to clear
task.progress(done, total, /, *, unit="", ndigits=0)   # e.g. task.progress(110, 150, unit="Kg")
task.progress_size(done, total, /, *, ndigits=2)       # 1024-based units: B/K/M/G/T/P
task.progress_scale(done, total, /, *, unit="", ndigits=2)  # SI-scaled units
```

`task.progress(None)` clears the progress bar but leaves any comment set via
`task.comment(...)` untouched.

## Iterating with progress

```python
task.iter(collection, /, *, total=None, unit="", ndigits=0) -> Iterable[T]
```

`total` is keyword-only. It's required for a non-`Sized` iterable (e.g. an
iterator, or `as_completed(...)`) — omitting it raises `TypeError`
immediately when `task.iter(...)` is called (before any iteration starts),
not on the first `next()`:

```python
with yuio.io.Task("Pinging hosts") as task:
    with ThreadPoolExecutor() as pool:
        futures = [pool.submit(ping, host) for host in hosts]
        for fut in task.iter(as_completed(futures), total=len(futures), unit=" hosts"):
            fut.result()
```

## Nested tasks (subtasks)

Any `Task(...)` constructed while another task's `with` block is on the
stack auto-attaches under it — no manual parent-wiring needed, because
`current_task()` (a `contextvars.ContextVar`) is read at construction time.

```python
subtask(msg, /, *args, comment=None, persistent=False,
        initial_status=Task.Status.RUNNING) -> Task
```

`subtask()` is sugar for `Task(msg, ..., parent=self)` — it hard-wires
`parent=self` and has **no `parent` kwarg of its own**. Subtasks default to
`persistent=False` like any other task, so they vanish from the tree on
`DONE`/`ERROR` unless you pass `persistent=True`.

The parent-attachment kwarg on `Task.__init__` is **`parent=`**, not
`parent_task=`.

## Threads and asyncio

`concurrent.futures` doesn't propagate `contextvars` to worker threads, so a
plain `with yuio.io.Task(...)` inside a submitted callable would attach to
root instead of nesting. Wrap the callable with `copy_current_context` **at
the submit call site** (it captures the context when called, not when the
wrapped function runs):

```python
with yuio.io.Task("Outer") as outer, ThreadPoolExecutor() as pool:
    def worker():
        assert yuio.io.current_task() is outer  # would be None without the wrapper
    pool.submit(yuio.io.copy_current_context(worker))
```

`asyncio.create_task`/`asyncio.gather` copy contextvars to spawned coroutines
automatically — no helper needed there. Drive completion with `task.iter(...)`
either way, but what you get back from each iteration differs:
`as_completed(futures)` (thread pools) yields resolved `Future`s, so
`fut.result()` as shown above; `asyncio.as_completed(futures)` yields
awaitables — `await` each one inside the loop:

```python
for coro in task.iter(asyncio.as_completed(futures), total=len(futures)):
    result = await coro
```

Protected primitives available to any `TaskBase` (call them under
`self._lock`, itself the process-wide IO lock): `_request_update(*,
immediate_render=False)` and `_widgets_are_displayed() -> bool` (check before
choosing between updating the widget vs. printing a plain message).

## SuspendOutput

```python
class SuspendOutput(MessageChannelBase):
    def __init__(self): ...
    def resume(self): ...
```

`SuspendOutput()` pauses everything that goes through the output layer:
`yuio.io.stderr`/`yuio.io.stdout` when they write to the terminal that tasks
are drawn on, anything written to `sys.stdout`/`sys.stderr` while those streams
are wrapped (a `print()`, or a `MessageChannel` built over a wrapped stream),
and records printed by a `yuio.io.Handler`. Everything else keeps flowing; a
`MessageChannel` over a log file writes straight through the pause. The pause
lasts until `resume()` runs (called automatically on `__exit__`, or earlier if
you call it yourself, e.g. before handing off to an interactive subprocess). To
write through the suspension, use the module-level `yuio.io.orig_stdout()` /
`yuio.io.orig_stderr()` functions (not methods on the class). The instance is
itself a channel that prints through the default channel with
`ignore_suspended=True`, so calls on it bypass the suspension:

```python
with yuio.io.SuspendOutput() as out:
    print("queued until output resumes, if sys.stdout is wrapped")
    out.info("printed immediately, bypassing suspension")
```

## Custom task widgets

Subclass `TaskBase` and implement its two abstract methods; `attach()`/
`detach()` are concrete and inherited — call them yourself (typically from
`__enter__`/`__exit__`, but attaching can happen anywhere):

```python
class CustomTask(yuio.io.TaskBase):
    def __init__(self, envs=None):
        super().__init__()
        self._widget = CustomTaskWidget(envs or [])

    def _get_widget(self):
        return self._widget

    def _get_priority(self):
        return 1  # 1 while active is the convention; finished tasks use 0

    def __enter__(self):
        self.attach(None)  # attach to the root of the task tree
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.detach()

    def update_envs(self, envs):
        with self._lock:  # mutate state under the lock
            self._widget.envs = envs
            # call _request_update() before any yuio.io.* print so the
            # task redraw and the message print collapse into one refresh
            self._request_update()
            yuio.io.info("now running: %s", envs)
```

`_get_priority()` decides which tasks get hidden first when there isn't
enough vertical space for the whole tree (a parent is never hidden ahead of
its highest-priority child).

The widget itself subclasses `yuio.widget.Widget[Never]` (`Never` because
task widgets never stop and return a value). `layout()` runs before every
`draw()` and returns `(min_height, max_height)` — call it fresh each frame
since the range can change (e.g. `LogTask`'s `layout()` grows/shrinks with
how many log lines are currently buffered, up to `max_lines`); `draw()`
renders using `RenderContext`:

```python
class CustomTaskWidget(yuio.widget.Widget[Never]):
    def __init__(self, envs: list[str]):
        self.envs = envs

    def layout(self, rc: yuio.widget.RenderContext) -> tuple[int, int]:
        return 1, 1

    def draw(self, rc: yuio.widget.RenderContext):
        if pattern := rc.get_msg_decoration("spinner/pattern"):
            rc.set_color_path("task/decoration:running")
            rc.write(pattern[rc.spinner_state % len(pattern)])
            rc.move_pos(1, 0)
        rc.set_color_path("task/heading:running")
        rc.write(" | ".join(self.envs))
```

Relevant `RenderContext` members: `spinner_state` (`int` property, ticks once
per `theme.spinner_update_rate_ms`), `get_msg_decoration(name, /) -> str`,
`set_color_path(path, /)` (looks a color up in the theme and sets the cursor
color), `write(text, /, *, max_width=None)`, `move_pos(dx, dy, /)`.

Task color paths live under the `task/...` namespace (e.g.
`task/decoration:running`, `task/heading:running`), not
`msg/decoration:task` — that's a dead key: nothing reads it, so setting it
silently has no effect (see `theming.md`).

To reuse `Task`'s own machinery but swap its widget class, override the
`_widget_class` `ClassVar` and/or the `_make_widget(msg, /, *args, comment)`
hook (it forwards extra constructor args to the widget — this is how
`LogTask` threads `max_lines` through to `yuio.widget.LogTask`).

## LogTask (rolling log pane)

```python
LogTask(msg, /, *args, comment=None, max_lines=5, persistent=False,
        initial_status=Task.Status.RUNNING, parent=yuio.MISSING)
```

A `Task` subclass with a fixed-size rolling pane of recent log lines below
the header. Feed it via the `channel` property, a `MessageChannel`:

```python
with yuio.io.LogTask("Deploying", max_lines=5) as t:
    for host in hosts:
        t.channel.info("connecting to %s", host)
        try:
            deploy(host)
            t.channel.success("%s done", host)
        except Exception as e:
            t.channel.error("failed: %s", e)
```

`max_lines` defaults to `5`, consistent across `LogTask.__init__`, its
docstring, and the underlying `yuio.widget.LogTask` widget.

When the widget isn't drawn (non-interactive output, CI, redirected streams),
`channel` falls back to the regular message pipeline: `_LogTaskChannel._print`
delegates to `MessageChannel._print`, so `t.channel.info(...)` stays visible in
CI instead of vanishing.

Stream a subprocess into the pane by passing `t.channel.info`/`t.channel.warning`
as `exec`'s `stdout=`/`stderr=` handlers — see `exec.md` for the `LogTask`
example and the `Handler` contract they satisfy. This also overrides `exec`'s
default `stderr` → `logging.getLogger("yuio.exec")` forwarding; when the pane
isn't drawn (CI), both handlers fall back to the regular message pipeline, so the
streams stay visible. New theme entries
`task/log` (decoration + color, default color
`"dim"`) control the pane's line prefix; override via `msg_decorations_unicode`/
`msg_decorations_ascii` and `colors` in a `Theme` subclass.

## Waiting and polling

```python
yuio.io.wait(duration, /, msg="Waiting", *args, interval=0.1, unit="s",
             ndigits=0, comment=None, persistent=False,
             initial_status=Task.Status.RUNNING, parent=yuio.MISSING) -> None
yuio.io.async_wait(...)  # same signature, coroutine
```

Shows a `Task` and blocks for `duration`, driving the bar every `interval`
seconds; equivalent to opening `Task(msg, ...)` and consuming
`task.iter_time(duration, interval=interval, unit=unit)`.

```python
yuio.io.wait(5)                  # heading defaults to "Waiting"
yuio.io.wait(5, "Cooling down")  # custom heading
```

Underneath, `Task.iter_time(duration, /, *, interval=0.1, unit="s",
ndigits=0)` / `Task.async_iter_time(...)` yield elapsed `timedelta`s on a
wall-clock-aligned cadence (a slow loop body skips intermediate ticks rather
than bursting catch-up yields on the next one) and clamp the final tick to
`duration`. That clamp is what makes the polling-until-ready idiom work: a
`for/else` (or `async for/else`) runs its `else` branch only when the timeout
truly elapsed, not on the last on-time tick:

```python
with yuio.io.Task("Waiting for service") as task:
    for _ in task.iter_time(timeout, interval=0.5):
        if is_service_ready():
            break
    else:
        raise TimeoutError(f"service did not start in {timeout}s")
```

The async form uses the same `async for`/`else` over `task.async_iter_time(...)`.
`interval` must be `> 0` in both — a non-positive value raises `ValueError`.

`Task` is a **synchronous** context manager even inside `async def` — use
plain `with yuio.io.Task(...)`, never `async with`; only the `async_*`
iteration/wait calls themselves need `await`/`async for`.

## See also

- `Handler` contract (printf-style `handler("%s", line)`), `as_line_handler`,
  default `stderr` routing to `logging.getLogger("yuio.exec")` at DEBUG —
  `exec.md`.
- `MessageChannel` override hooks (`_print`/`_make_ctx`/`_get_indent`) for
  building a custom channel like `LogTask.channel` (`_LogTaskChannel`) —
  `io-output.md`. `SuspendOutput` overrides `_print` to print through the
  default channel, and defaults `ignore_suspended` to `True`.
- `task/...`/`task/log` color paths and `msg_decorations_unicode`/
  `msg_decorations_ascii` decoration syntax — `theming.md`.
- Full `Widget[T]` contract beyond `layout()`/`draw()` — `event(KeyboardEvent)
  -> Result[T] | None`, `@bind`, `WidgetHelp` — needed once a custom task
  widget grows past a fixed one-line spinner — `widgets.md`.
