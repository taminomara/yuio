# Planning Notes: Unit 10, Messages, Logging and Tasks

These notes record what the tasks of [`../10-messages-logging-tasks.md`](../10-messages-logging-tasks.md) rest on: the interfaces between units, the record items, the entries deleted, the decisions made while planning and the probes that back them. They were written against the tree at commit `2461a1d` and against the other unit plans. A probe result is evidence for a choice, not a gate; each task's own steps are the gates.

**Interfaces produced:**
- `MessageChannelBase._get_indent(self, ctx, /) -> tuple[AnyString, AnyString]`: only the channel's prefix, read before
  the message's scope opens; `("", "")` by default. Changed protected hook (changelog, guidance).
- `MessageChannelBase._raw_in_scope(self, msg, scope: tuple[str, dict[str, str | int]] | None, /, *, exc_info=None,
  add_newline=False, wrap=False) -> None`, which returns at once on a disabled channel;
  `_with_marker(ctx, indent, continuation_indent)`;
  `_QuestionBlock(msg, args, needs_colon, details, hint, default_description)` with `render`, `default_text`,
  `answered`; `_LogFields(data, ctx)`. All private. The body renders through unit 8's `yuio.string._InScope`, which
  needs nothing new.
- `yuio.cli._as_message(msg, tag, /)` returns `yuio.string._InScope(msg, "msg", tag=tag)`.
- `_LogTaskChannel.make_repr_context()` returns a context at `task pane`; `_raw_in_scope` lays the channel's own colour under
  the finished message.
- Chains: `msg[tag]`, `heading[level]`, `question` with `details`, `hint`, `default`, `answer` and `marker`,
  `log[level] field[name]`, `task pane` with `marker`, `task more`. No public name is added; `raw(tag=)`, `heading`,
  `ask`, `wait_for_user`, `Formatter` and a `LogTask`'s pane change behaviour for themes that set paths.
- After this unit, no `msg/…`, `menu/…`, `task…` or `log/…` colour entry and no `heading/{level}`, `question` or
  `task/log` decoration key is left in either theme.

**Interfaces consumed:** as listed in the unit's opening, taken from the final parts 4, 7, 8 and 9. Also from unit 6:
`ReprContext.str` and `convert` lay the open scope's colour under their result, `WithBaseColor` and
`colorize(default_color=)` take a `Color` and apply it as a tint, `_unwrap_base_color(x, ctx)` opens a `WithBaseColor`'s
spec through `_color_scope` for number formats, and a hint renders its tokens under `hl[syntax=sh-usage]`. From unit 7:
the heading glyph's rule is `heading > marker` (it was `heading marker` until unit 7's review). From unit 5: `io.py:3162`
and `io.py:5124` call `highlight(tb, ctx, syntax=...)`. From the follow-ups: `test_scoped_entries_look_as_recorded` counts moved
entries once, not doubled; `<extras>` in the record test counts extras; the record script stores with each extra the
keys it was computed from, and `--check` stops recomputing the extra once one of them is gone.

**Record:** `_SCOPED` items, 20 in all, selecting 55 entries: 48 in today's record and the 7 new extras.
- Task 10.1 (11 entries): `colors:msg/text:info`, `colors:msg/text:warning`, `colors:msg/text:error`,
  `colors:msg/text:success`, `colors:msg/text:failure`, `colors:msg/text:question`, `unicode+ascii:question`,
  `extra:marker-ignores-message-color`, `extra:success-marker-ignores-message-color`,
  `extra:failure-marker-ignores-message-color`, `extra:question-marker-ignores-question-color`.
- Task 10.2 (4): `colors:msg/text/details:question`, `colors:menu/text/details:question`,
  `extra:question-default-is-code`, `extra:question-answer-is-code`.
- Task 10.3 (4): `colors:task/log`, `unicode+ascii:task/log`, `extra:pane-marker-is-pane-color`,
  `extra:hidden-tasks-row-is-task-color`.
- Task 10.4 (36): `colors:log/`.
- Extras, as `(id, chain, expression)`: `success-marker-ignores-message-color`, `msg[tag=success] marker`,
  `msg/decoration:success`; `failure-marker-ignores-message-color`, `msg[tag=failure] marker`, `msg/decoration:failure`;
  `question-marker-ignores-question-color`, `question marker`, `msg/decoration:question` (10.1);
  `question-default-is-code`, `question default`, `msg/text:question code`; `question-answer-is-code`,
  `question answer`, `msg/text:question code` (10.2); `pane-marker-is-pane-color`, `task pane marker`, `task/log`;
  `hidden-tasks-row-is-task-color`, `task more`, `task/hole` (10.3). Each id carries the `extra:` prefix; the record
  test's `<extras>` rises by 3, 2 and 2.

**Path entries deleted:**
- `DefaultTheme.colors`: `msg/decoration`, `msg/decoration:heading`, `msg/text:heading`, `msg/text:heading/1`,
  `msg/text:info`, `msg/text:warning`, `msg/text:success`, `msg/text:failure` (10.1); `msg/text:question`,
  `msg/text/details:question`, `msg/text:error`, `menu/text`, `menu/text:question`, `menu/text/details:question`,
  `menu/text:question/error` (10.2); `task`, `task/log` (10.3); the 36 `log/…` entries (10.4).
- Decoration keys, both tables: `heading/1`-`heading/6`, `question` (10.1); `task/log` (10.3).
- `TestTheme.colors`: `msg/decoration`, `msg/text:heading`, `msg/text:info`, `msg/text:warning`, `msg/text:success`,
  `msg/text:failure` (10.1); `msg/text:question`, `msg/text:error`, `msg/text/details:question`, `menu/text:question`,
  `menu/text:question/error`, `menu/text/details:question` (10.2).
- Established by the `git grep` in each task's deletion step, over the Python files of `yuio` and `test`, `examples`
  and `docs/source`, with patterns that match readers and not the places that open a scope of the same name; each step
  lists its expected hits. `cli.py::_as_message` is named as well: a grep for the literal `msg/text:error` misses its
  f-string, though Task 10.1's pattern `msg/(text|decoration)` matches it. Task 10.4 Step 6 then checks all of `yuio/`.

**Decisions made:**
- `_get_indent(ctx)` returns only the channel's prefix, read at the channel's scopes; `raw` appends the message's
  marker. Rejected: calling it inside the message's scope to return the whole indent, because the `LogTask` channel
  could then not read the pane's marker, which lives on an enclosing scope. Accepted while planning.
- The body renders through `yuio.string._InScope` inside `Wrap`, not inside an outer `with ctx.scope(...)`, to keep
  wrapped bytes (review focus 1). Accepted.
- `_raw_in_scope` lays the colour of the channel's own scopes under the finished message, which replaces `io.py:4526` (line
  ends, the trailing newline and the traceback take `task/log` today). Refines the feature plan; accepted.
- The pane's glyph is coloured with the `marker` leaf (scope model rule 4). With unit 9's rules written with `>`, the
  pane rule and the `marker` rule give today's colour, so no rule of its own is needed; an extra pins it.
- The hidden-tasks row is `task more`, one colour for `"+N more"`. Rejected: a bare `more` rule, which would recolour
  the `more` token of reprs (`string.py:2831`), and a new name. Accepted.
- The log formatter opens each field's own name, and the default theme writes the mirrored rules twice. Accepted.
- A log field's value is placed under the field's colour as a `WithBaseColor` with a `Color`, not rendered inside
  `field[…]` (Task 10.4 Step 3). Only `colMessage`'s arguments render inside their field.
- `TestTheme`'s io heading rules name levels 1 to 6 rather than a bare `heading`, which would reach tracebacks and the
  help menu (review focus 3). An io heading of level 7 or more draws unbolded under `TestTheme` only; no test uses one.
- **Departs from the scope model.** In the plain form, the line after a bad answer stays a top-level
  `channel.error(...)`, so its chain is `msg[tag=error]` at the prompt channel's root, not `question msg[tag=error]`
  as the model says and as the widget form opens. Inside `question` it would take `question > msg[tag=error]`'s `▲`
  marker and `regular` colour, which the plain form never drew. A theme rule on `question > msg[tag=error]` therefore
  styles the widget form only.
- `default` and `answer` are leaves with the rule `code`, not a `code` span inside them, so a theme's `question answer`
  rule wins without naming `code`. Two extras pin their look; they are chains the record lacks.
- `heading(..., tag=X)` prints as `raw(..., tag=X)`, as a tag replaces the heading today.
- Rules that must not reach nested content use `>`: `msg[tag=…] > marker`, `task > pane`, `task > more`, and
  `TestTheme`'s `msg > marker`, `heading > marker`.

**Open questions:**
1. `TestTheme` bolds io headings of levels 1 to 6 only (decision above). If the maintainer wants every level, the
   alternative is a container scope around io headings, which the scope model does not have. Recommend keeping it.

**For unit 11:**
- Task 10.4 Step 6's three greps show that nothing in `yuio/` outside `yuio/theme.py` reads a path after this unit;
  the only expected hits are `ReprContext.get_msg_decoration`'s two lines, which Task 11.1 deletes. Unit 11 checks
  again with its own patterns `C`, `K`, `P` and `N` (Task 11.1 Step 1 and Task 11.6 Step 5), which cover these three
  and also search `examples`, `docs` and `test`.
- After this unit these still read or set entries that are gone, outside `yuio/*.py`: `examples/theme.py`
  (`msg/text:heading/1`), `examples/docs/themes_message_decorations.py` (the `heading/1` and `info` decorations, which
  stop drawing after Task 10.1), `docs/source/cookbook/log_tasks.rst:75-84` (`task/log`), the AI guidance outside the
  lines this unit rewrites (`theming.md` as a whole, `io-output.md:238`, `io-tasks.md:205-222`, `widgets.md:70`), and
  the bridge and path tests in `test/test_theme.py` (among them `:878`, `ctx.get_color("msg/text:info")` on a
  duplicated theme) and `test/test_string.py:7279-7284`. In `yuio/`: the colour-path reference in `yuio/theme.py`'s
  module docstring (318-347, 419-427), `Theme.get_color`/`to_color`/`get_msg_decoration`, the dispatch in
  `ReprContext.get_color` and `RenderContext.get_color`, `ReprContext.to_color`/`get_msg_decoration`, and unit 6's
  `_color_scope`, which `_unwrap_base_color(x, ctx)` and `colorize` use.
- The reference's example of a log field should read: an argument of a log message is under
  `log[level=…] field[name=colMessage] hl[syntax=repr]`; every other field is coloured with its
  `log[level=…] field[name=…]` colour but renders at `log[level=…]` under a tint, so a rule such as
  `log field[name=args] hl type` reaches nothing.
- The extras whose stored keys this unit deletes are no longer recomputed by `--check` from then on.

**Verified by running:** the probes are in
`.superpowers/sdd/plan-probes/p10/`, run from the
repository root at `2461a1d`.
- `real_rules_probe.py`: `DefaultTheme` with the real rules of units 5, 7, 8 and 9 as their final parts write them
  (unit 7's glyph rule as `heading > marker`), plus this unit's, against a copy of the record holding the seven extras:
  all 55 entries match on 7 terminal kinds, Unicode and ASCII, with `_drawn` on both sides; unit 9's 15 neighbouring
  entries (the widget question's text, error line and markers, the task heading and marker, `msg/decoration`, the
  heading entries) still match. Nested chains keep today's colour: a Markdown bullet in a pane message is muted and
  dim, a level-1 heading's marker in a pane bold magenta and dim, a bullet in a success message muted and bold, a
  bullet in a document inside a heading (unit 7's new extra chain) muted and bold, a repr's `more` in a running task
  bold `ColorValue 9`, and `cli-error msg[tag=failure] msg[tag=error]` bold red.
- `real_testtheme_probe.py`: `TestTheme` with the real second-table rules of units 7, 8 and 9 (unit 7's bold-off rule
  read as `doc heading > marker`; the result is the same as `doc heading marker`) plus this unit's reproduces
  `TestTheme().get_color` for every tag's text and marker, `question`, its marker, details, default and answer, the
  widget question, its details and error line, `heading[level=1]` and `[level=3]` with the marker,
  `traceback heading`, `widget help-menu heading`, `task pane`, its marker, `task more`, and the nested `cli-error`
  messages: 0 mismatches. With a bare `heading: bold` instead of the per-level rules and `test_hl.py`'s
  `traceback heading: red`, the traceback heading becomes `<Color fore=<RED> bold=True>` (its goldens record
  `<Color fore=<RED>>`) and the help menu's heading bold.
- `step6_greps.sh`, under bash and zsh on today's tree: pattern 1 finds every path reader in `yuio/*.py` outside
  `theme.py` (2 in `app.py`, 49 in `cli.py`, 4 in `desc.py`, 29 in `doc.py`, 14 in `hl.py`, 24 in `io.py`, 11 in
  `parse.py`, 1 in `rst.py`, 3 in `string.py`, 91 in `widget.py`), each a reader or a docstring its unit rewrites, with
  no false positive; it matches `default_color=f"log:{level}"` and `base_color=f"log/{k}:{level}"` and not
  `rc.get_color("task more")`, `ctx.get_color("marker")`, `scope("task", status=s)` or `msg: str`. Patterns 2 and 3 find
  only readers that units 6 to 10 move, plus `ReprContext.get_msg_decoration`'s two lines. The narrowed deletion greps
  of Tasks 10.1, 10.3 and 10.4, run today, list only readers, the examples' own settings, the bridge tests and
  `docs/source/cookbook/log_tasks.rst`.
- `wrap_probe.py`: a wrapped message with a marker today ends each line with `Color.NONE`, then continuation spaces in
  no colour, then the body's colour; a message with no marker repeats its colour after each line end.
- `add_extras.py` on a copy of the record: the seven extras' baselines are `fore '2'` for the three marker extras and
  `task more`, `fore '2' dim` for `task pane marker`, `fore 9 bold` for `question default` and `question answer`.
- `tag_probe.py`: `msg` opens with `tag` values `error/fatal`, `My Tag`, `a b]`, `Level 15` and takes the bare `msg`
  rule; `deploy:x` is a testable value; 300 fields under `log[level=info]` keep 256 children. Today, unpinned on 3.15:
  `info()` 93 µs a message, `Formatter.format` 90 µs a record.
- `count_items.py`: per task 11, 4, 4 and 36 entries with the extras written in, 55 in all; 48 in today's record; every
  item selects at least one entry, and `colors:log/` selects only the 36 `log/` entries.
- Escape codes used in the tests: `FORE_GREEN` is `\x1b[;32m`, `FORE_MAGENTA` `\x1b[;35m`, `FORE_RED` `\x1b[;31m`,
  `FORE_BLUE` `\x1b[;34m`, `STYLE_BOLD` `\x1b[;1m`; `as_code` ends a line that does not end in `Color.NONE` with
  `\x1b[m`.
