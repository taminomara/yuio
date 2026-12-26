# Feature Implementation Plan: Theme Scopes and Selectors

This plan replaces colour paths and decoration keys in `yuio.theme` with scopes, selectors and typed slots. It moves
every component onto them one module family at a time. It captures today's look and a performance baseline on `main`
first, then lands the new engine with no visible change. It migrates each module behind a temporary bridge that reads
old paths and new names side by side, and deletes the paths in the last unit. The public API and the resolver are pinned
below in concrete form. The one input still owed before rendering code changes is the entry-by-entry record of today's
look, and the second work unit produces it.

## Outcome

When this plan is done, a theme is two tables: named colours, and rules keyed by selectors that set colour and
decorations together. Rendering code opens scopes and reads slots through its context, so a theme can restyle anything
in one context and leave it alone everywhere else. The help bar stops stripping a description's colours, and a generic
widget is told what it is by one scope instead of a symbol key and a colour key. Colour paths, the decoration tables and
every parameter that took a path are gone, and the default theme draws exactly what it draws today.

The change serves theme authors, component authors inside and outside Yuio, application authors, and end users who
point a tool at a theme file. It is also no slower: none of six benchmark workloads runs slower than on `main` beyond
noise, and importing `yuio.theme` costs at most 1 ms more
([D-16](artifacts/implementation-decision-log.md#d-16-efficient-means-no-workload-slower-than-main)).

## User Stories

Each story restates behaviour the specification already commits to.

- **US-1:** As a theme author, I want to restyle something only where it sits inside something else, so that changing
  one context leaves every other place alone.
  - Specification: Outcome, [spec D5](artifacts/decision-log.md#d5-the-selector-language-has-five-forms),
    [spec D22](artifacts/decision-log.md#d22-the-help-bar-is-muted-by-a-rule-in-the-default-theme).
- **US-2:** As a theme author, I want one rules table that sets colours and decorations, with every mistake rejected
  where I write it, so that a bad value never reaches the screen.
  - Specification: [spec D26](artifacts/decision-log.md#d26-a-slot-is-a-typed-property-that-rules-set-on-scopes),
    [spec D30](artifacts/decision-log.md#d30-colour-is-a-slot-and-one-rules-table-holds-every-declaration),
    [spec D32](artifacts/decision-log.md#d32-a-theme-mistake-fails-at-definition-and-a-problem-during-output-warns).
- **US-3:** As a component author, I want to open scopes, read typed slots and name a colour where I draw, so that a
  theme can restyle my component by context without my inventing paths.
  - Specification: [spec D12](artifacts/decision-log.md#d12-rendering-code-opens-scopes-and-reads-slots),
    [spec D14](artifacts/decision-log.md#d14-highlighters-render-inside-the-chain-of-their-caller),
    [spec D38](artifacts/decision-log.md#d38-the-drawing-context-keeps-no-current-colour).
- **US-4:** As a component author who keeps rendered text, I want a key that changes when the chain or the space
  changes, so that kept text is built again when its state changes.
  - Specification: [spec D40](artifacts/decision-log.md#d40-a-context-gives-a-key-for-kept-text).
- **US-5:** As an application author, I want my colour tags, colour names and widget scopes to open scopes, so that a
  theme can restyle what I print by where it appears.
  - Specification: [spec D8](artifacts/decision-log.md#d8-inline-tags-and-colour-names-open-scopes),
    [spec D27](artifacts/decision-log.md#d27-a-generic-widget-is-told-what-it-is-by-a-scope),
    [spec D29](artifacts/decision-log.md#d29-scopes-written-as-strings-hold-names-only).
- **US-6:** As an application author, I want the default look unchanged, so that upgrading changes how output is
  addressed and not how it looks.
  - Specification: [spec D19](artifacts/decision-log.md#d19-the-default-look-does-not-change).
- **US-7:** As an end user, I want a theme file's colours applied and a bad entry skipped with a warning, so that a tool
  starts whether or not the file is sound.
  - Specification: "A theme loaded from a file",
    [spec D36](artifacts/decision-log.md#d36-a-theme-file-sets-colours-only).

## Constraints and Boundaries

- **Driving constraint:** The next major version may break things freely, in the maintainer's words "replace, v3 can
  break things freely". Work item U-19 has two live symptoms: the help bar strips a description's colours, and generic
  widgets take a symbol key and a separate colour key. The maintainer asked this plan to focus on "clear APIs and
  efficient scope resolution".
- **Recorded boundary:** [artifacts/scope-boundary.md](artifacts/scope-boundary.md). U-19, widened by the maintainer to
  replace colour paths with scopes and selectors and to bring decoration symbols into the same system. No exclusions
  were stated.
- **Out of scope:** The specification's Out of Scope list stands. There is no changed default look, no handling of
  version 2 themes, no restyling of text after it is built, no theme-controlled placement, no value that points at a
  rule, no rule or decoration from a theme file, and no move of the theme file loader (work item U-15). The two unmerged
  branches, `feat/string-table-colorable` and `feat/io-devices-and-channels`, land after this work and get no
  coordination units
  ([D-17](artifacts/implementation-decision-log.md#d-17-the-plan-targets-main-and-the-two-open-branches-land-after)).
- **Watch after ship:** Chains whose attributes carry run-time data, such as arbitrary log fields or key names, can fill
  a node past its cap of 256 children. Those chains stay correct but miss the cache on every read. Several entries under
  Deferred (YAGNI) reopen on a measurement of exactly that kind.

## Implementation Approach

Everything new goes into `yuio/theme.py`, and every module that draws is rewired to it. The subsections below pin each
form that two or more components agree on: the public API, the grammars, the slot kinds, the two contexts, the drawing
contract, the placement rule, the highlighter hook, the resolver, the loop rule, the thread contract, the record and the
performance bar.

### How the pieces fit together

A few terms recur. A *scope* is a named region that rendering code opens around its work, with optional attributes such
as a message's tag. The *chain* is the list of scopes open at one moment, outermost first. A *selector* is the pattern a
rule uses to match a chain. A *slot* is a typed property, such as a marker glyph, that rules set and components read.

A theme holds two tables and parses both when its class is created, so a mistake fails where it is written
([D-1](artifacts/implementation-decision-log.md#d-1-a-theme-declares-two-tables-and-compiles-itself-lazily)). The first
time anything reads the theme, it compiles. It merges the colours, indexes the rules by the last name of their selector,
and starts a tree whose *nodes* each stand for one chain it has seen
([D-9](artifacts/implementation-decision-log.md#d-9-chains-resolve-through-a-rule-index-and-a-tree-of-seen-chains)).

Each rendering context holds a pointer to one node. Opening a scope moves the pointer to a child node, creating it the
first time. Closing the scope puts the saved pointer back
([D-4](artifacts/implementation-decision-log.md#d-4-both-contexts-inherit-one-private-base-that-carries-the-chain),
[D-12](artifacts/implementation-decision-log.md#d-12-a-scope-guard-restores-its-node-unconditionally)). A node remembers
the rules that matched it and the values they gave, so the second visit to a chain costs a dictionary lookup.

Built text stays a flat list of finished colours, as today. When text is placed somewhere, the *colour of the place* is
laid under it and fills only what the text left unset
([D-6](artifacts/implementation-decision-log.md#d-6-rendered-and-placed-text-is-laid-over-the-colour-of-its-place)).

### The theme's public API

A theme author writes two class tables and may change a theme in code before handing it to Yuio. Reading a colour by
name gets a method of its own, `resolve_color`, so the old `get_color` on a theme cannot silently change meaning: 21
call sites use it today, and removing the name makes the type checkers flag each one
([D-1](artifacts/implementation-decision-log.md#d-1-a-theme-declares-two-tables-and-compiles-itself-lazily)).

```python
# yuio/theme.py
_Declaration = str | Color | SlotValue   # a plain string or a Color is shorthand for the colour slot

class ThemeError(ValueError): ...

class Theme(metaclass=_ThemeMeta):
    colors: ClassVar[Mapping[str, str | Color]]
    rules: ClassVar[Mapping[str, _Declaration | Sequence[_Declaration]]]
    progress_bar_width: int = 15                 # numeric settings stay attributes
    spinner_update_rate_ms: int = 200

    def set_color(self, name: str, color: str | Color, /) -> None: ...
    def add_rule(self, selector: str, value: _Declaration | Sequence[_Declaration], /) -> None: ...
    def resolve_color(self, color: str, /) -> Color: ...      # read a colour by name
    def for_term(self, term: Term, palette: TerminalPalette | None, /) -> Self: ...
    def __copy__(self) -> Self: ...
    def check(self) -> None: ...                 # raises ThemeError naming the loop in order
```

How the theme behaves:

- When a class is created, it reads `colors` and `rules` from its own namespace only. It parses every name, colour
  text, selector and rule value into that class's *block* (everything one theme class contributes, in order), and
  replaces each table with a read-only mapping.
- A class whose tables hold a mistake raises `ThemeError` and does not exist afterwards. The error names the class, the
  table, the key and the fault.
  - Example of the location an error names: `MyTheme.rules['help-bar >']`.
- `set_color` and `add_rule` validate, append to the block of the theme class that is running, or to an outside block
  when none is, and drop the *compiled state* (the merged colours, the rule index and the tree of chains).
- Blocks are compiled in the order of the class's linearised ancestry, base first. Each class contributes its table
  block and then its additions, and the outside block comes last. This gives every ordering row of the specification's
  "What later means" with no "set only if not overridden" operation.
- A copy takes the additions and starts with no compiled state and a loop-warning latch of its own.
- `check()` resolves every colour with loop detection on. It raises `ThemeError` listing a loop's names in order, and
  returns `None` otherwise.
- `ThemeWarning` and `RecursiveThemeWarning` stay as they are.

What goes, everywhere:

- On `Theme`: `get_color`, `to_color`, `get_msg_decoration`, `_set_color_if_not_overridden`, the four decoration setters
  and the two decoration tables.
- On `ReprContext`: `to_color` and `get_msg_decoration`.
- On `RenderContext`: `set_color_path`, `set_color`, `reset_color` and `get_msg_decoration`.
- Every `*_decoration_path` and `decoration_color_path` parameter, and `highlight(theme=, default_color=)`.

Which mistake raises what, and where:

| Mistake | Raised | Where |
| --- | --- | --- |
| A selector, colour text, colour name or rule value in a class table is malformed | `ThemeError` | when the class is created |
| The same mistake passed to `set_color` or `add_rule` | `ThemeError` | at the call |
| A slot is called with a value that does not fit its kind: width, emptiness, a newline, or an alternative that is not plain ASCII | `ThemeError` | at the slot call |
| Code passes a scope name that is not a `name` (see the grammar below) | `ValueError` | at the call that receives it |
| Code passes a `bool` as an attribute value | `TypeError` | at `scope()` |
| Text between tag brackets is not a list of names | nothing; it prints as written | while formatting |
| A theme file entry is malformed | `ThemeWarning`; the entry is skipped | when the file is loaded |
| Colours refer to each other in a loop | `RecursiveThemeWarning` once per theme object; `check()` raises `ThemeError` | at the first lookup that meets it |

`ThemeError` subclasses `ValueError`, so the theme-file loader can catch theme mistakes without also catching unrelated
bugs.

### Names, selectors and colour text

Every name follows one rule, so no name can be opened that a selector cannot match
([D-2](artifacts/implementation-decision-log.md#d-2-names-selectors-and-colour-text-follow-one-grammar)). Attribute
values follow a wider rule, because run-time data carries upper case and `:`. A value outside that rule still opens a
scope, but no selector can test it. Attribute names are narrower than names, because they arrive as keyword arguments.

```text
name        = [a-z][a-z0-9_-]*          scope names, colour names, token steps, tag names
attr-name   = [a-z][a-z0-9_]*           an attribute name, passed as a keyword argument
value       = [A-Za-z0-9_:-]+           an attribute value a selector can test
selector    = part (comb part)*
comb        = WS+ | WS* ">" WS*         a space means "anywhere inside"; ">" means "directly inside"
part        = (name | "*") ("[" attr-name "=" value "]")*
color-text  = [item (SP+ item)*]        item = name | "#" HEX{6} | "bg#" HEX{6}; empty sets nothing
names       = name (SP+ name)*          a scope written as a string: each name directly inside the one before
tag         = "<c " names ">" ... "</c>"
```

Examples:

- Valid selectors: `help-bar hint *`, `task > marker`, `log[level=info] field[name=asctime]`, `role[name=cli:cmd]`.
- Invalid selectors: `help-bar >` (ends in a joiner), `msg/text:info` (a path), `heading[level = 1]` (spaces inside the
  brackets), and the empty string (no part).
- Valid colour text: `"bold accent_color"`, `"#ff8800 bg#202020"`, and `""`, which sets nothing.

### Slot kinds and what each reads as

A slot is an object of a kind. Calling it makes an opaque value that a rule carries, and the call checks the value
([D-3](artifacts/implementation-decision-log.md#d-3-slot-kinds-carry-a-slot-suffix-and-fixed-read-types)). Kind classes
carry a `Slot` suffix, the convention `yuio.cli` uses for its option classes, because a bare `theme.Text` would read as
nonsense.

```python
class Slot(ABC, Generic[T]):
    @property
    @abstractmethod
    def unset(self) -> T: ...         # what a read returns when no rule sets the slot
    def _declare(self, value: object, ascii_form: object | None, /) -> SlotValue: ...  # for a subclass's __call__

class StackingSlot(Slot[T]):
    @abstractmethod
    def stack(self, lower: T, higher: T, /) -> T: ...    # two values on one scope become one

class InheritingSlot(Slot[T]):
    @abstractmethod
    def inherit(self, outer: T, own: T, /) -> T: ...     # the enclosing scope's value and this scope's

@final
class SlotValue: ...                  # opaque and immutable; made only by calling a slot; not generic

class TextSlot(Slot[str]):
    def __call__(self, value: str, /, *, ascii: str | None = None) -> SlotValue: ...

class CharSlot(Slot[str]):            # "" or exactly one cell
    def __call__(self, value: str, /, *, ascii: str | None = None) -> SlotValue: ...

class FramesSlot(Slot[Sequence[str]]):
    def __init__(self, *, width: int | None = None) -> None: ...   # width fixes every frame's width
    def __call__(self, value: Sequence[str], /, *, ascii: Sequence[str] | None = None) -> SlotValue: ...

class RulerSlot(Slot[RulerParts]):
    def __call__(self, value: RulerParts, /, *, ascii: RulerParts | None = None) -> SlotValue: ...

class GradientSlot(Slot[tuple[Color, Color]]):
    def __call__(self, start: str | Color, end: str | Color, /) -> SlotValue: ...

@final
class ColorSlot(StackingSlot[Color], InheritingSlot[Color]): ...  # no __call__
COLOR: Final[ColorSlot]

@dataclass(frozen=True, slots=True)
class RulerParts:
    left_start: str = ""
    left_middle: str = ""
    left_end: str = ""
    middle: str = ""
    right_start: str = ""
    right_middle: str = ""
    right_end: str = ""
```

| Kind | Reads as | Unset value | Empty value in a rule | Takes `ascii=` |
| --- | --- | --- | --- | --- |
| `TextSlot` | `str` | `""` | allowed; means "no decoration here" | yes |
| `CharSlot` | `str`: `""` or exactly one cell | `""` | allowed | yes |
| `FramesSlot` | `Sequence[str]`, every frame the same width | an empty sequence | allowed | yes |
| `RulerSlot` | `RulerParts` | `RulerParts()`, every part `""` | allowed per part | yes |
| `GradientSlot` | `tuple[Color, Color]` | `(Color.NONE, Color.NONE)`, drawn flat | an end may be `""` | no |
| `ColorSlot`, the object `COLOR` | `Color`, the finished colour of the open scope | `Color.NONE` | `""` sets nothing | no |

Rules that go with the kinds:

- A string of single-cell characters is one valid frames value, so the specification's spinner example keeps working.
  A frames slot may fix the width when declared. The bar's transition is declared with `width=1`, because the bar draws
  one cell per frame.
  - `SPINNER("⣤⣤⣤⠶⠛⠛⠛⠶", ascii="|/-\\")`; `FramesSlot(width=1)`; `yuio/widget.py:4986-5021`.
- The ASCII form is fixed at the call. It is the alternative when one is given, otherwise the value itself when every
  part is plain ASCII, otherwise there is none. A Unicode terminal reads the value. Any other terminal reads the ASCII
  form, and a value with none passes over to the next-ranked rule. Parts of two values are never mixed.
- A gradient keeps its two colour texts and looks their words up when output asks. The result is cached on the node,
  and the component lays each end over `ctx.get(COLOR)`.
- Every built-in slot is a public object in `yuio.theme`, because the default theme's rules reference them when its
  class is created ([D-13](artifacts/implementation-decision-log.md#d-13-everything-new-lives-in-the-theme-module)). The
  full list comes with the record (OI-1).
  - Known so far: `MARKER`, `OVERFLOW`, `SPINNER`, `GRADIENT`, `RULER`, and the bar's parts.
- A third-party kind subclasses `Slot[T]` or either base, defines `unset`, and gives a `__call__` that validates and
  returns `self._declare(value, ascii_form)`.
- Because `__call__` is typed per kind, pyright, ty and pyrefly (the three type checkers the project runs) reject three
  mistakes before anything runs
  ([D-18](artifacts/implementation-decision-log.md#d-18-type-checker-rejections-are-tested-with-the-existing-fixture)):

```python
TextSlot()(1)                                  # a value of the wrong type for the kind
GradientSlot()("blue", "magenta", ascii="x")   # an ASCII alternative given to a kind that takes none
RulerSlot()(RulerParts(), ascii="-")           # an alternative of a different type from the value
```

### Opening scopes and reading slots

Both contexts, the one that builds strings and the one that draws widgets, inherit one private base that carries the
chain
([D-4](artifacts/implementation-decision-log.md#d-4-both-contexts-inherit-one-private-base-that-carries-the-chain)).
A component opens a scope around its work, reads slots and colours while it is open, and closes it on the way out.

```python
# A private base in yuio/theme.py. ReprContext (yuio/string.py) and RenderContext (yuio/widget.py) inherit it.
ctx.scope(name: str, /, **attrs: str | int | None) -> ContextManager[None]
ctx.scopes(spec: str | Color | None, /) -> ContextManager[None]
ctx.get_color(spec: str | Color, /) -> Color
ctx.get(slot: Slot[T], /) -> T
ctx.cache_key -> Hashable

ReprContext.make_dummy(*, theme: Theme | None = None, is_unicode: bool = True,
                       color_support: ColorSupport = ColorSupport.NONE,
                       palette: TerminalPalette | None = None) -> ReprContext   # calls theme.for_term
```

How each call behaves:

- `scope` opens exactly one name. An attribute value becomes `str(value)`, `None` leaves the attribute out, and a
  `bool` raises `TypeError`, because the vocabulary spells on-off states `yes` and `no`. The name is positional-only,
  so `name=` can be an attribute.
- `scopes` takes a string of names and opens them nested, each directly inside the one before. Given a `Color`, it
  opens a *tint*: a node laid over the chain's colour that selectors do not see. Given `None`, it does nothing.
- `get_color` gives the colour of a leaf under the open chain without opening a block. A *leaf* is a name read under
  the chain without being opened as a scope. Given a `Color`, it lays that colour over the open scope's colour.
- `get` reads a slot for the open scope, in the type the slot's kind promises. `get(COLOR)` is the finished colour of
  the open scope.
- Closing a scope puts back the node saved when it opened, unconditionally, even when an exception leaves the block
  ([D-12](artifacts/implementation-decision-log.md#d-12-a-scope-guard-restores-its-node-unconditionally)). The guard
  is a small class rather than a generator: with one attribute it opens and closes in 0.41 µs, against 0.95 µs
  through `contextlib`.
- A string context made by a drawing context starts at the drawing context's node, through a private constructor
  argument. Channels build their contexts the same way, and the channel for a task's log pre-enters `task` and `pane`.
- `make_dummy()` with no theme keeps today's empty `Theme()`: every colour is `Color.NONE` and every slot is unset.
  Names are still checked, so a bad name fails in the documentation build too.

```python
with ctx.scope("msg", tag="info"): ...                   # msg[tag=info]
with ctx.scope("role", name="menuselection"): ...        # role[name=menuselection]
with ctx.scope("heading", level=1): ...                  # heading[level=1]
with ctx.scope("option", active="yes", selected=None): ...   # option[active=yes]
ctx.scope("option", active=True)                         # TypeError
ctx.scope("msg/text")                                    # ValueError: not a name
with ctx.scopes("help-bar hint"): ...                    # hint directly inside help-bar
with ctx.scopes(Color.FORE_RED): ...                     # a tint
```

### How kept text knows when to rebuild

A component that keeps rendered text asks its context for a key, keeps the key beside the text, and builds the text
again when the key differs
([D-7](artifacts/implementation-decision-log.md#d-7-a-context-gives-a-cache-key-built-from-its-chain-node)). State is an
attribute of a scope, so a change of state is a change of chain, and one key covers state, surroundings and size.

```python
ReprContext.cache_key     # chain node, width and is_unicode: a string context assumes a terminal that scrolls
RenderContext.cache_key   # chain node, width, height and is_unicode: widgets cache grid layout by height
# is_unicode was added during implementation: a slot is read in the form for the context's terminal, and
# contexts built with no theme share one chain root, so two contexts that draw differently had equal keys.

if self._key != ctx.cache_key:    # in Line, Text and Task
    ...                           # build the text again
    self._key = ctx.cache_key
```

- The key is opaque and hashable. Callers only compare it for equality.
- The chain node is the chain part of the key. A node past the cap of 256 children is not kept, so its key differs on
  every draw and the cache always misses. That is correct, only slower.
- Three components use it: `Line`, `Text` and `Task`. Today `Task` keeps the message from its first status and never
  refreshes it; with the key, it builds the message again when the status changes.
  - `yuio/widget.py:2648-2650`, `:2700`, `:4893-4900`.

### How a widget names its colour when it draws

The drawing context keeps no current colour. A write names its colour, and with none it draws in the colour of the open
scope ([D-5](artifacts/implementation-decision-log.md#d-5-a-write-names-its-colour-and-the-drawing-context-keeps-none)).
Today 45 of the 46 calls that set a colour in `yuio/widget.py` are followed directly by a write, so the state between
the two carried nothing.

```python
rc.write(text: AnyString, /, *, color: str | Color | None = None, max_width: int | None = None)
rc.write_text(lines: Iterable[AnyString], /, *, color: str | Color | None = None, max_width: int | None = None)
```

- The colour of the place depends on `color`:
  - none: the finished colour of the open scope, `rc.get(COLOR)`;
  - a string of names: the finished colour of that leaf under the open chain, `rc.get_color(color)`;
  - a `Color`: that colour laid over the open scope's colour.
- What is written is laid over the colour of the place. A plain string is drawn in it, and a string that carries
  colours keeps them; any attribute it left unset takes the colour of the place.
- Frames handle geometry only. A frame saves and restores no colour.
- `Widget.run` opens `widget` once. Nested widgets do not open it again.
- The specification's wording "the open scope's own colour" means the colour `rc.get(COLOR)` returns, which includes
  what the scope inherits.

```python
with rc.scope("task", status="running"):
    rc.write(marker, color="marker")   # in the colour of task[status=running] marker
    rc.write(" ")                      # in the colour of task[status=running]
    rc.write(message)                  # message keeps its colours; unset parts take task[status=running]
```

### How text takes the colour of its place

The same rule holds for what a string context returns and for what a drawing context writes: the colour of the place is
laid under the text, and only what the text left unset takes it
([D-6](artifacts/implementation-decision-log.md#d-6-rendered-and-placed-text-is-laid-over-the-colour-of-its-place)).
Overlaying colours gives the same result however the overlays are grouped, so a string built under the right chain does
not change.

1. `ReprContext.str`, `repr`, `convert` and `hl` lay the colour of the open scope under what they return, as
   `result.with_base_color(self.get(COLOR))`. This also fixes today's trap where a nested string that set no colour
   starts at none.
2. `colorize` becomes one pass. A tag's body opens `ctx.scopes(body)`, and `%` arguments and template-string fields
   render while the tag's scopes are open. Text that is not a list of names prints as written.
3. `ColorizedString.percent_format(args, ctx)` on a string already built renders each argument without closing it and
   lays the colour at the format position under it, as today. Five sites do this: `cli.py:3414`, `parse.py:6093`,
   `io.py:5095`, `io.py:5112` and `string.py:3833`.
4. `default_color=`, `base_color=` and `color=` on string helpers keep their names and take `str | Color | None`: names
   or a colour value, applied through `ctx.scopes()`.
5. The document formatter's private colour stack becomes `with self.ctx.scope(...)`, and `highlight(default_color=)`
   goes.
6. A highlighted document region names scopes and may name a role, and a decoration region names a slot.
   - `HighlightedRegion(*args, color: str, role: str | None = None)`: `color` holds names; `role` opens
     `role[name=…]` around them.
   - `DecorationRegion(slot: Slot[str])` replaces `decoration_path`.
7. A string built earlier and handed to a component follows the same rule: it is laid over the colour of the place, and
   its own parts are not looked up again. The explicit base laid at `io.py:4526` goes, because the task's channel builds
   its lines under the `task pane` chain.

Worked example, inside `with ctx.scope("msg", tag="info")`:

```python
colorize("<c note>got %s</c>", obj, ctx=ctx)
# "got " has the colour of the chain msg[tag=info] note
# obj renders with that chain open, and the parts it left unset take that same colour
# Today's result is msg/text:info | note | obj, so the recorded output does not change
```

### How a highlighter opens its scope

A highlighter renders inside the chain of whatever asked for it. The public method opens `hl[syntax=…]` and calls a
hook, so a custom highlighter cannot forget the scope
([D-8](artifacts/implementation-decision-log.md#d-8-a-highlighter-is-a-template-method-that-opens-its-own-scope)).

```python
class SyntaxHighlighter(ABC):
    def highlight(self, code: str, ctx: ReprContext, /, *, syntax: str) -> ColorizedString:
        with ctx.scope("hl", syntax=syntax):
            return self._highlight_code(code, ctx, syntax=syntax)

    @abstractmethod
    def _highlight_code(self, code: str, ctx: ReprContext, /, *, syntax: str) -> ColorizedString: ...
```

- `syntax` is the canonical name, as today. Callers get it from `get_highlighter`, which returns `py` for `python`. A
  rule written for `hl[syntax=python]` would match nothing.
- `ReSyntaxHighlighter` converts token names when its rules compile. Each `/` step becomes a nested name, so `str/esc`
  reads as `str esc`. It checks each step against `name` and raises `ValueError` when the highlighter is defined, not
  while output runs.
- A token's colour is a leaf read, `ctx.get_color(names)`, with no `with` block per token. A token inside a state with a
  base token reads the base's names followed by the token's.
- The per-call colour cache goes, because a read on a chain already seen is one dictionary lookup.
- The traceback highlighter's nested Python call opens its own `hl[syntax=py]` inside `frame`. Values render under
  `hl[syntax=repr]`.

### How a chain is resolved and cached

The theme does all matching once per distinct chain and caches the answers on that chain's node
([D-9](artifacts/implementation-decision-log.md#d-9-chains-resolve-through-a-rule-index-and-a-tree-of-seen-chains)).
After that, opening a scope is an attribute read plus a dictionary lookup, and reading a colour or slot is one more
lookup. The compiled form is private, but every component's speed depends on it, so its layout is pinned here.

```python
@dataclass(frozen=True, slots=True)
class _Part:
    name: str | None                         # None is "*"
    tests: tuple[tuple[str, str], ...]       # attribute name and value
    direct: bool                             # ">" on its left: directly inside the part before

@dataclass(frozen=True, slots=True)
class _Rule:
    parts: tuple[_Part, ...]
    rank: tuple[int, int]                    # (conditions, sequence)
    color: _ColorText | None                 # the rule's colour declarations, overlaid in order
    slots: Mapping[Slot[Any], SlotValue]     # the last value per slot

_ColorText = tuple[str | Color, ...]         # words to look up, and colour values

class _Compiled:                             # one per theme object, built on the first read
    colors: dict[str, _ColorText]            # merged: last block, last entry wins
    by_name: dict[str, tuple[_Rule, ...]]    # last part's name -> rules in rank order
    wild: tuple[_Rule, ...]                  # rules whose last part is "*"
    words: dict[str, Color]                  # finished colour per colour name; finished values only
    root: _Node                              # the empty chain

class _Node:
    parent: _Node | None
    match_parent: _Node | None               # nearest named ancestor; tints are skipped
    name: str | None                         # None for a tint
    attrs: tuple[tuple[str, str], ...]
    tint: Color | None
    children: dict[object, _Node]            # keyed by name, (name, attrs) or a Color; at most 256 kept
    paths: dict[str, _Node]                  # "str esc" -> descendant, one lookup; at most 256 kept
    rules: tuple[_Rule, ...] | None          # matching rules in rank order, implicit colour rule first
    color: Color | None                      # finished colour
    slots_unicode: dict[Slot[Any], object]   # slot values for a Unicode terminal
    slots_ascii: dict[Slot[Any], object]     # slot values for any other terminal
```

How a node is filled the first time its chain is seen (a "first sight", as the cost table below calls it):

1. **Candidates.** The rules indexed under the node's name, plus the rules whose last part is `*`.
2. **Matching, right to left.** The last part must match the node, name and attribute tests both. A part joined by `>`
   needs the nearest named ancestor to match. A part joined by a space tries each ancestor in turn and backtracks, so
   a selector matches when it can fit the chain in any way.
3. **Ranking.** A rule's rank is its number of conditions, then its sequence number in block order, so ties go to the
   later rule. The implicit rule for a scope named like a colour ranks `(1, -1)`: one condition, before every written
   rule.
4. **Colour.** The scope's own colour overlays the matching colour texts from the lowest rank to the highest. The
   finished colour is the parent's finished colour with the own colour laid over it. The outermost scope uses its own
   colour alone, and a scope no rule colours takes its parent's.
5. **Slots.** A plain slot takes the highest-ranked rule with a form usable on this terminal, or the kind's unset
   value. A stacking slot folds `stack()` over the usable forms. An inheriting slot applies `inherit(parent, own)`.
6. **Tints.** A tint's colour is its parent's with the tint laid over it. Slot reads at a tint go to the nearest named
   scope.
7. **The cap.** A node keeps at most 256 children and 256 path entries. Past that, nodes are built and used but not
   kept: correct, only slower. The check is one `len()` on the path that builds a node.

Worked example, the chain `doc heading[level=1]` under a derived theme:

| Rank | Selector | Sets |
| --- | --- | --- |
| `(0, 5)` | `*` | `OVERFLOW("…")` |
| `(1, -1)` | the implicit rule, if `heading` is a colour name | that colour |
| `(1, 40)` | `heading` | `"bold"` |
| `(1, 900)` | the derived theme's `heading` | `"regular"` |
| `(2, 41)` | `heading[level=1]` | `["accent_color", MARKER("# ")]` |

The own colour is `bold | regular | accent_color`: not bold, with the accent foreground. The marker is `"# "`, from the
highest-ranked rule that sets it.

### Colours that refer to each other in a loop

A loop among colours resolves the same way whichever name is asked first and from whichever thread
([D-10](artifacts/implementation-decision-log.md#d-10-loop-state-travels-on-the-call-stack-and-warns-once-per-theme)).
The state that detects a loop travels on the call stack, and only finished values enter the shared cache. That also
removes BUG-33, where today's shared cache holds a recursion marker that a second thread mistakes for a loop.

```python
colors = {"a": "b", "b": "a bold"}
theme.resolve_color("a")   # bold: the "a" that closes the loop adds nothing, and "bold" applies
theme.resolve_color("b")   # bold, in either order and from any thread
```

- A value computed while a loop was cut is not stored. Every name in a loop, or leading into one, is worked out
  again on each read, which only a theme that has already warned pays for. Storing the name the lookup started
  from would make the result depend on which name was read first.
- The warning names the colours of the loop in order and fires once per theme object. Each object has its own *latch*,
  a one-shot flag only the first caller can set, and a copy adjusted for a terminal gets its own.
- It fires exactly once on both the standard and the free-threaded build: take a lock only on the loop path, or use an
  atomic `dict.setdefault`. A flag checked and then set is not enough, because two threads can both see it unset.

### What is safe across threads

Reading is safe from any thread, and changing is not
([D-11](artifacts/implementation-decision-log.md#d-11-themes-are-read-without-locks-and-not-changed-after-hand-over)).
This is the contract the theme's documentation states:

> A theme can be read from any thread at any time, including the first lookup of a name, and reading never warns
> spuriously or returns a half-built value. A theme is not changed after it is handed to Yuio, and changing it is not
> thread-safe. A rendering context, and any context made from it, belongs to one thread at a time.

- There is no lock on the read path and no lock around compiling. Two threads that first read the same chain may build
  the same node, rule list or compiled state twice. The results are equal, and a whole compile costs 0.05 ms.
- `set_color` and `add_rule` drop the compiled state and do nothing more: no snapshot, writer lock or version counter.
  The theme's docstring already says a theme must not change after it is passed to `yuio.io.setup`.
  - `yuio/theme.py:910-912`.
- The display thread and caller threads read one adapted theme at the same time today, and each context already has one
  owner.
  - `yuio/io.py:5309-5324`, `:3105-3170`; `yuio/string.py:2250-2255`.
- BUG-33 was reproduced on a free-threaded Python 3.14 build, which runs without the global interpreter lock: 7475 false
  loop warnings over 300 themes read by 8 threads, none with one thread, and none on 3.15 with the lock. It was not run
  on 3.15t.

### Where the new code lives

Everything new lives in `yuio/theme.py`: the grammar, `ThemeError`, the slot kinds and built-in slots, blocks, the
compiled index, nodes, the resolver and the private context base
([D-13](artifacts/implementation-decision-log.md#d-13-everything-new-lives-in-the-theme-module)). That adds no import
edge.

- Today's import direction: `color ← term ← theme ← string ⇄ hl ← desc, doc ← widget ← io`.
- `line_width` moves to `yuio/util.py` and is re-exported from `yuio.string`. A single-cell or frames slot needs it
  while the default theme's class body runs, and `yuio.string` imports `yuio.theme`, so calling into `yuio.string` from
  there would meet a half-built module.
- Every public kind, base class and built-in slot gets an `__all__` entry, which `test/test_public_exports.py` enforces.

### The record of the current look

The record is one JSON file under `test/`. For every entry of today's default theme, it gives the chain that replaces
the entry and what today's theme produces there
([D-15](artifacts/implementation-decision-log.md#d-15-the-current-look-is-recorded-first-in-one-json-file)).
It is captured on `main` before any rendering change, because once paths go, today's output cannot be captured again.
The default-look test reads it.

| Field | Form | Meaning |
| --- | --- | --- |
| `terminals` | list of strings | the seven terminal kinds, in the order shown below |
| `entries[].id` | `"colors:" key` or `"unicode+ascii:" key` | today's table and key |
| `entries[].chain` | list of `[name, {attr: value}]` | the replacing chain, outermost first; its innermost scope is where a slot is read |
| `entries[].read` | `"color"`, or `{"slot": import path, "leaf": name}` plus an optional `"field"` | what is read at the chain, and for a slot the leaf it is coloured with |
| `entries[].baseline` | object | a colour or gradient end: terminal kind to `repr(Color)`; a decoration: `"unicode"` and `"ascii"` to today's string |
| `entries[].removed` | string | present instead of `chain`, `read` and `baseline`: why nothing reads the entry |

```json
{"terminals": ["no-palette", "256-dark", "256-light", "256-unknown", "true-dark", "true-light", "true-unknown"],
 "entries": [
  {"id": "colors:msg/text:info", "chain": [["msg", {"tag": "info"}]], "read": "color",
   "baseline": {"no-palette": "<Color fore=<CYAN>>", "...": "..."}},
  {"id": "unicode+ascii:heading/1", "chain": [["heading", {"level": "1"}]],
   "read": {"slot": "yuio.theme.MARKER", "leaf": "marker"}, "baseline": {"unicode": "⣿ ", "ascii": "# "}},
  {"id": "colors:msg/text:thematic_break", "removed": "nothing reads it"}]}
```

- `"field"` picks one part of a structured value: a `RulerParts` field name for a ruler key, or `start` or `end` for a
  gradient end. A frames read compares frame by frame with the characters of today's string.
- The record also lists the chains that ignore their surroundings today and every built-in scope that shares a colour's
  name, each with its full expected attributes.
  - Ignoring surroundings: admonition titles and decoration colours, the `Hr` message, widget frames, and traceback text
    written in no colour.
  - Named like a colour: `path`, `flag`, `kbd`, `code`, `note` and the rest. Under the implicit rule, `frame path` would
    pick up the underline of the colour `path`.
- The full table of built-in slots comes with the record: each slot's kind, the scope it is read in, the leaf it is
  coloured with, and where it is imported from.
- The test opens each chain with `ReprContext.make_dummy(theme=DefaultTheme(), palette=…)`, using a fixed test palette
  for each of the six palette kinds. It compares finished colours before they are reduced for a terminal, and Unicode
  and ASCII results separately.

### What "efficient" has to pass

The maintainer chose the bar: nothing gets slower
([D-16](artifacts/implementation-decision-log.md#d-16-efficient-means-no-workload-slower-than-main)). A script kept in
the repository measures it by hand on `main` before the work and again at the end.

- The script lives under `scripts/` and is not wired into CI.
- It runs six workloads:
  1. highlight the 1900-line `yuio/hl.py`;
  2. render `CONTRIBUTING.md` and `README.md` as Markdown;
  3. format 1000 messages, each with a tag, a backtick span and a highlighted repr;
  4. draw a 60-option `Choice` for 100 frames;
  5. draw five tasks with progress bars for 300 frames;
  6. render a command-line help screen.
- It runs on Python 3.10 and 3.15, and repeats each workload enough to show its run-to-run spread, which is what
  "beyond noise" is judged against.
- **Pass:** no workload is slower than its `main` baseline beyond noise, and the import of `yuio.theme` grows by at most
  1 ms.
- **Amended during implementation:** the import half of the pass criterion held for units 1 to 4 (+0.85 to +0.90 ms with
  the collector off) and is dropped from there on. The maintainer: "Optimizing import timings is out of scope here."
  Parsing the default theme's rules when its class is created measured 1.0 to 1.8 ms on a table shaped like the record,
  which alone exceeds the old budget; rules stay parsed at class creation regardless.
- The discovery notes' wall times were taken through a counting wrapper, so they are not the baseline. The script takes
  its own.

The unit costs below were measured on the architect's prototype, which used 400 random selectors and today's colour
entries, not the audited default theme.

| Operation | New design, measured on the prototype | Today |
| --- | --- | --- |
| Open and close a scope already seen | 0.30 µs; 0.41 µs with one attribute | no equivalent |
| Colour of the open scope or a leaf, chain already seen | 75 ns | 757 ns on the same machine; 894 ns in the discovery notes |
| Read a slot, chain already seen | one dictionary lookup; not measured, estimated at 100 ns or less | a flat dictionary lookup |
| First sight of a chain | 10.9 µs per new node | 280 µs for the first lookup on a new theme |
| Compile after a change or a copy | 0.05 ms, plus first sights | the lookup tree is rebuilt |
| Parse 400 selectors, 274 colour texts and 400 rule values | 0.69 ms | none |
| Turn a colour into an escape code when drawing | 352 ns, unchanged | the same |

The workload totals under the new design are derived from those unit costs. None of them is measured until the
benchmark unit runs.

- Highlighting 1900 lines: 7794 colour reads at 75 ns is about 0.6 ms of a 30.9 ms run, about 2%.
- A 60-option `Choice`: today 540 lookups at 0.76 µs, about 0.41 ms a frame. New: 60 options, each one scope plus about
  9 leaf reads and 3 slot reads, about 0.1 ms a frame.
- A message: today 26 lookups, about 20 µs. New: 3 to 4 scopes and about 10 reads, about 3 µs.
- Placing text costs one overlay per colour part, the same count as today's base-colour calls.
- Import: about 0.7 ms of parsing when the default theme's class is created, against today's 1.35 ms of the module's
  own time. That fits the 1 ms budget on the prototype's theme.

### Landing in units behind a transitional bridge

The work lands in eleven units, and each leaves the suite green and the recorded outputs byte-identical
([D-14](artifacts/implementation-decision-log.md#d-14-the-work-lands-in-eleven-units-behind-a-transitional-bridge)).
About 1,050 recorded outputs draw with the test theme, so one regression across ten modules at once would be hard to
trace. A *transitional bridge*, temporary code removed in the last unit, lets old paths and new names work side by side
meanwhile.

- A key with `/` or `:` in `colors` is an old path while the bridge exists. The old lookup tree reads it, and the new
  compile skips it. A plain-word key is a colour to both.
- `ReprContext.get_color` looks at its argument: a path goes to the old lookup, and names go to the new one.
- A caller not yet moved hands its resolved colour down as a tint.
- Mixing old and new is exact, because overlaying colours gives the same result however the overlays are grouped.
- In every unit from 5 to 10, the default theme and the test theme gain the equivalent rules and lose each path entry
  whose last reader moved.

## Work Units and Sequencing

Units 2 and 3 run on `main` before anything renders differently. Unit 4 lands the engine with no visible change. Unit 5
waits for the maintainer's review of the record (OI-1). Units 5 to 10 each move one module family, and unit 11 removes
what is left of paths.

| # | Work Unit | Story | Delivers | Justification | Depends On | Verification |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Move the width helper | US-2 | `line_width` lives in `yuio/util.py` and is re-exported from `yuio.string` ([D-13](artifacts/implementation-decision-log.md#d-13-everything-new-lives-in-the-theme-module)) | Necessity of unit 4: a single-cell or frames slot measures width when called, and `yuio.theme` cannot import `yuio.string` | — | Suite green; both import paths work |
| 2 | Record of the current look | US-6 | The record in the pinned layout, captured on `main` from today's default theme on seven terminal kinds in Unicode and ASCII, with the surroundings and colour-name cases and the built-in slot table ([D-15](artifacts/implementation-decision-log.md#d-15-the-current-look-is-recorded-first-in-one-json-file)) | Specification OI-1 and D15; Outcome: "The default theme produces the same colours and decorations as it does today" | — | Every one of the 285 colour entries and 77 decoration keys is mapped to a chain or marked removed; the maintainer has reviewed the record |
| 3 | Benchmark and baseline | — | The hand-run script with six workloads, and its baseline on `main` under Python 3.10 and 3.15 ([D-16](artifacts/implementation-decision-log.md#d-16-efficient-means-no-workload-slower-than-main)) | The maintainer's request: "efficient scope resolution" ([scope-boundary.md](artifacts/scope-boundary.md), Added for implementation planning) | — | The script runs all six workloads on both interpreters and reports each one's spread |
| 4 | Engine | US-1, US-2, US-3 | Grammars, `ThemeError`, slot kinds and built-in slots, blocks, the compiled index, nodes and resolver, the context base with `cache_key`, `make_dummy(theme=, palette=)`, the bridge, and the default-look test reading the record; the default theme's rules start empty. No rendering change | Operator-stated scope: "we have scopes (aka CSS classes) … scopes can have attributes such as `log[level=info]`, themes can match on scopes using some simple version of selectors" | 1 | Recorded outputs unchanged; tests for the grammars, ranking, stacking, inheritance, blocks under multiple inheritance, copies, the loop example, the once-only warning, `check()`, the type-checker rejections, and the free-threaded BUG-33 regression; import time measured |
| 5 | Highlighters | US-3 | The highlighter hook, token names as nested scopes checked at definition, no per-call colour cache, callers passing a context ([D-8](artifacts/implementation-decision-log.md#d-8-a-highlighter-is-a-template-method-that-opens-its-own-scope)) | Direction of Travel: colour paths "replace, v3 can break things freely"; specification D14 | 2, 3, 4 | The `hl/*`, `tb/*` and `msg/text:code/*` path entries are gone from both themes; recorded highlight output unchanged; the record's entries for these chains pass |
| 6 | Strings and descriptions | US-3, US-5 | One-pass `colorize`, the placement rule, names or a colour value on `default_color=`, `base_color=` and `color=`, slots read by `Hr` and `Wrap`, repr scopes, and the 16 path tags in `cli.py` rewritten ([D-6](artifacts/implementation-decision-log.md#d-6-rendered-and-placed-text-is-laid-over-the-colour-of-its-place)) | Direction of Travel; specification D8 | 5 | The record's entries for these modules pass; recorded outputs unchanged |
| 7 | Documents | US-3 | The document formatter on scopes, Markdown and reStructuredText regions naming scopes and slots | Direction of Travel: decoration symbols "join the same system" | 6 | Document golden files unchanged; the record's entries pass |
| 8 | Command line, app and parsing | US-5 | Command-line help and errors, the usage line and the config-path renderer open scopes | Direction of Travel | 7 | Recorded outputs unchanged; the record's entries pass |
| 9 | Widgets | US-1, US-4, US-5 | The write contract with no current colour, `widget` opened once, `scope=` on `Line` and `Text`, no decoration-path parameters, the help bar stripping nothing with a muting rule in the default theme, `cache_key` in `Line`, `Text` and `Task`, the bar's gradient ([D-5](artifacts/implementation-decision-log.md#d-5-a-write-names-its-colour-and-the-drawing-context-keeps-none), [D-7](artifacts/implementation-decision-log.md#d-7-a-context-gives-a-cache-key-built-from-its-chain-node), [D-20](artifacts/implementation-decision-log.md#trivial-decisions)) | U-19: "the help bar strips a `Desc` node's colours"; "`Line`/`Text` take `decoration_color_path` … while `Input` hardcodes `menu/decoration:input`" | 8 | Recorded outputs unchanged except the help-bar test whose theme gains a muting rule (`test/test_widget.py:4623-4689`); a task's kept text changes with its status; the record's entries pass |
| 10 | Messages, logging and tasks | US-3, US-5 | One `msg[tag]` scope per message, one `question` scope for both forms, `log[level]` and `field[name]` in the log formatter, the task tree, and the task log channel opening `task` and `pane` | U-19: "`yuio/io.py:1815-1827` passes paths by hand"; Direction of Travel | 9 | Recorded outputs unchanged; the record's entries pass |
| 11 | Remove paths and update the documentation | US-5, US-6, US-7 | Paths, decoration tables and setters, the removed methods and the bridge are gone; the colours table accepts names only; the loader sets colours only; the documentation deliverables ([D-19](artifacts/implementation-decision-log.md#trivial-decisions), [D-21](artifacts/implementation-decision-log.md#trivial-decisions)) | Direction of Travel: colour paths are replaced outright; specification "Reference documentation" and "Release notes" | 10 | `poe test-all` and `poe doc` pass; the benchmark's end run meets the pass on 3.10 and 3.15; no path-shaped key or removed name remains |

## Definition of Done

- [ ] A theme author writes `colors` and `rules`, and a malformed selector, colour text, name or slot value raises
  `ThemeError` where it is written
  ([D-1](artifacts/implementation-decision-log.md#d-1-a-theme-declares-two-tables-and-compiles-itself-lazily),
  [D-2](artifacts/implementation-decision-log.md#d-2-names-selectors-and-colour-text-follow-one-grammar),
  [D-3](artifacts/implementation-decision-log.md#d-3-slot-kinds-carry-a-slot-suffix-and-fixed-read-types)).
- [ ] The default-look test passes for every entry of the record on all seven terminal kinds, in Unicode and ASCII
  ([D-15](artifacts/implementation-decision-log.md#d-15-the-current-look-is-recorded-first-in-one-json-file)).
- [ ] Every recorded output is unchanged, except the help-bar test whose theme gains a muting rule.
- [ ] The help bar shows a description in the bar's own colour through a rule in the default theme, and strips nothing.
- [ ] A task's kept text is built again when its status changes
  ([D-7](artifacts/implementation-decision-log.md#d-7-a-context-gives-a-cache-key-built-from-its-chain-node)).
- [ ] The loop example gives bold for both names in either order, the loop warning fires once per theme object, and the
  free-threaded regression test for BUG-33 passes
  ([D-10](artifacts/implementation-decision-log.md#d-10-loop-state-travels-on-the-call-stack-and-warns-once-per-theme)).
- [ ] The three type-checker rejections are asserted through the `assert_types` fixture
  ([D-18](artifacts/implementation-decision-log.md#d-18-type-checker-rejections-are-tested-with-the-existing-fixture)).
- [ ] The benchmark's end run on Python 3.10 and 3.15 shows no workload slower than its `main` baseline beyond noise.
  The import of `yuio.theme` is reported, not gated (amended during implementation)
  ([D-16](artifacts/implementation-decision-log.md#d-16-efficient-means-no-workload-slower-than-main)).
- [ ] No colour path, decoration table, path parameter or bridge code remains, and the colours table accepts names only
  ([D-14](artifacts/implementation-decision-log.md#d-14-the-work-lands-in-eleven-units-behind-a-transitional-bridge)).
- [ ] Every public kind, base class and built-in slot is in `__all__`
  ([D-13](artifacts/implementation-decision-log.md#d-13-everything-new-lives-in-the-theme-module)).
- [ ] The documentation deliverables are done: the AI guidance, `themes.rst`, the reference replacing the path list in
  the theme module's docstring, the examples, the changelog entry, and the renamed `term_*` colours in the
  documentation's theme files ([D-21](artifacts/implementation-decision-log.md#trivial-decisions)).
- [ ] `poe test-all` and `poe doc` pass.
- [ ] Comments in the default theme explain rule order without plan or review identifiers, and a self-review pass has
  trimmed comments per `AGENTS.md` ([D-22](artifacts/implementation-decision-log.md#trivial-decisions)).
- [ ] Nothing in `## Deferred (YAGNI)` was built, or its `Reopen when:` trigger fired and is recorded.

## Testing Strategy

The behaviours that prove the feature works are the specification's own tables, the worked examples pinned above, and
the record of today's look.

- **Observable behaviours to test:**
  - Every row of the specification's Edge Cases and Failure Modes tables, each against a small theme opened through
    `make_dummy`.
  - Block order under multiple inheritance, additions made in `for_term`, and an outside addition staying last in every
    copy.
  - The placement example, the drawing example and the loop example above, as written.
  - `cache_key` changing when an attribute, the width or the height changes, and `Task` building its text again.
  - The default look, entry by entry, from the record.
- **Edge cases requiring coverage:** a node past 256 children still resolving correctly; a tint unseen by selectors; a
  lone `*` applying with no scope open; empty colour text setting nothing; a `bool` attribute raising; a value outside
  `value` opening a scope that no selector tests; frames of different widths failing at the call; `FramesSlot(width=1)`
  rejecting a two-cell frame; an ASCII alternative that is not plain ASCII failing.
- **Test doubles posture and levels:**
  - No mocks: tests use real themes and contexts from `make_dummy(theme=, palette=)` with a fixed test palette.
  - Unit tests cover the engine. The existing golden files, kept by pytest-regressions, are the integration check for
    every unit.
  - One stress test runs on a free-threaded build for BUG-33: fresh themes read by several threads released together.
  - The `assert_types` fixture covers the static rejections. It runs on Python 3.14 and later, with pyright only under
    the `full` mark.
    - `test/conftest.py:722-733`, used by `TestAskTyping` at `test/test_io.py:4271`.

## Risks and Assumptions

### Risks

| ID | Risk | Impact | Mitigation | Owner |
| --- | --- | --- | --- | --- |
| R1 | The workload totals are derived from unit costs measured on a prototype with random selectors, not on the real default theme | A workload comes out slower than `main`, which fails the bar at the end of the work | The benchmark and its baseline exist before any rendering change (unit 3), so a regression can be traced to the unit that caused it | maintainer |
| R2 | Parsing at class creation measured 0.69 ms on the prototype's theme, against a 1 ms import budget | The real default theme, with more rules, exceeds the budget | Accepted by the maintainer during implementation: import timing is out of scope and is reported, not gated | maintainer |
| R3 | BUG-33 was reproduced on free-threaded 3.14 only | On 3.15t the regression test could pass whether or not the fix works | Run the test against today's lookup on 3.15t first and confirm it fails; hand to `concurrency-analyst` if it does not | maintainer |
| R4 | Places that ignore their surroundings today will inherit, and a built-in scope named like a colour picks up that colour | The default look moves, breaking US-6 | The record lists these chains with full attributes, and rules set what they would otherwise inherit | maintainer |
| R5 | Screen tests of widgets and messages record colours in few places | A component opens the wrong chain and no test fails | The default-look test checks each chain the record names; review each unit's chains against the record | maintainer |
| R6 | Chains with open attribute values, such as log fields or key names, pass the cap of 256 children | Those reads miss the cache every time: correct, but slower | The cap bounds memory; eviction is deferred and reopens on a memory report | maintainer |
| R7 | A path entry outlives the bridge | The last unit breaks where an old path is still read | Unit 11 makes the colours table accept names only, so a leftover path fails when the class is created | maintainer |
| R8 | An application changes a theme while output runs | It may see stale colours on some threads | The theme's docstring already forbids it, and the contract stays unguarded by design | maintainer |

### Assumptions

| ID | Assumption | What Changes If Wrong | Status |
| --- | --- | --- | --- |
| A1 | Overlaying colours gives the same result however the overlays are grouped (`yuio/color.py:383-393`) | The bridge and the placement rule would change recorded colours | Verified |
| A2 | Each rendering context is used by one thread at a time (`yuio/string.py:2250-2255`; `yuio/io.py:5173`, `:5214`) | The chain pointer would need synchronisation | Verified |
| A3 | Yuio's own code changes a theme only while building it, before hand-over (`docs/plans/yuio-io-source-bugs.md`, BUG-A8) | Dropping the compiled state on change would race with readers | Verified |
| A4 | Every coloured string that reaches a write is built by a context made from the drawing context, by hand with explicit colours, or earlier by a channel (`scope-audit/widget.md` §3, §4) | The colour of the place would reach strings meant to keep the terminal's default | Verified |
| A5 | Dictionary reads and writes on one object are safe on the free-threaded build, so unlocked node caches are sound | Node caches would need a lock | Runtime-only |
| A6 | The prototype's unit costs carry over to the real default theme and real chains | The derived workload totals are wrong | Runtime-only |
| A7 | BUG-33 misfires on 3.15t as it does on 3.14t | The regression test may not guard 3.15t | Runtime-only |
| A8 | No rendering code in Yuio suspends inside an open scope; the concurrency analyst found no generator holding a context frame but did not search every renderer | The unconditional restore could leave a wrong chain on a shared context | Open |

## Deferred (YAGNI)

This is work no evidence supports yet, not work the work item excludes. Every entry carries the trigger that would
justify revisiting it.

### A slot kind for a table's parts

- **Why deferred:** Evidence test. Nothing on `main` draws a table, so the kind would have no reader.
- **Reopen when:** The table renderer lands.
- **Source:** R1, junior-developer (JD-015); the maintainer (E3);
  [spec D37](artifacts/decision-log.md#d37-the-slot-kind-for-a-tables-parts-waits-for-the-table).

### Rules in theme files

- **Why deferred:** Evidence test. No theme file in use sets a rule.
- **Reopen when:** Theme files are confirmed to stay, and a file needs a rule for one context.
- **Source:** R1, junior-developer (JD-016); the maintainer (E4);
  [spec D36](artifacts/decision-log.md#d36-a-theme-file-sets-colours-only).

### An immutable snapshot swapped on change, and a writer lock

- **Why deferred:** Simpler-version test. A theme does not change after hand-over, so dropping the compiled state on
  change satisfies the same evidence.
- **Reopen when:** A feature needs a theme changed while output runs, or a second thread writes to one theme.
- **Source:** R1, concurrency-analyst (recommended pattern steps 1 to 3, CON-Y2); the maintainer (E1).

### A lock around lazy compilation

- **Why deferred:** Evidence test. A doubled build costs 0.05 ms plus first sights and gives equal results.
- **Reopen when:** Compiling gains a side effect, such as a warning, or a measurement shows it taking longer than a
  frame.
- **Source:** R1, concurrency-analyst (CON-Y1).

### Checks and guidance for code that suspends inside a scope

- **Why deferred:** Evidence test. Nothing in Yuio suspends inside a scope, and the same hazard carries no rule for
  `ctx.with_settings`, widget frames or the document formatter's colour stack. This covers the error on an unbalanced
  exit, the assertion in `prepare()`, and any rule or note against `yield` inside `with ctx.scope(...)`.
- **Reopen when:** A miscoloured output is traced to code that suspended inside an open scope.
- **Source:** R1, software-architect (ARCH-A3) and concurrency-analyst (CON Q3); the maintainer: "drop it entirely"
  (E2).

### A per-call colour cache in highlighters

- **Why deferred:** Simpler-version test. A read on a chain already seen is one dictionary lookup, so direct leaf reads
  satisfy the same evidence.
- **Reopen when:** The benchmark's highlight workload is slower than its baseline.
- **Source:** R1, software-architect (ARCH-A5).

### The engine in a module of its own

- **Why deferred:** Evidence test. It has a single consumer.
- **Reopen when:** A module that must not import `yuio.theme` needs the engine.
- **Source:** R1, software-architect.

### An escape-code cache on each node

- **Why deferred:** Evidence test. No profile shows converting colours to escape codes as a cost.
- **Reopen when:** Converting colours to escape codes takes more than 10% of a frame.
- **Source:** R1, software-architect.

### Compiled state shared between a theme and its copies

- **Why deferred:** Evidence test. A compile measured 0.05 ms.
- **Reopen when:** A measurement shows slow first draws after a copy.
- **Source:** R1, software-architect.

### Ancestor filters or a selector automaton

- **Why deferred:** Evidence test. No measured miss budget is exceeded.
- **Reopen when:** A theme has more than 2,000 rules, or chains run deeper than 20 scopes.
- **Source:** R1, software-architect.

### A global node limit or eviction

- **Why deferred:** Simpler-version test. The cap of 256 children per node bounds memory.
- **Reopen when:** A memory report traces growth to the tree of chains.
- **Source:** R1, software-architect and concurrency-analyst (CON-Y3).

### A generic `SlotValue[T]`

- **Why deferred:** Evidence test. Nothing reads the type parameter.
- **Reopen when:** Something reads it.
- **Source:** R1, software-architect.

### A public resolve hook for third-party kinds that hold colours

- **Why deferred:** Evidence test. Only the two built-in colour kinds need colour words, fewer than three uses.
- **Reopen when:** A third-party kind needs colour words resolved.
- **Source:** R1, software-architect.

### A public base context

- **Why deferred:** Evidence test. No API accepts either context.
- **Reopen when:** An API needs to accept either context.
- **Source:** R1, software-architect.

### The benchmark in CI

- **Why deferred:** Evidence test. The maintainer chose a script run by hand.
- **Reopen when:** A regression slips past a hand run.
- **Source:** R2, the maintainer (E6).

### A memo of overlays when text is placed

- **Why deferred:** Evidence test. Placing text costs one overlay per colour part, the same count as today, and no
  profile shows it as a cost.
- **Reopen when:** A profile shows placing text above 10% of message formatting.
- **Source:** R1, software-architect's deferred list.

## Open Items

Both items come from the specification and keep its numbers. Its OI-2 and OI-4 are closed by
[D-1](artifacts/implementation-decision-log.md#d-1-a-theme-declares-two-tables-and-compiles-itself-lazily),
[D-3](artifacts/implementation-decision-log.md#d-3-slot-kinds-carry-a-slot-suffix-and-fixed-read-types) and
[D-2](artifacts/implementation-decision-log.md#d-2-names-selectors-and-colour-text-follow-one-grammar).

- **OI-1:** The entry-by-entry record of today's look and the full table of built-in slots do not exist yet. They are
  unit 2's output, in the layout pinned under "The record of the current look".
  - **Resolves when:** The record maps every one of the 285 colour entries and 77 decoration keys to a chain or marks it
    removed, the slot table gives each built-in slot's kind, scope and leaf, and the maintainer has reviewed both.
  - **Blocks implementation:** Yes, for units 5 to 11, which change rendering. No, for units 1 to 4.
  - **Status:** Resolved on 2026-12-06. The record and the slot table exist (`test/theme_record.json`), and the
    maintainer looked them over: "Very brief look at theme record looks fine, and we can tune anything later."
    Units 5 to 11 are planned in [migration-plan/00-overview.md](migration-plan/00-overview.md), which lists where
    that plan departs from this one.
- **OI-3:** Whether theme files stay is undecided.
  - **Resolves when:** The maintainer decides. If they go, removing them and their warn-and-skip rule is a change of its
    own.
  - **Blocks implementation:** No. Unit 11 makes the loader set colours only, which holds either way.

## Specialist Handoffs for Implementation

- **`concurrency-analyst`** — dispatch when the free-threaded regression test for BUG-33 does not fail against today's
  lookup on 3.15t, or when a deferral about locking reopens; needs the test, the engine's resolver, and the round-one
  stress method (300 fresh themes, 8 threads released together from a barrier).
- **`software-architect`** — dispatch when the benchmark misses the pass or the import budget, before any deferral is
  reopened to fix it; needs the benchmark output on both interpreters and the triggers under Deferred (YAGNI).

## Sources and Plan Records

- **Feature specification:** [feature-specification.md](feature-specification.md)
- **Specification companions:** [decision log](artifacts/decision-log.md), [team findings](artifacts/team-findings.md),
  [scope model](artifacts/scope-model.md), [scope boundary](artifacts/scope-boundary.md),
  [inventory of drawing sites](artifacts/scope-audit/), [discovery notes](artifacts/.discovery-notes.md)
- **Specification decisions inherited / open items to respect:** D1 to D40, with the specification's own Deferred
  (YAGNI) list unchanged / OI-1 and OI-3, carried under Open Items; OI-2 and OI-4, closed by this plan.
- **Decision rationale and rejected alternatives:**
  [artifacts/implementation-decision-log.md](artifacts/implementation-decision-log.md)
- **Team composition and round-by-round history:**
  [artifacts/implementation-iteration-history.md](artifacts/implementation-iteration-history.md)

## Recommendation

Ship as planned. Units 1 to 4 can start now; OI-1 gates unit 5, and unit 2 of this plan produces what resolves it, so
nothing outside the plan blocks the work.
