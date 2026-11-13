# Subprocess (`yuio.exec`)

Use this module instead of `subprocess` directly: it reads the child's stdout and
stderr line by line and routes them through `yuio.io`, so subprocess output
doesn't tear through a live `Task` pane or a suspended-output block. Handing the
terminal over to the child (`capture_io=False`) suspends yuio's own rendering for
the duration.

## `yuio.exec.exec` — run a subprocess

```python
def exec(
    *args: str | pathlib.Path,
    cwd: str | pathlib.Path | None = None,
    env: dict[str, str] | None = None,
    input: str | bytes | None = None,
    capture_io: bool = True,
    stdout: Handler | Iterable[Handler] | None = None,
    stderr: Handler | Iterable[Handler] | None | yuio.Missing = yuio.MISSING,
    text: bool = True,
) -> ExecResult[str] | ExecResult[bytes] | None
```

- `input=` must match `text=`: `bytes` when `text=False`, `str` when `text=True`
  (default).
- `env=` is forwarded verbatim to `subprocess.Popen(env=...)`: a non-`None` value
  **replaces** the entire child environment (not merged with the current one), so
  `env={"FOO": "bar"}` drops `PATH` too. Use `env={**os.environ, "FOO": "bar"}` to
  extend instead of replace. Same applies to `yuio.git.Repo(..., env=...)`, which
  forwards its `env` the same way.
- `capture_io=True` (default) → returns `ExecResult[str]` (or `ExecResult[bytes]` if
  `text=False`), carrying **both** `.stdout` and `.stderr`.
- `capture_io=False` → child inherits the controlling terminal (output is suspended
  for the duration via `SuspendOutput`), function returns `None`. Passing `stdout=`/
  `stderr=` together with `capture_io=False` raises `ValueError`.
- Raises `ExecError` (a `subprocess.CalledProcessError` subclass) on non-zero exit,
  `OSError` if the command can't be started.
- `ExecError`'s 3rd positional arg is `output=`, not `stdout` (inherited from
  `CalledProcessError`); it still exposes `.stdout`/`.output` and `.stderr`.

```python
result = yuio.exec.exec("git", "diff", "--stat", cwd=repo_root)
print(result.stdout)  # str, since text=True by default
```

Output routing is per-stream, via `stdout=`/`stderr=` **`Handler`**s:

```python
Handler = (
    Callable[..., None]
    | yuio.io.MessageChannel
    | logging.Logger
    | logging.LoggerAdapter[Any]
    | str  # logger name
)
```

A `Handler` (or a single one, or an iterable of them) is passed a line at a time.
Resolution rules: `str` → `logging.getLogger(name).debug`; `Logger`/`LoggerAdapter`
→ its `.debug`; `MessageChannel` → its `.info`; any other callable is used as-is.

**Handlers are printf-style**: they are invoked as `handler("%s", line)`, exactly
like `logging`/`MessageChannel` calls — the line is passed as a format arg so it's
never misinterpreted as a color tag or `%`-format string. A bare
`Callable[[str], None]` (e.g. `list.append`, `print`) does **not** satisfy this —
wrap it with `yuio.exec.as_line_handler`:

```python
seen: list[str] = []
yuio.exec.exec("make", "build", stdout=yuio.exec.as_line_handler(seen.append))
```

`yuio.exec.with_prefix(handler, prefix="-> ")` returns a handler that prepends
`prefix` to each forwarded line (resolving `handler` through the same rules first).

**Default `stderr`** (left `MISSING`) forwards every line to
`logging.getLogger("yuio.exec")` at `DEBUG`, prefixed with `"-> "` — invisible
unless you both attach a handler to that logger **and** enable `DEBUG` on it
(or an ancestor logger); a handler alone does nothing at the default `WARNING`
level. See io-output.md for how `-vv`/`--verbose` sets this
up. Pass `stderr=None` to silence forwarding entirely (stderr is still captured
into the result, just not forwarded).

Stream a subprocess straight into a `LogTask`'s rolling pane by passing its channel
methods as handlers (this is the module's own documented pattern):

```python
with yuio.io.LogTask("Building") as task:
    yuio.exec.exec(
        "make", "build",
        stdout=task.channel.info,
        stderr=task.channel.warning,
    )
```

## See also

- `LogTask`, `task.channel` (rolling log pane fed by `stdout=`/`stderr=`) —
  io-tasks.md, `LogTask` section.
- `SuspendOutput`, what `capture_io=False` suspends and how to resume early —
  io-tasks.md, `SuspendOutput` section.
- `yuio.git.Repo`, whose `.git()` wraps `exec` and returns `ExecResult[bytes]` —
  git.md.
