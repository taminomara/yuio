# Planning Notes: Unit 7, Documents

These notes record what the tasks of [`../07-documents.md`](../07-documents.md) rest on: the interfaces between units, the record items, the entries deleted, the decisions made while planning and the probes that back them. They were written against the tree at commit `2461a1d` and against the other unit plans. A probe result is evidence for a choice, not a gate; each task's own steps are the gates.

### Interfaces produced

- `yuio.doc.Formatter.format(node)` renders inside `doc`. Inside it, blocks open `heading[level=N]` (`paragraph` when
  headings are off), `paragraph`, `list` > `item`, `quote`, `admonition[kind=T]` > `title` / `body`, `codeblock`,
  `break` and `footnote`. Inline content opens `role[name=R]`, the region's `color` names and `link`. A role no handler
  knows opens `role[name=R]` and then `code` inside it.
- Glyphs: `MARKER` is read on `heading[level]`, `item`, `quote`, `codeblock`, `title` and `body`, and drawn in the leaf
  `marker`. `BREAK` is read on `break` and drawn in `break`'s own colour. `SEPARATOR` is read on
  `role[name=menuselection]` and drawn in the leaf `sep`.
- `HighlightedRegion(*args, color: str, role: str | None = None)`, repr
  `HighlightedRegion(content=[…], color='…'[, role='…'])`. `DecorationRegion(slot: yuio.theme.Slot[str])`, repr
  `DecorationRegion(content=[], slot=yuio.theme.SEPARATOR)`.
- Private formatter API that `_CliFormatter` relies on: `_with_indent(color: str | None, s, /, *,
  continue_with_spaces=True)` accepts a leaf name, or a path while the bridge exists. `_with_color` and `_text_color`
  are gone, and `_format_inline(items, /)` takes no colour.
- `yuio/cli.py:3362` and `:3376` are tints after unit 7: `self.ctx.scopes(self.ctx.get_color("msg/text:paragraph"))`
  and the same for `msg/text:heading/section`. Unit 8 replaces both.
- `DefaultTheme.rules` gains, with these exact selectors: `marker` (`secondary_color`), `heading` (`heading_color`),
  `heading[level=1]` (`accent_color`, `MARKER("⣿ ", ascii="# ")`) and `heading > marker` (`heading_color
  accent_color`). The last was `heading marker` in earlier drafts; `>` keeps it off the markers of a document drawn
  inside a heading, so its glyph must be read directly under `heading`. Unit 10's `io.heading` gets all four by opening
  `heading[level=N]`, and unit 8's help sections get `heading` and `heading > marker`. There is no rule for `role`.
- Document rules that name a block's parts use `>`: `admonition[kind=K] > title` and `> body` (30 rules),
  `admonition > title > marker`, `list > item`, and the role parts `role[name=R] > accelerator`, `> variable` and
  `> sep`.
- The record entry `colors:role/unknown` has the chain `doc role code` from Task 7.1 on.

One thing unit 8 has to handle: `format` opens `doc` around the whole tree it is given, while the scope model puts
`doc` inside each help row (`cli-help > row > doc`). `_CliFormatter` will want to override `format`, or open `doc` per
row and skip it at the top.

### Interfaces consumed

- the follow-ups: `_SCOPED`, `_is_scoped`, `_drawn`, `_slot_rules`, `_merge_rules`, and `scripts/capture_theme_record`. Run with no
  argument, the script adds the entries of new `EXTRAS` rows and nothing else. `--check` compares whole entries, and
  recomputes an extra while every key of its recorded `reads` still exists.
- Unit 5: `highlight(code, ctx, /, *, syntax)`, and the tint unit 5 put around that call in `_format_Code` (Task 7.2 replaces
  it with `codeblock`). Also the DefaultTheme rule for `hl` (`primary_color`), which code blocks inherit.
- Unit 6: `ReprContext.str` lays `get(COLOR)` under its result, so `Md` and `Rst` output keeps the colour of the chain
  around it. Its `extra:ruler-is-muted` makes four extras when unit 7 starts.
- The engine as it is: `ReprContext.get_color` sends a non-name string to today's lookup, `scopes(Color)` opens a tint,
  and an attribute value outside the value grammar still opens a scope.

### Record

`_SCOPED` items: 29 in Task 7.2 and 5 in Task 7.3, listed in full in those tasks. Task 7.2's items select 61 entries
(37 colours, 12 decorations, 12 extras); Task 7.3's select 55 (51 colours, 1 decoration, 3 extras). The total is 116: 102
entries already in the record, plus the 14 extras Task 7.1 adds. I counted with a script over `test/theme_record.json`.
The extras are listed in Task 7.1's table; four of them pin nesting and fail under descendant selectors. The record
holds four extras when unit 7 starts and 18 after Task 7.1, and `TestThemeRecord` expects `285 + 77 + 18` entries.

One existing entry changes: Task 7.1 re-maps `colors:role/unknown` from `doc role` to `doc role code`, in the script's
`COLORS` row and in the record together, and leaves its baseline alone.

Five of these ids are also read by code outside unit 7's modules, through paths that stay:

- `colors:msg/decoration` (`marker`): io message markers (`io.py:3203`, `msg/decoration:{tag}`), the widget aliases
  `menu/decoration:question` and `:question/error` (DefaultTheme and TestTheme), the help screen
  (`cli.py:3375`), and the ruler (`string.py:4094`, unit 6).
- `colors:msg/decoration:heading`: `io.heading` (`io.py:3015`, `:3203`), the help screen (`cli.py:3375`), and the
  `task/decoration` alias.
- `colors:msg/text:heading` and `colors:msg/text:heading/1`: `io.heading` through `msg/text:{tag}` (`io.py:3129`); the
  help screen's `msg/text:heading/section` and the error help's `msg/text:heading/note` inherit them by prefix
  (`cli.py:3376`, `:3396`, `:3743`).
- `unicode+ascii:heading/1` to `/6`: `io.heading` reads the keys through `get_msg_decoration(tag)` (`io.py:3201`).

Unit 7's rules serve them once they move. The entries stay until units 8, 9 and 10 retire them.

### Path entries deleted

- `DefaultTheme.colors`, Task 7.2: `msg/decoration:thematic_break`, `msg/text:thematic_break`, and the 32
  `msg/text:admonition/…` entries.
- `DefaultTheme.colors`, Task 7.3: the 51 `role/…` entries and the commented-out `role/menuselection/separator`.
- `DefaultTheme` decorations, both tables: `thematic_break`, `list`, `quote`, `code`, `admonition/title` and
  `admonition/body` (Task 7.2), and `menuselection_separator` (Task 7.3).
- `TestTheme`: no entry of its own, but it loses the same decoration keys, because it spreads DefaultTheme's tables.

The proof is the `git grep` in Task 7.2 Step 7 and Task 7.3 Step 8. Run before writing this, with `doc.py` and `rst.py`
excluded, the readers outside DefaultTheme's own tables were only `yuio/theme.py:334` (the docstring's path list) and the
record spot check `test/test_theme.py:711-712`.

### Decisions made

- **Departs from the scope model: there is no general `role` rule; an unknown role draws as `code` inside
  `role[name=…]`.** The scope model's row says "`role/unknown` → `role`, the general rule". Rules stack attribute by
  attribute, so a general rule cannot stay off roles that have a rule of their own. With `role` = `code`, every known
  role would turn bold, and cancelling that would also drop the bold a role inherits inside a heading. Today
  `role/unknown` is read only for roles no handler knows, and `code` inside the role reproduces exactly that. The record
  entry `colors:role/unknown` moves to `doc role code` (settled while planning). A theme restyles unknown roles with
  `role code`, and one role, known or not, with `role[name=…]`.
- **Rules that name a block's parts use `>`** (review finding F1). Written as descendants, the 30 kind rules would
  reach the title and body of every notice nested inside a notice of their kind: an inner `note` would take the outer
  colour, two kinds with rules would tie and the later one in the table would win, and every notice inside a definition
  list would draw in `primary_color`. `heading marker` would likewise colour the list markers of a document drawn
  inside a heading. `>` keeps each rule on its own block's parts. `admonition > title > marker`, `list > item` and the
  role part rules take `>` too, for one style, though nothing nested can reach them. Rejected: keeping descendant
  selectors and pinning the nested cases with more specific rules, which would need one rule per pair of kinds.
- **Under `TestTheme`, an unknown role now draws magenta (its `code`) where today it draws uncoloured.** No test draws
  an unknown role at all (see "Verified by running"), so no recorded output changes.
- **A decoration region inside a highlighted region reads its slot on the region's role, and is drawn in the colour of
  the region's `color` leaf.** The record reads `SEPARATOR` on `role[name=menuselection]` with the leaf `sep`, and the
  scope model puts `sep` under `role`. Rejected: reading the slot inside `sep`, which a rule on
  `role[name=menuselection]` cannot reach, so the record entry would fail; and drawing it in the role's colour, which
  drops the `sep` leaf.
- **A known role's region has `color=""` and `role=` the name; the parts are `color="accelerator"`, `"variable"` and
  `"sep"`.** An unknown role has `color="code"` and keeps its `:` (`py:class`); an empty name stays `default`.
- **`HighlightedRegion`'s repr leaves out `role` when it is `None`.** That keeps the 75 dumps holding only `em` and
  `strong` byte-identical, so 142 files change instead of 217. Rejected: the plain dataclass repr (`role=None`
  everywhere) and `repr=False` on `role` (it would hide the role).
- **`DecorationRegion`'s repr names the slot**, because a slot's own repr carries a memory address.
- **TestTheme's colour rules are scoped under `doc`**, in the second table of `_merge_rules`. A bare `marker` would
  reach widget and message markers before units 9 and 10 move them, and their foreground could not be cancelled
  afterwards; unit 10 adds the message-level heading rules itself. DefaultTheme's rules are general, because the
  record's chains are `marker`, `heading` and `heading marker` (matched by `heading > marker`).
- **The wide footnote marker draws in `footnote marker`, as the narrow one does** (audit 5.4: one thing, two paths).
  DefaultTheme looks the same, which `extra:wide-footnote-marker-is-a-marker` pins. Under TestTheme it turns magenta
  instead of uncoloured, and no test draws a wide footnote in colour; the document goldens are plain text.
- **`admonition > title > marker` switches bold off** (`yuio.color.Color(bold=False)` inline), so the colour stays exact
  even though nothing draws there by default.
- **`HighlightedRegion.color` keeps a bridge for colour paths** (a tint from today's lookup) until unit 11, as unit 6
  does for tag bodies. `DecorationRegion` takes no string bridge, the same choice unit 9 makes for the widgets'
  decoration paths.
- **Task 7.2 edits two lines of `yuio/cli.py`** (unit 8's module) under the tint rule, so the colour stack can go
  entirely.
- **`_format_inline` drops `default_color`.** Once blocks open scopes it always equals `ctx.get(COLOR)`.

Settled while planning:

- The 142 AST-dump golden files are regenerated in Task 7.3 Step 9, behind a check that every difference is the
  region-repr rewrite. Unit 7's golden-file gate is that `git diff --stat <unit base> -- test/regression_data` lists exactly
  those files and the check passes.
- The two inline `Color` expectations at `test/test_string.py:6014` and `:6130` become
  `Color(fore=<MAGENTA>, bold=False)` (Task 7.2 Step 8). They draw identically, and the screen test
  `test_io.py::TestMessage::test_md` does not change.

### Open questions

1. **The `markdown` workload is close to its band.** It builds a fresh `DefaultTheme` for every repeat, so first-sight
   costs count every time.
   - Probe (unpinned, 3.15, final rules): a walk opening every scope the new formatter opens over README and
     CONTRIBUTING costs 0.72 ms on a fresh theme and 0.14 ms warm, and builds about 25 nodes. Today's path lookups in
     the same render cost about 0.6 ms, of which 0.16 ms is building the old lookup tree. That tree goes once nothing
     in the workload reads a path.
   - The two costs are about even, and the band is 3.40–3.60 ms. If the pinned run is above the band, the unit stops.
     The fix would be in the engine (the follow-ups' area).

### Verified by running

The probe scripts are in `.superpowers/sdd/plan-probes/p7/`;
the names below are relative to it. Each ran with `uv run --no-sync python` from the repository root.

- **The record, final rules** (`probe_record3.py` with `CHILD=1`): prototype DefaultTheme rules for Tasks 7.2 and
  7.3, with no `role` rule, no bold cancels on roles, `colors:role/unknown` read at `doc role code`, and `>` in the 37
  rules listed under "Interfaces produced". Checked against the 102 record entries and the 14 extras on all 7 terminal
  kinds in Unicode and ASCII, with flags that are off ignored: 1624 checks, 0 failures. The two extras for a role in a
  heading and in a notice's title pass with no compensating rule. With the same rules written as descendants
  (`probe_record3.py` without `CHILD`), exactly the four nesting extras fail, 56 checks.
- **Nested notices** (`probe_nested_mine.py`, after the reviewer's `probe_nested.py`): seven nested chains compared with
  today's lookup on a true-colour terminal. With descendant selectors, six differ: a danger title inside a warning is
  drawn yellow, a note inside a danger is drawn red, a warning title inside a definition list is drawn in
  `primary_color`, and a list marker in a document inside a heading is drawn bold magenta. With `>`, all seven match.
- **Roles under `DefaultTheme`** (`test_f5_today.py`): `test_the_default_theme_colors_each_role`, as
  written in Task 7.3 Step 1, passes on today's tree (five cases). The final rules give the same five colours at the
  same chains. `HighlightedRegion(..., role=...)` raises `TypeError` today, so the reworked path-bridge test fails
  first.
- **Why not a general rule** (`probe_roles.py`, `probe_record.py`, `probe_record_nocancel.py`): with `role` = `code`,
  `role[name=literal]` gives `<Color bold=True italic=True>` where today it is italic; without cancels 41 record ids
  fail; with cancels, a role in a level-2 heading loses its bold.
- **Unknown roles under `TestTheme`** (`probe_unknown.py`, a pytest plugin that logs every unknown role the formatter
  draws): over `test_doc`, `test_md`, `test_rst`, `test_string`, `test_io`, `test_cli`, `test_app`, `test_widget` and
  `test_parse` (4860 passed), no test draws an unknown role under any theme. `test_doc.py`'s two unknown-role cases only
  record the region's repr. A direct call confirmed the plugin sees one.
- **TestTheme** (`probe_testtheme.py`): 148 document chains under `TestTheme` plus Task 7.2's four rules, compared with
  today's lookups. All draw the same except the wide footnote marker (uncoloured, now magenta). The heading markers at
  levels 1 to 7 differ only by `bold=False`.
- **Golden files**: the 789 document goldens hold AST dumps and `str()` text. Only `test_raw_colorized_string.txt` has a
  `Color` repr. 217 hold `HighlightedRegion(`, and 142 hold a role. The rewrite dry run with unknown roles as
  `color='code'` (`rewrite_regions.py`) changes 142 files (81 in `test_doc`, 30 in `test_md`, 31 in `test_rst`) and
  189 regions.
- **Small facts**: `repr(yuio.theme.SEPARATOR)` is `<yuio.theme.TextSlot object at 0x…>`. A `ColorizedString` holding a
  colour followed by `""` has no parts, so an empty title marker draws nothing.
- **Cost** (`probe_bench_r2.py`, `probe_bench2_r2.py`, `probe_prof.py`): the numbers in open question 1. Today's render
  is 3.66 ms on a fresh theme and 3.09 ms warm (unpinned), and compiling `DefaultTheme` plus the prototype rules takes
  0.059 ms.
- **Greps**: readers of the deleted entries, as in "Path entries deleted". `io.py:3015`, `:3129`, `:3201-3203`,
  `cli.py:3362-3396` and `:3743`, and `string.py:4094` read the entries that stay. `yuio/ext/sphinx/` builds
  `_CliFormatter` with `ReprContext.make_dummy()` and passes no path (`autodoc.py:470`, `:670`). `md.py` needs no
  change.
- **Count**: `count_moved.py` shows 102 record entries for the items; with the 14 extras, 116.
