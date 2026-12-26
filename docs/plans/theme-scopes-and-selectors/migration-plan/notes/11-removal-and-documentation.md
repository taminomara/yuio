# Planning Notes: Unit 11, Removing Paths and Updating the Documentation

These notes record what the tasks of [`../11-removal-and-documentation.md`](../11-removal-and-documentation.md) rest on: the interfaces between units, the record items, the entries deleted, the decisions made while planning and the probes that back them. They were written against the tree at commit `2461a1d` and against the other unit plans. A probe result is evidence for a choice, not a gate; each task's own steps are the gates.

**Interfaces produced:**

- `Theme.colors: Mapping[str, str | Color]`: the class's own table as written, read only, on the class and on objects,
  like `Theme.rules`. Keys are `name`s; values are colour text (names and `#rrggbb`, `bg#rrggbb`) or a `Color`. Parsed when
  the class is created; a mistake raises `ThemeError("<Qualname>.colors[<key>]: …")`, a non-mapping
  `ThemeError("<Qualname>.colors: …")`.
- `Theme.set_color(name: str, color: str | Color, /) -> None`, raising `ThemeError("set_color('<name>'): …")`.
- `Theme.resolve_color(color: str, /) -> Color`, raising `ThemeError` for a word that is neither a name nor a code.
- `Theme.check() -> None`, raising `ThemeError("color names refer to each other in a loop: a -> b -> c -> a")`.
- `yuio.theme.load() -> Theme`: `include`, `progress_bar_width`, `spinner_update_rate_ms`, `colors`; a bad colour entry
  warns `ThemeWarning` and is skipped.
- `ReprContext.get_color` and `RenderContext.get_color` are `_StyleContext.get_color` (names only, `ValueError`
  otherwise). The tag pattern accepts `<c names>` with spaces round the names. A string given as `default_color=`,
  `base_color=`, `color=` or a region's `color` goes to `ctx.scopes()`; `_color_scope` is gone. `_HighlightContext`
  reads leaves with `ctx.get_color`.
- Private: `_Compiled(blocks, warn, /)`, `_parse_color(name, value, /) -> _ColorText`, `_parse_color_text(text, /)`,
  `_ImmutableDict(data, attr)`, each class's `_Theme__block` built in `_ThemeMeta.__new__`.
- Documentation labels in `yuio.theme`: `builtin-slots`, `builtin-scopes`, `color-names`, `common-tags`, `main-colors`,
  `term-colors`.

**Interfaces consumed** (checked against the final notes of parts 4 to 10):

- the follow-ups: `_SCOPED`, `_is_scoped` and their test `test_an_item_ending_in_a_slash_covers_every_id_under_it`; `_drawn`,
  `_slot_rules`, `_merge_rules`; `scripts/capture_theme_record --check`, the keys it stores with each extra, its table
  of renamed keys, and the fixture `capture_script` with the four suite tests that use it
  (`test_the_record_matches_the_default_theme`, `test_an_extra_records_the_keys_it_is_read_from`,
  `test_an_extra_is_skipped_once_a_key_it_was_read_from_is_gone`, `test_a_renamed_key_continues_its_recorded_entry`); the look test parametrized by terminal kind and Unicode setting, asserting
  the moved count once; the `get_color` override of `RenderContext`; `ThemeError` naming the class for a `rules` table
  that is not a mapping, which Task 11.3 mirrors for `colors`; `scope` names checked when the block is entered.
- Unit 5: `highlight(code, ctx, /, *, syntax)` and `_highlight_code`; `_HighlightContext`'s bound read of
  `_StyleContext.get_color`, which Task 11.1 switches back; `_LAID_UNDER`, `_overlay_repr`, `_expected_drawn`, which
  stay; `TestClassBlocks.test_importing_the_module_builds_no_block`, which Task 11.3 deletes.
- Unit 6: `ReprContext._color_scope`, the one bridge method behind tag bodies, backtick spans, `default_color=`,
  `base_color=`, `color=` and `_unwrap_base_color` (which no longer calls `to_color`); unit 6 rewrites its own two
  tests that read `DefaultTheme` paths, so none reaches this unit; `test_no_tag_in_the_package_names_a_color_path`.
- Unit 7: the colour-path branch of `_format_inline_HighlightedRegion` and the path contract of `_with_indent`;
  `HighlightedRegion(*args, color, role=None)`, `DecorationRegion(slot)`; an unknown role opens `role[name=…] code`;
  the final rules `heading > marker` and `admonition[kind=K] > title` and `> body` (part-7 Task 7.2 Step 6).
- Unit 8: help headings with no `level`; `cli-error` with `echo`, `msg[tag=failure]`, `msg[tag=error]`, `help`; a
  parsing error's `echo` with `hl[syntax=text]`; `_InScope`.
- Unit 9: `task > bar`, `task > bar > done`, `task[status=running]` and the other `>` rules; `term_{name}` set by
  `for_term` through `_set_color_if_not_overridden`; `Line`/`Text(scope=)`, `Grid(checkable=)`, `_ScopedWidget`;
  `examples/cookbook/custom_task.py`, `examples/widgets/help.py` and the widget guidance moved.
- Unit 10: `msg[tag=…]`, `task > pane`, `task more`, `field[name]` per field, `MessageChannelBase._get_indent(ctx)`;
  `examples/io_colored_output.py` moved; no path key and no decoration key left in either theme; the list "For unit 11".
- Every unit added its changelog entry and migration rows; Task 11.6 Step 3 checks the table is complete.

**Record:**

- When the unit starts the record holds `285 + 77 + 41` entries: one marked removed
  (`colors:msg/text:thematic_break`) and `41` `extra:` ids. `_SCOPED` and `_is_scoped` are deleted; the
  look test checks every entry without `removed` and asserts `402` once per terminal kind and Unicode
  setting. The record test asserts `285 + 77 + 41` and the follow-ups' exact set of extra ids.
- No extras are added, and `test/theme_record.json` does not change.

**Path entries deleted:**

- None expected: unit 10 leaves no path key and no decoration key in either theme. Task 11.3 deletes the two empty
  decoration tables of `DefaultTheme` and of `TestTheme`, and any key its Step 1 still prints.

**Decisions made:**

- `Theme.colors` read on a class or an object is the class's own table, as `rules` is. The feature plan says each table
  is read "from its own namespace only"; today's merge across the bases goes with the per-key sources. Rejected: keeping
  a merged read-only view, which would ignore additions and block order and so disagree with `resolve_color`.
- Colours are parsed in `_ThemeMeta.__new__` and each class's block is built there, replacing the lazy block from the
  first plan's Task 10a. Import time is reported, not gated, and the specification needs the error at class creation.
- A tag body that is not names stops matching the tag pattern, so it prints as written and its `</c>` closes the
  enclosing tag, exactly as `<c Foo>` behaves today. `<c >` with no name is not a tag either, as the `names` grammar
  requires one. Rejected: matching it and pairing its `</c>`, which treats as a tag what the specification says is not.
- `check()` compiles a state of its own with a callback that raises, so it never warns and never touches the theme's
  cache or latch.
- A theme file's `msg_decorations_*` keys are ignored without complaint, like `separate_headings` and `fallback_width`
  before them. A colour entry whose value is not text is skipped with a warning like any other bad entry, as the
  specification says: `ThemeData.colors` holds JSON values and `set_color` rejects the bad ones.
- No guard against a subclass that still sets `msg_decorations_unicode`: it becomes an inert class attribute. Rejected:
  raising `ThemeError` in the metaclass for those names; D18 rules out compatibility handling and the changelog names
  the replacement. The maintainer may want the guard; it is one check.
- `BG#rrggbb` is no longer accepted; the grammar pins `bg#`. The guidance's "case-insensitive" goes.
- Private parameters are hidden by an `autodoc-process-signature` handler in the documentation's own extension, which
  drops any `_`-prefixed parameter and renders a class whose parameters are all private with no parentheses. Rejected:
  a signature in the first docstring line (repeats the signature and drifts) and an explicit signature in the directive
  (`SlotValue()` reads as a public constructor).
- The reference is kept honest by `TestReference`: the slot table against the record and `yuio.theme`; every recorded
  chain against the trees' parent-to-child edges, read from indentation, with each chain attribute on its own part; and
  the trees' names against a scan of the literal names `yuio/` passes to `scope`, `_InScope`, `_ScopedWidget`,
  `_raw_in_scope` tuples, `scopes`, `get_color`, `path` and the keywords `color=`, `base_color=`, `default_color=`, `scope=`,
  in both directions, with `_OPENED_FROM_DATA` for names only data opens. A recorded chain may skip scopes between two
  parts, so a part must be a descendant of the one before it, or the one before must hold content; a tree marks a part
  that holds rendered content with a child `*`. Content holes count only at the part directly before, so a gap such as
  `aside > punct` is still caught. Rejected: requiring direct edges, which the record's shortened chains (`cli-help
  tail`) would fail.
- The path greps are written once, in Task 11.1 Step 1 (`C`, `K`, `P`, `N`), and Task 11.6 Step 5 runs them again. `P`
  needs a path right after a quote, a backtick or a tag's opening, so prose such as "git status/log/refs" and record
  ids such as `"colors:msg/text:info"` do not match; `C` and `P` name the path families, so a highlighter's token name
  written `"str/esc"` does not match either.
- The `color-path` and `decoration-path` directives, their CSS and the labels `all-color-paths` and `all-decorations`
  are deleted; `common-tags`, `main-colors` and `term-colors` are kept because other pages link to them.
- Examples move to rules in Task 11.2, before the tables go, so every commit type-checks and the recordings stay right.
  Each example rule copies the selector of the `DefaultTheme` rule it beats (`task > bar`, `task > bar > done`,
  `task[status=running]`, `heading[level=1]`, `msg[tag=info]`, `task > pane`), so the two tie and the later one wins.
- Unit 6's `_color_scope` is deleted, not narrowed: each caller opens `ctx.scopes(spec)`, which already takes names, a
  `Color` or `None`. Unit 5's bound read in `_HighlightContext` goes back to `ctx.get_color`, as unit 5 proposed once
  the dispatch is gone.
- `test/test_theme.py:878`, on unit 10's list for Task 11.2, is rewritten in Task 11.1: it reads a path through the
  dispatch that task deletes.
- None of these departs from the feature plan.

**Open questions:**

- Task 11.1 reads highlighter leaves through `ctx.get_color` again. With the override gone that is
  `_StyleContext.get_color`, which unit 5's numbers put close to the bound read; the end benchmark decides, and Task
  11.1 says how to restore the bound read if `highlight` leaves its band.
- Unit 8 listed its paths and their scopes for this unit's migration table. I left them out of the table, as the
  specification wants no path-by-path table, and put the scopes in the reference. The units' own per-family rows (units
  6, 7, 10) stay as they wrote them.

**Verified by running:**

- The record today: 365 entries, one marked removed; the slot table, chains and leaves the reference must list (script
  over `test/theme_record.json`). Units 6 to 10 add the extras; their final number is `41`.
- The planned id groups for units 5 to 10 cover all 364 of today's entries that are not marked removed (script).
- `test/test_theme.py` today: 48 tests match the removed surface by regex, 44 of them really use it.
- `colorize` today prints `<c Foo>x</c>` as `<c Foo>x` and `<c a/b>z</c>` as `z`; `strip_color_tags` keeps `<c Foo>`.
- Engine behaviours the new tests pin hold today: a lone `*` on an inheriting kind gives 1, 11, 111 down a chain;
  `{"*": "red", "a": "green bold"}` gives `a b` red and bold; a colour and a marker from one rule rank apart; an empty
  list takes no part; `set_color("panel", …)` colours the scope `panel`.
- Sphinx 9.1.0 with an `autodoc-process-signature` handler of the shape in Task 11.5 renders
  `ReprContext(*, term, theme, multiline, highlighted, max_depth, width)` without `_node`, and `final class
  yuio.theme.SlotValue` with no parentheses; the HTML grep pattern in Task 11.5 matches Sphinx's parameter markup.
- The source scan of `_opened_in_source()`, as Task 11.5 writes it, runs over `yuio/` today and finds 58 words, most
  of them pieces of paths; after the units only names remain.
- `DefaultTheme.for_term` today writes `_set_color_if_not_overridden` values into the running class's block, so the
  engine reads the same blocks after the switch to `set_color`.
- The greps `C`, `K`, `P` and `N` of Task 11.1, run with GNU grep on today's tree and on probe lines: `P` no longer
  matches `index.md:173` ("git status/log/refs") or `widgets.md:149` ("help menu/inline bar"); together they catch
  `f"log:{level}"`, `base_color=f"msg/text:{tag}"`, `self._theme.get_color(path)`, `"_Theme__color_tree"`,
  `class __ColorTree:` and `def get_color(self, paths: str, /)`, which the earlier greps missed; `C` catches
  `ctx.get_color("hl/flag:sh-usage")` (`app.py:1716` today) and does not match `base_color="str/esc"` in `yuio/hl.py`.
  `"overflow"` is left out of `K` because it is a keyword argument in `test_string.py`. The shell function this
  sandbox puts in front of `grep` gives different results, so the commands name GNU grep.
- The nesting check on a sample reference: `widget grid option aside punct` passes with `aside > punct` in the tree and
  fails without it; `option[level=…]` fails on its attribute; `hint`'s `*` admits `hl[syntax=…]` inside it.
- `ThemeData.colors` typed `dict[str, yuio.parse.JsonValue]` loads `{"five": 5, "lst": ["a"], "ok": "bold"}`
  unchanged, so `set_color` sees each value and can reject it on its own.
