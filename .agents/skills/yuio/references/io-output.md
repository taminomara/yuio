# IO output: printing, formatting, channels & logging

Print-side surface of `yuio.io`, the color/format primitives it re-exports from
`yuio.string`, structured-text rendering (`yuio.md`/`yuio.rst`/`yuio.doc`),
syntax highlighting (`yuio.hl`), and the `-v/--verbose` → `logging` wiring in
`yuio.app`. Deeper `yuio.string`/`ReprContext` internals (not needed to just
call these functions) live in `strings.md`.

## Print functions (`yuio.io`)

```python
info(msg, /, *args, **kwargs)
warning(msg, /, *args, **kwargs)
success(msg, /, *args, **kwargs)
error(msg, /, *args, **kwargs)
failure(msg, /, *args, **kwargs)
error_with_tb(msg, /, *args, exc_info=True, **kwargs)
failure_with_tb(msg, /, *args, exc_info=True, **kwargs)
heading(msg, /, *args, level: int = 1, **kwargs)
hr(msg="", /, *args, weight: int | str = 1, **kwargs)
br(**kwargs)
```

`msg` is positional-only. If it's a `str`, trailing `*args` `%`-format it, same
as `logging`. A t-string `Template` carries its own interpolations (`{x:#+}`)
and must be passed alone: `Template` + `*args` raises `TypeError("args can't be
given with template")` eagerly at the `info(...)`/`Format(...)` call site, as
does passing `*args` alongside any other non-str/`Template` `Colorable` (e.g.
`yuio.string.Stack(...)`). Rendering is otherwise defensive: `ctx.str`/`ctx.repr`
→ `ReprContext._print` catches exceptions raised while rendering a value's own
repr and substitutes inline text `f"{_tx.type_repr(type(e))}: {e}"` styled
inverse-red rather than aborting the whole message.
All of these are thin proxies over one private singleton `MessageChannel`
instance, `yuio.io._DEFAULT_MESSAGE_CHANNEL` (`io.py:2815`).
`info`/`warning`/`success`/`error`/`failure`/`error_with_tb`/
`failure_with_tb`/`heading` each set their own defaults (`tag="info"`/
`"warning"`/etc., `wrap=True`, `add_newline=True`) before delegating to
`raw()`; `heading` additionally sets `tag=f"heading/{level}"` and
`heading=True`. `error_with_tb`/`failure_with_tb` default `exc_info=True`,
which captures `sys.exc_info()` — call them from an `except`/`__exit__` block.
`br` skips all that and prints a bare `"\n"` straight through `raw()` (no
defaults set); `hr` builds a `yuio.string.Hr(...)` and routes through `info()`
(like `md`/`rst`/`hl` below), so it inherits `info`'s defaults instead of
setting its own.

For custom routing (a file, a pane, a test buffer) construct your own
`MessageChannel(...)` instance rather than reassigning the singleton — see
"MessageChannel" below.

### `raw()` — the primitive every print function delegates to

```python
def raw(
    msg: yuio.string.Colorable, /, *,
    ignore_suspended: bool = yuio.MISSING, tag: str | None = None,
    exc_info: ExcInfo | bool | None = None,
    add_newline: bool = False, heading: bool = False, wrap: bool = False,
    ctx: yuio.string.ReprContext | None = None,
    term: yuio.term.Term | None = yuio.MISSING,
    to_stdout: bool = yuio.MISSING, to_stderr: bool = yuio.MISSING,
    theme: yuio.theme.Theme | None = yuio.MISSING,
    multiline: bool | None = yuio.MISSING, highlighted: bool | None = yuio.MISSING,
    max_depth: int | None = yuio.MISSING, width: int | None = yuio.MISSING,
)
```

This is `MessageChannel.raw()` (`io.py:2591`), the method a custom channel
instance uses. The module-level `yuio.io.raw()` (`io.py:1211`) that
`info`/`warning`/etc. delegate to exposes the same parameters with concrete
`False`/`None` defaults and forwards whatever you pass straight to
`_DEFAULT_MESSAGE_CHANNEL.raw()` — its own defaults never resolve against a
channel. Defaults are irrelevant when calling either one; the distinction
matters only when reading source or subclassing `MessageChannel`.

`_resolve_channel_kwarg` (below) resolves each `yuio.MISSING` param to the
channel's stored default, falling back to `False`/`None` only when the
channel didn't set one either.

- `tag`: looks up decoration by path `{tag}` and color by path `msg/text:{tag}`
  (see `theming.md`). Pass a custom `tag="<name>"` to select a
  `msg/text:<name>` color defined in a `Theme` subclass instead of inline
  `<c>` tags per call.
- `ignore_suspended=True` forces the message to print even inside a
  `yuio.io.SuspendOutput()` block, bypassing suspension (see also `io-tasks.md`).
- `ctx`, `term`, `to_stdout`, `to_stderr` are mutually exclusive — passing more
  than one raises `TypeError`. `to_stdout=True`/`to_stderr=True` are shortcuts
  for picking the stdout/stderr `Term`.
- `wrap=True` word-wraps the message to the resolved width; `wrap=False` (the
  `raw()` default, overridden to `True` by `info`/`warning`/etc.) leaves it
  unwrapped. **Idiom:** pass `wrap=False` to `info()` for fixed-width
  printf-column tabular output — otherwise yuio reflows the columns.
- `exc_info`: `True` captures `sys.exc_info()`; an exception instance or a
  3-tuple is accepted directly; the traceback is appended highlighted as
  `python-traceback` syntax.

## Color tags, escaping, and printf/t-string flags

Message strings use `<c name>...</c>` tags (nestable — colors combine on a
stack) and backtick code spans:

```python
yuio.io.info("<c bold magenta>Deploying</c> to `%s`", env_name)
```

A backtick span colors as `code`, unless its content looks like a CLI flag
(`-x`, `--long`), in which case it colors as `flag`. Escape a literal tag/punct
character with a backslash: `\<`, `\\`, `` \` ``.

**Common tags** (from `BaseTheme`, usable in any `<c ...>` block): semantic
`code` (inline code/values — plain backtick spans map here), `flag` (CLI flags —
flag-shaped backtick spans map here), `path` (filesystem paths), `note`,
`strong`/`em` (emphasis), `kbd` (key names), `gui`; style aliases `b`/`bold`,
`d`/`dim`, `i`/`italic`, `u`/`underline`, `inverse`; named colors `red`/`green`/
`blue`/`magenta`/`cyan`/`yellow`/`black`/`white`/`normal`/`muted`. Add your own
by defining a `colors` key in a `Theme` subclass (theming.md).

**`%`-args and t-string interpolations are inserted verbatim — the resulting
text is *not* re-scanned for `<c>` tags or backticks; only the literal template
is.** So `info("%s", untrusted)` can't inject color/markup (intentional,
anti-injection), and a `<c red>` inside an interpolated value prints as literal
text. To colorize dynamic content, put the tags in the template, or pass a
`Colorable` (e.g. `Indent`/`Repr`/a `ColorizedString`) as the arg — a `Colorable`
arg renders through its own method rather than as flat text.

`%`-style printf args accept the usual `%s`/`%r`/`%a` plus width/precision, and
two yuio-specific flags usable on any of `%s`/`%r`/`%a`: `#` enables
highlighting, `+` enables multiline repr — combinable as `%#r`, `%+r`, `%#+r`
(also idiomatic as `%#s`/`%#+s` on a lazy `Colorable` like `Indent`/`Repr`):

```python
yuio.io.info("Loaded config:\n`%#+r`", config)  # highlighted, multiline repr
```

t-strings (`Template`, Python 3.14+) use format spec flags the same way — `#` =
highlighted, `+` = multiline (the only conversion type is `s`):

```python
yuio.io.info(t"Loaded config:\n`{config:#+}`")
```

### Rich-repr protocols — printing your own objects

An object opts into colorized printing by defining `__rich_repr__` (simplest) or
`__colorized_str__`/`__colorized_repr__` (full control). `strings.md` owns the
protocol — the tuple forms, `repr_from_rich`, and a worked example.

Any object without one of these still prints via `repr()`/`str()`. `Colorable`
(the `msg` param) doesn't accept bare `object` — wrap it in
`yuio.string.Printable` (a `NewType` over `object`, i.e. an identity call) to
assert the intent when the object itself is the message. `%`-format `*args`
are untyped (`Any`) and take bare objects with no wrapper:

```python
yuio.io.info(yuio.string.Printable(some_third_party_object))  # object is msg
yuio.io.info("Got: %r", some_third_party_object)              # object is a %-arg
```

## Formatting helper types (`yuio.string`, re-exported into `yuio.io`)

`yuio.string` defines these lazy value types; `yuio.io` re-exports all of them
**except** `Printable` (import that one from `yuio.string` directly). Reach for
them by purpose — full signatures live in `strings.md`:

- Join a collection: `JoinStr` / `JoinRepr`, plus the `And` / `Or` **functions**
  (not classes — they return a `JoinStr`).
- Count-aware text: `Plural`, and `Ordinal` (a function returning a `Plural`).
- Lazy value/type rendering: `Format`, `Repr`, `TypeRepr`.
- Layout: `Indent`, `Stack`, `Wrap`, `Hr`, `WithBaseColor`.
- Links & structured text: `Link`, `Md` / `Rst` / `Hl`.

```python
values = ["foo", "bar", "baz"]
yuio.io.info("Available values: %s", yuio.string.JoinStr.or_(values))
# Available values: foo, bar, or baz
```

```python
yuio.io.info(
    yuio.string.Stack(
        yuio.string.Format("<c bold magenta>Example:</c>"),
        yuio.string.Indent(
            yuio.string.Hl('{\n    "foo": "bar"\n}', syntax="json"),
            indent="->  ",
        ),
    )
)
```

## Markdown, RST, and syntax highlighting

```python
yuio.io.md(msg, /, *, dedent=True, allow_headings=True, **kwargs)   # CommonMark subset, no tables/raw HTML
yuio.io.rst(msg, /, *, dedent=True, allow_headings=True, **kwargs)  # RST subset, no tables/option lists
yuio.io.hl(msg, /, *args, syntax: str, dedent=True, **kwargs)
```

`md`/`rst` use yuio's own parsers — see docstrings.md for the full supported and
unsupported markup matrix. `hl`'s first param is `msg`; `syntax` is a **required keyword** and takes a
registered syntax-name string only (e.g. `"json"`, `"python"`). Passing a
non-string raises `TypeError` eagerly at the `hl(...)`/`Hl(...)` call site. To
use a custom highlighter, register it first —
`yuio.hl.register_highlighter([name], highlighter)` — then pass `name`. All
three funnel through `info()` (so they inherit its `tag`/`wrap`/`add_newline`
defaults) and accept the same `**kwargs` as `raw()`.

Parsers producing the `yuio.doc` AST: `yuio.md.MdParser()` / module function
`yuio.md.parse(text, /, *, dedent=True) -> yuio.doc.Document`, and
`yuio.rst.RstParser()` / `yuio.rst.parse(text, /, *, dedent=True) ->
yuio.doc.Document` (both implement the `yuio.doc.DocParser` ABC:
`.parse(s, /)`, `.parse_paragraph(s, /)`). `yuio.doc.Formatter(ctx, *,
allow_headings=True).format(node) -> list[ColorizedString]` renders a
`Document`/AST node to terminal lines.

Highlighting registry, keyed by syntax name:

```python
highlighter, canonical_syntax = yuio.hl.get_highlighter("python")
line = highlighter.highlight(code, theme=theme, syntax=canonical_syntax)
```

`yuio.hl.register_highlighter(syntaxes: list[str], highlighter)` adds new
entries (first name in the list is canonical, used to look up
`msg/text:code/{syntax}`). **Registered syntaxes: `text`/`plain`, `py`/`py3`/
`python`/`python3`/`repr`, `sh`/`bash`/`console`, `sh-usage`/`bash-usage`,
`diff`, `json`, and the `tb`/`traceback`/`py-tb`/... traceback family — there
is no SQL highlighter.** A non-empty unknown syntax name emits a `YuioWarning`
and falls back to a no-op highlighter (it renders unhighlighted, doesn't raise);
an empty syntax name falls back silently.

## `MessageChannel` & custom output channels

```python
class MessageChannel:
    def __init__(
        self, *,
        ignore_suspended: bool = False, term: yuio.term.Term | None = None,
        to_stdout: bool = False, to_stderr: bool = False,
        theme: yuio.theme.Theme | None = None,
        multiline: bool | None = None, highlighted: bool | None = None,
        max_depth: int | None = None, width: int | None = None,
    ): ...
```

**All keyword-only, no positional form.** Constructor kwargs become
per-message *defaults* for every `info`/`warning`/`raw`/... call through that
channel instance (explicit per-call kwargs still win). `channel.enabled = False`
mutes it (nothing prints, `_is_enabled()` override hook).

Construct a dedicated channel to print structured program output to a file or
`stdout`:

```python
import contextlib

with contextlib.ExitStack() as closer:
    if output_path is None:
        ch = yuio.io.MessageChannel(to_stdout=True)
    else:
        stream = closer.enter_context(open(output_path, "w", encoding="utf-8"))
        ch = yuio.io.MessageChannel(
            term=yuio.term.get_term_from_stream(stream),  # color support auto-disabled for a file
            width=120,
        )

    yuio.io.success("Result is ready!")   # -> stderr
    ch.info(result)                       # -> stdout or file
```

`get_term_from_stream` lives in **`yuio.term`**, not `yuio.io`:

```python
yuio.term.get_term_from_stream(ostream, istream=None, /, *, allow_env_overrides=False) -> Term
```

`raw()` on a channel resolves kwargs (channel defaults filled via
`_resolve_channel_kwarg`) → `_make_ctx` → `_get_indent` → apply `wrap`/`Indent`
→ `_print`. To redirect a channel's output (e.g. into a rolling pane, as
`LogTask` does — see `io-tasks.md`), subclass `MessageChannel` and override the
protected hooks — **override, never call directly**:

```python
def _print(self, msg: ColorizedString, ctx: ReprContext, *,
           ignore_suspended: bool, heading: bool) -> None: ...
def _make_ctx(self, ctx, /, *, term, to_stdout, to_stderr, theme,
              multiline, highlighted, max_depth, width) -> ReprContext: ...
def _get_indent(self, tag: str | None, ctx) -> tuple[AnyString, AnyString]: ...
```

`channel.make_repr_context() -> ReprContext` is public (call it directly, not
an override hook) — builds a `ReprContext` from the channel's stored
`_msg_kwargs`, i.e. the same term/theme/width/etc. `raw()` would resolve to
on that channel. Use it to render text yourself (outside `raw()`) matching
the channel's configured defaults.

**Gotcha: stderr is for messages, stdout is for program output.** Default
`info`/`warning`/etc. go to `stderr`; use `to_stdout=True` or a dedicated
`MessageChannel(to_stdout=True)` for anything meant to be piped.

**Prefer `info(..., to_stdout=True)` / a `MessageChannel` over bare `print()`.**
yuio wraps `sys.stdout`/`sys.stderr`, so a raw `print()` doesn't integrate with
the render pipeline — it bypasses tags/wrapping and, while a live `Task` pane is
drawn or output is suspended, gets queued or interleaves awkwardly with the
widget. Route program output through a channel (`to_stdout=True`) so it lands on
stdout and cooperates with tasks/`SuspendOutput`.

### Forcing color support

Env vars: `FORCE_COLOR` (force on), `NO_COLOR` / `FORCE_NO_COLOR` (force off) —
checked in `yuio.term`. CLI: apps built with `yuio.app` get `--color[=VALUE]`/
`--no-color` automatically (`VALUE` one of `true/false/ansi/ansi-256/
ansi-true`), taking priority over env vars, which take priority over
TTY-detected support. `Theme.fallback_width` (default `80`) is the wrap width
used when output isn't a TTY and no other width is given.
`yuio.term.detect_ci() -> bool` scans known CI env vars — a gate for
behavior that should differ under CI, not a TTY check. yuio itself uses it to
suppress terminal color-querying (OSC queries for the theme's standard
colors) and to force `Link`'s plain-text `msg [url]` fallback even when the
stream supports colors.

## Logging integration (`-v`/`--verbose` → `logging`)

```
no flag   → logging.WARNING
-v        → logging.INFO
-vv (+)   → logging.DEBUG
```

`-v`/`--verbose` is a `yuio.cli.CountOption` (`flags=["-v", "--verbose"]`,
`dest="_verbose"`) added automatically by `@yuio.app.app`; on run, the app maps
the count through the table above (any count `>= 2` maps to `DEBUG`) and calls
`logging.basicConfig(handlers=[yuio.io.Handler()], level=logging_level)`.

`yuio.io.Handler(level: int | str = 0)` is a `logging.Handler` subclass that
routes records through yuio's print pipeline; `yuio.io.Formatter` is its
`logging.Formatter` (colorizes each field via `log/{field}:{level}`, adds a
`%(colMessage)s` placeholder).

Set `App(setup_logging=False)` (or `main.setup_logging = False`) to skip this
wiring entirely — it also removes the `--verbose` flag — and install your own
`logging.Handler`; attach a `Filter` to a `yuio.io.Handler()` instance to
tag/annotate records from child loggers before they're formatted. The default
`Formatter.default_format` (`"%(asctime)s %(name)s %(levelname)s
%(colMessage)s"`) never references `record.tag` — pass a custom `fmt=` that
does. (This `record.tag` is a plain logging field, unrelated to `raw()`'s
`tag=` kwarg, which selects a `msg/text:<name>` color path instead.)

```python
class TagFilter(logging.Filter):
    def filter(self, record):
        record.tag = getattr(record, "tag", "app")
        return True

handler = yuio.io.Handler()
handler.setFormatter(yuio.io.Formatter("%(tag)s %(colMessage)s"))
handler.addFilter(TagFilter())
logging.basicConfig(handlers=[handler], level=logging.INFO)
```

**Warnings:** don't hand-roll dedup — Python's `warnings` module already
dedupes "once per call site". Route `warnings.warn(...)` calls through the same
handler by capturing them into logging once during app setup:

```python
import logging
import warnings

logging.captureWarnings(True)
warnings.filterwarnings("default")
```

With `setup_logging=True` (default), the `yuio.io.Handler()` attached to the
root logger picks these up automatically since `py.warnings` propagates to
root.

## See also

- `yuio.string` module inventory, `ReprContext`/`colorize()` internals,
  `line_width` — `strings.md`.
- `Theme.colors`, `tag=` → `msg/text:<name>` paths, `msg_decorations_*` —
  `theming.md`.
- `Color`/`ColorValue`/`ColorSupport`, `NO_WRAP_START`/`NO_WRAP_END` —
  `theming.md`.
- `LogTask`, `task.channel`, rolling log panes built on `MessageChannel`
  override hooks — `io-tasks.md`.
- `SuspendOutput`, `orig_stdout()`/`orig_stderr()`, `ignore_suspended`
  semantics — `io-tasks.md`.
- `AppError`/`ParsingError` message formatting with `<c>` tags and backticks —
  `app-cli.md`.
