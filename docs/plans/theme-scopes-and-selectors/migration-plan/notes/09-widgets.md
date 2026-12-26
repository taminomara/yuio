# Planning Notes: Unit 9, Widgets

These notes record what the tasks of [`../09-widgets.md`](../09-widgets.md) rest on: the interfaces between units, the record items, the entries deleted, the decisions made while planning and the probes that back them. They were written against the tree at commit `2461a1d` and against the other unit plans. A probe result is evidence for a choice, not a gate; each task's own steps are the gates.

**Interfaces produced:**

- `RenderContext.write(text, /, *, color: str | Color | None = None, max_width=None)` and `write_text(lines, /, *,
  color=None, max_width=None)`; after 9.7 `RenderContext` keeps no current colour. Until 9.7, a write with no `color`
  after an old setter in the same frame draws as today.
- `Widget.run` opens `widget` once. `Line(text, /, *, scope: str | None = None)` and `Text(...)`: `None` draws no marker,
  `""` reads the marker of the chain already open. `yuio.widget._ScopedWidget(inner, name, /, **attrs)`, private, lays
  out and draws a widget inside one more scope (renamed from `_InScope` so it is not confused with
  `yuio.string._InScope`). `Input`, `SecretInput` without `decoration_path`; `Grid(options, /, *, checkable=False,
  default_index=0, min_rows=5)`; `Choice`, `Multiselect`, `InputWithCompletion` without decoration parameters.
- `Task` opens `task[status=…]` itself (`draw`, `__colorized_str__`); `LogTask` draws its log lines outside it.

**What unit 9 leaves for unit 10** (one list to rely on):

- `yuio/io.py`, the only calls unit 9 changes:
  - `_question_widget(block)` returns `yuio.widget.Text(block, scope="question")`.
  - `_error_widget(error)` returns `yuio.widget._ScopedWidget(yuio.widget._ScopedWidget(yuio.widget.Text(
    yuio.string.WithBaseColor(error, base_color="menu/text:question/error"), scope=""), "msg", tag="error"),
    "question")`, typed `yuio.widget.Widget[_t.Never]`; `_AskWidget._error` is `yuio.widget.Widget[_t.Never] | None`.
  - Unchanged: `ctx.get_color("menu/text:question")` at io.py:1949 and :2297, `_details_str(..., "menu/text/details:question")`
    at :1953, the `task/log` reads at :4509, :4512, :4526, `rc.theme.get_color("task/hole")` and `"task/hole/num"` at
    :4952-4953, the `Line` hole widgets at :4969, :4985, :5002 (they take no decoration, so no call changes), the tree's
    frames at :5042, and `raw(self._widget)` at :4375.
- `DefaultTheme.rules`, `question…` and `task…`: `"widget question": ["heading_color", MARKER("> ")]`,
  `"question > marker": "regular secondary_color"`, `"question > msg[tag=error]": ["regular error_color", MARKER("▲ ",
  ascii="! ")]`, `"question > msg[tag=error] > marker": "secondary_color"`; `"task": ["heading_color", MARKER("> "),
  SPINNER_STATIC("⣿", ascii=">")]`, `"task[status=running]": SPINNER("⣤⣤⣤⠶⠛⠛⠛⠶", ascii="|||/-\\")`,
  `"task > marker": "heading_color accent_color"`, `"task[status=running] > marker": "accent_color"`,
  `"task[status=done] > marker": "success_color"`, `"task[status=error] > marker": "error_color"`, `"task > sep"` and
  `"task > progress": "regular secondary_color"`, `"task > aside": "regular primary_color"`, `"task > bar": ["regular
  secondary_color", BAR_START, BAR_END, BAR_DONE, BAR_PENDING, BAR_TRANSITION]`, `"task > bar > done": ["accent_color",
  GRADIENT("term_bright_blue", "term_bright_magenta")]`, `"task > bar > pending": "secondary_color"`. `task` is bold, so
  `task pane` must cancel bold with `regular`; `question > marker` already serves the plain question's recorded marker
  and must not be written again.
- `TestTheme`'s second table gains `"widget question": "blue"`, `"question > marker": "magenta"`,
  `"question > msg[tag=error]": "regular red"`, `"question > msg[tag=error] > marker": "magenta"`, `"input error": "bold
  red"` and `"task[status=running]": SPINNER("⣿", ascii="#")`; no `question` or `task pane` rule.
- Path entries and decoration keys still there: in `DefaultTheme.colors` `menu/text`, `menu/text:question`,
  `menu/text/details:question`, `menu/text:question/error`, `task`, `task/log`; the `task/log` decoration in both
  tables; in `TestTheme` `menu/text:question`, `menu/text:question/error`, `menu/text/details:question`. Every other
  `menu/...`, `task/...`, `term/...`, `progress_bar/...` and `spinner/...` entry, and the `task` decoration, are gone.
  `colors:menu/text/details:question` is unit 10's to move.

**Interfaces consumed:**

- the follow-ups: `RenderContext.get_color` dispatch, `_SCOPED`, `_is_scoped`, `_drawn`, `_slot_rules`, `_merge_rules`, the
  append-only `capture_theme_record` run, `--check` inside `poe test` storing and checking the keys each extra was
  computed from, and the `RENAMED` table (a key of today's tables mapped to the recorded id it continues), which task 9.6
  fills with rows of the form `"term_black": "colors:term/black"`.
- Unit 5: `DefaultTheme` rules `hl` (one condition), `hl[syntax=sh-usage] metavar` and `value` (three), and bare token
  rules (`punct`, `error`, `str`, `comment`, …) that reach any scope of their name. Two reach this unit's chains and are
  outranked: `error` by `input error`, `punct` by `option aside punct`.
- Unit 6: a description renders its tokens as leaves under `hl[syntax=sh-usage]`, as the record's muting extra assumes;
  the muting rules and both help-bar colour tests depend on it. `colorize(..., ctx=)` works with no `default_color`.
- Unit 7: `DefaultTheme` rules `marker` (or `doc marker`) and `heading > marker`; the probe passes with either shape.

**Record:** the `_SCOPED` items are in each task's Step 1; they select 43, 6, 7, 40 and 39 entries, 135 in all: 122
recorded entries and 13 extras (a script over `test/theme_record.json` plus the new extras, which also checked that no
id is matched twice). Not moved: `colors:menu/text/details:question` and `colors:task/log` (unit 10). Extras added (13),
each before the entries it reads are deleted, with its row kept in `EXTRAS`: `help-bar-column-sep` (`widget help-bar
sep`, expression `menu/text/help_sep:help`) and `help-menu-marker` (`widget help-menu marker`,
`menu/decoration:help_menu`) in 9.2; `input-marker` (`widget input marker`, `menu/decoration:input`) and
`search-input-marker` (`widget search input marker`, same) in 9.4; `empty-grid-marker` (`widget grid marker`,
`menu/decoration:choice`) and the seven option extras of the table in 9.5; `task-bar-ignores-task`
(`task[status=running] bar`, `task/progressbar:running`) in 9.6. The record test's number rises by 2, 2, 8 and 1. Once
its task deletes the keys an extra was computed from, `--check` skips it; `help-bar-hint-is-muted` is skipped from 9.2
on. 9.6 fills `RENAMED` with `term_<name>` → `colors:term/<name>` for the 18 names.

Every place where today's output ignores its surroundings (audit 4.1, 4.4, 4.5, 5.3):

| Place | How it stays | Extra |
| --- | --- | --- |
| A frame resets the colour | children draw under the open chain; every menu path merged `menu/text`, now `widget`'s rule | none needed |
| `Line`/`Text` text ignores the decoration colour | marker in the `marker` leaf; text over a scope coloured like io.py's pre-coloured text | record |
| A widget's own markers never took what surrounds them | `widget > marker`, `input > marker`, `help-menu > marker`, `grid > marker` | record, three marker extras |
| A description in the bar is stripped, and takes `help_info` even with keys | the muting pair; a description always draws under `hint` | `help-bar-hint-is-muted` |
| The bar's column separator | drawn at `help-bar > sep` | `help-bar-column-sep` |
| A control character in the error region keeps the plain escape colour | `esc` is a leaf of `input`, not of `error` | record |
| The question marker never took the question's bold | `regular` in `question > marker` | record |
| Option markers and brackets never took a kind's bold; cursor and tick hide the kind | `regular`, and 9.5's rule order | seven extras |
| Task separators, figures, comment and bar caps never took the heading's bold | `regular` in `task > sep`, `progress`, `aside`, `bar` | record, `task-bar-ignores-task` |
| Bar cells set with `rc.set_color` | `GRADIENT` ends laid over `bar done` by `write(color=)` | record |
| Log rows, the hole line and the error text arrive pre-coloured | drawn outside `task`, at the tree's root, or over an equal colour | none needed |
| `SecretInput` stars, help-screen messages, the `(note)` line, the footer fill | they draw in `widget`'s colour, `Color.FORE_NORMAL`: the same on screen, `\e[;39m` where today emits `\e[m`, under `DefaultTheme` only (accepted) | none: a foreground cannot be cancelled |

**Recorded expectations and looks that change by design**, for the overview's departures:

- `test_write_text_colors` (`test/test_widget.py:566`) goes from `" rrrrrrr"` to `" gggggg"` on its second row in 9.7:
  colour no longer carries from one write to the next.
- A `kbd` or `sep` colour tag inside a help-bar action's title takes the bar's key or separator colour: the recorded
  chain `widget help-bar action kbd` is also the tag's chain. No title in Yuio has one.
- Under `DefaultTheme`, text with no colour of its own inside a widget emits `\e[;39m` where today it emits `\e[m`.
- From 9.6 until unit 11, `examples/theme.py`, `examples/docs/themes_progress_bars.py`,
  `examples/docs/themes_accent_colors.py` and the `term/*` keys of `docs/source/_tapes/theme.json` set entries nothing
  reads, so the doc tapes show the default bar; unit 11 converts them (confirmed).

**Path entries deleted:** listed in each task's deletion step, with the `git grep` over `yuio examples test
'docs/source'` that establishes nothing reads them: every `menu/...` colour and decoration except the four question and
`menu/text` entries above, every `task/...` colour except `task` and `task/log`, the 18 `term/<name>` (renamed), the
`task`, `progress_bar/*` and `spinner/*` decorations; in `TestTheme`, `menu/decoration:question`, `/error`,
`menu/text/error` and its `spinner/pattern`. Each task's `poe test` runs `--check` after its deletions.

**Decisions made:**

- The transitional rule of `write`: today's drawing only when no `color` is named and an old setter ran in this frame.
- `Widget.run` opens `widget` in 9.2 with its rule `primary_color` (byte change above, accepted).
- Leaf rules of blocks that hold rendered content use `>`: `widget > marker`, `input > marker`, `help-menu > marker`,
  `grid > marker`, every `question` and `task` leaf rule, and the help rules (`help-bar > action`, `> hint`, `> sep`,
  `> action > kbd`, `> action > sep`, `help-menu > heading`, `> action > sep`). Input, grid and option rules stay
  descendant, because those blocks draw plain strings only.
- **Departs from the spec's Coordinations row for widgets ("measures and draws with the same chain", D12):** a grid reads
  its active marker and check marks once per layout at the fixed chains `option[active=yes]`, `option[selected=yes]`
  and `option[selected=no]`, not at each option's own chain, because every row shares one column width. A rule such as
  `option[active=yes][kind=dir]: MARKER(...)` therefore changes no glyph. Rejected: reading at each option's chain and
  taking the widest, one more scope and slot read per option for a case no theme uses.
- A bar part whose colours cannot vary (`lerp(0) == lerp(1)`) draws its cells as one run with one `color=`; a varying
  part draws per cell. This keeps the `tasks` workload under its band; the output bytes do not change.
- The `TestLine` and `TestText` decoration tests draw under a test scope `box` rather than `question`, so `TestTheme`'s
  `widget question: blue` does not colour their text and their recorded colours stay.
- The kept-text test opens the scope before the narrow frame, so `Text`'s width-only rebuild of today cannot pass it.
- As accepted: the muting pair anchored on `hl`, the option order with its cancelling rules, `Grid(checkable=)`,
  `scope=""` with `_ScopedWidget` for the error line, descriptions always under `hint`, labels read when the help cache
  is rebuilt, `LogTask` lines outside the task scope, the message laid over `ctx.get(COLOR)`, `input esc` as `white`,
  and the custom task example moved whole.

**Open questions:**

- None that block. The `kbd`/`sep` tag case above is listed for the overview; recommend accepting it.

**Verified by running** (scripts in
`.superpowers/sdd/plan-probes/p9/`, with unit 5's bare token
rules and unit 7's `heading > marker` stubbed in):

- `option_probe.py`: today's path lookups against candidate rules, 3,024 checks: the final option table gives 0
  mismatches; the base table in the other five orders 84, 42, 252, 252 and 287; `option[active=yes]` lacking `regular`
  112.
- `revised.py` (the `>` table in `full_probe.py`, extras from `extras_probe.py` plus the two new marker extras): 135
  entries, 7 kinds × Unicode and ASCII, 0 mismatches, with unit 7's marker rules bare or under `doc`. No rule of this
  unit matches the innermost scope of eight nested chains (`widget question doc list item marker`,
  `task[status=running] pane msg[tag=info] marker`, `task[status=done] pane msg[tag=error] marker`, `widget help-menu
  action doc list item marker`, a menuselection `sep` and a `progress` inside a pane, and two more); with descendant
  selectors one or two rules matched each. Each hazard rule is load-bearing: a two-condition muting rule, or one without
  `regular`, 14 mismatches; no muting rule 14; `question > marker` without `regular` 14; no
  `question > msg[tag=error] > marker` 14 (doc-scoped unit 7 rules); each task part without `regular` 14, the bar 70; no
  `option[active=yes] marker` 28; no `option[selected=yes] aside` 14; no gradient 12; no `help-bar > sep` 14; no
  `input`/`help-menu`/`grid` marker rules 56; the selected and active marker rules swapped 14.
- A rule ending in `hint *` turns a keyless hint's `code` span from bold to plain; the `hl`-anchored pair keeps it bold.
- `count_moved2.py`: 43, 6, 7, 40, 39, 135 in all; no id matched twice.
- `kbd[key=/]` and `kbd[key=?]` open and read an empty label; all 27 `Key` names and `space` fit the value grammar.
- `GRADIENT("term/bright_blue", ...)` raises `ThemeError` ("not a name"); `MARKER(":", ascii="")` and
  `BAR_TRANSITION("", ascii=">")` construct.
- `Color.FORE_NORMAL.as_code` is `\e[;39m`, `Color.NONE`'s `\e[m`; the screen emulator in `test/conftest.py` reads both
  as no colour. `Color.lerp` keeps the flags of two RGB ends.
- `tasks` workload: `bench_fix.py`, the reviewer's emulation of Task 9.6 (`review/r4/probe_tasks_bench.py`) with a flat
  part written as one run, against today's `Task`, 15 interleaved repeats pinned to CPU 6: −23.0% and −23.8% on 3.15.2,
  −28.1% on 3.10.22. The emulation as first written (one overlay per cell) measured +7.4% to +9.3% on 3.15 and +4.5% on
  3.10 in the review. Per task-frame: 4 scope opens, 7 slot reads, one `cache_key` comparison, about 10 writes with 4
  overlays, against today's 15 per-cell `set_color` calls, about 8 `set_color_path` lookups, 4 gradient-end path lookups
  and 7 decoration lookups. Estimates; task 9.7 measures.
- `choice` workload, from the review's `probe_cost.py` (3.15, unpinned): per option one `option` scope (about 1.1 µs),
  about 8 writes (about 0.47 µs each) and an `aside` scope (0.76 µs), about 5 µs, against 9 `set_color_path` calls at
  1.31 µs and 3 decoration lookups today.
