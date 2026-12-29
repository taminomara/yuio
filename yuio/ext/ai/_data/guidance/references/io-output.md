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
as `logging`.

A t-string `Template` carries its own interpolations (`{x:#+}`) and must be
passed alone. `Template` + `*args` raises `TypeError("args can't be given with
template")` eagerly at the `info(...)`/`Format(...)` call site, as does passing
`*args` alongside any other non-str/`Template` `Colorable` (e.g.
`yuio.string.Stack(...)`).

Rendering itself is defensive: if a value's own repr raises while being
rendered, the exception is caught and printed inline as inverse-red
`TypeName: message` instead of aborting the whole message.

All of these are thin proxies over `yuio.io.stderr`, the built-in channel over
the program's error stream (the default channel). It is built on first access,
so importing `yuio.io` constructs nothing. The proxies use that same object, so
`yuio.io.stderr.enabled = False` silences `yuio.io.info` and the rest.

`info`/`warning`/`success`/`error`/`failure`/`error_with_tb`/
`failure_with_tb` each set their own defaults (`tag="info"`/
`"warning"`/etc., `wrap=True`, `add_newline=True`) before delegating to
`raw()`. `heading` sets `wrap=True` and `add_newline=True` too, but doesn't
call `raw()`: it prints through the same pipeline inside the scope
`heading[level=…]` instead of `msg[tag=…]`, so a channel that overrides `raw()`
doesn't see headings (passing `tag=` makes it a plain `raw(..., tag=...)`
call). `error_with_tb`/`failure_with_tb` default `exc_info=True`,
which captures `sys.exc_info()` — call them from an `except`/`__exit__` block.
`br` skips all that and prints a bare `"\n"` straight through `raw()` (no
defaults set); `hr` builds a `yuio.string.Hr(...)` and routes through `info()`
(like `md`/`rst`/`hl` below), so it inherits `info`'s defaults instead of
setting its own.

`yuio.io.stdout` is the built-in channel over the standard output stream. For
any other destination, construct your own `MessageChannel(term)` or
`MessageChannel.from_stream(stream)` (see "MessageChannel" below).

### `raw()` — print a message with no defaults

```python
def raw(
    msg: yuio.string.Colorable, /, *,
    tag: str | None = None,
    exc_info: ExcInfo | bool | None = None,
    add_newline: bool = False, wrap: bool = False,
)
```

This is `MessageChannelBase.raw()`, the method every channel uses. The
module-level `yuio.io.raw()` that `info`/`warning`/etc. delegate to takes the
same parameters and forwards them to `yuio.io.stderr.raw()`.

**A message call has no destination arguments and no context.** There are no
`term=`/`to_stdout=`/`to_stderr=` arguments, no `ctx=`, and no per-call
`theme=`/`multiline=`/`highlighted=`/`max_depth=`/`width=`; set those on the
channel, which formats for its own destination.

- `tag`: the message renders inside the scope `msg[tag=<tag>]`. The scope's
  color is the text's, and its `yuio.theme.MARKER`, drawn in the color of the
  `marker` leaf, goes before the first line (see `theming.md`). Pass a custom
  `tag="<name>"` and give a `Theme` subclass a rule
  `"msg[tag=<name>]": [color, yuio.theme.MARKER("* ")]` instead of inline
  `<c>` tags per call. A selector can test only a tag made of `[A-Za-z0-9_:-]`;
  any other tag, such as `error/fatal`, still opens `msg` but takes only the
  rules for a bare `msg`.
- To print past a pause use `SuspendOutput().stderr` (or `.stdout`) — a channel
  has no bypass of its own. A pause only holds `yuio.io.stderr`/`yuio.io.stdout`
  when they write to the terminal that tasks are drawn on, plus any channel over
  a wrapped standard stream; a channel over its own stream is never held. See
  `io-tasks.md`.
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

**Idiom: to pick a color at runtime, wrap the value, not the template.**
`info("<c %s>%s</c>", color, value)` therefore can't work. Pass
`yuio.string.WithBaseColor` instead, which applies its color underneath whatever
the value renders as. Numeric printf specs still apply through the wrapper, so a
wrapped number keeps its width and sign:

```python
yuio.io.info(
    "%-9s  %+8d",
    yuio.string.WithBaseColor(status, base_color="red" if failed else "yellow"),
    yuio.string.WithBaseColor(
        yuio.string.Printable(delta),  # WithBaseColor takes a Colorable, not a bare int
        base_color="red" if delta < 0 else "green",
    ),
)
```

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
- Layout: `Indent`, `Stack`, `Wrap`, `Hr`.
- Color of one value: `WithBaseColor`, `InScope`.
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
line = highlighter.highlight(code, ctx, syntax=canonical_syntax)
```

`ctx` is a `yuio.string.ReprContext` (`channel.make_repr_context()`, or
`yuio.string.ReprContext.make_dummy(theme=...)`); open `ctx.scope(color)`
around the call to lay a color under the code. `highlight` draws inside the
scope `hl[syntax=<canonical>]`, and each token is a scope inside it: theme rules
name the canonical syntax, `hl[syntax=py] kwd`, never `python`. A highlighted
value that `ReprContext` prints (`%#r`), and a multiline one (`%+r`) from its
first line break, draw under `hl[syntax=repr]`, which a rule on `hl[syntax=py]`
doesn't reach. A highlighter of your own subclasses
`yuio.hl.SyntaxHighlighter` and implements
`_highlight_code(code, ctx, /, *, syntax)`, which runs with `hl` open.

`yuio.hl.register_highlighter(syntaxes: list[str], highlighter)` adds new
entries (first name in the list is canonical, the value of `hl`'s `syntax`
attribute). **Registered syntaxes: `text`/`plain`, `py`/`py3`/
`python`/`python3`/`repr`, `sh`/`bash`/`console`, `sh-usage`/`bash-usage`,
`diff`, `json`, `yaml`/`yml`, `toml`, and the `tb`/`traceback`/`py-tb`/...
traceback family — there is no SQL highlighter.** A non-empty unknown syntax name emits a `YuioWarning`
and falls back to a no-op highlighter (it renders unhighlighted, doesn't raise);
an empty syntax name falls back silently.

## `MessageChannel` & custom output channels

```python
class MessageChannel(MessageChannelBase):
    def __init__(
        self, term: yuio.term.Term, *,
        theme: yuio.theme.Theme | None = None,
        multiline: bool | None = None, highlighted: bool | None = None,
        max_depth: int | None = None,
        width: int | None | yuio.Missing = yuio.MISSING,
    ): ...

    @classmethod
    def from_stream(
        cls, ostream: typing.TextIO, /, *,
        color_support: yuio.term.ColorSupport | bool = yuio.term.ColorSupport.NONE,
        **kwargs,  # the constructor's keyword arguments
    ) -> Self: ...
```

**The destination is required and comes first**: a `yuio.term.Term`,
positionally or as `term=`; a raw stream raises `TypeError`. `from_stream`
builds the `Term` for you through `yuio.term.get_term_from_stream(...)`, so
`--color` and the color env vars do not apply to it and a channel over a file
stays plain. Pass `color_support=` to `from_stream` to color it anyway. Every
other argument is keyword-only. The formatting ones (`theme`, `multiline`,
`highlighted`, `max_depth`, `width`) apply to every message the channel renders.
`width` left out (`yuio.MISSING`) measures a terminal and leaves anything else
unwrapped; `width=None` turns wrapping off even on a terminal; an integer pins it.
`channel.enabled = False` mutes it (nothing prints, `_is_enabled()` override
hook). `channel.term` is where it writes; assign to it to retarget.

**Annotate with `MessageChannelBase`**, the common interface.
`yuio.io.stdout`/`stderr`, `LogTask.channel` and `SuspendOutput().stderr`/
`.stdout` are declared as it, and `yuio.exec` handlers accept it.
`MessageChannel` is the concrete class you construct.

Construct a dedicated channel to print structured program output to a file or
`stdout`:

```python
import contextlib

with contextlib.ExitStack() as closer:
    if output_path is None:
        ch = yuio.io.stdout
    else:
        stream = closer.enter_context(open(output_path, "w", encoding="utf-8"))
        ch = yuio.io.MessageChannel.from_stream(
            stream,    # plain unless `color_support=` says otherwise
            width=120,
        )

    yuio.io.success("Result is ready!")   # -> stderr
    ch.info(result)                       # -> stdout or file
```

**A channel writes to its destination itself.** It renders the message, takes
its own lock, and writes it whole. Nothing sequences that write against the task
display, and a `SuspendOutput` does not hold it. Two channels over one file hold
different locks and can interleave. The exceptions: the built-in
`yuio.io.stderr`/`yuio.io.stdout` when they write to the terminal that tasks
are drawn on, and any channel over `sys.stdout`/`sys.stderr` while that stream
is wrapped. Those go through the task display, which hides tasks before writing
and holds the write during a pause.

`get_term_from_stream` lives in **`yuio.term`**, not `yuio.io`:

```python
yuio.term.get_term_from_stream(ostream, /, *, color_support=ColorSupport.NONE) -> Term
yuio.term.get_interactive_term_from_streams(ostream, istream, /, *, color_support=ColorSupport.NONE) -> InteractiveTerm
```

`yuio.io.get_term() -> InteractiveTerm` is the terminal Yuio prints to, for
widget drivers. It never builds the task display and never queries the terminal.

`yuio.io.setup` configures the process-wide state:

```python
yuio.io.setup(*, theme=None, color=MISSING, interactive=MISSING, wrap_stdio=MISSING) -> None
```

Every call re-applies what it is given; an omitted setting keeps its previous
value and `None` returns it to autodetection. `color` takes `True` (at least
ANSI), `False` (none), a `ColorSupport` or `None`; `interactive` takes
`True`/`False`/`None` (see io-interaction.md). `sys.stdout`/`sys.stderr` are
captured on the first use of `yuio.io`; a later `setup` re-resolves colors over
those same streams. `wrap_stdio=True` wraps the standard streams that reach the
task terminal, `False` puts the originals back, and leaving it out keeps them as
they are. Yuio wraps them on its own the first time it needs the task display
(a task, a question, a message to the terminal, or the first `setup`), so
`setup(wrap_stdio=False)` has to be the first call into `yuio.io` to prevent it.

`raw()` on a channel goes `make_repr_context` → `_get_indent` → the message's
marker → apply `wrap`/`Indent` → `_print`. To redirect a channel's output (e.g.
into a rolling pane, as `LogTask` does — see `io-tasks.md`), override the
protected hooks — **override, never call directly**:

```python
def _print(self, msg: ColorizedString, ctx: ReprContext) -> None: ...
def _get_indent(self, ctx: ReprContext, /) -> tuple[AnyString, AnyString]: ...
def _default_width(self) -> int | None: ...
```

`_print` is where a channel writes to its destination. `_get_indent` returns
only the channel's own prefix for the first and the following lines, read
before the message's scope opens (`("", "")` by default); `raw()` adds the
message's marker after it. `_default_width` returns the width for messages when
the channel wasn't given one (`None` is unlimited).
`MessageChannelBase._print` raises `NotImplementedError`: derive from
`MessageChannelBase` and implement it (as `LogTask.channel` does), or derive
from `MessageChannel` to inherit the direct write to `term.ostream`.

`channel.make_repr_context() -> ReprContext` is public: call it directly to
render text yourself, outside `raw()`, with the same term, theme and width
`raw()` uses on that channel. A channel overrides it to change how it formats.
On a `MessageChannel` it builds the context from the stored formatting settings
(`_repr_ctx_kwargs`).

**Gotcha: stderr is for messages, stdout is for program output.** Default
`info`/`warning`/etc. go to `stderr`; use `yuio.io.stdout` for anything meant to
be piped.

**Prefer `yuio.io.stdout` over bare `print()`.** A `print()` gets no rendering:
no tags, no wrapping, no width from the destination. A `print()` to a wrapped
stream goes through the task display. Yuio wraps only the standard streams
that reach the terminal tasks are drawn on, so a `print()` to a redirected
stream, or to a
terminal on another device, goes straight out. `yuio.io.streams_wrapped()`
reports that the wrapping pass ran, not that a given stream is wrapped; compare
a stream with `yuio.io.orig_stdout()`/`orig_stderr()` to check that.

### Forcing color support

Env vars: `FORCE_COLOR` (force on), `NO_COLOR` / `FORCE_NO_COLOR` (force off) —
read by `yuio.term.get_term_from_stream` under `color_support=None`, and
nowhere else. CLI: apps built with `yuio.app` get `--color[=VALUE]`/`--no-color`
automatically (`VALUE` one of `true/false/ansi/ansi-256/ansi-true`), taking
priority over the env vars. The flag is passed to `yuio.io.setup(color=)` as
given and `yuio.io.get_color_setting()` returns it (`ColorSupport | bool |
None`). `color_support` on `get_term_from_stream` / `MessageChannel.from_stream`
/ `get_tty` takes a level, `False`, `True` (forced: at least ANSI, raised to
what `TERM` describes, on any stream) or `None` (detect: the env vars above,
then `TERM`/`COLORTERM` **only on the controlling terminal**; another tty, a
pipe or a file gets no color). A terminal you build yourself is plain by
default; pass `color_support=yuio.io.get_color_setting()` to follow the
program. Output to a non-terminal is not wrapped; a terminal is measured (80 if
it cannot be). Pass `width=` on the channel to pin a width, or `width=None` to
disable wrapping.

`yuio.term.detect_ci() -> bool` scans known CI env vars. It is not a TTY test:
the tty flags on a `Term` stay plain device facts under CI, and yuio applies the
CI rule where it decides behavior. Call it yourself to gate behavior that should
differ under CI. Yuio uses it in five places:

- the default channels and the task display: `yuio.io._is_task_terminal` is
  false under CI, so messages bypass the display and progress doesn't animate;
- color detection short-circuits to `detect_ci_color_support()`, which reads
  only the vendor markers: true color for GitHub Actions, 3-bit for the other
  known vendors, none for a bare `CI`;
- terminal color-querying is suppressed (no OSC queries for the theme's
  standard colors);
- `Link` falls back to plain-text `msg [url]` even when the stream supports
  colors;
- it is one of the conditions in `yuio.io.interactive()`, so a CI run asks no
  questions and launches no editor, regardless of its streams
  (io-interaction.md).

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
`logging.Formatter` (opens `log[level=<level>]`, the level name in lower case,
and colorizes each field with `field[name=<field>]` inside it, so a rule such
as `"log[level=error] field[name=levelname]"` styles it; adds a
`%(colMessage)s` placeholder).

Records go through `yuio.io.stderr`, so they follow its terminal, width, theme
and pause rule: when stderr is the terminal that tasks are drawn on, a
`SuspendOutput` holds them; when it is a file or a pipe, it doesn't.

Set `App(setup_logging=False)` (or `main.setup_logging = False`) to skip this
wiring entirely — it also removes the `--verbose` flag — and install your own
`logging.Handler`; attach a `Filter` to a `yuio.io.Handler()` instance to
tag/annotate records from child loggers before they're formatted. The default
`Formatter.default_format` (`"%(asctime)s %(name)s %(levelname)s
%(colMessage)s"`) never references `record.tag` — pass a custom `fmt=` that
does. (This `record.tag` is a plain logging field, unrelated to `raw()`'s
`tag=` kwarg, which opens the scope `msg[tag=<name>]` instead.)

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
- `Theme.rules`, `tag=` → `msg[tag=<name>]` scopes, `yuio.theme.MARKER` —
  `theming.md`.
- `Color`/`ColorValue`/`ColorSupport`, `NO_WRAP_START`/`NO_WRAP_END` —
  `theming.md`.
- `LogTask`, `task.channel`, rolling log panes built on `MessageChannel`
  override hooks — `io-tasks.md`.
- `SuspendOutput`, its `stderr`/`stdout` bypass channels,
  `orig_stdout()`/`orig_stderr()` — `io-tasks.md`.
- `AppError`/`ParsingError` message formatting with `<c>` tags and backticks —
  `app-cli.md`.
