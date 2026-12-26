# Themes & colors (`yuio.theme` + `yuio.color`)

Modules: `yuio.theme` (`Theme`/`BaseTheme`/`DefaultTheme`, scopes, rules and
slots) + `yuio.color` (`Color`, `ColorValue`, `ColorSupport`) + `yuio.term`
(`Lightness`, `TerminalPalette`, `query_terminal_palette` — adaptive-theme
inputs, not in `yuio.theme`/`yuio.color`). Covers customizing colors, rules and
slots, adapting to the terminal background, and the low-level color model behind
`yuio.io`'s `<c ...>` tags (tag syntax is in io-output.md). The `yuio.theme`
module docs list every scope yuio opens ("Built-in scopes") and every slot it
reads ("Built-in slots"); look a place up there before writing a rule for it.

## Theme class hierarchy

`Theme` (root: empty `colors` and `rules`) → `BaseTheme(Theme)` (the colors
every `<c ...>` tag can use: style aliases `bold`/`b`, `dim`/`d`, `italic`/`i`,
`underline`/`u`, `inverse`, and `regular`, which turns off the font styles of
the enclosing scope; named colors `normal`, `muted`, `black`, `red`, `green`,
`yellow`, `blue`, `magenta`, `cyan`, `white`; semantic aliases `code`, `note`,
`strong`, `em`, `path`, `flag`, `kbd`, `gui`) → `DefaultTheme(BaseTheme)` (the
main colors such as `accent_color`, the `term_<name>` colors, the rules that
style everything yuio prints, and adaptive light/dark logic). **Subclass
`DefaultTheme`** — subclassing `Theme`/`BaseTheme` directly means writing rules
for everything yuio prints.

**A subclass writes only the deltas.** `colors` and `rules` read on a class
give only the table that class wrote; a theme combines the tables of its MRO,
base first. A color a derived class writes replaces a base's color of the same
name, and a class's rules are written after those of its bases. A rule with
the selector of a `DefaultTheme` rule ties with it on conditions and ranks
higher: its slot values win, and its color is laid over the base rule's:

```python
class Theme(yuio.theme.DefaultTheme):
    colors = {"accent_color": "red"}
    rules = {
        "task > bar > done": yuio.theme.GRADIENT("term_bright_yellow", "term_bright_red"),
    }
```

## Colors

`colors` maps a color name to color text or a `yuio.color.Color`. A name is
lowercase: a letter, then letters, digits, `-` or `_`. Color text is color
names and color codes — `#rrggbb` for a foreground, `bg#rrggbb` (lowercase
`bg`) for a background — separated by spaces, each laid over the ones before:

```python
colors = {
    "heading_color": "bold",
    "error_color": "red",
    "error_heading_color": "heading_color error_color",  # bold + red
}
```

A key that is not a name, or text with a word that is neither a name nor a
code, raises `yuio.theme.ThemeError` when the class is created, naming the
class, the table and the key. A name the theme doesn't define adds nothing.

Every color name works as an inline `<c name>` tag and as a scope name: a scope
named like a color takes that color, ranked below every rule written with a
condition. So adding a key to `colors` gives you a tag:

```python
class Theme(yuio.theme.DefaultTheme):
    colors = {"custom_tag": "bold magenta inverse"}

yuio.io.setup(theme=Theme())  # must be the active theme, see below
yuio.io.info("This is a <c custom_tag>custom color tag!</c>")
```

`Theme.set_color(name: str, color: str | Color, /)` sets a color on a theme
object as if it were written in `colors` (where it ranks: see "Adaptive
theming"). `Theme.resolve_color(color: str, /) -> Color` reads color text on a
theme, and raises `ThemeError` for a word that is neither a name nor a code. To
read the color of a place, ask a context: `ctx.get_color("names")` is the color
of those scopes inside the open one, and `ctx.get(yuio.theme.COLOR)` the open
scope's own. `ctx.scope("name")` gives the scope itself, to read any slot on or
to open with `with` (widgets.md). `yuio.string.InScope(msg, "row", status="failed")`
opens a scope around one value of a message, and `yuio.widget.InScope` around a
widget.

If color names refer to each other in a loop, the name that closes the loop
adds nothing, and the theme warns with `RecursiveThemeWarning` when it is
first used.
`Theme.check()` resolves every color (call it from unit tests) and raises
`ThemeError` for the first loop, naming its colors in order
(`a -> b -> c -> a`); it never warns. To check what a `for_term` sets, check
the theme it returns.

## Rules: selectors, ranking, stacking

Everything yuio draws opens *scopes*: a name with optional attributes, such as
`msg[tag=warning]`, `task[status=running]` or `hl[syntax=py]`. The scopes open
at one moment form a chain, outermost first. `rules` maps a selector to what
the scopes it matches get: color text, a `Color`, a slot value (below), or a
list of them. Color text and a `Color` stand for `COLOR(...)`; in a list, all of
them stand for one call, which lays them over each other in order, unless a
written-out `COLOR(...)` splits them. If a list sets a slot twice, the last value
wins, and the theme warns with `ThemeWarning`.

- A selector is parts separated by spaces ("anywhere inside") or by `>`
  ("directly inside"); the last part matches the innermost scope. A part is a
  name, or `*` for any scope, followed by attribute tests `[attr=value]`. An
  attribute name is `[a-z][a-z0-9_]*`, and a test value `[A-Za-z0-9_:-]+`; a
  scope whose attribute value has other characters, such as the syntax `c++`,
  still opens, but no test matches it.
- **Ranking:** each name and each attribute test is a condition. A rule with
  more conditions ranks higher; among rules with as many, the one written later
  does, and a class's rules are written after those of its bases.
- **Stacking:** a scope's color is the colors of every matching rule laid over
  each other, lowest rank first, over the color of the enclosing scope. A rule
  sets only what it changes, and `regular` turns off the font styles it would
  otherwise inherit. A slot reads the value of the highest-ranked rule that
  sets it. The Unicode and the ASCII text of a slot fall back separately:
  `MARKER("● ")` keeps the ASCII text of the rule below it, and
  `MARKER(None, ascii="* ")` changes the ASCII text alone.

`DefaultTheme` writes most rules for a block's parts with `>`, such as
`task > marker`, so they don't reach a message rendered inside the block, like
one in a `LogTask` pane. To beat such a rule, copy its selector.

```python
class Theme(yuio.theme.DefaultTheme):
    rules = {
        # Ties with DefaultTheme's rule and is written later: warnings turn
        # from yellow to magenta.
        "msg[tag=warning]": "magenta",
        # Laid over DefaultTheme's bold accent color: adds an underline.
        "heading[level=1]": "underline",
        # More conditions than DefaultTheme's `admonition title`.
        "admonition[kind=note] > title": "magenta",
    }
```

`Theme.add_rule(selector: str, value, /)` adds a rule to a theme object,
ranked as `set_color` ranks a color. A malformed selector or value raises
`ThemeError` when the class is created, or from `add_rule`.

## Messages and custom tags

`yuio.io.info`/`warning`/etc. take a `tag=` kwarg (defaults to the function
name, e.g. `"info"`), and the message renders inside the scope
`msg[tag=<tag>]`; `yuio.io.heading` opens `heading[level=…]` instead. The
scope's color is the *whole* message body's, and its `yuio.theme.MARKER`, drawn
in the color of the `marker` scope inside it, is the glyph before the first line
(the following lines get as many spaces). Pass a custom `tag="mytag"` and give
it a rule to theme a whole message/severity without wrapping it in `<c>` tags;
the marker is a `MARKER` value in that rule:

```python
class Theme(yuio.theme.DefaultTheme):
    rules = {
        "msg[tag=mytag]": ["bold magenta", yuio.theme.MARKER("* ")],
        "msg[tag=mytag] > marker": "cyan",
    }

yuio.io.info("Custom-colored message", tag="mytag")
```

A tag is an attribute value, so a selector can test only one made of
`[A-Za-z0-9_:-]`; any other tag, such as `error/fatal`, still opens `msg` but
takes only the rules for a bare `msg`. (`info`/`warning`/`error`/`success`/
`failure` have no marker by default; `heading[level=1]` and `question` do.) A
custom channel's `_get_indent(ctx)` returns only the channel's own prefix;
`raw()` adds the message's marker after it.

## Tasks

A task draws inside `task[status=…]` (`pending`, `running`, `done` or `error`),
which colors its title. Its parts are scopes directly inside it: `marker` (the
spinner or the static glyph), `sep`, `progress`, `aside` (the comment), and
`bar` with `done` and `pending`. A `LogTask`'s `pane`, and `more`, the row that
counts hidden tasks in any task tree, sit inside a `task` with no `status` (see
io-tasks.md), so a rule for them can't test the status: write `task > pane` and
`task > more`.
`DefaultTheme`'s rules for task parts use `>`, so write yours the same way:
`"task[status=running] > marker": "cyan"` colors the running spinner.

## Applying a theme

```python
@yuio.app.app
def main(): ...

main.theme = Theme()        # an instance, never the class

# or, outside an App:
yuio.io.setup(theme=Theme())
```

`App.theme` / `yuio.io.setup(theme=)` accept `Theme | None` — an instance only;
a class or a constructor is a type error and fails at runtime. The instance
you pass is the *base* theme: yuio adapts it per destination through
`Theme.for_term` (see below) and hands the resulting copies to its channels, so
`yuio.io.get_theme()` returns the copy adapted for stderr, not the instance you
passed. The low-level entry point is
`yuio.theme.load() -> Theme` (no arguments): it builds a `DefaultTheme` and
applies the JSON theme file at `YUIO_THEME_PATH` if that env var is set.
Source comments mark this JSON loading as beta; don't build a theme-authoring
workflow on it. **Passing a `Theme` to `setup` skips
`load()` entirely**, which also skips any `YUIO_THEME_PATH` file.

A theme file holds `include` (other files, applied first),
`progress_bar_width`, `spinner_update_rate_ms` and `colors`. It sets colors by
name with `set_color`, so they replace what the theme's classes and their
`for_term` set; it can't hold rules or slots. An entry that is not a color
name with color text is skipped with a `ThemeWarning`, and any other key, such
as `separate_headings`, is ignored.

## Slots: markers, spinner, progress bar

Decorations are slots that rules set: call a slot to make a rule value, alone
or in a list with color text, such as
`"task > pane": ["blue dim", yuio.theme.MARKER("▎ ")]`. Every slot call but
`COLOR`'s and `GRADIENT`'s takes `ascii=`, the form a terminal without Unicode
reads; without it, such a terminal reads the value if it is plain ASCII and the
next-ranked rule's value (usually `DefaultTheme`'s) otherwise — never branch on
unicode support yourself: a component reads the right form with `ctx.get(slot)`.
The slots and the scopes they are read in:

- `MARKER`, the glyph before a block, read in the block's scope:
  `msg[tag=…]`, `heading[level=…]` (`heading` in command-line help),
  `question`, a task printed as text (`task[status=…]`), each line of a
  `LogTask` pane (`task pane`), a document's `item`, `quote`, `codeblock` and
  admonition `title`/`body`, and the widgets' `input`, `option[active=yes]`
  and `help-menu`. It draws in the color of the `marker` scope inside the
  block, so color it with a `… > marker` rule.
- `SPINNER`, the frames of a running task's spinner (a string gives one frame
  per character), read in `task[status=running]`; `SPINNER_STATIC`, the cell
  drawn in its place by any task that isn't running (`DONE`, `ERROR` or
  `PENDING`, root or sub, in the live task tree), read in `task[status=…]`.
  Both draw in the color of `marker` inside the task.
- `BAR_START`/`BAR_END` (text), `BAR_DONE`/`BAR_PENDING` (one cell each) and
  `BAR_TRANSITION` (one-cell frames for the cell between the done and pending
  parts, most filled first), read in `task > bar`.
- `GRADIENT(start, end)`, colors laid over the cells of `task > bar > done`
  and `task > bar > pending`, shading from `start` at the bar's first cell to
  `end` at its last; each end is color text, such as `"term_bright_yellow"`,
  or a `Color`.
- `CHECK_MARK` in `option[selected=yes]`/`option[selected=no]`, `KEY_LABEL` in
  `kbd[key=…]`, `SEPARATOR` in `role[name=menuselection]`, `BREAK` in a
  document's `break`, a ruler's parts `RULER(...)` in `hr[weight=…]`, and
  `OVERFLOW`, the mark for cut text, in any scope (`DefaultTheme` sets it on
  `*`).

Numeric/bool `Theme` class attributes (override directly, not through
`colors` or `rules`): `progress_bar_width: int = 15` and
`spinner_update_rate_ms: int = 200` (how often the spinner frame advances).
There is no `separate_headings`: a heading is printed like any other message,
and a theme file that sets it is silently ignored.

```python
class Theme(yuio.theme.DefaultTheme):
    spinner_update_rate_ms = 100
    rules = {
        "task > bar": [yuio.theme.BAR_DONE("█"), yuio.theme.BAR_PENDING(" ")],
        "task[status=running]": yuio.theme.SPINNER("|||/-\\"),
    }
```

## Adaptive theming (light/dark terminals)

`darken(amount: float, /)`, `lighten(amount: float, /)`, and
`match_luminosity(other: ColorValue, /)` are methods of **`ColorValue`**
(`yuio.color`), not `Color` — among these transforms, `Color` has only `lerp`;
`Color.darken` raises `AttributeError`. `amount` is clamped to `[0, 1]`.

`yuio.term.TerminalPalette` (frozen/slots dataclass) carries the colors
a terminal reports: `background`, `foreground`, and `black`/`bright_black`
through `white`/`bright_white` (all `ColorValue`), plus `lightness: Lightness`.
`yuio.term.Lightness` members: `UNKNOWN` (first; the default/failure branch —
most terminals never report background color, so always handle it), `DARK`,
`LIGHT`. `yuio.term.query_terminal_palette(term, /) -> TerminalPalette | None`
asks a terminal over OSC queries; it is not cached and errors propagate, so call
it once and keep the answer. A palette is never an attribute of `Term`.

`Theme.for_term(self, term: Term, palette: TerminalPalette | None, /) -> Self`
is where adaptive colors get computed. It must return a copy, never `self`:
`super().for_term(term, palette)` gives you one (`copy.copy(self)` does too).
`palette` is `None` whenever the destination didn't report colors, so
guard before use, then call `set_color` on the copy. A color set from
`__init__` or `for_term` counts as written right after the `colors` of the
class whose method is running, so a subclass that writes the same name in its
own `colors` still wins; a color set from anywhere else, as `load()` does for a
theme file, replaces the colors of every class:

```python
class Theme(yuio.theme.DefaultTheme):
    def for_term(self, term, palette, /):
        theme = super().for_term(term, palette)
        if palette is None:
            return theme
        background = palette.background
        magenta = palette.magenta
        match palette.lightness:
            case yuio.term.Lightness.LIGHT:
                dark_magenta = magenta.match_luminosity(background.darken(0.2))
            case yuio.term.Lightness.DARK:
                dark_magenta = magenta.match_luminosity(background.lighten(0.2))
            case _:
                dark_magenta = magenta.match_luminosity(background)
        theme.set_color("dark_magenta_bg", yuio.color.Color(back=dark_magenta))
        return theme
```

`yuio.io` runs `for_term` when the theme, the color setting or the interactive
setting changes. That happens inside `setup()`, or when `yuio.io.stderr`/
`yuio.io.stdout` first format a message if there was no `setup()`. It runs only
for those two channels; a `MessageChannel` of your own never adapts. Only the
terminal behind stderr is asked for a palette, and only when the run is
interactive (`yuio.io.interactive()`: stderr and stdin are one terminal, outside
CI, no `--no-interactive`). Under `prog 2>log` or `prog <file` nothing is
queried and every `for_term` gets `None`.

`DefaultTheme`'s `term_<name>` colors (e.g. `term_bright_blue`, which its
progress-bar `GRADIENT` uses) mirror the same 18 `TerminalPalette` field names
and set no color by default; `DefaultTheme.for_term` sets them from the
`palette`, but only when the terminal both supports true color and a palette
was reported.

## The `Color` / `ColorValue` API

`ColorValue` (frozen/slots): `data: int | str | tuple[int, int, int]` — an `int`
0-7 is an ANSI palette index (actual RGB controlled by the user's terminal
theme, so `darken`/`lighten`/`match_luminosity` are no-ops on it and return
`self`); `9` is the terminal's default foreground/background rather than a
palette slot — `FORE_NORMAL`/`BACK_NORMAL` are literally `ColorValue(9)`.
A `tuple` is true-color RGB, a `str` is a raw SGR
parameter fragment inserted verbatim. `ColorValue.from_rgb(r, g, b, /)`,
`.from_hex(h, /)`, `.to_hex() -> str | None`,
`.to_rgb() -> tuple[int, int, int] | None`.

`Color` (frozen/slots): `fore`/`back: ColorValue | None`, plus
`bold`/`dim`/`italic`/`underline`/`inverse`/`blink: bool | None`. `a | b`/`a |=
b` overlay `b`'s non-`None` fields onto `a` (last-one-wins composition — this is
how a theme stacks colors).

```python
Color.fore_from_rgb(r: int, g: int, b: int, **kwargs) -> Color
Color.fore_from_hex(h: str, **kwargs) -> Color
Color.back_from_rgb(r: int, g: int, b: int, **kwargs) -> Color
Color.back_from_hex(h: str, **kwargs) -> Color
```

`**kwargs` forward straight into the `Color(...)` constructor for extra style
flags, e.g. `Color.fore_from_hex("#A01E9C", bold=True)`.

`ColorValue.lerp(*colors: ColorValue) -> Callable[[float], ColorValue]` and
`Color.lerp(*colors: Color) -> Callable[[float], Color]` are `@staticmethod`,
variadic, and build a `0..1` gradient interpolator (`lerp(0)` is `colors[0]`,
`lerp(1)` is `colors[-1]`; raises `ValueError` on zero colors) — this is how
progress-bar gradients render, one call per cell, from the `GRADIENT` the
theme gives the open scope:

```python
with rc.scope("task", "bar", "done"):
    done_color = yuio.color.Color.lerp(*rc.get(yuio.theme.GRADIENT))
    for i in range(done_width):
        rc.write(done_symbol, color=done_color(i / (total_width - 1)))
```

Both degrade to always returning `colors[0]` when inputs aren't true-RGB —
`ColorValue.lerp` if any `.data` isn't a `tuple`; `Color.lerp` checks `fore`
and `back` independently, so it can interpolate `fore` across a gradient while
`back` stays fixed to `colors[0]`'s (or vice versa).

Style constants: `Color.STYLE_BOLD/DIM/ITALIC/UNDERLINE/INVERSE/BLINK/NORMAL`.
Palette constants: `Color.FORE_NORMAL`, `FORE_NORMAL_DIM` (bright-black
alternative that plays nicer with arbitrary color schemes — prefer it over
`FORE_BLACK`), `FORE_BLACK/RED/GREEN/YELLOW/BLUE/MAGENTA/CYAN/WHITE`, plus
`BACK_NORMAL` and `BACK_BLACK/RED/GREEN/YELLOW/BLUE/MAGENTA/CYAN/WHITE` (no
`BACK_NORMAL_DIM`). `Color.NONE` is the all-`None` identity value for `|`.

`as_code(self, color_support: ColorSupport) -> str` **requires** the
`color_support` argument (not zero-arg) — it needs to know the terminal's
capability to pick true-color vs 256-color vs 8-color SGR codes:

```python
code = my_color.as_code(yuio.color.ColorSupport.ANSI_256)
```

`ColorSupport(enum.IntEnum)`: `NONE=0 < ANSI=1 < ANSI_256=2 < ANSI_TRUE=3` —
orderable, so `term.color_support >= ColorSupport.ANSI_256` works.

## See also

- `<c ...>` tag syntax, escaping, printf/t-string color flags; `FORCE_COLOR`/
  `NO_COLOR`/`FORCE_NO_COLOR`, `--color`, `detect_ci()` — io-output.md.
- `Task.progress`, spinner rendering during a live task, `LogTask`'s pane —
  io-tasks.md.
- `RenderContext`, custom `Widget` drawing with theme colors — widgets.md.
