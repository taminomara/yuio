# Question Layout Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Render a `yuio.io.ask` question as one decorated, indented block in both the plain line prompt and the widget, with one hint value, an optional `details` paragraph, and the full hint reaching the widget's F1 menu.

**Architecture:** A private `_QuestionBlock` in `yuio/io.py` turns question, details, hint and default marker into the lines of the block for a given width and indents; the plain prompt writes those lines through the channel and the widget draws them. The hint is a `yuio.desc.Desc` from `_ask` down to `Parser.widget` and into `WidgetHelp`, where the help bar truncates it to the room it has and the F1 menu shows it whole. Theme paths give the widget's question its own decorations and colors.

**Tech Stack:** Python ≥ 3.10, `yuio.string.ColorizedString.wrap`, `yuio.desc`, pytest with the `io_mocker` / `ostream` fixtures from `test/conftest.py`.

**Spec:** `docs/plans/ask-question-layout/design.md`

## Global Constraints

- Verify with `uv run pytest test/<file> -q` per task and `poe test`, `poe lint`, `tox -e type-pyright` before the last commit of a task that touches `yuio/`. `poe lint` may auto-fix on the first run; run it again.
- Comments follow `CLAUDE.md`: implementation details in comments not docstrings, no history, no finding IDs.
- The compact plain prompt `> Q (hint) [default]: ` renders byte for byte as today.
- A caller-supplied `input_description` is never truncated on a plain prompt.
- A discardable description shows nothing in either mode.
- Commit messages are one line in the imperative, as the branch does, ending with the attribution line from the session.

## Review Focus

- A question with an explicit newline, such as `"Line one\nLine two"`: both lines keep the block's indents and the compact measure uses the last line. Pinned in Task 4.
- A channel whose width is unknown (`ctx.width is None`): the block is compact whenever there are no details, as today. Pinned in Task 4.
- `details=""`: treated as no details. Pinned in Task 4.
- A help bar narrower than the `f1 help` entry plus the string items: the node is dropped, not drawn over the edge. Pinned in Task 2.
- A parser whose widget is a `Choice`, not an `Input`, with details: the block renders, no hint appears, the list follows. Pinned in Task 5.

---

### Task 1: Theme paths for the question widget

**Files:**
- Modify: `yuio/theme.py` (decoration tables near lines 1406 and 1479; color table near lines 1546 and 1678; docs near lines 146, 301, 491)
- Test: `test/test_theme.py`

**Interfaces:**
- Produces: decoration paths `menu/question/decoration` (`> ` in both tables) and `menu/question/decoration_error` (`▲ ` unicode, `! ` ascii); color paths `menu/decoration:question` → `msg/decoration:question`, `menu/decoration:question/error` → `msg/decoration:error`, `menu/text:question` → `msg/text:question`, `menu/text/details:question` → `secondary_color`, `menu/text/error:question` → `msg/text:error`, `msg/text/details:question` → `secondary_color`.

- [ ] **Step 1: Write the failing test** in `test/test_theme.py` next to `test_get_msg_decoration`:

```python
def test_question_widget_paths_have_defaults(self, theme):
    # `theme` is the fixture `test_get_msg_decoration` uses.
    assert theme.get_msg_decoration("menu/question/decoration", is_unicode=True) == "> "
    assert theme.get_msg_decoration("menu/question/decoration_error", is_unicode=True) == "▲ "
    assert theme.get_msg_decoration("menu/question/decoration_error", is_unicode=False) == "! "
    assert theme.get_color("menu/text:question") == theme.get_color("msg/text:question")
    assert theme.get_color("menu/text/error:question") == theme.get_color("msg/text:error")
    assert theme.get_color("menu/decoration:question") == theme.get_color("msg/decoration:question")
    assert theme.get_color("msg/text/details:question") == theme.get_color("secondary_color")
    assert theme.get_color("menu/text/details:question") == theme.get_color("secondary_color")
```

- [ ] **Step 2: Run it**: `uv run pytest test/test_theme.py -q -k question_widget_paths`. Expected: FAIL, the decoration resolves to `""`.
- [ ] **Step 3: Add the paths** to both decoration tables and the color table in `yuio/theme.py`, and document them: a `decoration-path:: question widget` entry after the `input widget` one listing the two decorations, the color paths in the `menu/text` and `menu/decoration` lists, and `msg/text/details:question` under `msg/text:{tag}`.
- [ ] **Step 4: Run** `uv run pytest test/test_theme.py -q`. Expected: PASS.
- [ ] **Step 5: Commit**: `git commit -am "Add theme paths for the question widget"`.

### Task 2: Help messages accept a description node

**Files:**
- Modify: `yuio/widget.py` (`_Help` ~2056, `help()` ~2080, `Action` ~2151, `WidgetHelp.with_action` / `__add_action` ~2185–2310, `__prepare_action` ~1935, `__help_menu_layout_inline` ~1792, `__help_menu_layout_menu` ~1729)
- Test: `test/test_widget.py`

**Interfaces:**
- Produces: `HelpMsg: TypeAlias = str | yuio.desc.Desc`; `Action: TypeAlias = HelpMsg | tuple[ActionKeys, HelpMsg]`; `_Help.inline_msg`, `_Help.long_msg`, `help(inline_msg=, long_msg=, msg=)` and `WidgetHelp.with_action(msg=, inline_msg=, long_msg=)` typed `HelpMsg | None`.
- Behavior: in the help bar a node is rendered as `node.truncate(ctx, room)` where `room = rc.width - (_line_width(f1) + 5) - Σ(string items: keys_width + bool(keys_width) + title.width + 3) - (own keys_width + bool(keys_width) + 3)`, and dropped when the result `is_ellipsis()`; in the F1 menu a node renders whole through `ctx.str` and wraps like any message; help menu search matches against `str(msg)`.

- [ ] **Step 1: Write the failing tests** in `test/test_widget.py`, a class `TestHelpWithDescNodes` using the `widget_checker` pattern of the existing `f1 help` tests. A minimal widget whose `help_data` is `WidgetHelp().with_action(group="Input Format", msg=node)` plus one bound action with inline message `"next"`.
  - `test_a_node_in_the_help_bar_is_cut_to_the_room_left`: width 40, node `Choice(("alpha","bravo","charlie","delta","echo","foxtrot"))`; the bar line equals `f"{str(node.truncate(ctx, 40 - 7 - (5 + 3) - 3))} • tab next • f1 help".ljust(40)` where the cut string is shorter than `str(node)` and ends with `…}`.
  - `test_a_node_that_cannot_fit_is_dropped`: width 16, same node; the bar line is `"tab next • f1 help"` padded, no brace in it.
  - `test_the_help_menu_shows_the_node_whole`: press `F1`; a screen line contains `str(node)` in full.
  - `test_help_menu_search_matches_the_node_text`: open the menu, type a value from the node into the search; the entry stays.
- [ ] **Step 2: Run** `uv run pytest test/test_widget.py -q -k HelpWithDescNodes`. Expected: FAIL in `with_action` or on the screen comparison.
- [ ] **Step 3: Implement.** Add `import yuio.desc` to `yuio/widget.py`. Introduce `HelpMsg`, widen the types above. In `__prepare_action` keep the title as the node itself when `msg` is a node, and search against `str(msg)`. Add a module helper `_render_help_msg(msg: HelpMsg, ctx: yuio.string.ReprContext, default_color: str) -> _ColorizedString` that colorizes a string and `ctx.str`s a node; use it in both layout functions. In `__help_menu_layout_inline`, render string items first and sum their widths, then truncate node items to the room formula and drop ellipsis-only results.
- [ ] **Step 4: Run** `uv run pytest test/test_widget.py -q`. Expected: PASS, no regressions.
- [ ] **Step 5: Refactor check**: the two layout functions no longer call `colorize` directly for messages.
- [ ] **Step 6: Commit**: `git commit -am "Accept a description node as a widget help message"`.

### Task 3: The widget receives the hint node

**Files:**
- Modify: `yuio/parse.py` (`Parser.widget` ~1218 and the 13 other `def widget` overrides, `_WidgetResultMapper` ~5688, `_secret_widget` ~5736), `yuio/io.py` (`_ask` ~1801–1833), `CHANGELOG.md`
- Test: `test/test_parse.py`, `test/test_io.py::TestWidgetPromptChoices`

**Interfaces:**
- Consumes: Task 2's `HelpMsg`.
- Produces: `Parser.widget(self, default, input_description: yuio.desc.Desc | None, default_description, /)`; `_secret_widget(parser, default, input_description: yuio.desc.Desc | None, default_description, /)`; `_WidgetResultMapper(parser, input_description: yuio.desc.Desc | None, default, widget)` whose `help_data` carries the node in group `"Input Format"`.

- [ ] **Step 1: Write the failing tests.**
  - `test/test_parse.py::test_the_input_widget_help_holds_the_description_node`: `w = yuio.parse.Int().widget(yuio.MISSING, yuio.parse.Int().describe(), None)`; `assert w.help_data.groups["Input Format"] == [yuio.parse.Int().describe()]`.
  - `test/test_parse.py::test_a_custom_widget_receives_the_node`: a `Str` subclass whose `widget` records its second argument; `yuio.io.ask` is not needed, call `widget(yuio.MISSING, yuio.desc.Desc.of("<x>"), None)` and assert the recorded value `== yuio.desc.Metavar("<x>")`.
  - Update `test/test_io.py::TestWidgetPromptChoices::test_a_long_list_of_values_does_not_displace_the_format_hint`: compute `hint = str(node.truncate(ctx, 80 - 7 - 3))` for `node = yuio.parse.List(yuio.parse.OneOf(yuio.parse.Str(), regions)).describe()` with a `ReprContext` for the test theme; expect the bar line `f"{hint} • f1 help".ljust(80)`, and assert `hint.count("region-") > 4`.
  - Rename `test_a_caller_supplied_hint_is_never_truncated` to `test_a_caller_supplied_hint_fills_the_room_the_bar_has` and parametrize it: at width 100 `input_description="x" * 60` shows whole, `f"{'x' * 60} • f1 help".ljust(100)`; at width 40 the text collapses to an ellipsis, which is dropped, so the bar line is `"f1 help".ljust(40)`.
- [ ] **Step 2: Run** `uv run pytest test/test_parse.py test/test_io.py -q -k "description_node or receives_the_node or displace or caller_supplied"`. Expected: FAIL on types or the screen.
- [ ] **Step 3: Implement.** Change the annotation in every `def widget` in `yuio/parse.py`, in `_secret_widget` and `_WidgetResultMapper`; the mapper passes `self._input_description` to `with_action(msg=)` unchanged. In `_ask`, replace the `hint_node` / `input_description` pair with `hint: yuio.desc.Desc | None` (the `Desc.of(input_description)` or the non-discardable `describe()`), drop the 50-column `truncate`, and pass `hint` to `parser.widget` and `_secret_widget`. The plain branch keeps working for now by using `str(hint)` where it used `input_description` and `hint` where it used `hint_node`; Task 4 replaces that branch.
- [ ] **Step 4: Run** `uv run pytest test/test_parse.py test/test_io.py -q`. Expected: PASS.
- [ ] **Step 5: CHANGELOG.** Under Unreleased, a 💥 entry: `Parser.widget` receives the description as a `yuio.desc` node; the widget help bar cuts it to the room it has and the F1 menu shows it whole. In the migration table a row after the `describe()` row: `Parser.widget(default, input_description: str | None, default_description)` → `input_description` is a `yuio.desc.Desc | None`; `str()` still gives the old text. Replace the "cuts a hint wider than 50 columns" sentence in the existing describe entry.
- [ ] **Step 6: Run** `poe lint`, `tox -e type-pyright`. Expected: clean.
- [ ] **Step 7: Commit**: `git commit -am "Hand the description node to the parser's widget"`.

### Task 4: The question block on a plain prompt

**Files:**
- Modify: `yuio/io.py` (`_ask` plain branch ~1862–1945, `_read`/`_getpass` prompt writes ~1609–1707, `ask` overloads ~1942–1970 and ~2085–2111, `ask` docstring ~1977–2080), `yuio/desc.py` (`Choice.listing` ~352), `CHANGELOG.md`
- Test: `test/test_io.py::TestPlainPromptChoices`, `test/test_desc.py`

**Interfaces:**
- Produces in `yuio/io.py`:

```python
@dataclass(frozen=True)
class _QuestionBlock:
    question: yuio.string.ColorizedString      # colorized msg, trailing colon already stripped
    needs_colon: bool
    details: yuio.string.ColorizedString | None
    hint: yuio.desc.Desc | None                 # None in widget mode
    default_marker: yuio.string.ColorizedString | None

    def render(self, ctx, width: int | None, indent, continuation_indent) -> tuple[list[yuio.string.ColorizedString], bool]:
        """Lines of the block without trailing newlines, and whether it is compact.
        Compact: no details, and ` (hint) [default]:` fits on the last wrapped question line;
        with width None, compact whenever there are no details. In the compact form the last
        line already carries the hint, the default marker and the colon. In the expanded form
        the lines are: question (no colon), details, `(note)` or `(hint)`, listing items, and the
        caller writes the input line itself."""
```

- `ask(..., details: str | None = None)` on `_ask`, both `_Asker.__call__` overload pairs, and the public `ask` overloads.
- `yuio.desc.Listing.body` lines start with `- `.

- [ ] **Step 1: Update `test/test_desc.py::test_listing_renders_a_set_of_values_one_per_line`** so bodies read `"- a\n- b\n"`. Run `uv run pytest test/test_desc.py -q -k listing_renders`; expected FAIL. Change `Choice.listing` to append `"- "`. Run again; expected PASS. Do not commit yet; `test_io` is red until Step 3.
- [ ] **Step 2: Write the failing tests** in `TestPlainPromptChoices` (fixtures `answers`, `ostream`, `width` via `indirect=True`):
  - Change `test_a_hint_one_column_too_wide_goes_under_the_question` to expect `"> Where?\n  - a\n  - b\n  - c\n> "` (unchanged string, now produced by the indent).
  - Change `test_a_list_of_choices_names_its_delimiter_on_the_question_line` to `..._on_its_own_line`, expecting `"> Where?\n  (space-separated)\n  - aaa\n  - bbb\n  - ccc\n> "`; the parametrized note test to `f"> Where?\n  ({note})\n  - aaa\n  - bbb\n  - ccc\n> "`.
  - Change `test_a_delimiter_note_goes_before_the_colon` to `test_a_question_above_a_listing_gets_no_colon`: `startswith("> Regions\n  (comma-separated)\n")`.
  - Change the `"> Region:\n"` expectation (~line 5423) to `"> Region\n"`.
  - New `test_a_hint_that_is_not_a_listing_goes_on_its_own_line`: width 18, parser `Str` with `input_description="<host>:<port>"`, question `"Where?"` → `"> Where?\n  (<host>:<port>)\n> "`.
  - New `test_details_expand_the_block_and_the_hint_sits_above_the_input`: width 200, `ask("Regions", parser=Literal("aaa","bbb"), default="aaa", details="Regions outside the EU need a DPA.")` → `"> Regions\n  Regions outside the EU need a DPA.\n  ({aaa|bbb})\n> [aaa] "`.
  - New `test_empty_details_mean_none`: same call with `details=""` → `"> Regions ({aaa|bbb}) [aaa]: "`.
  - New `test_a_wrapped_question_measures_its_last_line`: width 30, `ask("Pick the deployment region now", parser=Literal("a","b"))` → `"> Pick the deployment region\n  now ({a|b}): "` (the question wraps, the hint and colon fit on the second line, so the block is compact).
  - New `test_an_explicit_newline_in_the_question_keeps_the_indents`: `ask("Line one\nLine two", parser=Literal("a","b"))` → `"> Line one\n  Line two ({a|b}) "`.
  - The `"\n> "` tail of every listing expectation pins the decorated input line without a default.
  - New `test_an_unknown_width_keeps_the_prompt_compact`: make `ctx.width` `None` (parametrize the `width` fixture with `None` if `make_term` accepts it, otherwise monkeypatch the channel's `make_repr_context`), ten regions, `ask("Where?", ...)` → one line, `"> Where? ({region-00|...|region-09}) "`.
  - New `test_a_pane_decoration_frames_the_block`: a theme subclass with `msg_decorations_ascii = {"question": "| "}` installed through the test's theme fixture; expect `"| Where?\n  (space-separated)\n  - aaa\n..."` with every continuation line starting with two spaces.
  - New `test_the_listing_is_written_while_output_is_suspended`: run the question with a `yuio.io.Task` active the way `TestBackgroundedPrompt*` tests do; the task's line does not appear between the question and the listing.
- [ ] **Step 3: Run** `uv run pytest test/test_io.py -q -k PlainPromptChoices`. Expected: FAIL on the new expectations.
- [ ] **Step 4: Implement `_QuestionBlock`** and use it in `_ask`'s plain branch: `indent, cont = channel._get_indent("question", ctx)`; `lines, compact = block.render(ctx, ctx.width, indent, cont)`. Compact: `prompt = lines[-1] + " "` after writing `lines[:-1]`. Expanded: write every line, then `prompt = indent + default_marker + " "` (or `indent` alone). All writes go through `channel.raw(line, add_newline=True)` inside the `with SuspendOutput()` that wraps the read loop; `_read` and `_getpass` write the prompt with `channel.raw(prompt, add_newline=False)` since the prompt now carries its own decoration and colors. Question color `msg/text:question`, details `msg/text/details:question`, `details` colorized with `yuio.string.colorize(details, ctx=ctx)` and treated as `None` when falsy. Thread `details` through `_ask`, the overloads, and the docstring (`:param details:` after `default_description`).
- [ ] **Step 5: Run** `uv run pytest test/test_io.py test/test_desc.py -q`. Expected: PASS.
- [ ] **Step 6: Refactor**: the `one_line` / `question` duplication in the old branch is gone; `_QuestionBlock.render` is the only place that wraps a question.
- [ ] **Step 7: CHANGELOG.** 💥 the listing note moves to its own line, a hint that does not fit moves under the question, a question followed by details or a listing gets no colon. ✨ `ask(details=)`. 🐛 multiline question measured on its last line; listing written inside the suspended output; input line decorated without a default. Update the `input_description` paragraph of the describe entry accordingly.
- [ ] **Step 8: Run** `poe lint`, `tox -e type-pyright`. Expected: clean.
- [ ] **Step 9: Commit**: `git commit -am "Render a plain prompt as one indented question block"`.

### Task 5: The question block in widgets

**Files:**
- Modify: `yuio/io.py` (`_AskWidget` ~1712–1752, `_ask` widget branch ~1838–1860, `_WaitForUserWidget` ~2120, `wait_for_user` ~2138)
- Test: `test/test_io.py::TestWidgetPromptChoices`, `wait_for_user` widget test

**Interfaces:**
- Consumes: `_QuestionBlock` from Task 4, theme paths from Task 1.
- Produces: `_AskWidget(block: _QuestionBlock, widget)` and `_WaitForUserWidget(block: _QuestionBlock)`; both render the block with `indent = rc.get_msg_decoration("menu/question/decoration")` colored `menu/decoration:question`, continuation indent of the same width, question text colored `menu/text:question`, details `menu/text/details:question`; the error line uses `menu/question/decoration_error` colored `menu/decoration:question/error`, text `menu/text/error:question`, continuation indent of the decoration's width.

- [ ] **Step 1: Write the failing tests** with `io_mocker.expect_screen` as the class does:
  - `test_the_widget_question_is_decorated`: width 40, `ask("Where?", parser=Str())` → first line `"> Where?".ljust(40)` (a question mark is punctuation, so no colon), second line `">".ljust(40)`.
  - `test_a_question_without_punctuation_gets_a_colon_when_the_widget_follows`: `ask("Region", parser=Str())` → `"> Region:"`.
  - `test_details_go_under_the_question_and_remove_the_colon`: `ask("Region", parser=Str(), details="Debug is noisy.")` → lines `"> Region"`, `"  Debug is noisy."`, `">"`.
  - `test_a_choice_widget_renders_the_block_without_a_hint`: parser `Literal("a","b")` with `details="Pick one."`; lines `"> Where?"`, `"  Pick one."`, then the choice rows; no `{a|b}` anywhere on screen.
  - `test_the_error_line_uses_the_theme_decoration`: `ask("N", parser=Int())`, type `x`, press enter; a line equals `"! Can't parse 'x' as int".ljust(40)` or starts with `"▲ "` depending on the test theme's unicode setting; use the one the fixture's term reports.
  - `test_wait_for_user_is_decorated_in_a_widget`: `wait_for_user()` under `io_mocker` → first line `"> Press enter to continue".ljust(40)`.
  - Update the screens of the existing class members to start with `"> Where?"` / `"> Q?"`.
- [ ] **Step 2: Run** `uv run pytest test/test_io.py -q -k "WidgetPromptChoices or wait_for_user"`. Expected: FAIL on the first line.
- [ ] **Step 3: Implement.** `_ask` builds the `_QuestionBlock` once with `hint=None` and `default_marker=None` for the widget branch and passes it to `_AskWidget`; the final `> Question: answer` record is built from `block.question` plus colon as today. `_AskWidget.layout` calls `block.render(rc.make_repr_context(), rc.width, indent, cont)` whenever the width changes, keeps the lines, and lays out the inner widget and the error line below; `draw` writes the lines with `rc.write_text`. `_WaitForUserWidget` renders a block with only the question. The error line replaces the hardcoded `▲` with the theme decoration.
- [ ] **Step 4: Run** `uv run pytest test/test_io.py -q`. Expected: PASS.
- [ ] **Step 5: Refactor**: `_AskWidget` and `_WaitForUserWidget` share the block rendering through one small helper or a base class; the old `yuio.widget.Text(prompt)` members are gone.
- [ ] **Step 6: CHANGELOG.** ✨ the widget prompt is decorated and indented like the plain prompt, with the new theme paths named.
- [ ] **Step 7: Run** `poe test`, `poe lint`, `tox -e type-pyright`, `poe doc`. Expected: clean, no new Sphinx warnings.
- [ ] **Step 8: Commit**: `git commit -am "Render the widget prompt as the same question block"`.
