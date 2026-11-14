# IO interaction: ask / edit / shell

Module: `yuio.io`. Covers `interactive`, `ask`, `edit`, `shell`, `wait_for_user`,
`detect_editor`, `detect_shell`.

## `interactive()` — the shared interactivity check

```python
interactive() -> bool
```

`ask`/`edit`/`shell`/`wait_for_user` do **not** open a terminal of their own.
They all check one process-wide flag, `yuio.io.interactive()`. It is true when
**all** of:

- `yuio.term.detect_ci()` is false;
- a console is attached (Windows only; `os.name != "nt"` short-circuits it);
- the input side of `yuio.io.get_term()` is a terminal;
- its output side is a terminal (the standard error stream captured on the
  first use of `yuio.io`, so yuio's own stream wrapping doesn't change the
  answer);
- those two are the same device.

`sys.stdout` is **not** checked, so `prog > result.txt` still prompts.
`prog 2>log` is a non-interactive run: `ask` falls back to `default`, and
`edit`/`shell` raise.

The answer is computed once per `yuio.io.setup()` and cached; a later
`setup(interactive=...)` changes it. Calling it does not build the task display
and does not wrap any stream.

`--interactive` / `--no-interactive` override it. `App.run` pre-scans them out
of `args` before argument parsing (like `--color`) and hands them to
`yuio.io.setup(interactive=...)`, and a `yuio.app` root app declares them in
`MISC_GROUP`. `--interactive` also takes a joined value
(`true`/`false`/`1`/`0`/`y`/`n`/`yes`/`no`); `--no-interactive` takes none.
There is no env var counterpart, and a script without `yuio.app` has to pass
`yuio.io.setup(interactive=...)` itself.

Under `--interactive`, the question (prompt, answer record, parse errors) moves
to `yuio.term.get_tty()`. Ordinary messages stay where they were. `get_tty()`
returns `None` when there is no controlling terminal or when its input and
output sides are different devices; it never returns half a pair. The question
then stays on stderr, **even when stderr is redirected**:
`prog 2>log --interactive` with no tty writes the prompt into `log`.
`edit`/`shell` have no such fallback and still raise.

## What a non-interactive run does

| Function | Non-interactive |
|---|---|
| `ask` | returns `default`; raises `UserIoError` if there is none. Prints one line with the question, the value, and the reason. |
| `wait_for_user` | returns immediately and silently; the input stream is not read. |
| `edit` / `shell` | raise `UserIoError`. |
| `detect_editor` / `detect_shell` | unaffected; they never check interactivity (see below). |

`UserIoError` subclasses both `yuio.PrettyException` and `IOError`.

The reason string is one of the following, checked in this order
(`yuio.io._skip_reason`). It appears verbatim in `ask`'s report line and in the
`UserIoError` `ask` raises. `edit`/`shell` raise a flat "Can't run editor/shell
in non-interactive environment" instead:

`interactive mode is turned off` · `no console is attached` ·
`a continuous integration environment was detected` ·
`the input stream is not a terminal` · `the output stream is not a terminal` ·
`the input and the output streams are different devices`

If a question was asked and input hit EOF, the report says `the input stream
ran out` and `default` is applied the same way. For a secret question the
report says a default was applied but does not show it.

Always give users a non-interactive path (CLI flag, env var, config field, or
`default=`) alongside any call to these functions. Piping answers in is not
supported: `prog < answers.txt` is a non-interactive run and the stream is
never read.

## `ask` — typed interactive prompt

```python
ask[T](msg: LiteralString, /, *args,
       default: M = MISSING, default_interactive: Any = MISSING,
       parser: yuio.parse.Parser[T] | None = None,
       input_description: str | None = None,
       default_description: str | None = None) -> T | M
```

- `msg` is positional-only. Trailing `*args` are `%`-style formatting args for
  `msg` (same convention as `yuio.io.info`/`warning`), interpreted through
  `<c ...>` color tags.
- There is no destination argument. The prompt goes where `interactive()`
  decides (see above).
- `ask[T](...)` derives `parser` from the subscript via `yuio.parse.from_type_hint`. A string
  subscript is resolved like an annotation, in the namespace where `ask[...]`
  is written (a string nested in a builtin generic, `list["Item"]`, needs 3.11+).
  Bare `ask(msg)` (no subscript) parses as `str`. Passing `parser=` explicitly
  bypasses the subscript hint entirely, so `ask(msg, parser=my_parser)` works
  without ever subscripting `ask`.
- Type checkers (pyright and `ty`) infer `ask[T]`'s result for plain types,
  enums, generic collections, and classes, but not for `Literal`, `Annotated`,
  or union subscripts. Those still work at runtime; add a `# type: ignore` or
  pass the parser via `parser=` (which type checkers do infer).
- `default` is the value returned when the run is not interactive; the prompt
  offers it too. `default_interactive` overrides what the prompt offers and
  `enter` accepts. It is never used in a non-interactive run, so a call with
  only `default_interactive` still raises `UserIoError` there.
- **An empty answer always means "use the default"** — whenever the prompt
  offers a default, `ask` returns it without calling the parser. With no
  default, an empty answer re-prompts. An offered `None` default additionally
  auto-wraps a non-`Optional` parser in `yuio.parse.Optional`, which only
  changes how the prompt describes itself; it isn't what makes the empty
  answer work.

```python
import enum
import yuio.io

class Level(enum.Enum):
    WARNING = "Warning"
    INFO = "Info"
    DEBUG = "Debug"

level = yuio.io.ask[Level](
    "Choose a logging level",
    default=Level.INFO,  # offered at the prompt; returned in a non-interactive run
)
```

### Widget dispatch is parser-driven, not `ask`-driven

This table applies only when the terminal the prompt reads from can run widgets
— ANSI color support and a real TTY
(`yuio.term.InteractiveTerm.can_run_widgets`). Otherwise `ask` takes
the raw-input branch: it never calls `parser.widget()`, shows no widget at all,
reads a line (masked for secret parsers) and then calls `parser.parse(answer)`.
For a fixed-choice parser, the plain prompt lists every accepted value.

When widgets can run, `ask` never inspects the answer type itself: it checks
`parser.is_secret()` first, then for non-secret parsers calls
`parser.widget(...)` — so the widget shown depends entirely on which
`yuio.parse.Parser` subclass ends up selected:

| Parser | Widget shown |
|---|---|
| `Enum` | single-choice list |
| `Bool` | yes/no single-choice |
| any parser with `is_secret()` true (`Secret`) | masked input, checked before the generic dispatch |
| `Set` whose inner parser has `options()` (e.g. `set[Enum]`) with <=25 options (`yuio.parse.Set.widget`) | `Multiselect` |
| `List`, `FrozenSet`, `Set` otherwise (e.g. `set[str]`, `set[int]`), scalar parsers (`Str`, `Int`, ...) | single-line text input (`Input`/`InputWithCompletion`) |
| `Union` where every arm has `.options()` (e.g. `Bool \| Literal[...]`, `Enum \| Literal[...]`) | one combined `Choice` merging all arms' options |
| `Union` with any arm lacking `.options()` (e.g. an unfailing `Str` arm) | falls back to a single text input for the whole union (the union's own `Input`, whose completion combines whichever arms provide a completer — `complete.Alternative` if more than one does, the single completer if only one does, plain `Input` with no completion if none do; `yuio.parse.Union.completer`) |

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
        "Proceed with the deployment?",
        default=True,
    )
    if answer == "shell":
        yuio.io.shell(prompt_marker="inspect")
    else:
        ok = answer
```

`default=True` matters here: without it a non-interactive run raises instead of
proceeding. The `ask[bool | t.Literal["shell"]]` subscript above
is a union, which type checkers don't infer — add a `# type: ignore` on that
call (it works at runtime).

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
- The child gets the terminal on **all three** of its streams (stdin, stdout,
  stderr), so a full-screen editor works and its errors show on the terminal,
  not in a redirected file.
- Needs both `interactive()` **and** a non-`None` `yuio.term.get_tty()`:
  `--interactive` with no controlling terminal (e.g. in a container) still
  raises.
- Raises `UserIoError` for: a non-interactive run, no terminal to hand to the
  child, no editor resolvable, terminal streams with no file descriptors, the
  editor exiting non-zero or dying to a signal, or the temp file missing after
  the editor closes.
- When run in the background, prints a notice naming the `fg` command to
  resume, then stops itself, like `ask` does.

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
- Same terminal handling and same gate as `edit`: the child gets the terminal
  on all three streams, and the call needs both `interactive()` and a non-`None`
  `yuio.term.get_tty()`.
- When run in the background, prints the same `fg` notice as `edit` and stops
  itself before launching the sub-shell.
- Raises `UserIoError` for a non-interactive run, no terminal to hand to the
  child, no shell resolvable, or terminal streams with no file descriptors.

```python
yuio.io.shell(prompt_marker="release-prep")
# blocks; user runs `git status`, etc., then exits the sub-shell to resume
```

## `wait_for_user`

```python
wait_for_user(msg: LiteralString = "Press <c note>enter</c> to continue", /, *args) -> None
```

Returns immediately and silently in a non-interactive run, without reading the
input stream. It takes no defaults and prints no report. EOF and a failed read
also return, as if `enter` had been pressed (where `ask` would apply `default`
or raise). `msg`/`*args` follow the same positional-only-message + `%`-args +
`<c ...>` convention as `ask`/`info`.

## `detect_editor` / `detect_shell`

These never check interactivity or touch the terminal. They read env vars and
run `shutil.which`, and return `None` if nothing resolves; they never raise.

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
- `--color` and the color env vars (`--interactive` uses the same `sys.argv`
  pre-scan) — `io-output.md`; `MISC_GROUP` and root-app flags — `app-cli.md`.
