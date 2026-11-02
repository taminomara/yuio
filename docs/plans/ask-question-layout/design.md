# Design: One layout for a question

## Why

`yuio.io.ask` renders a question three different ways. On a plain line prompt it writes `> Question (hint) [default]: `,
with a listing under the question when the hint is too wide. In a widget it writes the bare question with no
decoration, then the input widget, then a help bar whose hint was cut to 50 columns as a string before the parser
ever saw it, so the F1 menu never shows the full hint. After the answer it prints `> Question: answer`, a shape the
user never saw while answering. `wait_for_user` has the same split between the two modes.

Underneath, `_ask` tracks the hint twice: `input_description` as a string and `hint_node` as a `yuio.desc` node, and
which of the two is set depends on the mode. A multiline question is measured as one line when deciding whether the
hint fits, the listing is written outside `SuspendOutput`, the listing note is pasted into the question in
parentheses where it is easy to miss, and no continuation indent is used anywhere, so a theme cannot give a question
a pane decoration.

This design gives a question one anatomy that both modes render, one hint value that flows from `_ask` to whichever
surface shows it, a `details` paragraph for callers whose explanation does not fit in the question, and theme paths
for the widget's decorations.

## The anatomy

A question is a block of lines under the `question` tag. The first line carries the decoration; every other line
carries the continuation indent, which is as wide as the decoration. A theme with a pane decoration such as `│ `
therefore frames the whole block.

```
> Which regions should the cluster run in?        question, wrapped, may be several lines
  Regions outside the EU need a signed DPA.       details, optional, wrapped
  (comma-separated)                               hint line: the note of a listing, or a hint that did not fit inline
  - eu-west-1                                     listing items
  - eu-central-1
  - us-east-1
> [eu-west-1] █                                   input line, always decorated
```

### Plain line prompt

The block is compact when there are no details and the hint, if any, fits on the last line of the wrapped question
together with the default marker and the colon. Compact is what `ask` prints today:

```
> Choose a logging level ({Warning|Info|Debug}) [Info]: █
> Continue? (yes/no) [yes]: █
```

Otherwise the block is expanded, and its lines come in this order:

1. The question alone, wrapped at the terminal width with the decoration as the first indent and the continuation
   indent for the rest. No colon is appended: the colon means "the input comes next", and here details or the hint
   stand between. A trailing colon the caller wrote is stripped as today; punctuation of the caller's own, such as a
   question mark, stays. Nothing about the input goes on this line: the hint and the default sit next to the input
   line, below the details.
2. The details, if given, wrapped the same way, in the `msg/text/details:question` color.
3. The hint, if any:
   - a listing: one continuation line with the note in parentheses, such as `(comma-separated)`, if the listing has
     a note, then the items from `Listing.body`, one per line, each starting with `- `;
   - anything else: one continuation line with the hint in parentheses.
4. The input line: the decoration, the default marker if there is a default, and a space. The decoration is written
   even when there is no default, so the input line is never blank.

Whether the block is compact is measured on the last wrapped question line, not on the whole question text.

The whole block, including the listing, is written inside the same `SuspendOutput` that guards reading the answer, so
a task line cannot interleave with it.

Expected renderings, at a width where each fits as described:

```
> Where? ({a|b|c}) █                      hint fits

> Where?                                  hint is a listing that does not fit, no note
  - a
  - b
  - c
> █

> Regions                                 listing with a note; no colon, the listing stands between
  (comma-separated)
  - aaa
  - bbb
> [aaa] █

> Where?                                  a hint that is not a listing and does not fit
  (<host>:<port>)
> █

> Regions                                 details force the expanded block; the hint goes above the input
  Regions outside the EU need a signed DPA.
  (comma-separated)
  - aaa
  - bbb
> [aaa] █
```

### Widget prompt

The widget shows the same block on top and leaves the inner widget alone. The inner widget may be an input, a choice
list, a grid, or anything a parser returns, so nothing is placed "on the input line"; the inner widget starts on the
line after the block.

```
> Which regions should the cluster run in?        question, wrapped with the widget's decoration and continuation
  Regions outside the EU need a signed DPA.       details
> eu-west-1█                                      inner widget, unchanged
▲ Can't parse 'x' as region                       error line, only after a failed parse
  {eu-west-1|eu-central-1|us-east-1|…} • f1 help  help bar, drawn by the widget framework as today
```

The hint is never inline in the widget: an input widget shows it in the help bar and in the F1 menu, a choice widget
shows the values themselves. Details show in both modes. The colon follows the same rule as on a plain prompt: it is
appended when the inner widget follows the question directly, and left out when details stand between.

```
> Choose a logging level:                 no details: the widget follows directly
> Info█

> Choose a logging level                  details stand between
  Debug is noisy.
> Info█
``` The error line keeps its position and its two-space
continuation indent, with its decoration coming from the theme (below). After the answer, `> Question: answer` is
printed as today, with the colon in every case, as a key and its value.

`wait_for_user` renders its prompt through the same block, so in widget mode it gets the decoration too.

## One hint value

`_ask` computes one value:

```python
hint: yuio.desc.Desc | None
```

It is `yuio.desc.Desc.of(input_description)` when the caller passed one, else the parser's `describe()` unless that
node `is_discardable()`. The string form of `input_description` is not kept. Where the hint goes is decided by the
renderer: inline, hint line, listing, help bar.

## Public API changes

### `ask(..., details=None)`

```python
def ask(msg, /, *args, parser=None, default=..., default_interactive=..., input_description=None,
        default_description=None, details: str | None = None)
```

`details` is colorized like `msg`: color tags are honored, `%` formatting is not applied because `args` belong to the
question. This is the same treatment `yuio.io.Task.comment` gives a comment with no arguments. It is printed under the
question in both modes and is never truncated. The `_Asker.__call__` overloads and the docstring gain the parameter.

### `Parser.widget` receives the node

```python
def widget(self, default, input_description: yuio.desc.Desc | None, default_description, /)
```

The second argument becomes the hint node instead of a string. `yuio.parse._secret_widget` and
`yuio.parse._WidgetResultMapper` take the node too, and the mapper adds it to the help data as is:

```python
super().help_data.with_action(group="Input Format", msg=self._input_description, prepend=True, prepend_group=True)
```

A node is a `yuio.string._StrBase`, so a third-party `widget` override that formats the argument with `str()` or
`%s` keeps working; one that annotated it as `str` needs its annotation changed. The CHANGELOG migration table gets a
row next to the `describe()` row.

### Help messages accept a node

In `yuio.widget`:

```python
HelpMsg: TypeAlias = str | yuio.desc.Desc
Action: TypeAlias = HelpMsg | tuple[ActionKeys, HelpMsg]
```

`_Help.inline_msg`, `_Help.long_msg`, the `help()` decorator, and `WidgetHelp.with_action(msg=, inline_msg=,
long_msg=)` take `HelpMsg`. A string is colorized as today, so tags keep working. A node is rendered through the repr
context, so its metavar and value colors apply.

Help bar. Inline items are prepared once per width in `__help_menu_layout_inline`, and that is where a node is
truncated. The string items keep their widths; the room left for the node is the bar width minus the `f1 help` entry
and its separator minus the widths of the string items and their separators. The node is replaced by
`node.truncate(ctx, room)`, and dropped when the result `is_ellipsis()`. String items that do not fit are dropped
whole, as today. The 50-column cap in `_ask` goes away.

F1 menu. A node renders whole and is wrapped by the menu like any message. A wide `{a|b|…}` set has no spaces and
wraps mid-set; that is accepted, because the menu is the place that lists everything.

Search in the help menu matches the pattern against `str(msg)`. The layout cache compares `WidgetHelp` by equality,
and nodes are frozen dataclasses, so the cache keeps working.

### Theme paths

Decorations, with defaults in both the unicode and ASCII tables:

| path                              | default | used for                                         |
| --------------------------------- | ------- | ------------------------------------------------ |
| `menu/question/decoration`        | `> `    | first line of the question block in a widget     |
| `menu/question/decoration_error`  | `▲ ` / `! ` | the error line, replacing the hardcoded `▲`  |

Colors:

| path                            | default                | used for                               |
| ------------------------------- | ---------------------- | -------------------------------------- |
| `menu/decoration:question`      | `msg/decoration:question` | the question decoration in a widget |
| `menu/decoration:question/error`| `msg/decoration:error` | the error decoration in a widget       |
| `menu/text:question`            | `msg/text:question`    | question text in a widget              |
| `menu/text/details:question`    | `secondary_color`      | details in a widget                    |
| `menu/text:question/error`      | `msg/text:error`       | the error line in a widget             |
| `msg/text/details:question`     | `secondary_color`      | details on a plain line prompt         |

The plain line prompt keeps `msg/decoration:question` and `msg/text:question` through the channel tag. The theme
documentation in `yuio/theme.py` lists the new paths next to the existing `menu/input` ones.

## Components

`yuio/io.py`

- A private helper builds the block from `question`, `details`, `hint`, `default_description`, `needs_colon`, the
  repr context, and the first and continuation indents. It returns the lines of the block and whether it is
  compact. Both modes call it; the plain mode gets its indents from `channel._get_indent("question", ctx)`, the
  widget from `menu/question/decoration`.
- `_ask` builds `hint`, then either prints the block through the channel and reads with the input line as the prompt,
  or hands the block to `_AskWidget`.
- `_AskWidget` draws the block's lines with `rc.write_text`, then the inner widget, then the error line with the
  theme's decoration. Its layout re-wraps when the width changes, the way `yuio.widget.Text` does.
- `_WaitForUserWidget` draws a block with only a question.
- `_report_skipped_question` is unchanged; it never showed the hint.

`yuio/parse.py`: `Parser.widget`, `_secret_widget`, `_WidgetResultMapper`, and every `widget` override change the
type of the second argument; no logic changes beyond the mapper.

`yuio/widget.py`: `HelpMsg`, the help data types, node rendering in the bar and the menu, truncation in the bar.

`yuio/theme.py`: the paths above and their docs.

`yuio/desc.py`: `Listing.body` lines start with `- ` instead of `  - `; the indent now comes from the block. `Listing.note` is unchanged.

## Behavior that must not change

- The compact plain prompt renders byte for byte as today.
- A caller-supplied `input_description` is never truncated on a plain line prompt. In the help bar it is a node like
  any other and truncates to the room the bar has; the F1 menu shows it whole.
- A discardable description shows nothing in either mode.
- Secret parsers do not echo and their hint is whatever `describe()` returns, a discardable `<secret>`.
- The skip report, the EOF fallback, and the retry loop on a parse error keep their messages.

## Tests

`test/test_io.py`

- `TestPlainPromptChoices`: the listing tests change their expected output to the note on its own line, for example
  `"> Where?\n  (space-separated)\n  - aaa\n  - bbb\n  - ccc\n> "`. New cases: a question that wraps to two lines
  with a hint that fits on the second line stays compact; a hint that is not a listing and does not fit goes on its
  own line in parentheses; `details` forces the expanded block in the stated order, with a short hint on its own line
  above the input and the default on the input line; the input line shows the
  decoration when there is no default; a pane-style theme with a two-character decoration indents every line of the
  block; the listing is written while output is suspended, pinned with a task running alongside.
- `TestWidgetPromptChoices`: screens start with `> Where?`; the long set truncates to the room the bar has rather than
  to 50 columns; a caller-supplied hint longer than the bar collapses by whole values in the bar and shows whole in
  the F1 menu; `details` appears under the question; an error line uses `menu/question/decoration_error`.
- `wait_for_user` in widget mode renders `> Press enter to continue`.

`test/test_widget.py`: `WidgetHelp.with_action` with a node in `inline_msg` and `long_msg`; the bar truncation
arithmetic at a width where a string item and the node compete for room; help menu search against a node.

`test/test_parse.py`: a parser whose `widget` override receives the node; the mapper's help data holds the node.

`test/test_theme.py`: the new paths resolve to their defaults.

## CHANGELOG

- 💥 `Parser.widget` receives a `yuio.desc` node as its input description. Migration row.
- 💥 The listing note of a plain prompt moves from the question line to its own line, and a non-listing hint that does
  not fit moves under the question too. A question followed by details or a listing gets no colon.
- ✨ `ask(details=)`.
- ✨ `WidgetHelp` messages accept `yuio.desc` nodes; the help bar truncates them to the room it has, the F1 menu shows
  them whole.
- ✨ The widget prompt is decorated and indented like the plain prompt; new theme paths listed above.
- 🐛 A multiline question measures its last line when placing the hint; the listing is written inside the suspended
  output; the input line is decorated when there is no default.

## Out of scope

- Changing what `describe()` returns or how `yuio.desc` nodes render.
- Wrapping a wide set by whole values in the F1 menu.
- Markdown in `details`.
