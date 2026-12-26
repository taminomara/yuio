# Planning Notes: Unit 8, Command Line, App and Parsing

These notes record what the tasks of [`../08-command-line.md`](../08-command-line.md) rest on: the interfaces between units, the record items, the entries deleted, the decisions made while planning and the probes that back them. They were written against the tree at commit `2461a1d` and against the other unit plans. A probe result is evidence for a choice, not a gate; each task's own steps are the gates.

**Interfaces produced:**

- Chains, as unit 11's reference should show them:
  - Help screen: `cli-help > doc`, with `doc` around the whole screen (unit 7's `Formatter.format` opens it), then
    `usage`, `heading` (never a `level`) or `row` directly inside `doc`. Usage tokens are leaves of
    `hl[syntax=sh-usage]` inside each: `prog`, `punct`, `metavar`, `flag`, `str`; "Usage:" is the leaf `heading` in
    `usage`. In a row: `row > tail`, with the tail's labels at `tail > hl[syntax=sh-usage]` and its default value at
    `tail > code`; the option's documentation renders at `cli-help > doc > row > … > paragraph` (no second `doc`).
    **Departs from the scope model**, which has `cli-help > row > doc`: a selector such as `row > doc` or
    `cli-help > row` matches nothing, and `doc` rules reach the whole help screen.
  - Command-line error: `cli-error` › `echo` (leaf `marker`, `hl[syntax=sh-usage]`, leaf `error`),
    `msg[tag=failure]`, `msg[tag=error]`, `help` (leaf `heading`, `hl[syntax=sh-usage]`, `doc`, `tail`).
  - Parsing error: `echo` › leaf `marker`, `hl[syntax=text]` › `error`, leaf `error`; config path
    `hl[syntax=repr]` › `punct`.
- `yuio.string._InScope(msg, name, /, **attrs)`, private, not in `__all__`: renders `msg` with
  `ctx.str` inside `ctx.scope(name, **attrs)`. Tested by `test/test_string.py::TestInScope`. Unit 10 reuses it.
- `yuio.cli._as_message(msg, tag, /)` and `yuio.cli._UsageColors.read(ctx, /)`, both private.
- The option-hook contract (Task 8.4): `format_usage`, `format_metavar`, `format_alias_flags` read token colours as
  leaves of `hl[syntax=sh-usage]` opened inside the hook; `format_help_tail` opens `tail`; `format_default` opens
  `code`; `_format_metavar` is called with `hl[syntax=sh-usage]` open.
- `test/conftest.py`: `color_at(text, needle, nth=0) -> str` and `colored_ctx(theme=None) -> ReprContext`. Later units
  may reuse them.
- `DefaultTheme.rules` gains five: `"cli-error help": "green"` and `"cli-error help heading": "green"` (Task 8.3);
  `"cli-help heading": ["green", MARKER("")]`, `"cli-help tail": "dim"` and
  `"cli-error help tail": "primary_color dim"` (Task 8.4). No order dependence among them or against unit 7's heading
  rules. `TestTheme`'s second table gains one: `"cli-error help heading": "bold"` (Task 8.3).
- Task 8.5 writes this unit's changelog entry and two "Migrating to 3.0" rows: `msg/text:heading/section` →
  `cli-help heading`, `msg/text:heading/note` → `cli-error help heading`, `msg/text:error/note` → `cli-error help`,
  `msg/text:help/tail` → `cli-help tail` and `cli-error help tail`, decoration `heading/section` → `MARKER` on
  `cli-help heading`; and option hooks reading `hl/…:sh-usage` → leaves under `hl[syntax=sh-usage]`. The hooks'
  docstrings say nothing about colours today; unit 11 may add it to the reference.

**Interfaces consumed:**

- Unit 5: `highlight(code, ctx, /, *, syntax)` opens `hl[syntax=…]`, so cli.py:3410-3414 already passes `self.ctx`.
  Default rules `hl` ("primary_color"), `hl[syntax=sh-usage] metavar` ("bold") and `hl[syntax=sh-usage] value`
  ("normal"), and token rules with no `hl` part: `punct`, `error`, `prog`, `str`, `type` and the rest. A bare token rule
  reaches any scope or leaf of that name, so `echo error` takes `error`'s bold red without a rule of this unit's. `flag`
  is a colour name, so its leaf takes the implicit rule. The `hl/…` and `msg/text:code` entries read by cli.py, app.py
  and parse.py are still in `DefaultTheme`.
- Unit 6: `ctx.str`/`hl`/`repr` lay the open scope's colour under their result (for an unhighlighted `ctx.hl`, that is
  the whole colour of the text, which is why Task 8.3 renders the note's tail before `help` opens);
  `WithBaseColor(base_color=…)` opens names and takes a path as a tint during the bridge; `JoinStr` and `Or` take
  `color: str | Color | None = "code"` and open it around what they render; `colorize` with `%` arguments; `Hl` renders
  `%` arguments after highlighting, so the offending argument in the command-line echo opens `error` directly in `echo`
  (inside `hl[syntax=sh-usage]` the same bare rule applies). The 14 flag tags read `<c flag>`, and the 2 metavar tags
  are gone. Description nodes open `hl[syntax=sh-usage]` themselves and read `metavar`, `value`, `punct` there; this
  unit's callers open it as well, which nests harmlessly.
- Unit 7 (from unit 7's plan): `Formatter.format` opens `doc` around the whole tree;
  `paragraph` per paragraph; `_format_Text` draws in the open scope's colour; `_format_Raw` lays `ctx.get(COLOR)`
  under; `_with_indent(color: str | None, s, /, *, continue_with_spaces=True)` reads `color` with
  `self.ctx.get_color` (a leaf name, or a path during the bridge; `None` colours nothing); `_with_color`,
  `_text_color` and `_format_inline`'s colour argument are gone. cli.py:3362 and :3376 are tints:
  `self.ctx.scopes(self.ctx.get_color("msg/text:paragraph"))` and the same for `msg/text:heading/section`; Task 8.4
  replaces both. `DefaultTheme.rules`: `marker`, `heading`, `heading[level=1]` (accent colour and `MARKER`),
  `heading > marker`; no role rules. A help heading reads its glyph's colour with `_with_indent("marker", …)` inside
  `heading`, so the leaf sits directly under `heading`, as `heading > marker` needs. `TestTheme`'s colour rules are scoped under `doc`: `doc marker: magenta`,
  `doc heading: bold`, `doc heading > marker: Color(bold=False)`, `doc break: magenta`.
- the follow-ups: `_SCOPED`, `_is_scoped`, `make_dummy(theme=…)`, the fixture at test_cli.py:1739-1745 building its theme before the
  context, `TestTheme.rules = _merge_rules(_slot_rules(...), {...})`. `scripts/capture_theme_record` is append-only:
  with new `EXTRAS` rows and no argument it adds only the new entries, passing each row's expression whole to today's
  `Theme.get_color`, and stores with each extra the keys its baseline was read from. `--check`, also run by
  `poe test`, recomputes an extra until any of those keys is gone, and skips it after (the rule as unit 4's follow-ups
  now write it).

**Record:** `_SCOPED` items, all whole ids: `colors:msg/text:heading/section`, `colors:msg/text:heading/note`,
`colors:msg/text:error/note`, `colors:msg/text:help/tail`, `unicode+ascii:heading/section`,
`extra:echo-prompt-is-muted`, `extra:echo-underline-is-error`, `extra:error-help-tail-is-dim`. They select 8 entries:
5 in today's record (counted with a script over `test/theme_record.json`) and the 3 extras Task 8.1 adds. Extras, as
(chain, path giving today's value): (`cli-error echo marker`, `msg/text:code/sh-usage hl/punct:sh-usage`),
(`echo error`, `msg/text:code/text hl/error:text`), (`cli-error help tail hl[syntax=sh-usage]`,
`msg/text:help/tail msg/text:code/sh-usage`). `TestThemeRecord`'s extras set and count grow by 3.

**Path entries deleted:** from `DefaultTheme.colors`: `msg/text:code`, `msg/text:heading/section`,
`msg/text:heading/note`, `msg/text:error/note`, `msg/text:help/tail`, and whichever of `hl/punct`, `hl/flag`,
`hl/prog`, `hl/str`, `hl/error`, `hl/metavar:sh-usage`, `hl/value:sh-usage` units 5 and 6 left. From both decoration
tables: `heading/section`. From `TestTheme`: none. Established by the grep in Task 8.5, Step 2, whose expected output
lists every hit left after units 5 to 8 and why none reads `DefaultTheme`: the entries themselves and the theme
docstring, record ids and a key-absence list in `test_theme.py`, the follow-ups' `is_readable` cases, and two guidance lines. On
today's tree its other hits are all in modules units 5 to 8 move (hl.py, string.py, desc.py, cli.py, app.py, parse.py)
and in test themes units 5, 6 and 8 convert to rules.

**For unit 10.** After this unit, `yuio/cli.py`, `yuio/app.py` and `yuio/parse.py` read `msg/…` paths in one place
only:

- `yuio/cli.py::_as_message(msg, tag, /)`, whose body is
  `return yuio.string._InScope(yuio.string.WithBaseColor(msg, base_color=f"msg/text:{tag}"), "msg", tag=tag)`. It
  replaces today's three wrappers in `ArgumentError.to_colorable`: `"msg/text:error"` at :519-522 and
  `"msg/text:failure"` at :557-560 and :564-567. When unit 10 adds the `msg[tag=…]` rules, it deletes the
  `WithBaseColor` wrapper and keeps `return yuio.string._InScope(msg, "msg", tag=tag)`. The path is an f-string, so a
  grep for `msg/text:error` does not find it. Leaving it is harmless (the rule and the tint give the same colour) until
  unit 11.
- No other reader is left. Task 8.4 removes cli.py's reads of `msg/text:heading/section`, `msg/text:heading/note`,
  `msg/text:error/note`, `msg/text:help/tail`, `msg/decoration:heading/section` (all of which fall back to
  `msg/text:heading`, `msg/text:error` or `msg/decoration` / `msg/decoration:heading` today), and every
  `msg/text:code/…`. `yuio/app.py` reads none, and Task 8.2 removes parse.py's `msg/text:code/text` and
  `msg/text:code/repr`. So `msg/text:heading`, `msg/decoration` and `msg/decoration:heading` are read only by
  `yuio.io` once this unit is done.

The `msg[tag=…]` scopes this unit opens, all through `_as_message`, all inside `cli-error`:

- `cli-error msg[tag=error]`: the message of an error that has a location heading.
- `cli-error msg[tag=failure]`: the location heading ("Error in flag `--x`, in `<int>`:").
- `cli-error msg[tag=failure] msg[tag=error]`: the message of an error without a location heading.

Unit 10's rules `msg[tag=error]` = `error_color` and `msg[tag=failure]` = `heading_color error_color` reproduce all
three: the nested case inherits failure's bold under error's red, as today's `failure | error`. No `marker` is drawn in
these scopes, and the "Help:" note (`cli-error help`) and the echo (`cli-error echo`) are outside them.

**Decisions made:**

- Help headings open `heading` with no `level`, for section titles and for headings inside a command's description.
  This matches the record (`cli-help heading`) and today ("help headings lose their level"). Rejected: `heading[level=N]`
  with `cli-help heading` written after `heading[level=1]` and cancelling its marker; it ties on conditions, so a
  derived theme's `heading[level=1]` would win in help. Departs from the scope model's `cli-help › heading[level]`.
- "Usage:" is the leaf `heading` under `usage`, not a scope of its own; today it reads the same path as section
  headings.
- `format_help_tail` opens `tail` itself (a component opens its own scope). The labels read `tail hl[syntax=sh-usage]`,
  which reproduces today's "tail over code" base; the default value renders in `tail code`, outside that `hl`, so a
  rule for a usage token does not reach the tokens of a repr.
- The tail inside the "Help:" note gets its own rule, `"cli-error help tail": "primary_color dim"`, and an extra. The
  foreground is there because `help` is green and the default value (`cli-error help tail code`) has none of its own.
  Rejected: one general `tail` rule, which would be shorter but departs from "the chain is the selector", and would
  need the foreground anyway.
- In Task 8.3 the note renders its option help (and so the tail) before it opens `help`; Task 8.4 moves that call
  inside `help` once the tail opens its own scopes. Rejected: keeping the call inside `help` in Task 8.3, which turns
  the default value green until Task 8.4.
- The echo's prompt is the leaf `marker`; its underline is the leaf `error` directly in `echo` (like `frame error` for
  traceback carets); the offending span stays the `error` token in `hl[syntax=…]`. No rule is added: unit 7's `marker`
  and unit 5's bare `error` already give today's colours. Rejected: an `echo > error` rule, which changed nothing
  under `DefaultTheme`. The parsing error's echo opens the same `echo`, with `hl[syntax=text]`; the model lists `echo`
  only under `cli-error`.
- `Or(…)` in cli.py takes `color="flag"`, the body unit 6 gave the flag tags; `JoinStr(…)` of missing positionals
  takes `color=None`, because its items are description nodes that open `hl[syntax=sh-usage]` themselves and the
  default `"code"` is magenta under `TestTheme`.
- The location heading, and a message without one, open `msg[tag=failure]`; the model lists only `msg[tag=error]`
  under `cli-error`, but today's colours need failure there.
- Inside `msg[tag=…]`, `ArgumentError.to_colorable` keeps `WithBaseColor(…, base_color=f"msg/text:{tag}")` as a tint
  until message rules exist, gathered in one helper, `_as_message`, so unit 10 changes one line. Rejected: adding
  `msg[tag=error]` and `msg[tag=failure]` rules here and moving `colors:msg/text:error` and `colors:msg/text:failure`
  into this unit; that takes two ids from unit 10 and changes the parent colour unit 9 computes
  `widget question msg[tag=error]` against.
- `_InScope` lives in `yuio/string.py` (settled while planning), because unit 10 needs it and `yuio/io.py` cannot import
  `yuio/cli.py`.
- `_format_InheritedOpts` keeps `get_color("secondary_color")`: a colour name read as a leaf. The model has no scope
  for that note.
- Option hooks keep `with_base_color(base)` on what they return, with `base` read in the container, so an override that
  returns uncoloured text still draws in the usage colour.
- `TestTheme` gains one colour rule, `"cli-error help heading": "bold"`: the "Help:" label sits outside `doc`, so
  unit 7's `doc heading` does not reach it, and today it is bold. Help headings and "Usage:" sit inside
  `cli-help doc` and stay bold through `doc heading`; the echo prompt stays uncoloured, because `doc marker` does not
  reach `echo`. Two things move in output no test records: flags in usage, rows and errors draw cyan (`flag` is a
  `TestTheme` colour; today `hl/flag:sh-usage` is undefined there), and the "Help:" note's body loses red (today
  `msg/text:error/note` falls back to `msg/text:error`). A rule `cli-error help: red` would also turn the label and
  signature red, and a foreground cannot be cancelled. `test_cli.py`, `test_app.py` and `test_parse.py` compare text
  only, so their screens do not move.

**Open questions:**

1. Unit 10 deletes the `WithBaseColor` in `yuio/cli.py::_as_message` when it adds the `msg[tag=…]` rules; see
   "For unit 10". Settled while planning; kept here so unit 10 sees it.
2. Unit 10's `_SCOPED` must list `colors:msg/text:{tag}` as whole ids; the prefix `colors:msg/text:` would also select
   unit 7's and this unit's entries.
3. `help_screen` on 3.10 had little room after the engine (median 100.79 ms against a top of 101.43 ms). This unit adds
   about nine scope opens per option and removes about five path lookups per option. If units 5 to 7 used the room, this
   unit may exceed the band; the hint in Task 8.5, Step 7 says what to look at first.

**Verified by running:**

The probes are kept under the scratch directory, as
`.superpowers/sdd/plan-probes/p8/probe_rules.py`,
`.superpowers/sdd/plan-probes/p8/probe_testtheme.py`,
`.superpowers/sdd/plan-probes/p8/test_char.py`,
`.superpowers/sdd/plan-probes/p8/probe_focus.py`,
`.superpowers/sdd/plan-probes/p8/probe_desc.py`,
`.superpowers/sdd/plan-probes/p8/probe_states.py` and
`.superpowers/sdd/plan-probes/p8/count_moved.py`.

- **The note's default value** (review r2, finding 1). The reviewer's `probe_u8_rules.py` reproduces it on today's
  tree: with `"cli-error help tail": "dim"` the note's default value draws `\x1b[;32;1;2m` after Task 8.4 and after Task
  8.3 (tail rendered inside `help`), where today draws `\x1b[;39;1;2m`. Their `probe_u8_fix.py`, with
  `"primary_color dim"`, gives `\x1b[;39;1;2m` after Task 8.4.
- `probe_states.py` walks the state after Tasks 8.2, 8.3 and 8.4 on all 7 terminal kinds. It composes, from engine
  reads and today's path lookups, the colours the code at that state draws for 30 of `TestDefaultColors`' cells: the
  help screen's headings, usage tokens, row flag, tail labels, alias and default value; the echo's prompt, offending
  argument and underline; the location heading, its flag, the message and a backtick span in it; the note's label,
  flag, separator, body, tail labels, alias and default value; the source echo and the config path. It uses unit 5's
  bare token rules, unit 7's rules with `heading > marker`, and this unit's final rules, with Task 8.3 rendering the
  tail before `help`. Result: 0 mismatches after each of the three tasks. With `"cli-error help tail": "dim"` instead,
  the note's default value is `\x1b[;32;1;2m`. `extra:error-help-tail-is-dim` holds on all 7 kinds.
- `probe_rules.py`, re-run with unit 5's bare token rules (`punct`, `error`, `prog`, `str`), unit 7's `marker`,
  `heading`, `heading[level=1]` and `heading > marker`, and this unit's final rules (no `echo > error`;
  `cli-error help tail` as `"primary_color dim"`), plus, for the message scopes only, unit 10's `msg[tag=…]` rules:
  31 chains and leaves on all 7 terminal kinds, 0 mismatches against today's path lookups. This includes the three
  extras' chains and `cli-help doc heading`. `MARKER` there is `""` on Unicode and ASCII; with `level=1` it is also
  `""`, but only because of rule order. Without any rule of this unit's, `echo error` already gives today's bold red.
- `probe_testtheme.py`, re-run with `TestTheme` plus unit 7's `doc marker`, `doc heading`, `doc heading > marker` and
  `doc break`, with and without this unit's `cli-error help heading: bold`, compared by drawn escape code: with the rule,
  equal everywhere except `flag` under `hl[syntax=sh-usage]` (cyan for none) and `cli-error help` with its
  `doc paragraph` (none for red). Help headings at `cli-help doc heading` and "Usage:" are bold as today; the echo
  `marker` is uncoloured as today. The `msg[tag=…]` chains read no colour in the probe, which opens no tint; in real
  rendering `_as_message` lays today's `msg/text:{tag}` there.
- `test_char.py`, a copy of Task 8.1's tests: 47 cases pass on today's tree. Today an override of `format_metavar` that
  returns uncoloured `" <n>"` draws in the usage base (`ColorValue 9`), not the flag's cyan before it, which
  `test_an_uncolored_metavar_override_takes_the_usage_color` relies on.
- `probe_focus.py`: `_EchoTheme`, `_ErrorTheme` and `_HelpTheme` can be defined; today's renderers draw `\x1b[m` under
  them, so the focused tests fail first; the hand-opened chains give the asserted colours; a bare theme's
  `get_color("msg/text:error")` is `Color.NONE`, so the message tints hide no rule.
- `probe_desc.py`: in "In `$.x, key of element #'foo'`:" the description is `<Color bold=True>` (code span only) while
  the key names are bold `ColorValue 9`.
- `count_moved.py`: 5 of the 8 ids are in today's record; the 3 extras are new.
- `ColorizedString.percent_format(…, ctx)` is at cli.py:3414 and parse.py:6093.
- Grep of `yuio/config.py`, `yuio/complete.py`, `yuio/json_schema.py`, `yuio/git.py`, `yuio/exec.py`, `yuio/dbg.py`: no
  direct lookups. `config.py` has 7 `<c path>` tags and `JoinStr(…, color="path")` at :1939; `complete.py` has 24
  `<c note>` and 19 `<c path>` tags. All are colour names, which unit 6's `colorize` opens as scopes; nothing for this
  unit.
- Grep of `test/`: no test compares the colours of help screens, command-line errors or parsing errors; `test_app.py`
  reads `RcCompare(…).screen`, and `test_cli.py` and `test_parse.py` compare `str()`.
