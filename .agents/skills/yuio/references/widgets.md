# Widgets (`yuio.widget`)

Low-level interactive console elements. `yuio.io.ask`/`Task` build on this module;
use it directly when you need a custom interactive element or want to run a
widget outside an `@app`-decorated command.

## The `Widget[T]` contract

```python
class Widget(abc.ABC, typing.Generic[T_co]):
    def layout(self, rc: RenderContext, /) -> tuple[int, int]: ...  # abstract
    def draw(self, rc: RenderContext, /) -> None: ...               # abstract
    def event(self, e: KeyboardEvent, /) -> Result[T_co] | None: ...
    def default_event_handler(self, e: KeyboardEvent, /) -> Result[T_co] | None: ...
    def run(self, term: yuio.term.Term, theme: yuio.theme.Theme, /) -> T_co: ...  # final
```

- `layout(rc)` returns `(min_height, max_height)` for the current frame size; must
  run before `draw(rc)` **every frame** — layout can change the widget's
  composition (visibility, nested widgets) between frames, and `draw` relies on
  state `layout` just computed.
- `draw(rc)` paints into `rc`; render dimensions are guaranteed between the
  `(min_height, max_height)` from the latest `layout` call.
- `event(e)` dispatches to methods registered via `@bind` (see below), falling
  back to `default_event_handler` if no binding matches. Override
  `default_event_handler`, not `event`, unless you need to bypass `@bind`
  dispatch entirely.
- Return `Result(value)` from an event handler to stop the widget and make
  `.run()` return `value`; return `None` to keep running.
- `Widget[Never]` (`typing.Never`) marks a widget that never stops on its own
  (`Line`, `Text`, `Grid`, `Empty` are all `Widget[Never]`); `Widget[None]` stops
  but returns nothing meaningful.
- `@bind`-decorated methods are collected once at class-definition time via
  `__init_subclass__` — bindings must be `@bind`-decorated methods on the class,
  not attached dynamically per-instance in `__init__`.
- `Ctrl+C` (raises `KeyboardInterrupt`), `Ctrl+L` (redraw), and `F1` (toggle help
  menu) are intercepted by `run()` before dispatch — they can't be overridden by
  a widget's own bindings.

`Result[T]` is `@dataclass(frozen=True, slots=True)` with one field, `value: T_co`.

### Standalone bootstrap

Every `examples/widgets/*.py` drives a widget the same way, outside any `@app`:

```python
term = yuio.io.stderr.term
theme = yuio.io.get_theme()
result = my_widget.run(term, theme)
```

## `RenderContext` — the drawing surface

`@typing.final` — don't subclass it; compose behavior via `frame()` and the
draw/write calls below instead. Constructed by `Widget.run()` and passed into
`layout`/`draw`.

- `.term`, `.theme` — read-only.
- `.spinner_state -> int` — ticks once per `Theme.spinner_update_rate_ms`.
- `.width` / `.height` — current frame's dimensions; `.canvas_width` /
  `.canvas_height` — full terminal dimensions.
- `set_pos(x, y, /)`, `move_pos(dx, dy, /)`, `new_line()`, `set_final_pos(x, y, /)`
  (where the real cursor lands after render; `Input` uses this).
- `set_color_path(path, /)` (theme lookup), `set_color(color, /)`, `reset_color()`.
- `write(text, /, *, max_width=None)` — single line; all whitespace/newlines in
  `text` collapse to spaces. `text` is `yuio.string.AnyString`.
- `write_text(lines, /, *, max_width=None)` — multiple lines (each via `write`),
  advancing one line and resetting `x` between entries; pass pre-wrapped lines
  (`ColorizedString.wrap(rc.width)`), not raw multi-line strings.
- `get_msg_decoration(name, /) -> str` — theme decoration lookup.
- `make_repr_context(*, multiline=None, highlighted=None, max_depth=None, width=None) -> yuio.string.ReprContext`
  — needed to colorize `Colorable` text inside `draw`/`layout` (`width` defaults
  to the current frame width).
- `frame(x, y, /, *, width=None, height=None)` — context manager; positions a
  nested drawing region with its own reset cursor/color, restored on exit. This
  is how you place/clip a nested widget without hand-computing offsets:

```python
class MyWidget(Widget):
    def __init__(self):
        self._nested = Text("a long paragraph that may wrap across lines")

    def layout(self, rc: RenderContext) -> tuple[int, int]:
        with rc.frame(4, 1, width=min(rc.width - 4, 15)):
            min_h, max_h = self._nested.layout(rc)
        return min_h + 1, max_h + 1  # +1 for our own heading line

    def draw(self, rc: RenderContext):
        rc.set_color_path("bold")
        rc.write("Small heading")
        with rc.frame(4, 1, width=min(rc.width - 4, 15)):
            self._nested.draw(rc)
```

Stacking multiple widgets vertically is simpler with `VerticalLayout` (below)
than with manual `frame()` calls.

## Key bindings and help

```python
def bind(
    key: Key | str,
    *,
    ctrl: bool = False,
    alt: bool = False,
    shift: bool = False,
    show_in_inline_help: bool = False,
    show_in_detailed_help: bool = True,
) -> _Binding
```

Stack multiple `@bind` on one method for aliases (e.g. arrow key + vi-style
letter):

```python
class ExampleWidget(yuio.widget.Widget[None]):
    @yuio.widget.bind(yuio.widget.Key.ARROW_UP)
    @yuio.widget.bind("k")
    def on_up(self):
        """move up"""
        ...

    @yuio.widget.bind(yuio.widget.Key.ESCAPE, show_in_inline_help=True)
    @yuio.widget.bind("q", show_in_inline_help=True)
    def on_escape(self):
        """close"""
        return yuio.widget.Result(None)
```

The handler's docstring becomes both its inline-help and detailed-help message
by default. Override with `@help`:

```python
def help(
    *, group: str = "Actions",
    inline_msg: str | None = None,
    long_msg: str | None = None,
    msg: str | None = None,  # shortcut: sets both inline_msg and long_msg
) -> _Help
```

`Key` members: `ENTER, ESCAPE, INSERT, DELETE, BACKSPACE, TAB, HOME, END,
PAGE_UP, PAGE_DOWN, ARROW_UP/DOWN/LEFT/RIGHT, F1`–`F12, PASTE`.
`KeyboardEvent(key: Key | str, ctrl=False, alt=False, shift=False, *,
paste_str: str | None = None)` — frozen dataclass; `paste_str` is
`compare=False`, so `e == KeyboardEvent(Key.PASTE)` matches regardless of the
pasted text (read `e.paste_str` separately for the content).

Customize the help menu/inline bar by overriding the `help_data` property
(`WidgetHelp`, `@dataclass(frozen=True, slots=True)` with `inline_help:
list[Action]` and `groups: dict[str, list[Action]]`):

```python
@property
def help_data(self) -> yuio.widget.WidgetHelp:
    return super().help_data.with_action(
        yuio.widget.Key.ARROW_UP, yuio.widget.Key.ARROW_DOWN,
        yuio.widget.Key.ARROW_LEFT, yuio.widget.Key.ARROW_RIGHT,
        inline_msg="navigate", prepend=True,
    )
```

`WidgetHelp.with_action(*bindings, group="Actions", msg=None, inline_msg=None,
long_msg=None, prepend=False, prepend_group=False) -> WidgetHelp` returns a new
instance (don't mutate `WidgetHelp` in place — it's used for layout caching).
Also `.merge(other)`, `.without_group(title)`, `.rename_group(title, new_title)`.
A composite widget that forwards to a sub-widget's bindings typically does
`super().help_data.merge(self._sub_widget.help_data)` (this is how `Choice`/
`Multiselect` expose their internal `Grid`'s navigation help).

## Stacking widgets: `VerticalLayout`

```python
VerticalLayout(*widgets: Widget[object])
```

Is itself a `Widget[T]`: `.append(widget, /)`, `.extend(widgets, /)`,
`layout(rc)`/`draw(rc)` stack the children top-to-bottom, distributing extra
height proportionally between each child's own `(min_height, max_height)`.
`VerticalLayout`'s own `event()` only forwards to a child if that child was
added through `VerticalLayoutBuilder` with `receive_events=True` — a plain
`VerticalLayout(*widgets)` never returns a `Result` from its own `event()`.

`VerticalLayout.builder()` returns a fresh `VerticalLayoutBuilder` (or construct
`VerticalLayoutBuilder()` directly):

```python
widget = (
    yuio.widget.VerticalLayout.builder()
    .add(yuio.widget.Line("Enter something:"))
    .add(yuio.widget.Input(), receive_events=True)
    .build()
)
result = widget.run(term, theme)
```

`.add(widget, /, *, receive_events=False)` returns a **new** builder (chain it);
only the last widget added with `receive_events=True` receives events.
`.build() -> VerticalLayout[T]`.

## Built-in widgets

- `Empty()` — zero-size `Widget[Never]`.
- `Line(text: yuio.string.Colorable, /)` — one line, `Widget[Never]`; `.text`
  get/set property.
- `Text(text: yuio.string.Colorable, /)` — wraps `text` across multiple lines,
  `Widget[Never]`; `.text` get/set.
- `Input(*, text="", pos=None, placeholder="", decoration_path="menu/input/decoration", allow_multiline=False, allow_special_characters=False)`
  — `Widget[str]`, all args keyword-only. `.text`, `.pos` (code-point offset)
  get/set; `.err_region: tuple[int, int] | None` get/set to highlight an error
  span. `Enter` accepts (returns `Result(text)`) unless `allow_multiline=True`,
  in which case `Enter` inserts a newline and `Alt+Enter`/`Ctrl+D` accept.
- `SecretInput(*, text="", pos=None, placeholder="", decoration_path="menu/input/decoration")`
  — `Input` subclass; renders every character as `*`, forces
  `allow_multiline=False`/`allow_special_characters=False`.
- `Option(value, display_text, *, display_text_prefix="", display_text_suffix="", comment=None, color_tag=None, selected=False)`
  — `@dataclass(slots=True)` (mutable, not frozen). **`value` is first,
  `display_text` second.** `Multiselect` mutates `.selected` in place as the
  user toggles items; pass `selected=True` up front to pre-select an option.
- `Grid(options: list[Option[T]], /, *, active_item_decoration_path=..., selected_item_decoration_path="", deselected_item_decoration_path="", default_index=0, min_rows=5)`
  — `Widget[Never]` navigation-only picker (arrows/Tab/PageUp/PageDown/Home/End
  move `.index`; no `Enter`/select binding of its own). Backs `Choice`,
  `Multiselect`, `InputWithCompletion`; use directly only when composing a
  custom picker. `.get_option() -> Option[T] | None`, `.set_options(options, /,
  default_index=0)`, `.get_options()`, `.has_options()`.
- `Choice(options: list[Option[T]], /, *, mapper=..., filter=None, default_index=0, search_bar_decoration_path=..., active_item_decoration_path=...)`
  — `Widget[T]`, single-select. `mapper` extracts filter text from an `Option`
  (default: `display_text` or `str(value)`); ignored if `filter` is given.
  `/` opens a type-to-filter search bar. `Enter`, `Alt+Enter`, `Ctrl+D`, and
  (outside search) `Space` all immediately select and return
  `Result(option.value)`.
- `Multiselect(options: list[Option[T]], /, *, mapper=..., filter=None, search_bar_decoration_path=..., active_item_decoration_path=..., selected_item_decoration_path=..., deselected_item_decoration_path=...)`
  — `Widget[list[T]]`. **`Enter`/`Space` toggle the highlighted option's
  `.selected`; only `Alt+Enter` or `Ctrl+D` accepts** and returns
  `Result([o.value for o in options if o.selected])`.
- `InputWithCompletion(completer: yuio.complete.Completer, /, *, placeholder="", decoration_path="menu/input/decoration", active_item_decoration_path=...)`
  — `Widget[str]`; `Tab` triggers `completer.complete(text, pos)` and shows a
  `Grid` of matches when there's more than one. Unlike `Input`, `.text` and
  `.pos` here are **read-only** properties forwarding to the internal `Input`
  (no setter); only `.err_region` is get/set. Building a `yuio.complete.Completer`
  is covered in app-cli.md's Completions section, not here.
- `Map(inner: Widget[U], fn: Callable[[U], T], /)` — wraps `inner`'s `Result`
  through `fn`; `Apply(inner: Widget[T], fn: Callable[[T], None], /)` — calls
  `fn` on `inner`'s result as a side effect, passing the value through
  unchanged. Both positional-only. **These are `yuio.widget.Map`/`Apply` —
  distinct from the identically-named `yuio.parse.Map`/`Apply` parser
  wrappers**; same names, different module, different purpose.

```python
options = [yuio.widget.Option(value=v, display_text=v) for v in ("A", "B", "C")]
result = yuio.widget.Choice(options).run(term, theme)
```

```python
options = [yuio.widget.Option(v, v) for v in consoles]
chosen = yuio.widget.Multiselect(options).run(term, theme)  # list[str]
```
