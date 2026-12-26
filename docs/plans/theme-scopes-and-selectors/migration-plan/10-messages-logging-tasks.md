# Theme Scopes and Selectors, Unit 10, Messages, Logging and Tasks: Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Move `yuio.io` onto scopes: one `msg[tag=…]` scope per message, one `question` scope for both forms of a question, `log[level=…]` and `field[name=…]` in the log formatter, and a task's log pane under `task pane`.

**Architecture:** The message pipeline opens the message's scope around its body and reads the marker there. Channels start their contexts at their own scopes, so the channel for a task's log starts inside `task` and `pane`. After this unit nothing in `yuio/` reads a colour path or a decoration key.

**Tech Stack:** Python 3.10 to 3.15 including the free-threaded 3.15t build; `typing-extensions` only at runtime; pytest with pytest-regressions and Sybil; pyright (strict), ty, pyrefly; ruff; poethepoet; tox; uv.

**Spec:** `docs/plans/theme-scopes-and-selectors/feature-implementation-plan.md` and `docs/plans/theme-scopes-and-selectors/feature-specification.md`, with the decision logs under `artifacts/`, the vocabulary in `artifacts/scope-model.md` and the record in `test/theme_record.json`. This is one of eight unit plans; [`00-overview.md`](00-overview.md) says how they fit together and where they depart from the feature plan.

**Planning notes:** [`notes/10-messages-logging-tasks.md`](notes/10-messages-logging-tasks.md) records the interfaces between this unit and the others, its record items, the entries it deletes, the decisions made while planning and the probes behind them.

## Global Constraints

The section "Global Constraints" of [`00-overview.md`](00-overview.md) binds every task of this plan. Read it before the first task, and hand it to every implementer and reviewer. Its "Record bookkeeping" table gives the value the two counts in `test/test_theme.py` must have after each task.

## Review Focus

Inputs and conditions in this unit's area that the spec implies and that are most likely to bite, each with the test that pins it.

1. A wrapped message with a marker keeps a plain `Color.NONE` at each line end and plain continuation spaces, because
   only the body renders inside the scope; opening the scope around `Wrap` would colour both and change the bytes.
   `TestMessageScopes.test_line_ends_and_the_continuation_indent_stay_plain`.
2. A tag a selector cannot test, such as `error/fatal` or `info/extra`, opens `msg` without error and takes the plain
   `msg` rule, not its prefix's. `TestMessageScopes.test_a_tag_no_selector_can_test_still_opens_msg`; for log levels,
   `TestLog.test_a_level_no_selector_can_test_takes_the_level_less_rules`.
3. `TestTheme`'s io heading rules must not reach a traceback's or the help menu's heading: a bare `heading: bold`
   changes `test/regression_data/test_hl/test_heading.txt` and the other traceback goldens. Pinned by the golden files
   and `TestHeadings`.

---

## Unit 10: Messages, logging and tasks

This unit moves `yuio/io.py` onto scopes. A message opens `msg[tag=…]`, `heading` opens `heading[level=…]`, both forms
of a question open `question`, the log formatter opens `log[level=…]` and `field[name=…]`, and the channel for a task's
log starts its contexts inside `task pane`. It starts from what units 8 and 9 leave:

- `yuio/io.py`: `_question_widget(block)` returns `Text(block, scope="question")`; `_error_widget(error)` wraps
  `Text(WithBaseColor(error, base_color="menu/text:question/error"), scope="")` in `_ScopedWidget`s for `msg[tag=error]`
  and `question`. Still unchanged: `msg/text:{tag}` and `msg/decoration:{tag}` in `raw` and `_get_indent`, the
  `question` and `heading/{level}` decoration keys, `msg/text:question` (:1928, :2291), `menu/text:question` (:1949,
  :2297), `_details_str` with `menu/text/details:question` (:1953) and `msg/text/details:question` (:2004), the
  `task/log` reads (:4509, :4512, :4526), `task/hole` and `task/hole/num` (:4952-4953), `log/{field}:{level}` and
  `log:{level}` (:5104, :5110).
- `yuio/cli.py::_as_message(msg, tag, /)` returns `yuio.string._InScope(yuio.string.WithBaseColor(msg,
  base_color=f"msg/text:{tag}"), "msg", tag=tag)`: the last `msg/…` reader outside `yuio/io.py`. It opens
  `cli-error msg[tag=error]`, `cli-error msg[tag=failure]` and `cli-error msg[tag=failure] msg[tag=error]`.
- `yuio.string._InScope(msg, name, /, **attrs)` renders `ctx.str(msg)` inside `ctx.scope(name, **attrs)` (unit 8).
- `DefaultTheme.rules` has `marker`, `heading`, `heading[level=1]` with its `MARKER`, `heading > marker` (unit 7);
  `widget question: [heading_color, MARKER("> ")]`, `question > marker: regular secondary_color`,
  `question > msg[tag=error]` and its marker rule, and the `task` rules, all with `>` (unit 9). `task` is bold.
- `TestTheme`'s second table has `doc marker`, `doc heading`, a bold-off rule for a document heading's marker, `doc break` (unit 7),
  `cli-error help heading: bold` (unit 8), `widget question: blue`, `question > marker: magenta`,
  `question > msg[tag=error]: regular red` and its marker rule (unit 9); no `question`, message or io heading rule.
- Still in `DefaultTheme.colors`: `msg/decoration`, `msg/decoration:heading`, `msg/text:heading`,
  `msg/text:heading/1`, the five `msg/text:{tag}`, `msg/text:question`, `msg/text/details:question`, `menu/text`,
  `menu/text:question`, `menu/text/details:question`, `menu/text:question/error`, `task`, `task/log`, the 36 `log/…`;
  the decoration keys `heading/1`-`heading/6`, `question`, `task/log`. In `TestTheme.colors`: `msg/decoration`,
  `msg/text:heading`, the five `msg/text:{tag}`, `msg/text:question`, `msg/text/details:question`,
  `menu/text:question`, `menu/text:question/error`, `menu/text/details:question`.

`Task` opens `task[status=…]` itself, and the task tree opens nothing around it, so the printed task line
(`Task.set_status`, `io.py:4375`, which prints the widget with no tag) needs no change. No satellite module reads a path:
`exec.py`, `git.py`, `dbg.py`, `config.py` and `complete.py` only call message functions or pass colour names and tags
(audit 6.2). A rule that cancels an inherited bold while keeping other flags uses `yuio.color.Color(bold=False)`, written
`OFF` below; one that cancels every flag uses the colour name `regular`, as unit 9 does.

Extras go through the follow-ups' script: append the rows to `EXTRAS` and run `uv run --no-sync python scripts/capture_theme_record`
with no argument, which adds only the new entries and stores with each the keys of today's tables it was computed from.
Each task does this before it deletes any of those keys; `--check`, also run by `poe test`, stops recomputing an extra
once one of its stored keys is gone.

### Task 10.1: A message opens `msg[tag=…]`, a heading opens `heading[level=…]`, and the channel hook gives only the channel's prefix

**Files:**
- Modify: `yuio/io.py` (`raw` 1469-1510; `MessageChannelBase.heading` 3002-3020; `MessageChannelBase.raw` 3105-3166;
  `MessageChannelBase._get_indent` 3185-3206; `_ask` 1980-1987, 2009; `wait_for_user` 2311;
  `_LogTaskChannel._get_indent` 4503-4519; new `_with_marker`, `MessageChannelBase._raw_in_scope`)
- Modify: `yuio/cli.py` (`_as_message`)
- Modify: `yuio/theme.py` (`DefaultTheme.rules`; `DefaultTheme.colors` 3349-3354, 3361-3364; both decoration tables,
  `heading/1`-`heading/6` and `question`, 3171-3177 and 3250-3256)
- Modify: `test/conftest.py` (`TestTheme`), `scripts/capture_theme_record` (`EXTRAS`), `test/theme_record.json`,
  `examples/io_colored_output.py:91`, `CHANGELOG.md`, `yuio/ext/ai/_data/guidance/references/io-output.md` (43-46, 77-80,
  337-345, 436-437, 471), `yuio/ext/ai/_data/guidance/references/theming.md` (77-100)
- Test: `test/test_io.py` (new `TestMessageScopes`, `TestAnsweredQuestionScope`;
  `TestMessageChannel.test_get_indent_hook_can_add_prefix` 9490, `TestMessageChannel.test_channel_theme_colors_its_messages`
  9535), `test/test_theme.py` (`_SCOPED`, `TestDefaultLook`, `TestThemeRecord.test_every_theme_entry_is_recorded_once`
  668, `TestDecorations.test_get_msg_decoration` 370)

**Interfaces:**
- Consumes: `yuio.string._InScope(msg, name, /, **attrs)` (unit 8); `ReprContext.str` lays the open scope's colour under
  what it returns (unit 6); `highlight(code, ctx, /, *, syntax)` (unit 5); unit 7's `marker`, `heading`,
  `heading[level=1]`, `heading > marker` rules; unit 9's `question > marker`; `_SCOPED`, `_drawn`, `_slot_rules`,
  `_merge_rules`, the record script (the follow-ups).
- Produces:
  - `MessageChannelBase._get_indent(self, ctx: ReprContext, /) -> tuple[AnyString, AnyString]`: the prefix the
    channel puts before a message's first line and before each following line, read before the message's scope opens;
    `("", "")` by default. A protected hook, so its docstring and the changelog change.
  - `MessageChannelBase._raw_in_scope(self, msg: Colorable, scope: tuple[str, dict[str, str | int]] | None, /, *, exc_info=None,
    add_newline=False, wrap=False) -> None`: `raw` with the scope to open. It returns at once when
    `not self._is_enabled()`, as `raw` and `info` do today. `raw(msg, tag=t)` calls it with `("msg", {"tag": t})` when
    `t` is truthy, else `None`.
  - `_with_marker(ctx, indent, continuation_indent) -> tuple[AnyString, AnyString]`: appends the open scope's `MARKER`,
    in the colour of its `marker` leaf, to the first, and as many spaces as the marker is wide to the second.
  - `yuio.cli._as_message(msg, tag, /)` returns `yuio.string._InScope(msg, "msg", tag=tag)`.

- [ ] **Step 1: Write the failing tests**

```python
# test/test_io.py
class TestMessageScopes:
    @pytest.fixture
    def theme(self) -> yuio.theme.Theme:
        class Scoped(yuio.theme.Theme):
            rules = {
                "msg": yuio.color.Color.FORE_BLUE,
                "msg[tag=info]": yuio.color.Color.FORE_GREEN,
                "msg[tag=deploy]": [yuio.color.Color.FORE_RED, yuio.theme.MARKER("* ")],
                "msg[tag=deploy] marker": yuio.color.Color.FORE_MAGENTA,
                "heading[level=2]": [yuio.color.Color.STYLE_BOLD, yuio.theme.MARKER("## ")],
            }

        return Scoped()

    def test_a_message_has_the_color_of_its_tag(self, ostream: io.StringIO):
        yuio.io.info("hi")
        assert ostream.getvalue() == "\x1b[;32mhi\x1b[m\n"

    def test_a_marker_has_the_color_of_its_marker_leaf(self, ostream: io.StringIO):
        yuio.io.raw("go", tag="deploy", add_newline=True)
        assert ostream.getvalue() == "\x1b[;35m* \x1b[;31mgo\x1b[m\n"

    def test_line_ends_and_the_continuation_indent_stay_plain(
        self, ostream: io.StringIO
    ):
        yuio.io.raw(" ".join(["aaaa"] * 6), tag="deploy", wrap=True, add_newline=True)
        assert ostream.getvalue() == (
            "\x1b[;35m* \x1b[;31maaaa aaaa aaaa\x1b[m\n  \x1b[;31maaaa aaaa aaaa\x1b[m\n"
        )

    def test_a_tag_no_selector_can_test_still_opens_msg(self, ostream: io.StringIO):
        yuio.io.raw("x", tag="info/extra", add_newline=True)
        assert ostream.getvalue() == "\x1b[;34mx\x1b[m\n"

    def test_a_heading_opens_heading_with_its_level(self, ostream: io.StringIO):
        yuio.io.heading("Title", level=2)
        assert ostream.getvalue() == "\x1b[;1m## Title\x1b[m\n"

    def test_a_tag_given_to_heading_replaces_the_heading(self, ostream: io.StringIO):
        yuio.io.heading("Title", level=2, tag="info")
        assert ostream.getvalue() == "\x1b[;32mTitle\x1b[m\n"

    def test_a_traceback_stays_outside_the_message_scope(self, ostream: io.StringIO):
        try:
            raise RuntimeError("boom")
        except RuntimeError:
            yuio.io.error_with_tb("failed")
        first, _, rest = ostream.getvalue().partition("\n")
        assert first == "\x1b[;34mfailed\x1b[m"
        assert "boom" in rest
        assert "\x1b[;34m" not in rest


class TestAnsweredQuestionScope:
    @pytest.fixture
    def theme(self, theme: yuio.theme.Theme) -> yuio.theme.Theme:
        theme.add_rule("question", yuio.theme.MARKER("? "))
        return theme

    def test_the_record_of_an_answer_opens_question(
        self, io_mocker: IOMocker, ostream: io.StringIO
    ):
        io_mocker.text("yes")
        io_mocker.key(yuio.widget.Key.ENTER)
        with io_mocker.mock():
            yuio.io.ask("Hello?")
        assert "\x1b[;35m? \x1b[;34mHello? \x1b[;35myes\x1b[m\n" in ostream.getvalue()
```

In `TestMessageChannel`, `test_get_indent_hook_can_add_prefix` overrides `def _get_indent(self, ctx)` and returns
`prefix, prefix`; `test_channel_theme_colors_its_messages` declares `rules = {"msg[tag=info]":
yuio.color.Color.FORE_MAGENTA}` in place of its `colors` entry. In `test/test_theme.py`, append to `_SCOPED`:
`"colors:msg/text:info"`, `"colors:msg/text:warning"`, `"colors:msg/text:error"`, `"colors:msg/text:success"`,
`"colors:msg/text:failure"`, `"colors:msg/text:question"`, `"unicode+ascii:question"`,
`"extra:marker-ignores-message-color"`, `"extra:success-marker-ignores-message-color"`,
`"extra:failure-marker-ignores-message-color"`, `"extra:question-marker-ignores-question-color"`. These select 11 entries
once Step 3 has added the three new extras: raise the count in `test_scoped_entries_look_as_recorded` by 11. In
`test_every_theme_entry_is_recorded_once`, add the three ids to the expected extras and raise `<extras>` by 3.

- [ ] **Step 2: Run them to see them fail**

Run: `uv run pytest test/test_io.py -x -q -k "TestMessageScopes or TestAnsweredQuestionScope or test_get_indent_hook"`
Expected: FAIL: `info` draws in no colour, the marker is missing, and the hook is called with two arguments.

- [ ] **Step 3: Add the extras while their paths exist**

Append to `EXTRAS` in `scripts/capture_theme_record`:

```python
    ("extra:success-marker-ignores-message-color", "msg[tag=success] marker", "msg/decoration:success"),
    ("extra:failure-marker-ignores-message-color", "msg[tag=failure] marker", "msg/decoration:failure"),
    ("extra:question-marker-ignores-question-color", "question marker", "msg/decoration:question"),
```

Run: `uv run --no-sync python scripts/capture_theme_record`, then the same with `--check`.
Expected: the record gains exactly these three entries; the check reports no difference.

- [ ] **Step 4: Open the message's scope in `raw`**

`raw` and `heading` go through `_raw_in_scope`. The sites, with the chain each opens and what it reads:

| Site today | After |
| --- | --- |
| `raw` 3127-3130, `WithBaseColor(msg, base_color=msg/text:{tag})` | the body renders as `yuio.string._InScope(msg, "msg", tag=tag)`: inside `msg[tag=…]`, so `ctx.str` lays its colour under it |
| `_get_indent` 3201-3205, key `{tag}` coloured `msg/decoration:{tag}` | `_with_marker` inside the message's scope: `MARKER`, coloured `marker` |
| `heading` 3014-3015, tag `heading/{level}` | after `kwargs.setdefault("wrap", True)` and `kwargs.setdefault("add_newline", True)`, `_raw_in_scope(msg, ("heading", {"level": level}), **kwargs)`, so `exc_info=` and an explicit `wrap=False` still reach it; with `tag` in `kwargs` it calls `raw(msg, **kwargs)` instead, as a tag replaces the heading today |
| `raw` 3160-3164, the traceback | highlighted after the message's scope closes, at the channel's own scopes |
| `_ask` 1987, `channel.info(prompt, tag="question")` | `channel._raw_in_scope(prompt, ("question", {}), wrap=True, add_newline=True)` |
| `_ask` 2009, `wait_for_user` 2311, `_get_indent("question", ctx)` | `channel._get_indent(ctx)`, then `with ctx.scope("question"): _with_marker(ctx, …)` |
| `_LogTaskChannel._get_indent` 4503-4519 | new signature; returns the pane prefix it builds today from `task/log`, without the tag part (Task 10.3 moves it) |
| `cli.py::_as_message` | `return yuio.string._InScope(msg, "msg", tag=tag)`: the `WithBaseColor` with the f-string path `msg/text:{tag}` goes |

In `_raw_in_scope`, the order is: return if `not self._is_enabled()` (the answered question used to go through `info`, which
checks it, and now calls `_raw_in_scope` directly); make the context; take the channel's prefix with
`self._get_indent(ctx)`; open the scope, add the marker with `_with_marker`, close it; wrap `_InScope(msg, …)` in `Wrap` or `Indent` with the result; render with
`ctx.str`. Wrapping stays outside the scope, so the `Color.NONE` before each wrapped line end and the continuation
spaces stay uncoloured, as today. Rewrite the docstrings of `raw` (the `tag` parameter: the scope `msg[tag=…]`, its
`MARKER` coloured with the `marker` leaf, the characters a selector can test) and of `_get_indent`.

- [ ] **Step 5: Give both themes the rules and run the tests**

`DefaultTheme.rules` gains:

```python
"msg[tag=info]": "primary_color",
"msg[tag=warning]": "warning_color",
"msg[tag=error]": "error_color",
"msg[tag=success]": "heading_color success_color",
"msg[tag=failure]": "heading_color error_color",
# A message's marker ignores the message's bold; it keeps a pane's dim, so only bold goes.
"msg[tag=success] > marker": OFF,
"msg[tag=failure] > marker": OFF,
"question": ["heading_color", MARKER("> ")],
```

The bold-off rules exist because today's decoration colour ignores the message's colour, and only success and failure
carry a flag; the `marker` rule sets the foreground. `>` keeps them off markers nested deeper, such as list bullets in
`success(Md(...))`. `question` serves the plain form; the widget form's colour and marker sit on `widget question`, and
`question > marker` (unit 9) already gives the plain marker its colour, so neither is written again. A heading's glyph
is read with `heading[level=…]` open and the `marker` leaf directly inside it, which is the chain unit 7's
`heading > marker` matches; the record entries `colors:msg/decoration:heading` and `unicode+ascii:heading/1` are unit 7's.

`TestTheme`'s second table, in `_merge_rules(_slot_rules(yuio.theme.DefaultTheme.rules), {...})`, gains:

```python
"msg[tag=info]": "cyan",
"msg[tag=warning]": "yellow",
"msg[tag=error]": "red",
"msg[tag=success]": "green",
"msg[tag=failure]": "bold red",
"msg > marker": "magenta",
"msg[tag=failure] > marker": OFF,
"question": "blue",
**{f"heading[level={level}]": "bold" for level in range(1, 7)},
"heading > marker": ["magenta", OFF],
```

`_merge_rules` keeps `question`'s copied `MARKER("> ")` beside `"blue"`. The io heading rules name their levels because
a bare `heading: bold` reaches `traceback heading`, which `test/test_hl.py`'s fixture colours red and whose golden files
record `<Color fore=<RED>>`, and the help menu's `widget help-menu heading`, uncoloured today. Levels 1 to 6 are the ones
the decoration tables know; every io heading in the tests is level 1. Help-section headings carry no level, and document
headings are already bold under `doc heading`.

Run: `uv run pytest test/test_io.py test/test_theme.py test/test_cli.py test/test_hl.py -x -q`
Expected: PASS, including `TestHeadings` (the marker in magenta without bold), `TestDefaultLook`, and the command-line
error tests.

- [ ] **Step 6: Delete what nothing reads**

First make `examples/io_colored_output.py:91`, which reads `msg/decoration`,
`yuio.io.get_theme().resolve_color("secondary_color")`, and rewrite the comments at `test/test_io.py:3097-3098` to
`msg[tag=warning]` and `msg[tag=info]`.

Run: `git grep -nE 'msg/(text|decoration)|get_msg_decoration\(|_get_indent\("question"|"heading/' -- 'yuio/*.py' examples 'test/*.py' 'docs/source'`
The pattern names readers only, not the places that open `question` or `heading`, and the path spec leaves out the AI
guidance, which is prose. Expected, and nothing else:
- `yuio/theme.py`: the entries this step deletes; `msg/text:question`, `msg/text/details:question`, `msg/text:error` and
  `menu/text:question/error`'s value, which Task 10.2 deletes; the decoration getter and setters and the module
  docstring's path reference (unit 11).
- `yuio/io.py`: `msg/text:question` at :1928 and :2291, `msg/text/details:question` at :2004 (Task 10.2).
- `yuio/string.py`: `ReprContext.get_msg_decoration`, the bridge method unit 11 deletes.
- `test/conftest.py`: `TestTheme`'s `msg/text:question`, `msg/text:error`, `msg/text/details:question` and
  `menu/text:question/error`'s value (Task 10.2).
- `test/test_theme.py`, `test/test_string.py`: tests on themes of their own (the bridge, the decoration tables) and the
  record spot checks (unit 11).
- `examples/theme.py:28`, `examples/docs/themes_message_decorations.py:7,11`: settings of the examples' own themes,
  which unit 11 moves.

`msg/text:error` stays: `menu/text:question/error` names it.

Delete from `DefaultTheme.colors`: `msg/decoration`, `msg/decoration:heading`, `msg/text:heading`, `msg/text:heading/1`,
`msg/text:info`, `msg/text:warning`, `msg/text:success`, `msg/text:failure`. Delete `heading/1`-`heading/6` and
`question` from both decoration tables. Delete from `TestTheme.colors`: `msg/decoration`, `msg/text:heading`,
`msg/text:info`, `msg/text:warning`, `msg/text:success`, `msg/text:failure`. `TestDecorations.test_get_msg_decoration`
reads `heading/1`; give it a theme class of its own with one key.

- [ ] **Step 7: Changelog and guidance**

`CHANGELOG.md`, `## [Unreleased]`:

> 💥 Messages draw through theme rules. A message opens the scope `msg[tag=…]`, and `yuio.io.heading` opens
> `heading[level=…]`; the scope's colour is the text, and its `yuio.theme.MARKER`, drawn in the colour of the `marker`
> leaf, is the glyph before the first line. The paths `msg/text:{tag}` and `msg/decoration:{tag}` and the decoration
> keys `heading/{level}` and `question` are no longer read. A tag is an attribute value: one outside
> `[A-Za-z0-9_:-]+`, such as `error/fatal`, still opens its scope but no rule can test it, so it no longer takes the
> `error` look, and `raw(..., tag="heading/1")` no longer draws a heading. `MessageChannelBase._get_indent(ctx)` returns
> only the channel's own prefix; `raw` adds the message's marker after it.

Migration table: `changed | colors = {"msg/text:mytag": ...} with msg_decorations_unicode = {"mytag": "* "} |
rules = {"msg[tag=mytag]": [..., yuio.theme.MARKER("* ")]}; the marker's colour is "msg[tag=mytag] marker"`, and
`changed | MessageChannelBase._get_indent(tag, ctx) | _get_indent(ctx), returning the channel's prefix only`. In the
guidance, `io-output.md` 43-46, 77-80, 337-345, 436-437 and 471 and `theming.md` 77-100 describe `tag=` as selecting
paths and decoration keys and show the old hook signature; rewrite them to the scope, the rules and the new hook.

- [ ] **Step 8: Run the gates**

Run: `poe lint`, `poe type`, `poe test`
Expected: green; `git status --short test/regression_data` prints nothing.

- [ ] **Step 9: Commit**

```bash
git add yuio/io.py yuio/cli.py yuio/theme.py test/conftest.py test/test_io.py test/test_theme.py test/theme_record.json scripts/capture_theme_record examples/io_colored_output.py CHANGELOG.md yuio/ext/ai/_data/guidance/references/io-output.md yuio/ext/ai/_data/guidance/references/theming.md
git commit -m "Open a scope for each message and heading and read its marker from the theme"
```

### Task 10.2: Both forms of a question draw their parts inside `question`

**Files:**
- Modify: `yuio/io.py` (`_details_str` 1607-1614, removed; `_QuestionBlock` 1739-1829; `_error_widget` 1840-1846;
  `_ask` 1928-1929, 1946-1957, 1980-1985, 1992-2025; `wait_for_user` 2287-2320)
- Modify: `yuio/theme.py` (`DefaultTheme.rules`; `DefaultTheme.colors` 3357-3359, the `menu/text` entry and 3494-3496),
  `test/conftest.py` (`TestTheme`), `scripts/capture_theme_record`, `test/theme_record.json`, `CHANGELOG.md`
- Test: `test/test_io.py` (new `TestQuestionScopes`, `TestAnsweredQuestionScope`), `test/test_theme.py` (`_SCOPED`,
  what is left of `TestDecorations.test_question_widget_paths_have_defaults`, the record test)

**Interfaces:**
- Consumes: `_with_marker`, `_raw_in_scope` (Task 10.1); `Text(block, scope="question")` renders `block` with a context made
  at `widget question`, and `_error_widget`'s form (unit 9); a hint renders its own colours under `hl[syntax=sh-usage]`
  (unit 6).
- Produces: `_QuestionBlock(msg: str, args: tuple[Any, ...], needs_colon: bool, details: str | None, hint: Desc | None,
  default_description: str | None)`, drawn with `question` open, with `render(ctx, width, indent, continuation_indent)`,
  `default_text(ctx) -> ColorizedString | None` and `answered(ctx, answer: str) -> ColorizedString`. The leaves:
  `details`, `hint`, `default`, `answer`.

- [ ] **Step 1: Write the failing tests**

```python
# test/test_io.py
class TestQuestionScopes:
    RULES = {
        "question": yuio.color.Color.FORE_BLUE,
        "question details": yuio.color.Color.FORE_RED,
        "question hint": yuio.color.Color.FORE_CYAN,
        "question default": yuio.color.Color.FORE_GREEN,
    }

    def render(self, block, width=None):
        theme = type("Scoped", (yuio.theme.Theme,), {"rules": self.RULES})()
        ctx = yuio.string.ReprContext.make_dummy(
            theme=theme, color_support=yuio.term.ColorSupport.ANSI_TRUE
        )
        with ctx.scope("question"):
            lines, _ = block.render(ctx, width, "", "")
        return ["".join(line.as_code(ctx.term.color_support)) for line in lines]

    def test_a_compact_block_draws_hint_and_default_in_their_leaves(self):
        block = yuio.io._QuestionBlock(
            "Where", (), True, None, yuio.desc.Desc.of("a region"), "us"
        )
        assert self.render(block) == [
            "\x1b[;34mWhere (\x1b[;36ma region\x1b[;34m) [\x1b[;32mus\x1b[;34m]:\x1b[m"
        ]

    def test_details_draw_in_their_leaf(self):
        block = yuio.io._QuestionBlock("Where", (), True, "Pick one.", None, None)
        assert self.render(block) == ["\x1b[;34mWhere\x1b[m", "\x1b[;31mPick one.\x1b[m"]


class TestAnsweredQuestionScope:  # extends the class from Task 10.1
    def test_the_answer_has_the_color_of_its_leaf(
        self, theme: yuio.theme.Theme, io_mocker: IOMocker, ostream: io.StringIO
    ):
        theme.add_rule("question answer", yuio.color.Color.FORE_GREEN)
        io_mocker.text("yes")
        io_mocker.key(yuio.widget.Key.ENTER)
        with io_mocker.mock():
            yuio.io.ask("Hello?")
        assert "\x1b[;35m? \x1b[;34mHello? \x1b[;32myes\x1b[m\n" in ostream.getvalue()
```

Append to `_SCOPED`: `"colors:msg/text/details:question"`, `"colors:menu/text/details:question"`,
`"extra:question-default-is-code"`, `"extra:question-answer-is-code"`; raise the count by 4; add the two extras to the
record test and raise `<extras>` by 2.

- [ ] **Step 2: Run them to see them fail**

Run: `uv run pytest test/test_io.py -x -q -k "TestQuestionScopes or TestAnsweredQuestionScope"`
Expected: FAIL: `_QuestionBlock` takes a resolved colour and pre-built strings.

- [ ] **Step 3: Record the two new chains while `msg/text:question` exists**

Append `("extra:question-default-is-code", "question default", "msg/text:question code")` and
`("extra:question-answer-is-code", "question answer", "msg/text:question code")` to `EXTRAS`, run the script with no
argument, then with `--check`. Expected: two entries added; no difference.

- [ ] **Step 4: Build the block's parts inside the open scope**

`_QuestionBlock` keeps the question's raw text and builds every part with `question` open, so one block serves both
forms: the plain form calls `render` inside `with ctx.scope("question")`, and the widget form's `Text` renders it under
`widget question`. Colourised text is `colorize(text, ctx=ctx, default_color=ctx.get(COLOR))` inside its scope.

| Part, site today | Scope or leaf |
| --- | --- |
| question text, 1928-1929 and 1949-1951 (`msg/text:question`, `menu/text:question`), and 2291, 2297 in `wait_for_user` | the open `question` |
| punctuation `" ("`, `")"`, `" "`, `":"`, 1768-1779 and 1823-1828 (`_QuestionBlock.color`) | `ctx.get(COLOR)` |
| details, 1953 and 2004 (`_details_str` with `menu/text/details:question`, `msg/text/details:question`) | scope `details` |
| hint and listing, 1799 and 1818 (`with_base_color(self.color)`) | scope `hint`; the listing body laid over `ctx.get(COLOR)` there |
| default value, 1995-2000 (`base_color \| code`) | brackets in `ctx.get(COLOR)`, the value in leaf `default` |
| answer, 1984 (`base_color \| code`) | leaf `answer`, built by `answered` with `question` open, printed with `_raw_in_scope` |
| `_error_widget` 1840-1846, `Text(WithBaseColor(error, base_color="menu/text:question/error"), scope="")` | `Text(error, scope="")`: the `_ScopedWidget`s around it already open `question msg[tag=error]` |

In the plain form the line after a bad answer stays `channel.error(...)`, a top-level `msg[tag=error]` message, as
today.

- [ ] **Step 5: Give both themes the rules and run the tests**

`DefaultTheme.rules` gains `"question details": "regular secondary_color"`, `"question default": "code"` and
`"question answer": "code"`. `TestTheme`'s second table gains `"question details": "regular muted"`,
`"question default": "code"` and `"question answer": "code"`. `question details` serves both forms: the widget form's
chain is `widget question details`, the plain form's `question details`.

Run: `uv run pytest test/test_io.py test/test_theme.py -x -q`
Expected: PASS, including the plain-prompt tests that pin the layout (`TestPlainPromptChoices`, `TestAskNoColor`).

- [ ] **Step 6: Delete what nothing reads**

Run: `git grep -nE 'msg/text|menu/text' -- 'yuio/*.py' examples 'test/*.py' 'docs/source'`
Expected, and nothing else: `yuio/theme.py` (the entries this step deletes and the module docstring's path reference,
unit 11); `test/conftest.py` (the `TestTheme` entries this step deletes); `test/test_theme.py` and `test/test_string.py`
(the bridge tests on themes of their own and the record spot checks, unit 11); `examples/theme.py:28` (unit 11).

Delete from `DefaultTheme.colors`: `msg/text:question`, `msg/text/details:question`, `msg/text:error`, `menu/text`,
`menu/text:question`, `menu/text/details:question`, `menu/text:question/error`. Delete from `TestTheme.colors`:
`msg/text:question`, `msg/text:error`, `msg/text/details:question`, `menu/text:question`, `menu/text:question/error`,
`menu/text/details:question`. Remove what is left of `test_question_widget_paths_have_defaults`: it compares paths that
are gone, and the record covers the same facts. Changelog: add to Task 10.1's entry that `ask` and `wait_for_user` open
`question` with `details`, `hint`, `default` and `answer` in both forms, and that `msg/text:question`,
`menu/text:question`, `menu/text:question/error` and both `details` paths are no longer read; migration row
`changed | colors = {"msg/text:question": ..., "msg/text/details:question": ...} | rules = {"question": ...,
"question details": ...}`.

- [ ] **Step 7: Run the gates**

Run: `poe lint`, `poe type`, `poe test`
Expected: green; `git status --short test/regression_data` prints nothing.

- [ ] **Step 8: Commit**

```bash
git add yuio/io.py yuio/theme.py test/conftest.py test/test_io.py test/test_theme.py test/theme_record.json scripts/capture_theme_record CHANGELOG.md
git commit -m "Draw both forms of a question inside the question scope"
```

### Task 10.3: The channel for a task's log starts inside `task pane`, and the hidden-tasks row reads `task more`

**Files:**
- Modify: `yuio/io.py` (`_LogTaskChannel.make_repr_context` 4496-4501, `_get_indent` 4503-4519, `_print` 4521-4542;
  `LogTask` docstring 4560-4567; `MessageChannelBase._raw_in_scope`; `_TaskTree.layout` 4952-4953, 4969-4977, 4985-4993,
  5002-5010)
- Modify: `yuio/theme.py` (`DefaultTheme.rules`; `DefaultTheme.colors` 3441, 3453; both decoration tables, `task/log`,
  3179 and 3258), `scripts/capture_theme_record`, `test/theme_record.json`, `CHANGELOG.md`,
  `yuio/ext/ai/_data/guidance/references/io-tasks.md` (261-264)
- Test: `test/test_io.py` (new `TestTaskScopes`), `test/test_theme.py` (`_SCOPED`, the record test)

**Interfaces:**
- Consumes: `_raw_in_scope`, `_with_marker`, `_get_indent(ctx)` (Task 10.1); `RenderContext.get_color` with names (the follow-ups);
  `LogTask` draws its log lines with `rc.write(line)` outside `task[status=…]`, and the task tree opens nothing around a
  task (unit 9).
- Produces: `_LogTaskChannel.make_repr_context()` returns a context whose chain is `task pane`, built with
  `ReprContext(..., _node=ctx._node.descendant("task pane"))` from the stderr channel's context, keeping its settings and
  the narrowed width. `_raw_in_scope` lays the colour of the channel's own scopes under the finished message, newline and
  traceback included: `Color.NONE` on a standard channel, the pane's colour here.

- [ ] **Step 1: Write the failing tests**

```python
# test/test_io.py
class TestTaskScopes:
    @pytest.fixture
    def width(self) -> int:
        return 40

    @pytest.fixture
    def theme(self, theme: yuio.theme.Theme) -> yuio.theme.Theme:
        theme.add_rule("task > pane", [yuio.color.Color.FORE_GREEN, yuio.theme.MARKER("| ")])
        theme.add_rule("task > pane > marker", yuio.color.Color.FORE_BLUE)
        theme.add_rule("task > more", yuio.color.Color.FORE_RED)
        return theme

    def test_a_pane_line_has_the_pane_marker_and_color(self, io_mocker: IOMocker):
        io_mocker.expect_screen(
            ["⣿ Working" + " " * 31, "| step" + " " * 34],
            [" " * 40, "bbcccc" + " " * 34],
        )
        io_mocker.expect_mark()
        with io_mocker.mock():
            with yuio.io.LogTask("Working") as t:
                t.channel.info("step")
                io_mocker.mark()

    @pytest.mark.parametrize("height", [1])
    def test_the_hidden_tasks_row_has_the_color_of_task_more(self, io_mocker: IOMocker):
        io_mocker.expect_screen(["+3 more" + " " * 33], ["rrrrrrr" + " " * 33])
        io_mocker.expect_mark()
        with io_mocker.mock():
            for msg in ("T1", "T2", "T3"):
                yuio.io.Task(msg, parent=None)
            io_mocker.mark()

    def test_markers_inside_the_pane_keep_their_own_color(self):
        ctx = yuio.string.ReprContext.make_dummy(theme=yuio.theme.DefaultTheme())
        with contextlib.ExitStack() as stack:
            for name, attrs in [("task", {}), ("pane", {}), ("msg", {"tag": "info"}),
                                ("doc", {}), ("list", {}), ("item", {})]:
                stack.enter_context(ctx.scope(name, **attrs))
            color = ctx.get_color("marker")
        assert color.fore == yuio.color.Color.FORE_NORMAL_DIM.fore
        assert color.dim and not color.bold
```

The parameter overrides the `height` fixture, as `test_tasks_collapsed` does. Append to `_SCOPED`:
`"colors:task/log"`, `"unicode+ascii:task/log"`, `"extra:pane-marker-is-pane-color"`,
`"extra:hidden-tasks-row-is-task-color"`; raise the count by 4; add the two extras to the record test and raise
`<extras>` by 2.

- [ ] **Step 2: Run them to see them fail**

Run: `uv run pytest test/test_io.py -x -q -k TestTaskScopes`
Expected: FAIL: the pane keeps ` │  ` from `task/log`, and the row draws in no colour.

- [ ] **Step 3: Record the two chains while `task/log` and `task` exist**

Append `("extra:pane-marker-is-pane-color", "task pane marker", "task/log")` and
`("extra:hidden-tasks-row-is-task-color", "task more", "task/hole")` to `EXTRAS`, run the script with no argument, then
with `--check`. Expected: two entries added; no difference.

- [ ] **Step 4: Start the channel's contexts inside `task pane`**

| Site today | After |
| --- | --- |
| `make_repr_context` 4496-4501 | a context at `task pane`, as Produces says; one per message, in the caller's thread |
| `_get_indent` 4509-4518, key `task/log` coloured `task/log` | `MARKER` at `task pane`, coloured `marker`, as both prefixes |
| `_print` 4526, `with_base_color(task/log)` | gone; `_raw_in_scope` lays the channel's colour under the whole message |
| `_TaskTree.layout` 4952-4953, `task/hole` and `task/hole/num` | one colour, `rc.get_color("task more")`, for all of `"+N more"` |
| `LogTask` docstring 4566, "the `task/log` theme entry" | the scope `task pane` and its `MARKER` |

The pane has no `status` attribute: lines are built once, and the task's status changes after. `rc.get_color("task more")`
reads the leaf from the display's chain, which is the root; the display's context is made at `io.py:5173` and
`io.py:5214` and used under `_IO_LOCK`.

- [ ] **Step 5: Give the default theme the rules and run the tests**

`DefaultTheme.rules` gains:

```python
"task > pane": ["regular dim secondary_color", MARKER(" │  ", ascii=" |  ")],
"task > more": "regular secondary_color",
```

Today `task/log` is muted and dim and `task/hole` resolves to `task`, muted; neither takes the bold of the scope `task`
(`heading_color`), so `regular` cancels it. The pane's marker needs no rule of its own: it is the pane's colour with
`marker`'s muted foreground laid over, which is today's `task/log` (`extra:pane-marker-is-pane-color` pins it), and unit
9's `task > marker` does not reach it. `>` keeps both rules off nested content: a list or a heading in a pane message
keeps its own marker colour, and the `more` token of a repr inside a task's message keeps its colour. `TestTheme` gains
nothing: it has no task colours, so the pane and the row stay uncoloured there, as today.

Run: `uv run pytest test/test_io.py test/test_theme.py -x -q`
Expected: PASS, including `TestLogTask`.

- [ ] **Step 6: Delete what nothing reads**

Run: `git grep -nE 'get_color\("task[/"]|get_msg_decoration\("task|task/(log|hole)' -- 'yuio/*.py' examples 'test/*.py' 'docs/source'`
The pattern skips every place that opens `task`. Expected, and nothing else: `yuio/theme.py` (the entries this step
deletes and the module docstring's path reference, unit 11); `docs/source/cookbook/log_tasks.rst:75-84` (unit 11);
`test/test_string.py:7279` and `test/test_theme.py:1375, 1387, 1576, 1797`, bridge tests on themes of their own
(unit 11).

Run: `grep -nE '^\s*"task(/[^"]*)?": ' yuio/theme.py`
Expected: `"task"` and `"task/log"` in `DefaultTheme.colors`, and `"task/log"` in each decoration table; no other
`task/…` key.

Delete both together from `DefaultTheme.colors`, so `task` never becomes a colour name, and `task/log` from both
decoration tables. Changelog: a `LogTask`'s pane is the scope `task pane`; `task/log` (colour and decoration key) and
`task/hole` are no longer read; migration row `changed | colors = {"task/log": ...}, msg_decorations_unicode =
{"task/log": ...} | rules = {"task > pane": [..., yuio.theme.MARKER("▎ ")]}`. Rewrite `io-tasks.md` 261-264 and the
`task/log` see-also at 316 to the same.

- [ ] **Step 7: Run the gates**

Run: `poe lint`, `poe type`, `poe test`
Expected: green; `git status --short test/regression_data` prints nothing.

- [ ] **Step 8: Commit**

```bash
git add yuio/io.py yuio/theme.py test/test_io.py test/test_theme.py test/theme_record.json scripts/capture_theme_record CHANGELOG.md yuio/ext/ai/_data/guidance/references/io-tasks.md
git commit -m "Build a task's log lines inside the task pane scope"
```

### Task 10.4: The log formatter opens `log[level=…]` and `field[name=…]`, and the unit gate

**Files:**
- Modify: `yuio/io.py` (`Formatter` docstring 5051-5065, `Formatter.formatMessage` 5087-5113; new `_LogFields`)
- Modify: `yuio/theme.py` (`DefaultTheme.rules`; `DefaultTheme.colors` 3402-3437), `CHANGELOG.md`,
  `yuio/ext/ai/_data/guidance/references/io-output.md` (422-424)
- Test: `test/test_io.py` (`TestLog.test_colors` 10385-10421,
  `TestLog.test_a_record_that_is_the_first_call_renders_with_the_adapted_theme` 10441-10471, new tests in `TestLog`),
  `test/test_theme.py` (`_SCOPED`)

**Interfaces:**
- Consumes: `ColorizedString.percent_format(args, ctx)` unchanged, including `WithBaseColor` unwrapping for number
  formats (unit 6).
- Produces: `_LogFields(data: Mapping[str, object], ctx: ReprContext)`, a `collections.abc.Mapping` whose
  `__getitem__(key)` opens `field[name=key]`, reads its colour and returns `WithBaseColor(value, base_color=<that
  Color>)`. Only the fields the format names are looked up.

- [ ] **Step 1: Write the failing tests**

`test_colors` replaces its six `set_color` calls with `theme.add_rule("log", "yellow")`,
`add_rule("log[level=info]", "cyan")`, `add_rule("log[level=info] field[name=add_data]", "red")`,
`add_rule("log[level=info] field[name=name]", "green")`, `add_rule("log[level=info] field[name=levelname]", "blue")`,
`add_rule("log[level=info] field[name=colMessage]", "magenta")`; its expected screen and colours stay.
`test_a_record_that_is_the_first_call_renders_with_the_adapted_theme` declares `rules = {"log[level=info]":
yuio.color.Color.FORE_RED}` and calls `theme.add_rule("log[level=info]", yuio.color.Color.FORE_GREEN)` in `for_term`.
New, in `TestLog`:

```python
    def test_a_level_no_selector_can_test_takes_the_level_less_rules(
        self, theme: yuio.theme.Theme, ostream: io.StringIO
    ):
        theme.add_rule("log field[name=levelname]", "red")
        theme.add_rule("log[level=info] field[name=levelname]", "green")
        self.logger.log(15, "custom")  # named "Level 15"
        assert "\x1b[;31mLevel 15" in ostream.getvalue()

    def test_a_number_field_takes_its_field_color(
        self, theme: yuio.theme.Theme, ostream: io.StringIO
    ):
        self.logger.handlers[0].setFormatter(yuio.io.Formatter("%(lineno)d %(colMessage)s"))
        theme.add_rule("log field[name=lineno]", "yellow")
        self.logger.info("x")
        assert re.search(r"\x1b\[;33m\d+", ostream.getvalue())
```

Append `"colors:log/"` to `_SCOPED` and raise the count by 36.

- [ ] **Step 2: Run them to see them fail**

Run: `uv run pytest test/test_io.py test/test_theme.py -x -q -k "TestLog or TestDefaultLook"`
Expected: FAIL: the formatter reads `log/{field}:{level}` paths, and `log field[name=asctime]` has no rule.

- [ ] **Step 3: Format the record inside its scopes**

`formatMessage` makes its context as today (`io.py:5090`, one per record, in the logging thread), then opens
`log[level=record.levelname.lower()]`. Inside it, `colMessage` is built inside `field[name=colMessage]` with
`percent_format(record.args, ctx)` (5095), the format string is colourised with `default_color=ctx.get(COLOR)` in place
of the path `log:{level}` (5110), and `percent_format(_LogFields(data, ctx), ctx)` (5112) replaces the dict of
`WithBaseColor(v, base_color=f"log/{k}:{level}")` (5103-5106). A value is placed under its field's colour, not rendered
inside `field[…]`: `WithBaseColor` is `@final`, and a colorable of another class would break `%d` and `%f`. A level
name or field name outside the value grammar, such as `Level 15`, opens its scope and matches no attribute test; a node
keeps at most 256 children, and past that a chain is resolved again on each record, correct but slower. `formatStack`
(5120-5127) highlights at the context's root, as today: the level is not known there. Rewrite the `Formatter` docstring
to the scopes.

- [ ] **Step 4: Give the default theme the rules and run the tests**

One rule per `log/{field}` and `log/{field}:{level}` entry: the chain is the selector, the value is the entry's colour
text. Two kinds of entry are not a one-to-one rewrite. `log/levelno…` and `log/colMessage…` alias `log/levelname…` and
`log/message…`: write the value the alias resolves to, and write each rule for both names, with a comprehension over the
pair, since the formatter opens a field's own name. `log/colMessage:error`, `:warning` and `:info` alias paths that do
not exist and resolve to `log/message`: no rule, the level-less one applies. The result:

```python
"log field[name=name]": "dim accent_color_2",
**{f"log field[name={f}]": "dim" for f in ("pathname", "filename", "module", "lineno", "funcName", "created",
    "asctime", "msecs", "relativeCreated", "thread", "threadName", "taskName", "process", "processName")},
**{f"log field[name={f}]": "heading_color" for f in ("levelname", "levelno")},
**{f"log[level={level}] field[name={f}]": color for f in ("levelname", "levelno") for level, color in (
    ("critical", "critical_color"), ("error", "error_color"), ("warning", "warning_color"),
    ("info", "success_color"), ("debug", "dim"))},
**{f"log field[name={f}]": "primary_color" for f in ("message", "colMessage")},
**{f"log[level={level}] field[name={f}]": color for f in ("message", "colMessage")
    for level, color in (("critical", "bold error_color"), ("debug", "dim"))},
```

`TestTheme` gains nothing: it has no `log` colours.

Run: `uv run pytest test/test_io.py test/test_theme.py -x -q`
Expected: PASS.

- [ ] **Step 5: Delete what nothing reads**

Run: `git grep -nE '"log[/:]|log/\{' -- 'yuio/*.py' examples 'test/*.py' 'docs/source'`
Expected, and nothing else: `yuio/theme.py` (the entries this step deletes and the module docstring's `log/{part}:{level}`
section, unit 11) and `test/test_theme.py:1578`, a bridge test on a theme of its own (unit 11).

Delete `log/name` through `log/colMessage:debug` from `DefaultTheme.colors`. Changelog: `yuio.io.Formatter` opens
`log[level=…]`, the level name in lower case, and `field[name=…]` per field; `log/{field}:{level}` and `log:{level}` are
no longer read, and a level name with a space no longer splits into two colour lookups; migration row `changed |
colors = {"log/levelname:error": ...} | rules = {"log[level=error] field[name=levelname]": ...}`. Rewrite
`io-output.md` 422-424 to the same.

- [ ] **Step 6: Check that no reader of a path or a decoration key is left in `yuio/`**

The three patterns look for what a reader passes, not for how it passes it, so they cover `get_color`, `to_color`,
`get_msg_decoration`, `scopes`, `color=`, `base_color=`, `default_color=`, `WithBaseColor` and colour tags alike, and a
read of a colour by name (`get_color("task more")`, `get_color("marker")`) does not match. Pattern 1 is a colour path in
any of today's eight families, as a literal or an f-string, including a placeholder right after the colon
(`f"log:{level}"`); pattern 2 is a decoration key with a `/` or a known compound name; pattern 3 is any decoration read
by key, whatever the key. `yuio/theme.py` is left out: it holds the bridge until unit 11.

```bash
P=(yuio --include='*.py' --exclude=theme.py)
grep -rnE '\b(msg|menu|task|hl|tb|log|term|role)/[A-Za-z0-9_{}/-]*|\b(log|task|msg|menu)(/[a-z_/]+)?:([a-z]|\{)' "${P[@]}"
grep -rnE "[\"'\`](heading/([0-9]+|section|\{level\})|progress_bar/[a-z_]+|spinner/(pattern|static_symbol)|hr/[0-9{][a-z}]*/[a-z_]+|menu/(input|question|choice|help)/[a-z_/{}]+|admonition/(title|body)|menuselection_separator|thematic_break)[\"'\`]" "${P[@]}"
grep -rnE 'get_msg_decoration\(|decoration_path' "${P[@]}"
```

Expected: the first two print nothing. The third prints exactly two lines of `yuio/string.py`, both in
`ReprContext.get_msg_decoration`: its `def` and its `return self.theme.get_msg_decoration(...)`. That is the bridge
method Task 11.1 deletes; nothing in `yuio/` calls it. A hit anywhere else is a reader an earlier unit missed: move it
in this task. On today's tree, before units 5 to 10, the first pattern finds every path reader of `yuio/io.py`
(including `io.py:5110`'s `f"log:{level}"`) and of the other modules, and no false positive.

Unit 11 checks the same thing again, more widely: Task 11.1 Step 1 and Task 11.6 Step 5 run its own patterns `C`, `K`,
`P` and `N`, which cover these three, over `yuio`, `examples`, `docs` and `test`.

Run: `uv run --no-sync python scripts/capture_theme_record --check`
Expected: no difference.

- [ ] **Step 7: Run the unit gate**

Run: `poe lint`, `poe type`, `poe test`; `uv run --isolated --no-default-groups --group test --python 3.10 pytest
test/test_io.py test/test_theme.py test/test_cli.py -x -q`; the same with `--python 3.15t`; `poe doc` (needs `vhs`; where
it is missing, say so in the task report); `git diff --stat <unit base> -- test/regression_data`, where `<unit base>`
is the commit before Task 10.1.
Expected: green everywhere; the diff prints nothing.

- [ ] **Step 8: Take the benchmark**

Run the two commands of `benchmark-baseline.md` three times each, pinned, alternating interpreters. Expected: no
workload's median above the top of its band. None of the six workloads goes through this unit's code except
`help_screen`, which prints through `raw` with no tag and reaches `_as_message` only on an error. Also report, not gate,
the per-call cost of the paths this unit changed, at this unit's first commit and at its last, pinned: `timeit` over 2000
calls, best of five, of ``channel.info("Processing <c note>%s</c>: `%s`", "item", "--flag")`` on a `MessageChannel`
subclass whose `_print` does nothing (`DefaultTheme()`, an `ANSI_TRUE` `Term` over a `StringIO`, `width=100`), and of
`yuio.io.Formatter().format(record)` for an info record with one argument.

- [ ] **Step 9: Commit**

```bash
git add yuio/io.py yuio/theme.py test/test_io.py test/test_theme.py CHANGELOG.md yuio/ext/ai/_data/guidance/references/io-output.md
git commit -m "Format log records inside level and field scopes"
```
