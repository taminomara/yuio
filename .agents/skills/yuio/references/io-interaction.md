# IO interaction: ask / edit / shell

Module: `yuio.io`. Covers `ask`, `edit`, `shell`, `wait_for_user`, `detect_editor`,
`detect_shell`. `ask`/`edit`/`shell`/`wait_for_user` resolve their terminal via
`yuio.term.get_tty()`: `/dev/tty` on Unix, or the console API (`CONIN$`/`CONOUT$`)
on Windows. This reads the real TTY device even when the process's `stdin` is
redirected. If the TTY device can't be opened, it falls back to `stderr` (then
`stdout`) for output and `stdin` for input.

When the process isn't attached to an interactive terminal, these functions
either no-op (`wait_for_user`), raise `yuio.io.UserIoError` (`edit`/`shell`, and
`ask` with no resolvable default), or — for `ask` — return the resolved
`default`/`default_non_interactive`. `UserIoError` subclasses both
`yuio.PrettyException` and `IOError`. `detect_editor` and
`detect_shell` never touch the tty: they only check env vars
(`$VISUAL`/`$EDITOR`, `$SHELL` — Unix only) and `shutil.which` fallbacks, returning `None`
if nothing resolves — no interactivity check, no exception. Always give users a
non-interactive path (CLI flag, env var, config field, or
`default_non_interactive=`) alongside any call to these functions.

## `ask` — typed interactive prompt

```python
ask[T](msg: LiteralString, /, *args,
       default: U = MISSING, default_non_interactive: Any = MISSING,
       parser: yuio.parse.Parser[T] | None = None,
       input_description: str | None = None,
       default_description: str | None = None) -> T | U
```

- `msg` is positional-only. Trailing `*args` are `%`-style formatting args for
  `msg` (same convention as `yuio.io.info`/`warning`), interpreted through
  `<c ...>` color tags.
- `ask[T](...)` derives `parser` from the subscript via `yuio.parse.from_type_hint`.
  Bare `ask(msg)` (no subscript) parses as `str`. Passing `parser=` explicitly
  bypasses the subscript hint entirely, so `ask(msg, parser=my_parser)` works
  without ever subscripting `ask`.
- Type checkers (pyright and `ty`) infer `ask[T]`'s result for plain types,
  enums, generic collections, and classes, but not for `Literal`, `Annotated`,
  or union subscripts. Those still work at runtime; add a `# type: ignore` or
  pass the parser via `parser=` (which type checkers do infer).
- `default_non_interactive` is a separate fallback used only when the terminal
  isn't interactive; if omitted it falls back to `default`. Use this to prompt
  interactively with one default but behave differently under CI (e.g.
  `default=False, default_non_interactive=True`).
- If no default (`default`/`default_non_interactive`) is resolvable and the
  environment isn't interactive, raises `UserIoError`.
- `default=None` on a non-`Optional` parser auto-wraps it in
  `yuio.parse.Optional` so an empty answer is accepted.

```python
import enum
import yuio.io

class Level(enum.Enum):
    WARNING = "Warning"
    INFO = "Info"
    DEBUG = "Debug"

level = yuio.io.ask[Level]("Choose a logging level", default=Level.INFO)
```

### Widget dispatch is parser-driven, not `ask`-driven

This table applies only when `ctx.term.can_run_widgets` is true — ANSI color
support and a real TTY (`term.py:369-376`). Otherwise `ask` takes the
raw-input branch (`io.py:1560` guard, `1600-1633`): it never calls
`parser.widget()`, shows no widget at all, reads a line (via `_getpass`
instead of `_read` for secret parsers) and then calls `parser.parse(answer)`.

When widgets can run, `ask` never inspects the answer type itself: it checks
`parser.is_secret()` first, then for non-secret parsers calls
`parser.widget(...)` — so the widget shown depends entirely on which
`yuio.parse.Parser` subclass ends up selected:

| Parser | Widget shown |
|---|---|
| `Enum` | single-choice list |
| `Bool` | yes/no single-choice |
| any parser with `is_secret()` true (`Secret`) | masked input, checked before the generic dispatch |
| `Set` whose inner parser has `options()` (e.g. `set[Enum]`) with <=25 options (`parse.py:3979`) | `Multiselect` |
| `List`, `FrozenSet`, `Set` otherwise (e.g. `set[str]`, `set[int]`), scalar parsers (`Str`, `Int`, ...) | single-line text input (`Input`/`InputWithCompletion`) |
| `Union` where every arm has `.options()` (e.g. `Bool \| Literal[...]`, `Enum \| Literal[...]`) | one combined `Choice` merging all arms' options |
| `Union` with any arm lacking `.options()` (e.g. an unfailing `Str` arm) | falls back to a single text input for the whole union (the union's own `Input`, whose completion combines whichever arms provide a completer — `complete.Alternative` if more than one does, the single completer if only one does, plain `Input` with no completion if none do; `parse.py:4907-4917`) |

Wrapping (`Map`, `Apply`, `Optional`, `WithMeta`, `Bound`, ...) forwards
`.widget()` to the inner parser — a wrapped `Enum` still shows Choice, a
wrapped `set[Enum]` still shows Multiselect, not text input.

To change what widget an `ask[T]` call shows: write a custom `Parser`
subclass overriding `.widget()`, or use `parse.Secret` for masked input.
Plain wrapping doesn't change it — there is no widget override on `ask`
itself.

### Escape-hatch idiom: union parser as a named alternative

A `Union` arm lets a yes/no prompt offer a named escape hatch (e.g. drop to a
shell to inspect state, then re-ask). Both `Bool` and `Literal` expose
`.options()`, so per the `Union` dispatch row above, `ask` renders one combined
`Choice` with entries `yes`/`no`/`shell` — the user selects, they don't type a
string. Keep `Str()`-like unfailing arms last in any `Union`; here both arms
are exact matches so order doesn't matter:

```python
import typing as t
import yuio.io

ok: bool | None = None
while ok is None:
    answer = yuio.io.ask[bool | t.Literal["shell"]](
        "Proceed with the deployment?", default=True,
    )
    if answer == "shell":
        yuio.io.shell(prompt_marker="inspect")
    else:
        ok = answer
```

The `ask[bool | t.Literal["shell"]]` subscript above is a union, which type
checkers don't infer — add a `# type: ignore` on that call (it works at runtime).

## `edit` — round-trip text through `$EDITOR`

```python
edit(text: str, /, *,
     comment_marker: str | None = None, editor: str | None = None,
     file_ext: str = ".txt", fallbacks: list[str] | None = None,
     dedent: bool = False) -> str
```

- `text` positional-only. Writes `text` to a temp file (suffix `file_ext`, so
  e.g. `.py` gets editor syntax highlighting), opens `editor` (or
  `detect_editor(fallbacks)`) on it, reads the file back, then returns it.
- `comment_marker=None` (default) returns the file verbatim — no stripping
  happens unless you pass a marker. When given, every line starting with that
  marker (leading whitespace allowed) is regex-stripped from the result.
- `dedent=True` removes `text`'s common leading indentation before writing —
  use this to pass an indented triple-quoted string directly.
- Suspends all yuio output for the duration of the subprocess automatically
  (wraps the editor invocation in `SuspendOutput()` internally) — don't wrap
  `edit()` calls in your own `SuspendOutput`.
- Raises `UserIoError` for: non-interactive environment, no editor resolvable,
  editor exits non-zero or dies to a signal, or the temp file is missing after
  the editor closes.

```python
message = yuio.io.edit(
    """
        # Please enter the commit message for your changes. Lines starting
        # with '#' will be ignored, and an empty message aborts the commit.
    """,
    comment_marker="#",
    dedent=True,
)
```

## `shell` — hand control to an interactive sub-shell

```python
shell(*, shell: str | None = None, fallbacks: list[str] | None = None,
      prompt_marker: str = "") -> None
```

- All keyword-only. Resolves `shell` via `detect_shell(fallbacks)` if omitted,
  launches it, and blocks until the user exits it.
- `prompt_marker`, if non-empty, is injected into the shell's prompt so the user
  knows they're in a script-spawned sub-shell — **wired only for Bash, Zsh,
  Fish, and PowerShell**; other shells still launch but without the marker.
- Also wraps the subprocess in `SuspendOutput()` internally — no manual
  suspend/resume needed around the call.
- Raises `UserIoError` if non-interactive or no shell is resolvable.

```python
yuio.io.shell(prompt_marker="release-prep")
# blocks; user runs `git status`, etc., then exits the sub-shell to resume
```

## `wait_for_user`

```python
wait_for_user(msg: LiteralString = "Press <c note>enter</c> to continue", /, *args) -> None
```

No-op in a non-interactive environment. `msg`/`*args` follow the same
positional-only-message + `%`-args + `<c ...>` convention as `ask`/`info`.

## `detect_editor` / `detect_shell`

```python
detect_editor(fallbacks: list[str] | None = None) -> str | None
detect_shell(fallbacks: list[str] | None = None) -> str | None
```

- `detect_editor`: checks `$VISUAL` then `$EDITOR` (Unix only), then
  `fallbacks` (default `["nano", "vim", "vi", "msedit", "edit", "notepad", "gedit"]`
  checked with `shutil.which`), else `None`.
- `detect_shell`: checks `$SHELL` (Unix only), then `fallbacks` (default
  `["bash", "sh", "/bin/sh"]` on Unix, `["pwsh", "powershell"]` on Windows),
  else `None`.
- `edit()`/`shell()` call these automatically when `editor=`/`shell=` is
  omitted — call them directly only to inspect or validate availability ahead
  of time.

## See also

- `<c ...>` color tags, backtick code-spans, escaping, `%`/printf-flag
  formatting for `msg`/`*args` — `io-output.md`.
- `Choice`, `Multiselect`, `Input`, `InputWithCompletion`, `SecretInput` — the
  widget types named above, incl. standalone (non-`ask`) usage — `widgets.md`.
- Parser catalog and `Union` arm-ordering rules — `parse.md`.
- `SecretValue`/`SecretString` and the masked-widget/`parse.Secret` path —
  `secrets.md`.
- `SuspendOutput`, `orig_stdout()`/`orig_stderr()` — `io-tasks.md`, for suspending
  output around your *own* subprocess calls.
