# Strings & formatting (`yuio.string`)

`yuio.string` defines the colorization/formatting value types; `yuio.io`
re-exports most of them for convenience. `yuio.string` imports `yuio.color`/
`yuio.term`/`yuio.theme` at module scope (inert data/detection layers, no I/O
on import) but has no I/O dependency at module scope — it only lazily imports
`yuio.io`/`yuio.hl` (and `yuio.doc`/`yuio.md`/`yuio.rst`) inside render
methods. This makes it the right module to import directly from a data/model
layer that composes user-facing messages (e.g. via `__rich_repr__` or
`yuio.string.Plural`/`JoinStr`) without pulling in the `yuio.io` print/
threading pipeline — actual rendering happens later, wherever the message is
printed.

## Re-export map

Re-exported into `yuio.io`: `Format`, `Repr`, `TypeRepr`, `JoinStr`,
`JoinRepr`, `And`, `Or`, `Plural`, `Ordinal`, `Stack`, `Link`, `Indent`,
`Wrap`, `WithBaseColor`, `InScope`, `Hr`, `Md`, `Rst`, `Hl`, `ColorizedString`.

**Not** re-exported into `yuio.io` — import from `yuio.string` directly:
`Printable`, `Colorable`, `ToColorable`, `colorize`, `strip_color_tags`,
`ReprContext`, `line_width`, `LinkMarker`, `NoWrapMarker`/`NO_WRAP_START`/
`NO_WRAP_END`, `Esc`, `RichReprResult`, the `*Protocol` classes.
`make_repr_context` is the inverse case: it is a method on a channel
(`yuio.io.stderr.make_repr_context()` builds a `ReprContext` from that
channel's terminal and theme), not a function in `yuio.string`. There is no
module-level `yuio.io.make_repr_context`.

## `Colorable` / rich-repr protocols

`Colorable = Printable | ColorizedStrProtocol | ColorizedReprProtocol |
RichReprProtocol | str | BaseException`. yuio print/format functions
(`yuio.io.info`/`warning`/`error`/etc.) actually accept `ToColorable =
Colorable | Template` — a `Colorable` or a t-string, formatted
via `Format`. Implement one of:

- `__rich_repr__(self) -> RichReprResult` — yield `(value,)`, `(name, value)`,
  or `(name, value, default)` tuples (default suppresses the field when
  equal); simplest option. `@yuio.string.repr_from_rich` generates `__repr__`
  from it.
- `__colorized_str__(self, ctx: ReprContext) -> ColorizedString` /
  `__colorized_repr__(self, ...)` — for advanced cases needing direct control
  over colors via `ctx.get_color(...)`/`ctx.repr(...)`.

```python
import yuio.string

@yuio.string.repr_from_rich
class Order:
    def __init__(self, items):
        self.items = items

    def __rich_repr__(self) -> yuio.string.RichReprResult:
        yield "items", self.items

repr(Order(["a", "b"]))  # -> "Order(items=['a', 'b'])"
```

Any other object can still be printed — yuio falls back to `__repr__`/
`__str__` — but to do so intentionally without a type checker complaining,
wrap it in `Printable` (a `NewType` over `object`, identity at runtime; used
internally e.g. by `parse.Secret` to re-wrap a sanitized error message).

## `ReprContext` and `colorize`

A `Colorable`'s render methods need a `ReprContext` — it carries
the terminal/theme, tracks recursion (`max_depth`, default `5`), and exposes
`.str(value, ...)`/`.repr(value, ...)` to render arbitrary values and
`.scope(*scopes, **attrs)`/`.get(slot)`/`.get_color(names)` to open scopes
and read the theme under them (theming.md, widgets.md). Don't call its
constructor, type checkers reject that. Get one from the channel you're
rendering for via `channel.make_repr_context()` (e.g.
`yuio.io.stderr.make_repr_context()`), inside a widget via
`rc.make_repr_context()`, which takes options (widgets.md), or build
a standalone one with a dummy (non-real) terminal via
`ReprContext.make_dummy(*, theme=None, is_unicode=True,
color_support=ColorSupport.NONE, palette=None)` (handy in
scripts/tests that only need `yuio.string`; `theme` is adapted with
`theme.for_term(term, palette)`, and without it the context reads an empty
theme). `colorize(template, /,
*args, ctx, default_color=None) -> ColorizedString` parses `<c ...>`
tags and backtick code spans in `template` (optionally `%`-formatting it with
`args`) — this is what `yuio.io.info`/`error`/etc. call under the hood.

## Lazy formatting helpers

All below subclass an internal `_StrBase` (`__str__` renders lazily via
`ReprContext.make_dummy()`, so it never touches the output layer and never uses
a destination's color support; to render for a destination, call
`channel.make_repr_context().str(value)`. The print-path render is
`__colorized_str__` — `__rich_repr__` only backs `repr()` via `@repr_from_rich`)
**except** `And`, `Or`, and `Ordinal`, which are plain callables/factories
that return an instance of such a class (`JoinStr`/`Plural`), not classes
themselves:

| Type | Signature | Renders |
|---|---|---|
| `Format` | `Format(msg, /, *args)` | `%`-formats `msg` (or a template-string), parsing color tags |
| `Repr` | `Repr(value, /, *, multiline=None, highlighted=None)` | `ctx.repr(value)` |
| `TypeRepr` | `TypeRepr(ty, /, *, highlighted=None)` | highlighted `annotationlib.type_repr(ty)`; a `str`/`ColorizedString` passed as `ty` is used verbatim |
| `JoinStr` | `JoinStr(collection, /, *, sep=", ", sep_two=None, sep_last=None, fallback="", color="code", limit=0, limit_msg=None)` | joins via `ctx.str`; classmethods `.and_(...)` / `.or_(...)`. `color` names open as scopes around each element (theme rules can restyle them by context); a `Color` is laid over the open scope's color; `None` adds nothing |
| `JoinRepr` | same params as `JoinStr` | joins via `ctx.repr`; `color` as for `JoinStr` |
| `And` / `Or` | `And(collection, /, *, fallback="", color="code", limit=0)` | `= JoinStr.and_` / `= JoinStr.or_` — callables, not classes; `color` as for `JoinStr` |
| `Plural` | `Plural(n, /, one="", other=None, *, key=None, **forms)` | `other` defaults to `one + "s"`; picks a form via `key(n)` (default: `"one"` if `n==1` else `"other"`) then `.format(n=n)` |
| `Ordinal` | `Ordinal(n, /)` | `Plural` preset for `1st`/`2nd`/`3rd`/`4th` — a function, not a class |
| `Stack` | `Stack(*args: Colorable)` | newline-joins colorables |
| `Link` | `Link(msg, /, *, url)`, classmethod `Link.from_path(msg, /, *, path)` | OSC-8 hyperlink; falls back to `msg [url]` text when the terminal lacks color support or under CI |
| `Indent` | `Indent(msg, /, *, indent="  ", continuation_indent=None)` | prepends `indent`/`continuation_indent` to lines |
| `Wrap` | `Wrap(msg, /, *, width=None, preserve_spaces=False, preserve_newlines=True, break_long_words=True, break_long_nowrap_words=False, overflow=False, indent="", continuation_indent=None)` | word-wraps `msg` |
| `WithBaseColor` | `WithBaseColor(msg, /, *, base_color)` | applies `base_color` underneath `msg`'s own colors (`base_color \| color`): names open as scopes around `msg` (theme rules can restyle them by context); a `Color` is laid over the open scope's color; `None` adds nothing |
| `InScope` | `InScope(msg, /, *scopes, **attrs)` | renders `msg` inside the scope `ctx.scope(*scopes, **attrs)` gives (widgets.md), so theme rules for that scope apply; draws no `MARKER` |
| `Hr` | `Hr(msg="", /, *, weight=1, overflow=True, width=None, **kwargs)` | horizontal ruler; `weight=0` prints no rule (just centered `msg`) |
| `Md` / `Rst` | `Md(md, /, *, width=None, dedent=True, allow_headings=True)` (`Rst(rst, ...)`) | renders Markdown/RST |
| `Hl` | `Hl(code, /, *args, syntax, dedent=True)` | syntax-highlights `code` (`syntax` is a required keyword) |

```python
n = 5
yuio.io.info("Loaded %s", yuio.string.Plural(n, "a sample", "{n} samples"))
# -> "Loaded 5 samples"
yuio.io.info("Available: %s", yuio.string.And(["foo", "bar", "baz"]))
# -> "Available: foo, bar, and baz"
```

## `ColorizedString` gotchas

`ColorizedString(*args: AnyString)` (mutable via `+=`/`.extend` plus typed
`append_str`/`append_colorized_str`, unlike `str`) wraps colors, no-wrap
markers, and link markers alongside text.
`.splitlines() -> list[ColorizedString]` matches `str.splitlines` (a single
trailing empty line from a final newline is dropped). Appending a plain `str`
inherits the current active
color/no-wrap state; appending another `ColorizedString` does not change (or
get changed by) the surrounding color state.

## Helpers

`line_width(s, /) -> int` measures terminal display width (wide-char aware;
used e.g. by `examples/widgets/vertical_layout.py` to size an input box).
`strip_color_tags(s) -> str` removes `<c ...>` tags and backtick markup from
a raw (unparsed) string without needing a `ReprContext` at all.

## See also

- Print-time behavior of these types (`info`/`raw`, `<c …>` tag syntax,
  `%`/t-string flags), and `md`/`rst`/`hl` — io-output.md.
- `Color`/`ColorValue`, and the scopes and rules `ReprContext.get_color`
  reads — theming.md.
- The type-hint→parser pipeline and module orientation — the SKILL.md
  Foundations section.
