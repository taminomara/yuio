# Theme Scopes and Selectors: Migration Plan, Overview

This folder holds the second implementation plan for theme scopes and selectors. It covers units 5 to 11 of the
feature plan: every module that draws moves onto scopes, selectors and slots, and then colour paths, the decoration
tables and the bridge are deleted. The first plan, [`../implementation-plan.md`](../implementation-plan.md), landed the
engine (units 1 to 4) and is done.

The plan is split into eight unit plans, one file each, because together they run to several thousand lines. Each
file is a complete plan in the superpowers format and is executed on its own, in order. Each leaves the suite green,
so the work can pause between any two of them. It cannot be released between them: from Task 9.6 until Task 11.2,
the example themes and the documentation's theme file set entries that nothing reads any more, so they run but
restyle nothing. This overview holds what all eight share: the constraints, the record bookkeeping, the names this
plan fixes and the places where it departs from the feature plan.

**Spec:** [`../feature-implementation-plan.md`](../feature-implementation-plan.md) (contracts under "Implementation
Approach", units under "Work Units and Sequencing") and
[`../feature-specification.md`](../feature-specification.md). Decisions:
[`../artifacts/implementation-decision-log.md`](../artifacts/implementation-decision-log.md) (D-1 to D-22) and
[`../artifacts/decision-log.md`](../artifacts/decision-log.md) (spec D1 to D40). Vocabulary:
[`../artifacts/scope-model.md`](../artifacts/scope-model.md). Inventory of today's lookup sites:
[`../artifacts/scope-audit/`](../artifacts/scope-audit/). The record of today's look: `test/theme_record.json`.

## The unit plans

| Order | Plan | Tasks | What it delivers |
| --- | --- | --- | --- |
| 1 | [`04-follow-ups.md`](04-follow-ups.md): Follow-ups to Unit 4 | 4.1, 4.2, 4.3, 4.4 | Give the default-look test, the test theme and the record script what every later unit needs, and close the engine items the first plan's reviews carried over, without changing anything Yuio draws. |
| 2 | [`05-highlighters.md`](05-highlighters.md): Unit 5, Highlighters | 5.1, 5.2, 5.3, 5.4 | Move syntax highlighting onto scopes: a highlighter renders under `hl[syntax=…]` inside the chain of its caller, and tokens and traceback parts are scopes a theme can restyle by context. |
| 3 | [`06-strings-and-descriptions.md`](06-strings-and-descriptions.md): Unit 6, Strings and Descriptions | 6.1, 6.2, 6.3, 6.4, 6.5, 6.6 | Move string formatting onto scopes: text takes the colour of the place it is put in, inline tags and helper colours open scopes, and rulers, cut text, reprs and description nodes read scopes and slots. |
| 4 | [`07-documents.md`](07-documents.md): Unit 7, Documents | 7.1, 7.2, 7.3 | Move the document formatter and the regions the Markdown and reStructuredText parsers build onto scopes and slots. |
| 5 | [`08-command-line.md`](08-command-line.md): Unit 8, Command Line, App and Parsing | 8.1, 8.2, 8.3, 8.4, 8.5 | Move command-line help, command-line errors, the usage line, the config-path renderer and the source echo of a parsing error onto scopes. |
| 6 | [`09-widgets.md`](09-widgets.md): Unit 9, Widgets | 9.1, 9.2, 9.3, 9.4, 9.5, 9.6, 9.7 | Move widgets onto scopes: a write names its colour, a generic widget is told what it is by a scope, the help bar strips nothing, kept text is rebuilt when its key changes, and the progress bar reads its parts and gradient from slots. |
| 7 | [`10-messages-logging-tasks.md`](10-messages-logging-tasks.md): Unit 10, Messages, Logging and Tasks | 10.1, 10.2, 10.3, 10.4 | Move `yuio.io` onto scopes: one `msg[tag=…]` scope per message, one `question` scope for both forms of a question, `log[level=…]` and `field[name=…]` in the log formatter, and a task's log pane under `task pane`. |
| 8 | [`11-removal-and-documentation.md`](11-removal-and-documentation.md): Unit 11, Removing Paths and Updating the Documentation | 11.1, 11.2, 11.3, 11.4, 11.5, 11.6 | Delete colour paths, the decoration tables, every removed method and the bridge; make the colours table accept names only; and write the documentation of the new model. |

Run them in this order. Each unit plan's last task is that unit's gate. The follow-ups come first because every later
unit uses the test scaffolding they add.

## Global Constraints

These bind every task of every unit plan.

- Python `>=3.10`. No new runtime dependency. Import `typing_extensions as _t` under `TYPE_CHECKING` and
  `from yuio import _typing as _t` otherwise, as every module does.
- **The gate.** Every task leaves `poe lint`, `poe type` and `poe test` green. Every file under `test/regression_data/`
  stays byte-identical, with one planned exception: Task 7.3 rewrites the region reprs in 142 parser dumps (see
  "Where this plan departs"). The default-look test passes for every record entry moved so far.
  - A unit's last task compares the golden files with the commit the unit started from:
    `git diff --stat <unit base> -- test/regression_data` prints nothing. `<unit base>` is the commit before the
    unit's first task; note it with `git rev-parse HEAD` before that task starts.
- **The default look does not change.** A place where today's output ignores its surroundings keeps doing so, through
  a rule that sets what the scope would otherwise inherit.
- **The bridge.** Old paths and new names work side by side until unit 11.
  - A key of `colors` is an *old path* when it contains `/` or `:`, or when another key starts with it followed by `/`
    or `:` (today only `task`). Any other key that matches `name` is a *colour name*.
  - `get_color(spec)` on either context sends a string whose words are all colour names or unknown names to the
    engine, and anything else to today's `Theme.get_color`.
  - *The tint rule.* A caller not yet moved that calls moved code hands over the colour it resolved the old way as a
    tint: `with ctx.scopes(color): ...`, where `color` is a `Color`. Overlaying colours gives the same result however
    the overlays are grouped, so this is exact. A moved caller that calls unmoved code passes what that code takes
    today, with `ctx.get(yuio.theme.COLOR)` where it used to pass a base colour.
  - The plain key `task` is deleted in the same task as the last `task/...` path. Left alone it would become a colour
    name, and the scope `task` would take it through the implicit rule.
- **Rules in the themes.**
  - `DefaultTheme.rules` holds colour and slot declarations. Rule colour text holds colour names and hex codes only.
    Where today's entry is an alias of another path, the rule names what that path resolves to.
  - A rule is derived from the record: the entry's chain is the selector, and its baseline is what the finished colour
    or slot value must be on each terminal kind. Each unit gives the method and the hazards for its families, and
    writes out the rules that are not a one-to-one rewrite.
  - A unit removes a path entry from `DefaultTheme` and `TestTheme` once nothing in `yuio/`, `examples/`, `docs/` or
    `test/` reads it. Unit 11 deletes what is left.
  - A scope's finished colour is its parent's with its own laid over, and a scope named like a colour of the theme
    takes that colour through the implicit rule. `code`, `note`, `strong`, `em`, `path`, `flag`, `kbd` and `gui` are
    colours in `BaseTheme`; `code`, `note`, `path` and `flag` are colours in `TestTheme`.
  - A rule that must not reach content rendered inside its block is written with `>`: `task > marker`,
    `question > marker`, `msg[tag=…] > marker`. A message in a task's pane, or a document in a question, has markers
    of its own.
  - A style flag that is `False` draws exactly like an unset one, because `Color.as_code` emits a reset and then only
    the flags that are on. A rule may therefore switch a flag off to cancel an inherited or implicit one, with a colour
    value such as `yuio.color.Color(underline=False)`. A foreground or background cannot be cancelled:
    `Color.FORE_NORMAL` emits a code where an unset foreground emits none.
  - `TestTheme` takes its decorations from `DefaultTheme`:
    `rules = _merge_rules(_slot_rules(yuio.theme.DefaultTheme.rules), {...})`. Each unit adds its colour rules to the
    second table and lists them in full.
  - Golden files that record colours record `repr(Color)`, so a flag switched off shows in them as `bold=False`. Where
    a scope named like one of `TestTheme`'s colours would change a recorded output, the test draws with a theme in
    which the collision does not arise.
- **The record.** `test/theme_record.json` keeps every baseline it has. `scripts/capture_theme_record --check` runs
  inside `poe test`, so it runs after every task's deletions too. It recomputes the baseline of every plain entry
  whose key is still in today's tables and compares it with the file.
  - A unit that finds another place where today's output ignores its surroundings adds an `extra:` entry. It appends
    a row `(id, chain, expression)` to the script's `EXTRAS` table and runs the script with no argument, which adds
    only the new entries, before it deletes the entries the row reads. The expression is passed whole to today's
    `Theme.get_color`.
  - With each extra the script stores `reads`, the keys of today's tables its baseline was computed from. The check
    recomputes an extra only while every one of those keys still exists. Deleting one retires the extra's check; its
    entry stays in the record and the default-look test keeps checking it against the rules.
  - A unit that renames a colour key adds `new key: recorded id` to the script's `RENAMED` table in the same task.
- **Names.** Scope names, attribute names and slot uses come from the record and `artifacts/scope-model.md`. Every name
  this plan adds is listed under "Names this plan fixes" below.
- **Public API.** A task that removes or changes a public name updates its docstring, the module docstring's listing,
  any Sybil example that uses it, `CHANGELOG.md` under `## [Unreleased]` (and the "Migrating to 3.0" table when a
  caller must change code), and `yuio/ext/ai/_data/guidance/` where it shows the old form. Every new public name goes
  into its module's `__all__`. Prose documentation under `docs/` and the theme reference belong to unit 11.
- **Performance.** No workload of `scripts/bench_theme` may run slower than its baseline band in
  `artifacts/benchmark-baseline.md`: the median of three pinned runs must not exceed the top of the band. Import time
  is reported, not gated. Each unit's last task takes the numbers on 3.15 and 3.10 as the baseline file describes:
  pinned to one core, with `NO_COLOR`, `FORCE_COLOR`, `FORCE_NO_COLOR` and `YUIO_THEME_PATH` unset and no CPU-heavy job
  running. A workload above its band blocks the unit; hand it to `software-architect` before reopening anything under
  the feature plan's "Deferred (YAGNI)".
- **Threads.** A theme is not changed after it is handed to Yuio. The read path takes no lock. A rendering context,
  and any context made from it, belongs to one thread at a time.
- Identifiers and docstrings use the codebase's spelling, `color`. Plan prose uses `colour`.
- Comment etiquette from `AGENTS.md`: implementation detail in comments, not docstrings; no history, decisions or plan
  identifiers in comments; cut what a reader would call obvious.
- `prek` skips untracked files, so a task that creates a file runs `git add -N` on it before linting. Commit messages
  are one imperative sentence, as in the repository's history. Never bypass hooks or commit signing.
- Line numbers refer to the tree at commit `2461a1d`, before Task 4.1. Earlier tasks move them, so find the named
  symbol.
- `poe doc` needs the `vhs` tool. Where it is missing, say so in the task report and carry on; do not count the step as
  passed.
- Not in this plan: a changed default look, handling of version 2 themes, rules in theme files, the table slot kind,
  import-time optimisation, and everything under "Deferred (YAGNI)" in the feature plan.

## Record bookkeeping

Two numbers in `test/test_theme.py` grow as units move entries. Each task's steps say "raise by N"; this table gives
the value each number must have after the task, so a miscount shows at once.

- *Moved* is the count `test_scoped_entries_look_as_recorded` asserts: the entries the default-look test checks.
- *Extras* is the `<extras>` in `285 + 77 + <extras>`, which `test_every_theme_entry_is_recorded_once`
  asserts.

| After task | Moved | Extras |
| --- | ---: | ---: |
| 4.4 | 39 | 3 |
| 5.2 | 59 | 3 |
| 5.3 | 72 | 3 |
| 6.6 | 88 | 4 |
| 7.1 | 88 | 18 |
| 7.2 | 149 | 18 |
| 7.3 | 204 | 18 |
| 8.1 | 204 | 21 |
| 8.2 | 206 | 21 |
| 8.3 | 208 | 21 |
| 8.4 | 212 | 21 |
| 9.2 | 255 | 23 |
| 9.3 | 261 | 23 |
| 9.4 | 268 | 25 |
| 9.5 | 308 | 33 |
| 9.6 | 347 | 34 |
| 10.1 | 358 | 37 |
| 10.2 | 362 | 39 |
| 10.3 | 366 | 41 |
| 10.4 | 402 | 41 |
| 11.3 | 402 | 41 |

The record starts with 365 entries, one of them marked removed, and 3 extras. The units add 38 extras (1 in unit 6,
14 in unit 7, 3 in unit 8, 13 in unit 9 and 7 in unit 10), so it ends with 403 entries, 402 of them checked. The
units' items cover each of the 364 live entries of today's record exactly once; a script over the record confirmed
that while this plan was written, and a replay of every planned deletion and rename, task by task, showed the record
check passing after each.

## Names this plan fixes

The feature plan and the scope model leave these open. Each is decided in the unit named.

Public API:

- `SyntaxHighlighter._highlight_code(code, ctx, /, *, syntax)` is the hook a highlighter implements; `highlight`
  opens `hl[syntax=…]` and calls it (unit 5).
- `Line(text, /, *, scope: str | None = None)` and `Text(..., scope=)`: `None` draws no marker, and `""` reads the
  marker of the chain already open (unit 9).
- `Grid(options, /, *, checkable=False, ...)` replaces the three decoration-path parameters, which also said whether
  check marks show (unit 9).
- `HighlightedRegion`'s repr leaves out `role` when it is `None`; `DecorationRegion`'s repr names the slot (unit 7).
- `MessageChannelBase._get_indent(ctx)` returns only the channel's own prefix, read before the message's scope opens.
  It is a protected hook that a custom channel may override (unit 10).
- The terminal colours are the 18 colour names `term_{name}`: the 16 palette colours, `term_background` and
  `term_foreground` (unit 9).
- `Theme.colors`, read on a class or an object, is that class's own table, as `rules` is (unit 11).

Scopes and chains the scope model does not list:

- An unknown document role opens `role[name=…]` and the span `code` inside it (unit 7).
- A traceback sits inside `hl[syntax=tb]`, since the traceback highlighter is a highlighter (unit 5).
- `cli-error` also holds `msg[tag=failure]`, for the location heading; `cli-error help` holds `tail`; "Usage:" is the
  leaf `heading` under `usage`; a parsing error's source echo opens `echo` with `hl[syntax=text]` (unit 8).
- The help bar's column separator is the leaf `sep` directly under `help-bar` (unit 9).
- The row that says how many tasks are hidden is `task more` (unit 10).
- A question's parts `default` and `answer` are leaves with rules of their own (unit 10).

Private helpers that more than one unit uses: `yuio.string._InScope(msg, name, /, **attrs)` (units 8 and 10),
`ReprContext._color_scope(spec, /)` (unit 6; it is the whole bridge for tag bodies and helper colours, and unit 11
deletes it), `yuio.widget._ScopedWidget(inner, name, /, **attrs)` (unit 9), `test/conftest.py`'s `_slot_rules`,
`_merge_rules`, `color_at` and `colored_ctx`, `test/test_theme.py`'s `_SCOPED`, `_is_scoped`, `_drawn` and `_LAID_UNDER`,
and the record script's `EXTRAS`, `RENAMED` and stored `reads`.

## Where this plan departs

From the feature plan:

- **Unit 7 changes 142 golden files.** The feature plan's row for unit 7 says "Document golden files unchanged". The
  789 document golden files hold the parser's tree and plain text, not colours, and the tree records
  `HighlightedRegion(color='role/…')` and `DecorationRegion(decoration_path=…)`. The feature plan also pins the new
  fields of those two classes, so the dumps must change. Task 7.3 regenerates them and then proves, with a check script,
  that every difference is the region-repr rewrite and that no rendered text moved.
- **Unit 5 leaves nine path entries for later units.** The feature plan's row says the `hl/*`, `tb/*` and
  `msg/text:code/*` entries are gone after unit 5. Nine of them (`msg/text:code`, `hl/flag`, `hl/punct`, `hl/str`,
  `hl/prog`, `hl/type`, `hl/error` and the two `sh-usage` entries) are still read by code that units 6 and 8 move, so
  those units delete them.
- **The default-look test compares what is drawn, not the exact repr.** `_drawn` leaves out style flags that are off,
  since a rule sometimes has to switch a flag off to cancel an inherited one. `_LAID_UNDER` lays the baseline of
  `colors:msg/text:code` under every `colors:hl/` baseline: the record holds each token path's own colour, while
  today's code draws every token over the code colour.
- **A bad scope name raises when the block is entered, not when `scope()` is called** (unit 4's follow-ups). The check
  runs when a node is first created, which takes the name pattern off the path of every later scope open.
- **Slots that compare by value are rejected.** `Slot._declare` raises `TypeError` for a kind that defines `__eq__` or
  `__hash__`, and a slot that is not a module global cannot be pickled (unit 4's follow-ups).
- **A highlighter's `highlight` is not final.** The Python highlighter overrides it for doctests, so that expected
  output takes the colour from outside `hl`, as today (unit 5).
- **Highlighter tokens read their colour through the base class until unit 11.** The bridge's dispatch in
  `ReprContext.get_color` would put the `highlight` workload above its band on Python 3.10. Unit 11 switches back and
  the end benchmark judges it.
- **The muting rule is a pair anchored on `hl`**, `help-bar hint hl` and `widget help-bar hint hl *`. A rule
  `help-bar hint *` has fewer conditions than `hl[syntax=sh-usage] metavar` and would lose to it, and it would also
  mute the colour tags of a hint that has no keys, which keep their colours today (unit 9).
- **A grid reads its marks at fixed chains, once per layout**, not at each option's own chain, because the column
  width depends on them. A rule on `option[kind=…]` cannot change a glyph (unit 9).
- **The base colour laid at `io.py:4526` is replaced, not dropped.** Line ends, the trailing newline and a traceback
  carry no colour of their own and take the pane's colour today. The message pipeline lays the colour of the channel's
  own scopes under the finished message (unit 10).
- **The 16 path tags in `yuio/cli.py`:** 14 become `<c flag>`, and the 2 around a metavar are dropped, because the
  description node opens `hl[syntax=sh-usage]` itself (unit 6).
- **`colors:menu/text/details:question` moves in unit 10, not unit 9**, because `yuio/io.py` opens `details`.
- **One carried item is accepted as it is.** A deep copy or pickle drops `__slots__` attributes of a `Theme` subclass;
  a fix differs between Python 3.10 and 3.11, and `Theme` keeps its own state in `__dict__`.

From the scope model:

- **There is no general `role` rule.** The model maps `role/unknown` to `role`, "the general rule; a role with no rule
  of its own gets it". Rules stack attribute by attribute, so a general rule would also reach every role that has its
  own rule and make it bold. An unknown role is drawn as a `code` span inside `role[name=…]` instead, and the record's
  `colors:role/unknown` entry is re-mapped to `doc role code`. A theme restyles every unknown role with `role code`.
  The spec's rule 5 goes further and says a role that is a flag opens `flag`; this plan keeps one rule per known role,
  as the record has it.
- **Help headings carry no `level`.** The model writes `cli-help > heading[level]`. With a level, `cli-help heading`
  would tie with `heading[level=1]` on conditions, and a derived theme's `heading[level=1]` rule would reach help.
- **On the help screen, `doc` sits around everything**: `cli-help > doc > usage | heading | row`. The model writes
  `cli-help > row > doc`. The help screen is one document tree, and the formatter opens `doc` around the tree it is
  given.
- **The plain form's line after a bad answer is not inside `question`.** It stays a top-level error message, as today,
  and opens `msg[tag=error]` on the prompt's channel. A rule on `question > msg[tag=error]` styles the widget form only.
- **The log formatter opens each field under its own name**, and the default theme writes the mirrored rules
  (`colMessage` and `message`, `levelno` and `levelname`) twice.
- **Leaf rules of blocks that hold rendered content are written with `>`**: `heading > marker`, `task > marker`,
  `question > marker`, `admonition[kind=…] > title`. Written as descendant rules, they reach a nested notice, a list
  inside a heading, or a message in a task's pane.

What a user of Yuio could notice beyond the changes the spec describes:

- **A tag named like a highlighter token takes the token's colour.** Token rules are written without `hl` (`error`,
  `comment`, `str`, `punct`, `type`), as the scope model has them, and a rule reaches a scope of that name anywhere. So
  `<c error>` or `<c comment>` in a message, which draw in no colour today, draw in the token's colour.
- **Same look, different bytes, under the default theme.** Once `Widget.run` opens `widget`, text inside a widget that
  has no colour of its own (the stars of a secret input, help-screen messages, the footer fill) is written with the
  code for the default foreground, `\e[;39m`, where today it is written with a plain reset, `\e[m`. A metavar in the
  help menu gains the same code. Nothing looks different.
- **The test theme's look moves where no test records it.** `TestTheme` has colours named `flag`, `path` and `code`,
  and no rules for the things that now open those scopes. Under it, flags in usage lines and error messages and a
  config path turn cyan, traceback paths and unknown roles turn magenta, a wide footnote marker turns magenta, and
  the body of an error's "Help:" note loses its red. The default theme is unaffected.
- **A colour tag named `kbd` or `sep` inside the title of a help-bar action takes the bar's colours**, because it
  opens the same chain as the bar's own key label and separator. No title in Yuio has one.
- **Three test expectations change besides the help-bar test.** The feature plan's Definition of Done names only
  that one.
  - Two inline expectations in `test/test_string.py` go from `Color.FORE_MAGENTA` to the same colour with
    `bold=False`: under `TestTheme` a heading's marker now inherits the heading's bold, and the rule switches it
    off. It draws the same.
  - `test_write_text_colors` in `test/test_widget.py` goes from `" rrrrrrr"` to `" gggggg"` in Task 9.7: a
    colour no longer carries over from one write to the next, which is the write contract the feature plan pins.
- **Under the test theme, an io heading of level 7 or deeper loses its bold.** `TestTheme` names levels 1 to 6,
  since a bare `heading` rule would reach the traceback's heading. No test prints such a heading.

## Executing the unit plans

- Execute each unit plan with superpowers:subagent-driven-development, as its header says, in the order of the table
  above. Each has its own ledger and its own whole-branch review.
- Each unit plan has a companion file under [`notes/`](notes/) with the same name. It records the interfaces
  between that unit and the others, its record items, the entries it deletes, the decisions made while planning and
  the probes run to back them. The probes are evidence for the choices, not gates: each task's own steps are the
  gates. The probe scripts are kept in the planning worktree under `.superpowers/sdd/plan-probes/`, which is
  git-ignored and may be absent.
- When the last unit plan is done, the feature plan's "Definition of Done" is the checklist for the whole feature.
