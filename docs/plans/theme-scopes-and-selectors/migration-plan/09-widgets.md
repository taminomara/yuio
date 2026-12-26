# Theme Scopes and Selectors, Unit 9, Widgets: Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Move widgets onto scopes: a write names its colour, a generic widget is told what it is by a scope, the help bar strips nothing, kept text is rebuilt when its key changes, and the progress bar reads its parts and gradient from slots.

**Architecture:** `RenderContext.write` and `write_text` take `color=` and the context stops keeping a current colour. `Widget.run` opens `widget` once; each widget opens its own scope and reads slots there. The widgets move one group per task, with the old setters working beside the new writes until the last task removes them.

**Tech Stack:** Python 3.10 to 3.15 including the free-threaded 3.15t build; `typing-extensions` only at runtime; pytest with pytest-regressions and Sybil; pyright (strict), ty, pyrefly; ruff; poethepoet; tox; uv.

**Spec:** `docs/plans/theme-scopes-and-selectors/feature-implementation-plan.md` and `docs/plans/theme-scopes-and-selectors/feature-specification.md`, with the decision logs under `artifacts/`, the vocabulary in `artifacts/scope-model.md` and the record in `test/theme_record.json`. This is one of eight unit plans; [`00-overview.md`](00-overview.md) says how they fit together and where they depart from the feature plan.

**Planning notes:** [`notes/09-widgets.md`](notes/09-widgets.md) records the interfaces between this unit and the others, its record items, the entries it deletes, the decisions made while planning and the probes behind them.

## Global Constraints

The section "Global Constraints" of [`00-overview.md`](00-overview.md) binds every task of this plan. Read it before the first task, and hand it to every implementer and reviewer. Its "Record bookkeeping" table gives the value the two counts in `test/test_theme.py` must have after each task.

## Review Focus

Inputs and conditions in this unit's area that the spec implies and that are most likely to bite, each with the test that pins it.

1. The option under the cursor loses its kind colour and a ticked option hides it: only the order kind, selected,
   active works. Pinned by the option extras in `TestDefaultLook` and `TestGridChains.test_the_cursor_and_the_tick_win_over_the_kind`.
2. A description in the help bar is muted under `DefaultTheme`, a keyless string hint keeps its colour tags, and a theme
   without a muting rule shows the description's colours. Pinned by `TestWidgetRules`,
   `test_a_node_in_the_help_bar_takes_the_bar_color_only` and `test_a_theme_without_a_muting_rule_shows_the_nodes_colors`.
3. A block's rules never reach content rendered inside it (a message or list in a task's pane, a document in a question
   or a help message), and a task's kept message changes with its status. Pinned by
   `TestWidgetRules.test_block_rules_do_not_reach_nested_content` and `TestTaskWidget.test_the_message_follows_the_status`.

---

## Unit 9: Widgets

This unit moves `yuio/widget.py` onto scopes. A write names its colour, `Widget.run` opens `widget` once, every widget
opens the chain the record names and reads its glyphs from slots, `Line`, `Text` and `Task` keep their text beside
`rc.cache_key`, the help bar strips nothing, and the bar's gradient comes from `GRADIENT`. It starts where unit 8 leaves
off: strings, highlighters, documents and command-line help draw through scopes, `DefaultTheme.rules` holds their rules
(among them `marker`, `heading > marker`, `hl`, `hl[syntax=sh-usage] metavar` and `value`, and unit 5's bare token
rules such as `punct` and `error`, which reach any scope of that name), and every widget still draws through
`set_color_path` and `get_msg_decoration`. Task 9.1 lets both ways of naming a colour work side by side; tasks 9.2 to
9.6 move one family each, with its rules, record entries and path deletions; task 9.7 removes the old setters and runs
the unit gate. "Raise the count by N" means the entry count asserted by `test_scoped_entries_look_as_recorded` grows by
N; the unit adds 135 (122 recorded entries, 13 new extras). "Add extras" means: add the rows `(id, chain, expression)`
to `EXTRAS` in `scripts/capture_theme_record` and run `uv run --no-sync python scripts/capture_theme_record` with no
argument, which appends only the new entries (the expression goes whole to today's `Theme.get_color`, and the script
stores the keys of today's tables it was computed from) and refuses to run if an existing entry differs; then raise the
number in `test_every_theme_entry_is_recorded_once` by the count added and add the ids to that test's set.
`--check`, which `poe test` runs, recomputes an extra while every key it was computed from still exists and skips it
once one is gone. So a task adds its extras before it deletes the entries they read, never drops a row from `EXTRAS`,
and its gate's `poe test` checks the record after its deletions. `<unit base>` is the commit before Task 9.1.
`TestTheme.rules` is
`_merge_rules(_slot_rules(yuio.theme.DefaultTheme.rules), {...})`; "`TestTheme` gains" a rule means it goes in that
second table. A rule for a part of a block that can hold rendered content (a question, a task, a help entry) is written
with `>`, so it reaches only the block's own part and never a message, a document or a description rendered inside;
blocks that hold plain strings only (an input, a grid, an option) keep descendant selectors. A path deletion is established
by the `git grep` its task gives over `yuio examples test 'docs/source'`; the only hits allowed to remain are the
documentation unit 11 rewrites (`yuio/theme.py`'s module docstring, `references/theming.md` in the AI guidance, the
theme pages under `docs/source`) and ids in `test/theme_record.json`.

### Task 9.1: Writes name their colour, beside the old setters

**Files:**
- Modify: `yuio/widget.py` (`RenderContext`: `_frame_cursor_color` 553, `frame` 629-772, `write` 885-1046, `write_text`
  1048-1102, `prepare` 1211, `_make_empty_canvas` 1247-1255), `CHANGELOG.md`,
  `yuio/ext/ai/_data/guidance/references/widgets.md` (64-69)
- Test: `test/test_widget.py` (new `TestWriteNamesItsColor`)

**Interfaces:**
- Consumes: `_StyleContext.get(COLOR)`, `get_color(spec)` (paths dispatched since the follow-ups), `scope`.
- Produces: `RenderContext.write(text, /, *, color: str | Color | None = None, max_width: int | None = None)` and
  `write_text(lines, /, *, color=None, max_width=None)`, with the transitional rule of Step 3.

- [ ] **Step 1: Write the failing tests**

```python
_BLUE, _BOLD = yuio.color.Color.FORE_BLUE, yuio.color.Color.STYLE_BOLD


class TestWriteNamesItsColor:
    @pytest.fixture
    def theme(self) -> yuio.theme.Theme:
        class Boxes(_TestTheme):
            rules = {"box": "red", "box mark": "green"}

        return Boxes()

    @pytest.mark.parametrize(
        ("write", "colors"),
        [
            (lambda rc: rc.write("ab"), "rr"),
            (lambda rc: rc.write("ab", color="mark"), "gg"),
            (lambda rc: rc.write("ab", color=_BOLD), "RR"),
            (lambda rc: rc.write(yuio.string.ColorizedString("a", _BLUE, "b", _BOLD, "c")), "rbR"),
            (lambda rc: rc.write_text(["ab"], color="mark"), "gg"),
            # Set the old way, a color draws as it does today, scopes or not.
            (lambda rc: (rc.set_color_path("green"), rc.write("ab"),
                         rc.write(yuio.string.ColorizedString("c", _BLUE, "d")), rc.write("e")), "gg bb"),
            (lambda rc: (rc.set_color_path("green"), rc.write("ab", color="red")), "rr"),
        ],
    )
    def test_a_write_draws_in_the_color_it_names(self, ostream, rc, write, colors):
        with rc.scope("box"):
            write(rc)
        rc.render()
        assert RcCompare.from_commands(ostream.getvalue()).colors[0][: len(colors)] == colors

    def test_a_frame_draws_in_the_open_scope(self, ostream, rc):
        with rc.scope("box"), rc.frame(0, 1):
            rc.write("ab")
        rc.write("cd")
        rc.render()
        colors = RcCompare.from_commands(ostream.getvalue()).colors
        assert (colors[0][:2], colors[1][:2]) == ("  ", "rr")
```

- [ ] **Step 2: Run them to see them fail**

Run: `uv run pytest test/test_widget.py -q -k TestWriteNamesItsColor`
Expected: the `"gg bb"` case passes already (it pins today's behaviour until 9.7 removes the setters); the cases
passing `color=` fail with `TypeError: ... unexpected keyword argument 'color'`; the bare write and the frame read
`"  "`, and the colorized-string case reads `" b#"`.

- [ ] **Step 3: Give `write` a `color` argument and a transitional rule**

`_frame_cursor_color` becomes `str | None`; `None` means no colour was set the old way in this frame. `prepare` and a
frame's entry set it to `None`, a frame still restores it on exit, the three old setters keep storing an escape code,
and `_make_empty_canvas` fills with `self._none_color`. In `write`:

```python
legacy = color is None and self._frame_cursor_color is not None
if not legacy:
    place = self.get(yuio.theme.COLOR) if color is None else self.get_color(color)
# plain text draws in `place`; for each color part `s` of a colorized string:
#   legacy: self._frame_cursor_color = code = s.as_code(cs)   (today's code)
#   else:   code = (place | s).as_code(cs)                    (nothing stored)
```

The legacy branch is today's code, including its off-canvas update. `write_text` passes `color` to each `write`. So an
unmoved widget that sets a colour and writes draws byte for byte as today; a moved widget names its colour; an unmoved
widget that writes with no colour set draws in `rc.get(COLOR)`, which stays `Color.NONE` until a coloured scope opens.
`write`'s docstring lists the three forms of `color` and says text is laid over the colour of the place; `frame`'s no
longer says it resets the colour.

- [ ] **Step 4: Document it**

`CHANGELOG.md`: an `[added]` entry: "`RenderContext.write` and `write_text` take `color=`: names of a leaf under the
open scope, or a `yuio.color.Color` laid over its color; with none, text draws in the open scope's color, and a
colorized string keeps its colors over it." `widgets.md` shows `color=None` on both.

- [ ] **Step 5: Run the gates**

Run: `poe lint`, `poe type`, `poe test`
Expected: green, `TestRenderContext` unchanged; `git status --short test/regression_data` prints nothing.

- [ ] **Step 6: Commit**

```bash
git add yuio/widget.py test/test_widget.py CHANGELOG.md yuio/ext/ai/_data/guidance/references/widgets.md
git commit -m "Let a write name its color under the open scope"
```

### Task 9.2: `Widget.run` opens `widget`, and the help moves onto scopes

**Files:**
- Modify: `yuio/widget.py` (`Widget.run` 1525-1589; `__clear_layout_cache` 1725; `__help_menu_layout` 1747;
  `__help_menu_draw` 1768: sites 1772, 1779, 1791, 1793, 1811-1813; `__help_menu_layout_inline` 1817: 1827, 1835-1838,
  1846-1849; `__help_menu_draw_inline` 1854: 1858, 1866, 1871, 1873, 1883, 1885-1888; `__prepare_groups` 1906-1945;
  `__prepare_key` 2033-2041; `_render_help_msg` 2104-2111)
- Modify: `yuio/theme.py` (`DefaultTheme.rules`; decoration tables 3216-3245, 3295-3325; `colors` 3493, 3497-3502),
  `scripts/capture_theme_record`, `test/theme_record.json`, `CHANGELOG.md`
- Test: `test/test_widget.py` (new `TestWidgetScope`, `TestKeyLabels`; `_BrightNodeTheme` 4668; `TestHelpWithDescNodes`),
  `test/test_theme.py` (`_SCOPED`, `test_every_theme_entry_is_recorded_once` 668, new `TestWidgetRules`)

**Interfaces:**
- Consumes: `write(color=)`; unit 6 renders a description's tokens as leaves under `hl[syntax=sh-usage]`.
- Produces: everything `Widget.run` draws sits under `widget`, opened once. Chains `widget help-bar action|hint` (leaves
  `kbd`, `sep`), `widget help-menu` (`heading`, `marker`, `action > kbd, sep`), labels in `kbd[key=<name>]`.
  `_render_help_msg(msg, ctx, /)`.

- [ ] **Step 1: Write the failing tests**

```python
class _Probe(yuio.widget.Widget[_t.Never]):
    node = None

    def layout(self, rc, /):
        return 1, 1

    def draw(self, rc, /):
        self.node = rc._node
        rc.write("x")


class _Keyed(yuio.widget.Widget[None]):
    def layout(self, rc, /):
        return 0, 0

    def draw(self, rc, /):
        pass

    @yuio.widget.bind("/", ctrl=True, show_in_inline_help=True)
    @yuio.widget.help(msg="find")
    def find(self):
        pass


class TestWidgetScope:
    def test_run_opens_widget_once(self, widget_checker, theme):
        theme.add_rule("widget", "red")
        probe = _Probe()
        widget_checker.expect_screen(["x".ljust(20)], colors=["r".ljust(20)])
        widget_checker.expect_widget_to_continue()
        widget_checker.check(yuio.widget.VerticalLayout(probe))
        assert (probe.node.name, probe.node.parent.parent) == ("widget", None)


class TestKeyLabels:
    def test_a_label_comes_from_its_slot_and_a_character_from_itself(self, widget_checker, theme):
        # `/` is no value a selector can test: it opens `kbd[key=/]` and falls back to itself.
        theme.add_rule("kbd[key=ctrl]", yuio.theme.KEY_LABEL("^"))
        widget_checker.expect_screen(["^/ find • f1 help".ljust(20)])
        widget_checker.expect_widget_to_continue()
        widget_checker.check(_Keyed())
```

`_BrightNodeTheme` becomes `rules = {"hl[syntax=sh-usage] value": "green", "help-bar hint": "cyan", "help-bar hint hl
*": "cyan"}`; its test keeps `"c" * 15 + " " * 25`. A twin, `_LoudNodeTheme`, has the first two rules only, and a new
test beside it, `test_a_theme_without_a_muting_rule_shows_the_nodes_colors`, expects the same screen with colours
`"cgggggcgggggccc" + " " * 25`. In `test/test_theme.py`:

```python
class TestWidgetRules:
    def test_a_description_node_is_muted_and_a_string_hint_keeps_its_tags(self):
        ctx = yuio.string.ReprContext.make_dummy(
            theme=yuio.theme.DefaultTheme(), color_support=yuio.term.ColorSupport.ANSI_256
        )
        with ctx.scope("widget"), ctx.scope("help-bar"), ctx.scope("hint"):
            hint = ctx.get(COLOR)
            code = ctx.get_color("code")
            assert (code.fore, code.bold) == (hint.fore, True)
            with ctx.scope("hl", syntax="sh-usage"):
                assert _drawn(ctx.get(COLOR)) == _drawn(hint)
                assert _drawn(ctx.get_color("metavar")) == _drawn(hint)

    @pytest.mark.parametrize(
        ("chain", "block"),
        [
            ([("widget", {}), ("help-menu", {}), ("action", {}), ("doc", {}), ("list", {}), ("item", {})], "widget"),
            ([("widget", {}), ("question", {}), ("doc", {}), ("list", {}), ("item", {})], "widget"),
        ],
    )
    def test_block_rules_do_not_reach_nested_content(self, chain, block):
        ctx = yuio.string.ReprContext.make_dummy(theme=yuio.theme.DefaultTheme())
        with contextlib.ExitStack() as stack:
            for name, attrs in [*chain, ("marker", {})]:
                stack.enter_context(ctx.scope(name, **attrs))
            names = [{part.name for part in rule.parts} for rule in ctx._node.rules]
            assert not [n for n in names if block in n]
```

Append to `_SCOPED`: `colors:menu/text`, `colors:menu/decoration`, `colors:menu/text/heading`,
`colors:menu/text/help_info:help`, `colors:menu/text/help_key:help`, `colors:menu/text/help_key:help_menu`,
`colors:menu/text/help_msg:help`, `colors:menu/text/help_sep:help`, `colors:menu/text/help_sep:help_menu`,
`unicode+ascii:menu/help/`, `extra:help-bar-hint-is-muted`, `extra:help-bar-column-sep`, `extra:help-menu-marker`.
Raise the count by 43.

- [ ] **Step 2: Run them to see them fail**

Run: `uv run pytest test/test_widget.py test/test_theme.py -q -k "TestWidgetScope or TestKeyLabels or DescNodes or TestWidgetRules or TestDefaultLook"`
Expected: FAIL: the probe draws uncoloured at the root; the label reads `C-`; both node tests draw the node blank
(today's code ignores the rules and strips the node into `menu/text/help_info:help`, which `TestTheme` lacks); the
muting test finds the `hl` scope in `primary_color`; the default-look test names `colors:menu/text`.
`test_block_rules_do_not_reach_nested_content` passes before and after: it guards how the rules are spelled.

- [ ] **Step 3: Add extras**: `("extra:help-bar-column-sep", "widget help-bar sep", "menu/text/help_sep:help")` and
  `("extra:help-menu-marker", "widget help-menu marker", "menu/decoration:help_menu")`; raise the record test by 2.

- [ ] **Step 4: Open `widget`, and draw the help on scopes**

- `Widget.run` opens `rc.scope("widget")` once, around the event loop.
- A private `_key_label(rc, key)` returns `rc.get(KEY_LABEL)` inside `rc.scope("kbd", key=key)`. `__prepare_key` builds
  the shift, ctrl and alt prefixes from it and the key as `_key_label(rc, key) or key`; `__prepare_groups` builds its
  legend and "Other Actions" labels from it.
- `__clear_layout_cache` runs at `widget`, and opens `help-menu` around `__prepare_groups` and `help-bar` around
  `__prepare_inline_help`.
- Inline help, under `help-bar`: a string title with keys renders and draws under `action`; a string with no keys and
  every description draw under `hint`, keys or not. A description is `ctx.str(title.truncate(ctx, room))`, unstripped.
  Keys draw under `action` with `color="kbd"`, their `/` with `color="sep"`; the column separator `" • "` at `help-bar`
  with `color="sep"`; the F1 entry under `action`. `__colorized_inline_help` keeps the part name beside each title.
- Help screen, under `help-menu`: the empty text and the footer glyph (`rc.get(MARKER)`) with `color="marker"`, titles
  with `color="heading"`, each entry under `action` (keys as in the bar; messages wrapped by a context made there); the
  footer's blank fill with no colour.
- `_render_help_msg(msg, ctx, /)`: `yuio.string.colorize(msg, ctx=ctx)` for a string, `ctx.str(msg)` for a description.

- [ ] **Step 5: Give the themes their rules**

`DefaultTheme.rules`: `"widget": "primary_color"`, `"widget > marker": "accent_color"`, `"help-bar > action":
"low_priority_color_b"`, `"help-bar > hint": "low_priority_color_a"`, `"help-bar > action > kbd":
"low_priority_color_a"`, `"help-bar > sep"` and `"help-bar > action > sep": "low_priority_color_b"`, `"help-menu":
MARKER(":", ascii="")`, `"help-menu > marker": "accent_color"`, `"help-menu > heading": "heading_color"`,
`"help-menu > action > sep": "secondary_color"`, one `kbd[key=<name>]: KEY_LABEL(...)` per recorded key (Unicode
baseline as the value, `ascii=` only for `arrow_*` and `space`), and:

```python
# Mutes a description in the help bar: `hl` colors it with one condition, its
# tokens with up to three (`hl[syntax=sh-usage] metavar`).
"help-bar hint hl": "regular low_priority_color_a",
"widget help-bar hint hl *": "regular low_priority_color_a",
```

Hazards: `widget marker` written as a descendant would colour every marker of a document or message rendered inside a
widget (a help message, a question), so the widget's own markers get `>` rules, here and in 9.4 and 9.5; the column
separator needs `help-bar > sep` besides the key separators' rule; `help-bar > action > kbd` overrides the implicit
`kbd` colour, which the help screen's keys keep with no rule; a rule ending in `hint *` would also mute a string hint's
colour tags. The recorded chains give a `kbd` colour tag inside an action's title the same chain as a key, so such a tag
takes the bar's key colour (no title in Yuio has one). `TestTheme` has no help colours and gains no rule.

- [ ] **Step 6: Delete the path entries nothing reads**

With the extras of Step 3 recorded, delete from `DefaultTheme.colors` `menu/text/heading` and the six
`menu/text/help_*` entries, and from both tables `menu/help/decoration` (Unicode only) and every `menu/help/key/<name>`.
`git grep -n -e "menu/text/help_" -e "menu/text/heading" -e "menu/help/" -- yuio examples test 'docs/source'` then
finds only the allowed hits. The `EXTRAS` rows stay; `--check` skips `help-bar-hint-is-muted` and
`help-bar-column-sep` from here on, because a key they were computed from is gone.

- [ ] **Step 7: Document it**

`CHANGELOG.md`, `[changed]`: "The inline help bar no longer strips a description's colors; `DefaultTheme` mutes them with
a rule on `help-bar hint hl`, and a theme that does not derive from it shows them unless it adds one. Key labels are the
`yuio.theme.KEY_LABEL` slot read in `kbd[key=<name>]`, and `Widget.run` draws inside the `widget` scope."

- [ ] **Step 8: Run the gates**

Run: `poe lint`, `poe type`, `poe test`
Expected: green; `git status --short test/regression_data` prints nothing.

- [ ] **Step 9: Commit**

```bash
git add yuio/widget.py yuio/theme.py test/test_widget.py test/test_theme.py scripts/capture_theme_record test/theme_record.json CHANGELOG.md
git commit -m "Draw the help bar and help screen under scopes inside widget"
```

### Task 9.3: `Line` and `Text` take `scope=` and keep their text by key

**Files:**
- Modify: `yuio/widget.py` (`Line` 2625-2680, `Text` 2683-2747, new private `_ScopedWidget` after `Apply` 4643),
  `yuio/io.py` (`_question_widget` 1832, `_error_widget` 1840, `_AskWidget._error` 1853), `yuio/theme.py`,
  `test/conftest.py`, `CHANGELOG.md`, `widgets.md` (200-205)
- Test: `test/test_widget.py` (`TestLine` 657, `TestText` 733, new `TestLineAndTextScopes`), `test/test_io.py` (beside
  `test_the_error_line_uses_the_theme_decoration` 5795), `test/test_theme.py` (377-412, `_SCOPED`, `TestWidgetRules`)

**Interfaces:**
- Produces: `Line(text, /, *, scope: str | None = None)` and `Text(text, /, *, scope: str | None = None)`. The scope is
  names, checked when the widget is made (`ValueError`); the widget opens it, reads `MARKER` in the innermost scope open,
  colours it with `marker`, and draws its text in the open scope's colour. `None` draws no marker; `""` opens nothing
  and reads the marker in the chain already open. `_ScopedWidget(inner, name, /, **attrs)` lays out and draws `inner`
  inside one more scope (named apart from `yuio.string._InScope`, which renders a colorable). Chains `widget question`
  and `widget question msg[tag=error]`.

- [ ] **Step 1: Write the failing tests**

```python
class _Counting:
    renders = 0

    def __colorized_str__(self, ctx):
        self.renders += 1
        return yuio.string.ColorizedString("text")


class TestLineAndTextScopes:
    @pytest.mark.parametrize("cls", [yuio.widget.Line, yuio.widget.Text])
    def test_text_is_built_again_only_when_the_key_changes(self, rc, cls):
        text = _Counting()
        widget = cls(text)
        # The scope comes before the narrow frame: leaving the frame would rebuild on width alone.
        steps = [contextlib.nullcontext(), contextlib.nullcontext(),
                 rc.scope("box"), rc.frame(0, 0, width=10)]
        for step, renders in zip(steps, [1, 1, 2, 3]):
            with step:
                widget.layout(rc)
                widget.draw(rc)
            assert text.renders == renders

    @pytest.mark.parametrize(("scope", "line"), [(None, "Text"), ("", "! Text")])
    def test_no_scope_draws_no_marker(self, widget_checker, theme, scope, line):
        theme.add_rule("widget", yuio.theme.MARKER("! "))
        widget_checker.expect_screen([line.ljust(20)])
        widget_checker.expect_widget_to_continue()
        widget_checker.check(yuio.widget.Line("Text", scope=scope))

    def test_a_scope_that_is_not_names_is_rejected(self):
        with pytest.raises(ValueError, match="not a name"):
            yuio.widget.Text("x", scope="menu/question")
```

(`test/test_widget.py` gains `import contextlib`.) The `TestLine` and `TestText` decoration tests take the `theme`
fixture, run `theme.add_rule("box", yuio.theme.MARKER("> "))` and `theme.add_rule("box > marker", "magenta")`, and
construct with `scope="box"`; their screens and colours (`"mm"`, then plain text) stay. `scope="question"` would draw
the text blue under `TestTheme`'s `widget question` rule. In `test/test_io.py`, a copy of
`test_the_error_line_uses_the_theme_decoration` named `test_the_error_line_opens_msg_error_inside_question` first runs
`theme.add_rule("widget question", MARKER("Q "))` and `theme.add_rule("question > msg[tag=error]", MARKER("E "))`, and
expects `"Q N:"`, `"> x"` and `"E Can't parse 'x' as int"`. `test_question_widget_paths_have_defaults` drops its
decoration lookups and its two `menu/decoration:question` comparisons. `test_block_rules_do_not_reach_nested_content`
gains the chains `widget question doc list item` and `widget question msg[tag=error] doc list item`, block
`"question"`. Append to `_SCOPED`:
`colors:menu/decoration:question`, `colors:menu/decoration:question/error`, `colors:menu/text:question`,
`colors:menu/text:question/error`, `unicode+ascii:menu/question/`. Raise the count by 6.

- [ ] **Step 2: Run them to see them fail**

Run: `uv run pytest test/test_widget.py test/test_io.py test/test_theme.py -q -k "KeptText or TestLine or TestText or msg_error or TestDefaultLook"`
Expected: FAIL: the tests passing `scope=` raise `TypeError: ... unexpected keyword argument 'scope'`; the kept-text
test counts `[1, 1, 1, 1]` for `Line` and `[1, 1, 1, 2]` for `Text`; the io test reads `> N:` and `▲ Can't parse`; the
default-look test names `colors:menu/decoration:question`.

- [ ] **Step 3: Replace the path parameters with `scope=`**

`Line` and `Text` drop `decoration_path` and `decoration_color_path` and keep `(key, text)`: inside `rc.scopes(scope)`
they build their text again when `rc.cache_key` differs from the kept key (`Line` in `draw`; `Text` in `layout`, which
keeps the marker too); the `text` setter clears the key. They draw `rc.write(marker, color="marker")`, then the text
with no colour. `_ScopedWidget` opens `rc.scope(name, **attrs)` around `layout` and `draw`, and passes `event` and
`help_data` through.

- [ ] **Step 4: Update the question's callers in `yuio/io.py`**

`_question_widget` returns `yuio.widget.Text(block, scope="question")`. `_error_widget` returns
`yuio.widget._ScopedWidget(yuio.widget._ScopedWidget(yuio.widget.Text(yuio.string.WithBaseColor(error,
base_color="menu/text:question/error"), scope=""), "msg", tag="error"), "question")`, typed
`yuio.widget.Widget[_t.Never]`, as `_AskWidget._error` becomes; a scope written as names cannot carry `tag=error`. The
base colour path stays for unit 10.

- [ ] **Step 5: Give the themes their rules**

`DefaultTheme.rules`: `"widget question": ["heading_color", MARKER("> ")]`, `"question > marker": "regular
secondary_color"` (today's marker never had the question's bold; it also serves the plain question's recorded
`question` marker), `"question > msg[tag=error]": ["regular error_color", MARKER("▲ ", ascii="! ")]` and
`"question > msg[tag=error] > marker": "secondary_color"`. A question holds rendered text, so all three leaf rules use
`>`. `TestTheme` gains `"widget question": "blue"`, `"question > marker": "magenta"`, `"question > msg[tag=error]":
"regular red"` and `"question > msg[tag=error] > marker": "magenta"`.

- [ ] **Step 6: Delete the path entries nothing reads**

Delete `menu/decoration:question` and `/error` from both themes, and `menu/question/decoration` and
`menu/question/decoration_error` from both tables; `git grep -n -e "menu/decoration:question" -e "menu/question/" --
yuio examples test 'docs/source'` finds only the allowed hits. `menu/text`, `menu/text:question`,
`menu/text:question/error` and `menu/text/details:question` stay: `yuio/io.py:1842`, `:1949`, `:1953`, `:2297` read
them (and `menu/text` as their prefix) until unit 10.

- [ ] **Step 7: Document it**

`CHANGELOG.md`, `[changed]`: "`yuio.widget.Line` and `Text` take `scope=` in place of `decoration_path=` and
`decoration_color_path=`: the widget opens the scope and reads its marker there. They build their text again when the
open scopes or the space change." A "Migrating to 3.0" row:

```markdown
| changed | `yuio.widget.Line(text, decoration_path=..., decoration_color_path=...)`, and the same on `Text` | `Line(text, scope="question")`; the theme gives that scope a `MARKER` and a `marker` color |
```

`widgets.md` shows `scope=None` on both.

- [ ] **Step 8: Run the gates**

Run: `poe lint`, `poe type`, `poe test`
Expected: green; `git status --short test/regression_data` prints nothing.

- [ ] **Step 9: Commit**

```bash
git add yuio/widget.py yuio/io.py yuio/theme.py test/conftest.py test/test_widget.py test/test_io.py test/test_theme.py CHANGELOG.md yuio/ext/ai/_data/guidance/references/widgets.md
git commit -m "Tell Line and Text what they are with a scope"
```

### Task 9.4: Inputs read their marker under `input`, and search rows wrap them in `search`

**Files:**
- Modify: `yuio/widget.py` (`Widget.__help_menu_event` 1706, `__help_menu_layout` 1747, footer 1806-1810;
  `Input.__init__` 2942, `layout` 3370: 3371, 3388-3390, 3399; `draw` 3415: 3416-3417; `SecretInput.__init__` 3486;
  `Choice` 4064-4120, 4188; `Multiselect` 4249-4280, 4355; `InputWithCompletion.__init__` 4383-4394), `yuio/theme.py`,
  `test/conftest.py`, `scripts/capture_theme_record`, `test/theme_record.json`, `CHANGELOG.md`, `widgets.md` (208-214,
  236)
- Test: `test/test_widget.py` (`TestInput.test_decoration` 865, `test_no_decoration` 880, new
  `TestChoice.test_the_search_row_reads_its_marker_in_search`), `test/test_theme.py` (`_SCOPED`)

**Interfaces:**
- Produces: `Input(*, text="", pos=None, placeholder="", allow_multiline=False, allow_special_characters=False)`,
  `SecretInput(*, text="", pos=None, placeholder="")`; chain `widget input` with leaves `marker`, `esc`, `error`,
  `placeholder`; a search row is `widget search input`. `_prepare_display_text` keeps its signature.

- [ ] **Step 1: Write the failing tests**

`test_decoration` sets `theme.add_rule("input", yuio.theme.MARKER("//= "))` and checks `Input()`;
`test_no_decoration` sets `MARKER("")`; both keep their screens.

```python
    def test_the_search_row_reads_its_marker_in_search(self, widget_checker, theme):
        theme.add_rule("search input", yuio.theme.MARKER("? "))
        widget_checker.key("/")
        widget_checker.expect_screen(
            [s.ljust(20) for s in ["> a", "  b", "  c", "? Filter options...", "f1 help"]]
        )
        widget_checker.expect_widget_to_continue()
        widget_checker.check(yuio.widget.Choice([yuio.widget.Option(i, s) for i, s in enumerate("abc")]))
```

Append to `_SCOPED`: `colors:menu/text/error`, `colors:menu/text/esc`, `colors:menu/text/placeholder`,
`unicode+ascii:menu/input/`, `extra:input-marker`, `extra:search-input-marker`. Raise the count by 7.

- [ ] **Step 2: Run them to see them fail**

Run: `uv run pytest test/test_widget.py test/test_theme.py -q -k "TestInput or search_row or TestDefaultLook"`
Expected: FAIL: `test_decoration` reads `> ` (the input still reads its decoration path), the search row reads
`/ Filter options...`, and the default-look test names `colors:menu/text/error`.

- [ ] **Step 3: Add extras**: `("extra:input-marker", "widget input marker", "menu/decoration:input")` and
  `("extra:search-input-marker", "widget search input marker", "menu/decoration:input")`; raise the record test by 2.

- [ ] **Step 4: Open `input`, and `search` around search rows**

`Input` and `SecretInput` drop `decoration_path`. `layout` and `draw` open `rc.scope("input")`: the marker is
`rc.get(MARKER)`; `_prepare_display_text` gets `rc.get_color("esc")`, `rc.get(COLOR)` and `rc.get_color("error")`, the
placeholder `rc.get_color("placeholder")`; `draw` writes the marker with `color="marker"` and the text with no colour.
`esc` stays a leaf of `input`, not of `error`, so a control character in the error region keeps it, as today.
`SecretInput`'s stars stay uncoloured and draw in `widget input`'s colour. `Choice` and `Multiselect` lay out
`_ScopedWidget(self.__input, "search")` and lose `search_bar_decoration_path` (overloads too); `InputWithCompletion` loses
`decoration_path` and keeps its input unwrapped; the help screen builds `Input()` and opens `search` around its
`layout` and `draw`.

- [ ] **Step 5: Rules, and the path entries nothing reads**

`DefaultTheme.rules`: `"input": MARKER("> ")`, `"search input": MARKER("/ ")`, `"input > marker": "accent_color"`
(`widget > marker` no longer reaches it), `"input esc": "white"` (today's `on_magenta` names no colour and never drew),
`"input error": "bold underline error_color"`, `"input placeholder": "secondary_color"`. An input holds only its own
plain text, so its leaf rules stay descendant; `input error` (two conditions) also wins over unit 5's bare `error` token
rule, which reaches this scope. `TestTheme` gains `"input error": "bold red"`. With the extras recorded, delete
`menu/text/esc`, `menu/text/error`, `menu/text/placeholder` from `DefaultTheme`, `menu/text/error` from `TestTheme`, and
`menu/input/decoration` and `menu/input/decoration_search` from both tables; `git grep -n -e "menu/text/esc" -e
"menu/text/error" -e "menu/text/placeholder" -e "menu/input/" -- yuio examples test 'docs/source'` finds only the
allowed hits.

- [ ] **Step 6: Document it**

`CHANGELOG.md`, `[removed]`: "`decoration_path=` is gone from `Input`, `SecretInput` and `InputWithCompletion`, and
`search_bar_decoration_path=` from `Choice` and `Multiselect`: an input reads its marker in `input`, and a search row
wraps it in `search`." A migration row with the replacement `"input": yuio.theme.MARKER("> ")` (or `"search input"`);
`widgets.md` signatures.

- [ ] **Step 7: Run the gates**

Run: `poe lint`, `poe type`, `poe test`
Expected: green; `git status --short test/regression_data` prints nothing.

- [ ] **Step 8: Commit**

```bash
git add yuio/widget.py yuio/theme.py test/conftest.py test/test_widget.py test/test_theme.py scripts/capture_theme_record test/theme_record.json CHANGELOG.md yuio/ext/ai/_data/guidance/references/widgets.md
git commit -m "Read an input's marker and colors under the input scope"
```

### Task 9.5: Grids open one scope per option

**Files:**
- Modify: `yuio/widget.py` (`Option.color_tag` docstring 3550-3557; `Grid.__init__` 3589; `layout` 3811: 3812-3820;
  `draw` 3851: 3853, 3891-3897; `_render_option` 3911-4029: 3918-3928, 3977-4027; `Choice` overloads and signature
  4063-4106 and its grid 4114; `Multiselect` 4230-4278; `InputWithCompletion` 4383-4397), `yuio/theme.py`,
  `scripts/capture_theme_record`, `test/theme_record.json`, `CHANGELOG.md`, `widgets.md` (220-236)
- Test: `test/test_widget.py` (`TestGrid.test_decoration` 2145, `test_long_decoration` 2171,
  `TestMultiselect.test_decorations` 3348, new `TestGridChains`), `test/test_theme.py` (`_SCOPED`,
  `test_every_theme_entry_is_recorded_once`)

**Interfaces:**
- Produces: `Grid(options, /, *, checkable: bool = False, default_index=0, min_rows=5)`; `Multiselect` passes
  `checkable=True`. Chains `widget grid` (`marker`, `status > number`) and `widget grid option[active][selected][kind]`
  with leaves `marker`, `prefix`, `suffix`, `aside > punct`.

- [ ] **Step 1: Write the failing tests**

The three decoration tests set rules instead of paths, and screens stay: `TestGrid.test_decoration` adds
`theme.add_rule("option[active=yes]", MARKER("=/ "))` and `test_long_decoration` `MARKER("~" * 20)`, each on a plain
`Grid`; `TestMultiselect.test_decorations` adds `"option[active=yes]": MARKER(">> ")`, `"option[selected=yes]":
CHECK_MARK("@@ ")` and `"option[selected=no]": CHECK_MARK("-")`.

```python
class TestGridChains:
    @pytest.fixture
    def theme(self) -> yuio.theme.Theme:
        class Kinds(_TestTheme):
            rules = {"option[kind=dir]": "blue", "option[selected=yes]": "green", "option[active=yes]": "red"}

        return Kinds()

    def draw(self, ostream, rc, grid) -> RcCompare:
        grid.layout(rc)
        grid.draw(rc)
        rc.render()
        return RcCompare.from_commands(ostream.getvalue())

    def test_the_cursor_and_the_tick_win_over_the_kind(self, ostream, rc):
        options = [yuio.widget.Option(s, s, color_tag="dir", selected=s == "c") for s in "abc"]
        drawn = self.draw(ostream, rc, yuio.widget.Grid(options))
        assert [line[2] for line in drawn.colors[:3]] == ["r", "b", "g"]

    @pytest.mark.parametrize(("checkable", "screen"), [(True, ["> ○ a", "  ◉ b"]), (False, ["> a", "  b"])])
    def test_check_marks_show_only_where_options_can_be_ticked(self, ostream, rc, checkable, screen):
        options = [yuio.widget.Option(s, s, selected=s == "b") for s in "ab"]
        drawn = self.draw(ostream, rc, yuio.widget.Grid(options, checkable=checkable))
        assert [line.rstrip() for line in drawn.screen[:2]] == screen
```

Append to `_SCOPED`: `colors:menu/decoration/`, `colors:menu/decoration:choice/`, `colors:menu/text/comment`,
`colors:menu/text/comment:choice/`, `colors:menu/text/prefix:choice/`, `colors:menu/text/suffix:choice/`,
`colors:menu/text:choice/`, `unicode+ascii:menu/choice/` and the eight extras of Step 3. Raise the count by 40.

- [ ] **Step 2: Run them to see them fail**

Run: `uv run pytest test/test_widget.py test/test_theme.py -q -k "TestGrid or TestMultiselect or TestDefaultLook"`
Expected: FAIL: the check-mark test raises `TypeError: ... unexpected keyword argument 'checkable'`; the kind test
reads `[" ", " ", " "]`; the decoration tests draw today's default glyphs; the default-look test names an option entry.

- [ ] **Step 3: Add extras: what an option and the empty grid ignore today**; raise the record test by 8.

| Id (`extra:` …) | Chain | Path giving today's value |
| --- | --- | --- |
| `empty-grid-marker` | `widget grid marker` | `menu/decoration:choice` |
| `active-option-marker` | `widget grid option[active=yes] marker` | `menu/decoration:choice/active/none` |
| `option-marker-ignores-kind` | `widget grid option[kind=block_device] marker` | `menu/decoration:choice/normal/block_device` |
| `option-punct-ignores-kind` | `widget grid option[kind=block_device] aside punct` | `menu/decoration/comment:choice/normal/block_device` |
| `active-option-ignores-kind` | `widget grid option[active=yes][kind=block_device]` | `menu/text:choice/active/block_device` |
| `selected-option-ignores-kind` | `widget grid option[selected=yes][kind=dir]` | `menu/text:choice/normal/selected` |
| `active-selected-option-ignores-kind` | `widget grid option[active=yes][selected=yes][kind=block_device]` | `menu/text:choice/active/selected` |
| `selected-option-aside-ignores-kind` | `widget grid option[selected=yes][kind=original] aside` | `menu/text/comment:choice/normal/selected` |

- [ ] **Step 4: Open one scope per option**

`Grid` drops its three decoration paths and gains `checkable`; `layout` and `draw` open `rc.scope("grid")`. `layout`
reads the glyphs once at the record's chains and keeps them: `MARKER` under `option[active=yes]` and, when
`checkable`, `CHECK_MARK` under `option[selected=yes]` and `option[selected=no]`. `_render_option` opens:

```python
with rc.scope(
    "option",
    active="yes" if is_active else None,
    selected="yes" if option.selected else "no" if self.__checkable else None,
    kind=None if option.color_tag == "none" else option.color_tag,
):
```

and under it writes the active marker with `color="marker"` (its blank with no colour), the check mark and its padding
with `color="marker"` when `checkable`, the prefix with `color="prefix"`, the text and padding with no colour, the
suffix with `color="suffix"`, and a comment under `rc.scope("aside")` with `" ["` and `"]"` in `color="punct"`. The
empty grid writes its text with `color="marker"`; the page line opens `status`, its numbers `color="number"`.
`Option.color_tag`'s docstring says the tag opens `option[kind=<tag>]`.

- [ ] **Step 5: Give the default theme its option rules, in this order**

```python
# Kind, then tick, then cursor: rules with as many conditions apply in the order
# written, so the option under the cursor loses its kind color, and a ticked
# option shows the tick's.
"option[kind=dir]": "blue",  # exec red, symlink magenta, socket green, pipe yellow,
                             # block_device "cyan bold", char_device "yellow bold"
"option[selected=yes]": ["accent_color_2 bold", CHECK_MARK("◉ ", ascii="* ")],
"option[active=yes]": ["regular accent_color", MARKER("> ")],
"option[selected=no]": CHECK_MARK("○ ", ascii="- "),
"option[active=yes][selected=yes]": "bold",
"option marker": "regular primary_color",
"option[selected=yes] marker": "accent_color_2 bold",   # prefix and suffix: the same
"option[active=yes] marker": "accent_color",            # three rules, with
"option[active=yes][selected=yes] marker": "bold",      # "option prefix": "primary_color"
"option aside": "accent_color_2",
"option[kind=original] aside": "success_color",
"option[kind=corrected] aside": "error_color",
"option[selected=yes] aside": "accent_color_2",
"option aside punct": "regular secondary_color",
"option[selected=yes] aside punct": "bold",
"grid > marker": "accent_color",
"grid status": "low_priority_color_b",
"grid status number": "low_priority_color_a",
```

Hazards: kind, selected, active is the only order of the three two-condition families that reproduces today, and the
`selected` rules of `marker`, `prefix` and `suffix` come before the `active` ones; `regular` in `option[active=yes]`,
`option marker` and `option aside punct` cancels the bold of `block_device` and `char_device`, which today's decoration
paths never took. `option aside punct` (three conditions) wins over unit 5's bare `punct` token rule, which reaches
the brackets too. `grid > marker` colours the empty grid's text. The option and grid rules stay descendant: an option
draws only plain strings (`display_text`, its prefix, suffix and comment are `str`), and a grid holds only options and
its page line, so no rendered content can open a scope inside them. `TestTheme` has no menu colours and gains no rule.

- [ ] **Step 6: Delete the path entries nothing reads**

With the extras of Step 3 recorded, delete from `DefaultTheme.colors` `menu/text/comment`, every `:choice` entry,
`menu/decoration`, `menu/decoration/comment`, and from both tables `menu/choice/decoration/*`. `git grep -n -e ":choice"
-e "menu/decoration" -e "menu/choice/" -e "menu/text/comment" -- yuio examples test 'docs/source'` finds only the
allowed hits. The `EXTRAS` rows stay; `--check` skips the option and marker extras from here on.

- [ ] **Step 7: Document it**

`CHANGELOG.md`, `[removed]`: "`Grid`, `Choice`, `Multiselect` and `InputWithCompletion` lose their `*_decoration_path=`
parameters; `Grid(checkable=True)` shows check marks, which `Multiselect` passes. Each option opens
`option[active][selected][kind]`, with `kind` from `Option.color_tag`." A migration row (replacement: rules on
`option[active=yes]` with `MARKER`, on `option[selected=yes]` and `option[selected=no]` with `CHECK_MARK`); `widgets.md`
signatures.

- [ ] **Step 8: Run the gates**

Run: `poe lint`, `poe type`, `poe test`
Expected: green; `git status --short test/regression_data` prints nothing.

- [ ] **Step 9: Commit**

```bash
git add yuio/widget.py yuio/theme.py test/test_widget.py test/test_theme.py scripts/capture_theme_record test/theme_record.json CHANGELOG.md yuio/ext/ai/_data/guidance/references/widgets.md
git commit -m "Open one scope per grid option and read its marks from slots"
```

### Task 9.6: Tasks draw under `task[status=…]` and the bar reads its slots

**Files:**
- Modify: `yuio/widget.py` (`Task.__init__` 4736-4737; `comment` 4882; `_format_task` 4890: 4900-4909;
  `_format_task_msg` 4913; `_format_task_comment` 4931; `_draw_task` 4951: 4961; `_draw_task_progress` 4965: 4972-4984;
  `_draw_task_progressbar` 4987-5065; `LogTask.draw` 5117), `yuio/theme.py` (`DefaultTheme.colors` 3441-3452, 3538;
  `for_term` 3616-3619; both tables: `task`, `progress_bar/*`, `spinner/*`), `test/conftest.py` (`TestTheme` 43-50),
  `scripts/capture_theme_record` (`EXTRAS`, `RENAMED`), `test/theme_record.json`, `examples/cookbook/custom_task.py`,
  `CHANGELOG.md`, `yuio/ext/ai/_data/guidance/references/io-tasks.md` (195-217)
- Test: `test/test_widget.py` (new `TestTaskWidget`), `test/test_io.py` (7668-7672, 8665-8717), `test/test_theme.py`
  (572-627, `_SCOPED`)

**Interfaces:**
- Produces: a `Task` opens `task[status=<status>]` itself in `draw` and `__colorized_str__`, with leaves `marker`, `sep`,
  `progress`, `aside`, `bar > done, pending`; `LogTask` draws its log lines after that scope closes. Colours
  `term_<name>`. `DefaultTheme`'s `task` rule is `heading_color`, which is bold.

- [ ] **Step 1: Write the failing tests**

```python
class TestTaskWidget:
    @pytest.fixture
    def theme(self) -> yuio.theme.Theme:
        class Statuses(_TestTheme):
            rules = {
                "task[status=running]": "red",
                "task[status=done]": ["green", yuio.theme.MARKER("+ ")],
                "task > bar > done": ["bold", yuio.theme.GRADIENT("#ff0000", "#0000ff")],
            }

        return Statuses()

    def test_the_message_follows_the_status(self, ostream, rc):
        task = yuio.widget.Task("message")
        for status, colors in [("RUNNING", "rrrrrrr"), ("DONE", "ggggggg")]:
            task.status = yuio.widget.Task.Status[status]
            rc.prepare()
            task.draw(rc)
            rc.render()
            drawn = RcCompare.from_commands(ostream.getvalue())
            assert (drawn.screen[0][2:9], drawn.colors[0][2:9]) == ("message", colors)

    def test_a_printed_task_reads_its_marker_in_its_status(self, theme):
        task = yuio.widget.Task("message")
        task.status = yuio.widget.Task.Status.DONE
        ctx = yuio.string.ReprContext.make_dummy(theme=theme)
        assert str(ctx.str(task)) == "+ message - done"

    @pytest.mark.parametrize("gradient", [True, False])
    def test_the_bar_lays_its_gradient_over_the_done_color(self, term, theme, gradient):
        rc = yuio.widget.RenderContext(term, theme if gradient else _TestTheme())
        rc._override_wh = (20, 5)
        rc.prepare()
        task = yuio.widget.Task("t")
        task.status = yuio.widget.Task.Status.RUNNING
        task.progress(1.0)
        task.draw(rc)

        def code(hex: str) -> str:
            color = yuio.color.Color.fore_from_hex(hex) | yuio.color.Color.STYLE_BOLD
            return color.as_code(term.color_support)

        ends = [code("#ff0000"), code("#0000ff")] if gradient else [rc._none_color] * 2
        assert [rc._colors[0][0], rc._colors[0][4]] == ends
```

In `test/test_io.py`: `test_a_theme_given_to_a_later_setup_redraws_the_tasks_on_screen` uses
`other_theme.add_rule("task[status=running]", yuio.theme.SPINNER("@"))`; the two progress-bar tests use
`theme.add_rule("task > bar", [BAR_START("["), BAR_END("]"), BAR_DONE(">"), BAR_PENDING("."), BAR_TRANSITION("")])`
(the second with `BAR_TRANSITION("9876543210")`); screens unchanged. In `test/test_theme.py`, the four `for_term` tests
read `theme.resolve_color("term_bright_blue")`, `"term_bright_magenta"` and `"term_red"`, same expected values, and
`test_block_rules_do_not_reach_nested_content` gains the chains `task[status=done] pane msg[tag=info]` and
`task[status=running] pane doc list item`, block `"task"` (written as descendants, two task rules would match each).
Append to `_SCOPED`: `colors:task`, `colors:task/comment`, `colors:task/decoration`, `colors:task/decoration:done`,
`colors:task/decoration:error`, `colors:task/decoration:running`, `colors:task/heading`, `colors:task/progress`,
`colors:task/progressbar/`, `colors:term/`, `unicode+ascii:progress_bar/`, `unicode+ascii:spinner/`,
`unicode+ascii:task`, `extra:task-bar-ignores-task`. Raise the count by 39.

- [ ] **Step 2: Run them to see them fail**

Run: `uv run pytest test/test_widget.py test/test_io.py test/test_theme.py -q -k "TestTask or progressbar or later_setup_redraws or lightness or dark_theme or light_theme or term_colors or TestDefaultLook"`
Expected: FAIL: the message draws with no colour; the printed task reads `> message - done`; the gradient case reads
`_none_color` for both cells; the bar and spinner tests in `test/test_io.py` draw today's glyphs; `resolve_color(
"term_bright_blue")` is `<Color>`. The flat-bar case and the two new nested chains pass before and after.

- [ ] **Step 3: Add an extra**: `("extra:task-bar-ignores-task", "task[status=running] bar",
  "task/progressbar:running")`; raise the record test by 1.

- [ ] **Step 4: Draw a task under its status**

- `_draw_task` opens `rc.scope("task", status=self.status.value)`. The indicator is `SPINNER_STATIC` when not running,
  or a frame of `SPINNER` (`frames[rc.spinner_state % len(frames)]`) when running with no usable bar, both with
  `color="marker"`, then `" "` with `color="sep"`. `" - "` and `"/"` use `color="sep"`; the status word and the figures
  `color="progress"`.
- The bar opens `bar` and reads `BAR_START`, `BAR_END`, `BAR_DONE`, `BAR_PENDING`, `BAR_TRANSITION` there; the spinner
  is used when there is no progress, the width left is at most 1, or a cell glyph is empty, as today. Caps draw with no
  colour. Done and transition cells draw under `done`, pending cells under `pending`. Each part reads `GRADIENT` and
  makes `lerp = Color.lerp(start, end)` from the bare ends; `write(color=...)` lays each colour over the part's scope
  once, so the ends are not laid over `rc.get(COLOR)` first. When `lerp(0) == lerp(1)` (no gradient set, equal ends, or
  ends a terminal cannot blend, for which `Color.lerp` returns its first colour), the part writes its whole run of cells
  as one string with `color=lerp(0)`; otherwise it writes cell `i` with `color=lerp(i / (total_width - 1))`. The
  transition cell takes the done part's colour at its position. The canvas gets the same codes as today's per-cell
  `set_color`, so the output bytes do not change.
- For the benchmark's `tasks` workload (a `DefaultTheme` never adapted to a palette, so both parts are flat), a
  task-frame then costs 4 scope opens (`task[status=running]`, `bar`, `done`, `pending`), 7 slot reads, one `cache_key`
  comparison and about 10 writes (the caps, one run per part, the separator, the kept message, `" - "`, the figures and
  `"/"`) with 4 overlays, where today it pays 15 per-cell `set_color` calls, about 8 `set_color_path` lookups, 4 path
  lookups for the gradient ends and 7 decoration lookups. On a true-colour terminal with a palette, the done part keeps
  one write and one overlay per cell.
- The message and the comment are kept with the `cache_key` they were built under (`comment()` clears the comment's).
  The message is `colorize(self._msg, *self._args, ctx=ctx).with_base_color(ctx.get(COLOR))` under `task[status=…]`;
  the comment is built and drawn under `task[status=running] aside`. The live row keys on `rc.cache_key`, the printed
  line on `ctx.cache_key`.
- `_format_task` opens the same scope on `ctx`: `MARKER` in `marker`, the message, `" - "` in `sep`, the status word in
  `progress`, and a trailing `sep` colour with no text, as today.
- `LogTask.draw` draws its lines after `_draw_task` returns: under `task[status=…]` they would take the heading's bold.

- [ ] **Step 5: Rules, and the terminal colours renamed**

`DefaultTheme.colors` replaces the 18 `term/<name>` entries with `term_<name>: Color.NONE`, and `for_term` sets
`term_<name>`. In the same step, fill `RENAMED` in `scripts/capture_theme_record` with the 18 renamed keys, each
`term_<name>` mapped to the recorded id `colors:term/<name>` it continues (for all of `yuio.theme._COLOR_NAMES`), as rows
of the form `"term_black": "colors:term/black"`; both modes of the script and `test_every_theme_entry_is_recorded_once` then read a
`term_<name>` key as that entry, whose chain and baselines already match. `DefaultTheme.rules`:

```python
"task": ["heading_color", MARKER("> "), SPINNER_STATIC("⣿", ascii=">")],
"task[status=running]": SPINNER("⣤⣤⣤⠶⠛⠛⠛⠶", ascii="|||/-\\"),
"task > marker": "heading_color accent_color",
"task[status=running] > marker": "accent_color",
"task[status=done] > marker": "success_color",
"task[status=error] > marker": "error_color",
# `task` is bold; its parts never were.
"task > sep": "regular secondary_color",
"task > progress": "regular secondary_color",
"task > aside": "regular primary_color",
"task > bar": [
    "regular secondary_color",
    BAR_START("", ascii="["), BAR_END("", ascii="]"),
    BAR_DONE("■", ascii="-"), BAR_PENDING("□", ascii=" "), BAR_TRANSITION("", ascii=">"),
],
"task > bar > done": ["accent_color", GRADIENT("term_bright_blue", "term_bright_magenta")],
"task > bar > pending": "secondary_color",
```

A task's pane holds messages and documents, so every leaf rule of `task` is written with `>`: as a descendant,
`task marker` and `task[status=done] marker` would colour a message's or a list's marker in the pane, with a foreground
nothing can cancel.

`GRADIENT` parses its ends as names and resolves them through the theme's colours when the slot is read, so it cannot
name `term/bright_blue`: the rename is what lets the rule reach the terminal's colours. Those are `Color.NONE` unless
the terminal reports true colour and a palette, so elsewhere both ends land on `bar done`'s magenta, as the record
says. `TestTheme` moves its spinner from its tables to `"task[status=running]": SPINNER("⣿", ascii="#")`;
`_merge_rules` keeps both declarations of that selector, and the later one, `TestTheme`'s, wins.

- [ ] **Step 6: Move the custom task example, and document it**

`examples/cookbook/custom_task.py` opens `rc.scope("task", status="running")` in `draw`, reads `rc.get(yuio.theme.SPINNER)`,
writes the frame with `color="marker"`, `" | "` with `color="sep"`, each name with no colour; its theme becomes
`rules = {"task[status=running]": yuio.theme.SPINNER("⠋⠙⠹⠸⠼⠴⠦⠧⠇⠏", ascii="|-+x*")}`; its `# [n]_` markers stay.
`io-tasks.md`'s copy of the sample changes the same way. `CHANGELOG.md`, `[changed]`: "A task draws under
`task[status=<status>]` and builds its message again when its status changes. The progress bar reads
`yuio.theme.BAR_START`, `BAR_END`, `BAR_DONE`, `BAR_PENDING`, `BAR_TRANSITION` and `GRADIENT`, and the colors
`term/<name>` are named `term_<name>`."

- [ ] **Step 7: Delete the path entries nothing reads**

With the extra of Step 3 recorded, delete from `DefaultTheme.colors` `task/decoration`,
`task/decoration:{running,done,error}`, the four `task/progressbar...` entries, `task/heading`, `task/progress`,
`task/comment` and the 18 `term/<name>`; from both tables `task`, `progress_bar/*`, `spinner/pattern`,
`spinner/static_symbol`; `spinner/pattern` from `TestTheme`'s tables. `git grep -n -e '"task/' -e "term/" -e
"progress_bar/" -e "spinner/" -- yuio examples test 'docs/source'`, run after Step 6, finds besides the allowed hits
`task/log` and `task/hole` (`yuio/io.py`, unit 10) and the entries that `examples/theme.py`,
`examples/docs/themes_progress_bars.py`, `examples/docs/themes_accent_colors.py` and `docs/source/_tapes/theme.json`
set but nothing reads from here on; unit 11 converts them (see the notes). `task` and `task/log` stay for unit 10.

- [ ] **Step 8: Run the gates**

Run: `poe lint`, `poe type`, `poe test`
Expected: green; `git status --short test/regression_data` prints nothing.

- [ ] **Step 9: Commit**

```bash
git add yuio/widget.py yuio/theme.py test/conftest.py test/test_widget.py test/test_io.py test/test_theme.py scripts/capture_theme_record test/theme_record.json examples/cookbook/custom_task.py CHANGELOG.md yuio/ext/ai/_data/guidance/references/io-tasks.md
git commit -m "Draw tasks under their status and read the progress bar from slots"
```

### Task 9.7: The drawing context drops its current colour

**Files:**
- Modify: `yuio/widget.py` (`RenderContext`: `_frame_cursor_color`, `frame` 629-772 and its example 726,
  `set_color_path` 851, `set_color` 861, `reset_color` 869, `get_msg_decoration` 877, `write` 885-1046, `prepare` 1211),
  `examples/widgets/help.py` (58-63), `CHANGELOG.md`, guidance `widgets.md` (64-90), `io-tasks.md` (215-218),
  `theming.md` (270-279), `docs/plans/theme-scopes-and-selectors/artifacts/benchmark-baseline.md`
- Test: `test/test_widget.py` (`test_set_color_path` 292, `test_set_color` 321, `test_frame_write` 443,
  `test_write_text_colors` 566, `TestWriteNamesItsColor`)

**Interfaces:**
- Produces: this unit's contract: no `set_color_path`, `set_color`, `reset_color`, `get_msg_decoration` on
  `RenderContext`; a frame saves and restores geometry only.

- [ ] **Step 1: Write the failing tests**

`test_set_color_path` and `test_set_color` pass `color="red"` (or the `Color` values) to each write instead of the
setters, with the same expected colours. `test_frame_write` drops its `set_color` line and writes `"@"` with
`color=yuio.color.Color.FORE_BLACK`, keeping its expected `" k"`. `test_write_text_colors` calls
`rc.write_text([["Hello", yuio.color.Color.FORE_RED, ","], "world!"], color="green")` and now expects rows 1 and 2 to be
`" gggggr".ljust(20)` and `" gggggg".ljust(20)`: the `"+"` after it no longer inherits the red the string left, a
recorded expectation the write contract changes by design (listed in the notes). `TestWriteNamesItsColor` drops its two
cases that call `set_color_path`. Add:

```python
    def test_the_context_has_no_color_setters_or_decoration_lookup(self):
        for name in ("set_color_path", "set_color", "reset_color", "get_msg_decoration"):
            assert not hasattr(yuio.widget.RenderContext, name)
```

- [ ] **Step 2: Run them to see them fail**

Run: `uv run pytest test/test_widget.py -q -k "TestRenderContext or TestWriteNamesItsColor"`
Expected: FAIL in `test_the_context_has_no_color_setters_or_decoration_lookup` only; the rewritten tests pass already, since `color=` exists from
Task 9.1.

- [ ] **Step 3: Remove the setters and the transitional branch**

Delete the four methods, `_frame_cursor_color`, the legacy branch of `write` and the colour save in `frame`. The `frame`
example writes `rc.write("Small heading", color="bold")`; `examples/widgets/help.py` writes `self._last_action` with
`color="code"` and drops `reset_color`.

- [ ] **Step 4: Document it**

`CHANGELOG.md`, `[removed]`: "`RenderContext.set_color_path`, `set_color`, `reset_color` and `get_msg_decoration` are
gone, and a frame no longer saves or resets a color: pass `color=` to `write`, and read a decoration with
`rc.get(slot)`." Two migration rows: the three setters, replaced by `rc.write(text, color=...)`; `get_msg_decoration(name)`,
replaced by `rc.get(yuio.theme.MARKER)` or the slot that names the decoration. Guidance: `widgets.md` drops the setters,
adds `get(slot)` and says a frame resets the cursor only; `io-tasks.md` updates its member list; `theming.md`'s gradient
sample reads `rc.get(yuio.theme.GRADIENT)` under `task bar done` and writes each cell with `color=`.

- [ ] **Step 5: Run the unit gate**

Run: `poe lint`; `poe type`; `poe test`; `uv run --isolated --no-default-groups --group test --python 3.10 pytest test/test_widget.py test/test_theme.py test/test_io.py -x -q` and the same with `--python 3.15t`; `poe doc`; `git diff --stat <unit base> -- test/regression_data`; `uv run --no-sync python scripts/capture_theme_record --check`
Expected: green; the diff prints nothing; the check reports no entry that differs and none unrecorded. Without `vhs`,
say so in the report.

- [ ] **Step 6: Take the numbers**

Run three times each, alternating, pinned as the baseline file says:
`taskset -c 4 uv run --no-sync python scripts/bench_theme --repeat 15` and
`taskset -c 4 uv run --isolated --no-default-groups --python 3.10 python scripts/bench_theme --repeat 15`. Append them
under `## After unit 9` with the commit. A workload whose median is above the top of its band blocks the unit. For
`tasks` and `choice`, first check that Task 9.6 writes a flat bar part as one run and that `Grid` reads its glyphs once
per layout; if they do and a median is still above its band, stop, profile the workload with `cProfile` on the pinned
core, and hand the numbers and the profile to `software-architect`, as the plan's performance rule says. Nothing under
the feature plan's "Deferred (YAGNI)" reopens without that hand-off.

- [ ] **Step 7: Commit**

```bash
git add yuio/widget.py test/test_widget.py examples/widgets/help.py CHANGELOG.md yuio/ext/ai/_data/guidance/references docs/plans/theme-scopes-and-selectors/artifacts/benchmark-baseline.md
git commit -m "Remove the current color from the drawing context"
```
