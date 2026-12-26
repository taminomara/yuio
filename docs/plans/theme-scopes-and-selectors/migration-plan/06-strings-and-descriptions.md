# Theme Scopes and Selectors, Unit 6, Strings and Descriptions: Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Move string formatting onto scopes: text takes the colour of the place it is put in, inline tags and helper colours open scopes, and rulers, cut text, reprs and description nodes read scopes and slots.

**Architecture:** `ReprContext.str`, `repr`, `convert` and `hl` lay the open scope's colour under what they return. `colorize` becomes one pass in which a tag's body opens scopes around its content and arguments. One private method carries the bridge for bodies that still name a path. `Hr` and wrapping read the `RULER` and `OVERFLOW` slots.

**Tech Stack:** Python 3.10 to 3.15 including the free-threaded 3.15t build; `typing-extensions` only at runtime; pytest with pytest-regressions and Sybil; pyright (strict), ty, pyrefly; ruff; poethepoet; tox; uv.

**Spec:** `docs/plans/theme-scopes-and-selectors/feature-implementation-plan.md` and `docs/plans/theme-scopes-and-selectors/feature-specification.md`, with the decision logs under `artifacts/`, the vocabulary in `artifacts/scope-model.md` and the record in `test/theme_record.json`. This is one of eight unit plans; [`00-overview.md`](00-overview.md) says how they fit together and where they depart from the feature plan.

**Planning notes:** [`notes/06-strings-and-descriptions.md`](notes/06-strings-and-descriptions.md) records the interfaces between this unit and the others, its record items, the entries it deletes, the decisions made while planning and the probes behind them.

## Global Constraints

The section "Global Constraints" of [`00-overview.md`](00-overview.md) binds every task of this plan. Read it before the first task, and hand it to every implementer and reviewer. Its "Record bookkeeping" table gives the value the two counts in `test/test_theme.py` must have after each task.

## Review Focus

Inputs and conditions in this unit's area that the spec implies and that are most likely to bite, each with the test that pins it.

1. A `%` argument inside a tag renders with the tag's scopes open, and a failure halfway leaves the context where it was:
   `TestColorizeScopes::test_a_tag_renders_its_arguments_with_its_scopes_open` and `::test_spans_arguments_and_failures`.
2. A ruler's message keeps the colour of its place while the ruler takes `hr[weight]`, for any weight:
   `TestRulerAndOverflow::test_a_ruler_reads_its_parts_and_color_under_hr_weight` (the message inside `q`, weight 9) and
   the existing `TestHr` weight-0 case.
3. A colorized object nested in a highlighted repr is drawn in the place, not in the code colour:
   `TestReprScopes::test_a_nested_colorized_object_is_drawn_in_the_place`.

---

## Unit 6: Strings and descriptions

This unit moves `yuio/string.py` and `yuio/desc.py` onto scopes and rewrites the 16 colour-path tags in `yuio/cli.py`.
It starts after unit 5: `highlight(code, ctx, /, *, syntax)` opens `hl[syntax=…]`; `DefaultTheme.rules` holds the `hl`
family: `"hl": "primary_color"` from `msg/text:code`, token rules with no `hl` part (`punct`, `type`, `kwd`, …), and
`hl[syntax=sh-usage] metavar` and `value`; `TestTheme` has no `hl` rule; `ReprContext.hl` and `_print_plain` highlight inside a tint of
`self._base_color`. Afterwards, what a string context returns takes the colour of its place, `colorize` is one pass,
helper colour arguments open scopes, reprs and description nodes read leaves under `hl[syntax=…]`, `Hr` reads `RULER`,
cut text reads `OVERFLOW`, and the `hr/…` and `overflow` decorations are gone. The unit's whole bridge is one private
method, `ReprContext._color_scope`. Each task adds the `CHANGELOG.md` line its Step 3 quotes.

### Task 6.1: Placed text takes the colour of its place, and helper colours open scopes

**Files:**
- Modify: `yuio/string.py`: `ReprContext.repr` (2448), `str` (2489), `convert` (2530), `hl` (2715), new `_convert` and
  `_color_scope` beside `get_color` (2339); `_percent_format_repl` (1396; 1416, 1426, 1436, 1443), `_unwrap_base_color`
  (1448), `_percent_format_repl_str` (1520), `_format_interpolation` (1549); `_JoinBase._render` (3337) and its callers
  (3415, 3453); `WithBaseColor` (3989, 4003). `CHANGELOG.md`; `yuio/ext/ai/_data/guidance/references/strings.md` (98-107).
- Test: `test/test_string.py` (new `TestPlacement`; import `TestTheme` from `.conftest`).

**Interfaces:**
- Consumes: `_StyleContext.scopes`, `get`; `_Compiled.names_scopes`.
- Produces: `str`, `repr`, `convert`, `hl` return their result laid over `self.get(COLOR)`. `ReprContext._convert(value,
  conversion, format_spec=None, /, *, multiline=None, highlighted=None, width=MISSING, max_depth=None)` is today's
  `convert`, unlaid. `ReprContext._color_scope(spec: str | Color | None, /) -> ContextManager[None]`.
  `WithBaseColor(msg, /, *, base_color: str | Color | None)`. `_JoinBase._render(ctx, to_str)`.
  `_unwrap_base_color(x, ctx) -> tuple[object, Color | None]`.

- [ ] **Step 1: Write the failing tests**

```python
class TestPlacement:
    @pytest.mark.parametrize("theme", [yuio.theme.DefaultTheme, TestTheme])
    def test_at_the_root_the_place_adds_nothing(self, theme):
        ctx = ReprContext.make_dummy(theme=theme())
        assert ctx.get(COLOR) == Color.NONE
        assert list(ctx.str("x")) == [Color.NONE, "x"]

    def test_what_the_context_returns_is_laid_over_the_open_scope(self):
        ctx = make_ctx({"a": "bold"})
        with ctx.scope("a"):
            assert list(ctx.str(_s(RED, "r", Color.NONE, "n"))) == [BOLD | RED, "r", BOLD, "n"]
            assert list(ctx.repr("x")) == [BOLD, "'x'"]
            assert _join_consecutive_strings(ctx.convert("x", "s", "<3")) == [BOLD, "x  "]
            assert list(ctx.hl("x")) == [BOLD, "x"]
        with ctx.scopes(GREEN):
            assert list(ctx.str("x")) == [GREEN, "x"]

    def test_helper_colors_open_names_or_take_a_color(self):
        ctx = make_ctx({"a": "bold", "a red": "dim", "a code": "dim"}, colors={**PALETTE, "code": GREEN})

        def based(color):
            return list(ctx.str(yuio.string.WithBaseColor("x", base_color=color)))

        with ctx.scope("a"):
            assert based("red") == [BOLD | RED | DIM, "x"]
            assert based(GREEN) == [BOLD | GREEN, "x"]
            assert based(None) == [BOLD, "x"]
            joined = list(ctx.str(yuio.string.JoinStr(["a", "b"])))
        assert joined == [BOLD | GREEN | DIM, "a", BOLD, ", ", BOLD | GREEN | DIM, "b"]
        arg = yuio.string.WithBaseColor(yuio.string.Printable(10), base_color="red")
        assert list(_s("%d").percent_format(arg, ctx)) == [RED, "10"]

    def test_a_helper_color_path_is_laid_over_the_open_scope(self):
        ctx = make_ctx({"a": "bold"}, colors={**PALETTE, "msg/text:info": BLUE})
        with ctx.scope("a"):
            parts = list(ctx.str(yuio.string.WithBaseColor("x", base_color="msg/text:info")))
        assert parts == [BOLD | BLUE, "x"]
```

`test_a_helper_color_path_is_laid_over_the_open_scope` tests the bridge; unit 11 deletes it with `_color_scope`.

- [ ] **Step 2: Run them to see them fail**

Run: `uv run pytest test/test_string.py -x -q -k TestPlacement`
Expected: FAIL in `test_what_the_context_returns_is_laid_over_the_open_scope`: `ctx.str` returns `[RED, "r", Color.NONE,
"n"]`.

- [ ] **Step 3: Lay the place under results and route helper colours through scopes**

- `repr`, `str`: `self._print(...).with_base_color(self.get(yuio.theme.COLOR))`. `_convert` is today's `convert` body
  calling `self._print` where it called `self.repr`/`self.str`; `convert` lays `self._convert(...)`, after its padding;
  `hl` lays both branches. `_percent_format_repl_str` and `_format_interpolation` call `ctx._convert`: both lay the
  colour at the format position already, so an argument is laid once, as today.
- `_color_scope(spec)`: `None`, a `Color`, or a string `self._node._compiled.names_scopes` accepts goes to
  `self.scopes(spec)`; any other string (an old path or a colour code) opens a tint of `self.theme.get_color(spec)`.
- `WithBaseColor.__colorized_str__`: `with ctx._color_scope(self._base_color): return ctx.str(self._msg)`.
  `_render(ctx, to_str)` renders each element inside `ctx._color_scope(self._color)`; separators, the fallback and the
  limit message are appended with no colour, as today. `_unwrap_base_color(x, ctx)` opens the wrappers' scopes,
  outermost first, and returns `ctx.get(COLOR)` read inside the innermost (or `None`); `_percent_format_repl` lays it
  over the colour at the position, with no `ctx.to_color`.
- Docstrings (`WithBaseColor.base_color`, `color` of `JoinStr`/`JoinRepr`, `:returns:` of the four methods) and the
  `WithBaseColor` and join rows of `strings.md`: names open as scopes, a `Color` is laid over the open scope's colour,
  `None` adds nothing, a colour path still works until a later release. Changelog: "[changed] `ReprContext.str`,
  `repr`, `convert` and `hl` lay the color of the scope open in the context under what they return. `base_color=` on
  `WithBaseColor` and `color=` on `JoinStr`, `JoinRepr`, `And` and `Or` take color names, which open scopes a theme
  rule can restyle by context, or a `Color`; `None` adds nothing."

- [ ] **Step 4: Run the gates**

Run: `poe lint`, `poe type`, `poe test`
Expected: green; `git status --short test/regression_data` prints nothing.

- [ ] **Step 5: Commit**

```bash
git add yuio/string.py test/test_string.py CHANGELOG.md yuio/ext/ai/_data/guidance/references/strings.md
git commit -m "Lay the color of the open scope under text the repr context returns"
```

### Task 6.2: `colorize` reads a message in one pass

**Files:**
- Modify: `yuio/string.py`: `_percent_format` (1357); `colorize` (1623: `default_color` 1670, tag 1704, backtick span
  1708-1717, `percent_format` 1731) and its docstring signatures (1630-1631, which also name a parameter that does not
  exist, `parse_cli_flags_in_backticks`). `CHANGELOG.md`; `strings.md` (77-80).
- Test: `test/test_string.py` (new `TestColorizeScopes`).

**Interfaces:**
- Consumes: `ReprContext._color_scope`, `_convert` (Task 6.1).
- Produces: `colorize(template, /, *args, ctx, default_color: str | Color | None = None) -> ColorizedString`; tag
  bodies and backtick spans open through `_color_scope`, and `%` arguments and template fields render with them open.
  `_PercentFormatter(args, ctx, /)` with `format(res: ColorizedString, text: str, /) -> None` and `finish() -> None`
  (today's `TypeError` for unused arguments). `ColorizedString.percent_format` and its five callers on built strings
  (`cli.py:3414`, `parse.py:6093`, `io.py:5095`, `io.py:5112`, `string.py:3847`) behave as today.

- [ ] **Step 1: Write the failing tests**

```python
class TestColorizeScopes:
    def test_a_tag_renders_its_arguments_with_its_scopes_open(self):
        rules = {"msg[tag=info]": "bold", "msg[tag=info] note": "dim"}
        ctx = make_ctx(rules, colors={**PALETTE, "note": GREEN})
        seen = []

        class Obj:
            def __colorized_str__(self, ctx):
                seen.append(ctx.get(COLOR))
                return _s(RED, "r", Color.NONE, "n")

        with ctx.scope("msg", tag="info"):
            note = ctx.get_color("note")
            parts = list(yuio.string.colorize("<c note>got %s</c>", Obj(), ctx=ctx))
        assert note == BOLD | GREEN | DIM
        assert seen == [note]
        assert parts == [note, "got ", note | RED, "r", note, "n"]

    def test_tags_open_scopes(self):
        ctx = make_ctx({"msg[tag=info]": "blue", "msg note": "bold"}, colors={**PALETTE, "note": GREEN})

        def drawn(text, *args):
            return list(yuio.string.colorize(text, *args, ctx=ctx))

        assert drawn("<c note>n</c>") == [GREEN, "n"]
        with ctx.scope("msg", tag="info"):
            assert drawn("<c note>n</c>") == [GREEN | BOLD, "n"]
            assert drawn("a <c red>%s</c>", "x") == [BLUE, "a ", RED, "x"]

    def test_a_path_tag_is_laid_over_the_open_scope(self):
        ctx = make_ctx({"a": "bold"}, colors={**PALETTE, "msg/text:info": RED})
        with ctx.scope("a"):
            assert list(yuio.string.colorize("<c msg/text:info>x</c>", ctx=ctx)) == [BOLD | RED, "x"]

    def test_spans_arguments_and_failures(self):
        ctx = make_ctx({}, colors={**PALETTE, "code": GREEN})
        root, seen = ctx._node, []

        class Obj:
            def __colorized_str__(self, ctx):
                seen.append(ctx.get(COLOR))
                return _s("o")

        yuio.string.colorize("`%s`", Obj(), ctx=ctx)
        assert seen == [GREEN]
        assert str(yuio.string.colorize("<c red>%s</c> `%s` %s", 1, 2, 3, ctx=ctx)) == "1 2 3"
        assert str(yuio.string.colorize("100%%", ctx=ctx)) == "100%%"
        with pytest.raises(TypeError, match="not all arguments converted"):
            yuio.string.colorize("<c red>%s</c>", 1, 2, ctx=ctx)
        with pytest.raises(TypeError):
            yuio.string.colorize("<c red>%d</c>", "x", ctx=ctx)
        yuio.string.colorize("<c red><c bold>x", ctx=ctx, default_color="dim")
        assert ctx._node is root
        assert list(yuio.string.colorize("x", ctx=ctx, default_color="red")) == [RED, "x"]
        assert list(yuio.string.colorize("x", ctx=ctx, default_color=GREEN)) == [GREEN, "x"]
```

`test_a_path_tag_is_laid_over_the_open_scope` tests the bridge; unit 11 replaces it with its "prints as written" test.

- [ ] **Step 2: Run them to see them fail**

Run: `uv run pytest test/test_string.py -x -q -k TestColorizeScopes`
Expected: FAIL in `test_a_tag_renders_its_arguments_with_its_scopes_open`: `seen == [BOLD]`, the colour of
`msg[tag=info]` without `note`, because the arguments render after the tags are parsed. The parts already match.

- [ ] **Step 3: Format arguments while the tags are open**

`_PercentFormatter` holds the loop body of `_percent_format`, keeping the argument index and the mapping flag across
runs; `_percent_format(s, args, ctx)` feeds it the string parts of `s`, then calls `finish()`. In `colorize`: enter
`ctx._color_scope(default_color)` for the pass; append each text run after `res.append_color(ctx.get(COLOR))`, through
the formatter only when `args` is given (without args `%` prints as written, as today); a tag body enters
`ctx._color_scope(body)` and `</c>` exits the innermost (an unmatched `</c>` is ignored); a backtick span enters
`ctx._color_scope("flag")` or `("code")` with today's regexes, so a theme with keys under `code/` keeps today's colour.
Keep the entered guards in a list and exit what is left, innermost first, in a `finally`. Template fields render
through `ctx._convert` and are laid over `res.active_color` once. `strings.md` shows `default_color=None`. Changelog:
"[changed] `colorize` reads a message in one pass: a `<c ...>` tag and a backtick span open their names as scopes, and
`%` arguments and template fields render with those scopes open, so a rule for a tag's name, such as the highlighter's
`punct` or `type`, now colours that tag. `default_color=` takes names, a `Color` or `None`, and defaults to `None`."

- [ ] **Step 4: Run the gates**

Run: `poe lint`, `poe type`, `poe test`
Expected: green; `git status --short test/regression_data` prints nothing.

- [ ] **Step 5: Commit**

```bash
git add yuio/string.py test/test_string.py CHANGELOG.md yuio/ext/ai/_data/guidance/references/strings.md
git commit -m "Format colorize arguments while the tags around them are open"
```

### Task 6.3: A repr renders under `hl[syntax=repr]`

**Files:**
- Modify: `yuio/string.py`: `ReprContext.__init__` (`_base_color` 2298), `_flush_line` (2401), `_push_color` (2419),
  `hl` (2738-2739), `_print_plain` (2889-2895). `yuio/theme.py`: `DefaultTheme.colors` (`"hl/type"` 3463).
  `setup_repr_hl` in `test/test_string.py` (40-49) and `test/test_string_314.py` (9-18). `CHANGELOG.md`.
- Test: `test/test_string.py` (new `TestReprScopes`; module-level `@dataclass class _Point: x: int`).

**Interfaces:**
- Consumes: unit 5's `highlight` opening `hl[syntax=…]`; its rules `hl`, `punct` and `type`.
- Produces: a highlighted repr reads its own tokens as leaves `type`, `punct`, `param`, `more`, `space` of
  `hl[syntax=repr]`, opened per read; a multiline line break takes the colour of `hl[syntax=repr]`; values go through
  `self._hl.highlight(text, self, syntax="repr")`; nested colorized objects render in the place. No `_base_color`.

- [ ] **Step 1: Write the failing tests**

```python
class TestReprScopes:
    RULES = {"hl": "bold", "hl[syntax=repr] punct": "red", "hl[syntax=repr] type": "blue",
             "hl[syntax=repr] param": "green"}

    def test_repr_tokens_are_leaves_of_hl_syntax_repr(self):
        assert list(make_ctx(self.RULES).repr(_Point(1), highlighted=True)) == [
            BOLD | BLUE, "_Point", BOLD | RED, "(", BOLD | GREEN, "x", BOLD | RED, "=", BOLD, "1", BOLD | RED, ")"]
        parts = yuio.string.colorize("<c red>%#r</c>", [], ctx=make_ctx({"hl[syntax=repr] punct": "bold"}))
        assert _join_consecutive_strings(parts) == [RED | BOLD, "[]"]

    def test_a_nested_colorized_object_is_drawn_in_the_place(self):
        ctx, seen = make_ctx(self.RULES), []

        class Probe:
            def __colorized_repr__(self, ctx):
                seen.append(ctx.get(COLOR))
                return _s("p")

        assert list(ctx.repr([Probe()], highlighted=True)) == [BOLD | RED, "[", Color.NONE, "p", BOLD | RED, "]"]
        assert seen == [Color.NONE]

    def test_a_multiline_line_break_takes_the_hl_color(self):
        parts = list(make_ctx({"hl": "bold"}).repr([1], multiline=True))
        assert parts == [Color.NONE, "[", BOLD, "\n", "  ", "1", "\n", "]"]
```

The last case keeps today's quirk: with highlighting off, text after the first line break stays in the `hl` colour.

- [ ] **Step 2: Run them to see them fail**

Run: `uv run pytest test/test_string.py -x -q -k TestReprScopes`
Expected: FAIL at the first item of `test_repr_tokens_are_leaves_of_hl_syntax_repr`: `_Point`, `(`, `x`, `=` and `)`
read `Color.NONE` from `hl/{tag}:repr` paths over `msg/text:code/repr`, which this theme lacks; only `1`, highlighted
by unit 5, is `BOLD`.

- [ ] **Step 3: Read the repr's colours under `hl[syntax=repr]`**

When highlighted, `_push_color(tag)` appends `self.get_color(tag)` read inside `with self.scope("hl", syntax="repr")`;
`_flush_line` appends `self.get(COLOR)` read inside the same scope. `hl` and `_print_plain` call the highlighter with no
tint; `_base_color` goes. The elision stays the literal `...` (Python's repr syntax), coloured with `more`. Both
`setup_repr_hl` fixtures become one `theme.add_rule(f"hl[syntax=repr] {names}", color)` per row of today's table (`kwd`,
`str`, `str esc`, `punct`, `comment`, `lit`, `type`, `more`, same colours), with no `set_color`: unit 5 converted the
highlighter rows, and this removes the `type`, `more` and `punct` rows left for `_push_color`. Delete `"hl/type": "cyan"`
once `grep -rnE 'hl/type\b|hl/\{' yuio examples docs/source test --include='*.py'` shows only `yuio/theme.py`; unit 5's
`type` rule gives the same colour. Changelog: "[changed] A highlighted repr reads its colors under the scope
`hl[syntax=repr]`: `type`, `punct`, `param`, `more` and `space` for its own tokens, and the color of `hl` for the line
breaks of a multiline repr."

- [ ] **Step 4: Run the gates**

Run: `poe lint`, `poe type`, `poe test`
Expected: green; `git status --short test/regression_data` prints nothing.

- [ ] **Step 5: Commit**

```bash
git add yuio/string.py yuio/theme.py test/test_string.py test/test_string_314.py CHANGELOG.md
git commit -m "Render reprs under the hl scope with the repr syntax"
```

### Task 6.4: Description nodes read their colours under `hl[syntax=sh-usage]`

**Files:**
- Modify: `yuio/desc.py`: `_append_punct` (73), `_append_value` (80), `_append_token` (87) and their callers in
  `Metavar` (258), `Text` (285), `Choice._render` (330), `List` (396), `Tuple` (454), `Optional` (537), `Ellipsis`
  (569). `yuio/theme.py`: `DefaultTheme.colors` (`"hl/value:sh-usage"` 3475). `test/test_cli.py`
  (`TestMetavarNodes.ctx` 1738-1745), `test/test_widget.py` (`_BrightNodeTheme` 4668-4674). `CHANGELOG.md`.
- Test: `test/test_desc.py` (fixture `ctx` 185-191, the colour tests at 204-260, new tests).

**Interfaces:**
- Consumes: unit 5's rules `hl`, `punct`, `hl[syntax=sh-usage] metavar` and `value`; the follow-ups' theme-first fixtures.
- Produces: a node reads the leaves it draws (`metavar`, `value`, `punct`) in one `hl[syntax=sh-usage]` block, then
  renders its children outside it: `_usage_colors(ctx, /, *leaves: str) -> tuple[Color, ...]` (private). `Ellipsis`
  opens the scope itself for its `punct` colour and keeps the `overflow` decoration until Task 6.6.

- [ ] **Step 1: Write the failing tests**

```python
# test/test_desc.py; add `import yuio.theme` and `from .conftest import terminal_kinds`
METAVAR, PUNCT, VALUE = Color.FORE_RED, Color.FORE_CYAN, Color.FORE_BLUE


@pytest.fixture
def ctx() -> yuio.string.ReprContext:
    theme = yuio.theme.Theme()
    for leaf, color in [("metavar", METAVAR), ("punct", PUNCT), ("value", VALUE)]:
        theme.add_rule(f"hl[syntax=sh-usage] {leaf}", color)
    return yuio.string.ReprContext.make_dummy(theme=theme)


def test_a_node_reads_its_colors_under_the_usage_scope():
    theme = yuio.theme.Theme()
    theme.add_rule("hl[syntax=sh-usage] metavar", METAVAR)
    theme.add_rule("q hl[syntax=sh-usage] metavar", Color.FORE_GREEN)
    theme.add_rule("q", Color.STYLE_BOLD)
    theme.add_rule("hl punct", PUNCT)
    theme.add_rule("hl value", VALUE)
    theme.add_rule("hl hl value", Color.FORE_GREEN)  # matches only an item drawn inside `hl`
    ctx = yuio.string.ReprContext.make_dummy(theme=theme)
    assert list(ctx.str(Metavar("<x>"))) == [NO_WRAP_START, METAVAR, "<x>", NO_WRAP_END]
    with ctx.scope("q"):
        parts = list(ctx.str(Metavar("<x>")))
    assert parts == [NO_WRAP_START, Color.STYLE_BOLD | Color.FORE_GREEN, "<x>", NO_WRAP_END]
    parts = list(ctx.str(Choice(("a", "b"))))
    assert parts[parts.index("a") - 2 : parts.index("a")] == [NO_WRAP_START, VALUE]


@pytest.mark.parametrize("kind", list(terminal_kinds()))
def test_the_default_theme_colors_a_node_over_its_base(kind):
    support, palette = terminal_kinds()[kind]
    theme = yuio.theme.DefaultTheme()
    ctx = yuio.string.ReprContext.make_dummy(theme=theme, color_support=support, palette=palette)
    color = ctx.theme.resolve_color
    base = color("primary_color")  # what the command line lays under a node
    parts = list(ctx.str(Choice((Metavar("<int>"), "a"))).with_base_color(base))
    assert parts[parts.index("{") - 1] == base | color("secondary_color")
    assert parts[parts.index("<int>") - 1] == base | color("bold")
    assert parts[parts.index("a") - 1] == base | color("normal")
```

Existing tests use `METAVAR`, `PUNCT`, `VALUE` for the three `ctx.get_color("hl/…:sh-usage")` calls. The last test
passes today and must keep passing. Its expectations are colour names, not paths, so it survives unit 8's deletions:
on all seven kinds `primary_color`, `secondary_color`, `bold` and `normal` equal today's `msg/text:code/sh-usage`,
`hl/punct:sh-usage`, `hl/metavar:sh-usage` and `hl/value:sh-usage`.

- [ ] **Step 2: Run them to see them fail**

Run: `uv run pytest test/test_desc.py -x -q`
Expected: FAIL in `test_metavar_is_one_nowrap_token_in_metavar_color`: the node reads paths the fixture does not set.

- [ ] **Step 3: Read the leaves under the usage scope**

`_usage_colors(ctx, *leaves)` opens `ctx.scope("hl", syntax="sh-usage")` once and returns `ctx.get_color(leaf)` for each.
Each node calls it once, before its children (`Choice`, `Optional`, `Ellipsis` read `punct`; `List` `punct` and `value`;
`Tuple` `value`; `Metavar` `metavar`; `Text` `value`); the `_append_*` helpers take a `Color`. `Choice.listing` does not
change. `TestMetavarNodes.ctx` keeps `set_color` for `hl/punct:sh-usage` and `hl/str:sh-usage` (comment: "`yuio.cli`
reads these as paths") and replaces its metavar and value paths with `add_rule("hl[syntax=sh-usage] metavar",
self.METAVAR_C)`, plus `punct` and `value` rules. `_BrightNodeTheme` drops `"hl/value:sh-usage"` from `colors` and gains
`rules = {"hl[syntax=sh-usage] value": "green"}`, so the help-bar test still mutes a bright node. Delete
`"hl/value:sh-usage": "normal"` once `grep -rn 'hl/value' yuio examples docs/source test --include='*.py'` shows only
`yuio/theme.py`. Changelog: "[changed] `yuio.desc` nodes read their colors under the scope `hl[syntax=sh-usage]`:
`metavar`, `value` and `punct`."

- [ ] **Step 4: Run the gates**

Run: `poe lint`, `poe type`, `poe test`
Expected: green; `git status --short test/regression_data` prints nothing.

- [ ] **Step 5: Commit**

```bash
git add yuio/desc.py yuio/theme.py test/test_desc.py test/test_cli.py test/test_widget.py CHANGELOG.md
git commit -m "Draw description nodes under the hl scope with the usage syntax"
```

### Task 6.5: No tag in `yuio/cli.py` names a colour path

**Files:**
- Modify: `yuio/cli.py`: the 14 tags `<c msg/text:code/sh-usage hl/flag:sh-usage>` at 529, 549, 2253, 2469, 2746,
  2789, 2803, 2812, 2860 (two), 2867, 2906, 2993 (two); the 2 tags `<c msg/text:code/sh-usage>` at 543 and 3063.
- Test: `test/test_cli.py` (new `TestErrorTags` and helper `_color_before`; imports `pathlib`, `re`, `yuio.theme`,
  and `TestTheme`, `terminal_kinds` from `.conftest`).

**Interfaces:**
- Consumes: one-pass `colorize` (Task 6.2); description nodes under `hl[syntax=sh-usage]` (Task 6.4).
- Produces: a flag, subcommand, positional value or config path named in a command-line error opens `flag`; a metavar
  named there is the node alone. Unit 8 puts these messages under `cli-error`.

- [ ] **Step 1: Write the failing tests**

```python
def _color_before(parts, needle):
    return next(p for p in reversed(parts[: parts.index(needle)]) if isinstance(p, yuio.color.Color))


class TestErrorTags:
    @pytest.mark.parametrize("kind", list(terminal_kinds()))
    def test_a_flag_in_an_error_keeps_its_color(self, kind):
        support, palette = terminal_kinds()[kind]
        theme = yuio.theme.DefaultTheme()
        ctx = yuio.string.ReprContext.make_dummy(theme=theme, color_support=support, palette=palette)
        error = yuio.cli.ArgumentError("Unknown flag <c flag>%s</c>", "--x")
        drawn = _color_before(list(ctx.str(error.to_colorable())), "--x")
        # The message's failure and error colors, then the flag.
        assert drawn == ctx.theme.resolve_color("heading_color error_color flag")

    @pytest.mark.parametrize(
        ("theme", "names"),
        [(yuio.theme.DefaultTheme, "heading_color error_color primary_color bold"), (TestTheme, "bold red")],
    )
    def test_a_metavar_in_an_error_keeps_its_color_with_no_tag(self, theme, names):
        ctx = yuio.string.ReprContext.make_dummy(theme=theme())
        node = yuio.cli._CappedMetavar(yuio.desc.Metavar("<int>"))
        error = yuio.cli.ArgumentError("Missing required positional %s", node)
        assert _color_before(list(ctx.str(error.to_colorable())), "<int>") == ctx.theme.resolve_color(names)

    def test_no_tag_in_the_package_names_a_color_path(self):
        root = pathlib.Path(yuio.__file__).parent
        pattern = re.compile(r"<c [^>]*[/:@][^>]*>")
        hits = [f"{path.relative_to(root)}: {tag}" for path in root.rglob("*.py")
                if "_dist" not in path.parts for tag in pattern.findall(path.read_text(encoding="utf-8"))]
        assert hits == []
```

- [ ] **Step 2: Run them to see them fail**

Run: `uv run pytest test/test_cli.py -x -q -k TestErrorTags`
Expected: `test_no_tag_in_the_package_names_a_color_path` FAILS listing the 16 tags of `cli.py`. The two colour tests
pass: they render the replacement forms, whose colours equal today's tags on all seven kinds once Task 6.4 has landed.
Their expectations are colour names, not paths, so they survive units 8 and 11.

- [ ] **Step 3: Rewrite the 16 tags**

The 14 flag tags become `<c flag>…</c>` (2860: `<c flag>-%s</c> in argument <c flag>%s</c>`). At 543 and 3063 the tag
goes (`"in %s"`, `"Missing required positional %s"`): the argument is a description node, which opens
`hl[syntax=sh-usage]` itself. Both forms are exact in `DefaultTheme`; in `TestTheme` the 14 flag sites draw cyan where
today draws the surrounding colour (see the notes), which no test pins.

- [ ] **Step 4: Run the gates**

Run: `poe lint`, `poe type`, `poe test`
Expected: green; `git status --short test/regression_data` prints nothing.

- [ ] **Step 5: Commit**

```bash
git add yuio/cli.py test/test_cli.py
git commit -m "Name flags in command-line errors with the flag color"
```

### Task 6.6: Rulers and cut text read slots, and the unit gate

**Files:**
- Modify: `yuio/string.py`: `Wrap.__colorized_str__` (3928, decoration 3946); `Hr` docstring (4009-4046),
  `__colorized_str__` (4089: colour 4094, overflow 4106), `_make_left` (4133), `_make_right` (4153), `_make_whole`
  (4173). `yuio/desc.py`: `Ellipsis` (562-574). `yuio/io.py`: `hr` docstring (1407-1408). `yuio/theme.py`:
  `DefaultTheme.rules`; `msg_decorations_ascii` (3186, 3195-3208) and `msg_decorations_unicode` (3265-3279).
  `yuio/ext/ai/_data/guidance/references/theming.md` (163).
- Modify: `test/conftest.py` (`TestTheme.rules`), `test/test_theme.py` (`_SCOPED`, the count in
  `test_scoped_entries_look_as_recorded`, `test_every_theme_entry_is_recorded_once` 671-683),
  `scripts/capture_theme_record` (`EXTRAS` 175), `test/theme_record.json`, `CHANGELOG.md`,
  `docs/plans/theme-scopes-and-selectors/artifacts/benchmark-baseline.md`.
- Test: `test/test_string.py` (new `TestRulerAndOverflow`; import `yuio.desc`, `OVERFLOW`, `RULER`, `RulerParts`),
  `test/test_desc.py` (351-356), `test/test_io.py` (1641-1655).

**Interfaces:**
- Consumes: Tasks 6.1 to 6.4; the follow-ups' `_SCOPED`, `_slot_rules`, `_merge_rules`, the script's append mode and `--check`.
- Produces: `Hr` reads `COLOR` and `RULER` under `hr[weight=…]`, each part keyword replacing its field; its message
  renders in the place, outside `hr`. `Wrap` and `Hr` read `OVERFLOW` in the place; `Ellipsis` reads it in the
  `hl[syntax=sh-usage]` scope it opens for its `punct` colour, still `or "…"`.

- [ ] **Step 1: Write the failing tests**

```python
class TestRulerAndOverflow:
    PARTS = RulerParts(left_start="<", left_middle="-", left_end="[", middle="=",
                       right_start="]", right_middle="~", right_end=">")

    def test_a_ruler_reads_its_parts_and_color_under_hr_weight(self):
        ctx = make_ctx({"hr": "red", "hr[weight=3]": RULER(self.PARTS), "q": "bold"})

        def drawn(*args, **kwargs):
            return list(ctx.str(yuio.string.Hr(*args, **kwargs)))

        assert drawn(weight=3, width=6) == [NO_WRAP_START, RED, "<====>", NO_WRAP_END]
        assert drawn(weight=3, width=6, middle="*") == [NO_WRAP_START, RED, "<****>", NO_WRAP_END]
        assert drawn(weight=9, width=3) == [NO_WRAP_START, RED, "   ", NO_WRAP_END]
        with ctx.scope("q"):
            assert drawn("ab", weight=3, width=10) == [
                NO_WRAP_START, BOLD | RED, "<--[", BOLD, "ab", BOLD | RED, "]~~>", NO_WRAP_END]
        rule = RULER(RulerParts(middle="━"), ascii=RulerParts(middle="="))
        ascii_ctx = make_ctx({"hr[weight=3]": rule}, is_unicode=False)
        assert str(ascii_ctx.str(yuio.string.Hr(weight=3, width=4))) == "===="

    @pytest.mark.parametrize(("is_unicode", "mark"), [(True, "…"), (False, "~")])
    def test_wrap_hr_and_an_ellipsis_read_overflow(self, is_unicode, mark):
        ctx = make_ctx({"*": OVERFLOW("…", ascii="~")}, is_unicode=is_unicode)
        wrap = yuio.string.Wrap("foo_bar_baz", overflow=True, break_long_words=False, width=5)
        assert str(ctx.str(wrap)) == "foo_" + mark
        assert str(ctx.str(yuio.string.Hr("foo_bar_baz", width=5))) == "foo_" + mark
        assert str(ctx.str(yuio.desc.Ellipsis())) == mark
```

`test_desc.py::test_ellipsis_renders_the_overflow_decoration` becomes `…_overflow_slot`: its context is
`make_dummy(theme=theme, is_unicode=False)` over a `Theme()` with `add_rule("*", yuio.theme.OVERFLOW("…", ascii="~"))`;
the three assertions stay. In `test_io.py`, the two themes get `add_rule("hr[weight=1]",
yuio.theme.RULER(yuio.theme.RulerParts(middle="-")))` (and `"="`) in place of `set_msg_decoration_unicode`, so the test
still compares two themes that draw differently.

- [ ] **Step 2: Run them to see them fail**

Run: `uv run pytest test/test_string.py -x -q -k TestRulerAndOverflow`
Expected: FAIL in `test_a_ruler_reads_its_parts_and_color_under_hr_weight`: the ruler reads `hr/3/…` decorations and
`msg/decoration:hr/3`, and draws `"      "` in `Color.NONE`.

- [ ] **Step 3: Read the slots, add the rules, delete the decorations**

- `Hr.__colorized_str__`: `msg = ctx.str(self._msg)` and, for `overflow=True`, `ctx.get(OVERFLOW)` in the place; then
  `color = ctx.get(COLOR)` and `parts = ctx.get(RULER)` inside `ctx.scope("hr", weight=self._weight)`. The `_make_*`
  methods take `parts: RulerParts` for the context; an override wins when not `None`, the middles keep `or " "`, and
  line breaks between message lines stay `Color.NONE`. `Wrap(overflow=True)` reads `ctx.get(OVERFLOW)`. `Ellipsis`
  reads it inside the `hl[syntax=sh-usage]` scope it opens for its `punct` colour.
- Kept as literals: the repr's `...`, `List`'s `...]`, the joined lists' `, +N more` (syntax and words, not a cut mark).
- `DefaultTheme.rules` gains, from `unicode+ascii:overflow` and the 14 `unicode+ascii:hr/…` entries:

```python
"*": OVERFLOW("…", ascii="~"),
"hr": "secondary_color",
"hr[weight=1]": RULER(
    RulerParts(left_start="─", left_middle="─", left_end="╴", middle="─", right_start="╶", right_middle="─", right_end="─"),
    ascii=RulerParts(left_start="-", left_middle="-", left_end=" ", middle="-", right_start=" ", right_middle="-", right_end="-"),
),
"hr[weight=2]": RULER(
    RulerParts(left_start="━", left_middle="━", left_end="╸", middle="━", right_start="╺", right_middle="━", right_end="━"),
    ascii=RulerParts(left_start="=", left_middle="=", left_end=" ", middle="=", right_start=" ", right_middle="=", right_end="="),
),
```

  Hazards: `OVERFLOW` sits on a lone `*`, because the record reads it with no scope open and `Wrap` and `Ellipsis` read
  it anywhere (if a `"*"` key exists, add it to that list). The colour rule is `hr`, not per weight: today every weight,
  `0` and unknown ones included, falls back to `msg/decoration` (pinned by `TestHr`'s `{"weight": 0}` case). Weight `0`
  and unknown weights get no `RULER`, as they have no keys today. The Unicode parts need `ascii=`.
- `TestTheme.rules` gains `"hr": "magenta"` (its `msg/decoration`) in the second table of `_merge_rules`; `RULER` and
  `OVERFLOW` arrive through `_slot_rules`.
- Delete `overflow` and the 14 `hr/1/…`, `hr/2/…` keys from both tables once `grep -rnE
  'get_msg_decoration\(f?"(hr/|overflow)|set_msg_decoration_(unicode|ascii)\("(hr/|overflow)' yuio examples docs/source
  test` prints nothing. `TestTheme`'s tables copy `DefaultTheme`'s.
- Append `("extra:ruler-is-muted", "hr[weight=1]", "msg/decoration:hr/1")` to `EXTRAS` and run
  `uv run --no-sync python scripts/capture_theme_record`. It appends only new entries, and stores with the extra the key
  it was computed from (`msg/decoration`), so `--check` stops recomputing it once that key goes. Add the id to the extras set of
  `test_every_theme_entry_is_recorded_once` and raise its count by one. `_SCOPED` gains `"unicode+ascii:hr/"`,
  `"unicode+ascii:overflow"`, `"extra:ruler-is-muted"`: 16 more entries for `test_scoped_entries_look_as_recorded`.
- Docstrings: `Hr` and `io.hr` say more weights come from rules setting `yuio.theme.RULER` on `hr[weight=…]` and the
  part keywords override its fields; `Wrap`, `Hr` and `Ellipsis` name `yuio.theme.OVERFLOW`. In `theming.md` the list
  of decoration keys ends with "plus the `menu/*` family", and a new sentence says a ruler's parts are a rule
  `yuio.theme.RULER(...)` on `hr[weight=…]` and the mark for cut text a rule `yuio.theme.OVERFLOW(...)` on `*`.
  Changelog: the entry at
  216-220 says `Ellipsis` "renders `yuio.theme.OVERFLOW`"; add "[changed] `Hr` reads its parts from `yuio.theme.RULER`
  set on `hr[weight=…]`, and `Wrap`, `Hr` and `yuio.desc.Ellipsis` read `yuio.theme.OVERFLOW`. The `hr/…` and
  `overflow` decorations are no longer read." and two "Migrating to 3.0" rows: `changed` | decoration keys
  `hr/{weight}/{part}` | a rule `"hr[weight={weight}]": yuio.theme.RULER(yuio.theme.RulerParts(...), ascii=...)`, and
  `changed` | decoration key `overflow` | a rule `"*": yuio.theme.OVERFLOW("…", ascii="~")`.

- [ ] **Step 4: Check the record and the moved entries**

Run: `uv run --no-sync python scripts/capture_theme_record --check` and
`uv run pytest test/test_theme.py -q -k "TestDefaultLook or TestThemeRecord"`
Expected: `0 differ, 0 not recorded`; the default-look test passes on every terminal kind with the new count.

- [ ] **Step 5: Run the unit gate**

Run: `poe lint`, `poe type`, `poe test`, `poe doc` (it needs `vhs`; where it is missing, say so in the task report).
Run: `uv run --isolated --no-default-groups --group test --python 3.10 pytest test/test_string.py test/test_string_314.py test/test_desc.py test/test_cli.py test/test_widget.py test/test_io.py test/test_theme.py -x -q`, then the same with `--python 3.15t`.
Run: `git diff --stat <unit base> -- test/regression_data`, where `<unit base>` is the commit before Task 6.1.
Expected: all green; the diff prints nothing.

- [ ] **Step 6: Compare the benchmark with its bands**

Three runs per interpreter as the baseline file says (`taskset -c 4 uv run --no-sync python scripts/bench_theme --repeat
15` and the 3.10 command, alternating, idle machine, the four variables unset), appended under `## After unit 6` with
the commit. A workload whose median of three is above the top of its band blocks the unit. This unit touches
`messages` (a tag, a backtick span and a highlighted repr per message) and `help_screen` (description nodes, colour
tags in help text).

- [ ] **Step 7: Commit**

```bash
git add yuio/string.py yuio/desc.py yuio/io.py yuio/theme.py yuio/ext/ai/_data/guidance/references/theming.md test/conftest.py test/test_string.py test/test_desc.py test/test_io.py test/test_theme.py scripts/capture_theme_record test/theme_record.json CHANGELOG.md docs/plans/theme-scopes-and-selectors/artifacts/benchmark-baseline.md
git commit -m "Read the ruler and the overflow mark from theme slots"
```
