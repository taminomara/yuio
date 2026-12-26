# Theme Scopes and Selectors, Unit 5, Highlighters: Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Move syntax highlighting onto scopes: a highlighter renders under `hl[syntax=…]` inside the chain of its caller, and tokens and traceback parts are scopes a theme can restyle by context.

**Architecture:** `SyntaxHighlighter.highlight` becomes a template method that opens `hl[syntax=…]` and calls a hook. Token names become nested scope names, checked when a highlighter is defined. The traceback highlighter opens `traceback` and `frame[origin=…]`. Callers not yet moved pass their context and hand their old base colour over as a tint.

**Tech Stack:** Python 3.10 to 3.15 including the free-threaded 3.15t build; `typing-extensions` only at runtime; pytest with pytest-regressions and Sybil; pyright (strict), ty, pyrefly; ruff; poethepoet; tox; uv.

**Spec:** `docs/plans/theme-scopes-and-selectors/feature-implementation-plan.md` and `docs/plans/theme-scopes-and-selectors/feature-specification.md`, with the decision logs under `artifacts/`, the vocabulary in `artifacts/scope-model.md` and the record in `test/theme_record.json`. This is one of eight unit plans; [`00-overview.md`](00-overview.md) says how they fit together and where they depart from the feature plan.

**Planning notes:** [`notes/05-highlighters.md`](notes/05-highlighters.md) records the interfaces between this unit and the others, its record items, the entries it deletes, the decisions made while planning and the probes behind them.

## Global Constraints

The section "Global Constraints" of [`00-overview.md`](00-overview.md) binds every task of this plan. Read it before the first task, and hand it to every implementer and reviewer. Its "Record bookkeeping" table gives the value the two counts in `test/test_theme.py` must have after each task.

## Review Focus

Inputs and conditions in this unit's area that the spec implies and that are most likely to bite, each with the test that pins it.

1. A rule written for an alias, `hl[syntax=python]`, matches nothing: `highlight` opens the canonical `py`.
   `TestHighlighterScope::test_a_rule_for_an_alias_matches_nothing`.
2. A token step that is not a name (`"str esc"`, `"Str"`, `"str//esc"`) fails when the highlighter is defined, not
   while output runs. `TestTokenNames::test_a_step_that_is_not_a_name_is_rejected`.
3. In a traceback the general rules reach the frame's leaves: `path` is an underlined colour and `error` a bold token.
   `TestDefaultThemeTraceback::test_frame_leaves_cancel_the_general_rules`, with the record entries
   `colors:tb/frame/usr/file/path` and `colors:tb/frame/usr/highlight`.

---

## Unit 5: Highlighters

This unit moves `yuio/hl.py` onto scopes. It starts after the follow-ups: the engine, the bridge, `_SCOPED`, `_drawn` and
`scripts/capture_theme_record --check` exist, and `DefaultTheme` has no rules. Today every highlighter reads
`msg/text:code/{syntax}`, `hl/{token}:{syntax}` and `tb/...` through `Theme.get_color`, behind a per-call colour cache.
After the unit, `SyntaxHighlighter.highlight(code, ctx, /, *, syntax)` opens `hl[syntax=…]` and calls `_highlight_code`.
A token's colour is a leaf read under that scope. The traceback opens `traceback` and `frame[origin=…]`.
`DefaultTheme.rules` holds the highlighter rules. The 24 path entries that only highlighters read are gone. Nine that
other modules still read stay until their last readers move in units 6 and 8, although the feature plan's unit 5 row
says every `hl/*`, `tb/*` and `msg/text:code/*` entry goes. `TestTheme` gains no colour rules: it has no `hl/`, `tb/` or
`msg/text:code` entry.

The new tests in `test/test_hl.py` build their own `yuio.theme.Theme()`. The module's autouse fixture
`setup_hl_colors` writes its rules into the `theme` fixture, so a test that took `theme` would see them too.

### Task 5.1: Token names are checked when a highlighter is defined

**Files:**
- Modify: `yuio/hl.py` (`ReSyntaxHighlighter.__init__`, 673-707, and its `:raises:`; a new private `_check_token`)
- Test: `test/test_hl.py` (new class `TestTokenNames`)

**Interfaces:**
- Consumes: `yuio.theme._is_name(text) -> bool`.
- Produces: `ReSyntaxHighlighter(...)` raises `ValueError` naming the state, the token and the step for any `/` step of
  a token name or of a state's `base_color` that is not a `name`. `""` and `None` still mean "no token". Every state is
  checked, including one no rule reaches and rules added with `Include`.

- [ ] **Step 1: Write the failing test**

```python
class TestTokenNames:
    @pytest.mark.parametrize("token", ["Str", "str//esc", "str esc", "str/", "1x"])
    def test_a_step_that_is_not_a_name_is_rejected(self, token):
        with pytest.raises(ValueError, match="is not a name"):
            yuio.hl.ReSyntaxHighlighter([(r"x", token)])

    def test_a_step_in_a_group_is_checked(self):
        with pytest.raises(ValueError, match="'Bad' is not a name"):
            yuio.hl.ReSyntaxHighlighter([(r"(x)(y)", ("str", "Bad"))])

    def test_a_base_color_is_checked(self):
        with pytest.raises(ValueError, match="is not a name"):
            yuio.hl.ReSyntaxHighlighter({"root": yuio.hl.State([], base_color="a b")})

    def test_an_unreachable_state_is_checked(self):
        with pytest.raises(ValueError, match="is not a name"):
            yuio.hl.ReSyntaxHighlighter({"root": [], "unused": [(r"x", "X")]})

    def test_an_empty_token_is_no_token(self):
        yuio.hl.ReSyntaxHighlighter([(r"x", ""), (r"(y)(z)", ("", None))], base_color="")
```

- [ ] **Step 2: Run it to see it fail**

Run: `uv run pytest test/test_hl.py -x -q -k TestTokenNames`
Expected: FAIL with `DID NOT RAISE <class 'ValueError'>`. `test_an_empty_token_is_no_token` passes already.

- [ ] **Step 3: Check every step in `__init__`**

In the loop over states (`hl.py:693-706`), run `_check_token` on `states[name].base_color` and on every `str` item of
each flattened rule's `highlight`. `_check_token` returns at once for `""` and `None`. Otherwise it raises
`ValueError(f"state {state!r} has an invalid token name {token!r}: {step!r} is not a name")` for the first step of
`token.split("/")` that `yuio.theme._is_name` rejects.

- [ ] **Step 4: Run the gates**

Run: `poe lint`, `poe type`, `poe test`
Expected: green; `git status --short test/regression_data` prints nothing.

- [ ] **Step 5: Commit**

```bash
git add yuio/hl.py test/test_hl.py
git commit -m "Reject a highlighter token step that is not a name when the highlighter is defined"
```

### Task 5.2: Highlighters open `hl[syntax=…]` and read token scopes

**Files:**
- Modify: `yuio/hl.py`: `SyntaxHighlighter` (283-318; `_get_default_color` goes), `_DummySyntaxHighlighter` (385-399),
  `_HighlightContext` (564-593), `_CompiledState` and `_compile_state` (595-619), `ReSyntaxHighlighter.highlight`,
  `_highlight`, `_highlight_match`, `_highlight_nested` (710-815), `_PyHighlighter` (1010-1075), `_YamlHighlighter`
  (1552-1595), `_TbHighlighter.highlight` (1757-1830, transitional); docstrings: module (35-36, 231-245),
  `register_highlighter` (324-340), `get_highlighter` (354-370), `State.base_color` (502-507), `ReSyntaxHighlighter`
  (659-661)
- Modify: callers in `yuio/string.py` (2738, 2890, 3844), `yuio/doc.py` (456), `yuio/cli.py` (3410), `yuio/io.py`
  (3162, 5124); `yuio/theme.py` (`DefaultTheme`, 3158: a new `rules` table);
  `yuio/ext/ai/_data/guidance/references/io-output.md` (229-241); `CHANGELOG.md`
- Test: `test/test_hl.py` (fixture 39-91; a `theme` fixture; helper `_highlight`; 53 call sites; new class
  `TestHighlighterScope`), `test/test_string.py` (40-49) and `test/test_string_314.py` (10-18), `test/test_theme.py`
  (`_SCOPED`, `_LAID_UNDER`, `_overlay_repr`, `_expected_drawn`; `TestClassBlocks`, 1393-1403)

**Interfaces:**
- Consumes: `ctx.scope`, `ctx.scopes`, `ctx.get`, `COLOR`, `yuio.theme._StyleContext.get_color`,
  `ReprContext.make_dummy(theme=)`; from the follow-ups, `_SCOPED`, `_drawn`, `_expected(entry, kind, is_unicode)`.
- Produces:
  - `SyntaxHighlighter.highlight(self, code: str, ctx: yuio.string.ReprContext, /, *, syntax: str) -> ColorizedString`
    opens `ctx.scope("hl", syntax=syntax)` and returns `self._highlight_code(code, ctx, syntax=syntax)`. `theme=` and
    `default_color=` are gone. The abstract hook `_highlight_code(self, code, ctx, /, *, syntax)` runs with `hl` open.
  - A token of `ReSyntaxHighlighter` reads the leaf named by its steps after its state's base: `str/esc` in a state
    with `base_color="str"` reads `str str esc`. Text between tokens reads the base, or the colour of `hl`.
  - For code that starts with `>>>`, `_PyHighlighter.highlight` overrides the template: each block goes through
    `_PY_HIGHLIGHTER_INNER.highlight`, which opens its own `hl`; prompts read `doctest_marker start` and
    `doctest_marker continue` under `hl[syntax=…]`; expected output takes `ctx.get(COLOR)` from outside `hl`.
  - `DefaultTheme.rules` with the highlighter family.

- [ ] **Step 1: Write the failing test**

In `test/test_hl.py`, import `yuio.theme`, then add the code below. The `theme` fixture serves the existing tests; each
new test builds its own `Theme()`, because the autouse `setup_hl_colors` writes its rules into the fixture's theme.

```python
@pytest.fixture
def theme() -> yuio.theme.Theme:
    # TestTheme has colors named `b`, `flag` and `path`, and tokens here use those names.
    return yuio.theme.Theme()


def _highlight(highlighter, code, theme, syntax, tint=None):
    ctx = yuio.string.ReprContext.make_dummy(theme=theme)
    with ctx.scopes(tint):
        return highlighter.highlight(code, ctx, syntax=syntax)


class _Probe(yuio.hl.SyntaxHighlighter):
    def _highlight_code(self, code, ctx, /, *, syntax):
        return yuio.string.ColorizedString(ctx.get(yuio.theme.COLOR), code)


class TestHighlighterScope:
    def test_highlight_opens_hl_with_its_syntax(self):
        theme = yuio.theme.Theme()
        theme.add_rule("hl[syntax=py]", Color.FORE_RED)
        ctx = yuio.string.ReprContext.make_dummy(theme=theme)
        assert list(_Probe().highlight("x", ctx, syntax="py")) == [Color.FORE_RED, "x"]
        assert ctx.get(yuio.theme.COLOR) == Color.NONE

    def test_a_rule_for_an_alias_matches_nothing(self):
        theme = yuio.theme.Theme()
        theme.add_rule("hl[syntax=python] kwd", Color.FORE_RED)
        highlighter, syntax = yuio.hl.get_highlighter("python")
        assert syntax == "py"
        assert Color.FORE_RED not in list(_highlight(highlighter, "if x", theme, syntax))

    def test_token_steps_nest(self):
        theme = yuio.theme.Theme()
        theme.add_rule("hl > str > esc", Color.FORE_BLUE)
        highlighter = yuio.hl.ReSyntaxHighlighter([(r"x", "str/esc")])
        assert list(_highlight(highlighter, "x", theme, "test")) == [Color.FORE_BLUE, "x"]

    def test_a_token_in_a_state_reads_under_its_base(self):
        theme = yuio.theme.Theme()
        theme.add_rule("str > str > esc", Color.FORE_BLUE)
        inner = [yuio.hl.Rule(r"\)", "str", pop=1), (r"x", "str/esc")]
        highlighter = yuio.hl.ReSyntaxHighlighter(
            {
                "root": [yuio.hl.Rule(r"\(", "str", push="inner"), (r"x", "str/esc")],
                "inner": yuio.hl.State(inner, base_color="str"),
            }
        )
        result = _highlight(highlighter, "x(x)", theme, "test")
        assert labeled(result, {"esc": Color.FORE_BLUE}) == [
            (None, "x("), ("esc", "x"), (None, ")")
        ]

    def test_a_tint_lays_under_highlighted_code(self):
        theme = yuio.theme.Theme()
        theme.add_rule("hl[syntax=test] a", Color.FORE_RED)
        highlighter = yuio.hl.ReSyntaxHighlighter([(r"a", "a")])
        result = _highlight(highlighter, "ab", theme, "test", tint=Color.STYLE_BOLD)
        assert list(result) == [Color.FORE_RED | Color.STYLE_BOLD, "a", Color.STYLE_BOLD, "b"]

    def test_doctest_output_takes_the_color_outside_hl(self):
        theme = yuio.theme.Theme()
        theme.add_rule("hl", Color.FORE_RED)
        highlighter, syntax = yuio.hl.get_highlighter("python")
        result = _highlight(highlighter, ">>> x\n1\n", theme, syntax, Color.STYLE_BOLD)
        labels = {"code": Color.FORE_RED | Color.STYLE_BOLD, "out": Color.STYLE_BOLD}
        assert labeled(result, labels) == [("code", ">>> x\n"), ("out", "1\n")]

    def test_an_unknown_syntax_draws_in_its_hl_scope(self):
        theme = yuio.theme.Theme()
        theme.add_rule("hl[syntax=nonesuch]", Color.FORE_RED)
        with pytest.warns(yuio.YuioWarning):
            highlighter, syntax = yuio.hl.get_highlighter("nonesuch")
        result = _highlight(highlighter, "x", theme, syntax)
        assert labeled(result, {"hl": Color.FORE_RED}) == [("hl", "x")]
```

In `test/test_theme.py` (which imports `dataclasses` since Task 4.3), append `"colors:hl/"` and `"colors:msg/text:code"`
to `_SCOPED` (20 entries), raise the per-kind count in `test_scoped_entries_look_as_recorded` by 20, and compare with
`_expected_drawn(by_id, entry, kind, is_unicode)`, where `by_id = {e["id"]: e for e in record["entries"]}`:

```python
# The record holds the own color of each `hl/{token}` path; highlighted code
# draws it over the color of `hl`.
_LAID_UNDER = {"colors:hl/": "colors:msg/text:code"}
_REPR_FIELD = re.compile(r"(\w+)=(<[^>]*>|\w+)")


def _overlay_repr(lower: str, higher: str) -> str:
    fields = dict(_REPR_FIELD.findall(lower))
    fields.update(_REPR_FIELD.findall(higher))
    names = [field.name for field in dataclasses.fields(yuio.color.Color)]
    return "<Color" + "".join(f" {n}={fields[n]}" for n in names if n in fields) + ">"


def _expected_drawn(by_id, entry, kind, is_unicode):
    value = _expected(entry, kind, is_unicode)
    for prefix, under in _LAID_UNDER.items():
        if entry["id"].startswith(prefix):
            value = _overlay_repr(_expected(by_id[under], kind, is_unicode), value)
    return value


def test_overlay_repr_lays_fields_over():
    lower, higher = "<Color fore=<ColorValue 9> bold=False>", "<Color bold=True>"
    assert _overlay_repr(lower, higher) == "<Color fore=<ColorValue 9> bold=True>"
```

- [ ] **Step 2: Run it to see it fail**

Run: `uv run pytest test/test_hl.py test/test_theme.py -x -q -k "TestHighlighterScope or TestDefaultLook"`
Expected: FAIL with `TypeError`: `_Probe` cannot be instantiated, since `highlight` is still abstract, and
`highlight` takes no context; `TestDefaultLook` names `colors:hl/added`.

- [ ] **Step 3: The template method and the hook**

`SyntaxHighlighter` gets a class docstring and the signatures above. `highlight` documents `ctx` (the code is drawn
inside its open scopes; open `ctx.scopes(color)` around the call to lay a colour under it) and `syntax` (the canonical
name from `get_highlighter`, which becomes `hl`'s `syntax`). `_highlight_code` documents that `hl` is open and that a
token's colour is `ctx.get_color("str esc")`. The module docstring lists it with `:private-members: _highlight_code`.
`_DummySyntaxHighlighter._highlight_code` returns `ColorizedString(ctx.get(COLOR), code, Color.NONE)`.

- [ ] **Step 4: Token names become leaf reads**

`_compile_state` turns the base and every token into names (`/` becomes a space), prefixes each token with the base's
names, and turns `""` into `None`, so nothing is built per token. `_CompiledState.base_color` holds the base's names.
`_highlight`, `_highlight_match` and `_highlight_nested` pass one `names: str | None` where they passed `(base, token)`.
`_HighlightContext(code, ctx)` keeps no colour table: it reads `ctx.get(COLOR)` once for text with no names, and reads
each leaf through `functools.partial(yuio.theme._StyleContext.get_color, ctx)`, bound once per call.
`append(names, start, end)` appends that colour and the text.

- [ ] **Step 5: The highlighters built on the hook**

`ReSyntaxHighlighter._highlight_code` replaces `highlight`. `_PyHighlighter._highlight_code` delegates to
`_PY_HIGHLIGHTER_INNER._highlight_code`, and its `highlight` handles doctests as above, otherwise calling
`super().highlight`. `_YamlHighlighter._highlight_code` appends block scalars under the names `"str"`. For this task
only, `_TbHighlighter._highlight_code` keeps today's body with `D = ctx.get(COLOR)` and `_StackColors` reading `tb/...`
from `ctx.theme`, and highlights a source line inside `with ctx.scopes(stack_colors.code_color):`.

- [ ] **Step 6: Every caller passes its context**

| Site | Becomes |
| --- | --- |
| `string.py:2738` `ReprContext.hl`, `string.py:2890` `_print_plain` | `with self.scopes(self._base_color):` around `self._hl.highlight(value, self, syntax="repr")` |
| `string.py:3844` `Hl.__colorized_str__` | `highlighter.highlight(code, ctx, syntax=syntax_name)` |
| `doc.py:456` `Formatter._format_Code` | `with self.ctx.scopes(self._text_color()):` around `highlighter.highlight(..., self.ctx, syntax=syntax_name)` |
| `cli.py:3410` `_CliFormatter._format_Usage` | `sh_usage_highlighter.highlight(..., self.ctx, syntax=sh_usage_syntax_name)` |
| `io.py:3162` `raw`, `io.py:5124` `formatStack` | `highlighter.highlight(tb, ctx, syntax=syntax_name)` and the same for `stack_info` |

`ReprContext.__init__` (`string.py:2297-2298`) does not change: it keeps the Python highlighter for `"repr"` and
reads `msg/text:code/repr` into `_base_color`, which `_flush_line`, `_push_color` and the two tints use. Unit 6
replaces them.

- [ ] **Step 7: The default theme's highlighter rules**

Add `rules` to `DefaultTheme` after `colors`, under a `Highlighted code` heading comment. Method: `msg/text:code` gives
`"hl": "primary_color"`; each `hl/{token}` entry gives one rule whose selector is the token's steps joined by spaces,
with no `hl` part, and whose value is the entry's (`"kwd": "bold"`, `"str esc": "accent_color"`,
`"doctest_marker continue": "secondary_color"`, …, 16 rules); `hl/metavar:sh-usage` and `hl/value:sh-usage` give
`"hl[syntax=sh-usage] metavar": "bold"` and `"hl[syntax=sh-usage] value": "normal"`. Hazards: `hl/flag` gets no rule,
since the token opens `flag`, a colour of `BaseTheme`; with no `hl` part, a theme's own one-condition rule such as
`kwd` wins on order; no two of these rules meet on one node, so their order does not matter. The 19 selectors are
listed exactly under "Interfaces produced" in the notes.

- [ ] **Step 8: Move the tests onto contexts and rules**

- `test/test_hl.py`: `highlighter.highlight(code, theme=theme, syntax=s)` becomes `_highlight(highlighter, code, theme,
  s)`, and `default_color=c` becomes `tint=c`. `theme.set_color("hl/{steps}:{syntax}", c)` becomes
  `theme.add_rule("hl[syntax={syntax}] {steps}", c)` with spaces for `/`: fixture lines 43-91 and lines 1120, 1182,
  1183, 1261, 1344, 1550-1638. The `tb/` lines 94-107 stay until Task 5.3.
- `setup_repr_hl` in `test/test_string.py` and `test/test_string_314.py`: keep `set_color` for `hl/punct:repr`,
  `hl/type:repr` and `hl/more:repr`, which `ReprContext._push_color` reads; drop the other five; add one
  `add_rule("hl[syntax=repr] …", …)` each for `kwd`, `str`, `str esc`, `punct`, `comment`, `lit` and `type`, with the
  colours the paths had.
- `test_importing_the_module_parses_nothing` becomes `test_importing_the_module_builds_no_block`: it prints only the
  classes holding a `_Theme__block` and expects `["[]"]`, since `DefaultTheme`'s rules are parsed with its class.

- [ ] **Step 9: Documentation**

- `hl.py`: the invisible block and the `get_highlighter` example use `ctx = yuio.string.ReprContext.make_dummy()` and
  `highlighter.highlight(code, ctx, syntax=...)`. `register_highlighter`: the first name is what `hl`'s `syntax` holds.
  `ReSyntaxHighlighter` and `State.base_color`: token names are read as names under `hl[syntax=…]`, each `/` step
  nested, under the base's names in a state that has one; this replaces the `:color-path:` sentence.
- `io-output.md`: `line = highlighter.highlight(code, ctx, syntax=canonical_syntax)` with `ctx` a `ReprContext`; rules
  name the canonical syntax, `hl[syntax=py]`, never `python`; a highlighter of your own implements `_highlight_code`.
- `CHANGELOG.md`: a 💥 entry: `highlight(code, ctx, /, *, syntax)` takes a `ReprContext` in place of `theme=`;
  `default_color=` is gone, so open `ctx.scopes(color)` around the call; it opens `hl[syntax=…]` and calls
  `_highlight_code`, which your own highlighter implements, and a subclass that overrides only `highlight` can't be
  instantiated; `ReSyntaxHighlighter` reads `str/esc` as `str esc` and raises `ValueError` when defined with a step
  that is not a name. A `changed` row in the migration table, padded to its widths: was
  `SyntaxHighlighter.highlight(code, theme=, syntax=, default_color=)`, and subclasses overriding it; is
  `highlight(code, ctx, syntax=...)` inside `with ctx.scopes(color):` for a default colour, and subclasses implement
  `_highlight_code(code, ctx, /, *, syntax)`.

- [ ] **Step 10: Run the gates**

Run: `uv run pytest test/test_hl.py test/test_theme.py test/test_string.py -q`, then `poe lint`, `poe type`, `poe test`
Expected: green; `git status --short test/regression_data` prints nothing, so all 261 `test_hl` goldens are unchanged.

- [ ] **Step 11: Commit**

```bash
git add yuio/hl.py yuio/string.py yuio/doc.py yuio/cli.py yuio/io.py yuio/theme.py \
  yuio/ext/ai/_data/guidance/references/io-output.md CHANGELOG.md \
  test/test_hl.py test/test_string.py test/test_string_314.py test/test_theme.py
git commit -m "Open hl[syntax=…] around highlighted code and read tokens as scopes"
```

### Task 5.3: The traceback opens `traceback` and `frame[origin]`

**Files:**
- Modify: `yuio/hl.py` (`_TbHighlighter`, 1726-1878; `_StackColors`, 1727-1744, goes), `yuio/theme.py`
  (`DefaultTheme.rules`)
- Test: `test/test_hl.py` (fixture 94-107; new classes `TestTracebackScopes`, `TestDefaultThemeTraceback`),
  `test/test_theme.py` (`_SCOPED`)

**Interfaces:**
- Consumes: Task 5.2's hook and `_highlight`.
- Produces: inside `hl[syntax=tb]`, the scope `traceback` with leaves `heading` and `message`, and per frame
  `traceback frame[origin=usr|lib]` with leaves `path`, `lineno`, `func`, `error` and a nested `hl[syntax=py]`.

| Site (today) | Draws | Reads after the task |
| --- | --- | --- |
| 1770 | `Traceback (most recent call last):` | leaf `heading` under `traceback` |
| 1771 | exception lines | leaf `message` under `traceback` |
| 1731, 1800-1816 | `File `, `, line `, `, in ` | `ctx.get(COLOR)` under `traceback frame[origin=…]` |
| 1732-1740 | path, line number, function | leaves `path`, `lineno`, `func` under the frame |
| 1742-1744, 1817-1821 | caret line | leaf `error` under the frame |
| 1741, 1823-1830 | source line | `py_highlighter.highlight(line, ctx, syntax=py_syntax)` inside the frame |
| 1798, 1818, 1823, 1839, 1854, 1866, 1875 | indentation, text outside a traceback | `Color.NONE`, written as today |

`origin` is `lib` when the file matches `_SITE_PACKAGES` or `_LIB_PYTHON` (1791-1796). It holds for the source and
caret lines that follow, and starts as `usr` once per call, as `stack_colors` does today.

- [ ] **Step 1: Write the failing test**

Append `"colors:tb/"` to `_SCOPED` (13 entries) and raise the per-kind count by 13. In `test/test_hl.py`:

```python
_TB = (
    "Traceback (most recent call last):\n"
    '  File "/home/me/a.py", line 1, in f\n'
    "    return g()\n"
    '  File "/usr/lib/python3.12/b.py", line 2, in g\n'
    "    return h\n"
    "           ^\n"
    "NameError: h\n"
)


def _tb_runs(theme, labels, tint=None):
    highlighter, syntax = yuio.hl.get_highlighter("python-traceback")
    return labeled(_highlight(highlighter, _TB, theme, syntax, tint), labels)


class TestTracebackScopes:
    def test_frames_and_leaves_open_by_origin(self):
        theme = yuio.theme.Theme()
        labels = {
            "traceback heading": Color.FORE_RED,
            "traceback message": Color.FORE_MAGENTA,
            "frame[origin=usr] > path": Color.FORE_GREEN,
            "frame[origin=lib] > path": Color.FORE_WHITE,
            "frame > lineno": Color.FORE_YELLOW,
            "frame > func": Color.FORE_CYAN,
            "frame > error": Color.FORE_BLUE,
        }
        for selector, color in labels.items():
            theme.add_rule(selector, color)
        assert [run for run in _tb_runs(theme, labels) if run[0]] == [
            ("traceback heading", "Traceback (most recent call last):\n"),
            ("frame[origin=usr] > path", '"/home/me/a.py"'),
            ("frame > lineno", "1"),
            ("frame > func", "f"),
            ("frame[origin=lib] > path", '"/usr/lib/python3.12/b.py"'),
            ("frame > lineno", "2"),
            ("frame > func", "g"),
            ("frame > error", "         ^\n"),
            ("traceback message", "NameError: h\n"),
        ]

    def test_a_source_line_is_python_inside_its_frame(self):
        theme = yuio.theme.Theme()
        theme.add_rule("frame[origin=lib] hl[syntax=py] kwd", Color.FORE_RED)
        runs = _tb_runs(theme, {"kwd": Color.FORE_RED})
        assert [run for run in runs if run[0]] == [("kwd", "return")]
        assert runs[runs.index(("kwd", "return")) - 1][1].endswith("in g\n    ")

    def test_indentation_keeps_no_color(self):
        theme = yuio.theme.Theme()
        theme.add_rule("traceback", Color.FORE_RED)
        runs = _tb_runs(theme, {"none": Color.NONE}, tint=Color.STYLE_ITALIC)
        assert [text for label, text in runs if label == "none"] == ["  "] * 5


class TestDefaultThemeTraceback:
    def test_frame_leaves_cancel_the_general_rules(self):
        highlighter, syntax = yuio.hl.get_highlighter("python-traceback")
        parts = list(_highlight(highlighter, _TB, yuio.theme.DefaultTheme(), syntax))
        path = parts[parts.index('"/home/me/a.py"') - 1]
        caret = parts[parts.index("         ^\n") - 1]
        assert path.fore == Color.FORE_MAGENTA.fore and not path.underline
        assert caret.fore == Color.FORE_RED.fore and not caret.bold
```

The last two tests pass already; they pin what must not change.

- [ ] **Step 2: Run it to see it fail**

Run: `uv run pytest test/test_hl.py test/test_theme.py -x -q -k "TestTracebackScopes or TestDefaultLook"`
Expected: FAIL: `test_frames_and_leaves_open_by_origin` finds no coloured path; `TestDefaultLook` names
`colors:tb/frame/lib`.

- [ ] **Step 3: Open the scopes**

Replace `_StackColors` and the transitional body as the table says. `traceback` opens once around the loop; `heading`
and `message` are read once under it. Each frame line opens `ctx.scope("frame", origin=origin)` around its reads and,
for a source line, around the nested `py_highlighter.highlight` call.

- [ ] **Step 4: The default theme's traceback rules**

Append to `DefaultTheme.rules`, under a `Tracebacks` heading comment:

```python
        "traceback heading": "bold error_color",
        "traceback message": "bold error_color",
        "frame[origin=lib]": "dim",
        "frame > func": "accent_color",
        "frame > lineno": "accent_color",
        # `path` is an underlined color and `error` a bold token; a frame's leaves are neither.
        "frame > path": ["accent_color", yuio.color.Color(underline=False)],
        "frame > error": ["error_color", yuio.color.Color(bold=False)],
```

Hazards, each checked by the record or by `TestDefaultThemeTraceback`:
- `tb/message` is an alias of `tb/heading`, so its rule names what `tb/heading` resolves to.
- `frame > path` outranks the implicit `path` rule, and `underline=False` cancels its underline.
- `frame > error` outranks `error` and switches its bold off. It uses `>` so that a Python `error` token in a frame's
  source line keeps its bold, as `hl/error:py` does today.
- No rule for `tb/frame/usr/code`: `hl` gives `primary_color`. None for the five `tb/frame/lib/...` aliases:
  `frame[origin=lib]` is `dim`, the leaves inherit it, and the `frame >` rules apply to both origins.

- [ ] **Step 5: Move the fixture's traceback lines onto rules**

Lines 94-107 of `test/test_hl.py` become:

```python
    theme.add_rule("traceback heading", Color.FORE_RED)
    theme.add_rule("traceback message", Color.FORE_RED)
    theme.add_rule("frame[origin=usr]", Color.FORE_WHITE)
    theme.add_rule("frame[origin=usr] > path", Color.FORE_CYAN)
    theme.add_rule("frame[origin=usr] > lineno", Color.FORE_YELLOW)
    theme.add_rule("frame[origin=usr] > func", Color.FORE_MAGENTA)
    theme.add_rule("frame[origin=usr] > hl", Color.FORE_WHITE)
    theme.add_rule("frame[origin=usr] > error", Color.FORE_RED)
    theme.add_rule("frame[origin=lib]", Color.FORE_BLACK)
    for leaf in ("path", "lineno", "func", "hl", "error"):
        theme.add_rule(f"frame[origin=lib] > {leaf}", Color.FORE_BLACK)
```

`tb/frame/usr/file` was a sibling of `.../code` and `.../highlight`; as `frame[origin=usr]` it is their parent. Both
set a foreground, so the goldens do not change.

- [ ] **Step 6: Run the gates**

Run: `poe lint`, `poe type`, `poe test`
Expected: green; `git status --short test/regression_data` prints nothing.

- [ ] **Step 7: Commit**

```bash
git add yuio/hl.py yuio/theme.py test/test_hl.py test/test_theme.py
git commit -m "Open traceback and frame scopes in the traceback highlighter"
```

### Task 5.4: The highlighters' path entries go, and the unit gate

**Files:**
- Modify: `yuio/theme.py` (`DefaultTheme.colors`, 3457-3488: 24 entries go), `CHANGELOG.md` (a theme entry, a table
  row, the YAML/TOML entry at 345-347)
- Test: `test/test_theme.py` (`TestDefaultTheme.test_config_highlighter_colors`, 632-636; new
  `test_default_colors_hold_no_highlighter_paths`)

**Interfaces:**
- Consumes: Tasks 5.2 and 5.3; the follow-ups' `scripts/capture_theme_record --check`.
- Produces: `DefaultTheme.colors` without the 24 entries. The 9 that stay, with their readers, are listed under "Path
  entries deleted" in the notes.

- [ ] **Step 1: Write the failing test**

```python
_HL_COLOR_PATHS = [
    "hl/kwd", "hl/str/esc", "hl/comment", "hl/lit", "hl/key", "hl/anchor", "hl/meta",
    "hl/added", "hl/removed", "hl/doctest_marker", "hl/doctest_marker/continue",
]


def test_default_colors_hold_no_highlighter_paths():
    colors = yuio.theme.DefaultTheme.colors
    assert [key for key in colors if key in _HL_COLOR_PATHS or key.startswith("tb/")] == []
```

`test_config_highlighter_colors` reads chains instead of paths:

```python
    def test_config_highlighter_colors(self):
        theme = yuio.theme.DefaultTheme()
        ctx = yuio.string.ReprContext.make_dummy(theme=theme)
        with ctx.scope("hl", syntax="yaml"):
            assert ctx.get_color("key") == Color.FORE_NORMAL | Color.STYLE_BOLD
            assert ctx.get_color("anchor") == theme.resolve_color("accent_color")
        with ctx.scope("hl", syntax="toml"):
            assert ctx.get_color("lit date") == ctx.get_color("lit")
```

- [ ] **Step 2: Run it to see it fail**

Run: `uv run pytest test/test_theme.py -x -q -k highlighter`
Expected: FAIL in `test_default_colors_hold_no_highlighter_paths`, listing `hl/kwd` and the 23 others.

- [ ] **Step 3: Check the record against today's tables**

Run: `uv run --no-sync python scripts/capture_theme_record --check`
Expected: every entry whose key is still in the tables matches.

- [ ] **Step 4: Delete the 24 entries**

Delete `hl/kwd`, `hl/str/esc`, `hl/comment`, `hl/lit`, `hl/key`, `hl/anchor`, `hl/meta`, `hl/added`, `hl/removed`,
`hl/doctest_marker`, `hl/doctest_marker/continue`, `tb/heading`, `tb/message` and the 11 `tb/frame/...` entries from
`DefaultTheme.colors`. No other entry names any of them as its value. Run the check of Step 3 again: it skips the 24
entries, and every other entry and every extra still matches (none of the three extras reads a deleted key).

- [ ] **Step 5: Confirm nothing reads them**

Run: `grep -rnE 'hl/(kwd|str/esc|comment|lit|key|anchor|meta|added|removed|doctest_marker)\b|tb/' yuio examples docs/source test --include='*.py' --include='*.md' --include='*.rst'`
Expected: hits in `test/test_theme.py`'s `_HL_COLOR_PATHS` and its `key.startswith("tb/")`, from Step 1, and otherwise
only in prose that unit 11 rewrites: `yuio/theme.py`'s theme reference (374-414) and `Theme.colors` docstring (2456,
2481, 2484), and `theming.md` (55). `string.py:2419` builds `hl/{tag}:repr` only for `punct`, `type`, `more`, `param` and
`space`.

- [ ] **Step 6: Changelog**

A 💥 entry: highlighted code and tracebacks take their colours from theme rules, so `hl/{token}:{syntax}`,
`msg/text:code/{syntax}` and `tb/...` no longer colour them, and the 24 entries are gone. It gives the rewrite: `kwd` or
`hl[syntax=py] kwd` for `hl/kwd:py`, `str esc` for `hl/str/esc`, `hl[syntax=py]` for `msg/text:code/py`,
`traceback heading` and `traceback message` for `tb/heading` and `tb/message`, `frame > path`, `frame > lineno`,
`frame > func`, `frame > error` and `frame > hl` for the `tb/frame/...` entries, and `frame[origin=lib]` for library
frames; a rule names the canonical syntax. It also says that a token rule applies to a scope of the same name anywhere,
so an inline tag such as `<c error>` or `<c comment>` draws in that token's colour. Add the matching `changed` row to
the table. In the YAML/TOML entry, "New theme colors: `hl/key` …, `hl/anchor` …, and `hl/lit/date` …" becomes "New
theme scopes: `key` …, `anchor` …, and `lit date` …".

- [ ] **Step 7: Run the unit gate**

Run: `poe lint`, `poe type`, `poe test`; then
`uv run --isolated --no-default-groups --group test --python 3.10 pytest test/test_hl.py test/test_theme.py test/test_string.py -x -q`
and the same with `--python 3.15t`, adding `test/test_string_314.py`; then `poe doc` (it needs `vhs`; where it is
missing, say so in the task report and carry on); then `git diff --stat <unit base> -- test/regression_data`, where
`<unit base>` is the commit before Task 5.1.
Expected: green everywhere; the diff prints nothing.

- [ ] **Step 8: Compare the benchmark with its bands**

Run, as `benchmark-baseline.md` describes (pinned, three runs alternating interpreters, the colour variables unset, no
CPU-heavy job): `taskset -c 4 uv run --no-sync python scripts/bench_theme --repeat 15` and
`taskset -c 4 uv run --isolated --no-default-groups --python 3.10 python scripts/bench_theme --repeat 15`.
Expected: each workload's median of three runs at or below the top of its band. `highlight` is the workload this unit
moves; the prototype ran at today's speed with Task 5.2's reads. A workload above its band blocks the unit.

- [ ] **Step 9: Commit**

```bash
git add yuio/theme.py test/test_theme.py CHANGELOG.md
git commit -m "Remove the theme entries that only highlighters read"
```
