# Audit: colour and decoration paths in `yuio/widget.py`

Read-only inventory of the working tree at `297e775` (branch `feat/theme-scopes-and-selectors`).
Every line number is in `yuio/widget.py` unless another file is named.

Notation used below:

- `[c: path]` is a colour path, `[d: path]` is a decoration path.
- `{status}`, `{tag}`, `{key}` are parts built at run time; `{decoration_path}` and the like are constructor parameters.
- "exact" means the string is a key of a theme table in `yuio/theme.py`. "falls back" means the lookup lands on a shorter prefix (`theme.py:1224-1246`).
- Three lookup facts that matter when reading the tree:
  - A colour lookup merges every location prefix with every context prefix (`theme.py:1229-1246`). `menu/text/comment:choice/normal/dir` therefore also picks up `menu/text`, `menu/text:choice/normal/dir` and `menu/text/comment`.
  - A decoration lookup is a flat dictionary `get` with `""` as the default (`theme.py:1072-1081`). There is no prefix fallback and no `:context`.
  - The render context keeps the current colour as one escape-code string (`_frame_cursor_color`, line 539). It holds no path and no stack.

## 1. Things drawn

### 1.1 What `Widget.run` puts on screen (lines 1497-1562)

```
Top-level widget run
├─ normal screen
│  ├─ widget body (frame at 0,0)                                    any widget from 1.2
│  └─ inline help bar, one row under the body (1826-1861)
│     ├─ per action, as many as fit the width
│     │  ├─ column separator " • " (literal, 1853)                  [c: menu/text/help_sep:help]
│     │  ├─ key names joined by "/" (literal, 1847)                 [name c: menu/text/help_key:help]
│     │  │                                                          ["/" c: menu/text/help_sep:help]
│     │  │                                                          [name text d: menu/help/key/{key}, modifiers d: menu/help/key/shift, .../ctrl, .../alt]
│     │  ├─ one-column gap (cursor move, cells not painted, 1850)
│     │  └─ title, first paragraph of the message
│     │     ├─ string, action has keys      [default c: menu/text/help_msg:help; colour tags and backticks on top, via yuio.string.colorize]
│     │     ├─ string, action has no keys   [default c: menu/text/help_info:help; same]
│     │     └─ yuio.desc.Desc node, truncated to the room left, own colours stripped  [c: menu/text/help_info:help]
│     └─ tail: separator                                            [c: menu/text/help_sep:help]
│              F1 key name                                          [d: menu/help/key/f1] [c: menu/text/help_key:help]
│              word "help" (literal, 1861)                          [c: menu/text/help_msg:help]
└─ help screen (F1; alternate buffer; drawn instead of the body) (1740-1787)
   ├─ empty state: "No actions to display" (literal)                [c: menu/decoration:help_menu]
   ├─ per group
   │  ├─ group title (plain text)                                   [c: menu/text/heading:help_menu]
   │  └─ per action
   │     ├─ key column, right-aligned to 10 columns, own row if wider
   │     │     key name                                             [c: menu/text/help_key:help_menu] [d: menu/help/key/{key} and modifiers]
   │     │     "/" between names (literal, 1767)                    [c: menu/text/help_sep:help_menu]
   │     └─ message lines, wrapped at min(width, 90) - 12
   │        ├─ string: no default colour (Color.NONE); colour tags and backticks via yuio.string.colorize
   │        └─ Desc node with a listing: "(note)" in Color.NONE, then the listing lines with yuio.desc colours;
   │           Desc node without a listing: ctx.str(node), own colours kept
   │  built-in groups "Other Actions" and "Legend" (1876-1921): key labels built from
   │     [d: menu/help/key/f1, .../ctrl, .../alt, .../shift, .../enter, .../backspace] plus literal "l", "c", "..."
   └─ footer, last row
      ├─ prompt glyph                                               [d: menu/help/decoration] [c: menu/decoration:help_menu]
      │     rest of the row blank, colour reset (1785-1786)
      └─ or, while searching: Input(decoration_path="menu/input/decoration_search") (1678-1680), see 1.2
```

### 1.2 Widgets defined in `yuio/widget.py`

```
Line (2597-2652), one row
├─ decoration, optional                [d: {decoration_path}] [c: {decoration_color_path}, default menu/decoration]
└─ text = ctx.str(colorable)           no path; colours arrive inside the colorable

Text (2655-2719), wrapped rows
├─ decoration, optional                [d: {decoration_path}] [c: {decoration_color_path}, default menu/decoration]
└─ text rows, continuation rows start under the first text column; no path

Input (2842-3436)
├─ decoration                          [d: {decoration_path}, default menu/input/decoration] [c: menu/decoration:input]
├─ entered text                        [c: menu/text:input]
│  ├─ control character shown by name ("<NUL>", "\t", "<NBSP>", table at 2722-2789)   [c: menu/text/esc:input]
│  └─ error region (err_region)        [c: menu/text/error:input]
├─ placeholder, only when the text is empty                         [c: menu/text/placeholder:input]
└─ terminal cursor, positioned with rc.set_final_pos (3396); not coloured

SecretInput (3439-3478) = Input, except
└─ entered text is "*" times the length (literal, 3478)             no path: Color.NONE; error region not shown

Grid (3539-4008)
├─ empty state: "No options to display" (literal, 3826)             [c: menu/decoration:choice]
├─ item, one per option on the current page, laid out in columns (3883-4000)
│  ├─ active marker                    [d: {active_item_decoration_path}] [c: menu/decoration:choice/active/{tag}]
│  │     on other items: blanks of the same width                   [c: menu/text:choice/normal/{tag}]
│  ├─ selected marker or deselected marker, padded to equal width
│  │                                   [d: {selected_item_decoration_path} or {deselected_item_decoration_path}]
│  │                                   [c: menu/decoration:choice/{status}/{tag}]
│  ├─ prefix                           [c: menu/text/prefix:choice/{status}/{tag}]
│  ├─ text                             [c: menu/text:choice/{status}/{tag}]
│  ├─ suffix                           [c: menu/text/suffix:choice/{status}/{tag}]
│  ├─ padding up to the comment        [c: menu/text:choice/{status}/{tag}]
│  └─ comment
│     ├─ " [" and "]" (literals, 3994, 4000)                        [c: menu/decoration/comment:choice/{status}/{tag}]
│     └─ comment text                  [c: menu/text/comment:choice/{status}/{tag}]
└─ status line "Page N of M", only with more than one page (3859-3870)
   ├─ "Page ", " of " (literals)       [c: menu/text:choice/status_line]
   └─ N, M                             [c: menu/text:choice/status_line/number]

Choice (4011-4174) = VerticalLayout
├─ Grid                                active marker path from {active_item_decoration_path}
└─ Input, only while searching         placeholder "Filter options..."; decoration path from {search_bar_decoration_path}

Multiselect (4177-4341) = VerticalLayout
├─ Grid                                active, selected and deselected marker paths from the constructor
└─ Input, only while searching         as in Choice

InputWithCompletion (4344-4565) = VerticalLayout
├─ Input                               decoration path from {decoration_path}
└─ Grid(min_rows=None), only while completions are open
      each Option carries prefix, suffix, comment and color_tag of a yuio.complete.Completion (4433-4440)

VerticalLayout (2455-2581)   stacks children; each child drawn in its own frame (2571)
Map, Apply (4568-4650)       draw the wrapped widget unchanged (4607-4608)
Empty (2584-2594)            draws nothing

Task (4653-5040), one row, Task._draw_task (4923-4935)
├─ leading indicator, exactly one of
│  ├─ static symbol, status is not running       [d: spinner/static_symbol] [c: task/decoration:{status}]
│  ├─ spinner frame, running without progress    [d: spinner/pattern, one character picked by rc.spinner_state] [c: task/decoration:running]
│  └─ progress bar, running with progress
│     ├─ start cap                     [d: progress_bar/start_symbol] [c: task/progressbar:running]
│     ├─ done cells                    [d: progress_bar/done_symbol]
│     │                                [c: per-cell gradient from task/progressbar/done/start to task/progressbar/done/end]
│     ├─ transition cell               [d: progress_bar/transition_pattern, one character picked by fill] [c: done gradient]
│     ├─ pending cells                 [d: progress_bar/pending_symbol]
│     │                                [c: per-cell gradient from task/progressbar/pending/start to task/progressbar/pending/end]
│     └─ end cap                       [d: progress_bar/end_symbol] [c: task/progressbar:running]
├─ one space (literal, 5037)           [c: task:{status}]
├─ message, colour tags allowed        [default c: task/heading:{status}]
├─ status is not running: " - " (literal)        [c: task:{status}]
│                         status word "done", "error" or "pending"  [c: task/progress:{status}]
├─ running with progress: " - " (literal)        [c: task:running]
│                         done figure            [c: task/progress:running]
│                         "/" (literal)          [c: task:running]
│                         total figure           [c: task/progress:running]
└─ running with a comment: " - " (literal)       [c: task:running]
                           comment, colour tags allowed             [default c: task/comment:running]

Task as a printed line, Task._format_task (4862-4883), reached through __colorized_str__ (5039-5040)
├─ decoration                          [d: task] [c: task/decoration:{status}]
├─ message                             [default c: task/heading:{status}]
└─ " - " (literal)                     [c: task:{status}]
   status word, including "running"    [c: task/progress:{status}]

LogTask (5043-5096) = Task row, then up to max_lines rows
└─ log row: a ColorizedString rendered by the caller; no path here (5096)
```

### 1.3 Where these sit at run time in the rest of `yuio/`

Named for nesting only; the files belong to other audits.

```
yuio.io ask -> _AskWidget (io.py:1848-1883) = VerticalLayout
├─ Text "question"       [d: menu/question/decoration] [c: menu/decoration:question]; text is io._QuestionBlock (io.py:1832-1837)
├─ inner widget returned by parser.widget() (yuio/parse.py)
│  ├─ _WidgetResultMapper (a Map) around Input, InputWithCompletion or SecretInput (parse.py:1452-1466, 3936-3950, 4534-4548, 5816-5825)
│  ├─ Choice (parse.py:2273, 2433, 5020, 5655)
│  ├─ Map(Multiselect) (parse.py:4056)
│  └─ Map(...) or Apply(...) around any of the above (parse.py:1754, 1992)
├─ Text "error", after a failed parse   [d: menu/question/decoration_error] [c: menu/decoration:question/error]
│                                       text is WithBaseColor(error, base_color="menu/text:question/error") (io.py:1840-1845)
└─ plus the inline help bar or the help screen from 1.1, built from the inner widget's help_data (io.py:1881-1883)

yuio.io wait_for_user -> _WaitForUserWidget (io.py:2246-2261)
└─ Text "question", same parameters as above

yuio.io task display -> _TaskTree (io.py:4861-5047), drawn into a long-lived RenderContext (io.py:5173, 5533-5535)
├─ Task, LogTask, Empty, or a custom TaskBase widget; each in a frame indented (level - 1) * 2 columns (io.py:5042)
└─ Line "+N more" when rows are hidden; its text is pre-coloured with task/hole/num and task/hole (io.py:4952-5012)

yuio.io Task.set_status when the tree is not displayed -> raw(self._widget) (io.py:4375)
└─ Task as a printed line
```

The same widget under several containers:

| Widget | Containers |
| --- | --- |
| Input | question of `ask` (through `_WidgetResultMapper`); search row of Choice (4083); search row of Multiselect (4242); top row of InputWithCompletion (4366); footer of the help screen (1678) |
| SecretInput | question of `ask` (parse.py:5821) |
| Grid | Choice (4086); Multiselect (4245); completion list of InputWithCompletion (4367) |
| Text | question in `_AskWidget` and `_WaitForUserWidget`; error in `_AskWidget` |
| Line | hidden-rows marker in `_TaskTree` |
| Task, LogTask | `_TaskTree` at any depth; also printed as a log line |
| key names | inline help bar; help screen key column; help screen "Legend" and "Other Actions" groups |
| help message | inline help bar (title only); help screen (full text) |
| Desc description | inline help bar (stripped); help screen (listing). In widget mode the question itself gets no hint (`io.py:1954`); only the non-widget prompt prints it (`io.py:1816-1818`) |

## 2. Axes of variation

| # | Axis | Values | Closed or open | How it is encoded today | Where |
| --- | --- | --- | --- | --- | --- |
| 1 | Task status | `pending`, `running`, `done`, `error` | Closed: enum `Task.Status` (4659-4687) | `:{status}` context suffix on `task`, `task/decoration`, `task/heading`, `task/progress`, `task/comment`, `task/progressbar`. Also a code branch that picks the glyph source and the text | 4873-4881, 4897, 4917, 4933-4956, 4977, 4985, 5004, 5033, 5036 |
| 2 | Task progress known | unknown, known | Closed (`self._progress is None`) | Code branch only: spinner or bar (4979-4989). Not in any path | 4976-5034 |
| 3 | Progress-bar cell kind | start cap, done, transition, pending, end cap | Closed | Location segments `done` and `pending` for colour; separate decoration names `progress_bar/start_symbol`, `done_symbol`, `transition_pattern`, `pending_symbol`, `end_symbol` | 4965-5034 |
| 4 | Progress-bar cell position | 0..1 along the bar | Continuous | Two paths per kind, `.../start` and `.../end`, interpolated with `Color.lerp`; the result is set with `rc.set_color`, not a path | 5007-5031 |
| 5 | Spinner frame | index into the pattern string | Open (pattern length) | Time-driven index into decoration `spinner/pattern` | 4986-4988, 1204-1207 |
| 6 | Task output form | live row, printed line | Closed | Two functions: `_draw_task` and `_format_task`; different leading glyph (`spinner/static_symbol` or the bar, against decoration `task`) | 4862-4883, 4923-4935 |
| 7 | Grid item active | `normal`, `active` | Closed: two literals (3938-3941) | First context segment after `choice`: `:choice/{status}/...` | 3949-3999 |
| 8 | Grid item selected | selected, not selected | Closed: `Option.selected` bool (3532) | Overwrites the colour tag with the literal `selected` (3943-3944), so it shares the last context segment with axis 9. Also picks the marker decoration path (3955-3967) | 3943-3967 |
| 9 | Grid item colour tag | `none` (default, 3489-3490), `dir`, `symlink`, `exec`, `file`, `socket`, `pipe`, `block_device`, `char_device`, `corrected`, `original`; any string | Open: `Option.color_tag` (3522), fed from `Completion.group_color_tag` (4439) and `CompletionCollector.add(color_tag=)` | Last context segment: `:choice/{status}/{color_tag}` | 3946-3999 |
| 10 | Grid item part | marker, prefix, text, suffix, comment bracket, comment text | Closed | Location segments: `menu/decoration`, `menu/text/prefix`, `menu/text`, `menu/text/suffix`, `menu/decoration/comment`, `menu/text/comment` | 3949-3999 |
| 11 | Grid state | has options, empty, paged | Closed | Code branches with their own paths: `menu/decoration:choice` (empty), `menu/text:choice/status_line` and `.../number` (paged) | 3824-3827, 3859-3870 |
| 12 | Grid marker set | active only; active plus selected and deselected | Open: three decoration path parameters | Separate decoration paths handed in by the container | 3566-3568, 4086-4088, 4245-4250, 4367-4369 |
| 13 | Input content | empty (placeholder), text | Closed | Location segment `placeholder`: `menu/text/placeholder:input` against `menu/text:input` | 3357-3377 |
| 14 | Input character class | normal, control character, inside the error region | Closed | Location segments: `menu/text`, `menu/text/esc`, `menu/text/error`, all with `:input` | 3360-3362, 3398-3409 |
| 15 | Input role | plain prompt, search prompt | Open: `decoration_path` string | Separate decoration path: `menu/input/decoration` against `menu/input/decoration_search`. The colour path does not change | 2920, 1679, 4071, 4230 |
| 16 | Input secrecy | plain, secret | Closed: subclass `SecretInput` | Subclass override of `_prepare_display_text`; no path | 3475-3478 |
| 17 | Help location | inline bar, help screen | Closed | Context suffix: `:help` against `:help_menu` on `menu/text/help_key` and `menu/text/help_sep` | 1763-1765, 1838-1857 |
| 18 | Help item has keys | with keys, without keys | Closed | Location segment, bar only: `menu/text/help_msg:help` against `menu/text/help_info:help` | 1803-1805 |
| 19 | Help message type | string with colour tags, `yuio.desc.Desc` node | Closed (`HelpMsg` alias, 2199) | Code branch: `colorize` with a default colour, or strip and recolour (bar); `colorize` without a default, or listing (screen) | 1802-1822, 2076-2100 |
| 20 | Help screen state | list, empty, searching | Closed | Code branches | 1743-1746, 1777-1787 |
| 21 | Key identity | 27 `Key` members; the word `space`; any single character | Closed for `Key` (214-380), open for characters | Last segment of the decoration path `menu/help/key/{key}`; falls back to the raw key text when the lookup is empty (2013) | 1980-2013 |
| 22 | Key modifiers | shift, ctrl, alt, any combination | Closed | One decoration each, concatenated in the fixed order shift, ctrl, alt | 2004-2011 |
| 23 | Line and Text decoration kind | none; question; error; anything else | Open: two path parameters | Two separate caller-supplied paths: decoration and its colour | 2615-2616, 2674-2675 |
| 24 | Inline markup inside a message | any `<c path>` tag; backtick code span | Open | Colour tags name paths directly; backticks map to `code` or `flag` in `yuio.string.colorize` (`string.py:1746-1763`) | 2080, 4894, 4914 |
| 25 | Unicode or ASCII terminal | unicode, ASCII | Closed: `term.is_unicode` | Picks the decoration table, not the path (856) | 850-856 |
| 26 | Terminal colour support | `ColorSupport` levels | Closed | `Color.as_code(color_support)` when the colour is stored (830-831, 840, 926, 937) | 824-840 |
| 27 | Theme numbers | `progress_bar_width`, `spinner_update_rate_ms` | Open integers | Theme attributes, not paths (`theme.py:843, 849`) | 4968, 1129, 1207 |
| 28 | Debug mode | off, on (`yuio._debug`) | Closed | Hard-coded colour, no path | 1290-1302 |

There is no disabled, read-only or focused state anywhere in the file (grep for `disabled|readonly|focus` finds one unrelated comment at 2946).

## 3. Caller-supplied styling

Callers were searched across all of `yuio/`. "Default" means the caller passes nothing.

### 3.1 `RenderContext` (470-1355)

| API | Takes | Callers in `yuio/` | Values passed |
| --- | --- | --- | --- |
| `RenderContext(term, theme)` (491) | theme object | `widget.py:1509`; `io.py:5173`, `io.py:5214` | the session theme |
| `set_color_path(path)` (824-832) | colour path string | 42 calls, all in `widget.py` | every literal and f-string in section 6; the parameter values `{decoration_color_path}` at 2645 and 2717. No caller outside `widget.py` |
| `set_color(color)` (834-840) | `Color` object | `widget.py:5013`, `5017`, `5030` | gradient colours computed from four `task/progressbar/...` paths |
| `reset_color()` (842-848) | nothing | `widget.py:1785` | terminal default |
| `get_msg_decoration(name)` (850-856) | decoration path string | 34 calls, all in `widget.py` | every literal in section 6; the parameter values at 2643, 2703, 3343, 3388, 3784-3792, 3890-3900 |
| `write(text)`, `write_text(lines)` (858, 1021) | plain string or `ColorizedString` | 67 and 4 textual matches in `widget.py` (13 and 1 of them in docstrings); no caller outside | a plain string keeps the current colour (911); a `ColorizedString` brings its own colours, which replace the current colour and stay set afterwards (925-926, 936-938) |
| `theme` property (583) | n/a | `rc.theme.get_color(...)` at `widget.py:3360-3362`, `3371`, `5008-5009`, `5025-5026`; `io.py:4952-4953` | literal paths, see section 6; io.py passes `task/hole` and `task/hole/num` |
| `make_repr_context(...)` (1085) | n/a | `widget.py:1727`, `1796`, `2649`, `2705`, `4918`, `4930` | builds the `yuio.string.ReprContext` that resolves colour tags and `ctx.get_color` |

### 3.2 Widget constructors and methods

| Parameter | Default | Call site | Value passed |
| --- | --- | --- | --- |
| `Line(text)` (2612) | n/a | `io.py:4969`, `4985`, `5002` | `ColorizedString(hole_num_color, "+", N, hole_color, " more")`, colours from `task/hole/num` and `task/hole` (`io.py:4952-4953`) |
| `Line(decoration_path=)` (2615) | `None` | `io.py:4969`, `4985`, `5002` | default (no decoration) |
| `Line(decoration_color_path=)` (2616) | `"menu/decoration"` | same three | default |
| `Text(text)` (2671) | n/a | `io.py:1833` | `_QuestionBlock` (colours `menu/text:question`, `menu/text/details:question` chosen in `io.py:1949-1956`) |
| | | `io.py:1841` | `WithBaseColor(error, base_color="menu/text:question/error")` |
| `Text(decoration_path=)` (2674) | `None` | `io.py:1835` | `"menu/question/decoration"` |
| | | `io.py:1843` | `"menu/question/decoration_error"` |
| `Text(decoration_color_path=)` (2675) | `"menu/decoration"` | `io.py:1836` | `"menu/decoration:question"` |
| | | `io.py:1844` | `"menu/decoration:question/error"` |
| `Input(decoration_path=)` (2920) | `"menu/input/decoration"` | `widget.py:1678-1680` (help screen search) | `"menu/input/decoration_search"` |
| | | `widget.py:4083-4085` (Choice) | `search_bar_decoration_path` |
| | | `widget.py:4242-4244` (Multiselect) | `search_bar_decoration_path` |
| | | `widget.py:4366` (InputWithCompletion) | `decoration_path` |
| | | `widget.py:3466-3473` (SecretInput) | `decoration_path` |
| | | `parse.py:1462`, `3946`, `4544` | default |
| `Input(placeholder=)` (2919) | `""` | `widget.py:4084`, `4243` | `"Filter options..."` |
| | | `parse.py:1463`, `3947`, `4545` | `default_description or ""` |
| `Input.err_region` setter (2991) | `None` | `parse.py:5792`, `5794` | `None` or the error span of a `ParsingError` |
| `SecretInput(decoration_path=)` (3464) | `"menu/input/decoration"` | `parse.py:5821-5823` | default |
| `Grid(active_item_decoration_path=)` (3566) | `"menu/choice/decoration/active_item"` | `widget.py:4086-4088` (Choice) | `active_item_decoration_path` |
| | | `widget.py:4245-4250` (Multiselect) | `active_item_decoration_path` |
| | | `widget.py:4367-4369` (InputWithCompletion) | `active_item_decoration_path` |
| `Grid(selected_item_decoration_path=)` (3567) | `""` | `widget.py:4248` (Multiselect) | `selected_item_decoration_path` |
| | | Choice, InputWithCompletion | default `""` |
| `Grid(deselected_item_decoration_path=)` (3568) | `""` | `widget.py:4249` (Multiselect) | `deselected_item_decoration_path` |
| | | Choice, InputWithCompletion | default `""` |
| `Choice(search_bar_decoration_path=)` (4071) | `"menu/input/decoration_search"` | `parse.py:2273`, `2433`, `5020`, `5655` | default |
| `Choice(active_item_decoration_path=)` (4072) | `"menu/choice/decoration/active_item"` | same four | default |
| `Multiselect(search_bar_decoration_path=)` (4230) | `"menu/input/decoration_search"` | `parse.py:4056` | default |
| `Multiselect(active_item_decoration_path=)` (4231) | `"menu/choice/decoration/active_item"` | `parse.py:4056` | default |
| `Multiselect(selected_item_decoration_path=)` (4232) | `"menu/choice/decoration/selected_item"` | `parse.py:4056` | default |
| `Multiselect(deselected_item_decoration_path=)` (4233) | `"menu/choice/decoration/deselected_item"` | `parse.py:4056` | default |
| `InputWithCompletion(decoration_path=)` (4361) | `"menu/input/decoration"` | `parse.py:1457`, `3941`, `4539` | default |
| `InputWithCompletion(active_item_decoration_path=)` (4362) | `"menu/choice/decoration/active_item"` | same three | default |
| `Option(color_tag=)` (3522) | `None`, stored as `"none"` (3489-3490) | `widget.py:4433-4440` | `c.group_color_tag` of each completion |
| | | `parse.py:2239-2240`, `2259-2260`, `2269`, `2395-2397`, `2429`, `5014-5016`, `5623`, `5651` | default |
| `Option.selected` (3532) | `False` | `widget.py:4268` | toggled by the user in Multiselect |
| `Completion.group_color_tag` (`complete.py:182`), the source of `color_tag` | `None` | `complete.py:616` | `None` |
| | | `complete.py:673`, `705` | `"corrected"`, `"original"` |
| | | `complete.py:1067`, `1068`, `1071` | `"dir"` |
| | | `complete.py:1076-1083` | `"symlink"` or `"dir"` |
| | | `complete.py:1089-1114` | `None`, `"symlink"`, `"exec"`, `"file"`, `"socket"`, `"pipe"`, `"block_device"`, `"char_device"` |
| | | `complete.py:909`; `git.py:1345`, `1351`, `1355`, `1359` | `add_group()` without `color_tag`, so `None` |
| `Task(msg, *args, comment=)` (4689-4695) | n/a | `io.py:4008`, `io.py:4653-4655` | user message and comment; both may contain colour tags and backticks |
| `Task.comment(comment, *args)` (4846) | n/a | `io.py:4353` | user string |
| `Task.status` attribute (4706) | `PENDING` | `io.py:4369` | a `Task.Status` member |
| `LogTask.append_log_line(line)` (5074) | n/a | `io.py:4536` | message lines with base colour `task/log` and a pane indent built from decoration `task/log` (`io.py:4503-4526`) |
| `_render_help_msg(msg, ctx, default_color)` (2076-2078) | `None` | `widget.py:1806` | `"menu/text/help_msg:help"` or `"menu/text/help_info:help"` (1803-1805) |
| | | `widget.py:2092` | default |
| `_replace_special_symbols(text, esc_color, n_color)` (2794) | n/a | `widget.py:3404`, `3406`, `3408` | colours of `menu/text/esc:input` and `menu/text:input` |
| | | `widget.py:3405` | colours of `menu/text/esc:input` and `menu/text/error:input` |
| `Input._prepare_display_text(text, esc_color, n_color, err_color)` (3398) | n/a | `widget.py:3358-3363` | colours of `menu/text/esc:input`, `menu/text:input`, `menu/text/error:input` |
| `help(group=, inline_msg=, long_msg=, msg=)` (2128-2134) and handler docstrings | n/a | 37 bound handlers in `widget.py` (Input 19, Grid 8, Choice 3, Multiselect 4, InputWithCompletion 3), 33 of them with a message | plain words such as `"up"`, `"accept"`, `"previous item"`; none contains a colour tag or a backtick |
| `WidgetHelp.with_action(..., msg=, inline_msg=, long_msg=)` (2240-2249) | n/a | `widget.py:1877-1920` | six key labels built from decorations; messages `"toggle help menu"`, `"refresh screen"`, `"send interrupt signal"`, and five with backticks: ``"means `Ctrl+...`"`` and similar |
| | | `widget.py:3416-3434` | `"accept"`, `"new line"`, `"go to error"` |
| | | `widget.py:4004-4008` | keys `"1..9"`, `"a..z"`; `"quick select"` |
| | | `parse.py:5801-5806` | `group="Input Format"`, `msg=self._input_description` (a `yuio.desc.Desc` or `None`) |
| `Widget.run(term, theme)` (1497) | n/a | `io.py:1969`, `io.py:2308` | `ctx.theme` |

## 4. How surroundings affect style today

### 4.1 Nothing is inherited through the render context

- Entering a frame resets the current colour to the terminal default and leaving it restores the outer one (734, 745). `VerticalLayout.draw` (2571), `Widget.run` (1522-1537) and `_TaskTree.draw` (`io.py:5042`) all draw children in frames, so a child never starts from its container's colour.
- The current colour is an escape-code string (539, 830-832). A child cannot ask what it is drawn inside: there is no path, context or widget stack on the render context.
- A plain string written with `rc.write` takes the current colour (910-911). A `ColorizedString` always starts with a colour of its own, `Color.NONE` if nothing else (`string.py:719-721`, `837-839`), so it discards whatever `set_color_path` set before it. `Line.draw` (2645-2652) and `Text.draw` (2717-2719) therefore never tint the text with the decoration colour.
- After a `ColorizedString` is written, its last colour stays current (925-926, 936-938). Every following plain write in the file sets a path first, so no visible leak was found.

### 4.2 Context suffixes are fixed per widget class, not per container

| Widget | Suffix it always uses | Containers it appears in | Effect |
| --- | --- | --- | --- |
| Input | `:input` (3360-3362, 3371, 3389) | question, Choice search row, Multiselect search row, InputWithCompletion, help screen footer | Same colours everywhere. A theme cannot colour the help-screen search box differently from the answer box |
| Grid | `:choice/...` (3825, 3863-3869, 3949-3999) | Choice, Multiselect, completion list | Same colours everywhere. The completion list is told apart only by the colour tags its options carry |
| Task | `:{status}` (4873-5036) | task tree at any depth, printed log line | Depth changes only the indent (`io.py:5042`) |

### 4.3 One component, two path sets, chosen by where it is drawn

| Thing | Inline help bar | Help screen | Lines |
| --- | --- | --- | --- |
| key name | `menu/text/help_key:help` | `menu/text/help_key:help_menu` | 1845, 1857; 1765 |
| separator between key names | `menu/text/help_sep:help` | `menu/text/help_sep:help_menu` | 1843; 1763 |
| message, string | default colour `menu/text/help_msg:help` or `menu/text/help_info:help`, tags on top | no default colour, tags on `Color.NONE` | 1803-1806; 2092 |
| message, Desc node | truncated, colours stripped, `menu/text/help_info:help` | full listing, own colours | 1814-1821; 2090-2100 |
| group title | not shown | `menu/text/heading:help_menu` | 1751 |

The widget whose help is shown makes no difference: the bar and the screen use the same paths for Input, Choice and the rest.

### 4.4 Colours stripped or replaced

- Inline help bar, Desc title: `str(ctx.str(node))` drops every colour of the node and the plain text is recoloured with `menu/text/help_info:help` (1818-1821). The comment at 1818 gives the reason: "The node's own colors are too loud for the bar." String titles are not stripped; their colour tags and backticks still apply over the default colour (1806, 2080-2082).
- Desc title with keys: a string title with keys gets `help_msg`, a Desc title always gets `help_info`, keys or not (1803-1805 against 1820).
- `SecretInput._prepare_display_text` ignores the three colours it is handed and returns an uncoloured string (3475-3478).
- Help screen footer: `rc.reset_color()` before the blank fill (1785).

### 4.5 Base or default colours handed down

- `_render_help_msg(title, ctx, title_color)` passes a path as `default_color` into `yuio.string.colorize` (1806, 2080-2082); nested tags are merged on top of it (`string.py:1747`).
- `_render_help_msg` on a Desc node calls `ctx.str(msg).with_base_color(ctx.to_color(default_color))` (2083). The only caller that reaches this branch passes no colour (2092), so the base colour is always `Color.NONE` and the call returns the string unchanged (`string.py:1027-1028`).
- Task message and comment: `default_color=f"task/heading:{status}"` and `f"task/comment:{status}"` (4897, 4917).
- Input: three resolved `Color` objects are passed down to `_prepare_display_text` and `_replace_special_symbols` (3358-3363, 3404-3408). Inside the error region a control character keeps the plain escape colour; the two are not merged (3405, 2800).
- From outside the file: the error text arrives wrapped in `WithBaseColor(..., base_color="menu/text:question/error")` (`io.py:1842`); log rows arrive with base colour `task/log` (`io.py:4526`); hidden-row markers arrive pre-coloured (`io.py:4969-4977`).

### 4.6 Containers that choose paths for a child

- Line and Text take both the decoration path and its colour path from the caller (2615-2616, 2674-2675). `io.py` uses this to tell a question from an error (`io.py:1835-1836`, `1843-1844`).
- Input takes the decoration path only; the decoration colour stays `menu/decoration:input` (3389). The help screen passes `menu/input/decoration_search` (1679); Choice and Multiselect pass their `search_bar_decoration_path`, which defaults to the same string (4071, 4084, 4230, 4243).
- Grid takes three decoration paths; the colours stay `menu/decoration:choice/...`. Multiselect is the only container that passes the selected and deselected markers (4247-4249).
- An option's `selected` flag replaces its colour tag (3943-3946), so a selected directory in a Multiselect is looked up as `.../selected`, not `.../dir`.

### 4.7 Surroundings expressed through path prefixes

A sub-part inherits from its parent part under the same context, because the lookup merges every location prefix (`theme.py:1229-1235`). With the default theme:

- `menu/text/comment:choice/normal/block_device` is bold, because `menu/text:choice/normal/block_device` is `cyan bold` (`theme.py:1736`) and `menu/text/comment` only sets the foreground (`theme.py:1727`).
- `menu/text/prefix:choice/normal/block_device` and `.../char_device` are bold for the same reason, with the foreground reset by `menu/text/prefix:choice/normal` (`theme.py:1742`).
- `menu/decoration/comment:choice/normal/selected` and `.../active/selected` are bold through `menu/decoration:choice/{status}/selected` (`theme.py:1758-1759`).

### 4.8 The same task, drawn two ways

- Live row (`_draw_task`): leading glyph from `spinner/static_symbol`, `spinner/pattern` or the bar; the status word is omitted while running (4943-4957).
- Printed line (`_format_task`): leading glyph from decoration `task`; the status word is always printed, `running` included (4872-4881).

## 5. Oddities

### 5.1 Paths looked up that are not keys in `yuio/theme.py`

Colour paths. "Lands on" is the longest defined prefix the default theme resolves through.

| Path looked up | Site | Exact key? | Lands on |
| --- | --- | --- | --- |
| `menu/decoration:help_menu` | 1744, 1783 | no | `menu/decoration` (`theme.py:1753`); documented at `theme.py:318` |
| `menu/text/heading:help_menu` | 1751 | no | `menu/text/heading` (`theme.py:1715`); documented at `theme.py:315` |
| `menu/text:input` | 3361 | no | `menu/text` (`theme.py:1714`) |
| `menu/text/esc:input` | 3360 | no | `menu/text/esc` (`theme.py:1725`) |
| `menu/text/error:input` | 3362 | no | `menu/text/error` (`theme.py:1726`) |
| `menu/text/placeholder:input` | 3371 | no | `menu/text/placeholder` (`theme.py:1752`) |
| `menu/decoration:input` | 3389 | no | `menu/decoration` |
| `menu/decoration:choice` | 3825 | no | `menu/decoration` |
| `menu/decoration:choice/active/{tag}` | 3949, 3956, 3962 | only `.../active/selected` (`theme.py:1759`) | `menu/decoration` |
| `menu/decoration:choice/normal/{tag}` | 3956, 3962 | only `.../normal/selected` (`theme.py:1758`) | `menu/decoration:choice/normal` (`theme.py:1757`) |
| `menu/text:choice/normal/{tag}` | 3952, 3971, 3978 | `selected`, `dir`, `exec`, `symlink`, `socket`, `pipe`, `block_device`, `char_device` (`theme.py:1730-1737`) | `menu/text` for `none`, `file`, `original`, `corrected` |
| `menu/text:choice/active/{tag}` | 3971, 3978 | only `selected` (`theme.py:1729`) | `menu/text:choice/active` (`theme.py:1728`) for every other tag |
| `menu/text/prefix:choice/{status}/{tag}`, `menu/text/suffix:...` | 3969, 3973 | only `selected` (`theme.py:1743`, `1745`, `1747`, `1749`) | `menu/text/prefix:choice/{status}` and the suffix twin (`theme.py:1742`, `1744`, `1746`, `1748`) |
| `menu/decoration/comment:choice/{status}/{tag}` | 3991-3993, 3997-3999 | none | `menu/decoration/comment` (`theme.py:1754`) |
| `menu/text/comment:choice/{status}/{tag}` | 3995 | `original`, `corrected` (`theme.py:1738-1741`) | `menu/text/comment` (`theme.py:1727`) |
| `task:{status}` | 4877, 4881, 4933, 4944, 4949, 4954, 5036 | none | `task` (`theme.py:1663`) |
| `task/decoration:pending` | 4873, 4977 | no; `running`, `done`, `error` exist (`theme.py:1665-1667`) | `task/decoration` (`theme.py:1664`) |
| `task/heading:{status}` | 4897 | none | `task/heading` (`theme.py:1672`) |
| `task/progress:{status}` | 4879, 4946, 4951, 4956 | none | `task/progress` (`theme.py:1673`) |
| `task/comment:{status}` | 4917 | none | `task/comment` (`theme.py:1674`) |
| `task/progressbar:{status}` | 5004, 5033 | none; `task/progressbar` itself is not a key | `task` |
| `task/progressbar/pending/start`, `.../end` | 5025, 5026 | no, although documented at `theme.py:177-180` | `task/progressbar/pending` (`theme.py:1671`). Both ends are equal, so the pending part has no gradient |
| `task/hole`, `task/hole/num` | `io.py:4952-4953`, drawn through `Line` | no | `task` |

Decoration paths:

| Path looked up | Site | In the tables? | Result |
| --- | --- | --- | --- |
| `menu/help/decoration` | 1784 | Unicode only (`theme.py:1517`); missing from the ASCII table (`theme.py:1391-1468`) | ASCII terminals draw no prompt glyph in the help screen footer; the cursor is still parked at column 1 (1787) |
| `menu/help/key/paste` | 2013, from `Key.PASTE` | no | falls back to the text `paste`. No binding in `yuio/` shows this key in help |
| `menu/help/key/{character}` | 2013 | no, for every character | falls back to the character. Characters bound with `bind(...)` in `yuio/`: `a b d e f g h k n p u w y z 7 - ? /` (the space character is looked up as `space`, which is defined). The lookup key for `/` is `menu/help/key//` |
| `""` (empty path) | 3787-3792, 3894-3900 | no | Grid's default for the selected and deselected markers; the lookup returns `""` |

Also in the theme, seen while checking: `menu/text/esc` is `"white on_magenta"` (`theme.py:1725`) and `on_magenta` is not defined anywhere, so the escape highlight in Input has no background. The lookup returns `Color.NONE` for it without a warning.

### 5.2 Tag values and states the theme does not know

- `complete.py:1101` emits the colour tag `file`. No theme key uses it and the list of supported tags (`theme.py:289-299`) does not name it.
- Tag colours exist only under `normal`. The active item resolves to `menu/text:choice/active` for every tag except `selected`, so a directory loses its colour while the cursor is on it.
- `Task.Status.PENDING` is drawn (static symbol, " - pending") but the theme documents only `running`, `done`, `error` (`theme.py:185`).
- `theme.py:533-536` lists the key names for `menu/help/key/{key}` and omits `alt`, which is defined (`theme.py:1438`, `1518`) and used (1898, 2011).

### 5.3 Colours that do not come from a path

- `SecretInput` draws its stars in `Color.NONE` (3478), next to a decoration in `menu/decoration:input` and a placeholder in `menu/text/placeholder:input`. Plain `Input` text uses `menu/text:input`.
- Help screen, listing note: `_ColorizedString(f"({listing.note})")` has no colour (2095).
- Help screen, string messages: no default colour (2092), unlike the bar.
- Debug overlay: `Color.STYLE_INVERSE | Color.FORE_CYAN`, hard-coded (1298).
- Progress-bar cells: colours are computed with `Color.lerp` and set with `rc.set_color` (5007-5031). `task/progressbar/done/start` and `.../end` are `term/bright_blue` and `term/bright_magenta` (`theme.py:1669-1670`), which are `Color.NONE` unless the terminal reports true colour and a palette (`theme.py:1760`, `1836-1841`); otherwise both ends land on `task/progressbar/done`.
- A wide character cut by the left screen edge is filled with the default colour (986); cut by the right edge it keeps the current colour (997).

### 5.4 Glyphs and text drawn without the theme

| What | Where | Note |
| --- | --- | --- |
| `" • "` between help-bar items | 1853 | not ASCII, drawn on ASCII terminals too; every other glyph in the bar comes from a decoration |
| `"/"` between key names | 1767, 1847 | |
| `"..."` after a modifier in the Legend | 1893, 1898, 1907 | |
| `"help"`, `"No actions to display"`, `"No options to display"`, `"Page "`, `" of "`, `"Filter options..."` | 1861, 1745, 3826, 3864, 3868, 4084, 4243 | |
| group titles `"Actions"`, `"Navigate"`, `"Modify"`, `"Other Actions"`, `"Legend"`, `"Input Format"`, `"Navigate Completions"`, `"Navigate Input"`, `"Modify Input"` | 1590, 3061, 3195, 3648, 1879, 1894, 1924, 4557, 4562-4563; `parse.py:5802` | |
| `" ["` and `"]"` around a grid comment | 3994, 4000 | coloured through a `menu/decoration/...` path, but the characters are literals |
| `" - "` and `"/"` in a task row | 4878, 4934, 4945, 4950, 4955 | |
| `"*"` for secret input | 3478 | |
| names of control characters | 2722-2789 | |
| `"(...)"` around a listing note, two-space continuation indent | 2095, 2098 | |
| truncation | 3970-3977, 3996, 858-1019 | `rc.write(max_width=)` clips silently; the `overflow` decoration (`theme.py:1408`, `1487`) is never used in this file |

### 5.5 One visual thing, two paths or two sources

- Key names and separators: `:help` and `:help_menu` (4.3).
- A description: stripped to `help_info` in the bar, own colours on the screen (4.4).
- A finished task: `spinner/static_symbol` in the live row, decoration `task` in the printed line (4.8). Defaults differ: `⣿` against `> ` (`theme.py:1508`, `1479`).
- Empty-state text uses decoration colours: `"No actions to display"` with `menu/decoration:help_menu` (1744), `"No options to display"` with `menu/decoration:choice` (3825).
- The blank under an inactive item's marker column is painted with `menu/text:choice/normal/{tag}` (3952); the marker itself, when active, uses `menu/decoration:choice/active/{tag}` (3949).
- The deselected and selected markers set the same colour path in both branches (3956, 3962); only the glyph differs.

### 5.6 Other surprises

- `Task._format_task_msg` caches the coloured message on first use (4893-4900) and nothing clears the cache, while `status` is a plain attribute changed from `io.py:4369`. The `task/heading:{status}` lookup is therefore frozen at the first status. Checked by hand: with `task/heading:running` red and `task/heading:done` green, the message stays red after the status changes to done.
- `task/comment:{status}` and `task/progressbar:{status}` can only ever see `running` (4911-4912, 4976-4989), and `task/decoration:{status}` at 4985 likewise.
- `RenderContext` has no `get_color` and no `to_color`. Widgets reach the theme three ways: `rc.set_color_path` (42 calls), `rc.theme.get_color` (8 calls), and `ctx.get_color` on a `yuio.string.ReprContext` (5 calls: one on a context made by `rc.make_repr_context()` at 1796, four on the context handed to `Task._format_task`).
- Three widgets take decoration paths in three shapes: Line and Text take glyph path plus colour path; Input takes the glyph path only; Grid takes three glyph paths. None takes a context or a base colour.
- `Line` caches its coloured text on first draw (2648-2650) and only a new `text` clears it (2632-2635); `Text` re-renders when the width changes (2700).
- Docstrings name parameters that do not exist: `decoration` for `SecretInput` (3450) and for `Grid` (3550).
- `_render_help_msg`'s `with_base_color` branch (2083) is never reached with a colour (4.5).

## 6. Full inventory

One row per lookup site. All sites are in `yuio/widget.py`. Kinds: colour, decoration, default colour passed, base colour passed, colour stripped, path passed (a literal handed to another widget), hard-coded, other.

### 6.1 `RenderContext` plumbing

| Site and function | Kind | Path | Dynamic values | What is drawn | Drawn inside |
| --- | --- | --- | --- | --- | --- |
| `widget.py:830` `RenderContext.set_color_path` | other: API, path to current colour | `{path}` | everything passed by the 42 callers below | sets the colour of following plain writes | current frame |
| `widget.py:840` `RenderContext.set_color` | other: API, `Color` to current colour | none | gradient colours from 5013, 5017, 5030 | same | current frame |
| `widget.py:848` `RenderContext.reset_color` | colour stripped | none | n/a | resets to terminal default | current frame |
| `widget.py:856` `RenderContext.get_msg_decoration` | other: API, decoration lookup | `{name}` | everything passed by the 34 callers below | returns the glyph for a Unicode or ASCII terminal | n/a |
| `widget.py:734` `RenderContext.frame` | colour stripped | none | n/a | current colour reset on entering a frame, restored at 745 | every nested widget |
| `widget.py:926`, `937` `RenderContext.write` | other: colour taken from the string | none | `Color` parts of the `ColorizedString` being written | replaces the current colour | current frame |
| `widget.py:986` `RenderContext.write` | hard-coded | none (`_none_color`) | n/a | left half of a wide character cut by the screen edge | canvas |
| `widget.py:1298` `RenderContext.render` | hard-coded | none (`Color.STYLE_INVERSE` with `Color.FORE_CYAN`) | n/a | debug counter in the top-right corner when `yuio._debug` | terminal |

### 6.2 Help screen and inline help bar (`Widget`)

| Site and function | Kind | Path | Dynamic values | What is drawn | Drawn inside |
| --- | --- | --- | --- | --- | --- |
| `widget.py:1679` `Widget.__help_menu_event` | path passed | `menu/input/decoration_search` | n/a | prompt glyph of the search box, through `Input(decoration_path=)` | help screen footer |
| `widget.py:1744` `Widget.__help_menu_draw` | colour | `menu/decoration:help_menu` | n/a | text "No actions to display" | help screen, empty state |
| `widget.py:1751` `Widget.__help_menu_draw` | colour | `menu/text/heading:help_menu` | n/a | group title | help screen |
| `widget.py:1763` `Widget.__help_menu_draw` | colour | `menu/text/help_sep:help_menu` | n/a | "/" between key names | help screen, key column |
| `widget.py:1765` `Widget.__help_menu_draw` | colour | `menu/text/help_key:help_menu` | n/a | key name | help screen, key column |
| `widget.py:1770` `Widget.__help_menu_draw` | other: colours carried in the lines | none | lines from `_wrap_help_msg` (1735) | message lines | help screen |
| `widget.py:1783` `Widget.__help_menu_draw` | colour | `menu/decoration:help_menu` | n/a | footer prompt glyph | help screen footer |
| `widget.py:1784` `Widget.__help_menu_draw` | decoration | `menu/help/decoration` | n/a | footer prompt glyph | help screen footer |
| `widget.py:1785` `Widget.__help_menu_draw` | colour stripped | none | n/a | blank fill after the glyph | help screen footer |
| `widget.py:1799` `Widget.__help_menu_layout_inline` | decoration | `menu/help/key/f1` | n/a | nothing; width measured for the room calculation | inline help bar |
| `widget.py:1803-1806` `Widget.__help_menu_layout_inline` | default colour passed | `menu/text/help_msg:help` or `menu/text/help_info:help` | first if the action has keys, second if not | string title | inline help bar |
| `widget.py:1820` `Widget.__help_menu_layout_inline` | colour, and colour stripped | `menu/text/help_info:help` | n/a | Desc title, truncated, own colours dropped by `str(ctx.str(node))` | inline help bar |
| `widget.py:1830` `Widget.__help_menu_draw_inline` | decoration | `menu/help/key/f1` | n/a | nothing; width measured | inline help bar |
| `widget.py:1838` `Widget.__help_menu_draw_inline` | colour | `menu/text/help_sep:help` | n/a | column separator " • " | inline help bar |
| `widget.py:1843` `Widget.__help_menu_draw_inline` | colour | `menu/text/help_sep:help` | n/a | "/" between key names | inline help bar |
| `widget.py:1845` `Widget.__help_menu_draw_inline` | colour | `menu/text/help_key:help` | n/a | key name | inline help bar |
| `widget.py:1851` `Widget.__help_menu_draw_inline` | other: colours carried in the title | none | title built at 1806 or 1819-1821 | action title | inline help bar |
| `widget.py:1855` `Widget.__help_menu_draw_inline` | colour | `menu/text/help_sep:help` | n/a | column separator before the F1 entry | inline help bar |
| `widget.py:1857` `Widget.__help_menu_draw_inline` | colour | `menu/text/help_key:help` | n/a | F1 key name | inline help bar |
| `widget.py:1858` `Widget.__help_menu_draw_inline` | decoration | `menu/help/key/f1` | n/a | F1 key name | inline help bar |
| `widget.py:1860` `Widget.__help_menu_draw_inline` | colour | `menu/text/help_msg:help` | n/a | word "help" | inline help bar |
| `widget.py:1878` `Widget.__prepare_groups` | decoration | `menu/help/key/f1` | n/a | key label of "toggle help menu" | help screen, group "Other Actions" |
| `widget.py:1883` `Widget.__prepare_groups` | decoration | `menu/help/key/ctrl` | n/a | key label, with literal "l", of "refresh screen" | help screen, group "Other Actions" |
| `widget.py:1888` `Widget.__prepare_groups` | decoration | `menu/help/key/ctrl` | n/a | key label, with literal "c", of "send interrupt signal" | help screen, group "Other Actions" |
| `widget.py:1893` `Widget.__prepare_groups` | decoration | `menu/help/key/ctrl` | n/a | key label, with literal "...", of the Ctrl legend | help screen, group "Legend" |
| `widget.py:1898` `Widget.__prepare_groups` | decoration | `menu/help/key/alt` | n/a | key label, with literal "...", of the Alt or Option legend | help screen, group "Legend" |
| `widget.py:1907` `Widget.__prepare_groups` | decoration | `menu/help/key/shift` | n/a | key label, with literal "...", of the Shift legend | help screen, group "Legend" |
| `widget.py:1912` `Widget.__prepare_groups` | decoration | `menu/help/key/enter` | n/a | key label of the Enter legend | help screen, group "Legend" |
| `widget.py:1917` `Widget.__prepare_groups` | decoration | `menu/help/key/backspace` | n/a | key label of the Backspace legend | help screen, group "Legend" |
| `widget.py:1895`, `1901`, `1903`, `1909`, `1914`, `1919` `Widget.__prepare_groups` | other: backtick code spans in message strings | `code`, applied by `yuio.string.colorize` (`string.py:1759`) | n/a | key names quoted inside the legend messages | help screen, group "Legend" |
| `widget.py:2005` `Widget.__prepare_key` | decoration | `menu/help/key/shift` | n/a | modifier prefix of a key name | inline help bar; help screen key column |
| `widget.py:2008` `Widget.__prepare_key` | decoration | `menu/help/key/ctrl` | n/a | modifier prefix of a key name | inline help bar; help screen key column |
| `widget.py:2011` `Widget.__prepare_key` | decoration | `menu/help/key/alt` | n/a | modifier prefix of a key name | inline help bar; help screen key column |
| `widget.py:2013` `Widget.__prepare_key` | decoration | `menu/help/key/{key}` | lower-cased `Key` name: `enter`, `escape`, `insert`, `delete`, `backspace`, `tab`, `home`, `end`, `page_up`, `page_down`, `arrow_up`, `arrow_down`, `arrow_left`, `arrow_right`, `f1` to `f12`, `paste`; or `space`; or any lower-cased character | key name; the raw key text if the lookup is empty | inline help bar; help screen key column |
| `widget.py:2080-2082` `_render_help_msg` | default colour passed | `{default_color}` or `Color.NONE` | `menu/text/help_msg:help`, `menu/text/help_info:help` (from 1806); none (from 2092) | string help message, through `yuio.string.colorize` | inline help bar; help screen |
| `widget.py:2083` `_render_help_msg` | base colour passed | `{default_color}` through `ctx.to_color` and `with_base_color` | only `None` reaches this branch | Desc help message | help screen |
| `widget.py:2095` `_wrap_help_msg` | hard-coded | none (`Color.NONE`) | n/a | "(note)" line above a listing | help screen |
| `widget.py:2096-2099` `_wrap_help_msg` | other: colours carried in the listing | none | listing body from `Desc.listing` | listing lines | help screen |

### 6.3 `Line`, `Text`

| Site and function | Kind | Path | Dynamic values | What is drawn | Drawn inside |
| --- | --- | --- | --- | --- | --- |
| `widget.py:2616` `Line.__init__` | other: default path | `menu/decoration` | n/a | default for `decoration_color_path` | n/a |
| `widget.py:2643` `Line.draw` | decoration | `{decoration_path}` | `None` at every call site in `yuio/` | decoration before the line | task tree, hidden-rows marker |
| `widget.py:2645` `Line.draw` | colour | `{decoration_color_path}` | default `menu/decoration` at every call site | decoration before the line | task tree, hidden-rows marker |
| `widget.py:2650-2652` `Line.draw` | other: colours carried in the colorable | none | `ctx.str(text)`; text pre-coloured with `task/hole/num`, `task/hole` in `io.py` | line text | task tree, hidden-rows marker |
| `widget.py:2675` `Text.__init__` | other: default path | `menu/decoration` | n/a | default for `decoration_color_path` | n/a |
| `widget.py:2703` `Text.layout` | decoration | `{decoration_path}` | `menu/question/decoration`, `menu/question/decoration_error` | decoration before the first row | question; error under the answer widget |
| `widget.py:2705` `Text.layout` | other: colours carried in the colorable | none | `_QuestionBlock`; `WithBaseColor(error, base_color="menu/text:question/error")` | wrapped text | question; error |
| `widget.py:2717` `Text.draw` | colour | `{decoration_color_path}` | `menu/decoration:question`, `menu/decoration:question/error` | decoration before the first row | question; error |

### 6.4 `Input`, `SecretInput`

| Site and function | Kind | Path | Dynamic values | What is drawn | Drawn inside |
| --- | --- | --- | --- | --- | --- |
| `widget.py:2920` `Input.__init__` | other: default path | `menu/input/decoration` | n/a | default for `decoration_path` | n/a |
| `widget.py:3343` `Input.layout` | decoration | `{decoration_path}` | `menu/input/decoration`, `menu/input/decoration_search` | nothing; width measured | Input in any container |
| `widget.py:3360` `Input.layout` | colour | `menu/text/esc:input` | n/a | names of control characters in the text | Input in any container |
| `widget.py:3361` `Input.layout` | colour | `menu/text:input` | n/a | entered text | Input in any container |
| `widget.py:3362` `Input.layout` | colour | `menu/text/error:input` | n/a | text inside the error region | Input under a question (set from `parse.py:5794`) |
| `widget.py:3371` `Input.layout` | colour | `menu/text/placeholder:input` | n/a | placeholder when the text is empty | Input in any container; "Filter options..." in Choice and Multiselect |
| `widget.py:3388` `Input.draw` | decoration | `{decoration_path}` | `menu/input/decoration`, `menu/input/decoration_search` | prompt glyph | Input in any container |
| `widget.py:3389` `Input.draw` | colour | `menu/decoration:input` | n/a | prompt glyph | Input in any container |
| `widget.py:3464` `SecretInput.__init__` | other: default path | `menu/input/decoration` | n/a | default for `decoration_path` | n/a |
| `widget.py:3478` `SecretInput._prepare_display_text` | hard-coded, and colour stripped | none (`Color.NONE`); the three colours passed in are ignored | n/a | "*" for each entered character | SecretInput under a question |

### 6.5 `Grid`, `Choice`, `Multiselect`, `InputWithCompletion`

In `_render_option`, `{status_tag}` is `active` or `normal` (3938-3941) and `{color_tag}` is `selected` when `option.selected`, otherwise `option.color_tag` (3943-3946): `none` by default, or `dir`, `symlink`, `exec`, `file`, `socket`, `pipe`, `block_device`, `char_device`, `corrected`, `original`, or any caller string.

| Site and function | Kind | Path | Dynamic values | What is drawn | Drawn inside |
| --- | --- | --- | --- | --- | --- |
| `widget.py:3490` `Option.__post_init__` | other: default tag | `none` | n/a | colour tag when none is given | n/a |
| `widget.py:3566-3568` `Grid.__init__` | other: default paths | `menu/choice/decoration/active_item`, `""`, `""` | n/a | defaults for the three marker paths | n/a |
| `widget.py:3784-3786` `Grid.layout` | decoration | `{active_item_decoration_path}` | `menu/choice/decoration/active_item` | nothing; width measured | Grid in any container |
| `widget.py:3787-3789` `Grid.layout` | decoration | `{selected_item_decoration_path}` | `""`; `menu/choice/decoration/selected_item` in Multiselect | nothing; width measured | Grid in any container |
| `widget.py:3790-3792` `Grid.layout` | decoration | `{deselected_item_decoration_path}` | `""`; `menu/choice/decoration/deselected_item` in Multiselect | nothing; width measured | Grid in any container |
| `widget.py:3825` `Grid.draw` | colour | `menu/decoration:choice` | n/a | text "No options to display" | Grid, empty state |
| `widget.py:3863` `Grid.draw` | colour | `menu/text:choice/status_line` | n/a | "Page " | Grid status line |
| `widget.py:3865` `Grid.draw` | colour | `menu/text:choice/status_line/number` | n/a | current page number | Grid status line |
| `widget.py:3867` `Grid.draw` | colour | `menu/text:choice/status_line` | n/a | " of " | Grid status line |
| `widget.py:3869` `Grid.draw` | colour | `menu/text:choice/status_line/number` | n/a | page count | Grid status line |
| `widget.py:3890-3892` `Grid._render_option` | decoration | `{active_item_decoration_path}` | `menu/choice/decoration/active_item` | active marker | Grid item |
| `widget.py:3894-3896` `Grid._render_option` | decoration | `{selected_item_decoration_path}` | `""`; `menu/choice/decoration/selected_item` | selected marker | Grid item, Multiselect only |
| `widget.py:3898-3900` `Grid._render_option` | decoration | `{deselected_item_decoration_path}` | `""`; `menu/choice/decoration/deselected_item` | deselected marker | Grid item, Multiselect only |
| `widget.py:3944` `Grid._render_option` | other: literal tag | `selected` | n/a | replaces the option's colour tag | Grid item |
| `widget.py:3949` `Grid._render_option` | colour | `menu/decoration:choice/{status_tag}/{color_tag}` | status always `active` here; tag as above | active marker | Grid item |
| `widget.py:3952` `Grid._render_option` | colour | `menu/text:choice/{status_tag}/{color_tag}` | status always `normal` here; tag as above | blanks in place of the active marker | Grid item |
| `widget.py:3956` `Grid._render_option` | colour | `menu/decoration:choice/{status_tag}/{color_tag}` | status as above; tag always `selected` here | selected marker and its padding | Grid item |
| `widget.py:3962` `Grid._render_option` | colour | `menu/decoration:choice/{status_tag}/{color_tag}` | status as above; tag is never `selected` here | deselected marker and its padding | Grid item |
| `widget.py:3969` `Grid._render_option` | colour | `menu/text/prefix:choice/{status_tag}/{color_tag}` | as above | option prefix | Grid item |
| `widget.py:3971` `Grid._render_option` | colour | `menu/text:choice/{status_tag}/{color_tag}` | as above | option text | Grid item |
| `widget.py:3973` `Grid._render_option` | colour | `menu/text/suffix:choice/{status_tag}/{color_tag}` | as above | option suffix | Grid item |
| `widget.py:3978` `Grid._render_option` | colour | `menu/text:choice/{status_tag}/{color_tag}` | as above | padding between text and comment | Grid item |
| `widget.py:3991-3993` `Grid._render_option` | colour | `menu/decoration/comment:choice/{status_tag}/{color_tag}` | as above | " [" before the comment | Grid item |
| `widget.py:3995` `Grid._render_option` | colour | `menu/text/comment:choice/{status_tag}/{color_tag}` | as above | comment text | Grid item |
| `widget.py:3997-3999` `Grid._render_option` | colour | `menu/decoration/comment:choice/{status_tag}/{color_tag}` | as above | "]" after the comment | Grid item |
| `widget.py:4071-4072` `Choice.__init__` (overloads at 4045-4046, 4057-4058) | other: default paths | `menu/input/decoration_search`, `menu/choice/decoration/active_item` | n/a | defaults, forwarded to Input (4084) and Grid (4087) | Choice |
| `widget.py:4230-4233` `Multiselect.__init__` | other: default paths | `menu/input/decoration_search`, `menu/choice/decoration/active_item`, `menu/choice/decoration/selected_item`, `menu/choice/decoration/deselected_item` | n/a | defaults, forwarded to Input (4243) and Grid (4247-4249) | Multiselect |
| `widget.py:4361-4362` `InputWithCompletion.__init__` | other: default paths | `menu/input/decoration`, `menu/choice/decoration/active_item` | n/a | defaults, forwarded to Input (4366) and Grid (4368) | InputWithCompletion |
| `widget.py:4439` `InputWithCompletion.tab` | other: tag passed | `{c.group_color_tag}` | values from `yuio/complete.py`, see 3.2 | colour tag of each completion option | completion list |

### 6.6 `Task`, `LogTask`

`{status}` is `self.status.value`: `pending`, `running`, `done` or `error`.

| Site and function | Kind | Path | Dynamic values | What is drawn | Drawn inside |
| --- | --- | --- | --- | --- | --- |
| `widget.py:4872` `Task._format_task` | decoration | `task` | n/a | glyph before a printed task | printed log line |
| `widget.py:4873` `Task._format_task` | colour | `task/decoration:{status}` | all four | glyph before a printed task | printed log line |
| `widget.py:4877` `Task._format_task` | colour | `task:{status}` | all four | " - " | printed log line |
| `widget.py:4879` `Task._format_task` | colour | `task/progress:{status}` | all four | status word | printed log line |
| `widget.py:4881` `Task._format_task` | colour | `task:{status}` | all four | nothing; trailing colour left at the end of the string | printed log line |
| `widget.py:4894-4899` `Task._format_task_msg` | default colour passed | `task/heading:{status}` | status at the first call only; the result is cached | task message, through `yuio.string.colorize` | task row; printed log line |
| `widget.py:4914-4919` `Task._format_task_comment` | default colour passed | `task/comment:{status}` | always `running` (4911-4912) | task comment, through `yuio.string.colorize` | task row |
| `widget.py:4930` `Task._draw_task` | other: colours carried in the string | none | cached message | task message | task row |
| `widget.py:4933` `Task._draw_task` | colour | `task:{status}` | always `running` | " - " before the comment | task row |
| `widget.py:4935` `Task._draw_task` | other: colours carried in the string | none | cached comment | task comment | task row |
| `widget.py:4944` `Task._draw_task_progress` | colour | `task:{status}` | `pending`, `done`, `error` | " - " | task row |
| `widget.py:4946` `Task._draw_task_progress` | colour | `task/progress:{status}` | `pending`, `done`, `error` | status word | task row |
| `widget.py:4949` `Task._draw_task_progress` | colour | `task:{status}` | always `running` | " - " | task row |
| `widget.py:4951` `Task._draw_task_progress` | colour | `task/progress:{status}` | always `running` | done figure | task row |
| `widget.py:4954` `Task._draw_task_progress` | colour | `task:{status}` | always `running` | "/" | task row |
| `widget.py:4956` `Task._draw_task_progress` | colour | `task/progress:{status}` | always `running` | total figure | task row |
| `widget.py:4965` `Task._draw_task_progressbar` | decoration | `progress_bar/start_symbol` | n/a | start cap; also measured | progress bar |
| `widget.py:4966` `Task._draw_task_progressbar` | decoration | `progress_bar/end_symbol` | n/a | end cap; also measured | progress bar |
| `widget.py:4972` `Task._draw_task_progressbar` | decoration | `progress_bar/done_symbol` | n/a | done cell | progress bar |
| `widget.py:4973-4975` `Task._draw_task_progressbar` | decoration | `progress_bar/pending_symbol` | n/a | pending cell | progress bar |
| `widget.py:4977` `Task._draw_task_progressbar` | colour | `task/decoration:{status}` | `pending`, `done`, `error` | static symbol | task row |
| `widget.py:4978` `Task._draw_task_progressbar` | decoration | `spinner/static_symbol` | n/a | static symbol | task row |
| `widget.py:4985` `Task._draw_task_progressbar` | colour | `task/decoration:{status}` | always `running` | spinner frame | task row |
| `widget.py:4986` `Task._draw_task_progressbar` | decoration | `spinner/pattern` | one character, index `rc.spinner_state % len` | spinner frame | task row |
| `widget.py:4990-4992` `Task._draw_task_progressbar` | decoration | `progress_bar/transition_pattern` | one character, index from the fractional fill (5019-5021) | transition cell | progress bar |
| `widget.py:5004` `Task._draw_task_progressbar` | colour | `task/progressbar:{status}` | always `running` | start cap | progress bar |
| `widget.py:5008` `Task._draw_task_progressbar` | colour | `task/progressbar/done/start` | n/a | left end of the done gradient | progress bar |
| `widget.py:5009` `Task._draw_task_progressbar` | colour | `task/progressbar/done/end` | n/a | right end of the done gradient | progress bar |
| `widget.py:5013` `Task._draw_task_progressbar` | other: computed colour set with `rc.set_color` | none | `done_color(i / (total_width - 1))` | each done cell | progress bar |
| `widget.py:5017` `Task._draw_task_progressbar` | other: computed colour set with `rc.set_color` | none | `done_color(done_width / (total_width - 1))` | transition cell | progress bar |
| `widget.py:5025` `Task._draw_task_progressbar` | colour | `task/progressbar/pending/start` | n/a | left end of the pending gradient | progress bar |
| `widget.py:5026` `Task._draw_task_progressbar` | colour | `task/progressbar/pending/end` | n/a | right end of the pending gradient | progress bar |
| `widget.py:5030` `Task._draw_task_progressbar` | other: computed colour set with `rc.set_color` | none | `pending_color(i / (total_width - 1))` | each pending cell | progress bar |
| `widget.py:5033` `Task._draw_task_progressbar` | colour | `task/progressbar:{status}` | always `running` | end cap | progress bar |
| `widget.py:5036` `Task._draw_task_progressbar` | colour | `task:{status}` | all four | one space after the indicator | task row |
| `widget.py:5096` `LogTask.draw` | other: colours carried in the lines | none | lines appended from `io.py:4536` | log rows | under a task row |

## 7. Coverage

### 7.1 Reconciling the floor

The floor grep `get_color|get_msg_decoration|check_color|set_color\(|to_color\(|color_path|with_base_color|base_color` matches 107 lines in `yuio/widget.py`. All 107 are accounted for:

| Group | Lines | Count |
| --- | --- | --- |
| Colour lookups through `rc.set_color_path` | 1744, 1751, 1763, 1765, 1783, 1838, 1843, 1845, 1855, 1857, 1860, 2645, 2717, 3389, 3825, 3863, 3865, 3867, 3869, 3949, 3952, 3956, 3962, 3969, 3971, 3973, 3978, 3991, 3995, 3997, 4933, 4944, 4946, 4949, 4951, 4954, 4956, 4977, 4985, 5004, 5033, 5036 | 42 |
| Colour lookups through `rc.theme.get_color` | 3360, 3361, 3362, 3371, 5008, 5009, 5025, 5026 | 8 |
| Colour lookups through `ctx.get_color` | 1820, 4873, 4877, 4879, 4881 | 5 |
| `with_base_color` with `to_color` | 2083 | 1 |
| Decoration lookups through `get_msg_decoration` | 1784, 1799, 1830, 1858, 1878, 1883, 1888, 1893, 1898, 1907, 1912, 1917, 2005, 2008, 2011, 2013, 2643, 2703, 3343, 3388, 3784, 3787, 3790, 3890, 3894, 3898, 4872, 4965, 4966, 4972, 4973, 4978, 4986, 4990 | 34 |
| `rc.set_color` with a computed colour | 5013, 5017, 5030 | 3 |
| `rc.reset_color()` call | 1785 | 1 |
| API definitions and their bodies | 824, 830, 834, 842, 850, 856 | 6 |
| Parameter defaults and attribute stores | 2616, 2621, 2675, 2681 | 4 |
| Docstrings | 699, 2605, 2664 | 3 |
| Total | | 107 |

That gives 56 colour lookup sites and 34 decoration lookup sites inside the floor. The floor has no hit for `check_color`.

### 7.2 Sites found beyond the floor

| What | Lines | Search that found it |
| --- | --- | --- |
| `default_color=` passed to `yuio.string.colorize` | 2080-2082, 4897, 4917 | `default_color` (5 lines), `colorize\(` (3 lines) |
| conditional path literals for the help title | 1803-1805 | path-shaped literals |
| literal path passed to `Input` | 1679 | path-shaped literals |
| default paths in constructors | 2920, 3464, 3566-3568, 4045-4046, 4057-4058, 4071-4072, 4230-4233, 4361-4362 | `decoration_path` (50 lines) |
| paths forwarded between widgets | 3470, 4084, 4087, 4243, 4247-4249, 4366, 4368 | `decoration_path` |
| colour tag plumbing | 3489-3490, 3522, 3944, 3946, 4439 | `color_tag` (18 lines) |
| uncoloured `ColorizedString` literals | 2095, 3478 | `_ColorizedString\(` (6 lines) |
| colourables rendered with their own colours | 2650, 2705, 1770, 1851, 4930, 4935, 5096 | `\.str\(` (4 lines), `rc\.write\(` (67 lines), `rc\.write_text\(` (4 lines) |
| hard-coded colour | 1298 | `yuio\.color\.Color\.` or `_Color\.` (5 lines) |
| colour reset on frames and canvas | 734, 848, 986, 1183, 1224 | `_none_color` (10 lines) |
| backtick code spans in message strings | 1895, 1901, 1903, 1909, 1914, 1919 | `msg=`, `long_msg=`, `inline_msg=` literals |
| literal glyphs and words | see 5.4 | `rc\.write\(` with a literal argument |

Searches with no hit in `yuio/widget.py`: `<c ` colour tags in code (0), `rc\.get_color\(` (0), `check_color` (0), keyword arguments named `color=` or `base_color=` other than the three `default_color=` lines (0), `disabled|readonly|focus` as a state (0).

Path-shaped string literals (`"menu/..."`, `"task/..."`, `"progress_bar/..."`, `"spinner/..."`, `"task"`, f-strings of the same) appear on 98 lines; each is in section 6 or in the defaults listed above.

### 7.3 Callers outside the file

Searched all of `yuio/` (`*.py`) for `yuio.widget.<Class>(`, `from yuio.widget import`, `set_color_path(`, `rc.set_color(`, `rc.get_msg_decoration(`, `decoration_path`, `decoration_color_path`, `color_tag`, `with_action(`, `help_data`, `append_log_line`, `_widget_class(`.

- Files that construct widgets or pass styling: `yuio/io.py`, `yuio/parse.py`, `yuio/complete.py`, `yuio/git.py` (only `add_group()` without a tag).
- `yuio/scripts/showkey.py` uses the event stream only and draws nothing through a widget.
- No file outside `widget.py` calls `set_color_path`, `set_color`, `reset_color` or `RenderContext.get_msg_decoration`. `yuio/doc.py:583` uses a `decoration_path` attribute of its own node type, unrelated to widgets.
- `yuio/io.py`, `yuio/parse.py` and `yuio/complete.py` were read only at the call sites listed in section 3. `test/`, `examples/` and `docs/` were not searched.

### 7.4 How definedness was checked

Every path in section 6 was resolved against `yuio.theme.DefaultTheme()` with a throwaway read-only script, kept outside the repository at `/tmp/claude-1000/-home-tami-p-yuio/4437f312-c696-4f1f-8b80-22f28ebe303a/scratchpad/widget_path_check.py` (run with `.venv/bin/python -B`, no test runner). It prints, for each path and for each combination of status and colour tag, whether the string is an exact key and the colour it resolves to; and for each decoration path, the ASCII and Unicode values. Section 5.1 and the examples in 4.7 come from its output. The cached task heading in 5.6 and the uncoloured stars in 5.3 were confirmed the same way.
