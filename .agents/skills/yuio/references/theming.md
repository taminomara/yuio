# Themes & colors (`yuio.theme` + `yuio.color`)

Modules: `yuio.theme` (`Theme`/`BaseTheme`/`DefaultTheme`, color-path resolution,
message decorations) + `yuio.color` (`Color`, `ColorValue`, `ColorSupport`) +
`yuio.term` (`Lightness`, `TerminalPalette`, `query_terminal_palette` —
adaptive-theme inputs, not in `yuio.theme`/`yuio.color`). Covers customizing
colors/decorations, adapting to terminal background, and the low-level color
model consumed via `yuio.io` (`<c ...>` tags — see io-output.md for tag syntax
itself).

## Theme class hierarchy

`Theme` (root: color-path mechanics, empty `colors`/`msg_decorations_*`) →
`BaseTheme(Theme)` (defines the tags every `<c ...>` block can use: style aliases
`bold`/`b`, `dim`/`d`, `italic`/`i`, `underline`/`u`, `inverse`; named colors
`normal`, `muted`, `black`, `red`, `green`, `yellow`, `blue`, `magenta`, `cyan`,
`white`; semantic aliases `code`, `note`, `strong`, `em`, `path`, `flag`, `kbd`,
`gui`) → `DefaultTheme(BaseTheme)` (adds the full `msg/*`, `task/*`, `hl/*`,
`menu/*` color trees, all decorations, and adaptive light/dark logic). **Subclass
`DefaultTheme`** — subclassing `Theme`/`BaseTheme` directly means rebuilding
everything yuio itself prints with.

**Overriding `colors`/`msg_decorations_unicode`/`msg_decorations_ascii` in a
subclass only needs the deltas** — a metaclass merges each class's own dict
across the whole MRO (most-derived class wins per key), so the rest of
`DefaultTheme`'s ~275 color entries and ~75 decoration entries (74 ASCII, 75
Unicode — `menu/help/decoration` is unicode-only) stay intact:

```python
class Theme(yuio.theme.DefaultTheme):
    colors = {
        "accent_color": "red",
        "task/progressbar/done/start": "term/bright_yellow",
        "task/progressbar/done/end": "term/bright_red",
    }
```

## Color paths: syntax and resolution

A path is `loc/segments:ctx/segments` — `loc` (what's being colored, e.g.
`task/progressbar/done`) and `ctx` (its state/location, e.g. `running`) each
split on `/`; either half may be empty. A color at a path propagates to every
sub-path (setting `task/progressbar` colors `task/progressbar/done` too, unless
overridden more specifically).

A `colors` value is one of:
- a `yuio.color.Color` instance;
- another path string, resolved recursively (don't create cycles —
  `Theme.check()` raises `RecursiveThemeWarning` on them);
- several paths separated by whitespace, combined with `|` in order:

  ```python
  colors = {
      "heading_color": "bold",
      "error_color": "red",
      "tb/heading": "heading_color error_color",  # bold + red
  }
  ```
- a literal hex color: `"#RRGGBB"` (foreground) or `"bg#RRGGBB"` (background,
  case-insensitive `bg#` prefix) — resolved the same way whether it comes from a
  Python `colors` dict or a JSON theme file.

`Theme.get_color(paths: str, /) -> Color` looks up one or more space-separated
paths directly; `Theme.to_color(color_or_path: Color | str | None, /) -> Color`
accepts either a literal `Color`, a path string, or `None` (→ `Color.NONE`) —
useful when a custom widget/API takes "a color or a theme path" from the user.

Adding any key to `colors` makes it usable as an inline `<c key>` tag:

```python
class Theme(yuio.theme.DefaultTheme):
    colors = {"custom_tag": "bold magenta inverse"}

yuio.io.setup(theme=Theme())  # must be the active theme, see below
yuio.io.info("This is a <c custom_tag>custom color tag!</c>")
```

A second, message-level lever: `yuio.io.info`/`warning`/etc. take a `tag=`
kwarg (defaults to the function name, e.g. `"info"`) that colors the *whole*
message body via `msg/text:<tag>` and, if a decoration glyph is registered
under the bare `<tag>` key, colors that glyph via `msg/decoration:<tag>` (glyph
registration is separate — see below). Pass a custom `tag="mytag"` plus
matching `colors` entries in a `Theme` subclass to theme a whole
message/severity without wrapping it in `<c>` tags:

```python
yuio.io.info("Custom-colored message", tag="mytag")
```

A brand-new `tag` needs a decoration glyph, not just a color: `get_msg_decoration`
(`theme.py:976`) returns `""` for a key absent from `msg_decorations_unicode`/
`_ascii`, and `_get_indent` (`io.py:2789`) only renders a decoration when that
string is truthy. A `msg/decoration:<tag>` color entry alone tints nothing —
add a same-keyed entry to both `msg_decorations_unicode` and
`msg_decorations_ascii` first. (`info`/`warning`/`error`/`success`/`failure`
have no decoration glyph either by default — only tags like `question`,
`task`, `heading/1`, `list`, `quote`, `code` do; `heading/section` and
`heading/2`..`heading/6` are registered keys mapped to `""`, so they render
nothing.)

`msg/decoration:task` has no effect on task decorations: it resolves by
path-propagation to the `msg/decoration` base color (`secondary_color`) and
never touches task rendering. Task colors live under the separate `task/...`
tree instead — `task/decoration` (+
`task/decoration:running`/`:done`/`:error`), `task/heading`, `task/progress`,
`task/comment`, `task/log`, `task/progressbar/done` (+ `/start`, `/end`),
`task/progressbar/pending`.
For the *running*-task decoration (spinner) color — the title text is
`task/heading` — override `"task/decoration:running"`
(defaults to `accent_color`, foreground-only — overriding the base
`"task/decoration"` alone won't change it):

- `:running` overlays only the foreground onto the composed base color.
- Any `bg#...` background, `bold`, `underline`, etc. set on base
  `"task/decoration"` still apply while the task runs — `:running` doesn't
  touch them.

Instance-level `Theme.set_color(path: str, color: str | Color, /)` and
`Theme.set_msg_decoration_unicode`/`_ascii(name: str, msg_decoration: str, /)`
mutate a live theme after construction (both args positional-only, path/name
first). `_set_color_if_not_overridden(path, color, /)` and its
`_set_msg_decoration_*_if_not_overridden` siblings are the `__init__`/`for_term`
variants: they only set the value if no *subclass* already declared that path
explicitly, so a subclass's own `colors`/`msg_decorations_*` entries always win
over dynamically-computed defaults. `Theme.check()` (call from unit tests, not
at runtime — it's slow) **raises** `RecursiveThemeWarning` on recursive paths
(so a test calling it surfaces cycles as an exception, not just a warning) and
`warnings.warn`s (`ThemeWarning`) on empty keys/values.

## Applying a theme

```python
@yuio.app.app
def main(): ...

main.theme = Theme()        # an instance, never the class

# or, outside an App:
yuio.io.setup(theme=Theme())
```

`App.theme` / `yuio.io.setup(theme=)` accept `Theme | None` — an instance only;
a class or a constructor is a type error, and blows up at runtime. The instance
you pass is the *base* theme: yuio adapts it per destination through
`Theme.for_term` (see below) and hands the resulting copies to its channels, so
`yuio.io.get_theme()` returns the copy adapted for stderr, not the instance you
passed. Low-level entry point:
`yuio.theme.load() -> Theme` (no arguments): it builds a `DefaultTheme` and
overlays a theme from the `YUIO_THEME_PATH` JSON file if that env var is set —
inline source comments mark this JSON-based loading as beta, so don't build a
theme-authoring workflow around it yet. **Passing a `Theme` to `setup` skips
`load()` entirely**, which also skips any `YUIO_THEME_PATH` overlay.

## Decorations, spinner, progress bar

`Theme.msg_decorations_unicode` / `Theme.msg_decorations_ascii` map decoration
keys to literal strings; yuio picks the map by `term.is_unicode` automatically —
you only ever edit the two dicts, never branch on unicode support yourself. Keys
include `heading/1`..`heading/6`, `list`, `quote`, `code`, `task`, `task/log`
(LogTask's per-line pane prefix), `progress_bar/start_symbol`/`end_symbol`/
`done_symbol`/`pending_symbol`/`transition_pattern`, `spinner/pattern` (cycling
frame string) and `spinner/static_symbol` (the static glyph drawn in place of
the spinner for any non-`RUNNING` task, root or sub, in the live task tree —
`DONE`, `ERROR`, or `PENDING`), plus the `hr/*` and `menu/*` families.

Numeric/bool `Theme` class attributes (override directly, not through
`colors`): `progress_bar_width: int = 15` and `spinner_update_rate_ms: int = 200`
(how often the spinner frame advances). There is no `separate_headings`:
a heading is printed like any other message, and a theme file that sets it is
silently ignored.

```python
class Theme(yuio.theme.DefaultTheme):
    spinner_update_rate_ms = 100
    msg_decorations_unicode = {
        "progress_bar/done_symbol": "█",
        "progress_bar/pending_symbol": " ",
        "spinner/pattern": "|||/-\\",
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
`super().for_term(term, palette)` gives you one (`Theme.copy()` on its own does
too). `palette` is `None` whenever the destination didn't report colors, so
guard before use, then use `_set_color_if_not_overridden` so a subclass can
still force its own value:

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
        theme._set_color_if_not_overridden(
            "dark_magenta_bg", yuio.color.Color(back=dark_magenta)
        )
        return theme
```

`yuio.io` runs `for_term` when the theme, the color setting or the interactive
setting changes — inside `setup()`, or when `yuio.io.stderr`/`yuio.io.stdout`
first format a message if there was no `setup()` — and only for its own two
channels; a `MessageChannel` of your own never adapts. Only the terminal behind
stderr is asked for a palette, and only when the run is interactive
(`yuio.io.interactive()`: stderr and stdin are one terminal, outside CI, no
`--no-interactive`), so under `prog 2>log` or `prog <file` nothing is queried
and every `for_term` gets `None`.

`term/<name>` color paths (e.g. `term/bright_blue`, used above for progress-bar
gradients) mirror the same 18 `TerminalPalette` field names and default to
`Color.NONE`; `DefaultTheme` fills them in from the `palette` automatically, but
only when the terminal both supports true color and a palette was reported.

## The `Color` / `ColorValue` API

`ColorValue` (frozen/slots): `data: int | str | tuple[int, int, int]` — an `int`
0-7 is an ANSI palette index (actual RGB controlled by the user's terminal
theme, so `darken`/`lighten`/`match_luminosity` are no-ops on it and return
`self`); `9` is the terminal's default foreground/background rather than a
palette slot — `FORE_NORMAL`/`BACK_NORMAL` are literally `ColorValue(9)`
(`color.py:625,698`). A `tuple` is true-color RGB, a `str` is a raw SGR
parameter fragment inserted verbatim. `ColorValue.from_rgb(r, g, b, /)`,
`.from_hex(h, /)`, `.to_hex() -> str | None`,
`.to_rgb() -> tuple[int, int, int] | None`.

`Color` (frozen/slots): `fore`/`back: ColorValue | None`, plus
`bold`/`dim`/`italic`/`underline`/`inverse`/`blink: bool | None`. `a | b`/`a |=
b` overlay `b`'s non-`None` fields onto `a` (last-one-wins composition — this is
how theme color-path combination works under the hood).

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
progress-bar gradients render, one call per cell:

```python
done_color = yuio.color.Color.lerp(
    theme.get_color("task/progressbar/done/start"),
    theme.get_color("task/progressbar/done/end"),
)
rc.set_color(done_color(i / (total_width - 1)))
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
