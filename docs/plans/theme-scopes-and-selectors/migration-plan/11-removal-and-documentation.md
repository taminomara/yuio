# Theme Scopes and Selectors, Unit 11, Removing Paths and Updating the Documentation: Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Delete colour paths, the decoration tables, every removed method and the bridge; make the colours table accept names only; and write the documentation of the new model.

**Architecture:** The contexts and inline tags take names only, the examples move to rules, the path lookup and the bridge leave `Theme`, and the theme-file loader sets colours only. The reference of scopes and slots replaces the path list and is checked against the record and the source by a test.

**Tech Stack:** Python 3.10 to 3.15 including the free-threaded 3.15t build; `typing-extensions` only at runtime; pytest with pytest-regressions and Sybil; pyright (strict), ty, pyrefly; ruff; poethepoet; tox; uv.

**Spec:** `docs/plans/theme-scopes-and-selectors/feature-implementation-plan.md` and `docs/plans/theme-scopes-and-selectors/feature-specification.md`, with the decision logs under `artifacts/`, the vocabulary in `artifacts/scope-model.md` and the record in `test/theme_record.json`. This is one of eight unit plans; [`00-overview.md`](00-overview.md) says how they fit together and where they depart from the feature plan.

**Planning notes:** [`notes/11-removal-and-documentation.md`](notes/11-removal-and-documentation.md) records the interfaces between this unit and the others, its record items, the entries it deletes, the decisions made while planning and the probes behind them.

## Global Constraints

The section "Global Constraints" of [`00-overview.md`](00-overview.md) binds every task of this plan. Read it before the first task, and hand it to every implementer and reviewer. Its "Record bookkeeping" table gives the value the two counts in `test/test_theme.py` must have after each task.

## Review Focus

Inputs and conditions in this unit's area that the spec implies and that are most likely to bite, each with the test that pins it.

1. A leftover path, bad colour text or non-name key in a class's `colors` fails when the class is created and names the
   class, table and key (risk R7): `TestColorsTable.test_a_mistake_fails_where_the_class_is_written`.
2. A derived theme's colour, and a theme file's colour, beat what `DefaultTheme.for_term` computes on every terminal
   kind, now that it calls `set_color`: `TestColorsTable.test_a_derived_table_beats_what_for_term_sets`,
   `TestLoad.test_a_file_color_beats_what_for_term_sets`.
3. The reference shows how scopes nest, not only which exist: a part of a recorded chain that sits elsewhere in the
   reference, or lacks its attribute there, fails. Pinned by
   `TestReference.test_every_recorded_chain_nests_as_the_reference_shows`, which would catch the grid option's missing
   `aside > punct`. `TestExampleThemes` pins the example rules against `DefaultTheme`'s.

The coverage of every row of the specification's edge-case tables is in Task 11.4, Step 4.

---

## Unit 11: Remove paths and update the documentation

After unit 10 every module opens scopes, no colour path or decoration key is left in `DefaultTheme` or `TestTheme`, and
nothing in `yuio/` reads one. What is left is the bridge as units 4 to 7 built it and the old surface:

- the `get_color` overrides of `ReprContext` and `RenderContext`;
- unit 6's `ReprContext._color_scope`, the one method behind tag bodies, backtick spans, `default_color=`, `base_color=`,
  `color=` and `_unwrap_base_color`;
- unit 7's colour-path branch for `HighlightedRegion.color` and the path contract of `Formatter._with_indent`;
- `ReprContext.to_color` and `get_msg_decoration`;
- unit 5's bound read of `yuio.theme._StyleContext.get_color` in `_HighlightContext`, which exists only because the
  bridge's dispatch was slow;
- the path lookup, the decoration tables and their setters on `Theme`, and the engine's bridge (`bridge=`,
  `_color_names`, `_Compiled.names_scopes`, `lookup`);
- `scripts/capture_theme_record` and the follow-ups' tests that run or import it, and `_SCOPED` with its test;
- examples, documentation themes and guidance that still set or describe paths and decoration keys.

This unit deletes all of it, turns on the three engine behaviours that could not hold while paths lived in `colors` (a
malformed `colors` table fails when the class is created, `check()` raises `ThemeError`, a colour code is not a name),
and writes the reference and the release notes. When it starts, the record holds `285 + 77 + 41`
entries: one marked removed, and `41` `extra:` ids; `402` entries are checked by the look
test. `<unit base>` below is the commit before Task 11.1. Line numbers are today's; units 5 to 10 move them, so find the
named symbol.

### Task 11.1: The contexts, inline tags and document regions take names only

**Files:**
- Modify: `yuio/string.py` (`ReprContext.get_color` :2339, the override that sends a path to `Theme.get_color`;
  `ReprContext.to_color` :2373; `ReprContext.get_msg_decoration` :2383; unit 6's `ReprContext._color_scope` beside
  `get_color` and its callers: `colorize` (tag bodies and backtick spans, `default_color=`),
  `WithBaseColor.__colorized_str__`, the join helpers' `_render`, and `_unwrap_base_color`, which unit 6 already moved
  from `to_color` to `_color_scope`; the tag pattern `__TAG_RE`
  :1610; `:exclude-members: get_color, cache_key` :26)
- Modify: `yuio/widget.py` (the `RenderContext.get_color` override the follow-ups added)
- Modify: `yuio/doc.py` (`Formatter._format_inline_HighlightedRegion`: the branch that reads a colour path as a tint;
  `Formatter._with_indent` docstring)
- Modify: `yuio/hl.py` (`_HighlightContext`: the `functools.partial(yuio.theme._StyleContext.get_color, ctx)` read)
- Test: `test/test_string.py` (`TestScopes`: replaces `test_a_color_path_goes_to_the_theme_lookup` :7278),
  `test/test_widget.py` (`TestRenderContextScopes`: replaces the follow-ups' `test_a_color_path_goes_to_the_theme_lookup`),
  `test/test_doc.py` (new test in unit 7's `TestInlineScopes`), `test/test_theme.py`
  (`TestCopyAndForTerm.test_a_used_theme_can_be_duplicated` :878), and the tests Step 1 finds

**Interfaces:**
- Consumes: unit 6's one-pass `colorize` and `_color_scope`; unit 7's `_format_inline_HighlightedRegion`; unit 5's
  `_HighlightContext`; the follow-ups' `RenderContext.get_color` dispatch; `_StyleContext.get_color` and `scopes`, which raise
  `ValueError` on a word that is not a `name`.
- Produces: `ReprContext.get_color` and `RenderContext.get_color` are `_StyleContext.get_color`. A string passed as a
  tag body, `default_color=`, `base_color=`, `color=`, a region's `color` or `_with_indent`'s colour goes to
  `ctx.scopes()` or `ctx.get_color()` and must be names. A tag body is `names` with optional spaces round it; anything
  else is not a tag. Nothing in `yuio/` reaches `Theme.get_color`, `Theme.to_color` or `Theme.get_msg_decoration`, so
  Task 11.3 can delete them.

- [ ] **Step 1: Check that no path is passed through a context, before the dispatch goes**

These are the unit's path greps; Task 11.6 Step 5 runs them again. They need GNU grep (`grep -E` with `\b`). Set them once
in a bash shell from the repository root:

```bash
FAM='(msg|menu|task|hl|tb|log|term|role)'
# C: a colour path, a colour code or a path tag passed through a context or a colour argument.
C="\\b(get_color|to_color|get_msg_decoration|scopes?)\\(f?[\"'][^\"']*(\\b${FAM}[/:]|#)|\\.path\\(f?[\"'][^\"']*[/:#]|(color|scope)=f?[\"'][^\"']*(\\b${FAM}[/:]|#)|<c [^>]*[/:@][^>]*>"
# K: a decoration key, or a call that reads one.
K="get_msg_decoration\\(|decoration_path|[\"'\`](heading/([0-9]+|section|\\{level\\})|progress_bar/[a-z_]+|spinner/(pattern|static_symbol)|hr/[0-9{][a-z}]*/[a-z_]+|menu/(input|question|choice|help)/[a-z_/{}]+|admonition/(title|body)|menuselection_separator|thematic_break)[\"'\`]"
# P: a colour path written in a string, a tag or a code span, f-strings included.
P="([\"'\`]|<c [^>]*)${FAM}/[A-Za-z0-9_{}/-]*|[\"'\`](log|task|msg|menu)(/[a-z_/{}]+)?:[a-z{]"
# N: a name or a piece of machinery this unit removes.
N="\\b(to_color|get_msg_decoration|msg_decorations(_unicode|_ascii)?|set_msg_decoration_(unicode|ascii)|_set_msg_decoration_(unicode|ascii)_if_not_overridden|_set_color_if_not_overridden|_set_if_not_overridden|set_color_path|reset_color|[a-z_]*decoration_path|decoration_color_path|_PathCache|_color_names|_is_color_name|names_scopes|_color_scope|_is_scoped|_SCOPED|capture_theme_record|color-path|decoration-path|all-color-paths|all-decorations)\\b|ColorTree|color_tree|bridge=|theme\\.get_color\\(|get_theme\\(\\)\\.get_color\\(|\\brc\\.set_color\\(|def (get_color|to_color)\\(self, (paths|color_or_path)"
S=(yuio examples docs test README.md --include='*.py' --include='*.md' --include='*.rst' --include='*.json' --include='*.tape' --include='*.css' --exclude-dir=plans --exclude-dir=research --exclude-dir=regression_data --exclude-dir=build --exclude=theme_record.json)
```

Run: `grep -rnE "$C|$K" "${S[@]}"`
Expected: hits only in `yuio/theme.py` (the path lookup, the tables and the module docstring, which Tasks 11.3 and
11.5 replace), the guidance pages, documentation pages and examples Tasks 11.2 and 11.6 rewrite, and the tests this
task and Task 11.3 rewrite. Any hit in other code under `yuio/` is a path an earlier unit left on the bridge: move it to
the scope its record entry names, here, and name it in the task report. Any other hit in `test/` is a test still
comparing against a path: rewrite it to the scope it names. `test_no_tag_in_the_package_names_a_color_path` (unit 6)
holds the tag pattern itself and stays.

Run: `grep -rnE '_color_scope|names_scopes|_StyleContext\.get_color' yuio --include='*.py'`
Expected: the sites in the file list, and definitions inside `yuio/theme.py`.

- [ ] **Step 2: Write the failing tests**

```python
# test/test_string.py, TestScopes, replacing test_a_color_path_goes_to_the_theme_lookup
    @pytest.mark.parametrize(
        "spec", ["msg/text:info", "task/log", "log:info", "#ff8800", "bg#202020"]
    )
    def test_a_path_or_a_color_code_is_not_a_name(self, spec):
        ctx = make_ctx({})
        with pytest.raises(ValueError):
            ctx.get_color(spec)
        with pytest.raises(ValueError):
            with ctx.scopes(spec):
                pass

    @pytest.mark.parametrize("body", ["msg/text:info", "hl/flag:sh-usage", "1x", "Foo"])
    def test_a_tag_that_is_not_a_list_of_names_prints_as_written(self, body):
        ctx = make_ctx({})
        assert str(yuio.string.colorize(f"<c {body}>x</c>", ctx=ctx)) == f"<c {body}>x"
        assert yuio.string.strip_color_tags(f"<c {body}>x</c>") == f"<c {body}>x"

    @pytest.mark.parametrize("spec", ["#ff8800", "msg/text:info"])
    def test_a_color_code_or_path_where_a_color_is_named_raises(self, spec):
        ctx = make_ctx({})
        with pytest.raises(ValueError):
            yuio.string.colorize("x", ctx=ctx, default_color=spec)
        with pytest.raises(ValueError):
            ctx.str(yuio.string.WithBaseColor("x", base_color=spec))
        with pytest.raises(ValueError):
            ctx.str(yuio.string.JoinStr(["x"], color=spec))


# test/test_widget.py, TestRenderContextScopes, replacing test_a_color_path_goes_to_the_theme_lookup
    @pytest.mark.parametrize("spec", ["msg/text:info", "task/log", "#ff8800"])
    def test_a_path_or_a_color_code_is_not_a_name(self, rc, spec):
        with pytest.raises(ValueError):
            rc.get_color(spec)
        with pytest.raises(ValueError):
            rc.write("x", color=spec)


# test/test_doc.py, TestInlineScopes
    def test_a_region_color_that_is_not_names_raises(self):
        ctx = yuio.string.ReprContext.make_dummy()
        doc = yuio.doc.Document(
            items=[yuio.doc.Paragraph(items=[yuio.doc.HighlightedRegion("x", color="role/flag")])]
        )
        with pytest.raises(ValueError):
            yuio.doc.Formatter(ctx).format(doc)
```

In `test_a_used_theme_can_be_duplicated`, replace `ctx.get_color("msg/text:info")` with a read under
`ctx.scope("msg", tag="info")`. `Foo` prints as written today too; it pins that a path now behaves as any other text
that is not a tag. `test_loose_spacing_in_a_color_string_does_not_matter` (`<c  bold >`) must keep passing.

- [ ] **Step 3: Run them to see them fail**

Run: `uv run pytest test/test_string.py test/test_widget.py test/test_doc.py -x -q -k "not_a_name or prints_as_written or where_a_color_is_named or not_names_raises"`
Expected: FAIL: `get_color("msg/text:info")` returns a colour instead of raising; `<c msg/text:info>x</c>` prints `x`;
the region draws as a tint.

- [ ] **Step 4: Delete the bridge from the contexts, `colorize`, documents and highlighters**

- Delete the three `ReprContext` methods and the follow-ups' `RenderContext.get_color` override; both contexts now use
  `_StyleContext.get_color`.
- Delete `ReprContext._color_scope`. Each caller opens `ctx.scopes(spec)` instead, so a name opens scopes, a `Color` a
  tint, `None` nothing, and anything else raises `ValueError`. `_unwrap_base_color` goes from `_color_scope` to
  `ctx.scopes` the same way.
- Narrow the tag pattern's open-tag group to `<c (?P<tag_open> *[a-z][a-z0-9_-]*(?: +[a-z][a-z0-9_-]*)* *)>`. A body
  that is not names no longer matches, so the open tag prints as written and its `</c>` is handled like any other close
  tag, as `<c Foo>` is today. `strip_color_tags` shares the pattern and keeps such text.
- In `_format_inline_HighlightedRegion`, delete the branch that turns a `color` that is not all names into a tint;
  `spec` is `node.color`. `_with_indent`'s docstring says its colour is a leaf name, or `None`.
- `_HighlightContext` reads each leaf with `ctx.get_color(names)`. With the override gone this is
  `_StyleContext.get_color`, and the end benchmark (Task 11.6) confirms the cost. If `highlight` is above its band
  there, put back the bound read with a comment saying why, and report it.
- Drop `get_color` from the `:exclude-members:` list in `yuio/string.py`'s module docstring, and delete "a colour path
  still works until a later release" from the docstrings of `WithBaseColor`, the join helpers and `colorize`.

- [ ] **Step 5: Run the gates**

Run: `poe lint`, `poe type`, `poe test`
Expected: green; `git status --short test/regression_data` prints nothing.

- [ ] **Step 6: Commit**

```bash
git add yuio/string.py yuio/widget.py yuio/doc.py yuio/hl.py test
git commit -m "Read colors, inline tags and document regions by name only"
```

### Task 11.2: Examples and the documentation's theme files use names, rules and slots

**Files:**
- Modify: `examples/theme.py` (`BlockProgressTheme` :7-32), `examples/docs/themes_accent_colors.py` (`Theme` :6-11),
  `examples/docs/themes_dynamic_colors.py` (`Theme.for_term` :33-35), `examples/docs/themes_message_decorations.py`
  (`Theme` :5-13), `examples/docs/themes_progress_bars.py` (`Theme` :6-17)
- Modify: `docs/source/_tapes/theme.json` (16 `term/{name}` keys), `docs/source/by_example/themes.rst` (the `:lines:`
  of its five `literalinclude`s), `docs/source/cookbook/custom_tasks.rst` (annotation 4 at :49, `:lines:` at :37 and
  :59), `docs/source/cookbook/log_tasks.rst` (:72-84)
- Modify: `yuio/ext/ai/_data/guidance/references/theming.md` (what units 7, 9 and 10 left of the decoration-key
  sections: the overriding sample at :22-34, the custom-tag decoration paragraph at :89-98, "Decorations, spinner,
  progress bar" at :153-177), `yuio/ext/ai/_data/guidance/references/io-tasks.md` (the see-also at :316-317)
- Test: `test/test_theme.py` (new class `TestExampleThemes`)

These are the leftovers units 9 and 10 list for this unit. Two items of their lists are done elsewhere:
`examples/cookbook/custom_task.py` moved whole in unit 9, and `test/test_theme.py:878` is rewritten in Task 11.1, which
deletes the dispatch it relies on.

**Interfaces:**
- Consumes: `DefaultTheme.rules` and the `term_{name}` colours (units 5 to 10): unit 7's `heading[level=1]`, unit 9's
  `task[status=running]`, `task > bar` and `task > bar > done`, unit 10's `msg[tag=…]` and `task > pane`;
  `Theme.set_color`, `resolve_color`.
- Produces: no example, tape theme file, documentation snippet or guidance sample sets a path or a decoration table, or
  calls `_set_color_if_not_overridden`, so Task 11.3 deletes them without breaking `poe type` or the recordings
  `poe doc` makes.

- [ ] **Step 1: Write the failing test**

```python
import runpy

EXAMPLES = pathlib.Path(__file__).parent.parent / "examples"


def _example_ctx(path, cls, **kwargs):
    theme = runpy.run_path(str(EXAMPLES / path))[cls]()
    return yuio.string.ReprContext.make_dummy(theme=theme, **kwargs)


class TestExampleThemes:
    @pytest.mark.parametrize(
        ("path", "cls"),
        [("theme.py", "BlockProgressTheme"), ("docs/themes_progress_bars.py", "Theme")],
    )
    def test_bar_and_spinner(self, path, cls):
        ctx = _example_ctx(path, cls)
        with ctx.scope("task", status="running"):
            assert ctx.get(yuio.theme.SPINNER) == tuple("|||/-\\")
            with ctx.scope("bar"):
                assert ctx.get(yuio.theme.BAR_START) == "|"
                assert ctx.get(yuio.theme.BAR_DONE) == "█"
                assert ctx.get(yuio.theme.BAR_TRANSITION) == tuple("█▉▊▋▌▍▎▏ ")
        # Without Unicode the bar keeps DefaultTheme's look.
        plain = _example_ctx(path, cls, is_unicode=False)
        with plain.scope("task", status="running"), plain.scope("bar"):
            parts = [plain.get(slot) for slot in (yuio.theme.BAR_START, yuio.theme.BAR_END, yuio.theme.BAR_DONE)]
            assert parts == ["[", "]", "-"]

    def test_first_heading_takes_heading_color(self):
        ctx = _example_ctx("theme.py", "BlockProgressTheme")
        with ctx.scope("heading", level=1):
            assert ctx.get(COLOR).fore == ctx.theme.resolve_color("heading_color").fore

    @pytest.mark.parametrize(
        ("path", "cls"),
        [("theme.py", "BlockProgressTheme"), ("docs/themes_accent_colors.py", "Theme")],
    )
    def test_gradient_from_terminal_colors(self, path, cls):
        support, palette = terminal_kinds()["true-dark"]
        ctx = _example_ctx(path, cls, color_support=support, palette=palette)
        with ctx.scope("task"), ctx.scope("bar"), ctx.scope("done"):
            assert ctx.get(yuio.theme.GRADIENT) == (
                Color(fore=palette.bright_yellow),
                Color(fore=palette.bright_red),
            )

    def test_message_markers(self):
        ctx = _example_ctx("docs/themes_message_decorations.py", "Theme", is_unicode=False)
        with ctx.scope("heading", level=1):
            assert ctx.get(yuio.theme.MARKER) == "=> "
        with ctx.scope("msg", tag="info"):
            assert ctx.get(yuio.theme.MARKER) == "-> "

    def test_dynamic_background(self):
        support, palette = terminal_kinds()["true-dark"]
        ctx = _example_ctx(
            "docs/themes_dynamic_colors.py", "Theme", color_support=support, palette=palette
        )
        assert ctx.theme.resolve_color("dark_magenta_bg").back is not None

    # Unit 9 moved this example; the test pins that its rule still wins.
    @pytest.mark.skipif(sys.version_info < (3, 11), reason="the example imports typing.Never")
    def test_custom_task_spinner(self):
        for is_unicode, frames in [(True, "⠋⠙⠹⠸⠼⠴⠦⠧⠇⠏"), (False, "|-+x*")]:
            ctx = _example_ctx("cookbook/custom_task.py", "CustomTheme", is_unicode=is_unicode)
            with ctx.scope("task", status="running"):
                assert ctx.get(yuio.theme.SPINNER) == tuple(frames)
```

- [ ] **Step 2: Run it to see it fail**

Run: `uv run pytest test/test_theme.py -x -q -k TestExampleThemes`
Expected: FAIL: the examples still set decoration tables, so `SPINNER` reads DefaultTheme's frames.
`test_custom_task_spinner` and `test_dynamic_background` pass already: unit 9 moved the custom task, and today's
`_set_color_if_not_overridden` already writes `dark_magenta_bg` into the running class's block. They guard the switch
to `set_color` and the selectors.

- [ ] **Step 3: Rewrite the example themes**

Each example keeps its comments and its look. Each rule uses the selector of the `DefaultTheme` rule it means to beat,
as units 7, 9 and 10 wrote it, so the two tie on conditions and the example's rule, written later, wins. A selector with
fewer conditions loses, and the test above fails; check with
`uv run --no-sync python -c "import yuio.theme as t; print(*t.DefaultTheme.rules, sep='\n')"`.

- `BlockProgressTheme`: `colors = {"accent_color": "red", "accent_color_2": "magenta"}`; `rules` maps `"task > bar"` to
  `[BAR_START("|", ascii="["), BAR_END("|", ascii="]"), BAR_DONE("█"), BAR_PENDING(" "), BAR_TRANSITION("█▉▊▋▌▍▎▏ ")]`
  (the ASCII forms keep today's look on ASCII terminals, where these themes set nothing), `"task > bar > done"`
  to `GRADIENT("term_bright_yellow", "term_bright_red")`, `"task[status=running]"` to `SPINNER("|||/-\\")`, and
  `"heading[level=1]"` to `"heading_color"`.
- `themes_accent_colors.Theme`: `colors = {"accent_color": "red"}` and the same `GRADIENT` rule.
- `themes_progress_bars.Theme`: the bar and spinner rules of `BlockProgressTheme`.
- `themes_message_decorations.Theme`: `rules = {"heading[level=1]": MARKER("=> "), "msg[tag=info]": MARKER("-> ")}`;
  plain ASCII values need no `ascii=`, so the second table goes.
- `themes_dynamic_colors.Theme.for_term`: `theme.set_color("dark_magenta_bg", yuio.color.Color(back=dark_magenta))`.

Run `grep -rnE "$C|$K|$P|$N" examples`, with the patterns of Task 11.1 Step 1.
Expected after this step: nothing. A hit is a leftover no unit listed: move it the same way and name it in the task
report.

- [ ] **Step 4: Rewrite the documentation's theme files and snippets**

Rename the 16 keys of `docs/source/_tapes/theme.json` from `term/{name}` to `term_{name}`. In `log_tasks.rst`, describe the
prefix as the marker of the `task pane` scope (`" │  "`, and `" |  "` without Unicode, as the record has them), replace
the snippet with a theme whose `rules` map `"task > pane"` (unit 10's selector) to
`[yuio.theme.MARKER("▎ ", ascii="| "), "blue dim"]`, add `import yuio.theme` to it, and drop its `.. skip: next` so
Sybil runs it. In `custom_tasks.rst`, annotation 4 says the widget draws under `task[status=running]` and writes its
parts in the leaves `marker` and `sep`, so the theme's task rules colour it. Update every `:lines:` range to the files as
they are now, including `custom_task.py` after unit 9.

In the guidance, the samples in the sections the file list names become `rules` with slot values and the selectors
above, and the prose that lists decoration keys names the slot and the scope it is read in. Task 11.6 rewrites the rest
of `theming.md`.

- [ ] **Step 5: Run the test to see it pass**

Run: `uv run pytest test/test_theme.py -x -q -k TestExampleThemes` and `uv run pytest docs/source/cookbook/log_tasks.rst -q`
Expected: PASS; Sybil runs the snippet on Python 3.14 and later.

- [ ] **Step 6: Run the gates**

Run: `poe lint`, `poe type`, `poe test`
Expected: green; `git status --short test/regression_data` prints nothing.

- [ ] **Step 7: Commit**

```bash
git add examples docs/source/_tapes/theme.json docs/source/by_example/themes.rst docs/source/cookbook yuio/ext/ai/_data/guidance/references test/test_theme.py
git commit -m "Write the example themes with names, rules and slots"
```

### Task 11.3: Themes lose paths, decoration tables and the bridge

**Files:**
- Modify: `yuio/theme.py` (the symbols in the table under Step 6), module docstring `Theme` listing (:17-49)
- Modify: `test/conftest.py` (`TestTheme` :41-91: the decoration tables and any key that is not a name)
- Delete: `scripts/capture_theme_record`
- Test: `test/test_theme.py` (new `TestColorsTable`, `TestCheck`; `TestDefaultLook`; `TestThemeRecord`: the follow-ups'
  fixture `capture_script` and its four script tests go with the script; the rewrites in Step 8)

**Interfaces:**
- Consumes: Task 11.1 (no caller of `Theme.get_color`, `to_color`, `get_msg_decoration`); Task 11.2 (no example uses
  them); the follow-ups' `scripts/capture_theme_record --check`, its two suite tests, `_SCOPED`, `_is_scoped` and `_drawn`; unit 5's
  `_LAID_UNDER`, `_overlay_repr` and `_expected_drawn`; unit 10's statement that no path key is left in either theme.
- Produces:
  - `Theme.colors: Mapping[str, str | Color]`, read on a class or an object, is the class's own table as written, read
    only, like `Theme.rules`. A key that is not a `name`, a value that is neither colour text nor a `Color`, malformed
    colour text, or a table that is not a mapping raises `ThemeError("<Class>.colors[<key>]: …")` when the class is
    created.
  - `Theme.set_color(name: str, color: str | Color, /) -> None` raises `ThemeError("set_color('<name>'): …")` for the
    same mistakes. `resolve_color(color: str, /) -> Color` raises `ThemeError` for a word that is neither a name nor a
    colour code.
  - `Theme.check() -> None` raises `ThemeError("color names refer to each other in a loop: a -> b -> c -> a")` for the
    first loop, whatever the warning filters, and warns about nothing.
  - `_Compiled(blocks, warn, /)`; `_parse_color(name, value, /) -> _ColorText`; `_parse_color_text(text, /)`.

- [ ] **Step 1: Check the record against today's tables one last time**

Run: `uv run --no-sync python scripts/capture_theme_record --check`
Expected: passes, checking the entries whose keys are still in today's tables. Then list what is left:
`uv run --no-sync python -c "import yuio.theme as t, test.conftest as c; print([k for k in t.DefaultTheme.colors if not t._is_name(k)], dict(getattr(t.DefaultTheme, 'msg_decorations_unicode', {})), [k for k in c.TestTheme.colors if not t._is_name(k)])"`
Expected: `[] {} []`. Units 5 to 10 deleted every path key and every decoration key; only the two empty decoration
tables are left on each theme. Any key printed is one an earlier unit left: name it in the task report and delete it in
Step 5 with the rest.

- [ ] **Step 2: Write the failing tests**

```python
class TestColorsTable:
    @pytest.mark.parametrize(
        ("key", "value"),
        [("msg/text:info", "red"), ("task/log", "dim"), ("log:info", "red"), ("", "bold"),
         ("Odd", "bold"), (5, "bold"), ("x", "bold;red"), ("x", "#12345"), ("x", "a/b"), ("x", 5)],
    )
    def test_a_mistake_fails_where_the_class_is_written(self, key, value):
        with pytest.raises(ThemeError, match=re.escape(f"Broken.colors[{key!r}]")):

            class Broken(yuio.theme.Theme):
                colors = {key: value}

    def test_a_table_that_is_not_a_mapping_fails(self):
        with pytest.raises(ThemeError, match=r"Broken\.colors"):

            class Broken(yuio.theme.Theme):
                colors = ["bold"]  # type: ignore

    @pytest.mark.parametrize(("name", "color"), [("a/b", "bold"), ("", "bold"), ("x", "bold;red")])
    def test_set_color_checks_what_it_is_given(self, name, color):
        with pytest.raises(ThemeError, match=re.escape(f"set_color({name!r})")):
            yuio.theme.Theme().set_color(name, color)

    @pytest.mark.parametrize("text", ["#ffxxyy", "bg#ffxxyy", "msg/text:info"])
    def test_resolve_color_reads_names_and_codes_only(self, text):
        with pytest.raises(ThemeError):
            yuio.theme.Theme().resolve_color(text)

    def test_colors_read_on_a_class_are_its_own_table(self):
        class A(yuio.theme.Theme):
            colors = {"a": Color.FORE_RED, "ab": Color.FORE_GREEN}

        class B(A):
            colors = {"ab": Color.FORE_MAGENTA}

        class Bare(B):
            pass

        theme = B()
        theme.set_color("c", Color.FORE_BLUE)
        assert dict(B.colors) == dict(theme.colors) == {"ab": Color.FORE_MAGENTA}
        assert dict(Bare.colors) == {}
        assert theme.resolve_color("a") == Color.FORE_RED
        assert theme.resolve_color("ab") == Color.FORE_MAGENTA
        assert theme.resolve_color("c") == Color.FORE_BLUE

    @pytest.mark.parametrize("kind", list(terminal_kinds()))
    def test_a_derived_table_beats_what_for_term_sets(self, kind):
        class Mine(yuio.theme.DefaultTheme):
            colors = {"low_priority_color_a": Color.FORE_RED, "term_red": Color.FORE_GREEN}

        support, palette = terminal_kinds()[kind]
        ctx = yuio.string.ReprContext.make_dummy(theme=Mine(), color_support=support, palette=palette)
        assert ctx.theme.resolve_color("low_priority_color_a") == Color.FORE_RED
        assert ctx.theme.resolve_color("term_red") == Color.FORE_GREEN


class Looped(yuio.theme.Theme):
    colors = {"a": "b", "b": "c", "c": "a"}


class TestCheck:
    @pytest.mark.parametrize("action", ["ignore", "error", "always"])
    def test_a_loop_raises_naming_its_colors_in_order(self, action):
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter(action)
            with pytest.raises(ThemeError, match=r"a -> b -> c -> a"):
                Looped().check()
        assert caught == []

    def test_a_theme_that_warned_still_raises(self):
        theme = Looped()
        with pytest.warns(yuio.theme.RecursiveThemeWarning):
            theme.resolve_color("a")
        with pytest.raises(ThemeError):
            theme.check()

    def test_an_adapted_copy_is_checked(self):
        class Adapting(yuio.theme.Theme):
            def for_term(self, term, palette, /):
                theme = super().for_term(term, palette)
                theme.set_color("x", "y")
                theme.set_color("y", "x")
                return theme

        assert Adapting().check() is None
        with pytest.raises(ThemeError, match=r"x -> y -> x"):
            Adapting().for_term(yuio.term.Term(io.StringIO()), None).check()

    def test_a_sound_theme_returns_nothing_and_warns_nothing(self):
        class Empty(yuio.theme.Theme):
            colors = {"bold": ""}

        with warnings.catch_warnings():
            warnings.simplefilter("error")
            assert yuio.theme.DefaultTheme().check() is None
            assert Empty().check() is None
            assert Empty().resolve_color("bold") == Color.NONE
```

`TestDefaultLook`: in the follow-ups' test, replace the `_is_scoped(entry)` filter with `"removed" not in entry`, rename the test
`test_every_entry_looks_as_recorded`, and assert `len(moved) == 402` (every entry but the one marked
removed), once per terminal kind and Unicode setting as the follow-ups' test does. `_drawn` (the follow-ups: a style flag that is off
compares equal to an unset one) and `_LAID_UNDER`, `_overlay_repr` and `_expected_drawn` (unit 5: four `colors:hl/`
baselines are a path's own colour, while the token is drawn over `msg/text:code`) stay; they describe how the record
compares, not the bridge.
`TestThemeRecord.test_every_theme_entry_is_recorded_once` becomes `test_every_entry_is_recorded_once`: it keeps
the uniqueness, the follow-ups' exact set of the `41` `extra:` ids and `len(ids) == 285 + 77 + 41`,
and drops the comparison with today's tables.

- [ ] **Step 3: Run them to see them fail**

Run: `uv run pytest test/test_theme.py -q -k "TestColorsTable or TestCheck or TestDefaultLook or TestThemeRecord"`
Expected: FAIL: the classes with paths are created, `set_color` and `resolve_color` take paths, `colors` merges the
bases, `check()` raises `RecursiveThemeWarning`. `test_a_derived_table_beats_what_for_term_sets` and the record tests
pass already; they guard the switch.

- [ ] **Step 4: Delete `_SCOPED` and the capture script**

Delete `_SCOPED`, `_is_scoped` and the follow-ups' test of them, `TestDefaultLook.test_an_item_ending_in_a_slash_covers_every_id_under_it`.
`git rm scripts/capture_theme_record`: it reads the tables the next step deletes. Delete every test that runs or
imports the script: the follow-ups' fixture `capture_script` and the four tests of `TestThemeRecord` that use it,
`test_the_record_matches_the_default_theme`, `test_an_extra_records_the_keys_it_is_read_from`,
`test_an_extra_is_skipped_once_a_key_it_was_read_from_is_gone` and `test_a_renamed_key_continues_its_recorded_entry`.
The record test that reads `RENAMED` through the fixture was rewritten in Step 2, where it dropped the comparison with
today's tables, and no longer needs it. In
`test_entries_are_well_formed`, keep allowing the `reads` field on `extra:` entries and delete only what needs the
script.

Run: `grep -nE 'capture_script|capture_theme_record|candidate_keys|reads_of|live_entries|RENAMED|_is_scoped|_SCOPED' test/test_theme.py`
Expected: nothing. `test/theme_record.json` stays as the baseline, with the `reads` lists the follow-ups gave its extras.

- [ ] **Step 5: Delete the leftovers from the themes**

Delete `DefaultTheme.msg_decorations_ascii` and `msg_decorations_unicode`, both empty, and any key Step 1 printed. In
`TestTheme` delete both decoration tables; its `rules` keep `_merge_rules(_slot_rules(DefaultTheme.rules), {...})`.

- [ ] **Step 6: Delete the path lookup and the bridge from `yuio/theme.py`**

| Today | After |
| --- | --- |
| `_parse_color_text(text, /, *, bridge=False)` :924 | `bridge` goes; a word that is neither a name nor a code raises |
| `_parse_color_entry` :1658 | `_parse_color(name, value, /)`: raises for a name that is not a `name`, a value that is neither `str` nor `Color`, malformed text |
| `_color_names` :1670, `_is_color_name` :1680 | deleted |
| `_Compiled.__init__(blocks, keys, lookup, warn)` :1694 | `_Compiled(blocks, warn, /)`; `colors` holds every name the blocks set |
| `_Compiled.names_scopes` :1731, `_names_scopes`, `_keys`, `_lookup` | deleted |
| `_Compiled._overlay` :1741 | loses the branch that sends a word to `lookup` |
| `_ImmutableDict` :2153 | `_ImmutableDict(data, attr)`, a read-only view; `__sources`, `copy`, `_set`, `_set_if_not_overridden` deleted |
| `_ReadOnlyDescriptor` :2214 | reads the owner class's table; `shared` and the per-object copy go |
| `_ThemeMeta` :2242 | `_managed_attrs`, `_collect_data` and the per-object copy go; `__new__` parses `colors` as it parses `rules`, into `_Theme__block`, and stores the table as written in `_Theme__colors`; the descriptor comment shrinks to what remains; the `__init__` and `for_term` wrappers stay |
| `_PathCache` :2396 | deleted |
| `Theme.msg_decorations_unicode`, `msg_decorations_ascii` | deleted |
| `Theme.__init__` :2531 | deleted |
| `Theme.__copy__` :2534 | copies the additions only |
| `Theme.__getstate__` :2562 | stops popping `_Theme__color_tree` |
| the four decoration setters :2608-2688, `get_msg_decoration` :2690, `_set_color_if_not_overridden` :2701 | deleted |
| `Theme.set_color(path, color)` :2728 | `set_color(name, color, /)`: `_parse_color`, then the running class's block or the outside block, then drop the compiled state |
| `Theme.resolve_color` :2776 | parses without the bridge |
| `Theme.__own_block` :2820 | deleted; `_blocks()` reads each class's `_Theme__block` |
| `Theme._compiled` :2831 | `_Compiled(self._blocks(), self.__warn_loop)` |
| `__ColorTree`, `__color_tree`, `__parse_path`, `get_color`, `__get_color_unshared`, `__get_color`, `__get_color_in_loc`, `__get_color_in_ctx`, `__get_color_in_node`, `to_color` :2864-3049 | deleted |
| `Theme.check` :3051 | builds its own `_Compiled(self._blocks(), raise_loop)`, where `raise_loop` raises `ThemeError` with the names joined by ` -> `, and resolves each of its colours; the theme's cache and loop latch are untouched |
| `DefaultTheme.for_term` :3603 | calls `theme.set_color` for the 18 `term_{name}` colours of `_COLOR_NAMES` and the two low-priority colours |
| `load` :3657 | the `msg_decorations_*` fields of `ThemeData` and the loops that call the deleted setters go; Task 11.4 finishes the loader |

Unchanged: `_Rule`, `_Block`, `_parse_rule`, `_Node`, `_StyleContext`, the scope guards, `__additions`,
`__current_block`, `_blocks`, `add_rule`, `__warn_loop`, `_bare` (its comment loses "path lookups"), `Theme.for_term`.
`DefaultTheme.for_term` runs inside the wrapper `_ThemeMeta` puts round it, so `set_color` appends to `DefaultTheme`'s
additions block: after its table, before any derived class's table and before the outside block. Today
`_set_color_if_not_overridden` already writes into that block, so the engine reads the same blocks before and after.

Update the docstrings this changes: `Theme.colors` (a mapping of colour names to colour text or a `Color`; every colour
name is a scope name; read on a class it is that class's table; immutable, use `set_color`; the example uses names
only), `set_color`, `resolve_color` (`:raises ThemeError:`), `check`, `__copy__`, and the `for_term` example
(`theme.set_color("accent_color", ...)`). In the module docstring's `Theme` listing, delete the entries of removed
members and list `rules`, `add_rule` and `resolve_color` beside `set_color`.

- [ ] **Step 7: Run the new tests to see them pass**

Run: `uv run pytest test/test_theme.py -q -k "TestColorsTable or TestCheck or TestDefaultLook or TestThemeRecord or adapting or outside_addition"`
Expected: PASS, including the block-order tests `test_an_addition_made_while_adapting_loses_to_a_derived_table`,
`test_an_outside_addition_stays_last_in_an_adapted_copy` and
`test_a_rule_added_while_adapting_loses_a_tie_to_a_derived_table`, which show a derived table still beats what
`for_term` adds.

- [ ] **Step 8: Delete and rewrite the tests of the removed surface**

In `test/test_theme.py` (44 tests touch it today; earlier units may have rewritten some):

- Delete: `TestColors.test_to_color`, `test_color_paths`, `test_color_redirect`, `test_color_ctx`,
  `test_set_color_if_not_overridden_error_outside_of_init`; all of `TestDecorations`; `TestBrokenTheme` (its loop and
  empty-value cases live in `TestCheck`, its empty key in `TestColorsTable`); `TestGrammar.test_allow_paths_keeps_a_color_path_as_a_word`;
  `TestRulesTable.test_colors_the_engine_cannot_read_raise_nothing`, `test_which_keys_are_color_names`;
  `TestClassBlocks.test_importing_the_module_builds_no_block` (unit 5's form of the import test) and
  `test_threads_that_build_a_block_at_once_build_equal_ones` (blocks are now built when the class is created); `TestResolveColor.test_a_word_that_is_an_old_path_*`,
  `test_a_name_with_paths_under_it_*`, `test_a_path_added_by_a_derived_class_*`,
  `test_first_reads_of_a_name_holding_a_path_from_many_threads_agree`;
  `TestCopyAndForTerm.test_a_copy_shares_its_sources_cache_until_a_mutation`,
  `test_set_color_after_for_term_records_the_instances_class`.
- Rewrite with `resolve_color`, names and the chain the record gives: `TestColors.test_get_color` (names and codes),
  `test_simple_inheritance` (`C.colors` is C's table; reads follow the ancestry), `test_color_overrides` (becomes
  `test_a_color_set_in_init_loses_to_a_derived_table`: `B().resolve_color("t_b_2") == Color.FORE_CYAN`), `test_set_color`;
  `TestDefaultTheme` (`low_priority_color_*` through `resolve_color`, `term_red` for `term/red`, gradient ends through
  `ctx.get(GRADIENT)` under `task bar done`, if unit 9 left them); `TestCopyAndForTerm.assert_duplicate` (compiled colours only),
  `test_a_used_theme_can_be_duplicated` (`msg[tag=info]` through `ctx.scope`), the two mutation tests merged into
  `test_a_mutation_on_either_side_of_a_copy_is_invisible_on_the_other` on a compiled `DefaultTheme`, and the two
  `for_term` tests with `set_color`; `TestClassBlocks.test_a_class_block_holds_its_named_colors_and_its_rules` without
  `"a/b"`; `TestResolveColor.test_the_compiled_table_holds_the_keys_that_are_color_names` becomes
  `test_the_compiled_table_holds_every_color_name` (`set(DefaultTheme()._compiled().colors)` equals the union of
  `cls.colors` over the theme classes of `DefaultTheme.__mro__`); `TestChains.test_a_scope_named_like_a_color_takes_it`
  without `task` and `task/log`; `TestLoad.test_ok` and `test_include` with `resolve_color` and without the decoration
  assertion (Task 11.4 finishes `TestLoad`).

Then run `grep -rnE 'set_color\("[^"]*[/:]|_if_not_overridden|msg_decorations|get_msg_decoration' test`
Expected: nothing.

- [ ] **Step 9: Run the gates**

Run: `poe lint`, `poe type`, `poe test`
Expected: green; `git status --short test/regression_data` prints nothing.

- [ ] **Step 10: Commit**

```bash
git add yuio/theme.py test/conftest.py test/test_theme.py
git commit -m "Remove color paths, decoration tables and the bridge from themes"
```

### Task 11.4: The theme-file loader sets colours only, and every edge case has a test

**Files:**
- Modify: `yuio/theme.py` (`load` :3657 and its `ThemeData` :3669-3685)
- Test: `test/test_theme.py` (`TestLoad` :932, `TestChains`, `TestSlotsOnChains`)

**Interfaces:**
- Consumes: `Theme.set_color` raising `ThemeError`, and the loader without its decoration fields (Task 11.3).
- Produces: `load() -> Theme` reads `include`, `progress_bar_width`, `spinner_update_rate_ms` and `colors`. Each colour
  entry goes through `set_color` from outside any class, so it lands after every class's block and after what
  `for_term` sets. An entry that raises `ThemeError`, a value that is not text included, is skipped with
  `ThemeWarning("theme file entry colors[<key>]: …")`, and the other entries still apply. A `msg_decorations_*` key is
  ignored like any unknown key.

- [ ] **Step 1: Write the failing tests**

```python
# TestLoad; also fix test_broken, which loads self.invalid instead of self.broken.
    def test_a_bad_color_entry_is_skipped_with_a_warning(self, monkeypatch, tmp_path):
        path = tmp_path / "bad.json"
        path.write_text(json.dumps({"colors": {
            "red": "#ff0000", "msg/text:info": "red", "broken": "bold;red", "Odd": "bold",
            "five": 5, "many": ["bold"], "fine": "bold red",
        }}))
        monkeypatch.setenv("YUIO_THEME_PATH", str(path))
        with pytest.warns(yuio.theme.ThemeWarning) as caught:
            theme = yuio.theme.load()
        messages = [str(w.message) for w in caught]
        assert len(messages) == 5
        for key in ("msg/text:info", "broken", "Odd", "five", "many"):
            assert any(f"colors[{key!r}]" in m for m in messages), key
        assert theme.resolve_color("fine") == Color.fore_from_hex("#ff0000", bold=True)
        assert theme.resolve_color("broken") == Color.NONE

    def test_decoration_keys_are_ignored_without_complaint(self, monkeypatch):
        monkeypatch.setenv("YUIO_THEME_PATH", str(self.ok))
        with warnings.catch_warnings():
            warnings.simplefilter("error")
            theme = yuio.theme.load()
        assert not hasattr(theme, "msg_decorations_unicode")

    def test_a_file_color_beats_what_for_term_sets(self, monkeypatch, tmp_path):
        path = tmp_path / "term.json"
        path.write_text('{"colors": {"term_red": "#123456", "low_priority_color_a": "#654321"}}')
        monkeypatch.setenv("YUIO_THEME_PATH", str(path))
        support, palette = terminal_kinds()["true-dark"]
        ctx = yuio.string.ReprContext.make_dummy(theme=yuio.theme.load(), color_support=support, palette=palette)
        assert ctx.theme.resolve_color("term_red") == Color.fore_from_hex("#123456")
        assert ctx.theme.resolve_color("low_priority_color_a") == Color.fore_from_hex("#654321")


# TestChains
    def test_one_rule_sets_a_color_and_a_slot_and_each_is_ranked_on_its_own(self):
        theme = themed({"a": [M("> "), "red"], "a[x=1]": "green"})()
        node = chain(theme, ("a", {"x": "1"}))
        assert (node.color, node.slot(M, True)) == (GREEN, "> ")

    def test_a_lone_wildcard_stops_inheritance_of_what_it_sets(self):
        theme = themed({"*": "red", "a": "green bold"})()
        assert chain(theme, "a", "b").color == RED | BOLD

    def test_an_empty_list_takes_no_part(self):
        theme = themed({"a": [M("> "), "red"], "a[x=1]": []})()
        node = chain(theme, ("a", {"x": "1"}))
        assert (node.color, node.slot(M, True)) == (RED, "> ")

    def test_a_color_added_later_colors_the_scope_of_its_name(self):
        theme = themed({})()
        theme.set_color("panel", BLUE)
        assert chain(theme, "panel").color == BLUE


# TestSlotsOnChains
    def test_with_no_gradient_a_bar_part_takes_its_own_color(self):
        node = chain(themed({"done": "red"})(), "bar", "done")
        start, end = node.slot(yuio.theme.GRADIENT, True)
        assert (node.color | start, node.color | end) == (RED, RED)
```

`M` (`MARKER`) and `themed` are defined further down the file than `TestChains`; move `M` above `TestChains`.

- [ ] **Step 2: Run them to see them fail**

Run: `uv run pytest test/test_theme.py -q -k "TestLoad or TestChains or TestSlotsOnChains"`
Expected: FAIL only in `test_a_bad_color_entry_is_skipped_with_a_warning`: the file's parse rejects `five` and
`many`, so the whole file is skipped and `fine` is not set. The other tests pass; they pin rows of the
specification, and the file behaviour Task 11.3 left, that no test named before.

- [ ] **Step 3: The loader skips a bad colour entry**

Type `ThemeData.colors` as `dict[str, yuio.parse.JsonValue]`, so a value that is not text reaches `set_color` instead of
failing the whole file's parse (a probe loaded `{"five": 5, "lst": ["a"]}` through that field). Wrap each
`theme.set_color(k, v)` in `try`/`except ThemeError` and warn `ThemeWarning` with the entry and the error; `set_color`
raises `ThemeError` for a value that is neither colour text nor a `Color`. A file that is not JSON, or whose other fields
are malformed, still fails whole with a warning, as today. The `load` docstring says that a file sets colours by name,
that an included file's entries come first, and that a bad entry is skipped with a `ThemeWarning` while the rest
apply.

- [ ] **Step 4: Check that every row of the specification's tables has a test**

Each row of the specification's "Edge Cases and Failure Modes" and the test that pins it:

| Row | Test |
| --- | --- |
| selector cannot be read | `TestRulesTable.test_a_malformed_selector_fails_where_the_class_is_written`, `TestGrammar.test_malformed_selectors_are_rejected` |
| colour text holds a non-word, non-code | `TestColorsTable.test_a_mistake_fails_where_the_class_is_written`, `TestGrammar.test_malformed_color_text_is_rejected` |
| colour name not a plain word | `TestColorsTable.test_a_mistake_fails_where_the_class_is_written`, `test_set_color_checks_what_it_is_given` |
| rule value not a colour, slot value or list | `TestRulesTable.test_a_malformed_value_fails_where_the_class_is_written` |
| slot value does not fit its kind; ASCII alternative not plain or not taken | `TestSlots.test_a_value_that_does_not_fit_fails_at_the_call`, `TestSlotTyping.test_three_mistakes_are_rejected_before_anything_runs` |
| scope name not a plain word | `TestScopes.test_a_scope_name_must_be_a_name`, `test_a_path_or_a_color_code_is_not_a_name` (both contexts) |
| colours in a loop | `TestResolveColor.test_a_loop_*`, `TestCheck.*` |
| theme file holds a bad colour or name | `TestLoad.test_a_bad_color_entry_is_skipped_with_a_warning` |
| tie goes to the later rule; base's rule with more conditions wins | `TestChains.test_more_conditions_win_and_ties_go_to_the_later_rule` |
| derived theme repeats a selector | `TestChains.test_rules_stack`, `test_more_conditions_win_and_ties_go_to_the_later_rule` |
| one rule sets a colour and a decoration | `TestChains.test_one_rule_sets_a_color_and_a_slot_and_each_is_ranked_on_its_own` |
| same name twice in a chain | `TestChains.test_a_repeated_name_matches_at_every_level` |
| a rule sets some colour attributes; a rule turns one off | `TestChains.test_color_inherits_one_attribute_at_a_time`, `test_a_derived_rule_stacks_with_base_rules_by_rank` |
| lone wildcard with no context | `TestChains.test_a_lone_wildcard_applies_with_no_scope_open`, `test_a_lone_wildcard_stops_inheritance_of_what_it_sets` |
| rule names a scope nothing opens | `TestChains.test_a_name_matches_a_scope` |
| empty list | `TestChains.test_an_empty_list_takes_no_part` |
| empty colour text | `TestChains.test_empty_color_text_sets_nothing`, `TestCheck.test_a_sound_theme_returns_nothing_and_warns_nothing` |
| word no colour defines | `TestResolveColor.test_a_color_is_read_by_name` |
| scope named like a colour; a colour added later | `TestChains.test_a_scope_named_like_a_color_takes_it`, `test_a_color_added_later_colors_the_scope_of_its_name` |
| empty decoration; nothing sets a slot | `TestSlotsOnChains.test_an_empty_value_means_no_decoration_here`, `test_a_slot_is_not_inherited`, `TestSlots.test_unset_values` |
| no gradient; one end empty | `TestSlotsOnChains.test_with_no_gradient_a_bar_part_takes_its_own_color`, `test_a_gradient_looks_its_words_up_when_read` |
| decoration not inherited | `TestSlotsOnChains.test_a_slot_is_not_inherited` |
| one rule's list sets a slot twice | `TestSlotsOnChains.test_one_rule_setting_a_slot_twice_keeps_the_last` |
| no scope open | `TestSlotsOnChains.test_a_lone_wildcard_sets_a_slot_everywhere` |
| structured value partly ASCII; no ASCII form | `TestSlotsOnChains.test_frames_and_ruler_parts`, `test_a_value_with_no_ascii_form_is_passed_over` |
| derived colour against `for_term` | `TestColorsTable.test_a_derived_table_beats_what_for_term_sets`, `TestResolveColor.test_an_addition_made_while_adapting_loses_to_a_derived_table` |
| two theme bases | `TestResolveColor.test_two_bases_follow_the_linearized_ancestry` |
| selector twice in one table | no test: Python keeps the last key before the theme sees the table |
| generic widget given no scope | `TestLine.test_simple`, `TestText.test_simple` (as unit 9 leaves them) |
| attribute value not a plain word | `TestChains.test_a_value_outside_the_grammar_still_opens_a_scope`, `TestScopes.test_an_odd_attribute_value_opens_a_scope_no_test_matches` |
| tag body not a list of names | `TestScopes.test_a_tag_that_is_not_a_list_of_names_prints_as_written` |

Run `uv run pytest test/test_theme.py test/test_string.py test/test_widget.py --collect-only -q` and confirm each test
named above is collected.

- [ ] **Step 5: Run the gates**

Run: `poe lint`, `poe type`, `poe test`
Expected: green; `git status --short test/regression_data` prints nothing.

- [ ] **Step 6: Commit**

```bash
git add yuio/theme.py test/test_theme.py
git commit -m "Load theme files as colors only and skip a bad entry with a warning"
```

### Task 11.5: The reference of scopes and slots, and the theme's own documentation

**Files:**
- Modify: `yuio/theme.py` (module docstring: the sentence "Color paths still work" :75-76, the "Color paths" section
  :247-511 and the "Decorations" section :513-736 replaced; `Theme` class docstring :2400-2407; `ThemeWarning` :790,
  `RecursiveThemeWarning` :794; `InheritingSlot` :1069; `DefaultTheme` docstring :3159-3166 and the unfinished string
  after its `colors`)
- Modify: `docs/source/_extensions/yuio_objects.py` (`PathRole` and both object types replaced), `docs/source/_static/extra.css`
  (`.color-path-hl` :69-75), `docs/source/by_example/themes.rst` (`all-color-paths` :98, `all-decorations` :168),
  `yuio/hl.py` (`:color-path:` :660, if unit 5 left it)
- Test: `test/test_theme.py` (new `TestReference`; `TestSlotsOnChains`)

**Interfaces:**
- Consumes: the record; `DefaultTheme.rules`; the scopes components open (units 5 to 10).
- Produces: labels `builtin-slots`, `builtin-scopes`, `color-names`, `common-tags`, `main-colors`, `term-colors` in
  `yuio.theme`; `all-color-paths` and `all-decorations` are gone.

- [ ] **Step 1: Write the failing tests**

```python
_PART = re.compile(r"([a-z][a-z0-9_-]*|\*)((?:\[[^\]]*\])*)")
_ATTR = re.compile(r"\[([a-z][a-z0-9_]*)")
# Names a component opens from data, which the source scan cannot see.
_OPENED_FROM_DATA: set[str] = set()


def _between(start, end):
    doc = yuio.theme.__doc__
    return doc[doc.index(f".. _{start}:") : doc.index(f".. _{end}:")]


def _parts(text):
    return [(m[1], set(_ATTR.findall(m[2]))) for m in _PART.finditer(text)]


def _tree_blocks():
    return re.findall(
        r"\.\. code-block:: text\n\n((?:(?:    .*)?\n)+)",
        _between("builtin-scopes", "color-names"),
    )


def _tree_parts():
    return [part for block in _tree_blocks() for part in _parts(block) if part[0] != "*"]


def _tree_edges():
    # Parent name to child names, from the trees' indentation, and each name to the
    # attributes its parts list. A child `*` holds rendered content of any kind.
    edges, attrs = collections.defaultdict(set), collections.defaultdict(set)
    for block in _tree_blocks():
        stack = []
        for line in filter(str.strip, block.splitlines()):
            indent = len(line) - len(line.lstrip())
            while stack and stack[-1][0] >= indent:
                stack.pop()
            parts = _parts(line)
            for name, part_attrs in parts:
                edges[stack[-1][1] if stack else None].add(name)
                attrs[name] |= part_attrs
            if len(parts) == 1:
                stack.append((indent, parts[0][0]))
    return edges, attrs


def _inside(edges, outer):
    seen, todo = set(), [outer]
    while todo:
        for child in edges[todo.pop()] - seen:
            seen.add(child)
            todo.append(child)
    return seen


def _slot_rows():
    rows = re.split(r"\n    \*   - ", _between("builtin-slots", "builtin-scopes"))[2:]
    cells = [re.split(r"\n        - ", row) for row in rows]
    return {re.search(r":data:`yuio\.theme\.(\w+)`", c[0])[1]: c for c in cells}


def _literal(node):
    return node.value if isinstance(node, ast.Constant) and isinstance(node.value, str) else None


def _opened_in_source():
    # Literal scope and attribute names in yuio/. Token names in highlighter
    # rules are written with `/` between steps.
    names, attrs = set(), set()
    for path in pathlib.Path(yuio.__file__).parent.rglob("*.py"):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if not isinstance(node, ast.Call):
                continue
            func = node.func.attr if isinstance(node.func, ast.Attribute) else getattr(node.func, "id", "")
            args = [_literal(arg) for arg in node.args]
            if func == "scope" and args:
                names.add(args[0])
                attrs.update(k.arg for k in node.keywords)
            elif func in ("_InScope", "_ScopedWidget") and len(args) > 1:
                names.add(args[1])
                attrs.update(k.arg for k in node.keywords)
            elif func == "_raw_in_scope" and len(node.args) > 1 and isinstance(node.args[1], ast.Tuple):
                name, *tables = node.args[1].elts
                names.add(_literal(name))
                for table in tables:
                    if isinstance(table, ast.Dict):
                        attrs.update(_literal(key) for key in table.keys)
            elif func in ("scopes", "get_color", "path") and args and args[0]:
                names.update(args[0].split())
            for k in node.keywords:
                if k.arg in ("color", "base_color", "default_color", "scope") and _literal(k.value):
                    names.update(_literal(k.value).replace("/", " ").split())
    return names - {None}, attrs - {None}


class TestReference:
    def test_every_slot_is_listed_with_its_kind(self, record):
        rows = _slot_rows()
        assert set(rows) == {*record["slots"], "COLOR"}
        for name, cells in rows.items():
            assert f":class:`{type(getattr(yuio.theme, name)).__name__}`" in cells[1], name

    def test_each_slot_is_listed_where_it_is_read(self, record):
        rows = _slot_rows()
        for entry in record["entries"]:
            read = entry.get("read")
            if not isinstance(read, dict):
                continue
            cells = rows[read["slot"].removeprefix("yuio.theme.")]
            innermost = entry["chain"][-1][0] if entry["chain"] else "*"
            assert innermost in {name for name, _ in _parts(cells[2])}, entry["id"]
            assert read.get("leaf", "the scope itself") in cells[3], entry["id"]

    def test_every_recorded_chain_nests_as_the_reference_shows(self, record):
        # A chain may leave out scopes between two of its parts, and its first part
        # may be any scope of the reference or a color name.
        edges, attrs = _tree_edges()
        known = set(attrs) | set(yuio.theme.DefaultTheme()._compiled().colors)
        wrong = []
        for entry in record["entries"]:
            chain = entry.get("chain", [])
            for i, (name, chain_attrs) in enumerate(chain):
                outer = chain[i - 1][0] if i else None
                if outer is None:
                    fits = name in known
                else:
                    fits = name in _inside(edges, outer) or "*" in edges[outer]
                if not fits or not set(chain_attrs) <= attrs[name]:
                    wrong.append(f"{entry['id']}: {name}{sorted(chain_attrs)} inside {outer}")
        assert wrong == []

    def test_every_scope_yuio_opens_is_in_the_reference(self, record):
        tree = _tree_parts()
        names, attrs = _opened_in_source()
        for entry in record["entries"]:
            for name, chain_attrs in entry.get("chain", []):
                names.add(name)
                attrs.update(chain_attrs)
        colors = set(yuio.theme.DefaultTheme()._compiled().colors)
        assert names - {n for n, _ in tree} - colors == set()
        assert attrs - {a for _, a_set in tree for a in a_set} == set()

    def test_the_reference_names_only_scopes_yuio_opens(self, record):
        names, _ = _opened_in_source()
        names |= {n for entry in record["entries"] for n, _ in entry.get("chain", [])}
        assert {n for n, _ in _tree_parts()} - names - _OPENED_FROM_DATA == set()


# TestSlotsOnChains
    def test_a_lone_wildcard_applies_at_every_level_of_an_inheriting_slot(self):
        theme = themed({"*": DEPTH(1)})()
        assert [chain(theme, *s).slot(DEPTH, True) for s in [(), ("a",), ("a", "b")]] == [1, 11, 111]
```

`test/test_theme.py` gains `import ast` and `import collections` for these helpers.

- [ ] **Step 2: Run them to see them fail**

Run: `uv run pytest test/test_theme.py -x -q -k "TestReference or lone_wildcard_applies_at_every_level"`
Expected: every `TestReference` test fails with `ValueError: substring not found` (no labels yet); the wildcard test
passes, since it pins what the new `InheritingSlot` note states.

- [ ] **Step 3: Write the reference**

Collect what components open from `_opened_in_source()`, the record's chains and `DefaultTheme.rules`, and take each
unit's chains, slots and leaves from its part's notes; where they differ from the scope model, the units win. Then
replace the two path sections of the module docstring with these sections, in this order:

- **Built-in slots** (label `builtin-slots`, before the heading; the 15 `autodata` entries stay): a `list-table` with
  header row Slot, Kind, Read in, Coloured with. Slot is `` :data:`yuio.theme.MARKER` ``, which names where it is imported
  from; Kind is `` :class:`TextSlot` ``; Read in lists the scopes in double backquotes, `` ``*`` `` for `OVERFLOW`;
  Coloured with lists the leaf in double backquotes, or the words "the scope itself". `COLOR` has a row too.
- **Built-in scopes** (label `builtin-scopes`): one paragraph saying that content a component renders inside itself sits
  under that component's chain, with two examples: an argument of a log message is under `log[level=…]
  field[name=colMessage] hl[syntax=repr]`, while other fields are coloured by their field but not rendered inside it;
  a message in a task's pane is under `task pane msg[tag=…]`. Then one subsection per component, in the scope model's
  order (messages, headings, questions, rulers, tasks, logging, tracebacks, highlighted code, documents, widgets,
  command-line help, command-line errors, spans): which API draws it, a `.. code-block:: text` tree, and a table of the
  attributes it sets with their values. A tree line holds one scope part, or several sibling leaves separated by two
  spaces; two spaces of indentation show nesting; a part is `name` or `name[attr]`, or `name[attr=value]` for a fixed
  value; a child line `*` marks a part that holds rendered content of any kind (a message's text, a document block, a
  hint, a pane); no `>` and no prose inside a tree. Write each attribute on the part that carries it, since the nesting
  test checks a chain's attributes against its own part. The trees, as the units leave them (a part that holds rendered
  content is marked "holds content"):
  - messages (`yuio.io.info` and the other message functions, `raw(tag=)`; `MessageChannelBase._get_indent(ctx)` returns
    only the channel's prefix): `msg[tag]`, holds content, > `marker`;
  - headings (`yuio.io.heading`): `heading[level]`, holds content, > `marker` (unit 7's rule is `heading > marker`);
  - questions (`yuio.io.ask`, `wait_for_user`): `question`, holds content, > `marker`, `details`, `hint`, `default`,
    `answer`; the widget form `widget question` > `marker`, `msg[tag=error]` > `marker`;
  - rulers (`yuio.io.hr`, `yuio.string.Hr`): `hr[weight]`;
  - tasks: `task[status]`, holds content, > `marker`, `sep`, `progress`, `aside`, `more` (the hidden-tasks row), `bar` >
    `done`, `pending`; `pane`, holds content, > `marker`, where a `LogTask`'s messages render;
  - logging (`yuio.io.Formatter`): `log[level]` > `field[name]`, each field under its own name; `field` holds content,
    since `colMessage`'s arguments render inside it;
  - tracebacks: `hl[syntax=tb]` > `traceback` > `heading`, `message`, `frame[origin]` > `path`, `lineno`, `func`,
    `error`, `hl[syntax=py]`;
  - highlighted code (`SyntaxHighlighter.highlight`, which calls `_highlight_code`): `hl[syntax]` > the token names,
    each `/` step of a token nested; reprs `hl[syntax=repr]` > `type`, `punct`, `param`, `more`, `space`; usage
    `hl[syntax=sh-usage]` > `prog`, `flag`, `metavar`, `value`, `punct`, `str`;
  - documents (`yuio.doc.Formatter`; `HighlightedRegion(*args, color, role=None)`, `DecorationRegion(slot)`): `doc` >
    `heading[level]` > `marker`; `paragraph`; `list` > `item` > `marker`; `quote` > `marker`; `admonition[kind]` >
    `title` > `marker`, and `body` > `marker`; `codeblock` > `marker`, `hl[syntax]`; `break`; `footnote` > `marker`;
    `link`; `role[name]` > `accelerator`, `variable`, `sep`, and `code` for a role no handler knows. Every block but
    `break` and `codeblock` holds content, as do `title` and `role`. There is no general `role` rule, and a theme
    restyles unknown roles with `role code`; unit 7's kind rules are `admonition[kind=K] > title` and `> body`;
  - widgets (`Widget.run` opens `widget` once; `Line` and `Text(scope=)`, where `None` draws no marker and `""` reads
    the marker of the chain already open; `Grid(checkable=)`): `widget` > `marker`, `input` > `marker`, `placeholder`,
    `esc`, `error`; `grid` > `marker`, `option[active][selected][kind]` > `marker`, `prefix`, `suffix`, `aside` >
    `punct`; `status` > `number`; `search` > `input`; `help-bar` > `action`, holds content, > `kbd[key]`, `sep`;
    `hint`, holds content; `sep`; `help-menu` > `marker`, `heading`, `search`, `action` > `kbd[key]`, `sep`;
    `question`, holds content;
  - command-line help: `cli-help` > `doc` > `usage` > `heading`, `hl[syntax=sh-usage]`; `heading`, with no `level`;
    `row`, holds content, > `hl[syntax=sh-usage]`, `tail` > `hl[syntax=sh-usage]`, `code`;
  - command-line errors: `cli-error` > `echo` > `marker`, `hl[syntax=sh-usage]`, `error`; `msg[tag=failure]` >
    `msg[tag=error]`; `msg[tag=error]`; `help`, holds content, > `heading`, `hl[syntax=sh-usage]`, `doc`, `tail`. A
    parsing error opens `echo` > `marker`, `hl[syntax=text]` > `error`, and the leaf `error`;
  - spans and leaves read anywhere: `code`, `flag`, `path`, `kbd`, `note`, `em`, `strong`, `gui`, `error`, and
    `marker`, whose rule colours every marker.

  Take each unit's final rule table from its part (unit 7's are in part-7's Task 7.2 Step 6 and its notes) and check
  the trees against the selectors: a rule written with `>` names a direct child, and the tree must show it there.
- **Colour names** (label `color-names`): the common tags (label `common-tags`, adding `strong`, `em`, `kbd`, `gui`,
  `regular`, `black` and `white`, and dropping the note that says `black` and `white` are not defined), the main colours
  (label `main-colors`), and the terminal colours `term_{name}` (label `term-colors`, all 18, set by
  `DefaultTheme.for_term` on a true-colour terminal that reported a palette).

Delete "Color paths still work; …" from the introduction. Point `themes.rst` at `builtin-scopes` and `builtin-slots`, and
replace any `:color-path:` or `:decoration-path:` role left in `yuio/` with a reference to them.

- [ ] **Step 4: Run the reference tests and fill `_OPENED_FROM_DATA`**

Run: `uv run pytest test/test_theme.py -q -k TestReference`
Expected: PASS, or one of these failures, each with its fix:

- `test_every_recorded_chain_nests_as_the_reference_shows` lists a chain part that does not sit where the reference puts
  it, or an attribute missing from its own part. Fix the tree: add the missing child (such as `aside > punct` under a
  grid option), the `*` of a part that holds content, or the attribute.
- `test_every_scope_yuio_opens_is_in_the_reference` lists a scope or attribute a unit opens that the trees miss: add it
  to its component's tree.
- `test_the_reference_names_only_scopes_yuio_opens` lists names only data opens: token steps written as the first
  argument of a highlighter rule and absent from the record (such as `num`, `dec`, `prefix`, `builtin`), and names a
  parser puts in a region's `color` through a variable. For each, confirm with `grep -rn '<name>' yuio` that a rule
  table or a caller's data holds it, then add it to `_OPENED_FROM_DATA`. A name with no such source is a mistake in the
  reference: remove it.

The two name tests compare sets of names; the nesting test is what checks how scopes nest. The source scan reads literal
arguments of `scope`, `_InScope`, `_ScopedWidget`, `_raw_in_scope` tuples, `scopes`, `get_color` and `path`, and the
keywords `color=`, `base_color=`, `default_color=` and `scope=`.

- [ ] **Step 5: Document the theme itself**

- `Theme`: replace the warning with the thread contract, verbatim: "A theme can be read from any thread at any time,
  including the first lookup of a name, and reading never warns spuriously or returns a half-built value. A theme is not
  changed after it is handed to Yuio, and changing it is not thread-safe. A rendering context, and any context made from
  it, belongs to one thread at a time." Delete the same warning from the `colors` docstring.
- `InheritingSlot`: a lone `*` rule matches every scope, so its value combines once more at each level of the chain;
  that is harmless for `COLOR`, the only built-in inheriting slot, because a colour laid over itself is unchanged.
- `ThemeWarning` and `RecursiveThemeWarning` get one-line docstrings and `autoclass` entries beside `ThemeError`.
- `DefaultTheme`: say that its rules are written in terms of the main colours where they can be, so overriding a main
  colour restyles every scope that uses it; replace the unfinished string after its `colors`.

- [ ] **Step 6: Hide private parameters from rendered signatures**

In `docs/source/_extensions/yuio_objects.py`, delete `PathRole` and the `color-path` and `decoration-path` object types,
and connect `_hide_private_parameters(app, what, name, obj, options, signature, return_annotation)` to
`autodoc-process-signature`. It splits the parameter list at commas outside brackets, drops each parameter whose name,
without leading `*`, starts with `_`, drops a `/` with no parameter before it and a `*` with no parameter after it, and
returns `""` when nothing is left, which renders a class with no parentheses. Delete `.color-path-hl` from `extra.css`.

- [ ] **Step 7: Run the gates**

Run: `poe lint`, `poe type`, `poe test`, `poe doc`
Expected: green; `poe doc` reports no undefined label. `git status --short test/regression_data` prints nothing.
`grep -rhoE '<em class="sig-param"><span class="n"><span class="pre">_[a-z_]+' docs/build/html | sort | uniq -c` prints
nothing; before Step 6 it prints `_node`, `_slot`, `_value`, `_ascii` and any other private parameter, which the task
report lists.

- [ ] **Step 8: Commit**

```bash
git add yuio/theme.py yuio/hl.py docs/source/_extensions/yuio_objects.py docs/source/_static/extra.css docs/source/by_example/themes.rst test/test_theme.py
git commit -m "Document the scopes and slots Yuio uses in place of color paths"
```

### Task 11.6: Guides, AI guidance and release notes; the end gate

**Files:**
- Modify: `docs/source/by_example/themes.rst` (prose of "Configure colors" and "Configure decorations")
- Modify: `yuio/ext/ai/_data/guidance/references/theming.md` (the rest of it, after Task 11.2 and units 7, 9 and 10),
  and each hit of Step 1 in `io-output.md`, `io-tasks.md`, `widgets.md`, `strings.md`, `index.md` (row at :158)
- Modify: docstrings in `yuio/` that Step 1 finds (candidates today: `yuio/io.py` `raw(tag=)` :1486-1492, `LogTask`
  :4566, `Formatter` :5056; `yuio/widget.py` `Option.color_tag` :3524-3528; units 6 and 10 fixed `io.py:1407`,
  `string.py:4008` and the message docstrings)
- Modify: `CHANGELOG.md` (`## [Unreleased]`: the theme entries at today's :381-390 and :439-447, what is left of the
  paths named in unreleased entries at :314, :327-330, :346-361, and the "Migrating to 3.0" table)
- Modify: `docs/plans/theme-scopes-and-selectors/artifacts/benchmark-baseline.md` (new section)

**Interfaces:**
- Consumes: everything above.
- Produces: the finished unit.

- [ ] **Step 1: List what still names a path or a removed name**

Run the greps of Step 5 without their expected-output filter and keep the list in the task report. Each hit is rewritten
in Steps 2 to 4.

- [ ] **Step 2: Rewrite the guide and the guidance**

`themes.rst`: "Configure colors" keeps accent colours and tags, and gains "Restyle one place" (a `rules` example with a
selector and an attribute test, and how ranking and stacking decide; links to `builtin-scopes`) in place of "More color
changes". "Configure decorations" says decorations are slot values in `rules` and links to `builtin-slots`.
`theming.md`: rewrite the class hierarchy, colours (names only, colour text, `term_{name}`, no `BG#`), rules (selectors,
ranking, stacking, inheritance, the implicit rule for a scope named like a colour), slots and their ASCII forms,
messages and custom tags (`tag=` opens `msg[tag=…]`; a marker is a `MARKER` rule), tasks (`task[status=…]` and its
leaves), `for_term` with `set_color` and block order, `check()` raising `ThemeError`, theme files setting colours only,
and the gradient example through `ctx.get(yuio.theme.GRADIENT)`; keep the `Color` and `ColorValue` sections. In the other
guidance files, replace each path with its scope and each removed name with its replacement. Fix the `yuio/` docstrings
Step 1 found the same way, and test comments that name a path by the colour they check (today
`test/test_io.py:3097-3098` name `msg/text:warning` and `msg/text:info`): name the scope instead.

- [ ] **Step 3: Write the release notes**

Units 5 to 10 each added a changelog entry and "Migrating to 3.0" rows for what they changed. This step writes the
overall note and the rows for what this unit removes, and checks the table is complete.

Write one `💥` entry, first among the theme entries: rendering opens scopes, `rules` match them with selectors and set
colours and slots, `colors` holds names only and a mistake there raises `ThemeError` when the class is created,
decorations are slot values, inline tags and `default_color=`, `base_color=`, `color=` name scopes (a tag that spells a
path prints as written; a colour code there raises `ValueError`, pass a `Color`), `check()` raises `ThemeError`, theme
files set colours only, and `yuio.theme` lists every scope and slot. The units' entries stay beside it as the detail.
Drop "Color paths still work" from the `✨` entry and "Color paths … keep the old behavior" from the `🔧` entry, and
rewrite any unreleased entry that still names a path or a decoration key to name the scope or slot. Add these rows,
naming no path except in the `term_` row:

| Change | Was | Is |
| --- | --- | --- |
| removed | `Theme.get_color(...)`, `Theme.to_color(...)`, `ReprContext.to_color(...)` | `Theme.resolve_color(names)` for a named colour; `ctx.get_color(names)` or `ctx.get(yuio.theme.COLOR)` for the colour of a place |
| removed | `Theme.get_msg_decoration(...)`, `ReprContext.get_msg_decoration(...)` | `ctx.get(slot)` inside the scope, such as `ctx.get(yuio.theme.MARKER)` in `ctx.scope("heading", level=1)` |
| removed | `Theme.msg_decorations_unicode`, `msg_decorations_ascii` | slot values in `Theme.rules`, such as `"heading[level=1]": yuio.theme.MARKER("⣿ ", ascii="# ")` |
| removed | `Theme.set_msg_decoration_unicode(...)` and the other three decoration setters | `Theme.add_rule(selector, slot_value)` |
| removed | `Theme._set_color_if_not_overridden(...)` | `Theme.set_color(...)` in `__init__` or `for_term`; a derived class's `colors` entry still wins |
| changed | a `colors` key that is a colour path | colour names only; style a place with a rule in `Theme.rules` |
| changed | `Theme.colors` read on a class merging its bases' tables | the class's own table; read a colour with `resolve_color` |
| changed | `Theme.check()` raising `RecursiveThemeWarning` and warning about empty keys and values | it raises `ThemeError` naming a loop's colours, and warns about nothing |
| changed | a tag or a `default_color=`, `base_color=`, `color=` string that spells a colour path or a colour code | names of scopes; such a tag prints as written, and such a string raises `ValueError`; pass a `yuio.color.Color` for a colour |
| renamed | `term/bright_red` and the other 17 terminal colours (if unit 9 added no row for it) | `term_bright_red`, and so on |
| removed | the `msg_decorations_unicode` and `msg_decorations_ascii` theme-file keys | nothing; a theme file setting them is ignored without complaint |

Then check that the table has a row for each name the units changed, against their notes:
`SyntaxHighlighter.highlight(theme=, default_color=)` and the `_highlight_code` hook (unit 5); the `hr/…` and
`overflow` decorations (unit 6); `HighlightedRegion(color=)` with `role=`, `DecorationRegion(slot)`, the document
decorations and the `role/…` colours (unit 7); `RenderContext.set_color_path`, `set_color`, `reset_color`,
`get_msg_decoration`, `write(color=)`, `Line`/`Text(scope=)`, the `decoration_path=` of `Input`, `SecretInput` and
`InputWithCompletion`, and `Grid(checkable=)` in place of the decoration parameters of `Grid`, `Choice` and
`Multiselect` (unit 9); `MessageChannelBase._get_indent(ctx)` and a `LogTask`'s pane (unit 10). Add any that is missing,
naming what the signature takes now. Unit 8's list of paths and the scopes that replace them is not a row: the
specification wants no path-by-path table, and the reference lists those scopes. `poe lint` rewrites the entry
prefixes.

- [ ] **Step 4: Review comments**

List the comments this branch adds or changes in `yuio/theme.py`, `yuio/string.py`, `yuio/widget.py`, `yuio/hl.py`,
`yuio/doc.py`, `yuio/io.py` and `test/conftest.py` with `git diff main -- <file> | grep -E '^\+\s*#'` (the whole
branch, not only this unit), and trim each per the comment etiquette in `AGENTS.md`. The comment above `DefaultTheme`'s option rules says why their order matters, in present tense. Then run
`git diff main -- yuio test/conftest.py | grep -nE '^\+.*#.*\b(D-?[0-9]+|R[0-9]+|OI-[0-9]+|US-[0-9]+|BUG-[0-9]+|JD-[0-9]+|ARCH-[A-Z0-9]+|F[0-9]+|[Uu]nit [0-9]+|[Tt]ask [0-9]+)\b'`
Expected: nothing.

- [ ] **Step 5: Run the final greps**

Set `FAM`, `C`, `K`, `P`, `N` and `S` as Task 11.1 Step 1 gives them, in a bash shell from the repository root.

Run: `grep -rnE "$C|$K|$P|$N" "${S[@]}"`
Expected: in `yuio/`, `examples/`, `docs/` and `README.md`, nothing. In `test/`, only:

- inputs a test asserts are rejected or print as written: `TestGrammar`, `TestColorsTable`, `TestLoad`,
  `TestChains.test_a_string_of_names_is_one_lookup`, the `TestScopes`, `TestRenderContextScopes` and `TestInlineScopes`
  tests of Task 11.1;
- unit 6's `test_no_tag_in_the_package_names_a_color_path`, which holds the tag pattern;
- unit 9's `test_the_context_has_no_color_setters_or_decoration_lookup`, which names the `RenderContext` methods it checks are gone.

Any other hit is a leftover: fix it, and list it in the task report. Record ids such as `"colors:msg/text:info"` do not
match `P`, which needs the path right after a quote, a backtick or a tag's opening.

Run greps `P` and `K` on the release notes too:
`sed -n '/^## \[Unreleased\]/,/^## \[2\./p' CHANGELOG.md | grep -nE "$P|$K" | grep -v '^[0-9]*:|'`
Expected: nothing, because only "Migrating to 3.0" rows name a removed path or key.

- [ ] **Step 6: Run the end gate**

Run: `poe test-all` (lint, the three type checkers and the runtime type check, every Python including 3.10 and 3.15t,
combined coverage) and `poe doc`
Expected: green. `poe doc` needs `vhs`; without it the unit is not done, so say so in the report and run it where `vhs`
is installed. `git diff --stat <unit base> -- test/regression_data` prints nothing.

- [ ] **Step 7: Take the numbers at the end**

As `benchmark-baseline.md` says under "How these numbers were taken": with `NO_COLOR`, `FORCE_COLOR`, `FORCE_NO_COLOR`
and `YUIO_THEME_PATH` unset, no CPU-heavy job running (`ps -eo psr,pcpu,args --sort=-pcpu | head`), three runs per
interpreter, alternating, pinned:

```shell
taskset -c 4 uv run --no-sync python scripts/bench_theme --repeat 15
taskset -c 4 uv run --isolated --no-default-groups --python 3.10 python scripts/bench_theme --repeat 15
```

Add `## At the end of the work` to `benchmark-baseline.md` in the form of "After the engine": commit, CPU, how, and per
interpreter a table of the three runs, their median, the baseline band and a verdict. A workload is slower when the
median of its three runs is above the top of its band; then stop and report, as the feature plan hands that case to a
software architect. The two import lines are reported, not judged. The `highlight` line also judges Task 11.1's switch
of `_HighlightContext` back to `ctx.get_color`: if that workload alone is above its band, put the bound read back as
Task 11.1 says, run the three rounds again, and report both.

- [ ] **Step 8: Commit**

```bash
git add docs/source/by_example/themes.rst yuio CHANGELOG.md docs/plans/theme-scopes-and-selectors/artifacts/benchmark-baseline.md
git commit -m "Describe scopes, rules and slots in the guides and the release notes"
```
