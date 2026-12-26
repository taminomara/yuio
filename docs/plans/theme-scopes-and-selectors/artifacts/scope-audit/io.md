# Theme-path audit: `yuio/io.py` and satellites

Scope: `yuio/io.py` (primary); `yuio/exec.py`, `yuio/git.py`, `yuio/dbg.py`, `yuio/config.py`, `yuio/complete.py`, `yuio/term.py`, `yuio/util.py`, `yuio/secret.py`, `yuio/json_schema.py` (lighter pass). Read-only; nothing in the repo was changed and no tests were run. One read-only Python snippet resolved paths against `DefaultTheme` to check "defined or not"; it wrote no bytecode.

`yuio/desc.py` is in nobody's list, but `io.py` draws its output inside every plain-text question, so its four lookups are recorded in an addendum at the end of section 6.

## How to read this file

- **Colour path** — looked up with `Theme.get_color` (`theme.py:1184-1256`). The part before `:` is walked segment by segment and every ancestor contributes, so an undefined leaf silently inherits from its nearest defined prefix. The part after `:` (the context) is walked the same way inside each ancestor.
- **Decoration key** — looked up with `Theme.get_msg_decoration` (`theme.py:1072-1081`). It is an exact dictionary match with no prefix fallback, in one of two tables chosen by `term.is_unicode` (`string.py:2369-2375`). A missing key yields `""`.
- In the tree, `[C: path]` is a colour path, `[D: key]` is a decoration key, `[base: path]` is a colour put *under* everything the node contains (`base | own colour`), and `{name}` is a part filled in at run time.
- "→ string.py", "→ widget.py" and so on mean io hands the thing to that module and this audit stops there.
- "Undefined" means the exact path is absent from `BaseTheme.colors`, `DefaultTheme.colors` and `DefaultTheme.for_term`.

## 1. Things drawn

### 1.1 The message, which is the unit everything else is built from

Every message function ends in `MessageChannelBase.raw` (`io.py:3105-3166`). A message is drawn on a *channel*; the channel decides the theme, the terminal and the indent.

```
MESSAGE (one raw() call)
├─ decoration, first line only          [D: {tag}] [C: msg/decoration:{tag}]      io.py:3201-3203
├─ continuation indent                  spaces as wide as the decoration, no path  io.py:3205
├─ body                                 [base: msg/text:{tag}]; no base when tag is None   io.py:3127-3130
│   ├─ plain text
│   ├─ colour-tag span  <c name>..</c>  [C: {name}], may be several paths          string.py:1746-1749
│   ├─ backtick span                    [C: code], or [C: flag] if it looks like a flag   string.py:1750-1762
│   ├─ %-formatted arguments            → string.py
│   ├─ Markdown or RST document         → yuio.string.Md / Rst                      io.py:3031-3034, 3047-3050
│   ├─ highlighted code                 → yuio.string.Hl(syntax=..)                 io.py:3081
│   ├─ horizontal rule                  → yuio.string.Hr(weight=..)                 io.py:3099-3103
│   │                                   [D: hr/{weight}/..] [C: msg/decoration:hr/{weight}]  string.py:4080
│   ├─ an exception passed as the message (error(e))   → string.py / yuio.PrettyException
│   └─ a task printed as one line (see 1.4)            → widget.Task.__colorized_str__
├─ line wrapping (wrap=True) or plain indenting        → yuio.string.Wrap / Indent  io.py:3132-3143
├─ colour reset before the final newline               hard-coded Color.NONE       io.py:3148
└─ traceback block (exc_info)           → hl "python-traceback" highlighter [tb/.. paths, hl.py]
                                        indented two spaces; appended after the body, so it gets
                                        neither the base colour nor the decoration   io.py:3150-3164
```

Which function produces which message (`io.py:2803-3103`; module-level wrappers at `io.py:1069-1510` forward to the stderr channel):

| Function | Tag | Decoration key → value (unicode / ascii) | Text base colour | Extra |
|---|---|---|---|---|
| `info` | `info` (`io.py:2816`) | `info` → none | `msg/text:info` | wrap, newline |
| `warning` | `warning` (`io.py:2838`) | `warning` → none | `msg/text:warning` | |
| `success` | `success` (`io.py:2860`) | `success` → none | `msg/text:success` | |
| `error` | `error` (`io.py:2882`) | `error` → none | `msg/text:error` | |
| `error_with_tb` | `error` (`io.py:2925`) | none | `msg/text:error` | traceback block (`io.py:2928`) |
| `failure` | `failure` (`io.py:2948`) | `failure` → none | `msg/text:failure` | |
| `failure_with_tb` | `failure` (`io.py:2991`) | none | `msg/text:failure` | traceback block (`io.py:2994`) |
| `heading` | `heading/{level}` (`io.py:3014-3015`) | `heading/1` → `⣿ ` / `# `; levels 2-6 → `""`; other levels → missing | `msg/text:heading/{level}`; decoration colour `msg/decoration:heading/{level}` | |
| `md`, `rst` | `info` (through `self.info`) | none | `msg/text:info` under the whole document | → `yuio.string.Md/Rst` |
| `hl` | `info` | none | `msg/text:info` under the code | → `yuio.string.Hl` |
| `hr` | `info` | none | `msg/text:info` under the rule | → `yuio.string.Hr` |
| `br` | none (`io.py:3062`) | none | none | prints `"\n"` |
| `raw` | caller's `tag`, default none (`io.py:1473`, `3110`) | `{tag}` | `msg/text:{tag}` | no wrap, no newline by default |

Every function above takes `**kwargs` and uses `setdefault("tag", ..)`, so a caller can replace the tag on any of them.

### 1.2 Everything drawn, by container

```
OUTPUT OF A PROGRAM
│
├─ on a channel: stderr (default), stdout, or a user-made MessageChannel
│   ├─ MESSAGE (1.1) from info/warning/success/error/failure/heading/md/rst/hl/hr/br/raw
│   ├─ LOG RECORD LINE (Handler, io.py:5130-5145); always stderr; no tag, no decoration, no wrapping
│   │   ├─ literal text of the format string       [C: log:{level}] (undefined)          io.py:5110
│   │   │   └─ colour tags and backticks in the format string are honoured (same call)
│   │   ├─ each %(field)s                          [base: log/{field}:{level}]            io.py:5104
│   │   │   default format: asctime, name, levelname, colMessage                          io.py:5067
│   │   │   ├─ time            [log/asctime:{level}]
│   │   │   ├─ logger name     [log/name:{level}]
│   │   │   ├─ level name      [log/levelname:{level}]
│   │   │   └─ message         [log/colMessage:{level}] with %-args formatted by string.py  io.py:5093-5096
│   │   │                      (or [log/message:{level}] if the format uses %(message)s)
│   │   └─ traceback / stack   → hl "python-traceback" [tb/..]; indented two spaces       io.py:5116-5127
│   ├─ TASK STATUS LINE, only when tasks are not drawn live (io.py:4372-4375)
│   │   a MESSAGE with no tag whose body is the task → widget.Task.__colorized_str__
│   │   [D: task] [C: task/decoration:{status}, task/heading:{status}, task:{status}, task/progress:{status}]
│   │   (widget.py:4862-4883). Printed on every status change. Nesting is not shown.
│   ├─ NOTICE (a `warning` MESSAGE, io.py:1520-1525)
│   │   ├─ "User input is requested in background process, use `fg N` to resume"  io.py:1539-1543
│   │   ├─ "Not asking `question` because .., using `value`"                      io.py:1591-1604
│   │   │   └─ the quoted question keeps its own colour tags                       io.py:1589
│   │   └─ "Warning: Password input may be echoed."                               io.py:1633, 1731
│   └─ text the program wrote to wrapped sys.stdout / sys.stderr: passed through unstyled  io.py:5577-5583
│
├─ on the prompt channel (/dev/tty under --interactive, else the stderr bypass channel; io.py:1547-1555)
│   ├─ QUESTION, widget form (terminal can run widgets; io.py:1946-1989)
│   │   ├─ question block → widget.Text                                              io.py:1832-1837
│   │   │   ├─ decoration        [D: menu/question/decoration] [C: menu/decoration:question]
│   │   │   ├─ question text     [C: menu/text:question] + its colour tags / backticks  io.py:1949-1951
│   │   │   ├─ ":"               [C: menu/text:question] (only when there are no details)  io.py:1767-1783
│   │   │   └─ details lines     [C: menu/text/details:question] + its colour tags      io.py:1953, 1785-1791
│   │   ├─ input widget          → parse.py: parser.widget(default, hint, default_description)
│   │   │                        or yuio.parse._secret_widget(..)                       io.py:1959-1964
│   │   ├─ error line → widget.Text, shown after a failed parse, with a terminal bell   io.py:1840-1845, 1860, 1871-1873
│   │   │   ├─ decoration        [D: menu/question/decoration_error] [C: menu/decoration:question/error]
│   │   │   └─ error text        [base: menu/text:question/error] under the ParsingError
│   │   └─ after the answer: ANSWERED-QUESTION RECORD, a MESSAGE with tag `question`    io.py:1980-1987
│   │       ├─ decoration        [D: question] [C: msg/decoration:question]
│   │       ├─ question text     [C: msg/text:question]                                 io.py:1928-1929
│   │       ├─ ":" and a space   [C: msg/text:question]
│   │       └─ the answer        [C: msg/text:question | code]                          io.py:1984-1985
│   │
│   ├─ QUESTION, plain form (terminal cannot run widgets; io.py:1990-2058)
│   │   ├─ decoration            [D: question] [C: msg/decoration:question]             io.py:2009
│   │   ├─ question text         [C: msg/text:question] + its colour tags               io.py:1928-1929
│   │   ├─ compact layout (everything fits on the last line, no details; io.py:1767-1783)
│   │   │   ├─ " (" hint ")"     punctuation [C: msg/text:question]
│   │   │   │   └─ hint          → desc.py [hl/metavar:sh-usage, hl/value:sh-usage, hl/punct:sh-usage]
│   │   │   │                    with [base: msg/text:question]                         io.py:1816-1818
│   │   │   ├─ " [" default "]"  brackets [C: msg/text:question]; text [C: msg/text:question | code]  io.py:1995-2000
│   │   │   └─ ":" and a space   [C: msg/text:question]
│   │   ├─ expanded layout (io.py:1785-1802, 2020-2025)
│   │   │   ├─ details lines     [C: msg/text/details:question], indented by the continuation indent  io.py:2004
│   │   │   ├─ note line "(..)"  [C: msg/text:question]; text is the hint or a note such as
│   │   │   │                    "comma-separated"                                      io.py:1820-1829
│   │   │   ├─ listing lines "- value"  → desc.py, [base: msg/text:question]            io.py:1799-1802
│   │   │   └─ input line: the decoration again, then "[" default "]"                   io.py:2022-2025
│   │   ├─ the typed answer      terminal echo; `*` per character for a secret answer on Windows  io.py:1716
│   │   └─ error after bad input: an `error` MESSAGE ("Input is required." or the ParsingError)  io.py:2053, 2058
│   │       [D: error → none] [base: msg/text:error]; then the prompt is printed again
│   │
│   ├─ WAIT-FOR-USER PROMPT (io.py:2264-2320); same two forms, no hint, default, details or record
│   │   ├─ widget form: decoration [D: menu/question/decoration] [C: menu/decoration:question],
│   │   │               text [C: menu/text:question]                                    io.py:2297-2308
│   │   ├─ plain form:  decoration [D: question] [C: msg/decoration:question],
│   │   │               text [C: msg/text:question]                                     io.py:2291-2292, 2310-2318
│   │   └─ default text "Press <c note>enter</c> to continue": "enter" is [C: note]      io.py:2265
│   │
│   └─ EDITOR / SHELL (edit, shell): the child process draws; yuio adds only
│       the prompt marker in the child shell, in hard-coded yellow                       io.py:2594, 2612, 2634, 2653
│
└─ TASK AREA, the live region at the bottom of the task terminal (io.py:5495-5539)
    drawn by _TaskTree on a widget.RenderContext(term, theme)                            io.py:4861-5047, 5173
    ├─ task row, shifted right by 2 columns per nesting level (hard-coded)               io.py:5042
    │   → widget.Task.draw [task..:{status} paths, widget.py]
    │   ├─ nested task rows (children in the task tree; drawn as separate rows, one level deeper)
    │   └─ LogTask pane: up to max_lines rows under the task row                         io.py:4521-4537
    │       each row is one line of a MESSAGE (1.1) sent through LogTask.channel, with:
    │       ├─ pane decoration on every line   [D: task/log] [C: task/log]               io.py:4509-4517
    │       ├─ then the message's own decoration and body, as in 1.1
    │       ├─ [base: task/log] under the whole line, the message's own colours included  io.py:4526
    │       └─ width reduced by 2 columns per nesting level                              io.py:4496-4501
    │       (traceback lines get the base colour but no pane decoration)
    └─ "+N more" row replacing tasks that do not fit                                     io.py:4952-5010
        ├─ "+N"      [C: task/hole/num] (undefined, resolves to `task`)
        └─ " more"   [C: task/hole]     (undefined, resolves to `task`)
```

Lines printed while tasks are showing do not go inside the task area: the display erases the task area, writes the lines, and redraws the tasks below them (`io.py:5414-5435`). The lines are not restyled.

A MESSAGE sent through a LogTask's channel when tasks are *not* drawn live is printed on stderr with the same pane decoration and the same `task/log` base colour (`io.py:4541-4542`).

### 1.3 Secondary modules

```
complete.py
├─ completion install report (_write_completions, complete.py:1452-1571), all on stderr
│   ├─ failure MESSAGE     complete.py:1459, 1466, 1469
│   ├─ heading MESSAGE, level 1   complete.py:1478, 1481
│   ├─ warning MESSAGE     complete.py:1485 and 13 more
│   ├─ Task "Installing completions" / "Uninstalling completions" with comment Bash/Zsh/Fish/PowerShell
│   │                      complete.py:1513, 1525, 1536, 1547, 1558
│   ├─ info MESSAGE        17 calls; inline <c note> and <c path> spans, backtick spans
│   └─ success MESSAGE     complete.py:1569
├─ completion candidate (data only; drawn by widget.py:4439 and widget.py:3944-3998)
│   ├─ text, with a display suffix for the file type: @ * = | # %   complete.py:1077-1113
│   ├─ colour tag: dir, symlink, exec, file, socket, pipe, block_device, char_device,
│   │              corrected, original, or none                     complete.py:1067-1114, 673, 705
│   └─ comment: "corrected", "corrected: ..", "original"            complete.py:668-670, 708
└─ completions printed for a shell: plain text on sys.__stdout__    complete.py:1445-1449
    (help text has its colour tags stripped, complete.py:1207)

config.py — only error messages, drawn by whoever reports the exception
├─ "Invalid config <c path>FILE</c>:" + indented cause              config.py:1636-1640, 1688-1692, 1859-1863
├─ " (included from A -> B)" with each file in [C: path]            config.py:1934-1940
├─ "included from A -> B:" with each file in <c path>               config.py:2147-2154
└─ backtick spans: env variable name, field name, raw value, `JsonValue`   config.py:1329, 1713, 2667, 2671

exec.py — subprocess output lines, drawn by the handler they are given to
├─ handler is a channel → channel.info: an `info` MESSAGE per line  exec.py:129-130
├─ handler is a logger or a logger name → logger.debug              exec.py:127-132
└─ default for stderr: logger "yuio.exec" at debug, each line prefixed "-> "   exec.py:167, 383

git.py — completion candidates with comment "branch" / "remote" / "tag"   git.py:1353, 1357, 1361
         and one error message with a backtick span                       git.py:1391

dbg.py — bug report: plain text on sys.__stdout__, fenced with ``` and titles underlined with ~;
         no theme                                                         dbg.py:375-376, 400-450

term.py, util.py, secret.py, json_schema.py — draw nothing themed
```

## 2. Axes of variation

| # | Axis | Values | Closed or open | How it is encoded today |
|---|---|---|---|---|
| 1 | Message tag | used in `yuio/`: `info`, `warning`, `success`, `error`, `failure`, `heading/{level}`, `question`, none | **Open**: `tag=` on `raw` (`io.py:1473`, `3110`) and through `**kwargs` on every message function | Three uses of one string: the whole decoration key `{tag}` (`io.py:3201`); the context suffix of `msg/decoration:{tag}` (`io.py:3203`); the context suffix of `msg/text:{tag}` handed down as a base colour (`io.py:3129`) |
| 2 | Heading level | any value; default `1` (`io.py:1302`, `3014`). Theme has decorations for 1-6 (`theme.py:1393-1398`) and text colours for `heading` and `heading/1` (`theme.py:1575-1576`) | **Open** (unchecked `int`) | Second segment of the tag: `heading/{level}`, so a nested context segment in colours and a key segment in decorations |
| 3 | Rule weight | `0`, `1`, `2` documented; any `int` or `str` (`io.py:1389`) | **Open** | Passed to `yuio.string.Hr(weight=)`; there it is a key segment `hr/{weight}/..` and a context segment `msg/decoration:hr/{weight}` (`string.py:4080`) |
| 4 | Highlight syntax | any registered highlighter name (`io.py:1439`) | **Open** | Passed to `yuio.string.Hl(syntax=)`; in `hl.py` it is the context suffix `hl/{token}:{syntax}` (`hl.py:583-585`) |
| 5 | Traceback attached | `exc_info`: bool, exception, or a 3-tuple (`io.py:3150-3158`) | Closed (present / absent) | Not in any path. A separate block styled by `tb/..` paths is appended |
| 6 | Question form | widget / plain, from `term.can_run_widgets` (`io.py:1931`, `1946`, `2296`) | Closed | **Separate path families**: `menu/..:question` plus decoration key `menu/question/decoration` for the widget; `msg/..:question` plus decoration key `question` for plain text |
| 7 | Part of a question | decoration, text, details, hint, note, listing, default marker, answer, error | Closed | Mixed. Details: an extra location segment (`msg/text/details:question`). Error: an extra context segment (`menu/text:question/error`) in the widget, a different tag (`error`) in plain form. Default and answer: `code` OR-ed onto the base (`io.py:1984`, `1997`). Hint and listing: desc.py paths over a base colour |
| 8 | Question layout | compact / expanded, from width and presence of details (`io.py:1767-1783`) | Closed | Not in any path; changes which parts appear and where |
| 9 | Question has an error | yes / no (`io.py:1856-1862`) | Closed | A second widget with its own three paths (`io.py:1840-1845`) |
| 10 | Task status | `done`, `error`, `running`, `pending` (`widget.py:4659-4683`; set at `io.py:4356-4406`, `4467-4476`) | **Closed** enum | Context suffix `task..:{status}` (in widget.py). io only sets the value |
| 11 | Task nesting level | integer ≥ 1 (`io.py:4657-4672`, `4876-4884`) | Open | Not in any path: a 2-column shift per level (`io.py:5042`) and a narrower log pane (`io.py:4499-4500`) |
| 12 | Tasks drawn live or as log lines | from `_should_draw_interactive_tasks` (`io.py:5464-5482`) | Closed | Not in any path; the same `task..` paths are used by two code paths in widget.py |
| 13 | Message sent through a LogTask channel | yes / no | Closed | A separate path used twice: `task/log` as decoration key and as colour, and again as a base colour under the whole message (`io.py:4509-4526`) |
| 14 | Hidden tasks | count N (`io.py:4952-5010`) | Open | Two separate paths, `task/hole/num` and `task/hole`; the words are literals |
| 15 | Log level | `record.levelname.lower()` (`io.py:5088`): `critical`, `error`, `warning`, `info`, `debug`, `notset`, and any custom name | **Open** (by name, not number) | Context suffix: `log/{field}:{level}` and `log:{level}` |
| 16 | Log record field | every key of `record.__dict__` plus formatter `defaults` plus `extra` (`io.py:5098-5106`) | **Open**; the theme defines 19 names (`theme.py:1624-1659`) | Location segment: `log/{field}` |
| 17 | Log format string | `fmt` given to `Formatter` (`io.py:5070-5085`); default at `io.py:5067` | Open | Parsed by `yuio.string.colorize`, so colour tags in it name paths directly |
| 18 | Destination channel | stderr, stdout, tty, user-made, LogTask | Closed set of kinds | Not in any path. Selects the theme *instance*: stderr theme adapted with the terminal palette; stdout theme adapted without a palette unless it is the same device (`io.py:771-797`, `3391-3394`); a user-made channel without a theme gets the un-adapted base theme (`io.py:2778-2788`) |
| 19 | Terminal is unicode | `term.is_unicode` (`term.py:308`) | Closed | Not in any path: selects `msg_decorations_unicode` or `msg_decorations_ascii` (`theme.py:1077-1081`) |
| 20 | Colour support | `NONE`, `ANSI`, `ANSI_256`, `ANSI_TRUE` (`color.py:765-789`) | Closed | Not in any path: applied when a string is turned into escape codes (`io.py:3365`, `3408`, `5113`, `5126`); also gates widgets (`term.py:380-387`) and live tasks (`io.py:5465-5469`); `for_term` fills `term/{name}` colours only for true colour (`theme.py:1837-1841`) |
| 21 | Terminal background | `DARK`, `LIGHT`, `UNKNOWN` (`term.py:124-145`) | Closed | Not in any path: `for_term` rewrites `low_priority_color_a/b` (`theme.py:1843-1876`) |
| 22 | Inline colour-tag name | any space-separated list of paths or `#rrggbb`; used in this area: `note`, `path` | Open | The tag text *is* the path (`string.py:1746-1747`) |
| 23 | Backtick span looks like a flag | yes / no (`string.py:1756-1759`) | Closed | Separate path: `flag` or `code` |
| 24 | Completion colour tag | produced here: `dir`, `symlink`, `exec`, `file`, `socket`, `pipe`, `block_device`, `char_device`, `corrected`, `original`, none | **Open**: public `color_tag=` (`complete.py:420`, `492`) | Stored on `Completion.group_color_tag`; widget.py makes it the last context segment, `menu/..:choice/{status}/{color_tag}` (`widget.py:3944-3998`) |
| 25 | File type of a completion | symlink, executable, socket, pipe, block device, char device | Closed | Besides the colour tag, a literal suffix character `@ * = \| # %` (`complete.py:1077-1113`) |
| 26 | Secret answer | `parser.is_secret()` (`io.py:1959`, `2026`) | Closed | Not in any path: a different widget, or no echo |

## 3. Caller-supplied styling

### 3.1 Public parameters in `io.py`

| Parameter | Defined at | What it takes | Call sites in `yuio/` and value passed |
|---|---|---|---|
| `raw(tag=)`, `MessageChannelBase.raw(tag=)` | `io.py:1473`, `3110` | tag string or `None` | Explicit: `io.py:1987` `"question"`. Defaults set by wrappers: `io.py:2816` `"info"`, `2838` `"warning"`, `2860` `"success"`, `2882` and `2925` `"error"`, `2948` and `2991` `"failure"`, `3015` `f"heading/{level}"`. No tag: `io.py:1637`, `1660`, `1686`, `1735`, `2032`, `2316`, `3062`, `4375`; `app.py:1301`; `cli.py:1961`, `1963`, `2276` |
| `**kwargs` on `info`, `warning`, `success`, `error`, `error_with_tb`, `failure`, `failure_with_tb`, `heading`, `md`, `rst`, `hl`, `hr`, `br` | `io.py:1069-1467`, `2803-3103` | forwarded to `raw`: `tag`, `wrap`, `add_newline`, `exc_info` | No call site in `yuio/` overrides `tag` except `io.py:1987`. Calls relying on the default tag: `complete.py` (17 info, 14 warning, 3 failure, 2 heading, 1 success), `app.py:1304`, `1307`, `1310`, `io.py:1522`, `1633`, `1731`, `2053`, `2058` |
| `heading(level=)` | `io.py:1302`; read at `io.py:3014` | any value, default `1` | `complete.py:1478`, `1481` (default) |
| `hr(weight=)` | `io.py:1389`; read at `io.py:3099` | `int` or `str`, default `1` | none outside `io.py` |
| `hl(syntax=)` | `io.py:1439`; read at `io.py:3079` | highlighter name | none outside `io.py` |
| `md(allow_headings=)`, `rst(allow_headings=)` | `io.py:1323`, `1346` | bool | none outside `io.py` |
| `ask(msg, details=, input_description=, default_description=)` | `io.py:1886-1896`, `2115` | strings; `msg` and `details` may contain colour tags (`io.py:1613`, `1929`) | no call site in `yuio/` outside docstrings |
| `wait_for_user(msg=)` | `io.py:2264-2268` | string with colour tags; default contains `<c note>` | none |
| `shell(prompt_marker=)` | `io.py:2526-2531` | text; drawn in hard-coded yellow | none |
| `setup(theme=, color=)` | `io.py:854-860` | theme object; colour-support setting | outside this area |
| `MessageChannelBase(term, theme=)`, `MessageChannel(.., theme=, highlighted=, multiline=, max_depth=, width=)`, `MessageChannel.from_stream(color_support=)` | `io.py:2768`, `3293-3302`, `3315-3324` | theme object; formatting flags; colour support | `io.py:3381` (`_StdChannel`), `io.py:4492` (`_LogTaskChannel`, term only) |
| `Task(msg, comment=, initial_status=)`, `Task.set_status`, `Task.comment`, `Task.subtask`, `wait(..)`, `async_wait(..)` | `io.py:3969-3989`, `4322`, `4356`, `4429`, `4707`, `4815` | text with colour tags; a `Task.Status` | `complete.py:1513` (heading only), `complete.py:1525`, `1536`, `1547`, `1558` (comments); `io.py:4372-4375`, `4467-4476` (status) |
| `Task._widget_class`, `LogTask._widget_class` | `io.py:3940`, `4582` | widget class used to draw a task | `io.py:4008`, `4653-4655` |
| `LogTask(max_lines=)` | `io.py:4615-4626` | pane height | none outside docstrings |
| `Formatter(fmt=, datefmt=, defaults=)`, `Formatter.default_format` | `io.py:5067-5085` | format string, parsed for colour tags | `io.py:5140` (default); `Handler()` at `app.py:1296`, `__init__.py:274`, `278` |

### 3.2 Internal parameters in `io.py`

| Parameter | Defined at | Call sites and value passed |
|---|---|---|
| `_details_str(.., color_path)` | `io.py:1607-1614` | `io.py:1953` `"menu/text/details:question"`; `io.py:2004` `"msg/text/details:question"` |
| `MessageChannelBase._get_indent(tag, ctx)` (protected override hook) | `io.py:3185-3206`; overridden at `io.py:4503-4519` | `io.py:3125` (the message's tag); `io.py:2009`, `2311` `"question"`; `io.py:4508` (super call) |
| `_QuestionBlock.color` | `io.py:1746` | `io.py:1956`, `2306`: colour of `menu/text:question`; `io.py:2007`, `2310`: colour of `msg/text:question` |
| `_QuestionBlock.render(ctx, width, indent, continuation_indent)` | `io.py:1748-1803` | `io.py:1810` `""`, `""` (widget form); `io.py:2010`, `2312-2314` (indent from `_get_indent("question", ..)`) |
| `yuio.widget.Text(text, decoration_path=, decoration_color_path=)` | widget.py:2655-2681 | `io.py:1833-1837`: `"menu/question/decoration"`, `"menu/decoration:question"`; `io.py:1841-1845`: `"menu/question/decoration_error"`, `"menu/decoration:question/error"` |
| `yuio.string.WithBaseColor(msg, base_color=)` | string.py:3958-3991 | `io.py:1842` path string `"menu/text:question/error"`; `io.py:3128-3130` a resolved colour, `msg/text:{tag}`; `io.py:5104` path string `f"log/{k}:{level}"` |
| `yuio.string.colorize(.., default_color=)` | string.py:1665-1671 | `io.py:1613`, `1929`, `1951`, `2292`, `2299-2300`: resolved colours; `io.py:5110`: path string `f"log:{level}"`; `io.py:1589`: no default |
| `ColorizedString.with_base_color(color)` | string.py:996 | `io.py:1799`, `1818` (`_QuestionBlock.color`); `io.py:4526` (`task/log`) |
| `yuio.widget.Line(ColorizedString)` | widget.py:2597 | `io.py:4969`, `4985`, `5002` (the "+N more" row) |
| `highlighter.highlight(text, theme=, syntax=)` | hl.py | `io.py:3162-3164`, `5124` (`"python-traceback"`) |
| `Widget.run(term, theme)` | widget.py | `io.py:1969`, `2308` |
| `yuio.widget.RenderContext(term, theme)` | widget.py:470 | `io.py:5173`, `5214` |
| `yuio.string.ReprContext(term=, theme=, ..)` | string.py:2247 | `io.py:3219-3223`, `3355` |
| `parser.widget(default, hint, default_description)`, `yuio.parse._secret_widget(parser, default, hint, default_description)` | parse.py | `io.py:1960-1964`; `hint` is a `yuio.desc.Desc` or `None` (`io.py:1933-1939`) |

### 3.3 Secondary modules

| Parameter | Defined at | Call sites and value passed |
|---|---|---|
| `CompletionCollector.add(.., color_tag=)` | `complete.py:412-447` | `complete.py:1067`, `1068`, `1071` `"dir"`; `complete.py:1082-1084` `"symlink"` or `"dir"`; `complete.py:1114` one of `None`, `"symlink"`, `"exec"`, `"file"`, `"socket"`, `"pipe"`, `"block_device"`, `"char_device"`. Not passed at `complete.py:874`, `git.py:1349`, `1353`, `1357`, `1361` |
| `CompletionCollector.add_group(color_tag=)` | `complete.py:492-512` | `complete.py:909`, `git.py:1345`, `1351`, `1355`, `1359`: never passed |
| `CompletionCollector._group_color_tag` (set directly) | `complete.py:346` | `complete.py:673` `"corrected"`; `complete.py:705` `"original"` |
| `Completion.group_color_tag` | `complete.py:182` | built at `complete.py:488` (the tag) and `complete.py:616` (`None`); read at `widget.py:4439` |
| `add(.., comment=)`, `add(.., dsuffix=)` | `complete.py:417-419` | comments: `complete.py:668-670`, `708`, `874`; `git.py:1353`, `1357`, `1361`. Suffixes: `complete.py:1083`, `1114` |
| `yuio.string.JoinStr(.., color=)` | string.py:3227-3247 (default `"code"`) | `config.py:1939` `color="path"`; `config.py:2149-2152` not passed, items pre-wrapped in `<c path>` |
| `yuio.string.Indent(e)` | string.py:3567 | `config.py:1331`, `1639`, `1691`, `1862`, `2153`, `2669`, `2680` (nested error under its parent's first line) |
| `with_prefix(handler, prefix="-> ")` | `exec.py:167-180` | `exec.py:383` `with_prefix(_logger)` |
| `exec(.., stdout=, stderr=)` | `exec.py:326`; resolved at `exec.py:115-137` | `git.py:373-380`: neither passed, so stderr lines go to logger `yuio.exec` at debug |

## 4. How surroundings affect style today

### 4.1 A `:context` suffix names the container or state

- `msg/text:{tag}` and `msg/decoration:{tag}`: the tag is the context (`io.py:3129`, `3203`).
- `menu/text:question`, `menu/decoration:question`, `menu/text/details:question`: "this text widget is the question of `ask`" (`io.py:1836`, `1949`, `1953`).
- `menu/text:question/error`, `menu/decoration:question/error`: "..and it is the error line" (`io.py:1842`, `1844`).
- `log/{field}:{level}` and `log:{level}`: the level is the context of every field (`io.py:5104`, `5110`).
- `hl/..:sh-usage` in desc.py: the hint is drawn "as shell usage" even inside a question (`desc.py:76`, `83`).

Because contexts are walked through every ancestor, a deeper path inherits from a shallower one and sometimes has to undo it. `msg/text/details:question` passes through `msg/text:question` (bold) on the way, so the theme value is `"regular secondary_color"` (`theme.py:1580`); the same is true of `menu/text/details:question` (`theme.py:1717`) and `menu/text:question/error` (`theme.py:1718`).

### 4.2 A base colour is handed down

| Where | Base | Goes under |
|---|---|---|
| `io.py:3128-3130` | `msg/text:{tag}` | the whole message body, including nested Md, Hl, Hr and interpolated values |
| `io.py:1818`, `1799` | the question colour, `msg/text:question` (the widget form has no hint or listing) | the hint and the listing, whose own colours come from `hl/..:sh-usage` |
| `io.py:1984`, `1997` | `msg/text:question` | the answer and the default marker, combined as `base \| code` |
| `io.py:1613`, `1929`, `1951`, `2292`, `2299-2300` | details colour or question colour, as `default_color` | the text and every colour tag inside it |
| `io.py:1842` | `menu/text:question/error` | the `ParsingError`, whatever it renders |
| `io.py:4526` | `task/log` | every line that goes through a LogTask channel: pane decoration, tag decoration, body and traceback |
| `io.py:5104` | `log/{field}:{level}` | each field value |
| `io.py:5110` | `log:{level}` | the literal text of the format string |

### 4.3 Colours stripped, reset or bypassed

- Windows, output not a terminal: the prompt is written as `str(prompt)`, one character at a time, so all colour is dropped (`io.py:1687-1689`).
- `raw` appends a hard-coded `Color.NONE` before the trailing newline (`io.py:3148`).
- The traceback is appended after the base colour and the indent are applied, so it has neither (`io.py:3150-3164`).
- The log message is not parsed for colour tags; only its `%` arguments are formatted (`io.py:5093-5096`). The format string is parsed (`io.py:5109-5111`).
- `Formatter.formatMessage`, `formatException` and `formatStack` return strings that already contain escape codes for the *stderr* terminal (`io.py:5090`, `5113`, `5121`, `5126`). `Handler.emit` wraps that string in a `ColorizedString` as plain text and prints it (`io.py:5144-5145`).
- Completion help sent to a shell has its colour tags removed (`complete.py:1207`).
- `dbg.print_report` and the shell-completion listing write plain text to `sys.__stdout__` (`dbg.py:375-376`; `complete.py:1445-1449`).

### 4.4 One component, different paths depending on its container

- **Question.** `_ask` and `wait_for_user` branch on `term.can_run_widgets` and pick `menu/..` or `msg/..` paths for the same question, the same details and the same decoration (`io.py:1946-1957` against `1990-2009`; `io.py:2296-2308` against `2309-2318`). `_details_str` exists only to take the path as an argument (`io.py:1607`).
- **Parse error for a question.** Widget form: `_error_widget` with three `menu/..:question/error` lookups (`io.py:1840-1845`). Plain form: an ordinary `error` message (`io.py:2053`, `2058`).
- **Message in a LogTask.** `_LogTaskChannel` overrides `_get_indent` to prepend the pane decoration to both indents (`io.py:4503-4519`), overrides `make_repr_context` to narrow the width by nesting depth (`io.py:4496-4501`), and re-bases the finished message on `task/log` in `_print` (`io.py:4526`).
- **Task.** Drawn by `widget.Task.draw` in the task area, or printed as a one-line message when tasks are not live (`io.py:4372-4375`). The one-line form ignores nesting.
- **Task row position.** `_TaskTree.draw` shifts each widget by `(level - 1) * 2` columns (`io.py:5042`); the widget itself does not know its level.
- **Theme instance.** `_StdChannel.theme` returns the stdout or the stderr adaptation (`io.py:3391-3394`); a plain `MessageChannelBase` falls back to the un-adapted theme (`io.py:2787-2788`); `Formatter` always takes the stderr one (`io.py:5090`, `5121`); the task area uses the stderr one (`io.py:842-850`).
- **Decoration table.** Unicode or ASCII, per terminal (`string.py:2375`).
- **Where a prompt goes.** `_prompt_channel` picks the tty channel under `--interactive`, else the stderr bypass channel (`io.py:1547-1555`); skip notices go to the normal stderr channel (`io.py:1911-1912`) or the prompt channel (`io.py:2039-2040`).
- **Subprocess output.** A channel handler means `info`; a logger handler means `debug`; the default stderr handler adds `"-> "` (`exec.py:127-132`, `167`, `383`).

## 5. Oddities

### 5.1 Paths looked up but not defined in `yuio/theme.py`

| Path | Site | What it resolves to |
|---|---|---|
| `log:{level}` | `io.py:5110` | Nothing. `log` has no colour of its own and no context entries, so the literal text of every log line is unstyled |
| `task/hole`, `task/hole/num` | `io.py:4952-4953` | Both fall back to `task` (`theme.py:1663`), so "+N" and " more" look the same |
| `log/{field}:{level}` for fields the theme does not list (`msg`, `args`, `exc_info`, `exc_text`, `stack_info`, any `extra` key) | `io.py:5104` | Nothing |
| `log/{field}:{level}` for a level the theme does not list (`notset`, custom names) | `io.py:5104` | The field's level-less colour |
| `msg/decoration:{tag}` for `info`, `warning`, `success`, `error`, `failure`, `question` | `io.py:3203` | `msg/decoration` (`theme.py:1571`). Only `:heading` and `:thematic_break` are defined |
| `msg/decoration:question`, `msg/decoration:error` as alias targets | `theme.py:1755-1756` | Same fallback, so the widget's error marker (`▲`) is drawn in the secondary colour, not the error colour |
| `msg/text:heading/{level}` for level ≥ 2 | `io.py:3129` | `msg/text:heading` |
| `menu/text:choice/{status}/file` | colour tag `"file"`, `complete.py:1101` | `menu/text:choice/{status}` |
| Decoration keys `info`, `warning`, `success`, `error`, `failure`, `heading/7` and up | `io.py:3201` | `""`: no decoration and no indent |

### 5.2 One visual thing styled through two paths

- **Question text**: `menu/text:question` while the widget is up (`io.py:1949`), `msg/text:question` in the record printed afterwards and in plain form (`io.py:1928`). The theme aliases one to the other (`theme.py:1716`).
- **Question decoration**: key `menu/question/decoration` with colour `menu/decoration:question` (`io.py:1835-1836`), or key `question` with colour `msg/decoration:question` (`io.py:2009`). Both are `"> "`.
- **Question details**: `menu/text/details:question` (`io.py:1953`) or `msg/text/details:question` (`io.py:2004`); identical values in the theme, not aliased.
- **Question error**: `menu/text:question/error` with a decoration (`io.py:1842-1844`), or `msg/text:error` with none (`io.py:2053`, `2058`).
- **Log message**: `log/message` for `%(message)s`, `log/colMessage` for `%(colMessage)s`; the theme mirrors one onto the other level by level (`theme.py:1651-1659`). `log/levelno` mirrors `log/levelname` the same way.
- **Config include chain**: `JoinStr(chain, sep=" -> ", color="path")` (`config.py:1939`) and `JoinStr([Format("<c path>%s</c>", p) ..], sep=" -> ")` (`config.py:2149-2152`).
- **Traceback**: appended as a coloured string in `raw` (`io.py:3160-3164`); rendered to escape codes in `Formatter.formatStack` (`io.py:5120-5127`).

### 5.3 Colours and symbols that do not go through the theme

| What | Site |
|---|---|
| Yellow prompt marker for bash, zsh, fish, PowerShell | `io.py:2594`, `2612`, `2634`, `2653` |
| `Color.NONE` reset before a message's newline | `io.py:3148` |
| `"+"` and `" more"` in the hidden-tasks row | `io.py:4972-4975`, `4988-4991`, `5005-5008` |
| Question punctuation `" ("`, `")"`, `" "`, `"["`, `"]"`, `":"` | `io.py:1770-1779`, `1825-1828`, `1982-1983`, `1996`, `2000` |
| Space after the prompt | `io.py:2019`, `2025`, `2317` |
| Two-space traceback indent (default of `ColorizedString.indent`, string.py:1217-1220) | `io.py:3164`, `5125` |
| Two columns per task nesting level | `io.py:4499`, `5042` |
| `*` echoed for each password character on Windows | `io.py:1716` |
| Continuation indent made of spaces as wide as the decoration | `io.py:3205` |
| `"-> "` prefix on subprocess stderr lines | `exec.py:167` |
| `" -> "` between included config files | `config.py:1939`, `2151` |
| File-type suffixes `@ * = \| # %` | `complete.py:1077-1113` |
| Comments `"corrected"`, `"corrected: "`, `"original"`, `"branch"`, `"remote"`, `"tag"` | `complete.py:668-670`, `708`; `git.py:1353`, `1357`, `1361` |
| Bug report fences and underlines (` ``` `, `~`) | `dbg.py:400`, `416`, `440`, `450` |
| `"Stderr:"` label in `ExecError` text | `exec.py:236` |

### 5.4 Other surprises

1. **A tag is one string used in three namespaces with two lookup rules.** It is a decoration key (exact match), a context of `msg/decoration` (prefix fallback) and a context of `msg/text` (prefix fallback) (`io.py:3129`, `3201`, `3203`). So `heading/7` gets a colour but no decoration, and a custom tag `error/fatal` would inherit the error colour but not any decoration. `task/log`, `task` and `code` are likewise both decoration keys and colour paths.
2. **The log level is pasted into a space-separated path list unescaped.** `get_color` splits on whitespace (`theme.py:1191`), and `level` is `record.levelname.lower()` (`io.py:5088`). A level named `Level 15` produces the lookups `log/name:level` and `15`; a level named `Notice Bold` would also look up `bold` and make every field bold.
3. **A level is matched by name.** Renaming a level with `logging.addLevelName` loses its theme colours (`io.py:5088`).
4. **`Formatter` styles for stderr whatever handler it is attached to.** It builds its context from the stderr channel and bakes escape codes for that terminal into the returned string (`io.py:5090`, `5113`, `5121`, `5126`).
5. **`md`, `rst`, `hl` and `hr` are `info` messages.** Their output sits under the `msg/text:info` base colour, and `tag=` on them changes that base (`io.py:3031-3034`, `3047-3050`, `3081`, `3100-3103`).
6. **A traceback in a LogTask pane has no pane decoration.** `_get_indent` only affects the body; the traceback is appended later with a two-space indent (`io.py:3125`, `3160-3164`, `4503-4519`).
7. **`task/log` is applied twice** to the pane decoration: once as its colour (`io.py:4512-4517`) and again as the base of the whole message (`io.py:4526`). `msg/text:question` is likewise applied twice to the answered-question record: as `default_color` (`io.py:1929`) and again through `tag="question"` (`io.py:1987`).
8. **The answered-question record drops parts.** After a widget, only question, colon and answer are printed; details and hint are not (`io.py:1980-1987`). `wait_for_user` leaves no record at all (`io.py:2308`).
9. **`wait_for_user` builds the plain prompt even when it will use the widget** (`io.py:2291-2292`, used only at `io.py:2310`).
10. **A caller's `color_tag` beats the "corrected" group tag.** `_CorrectingCollector.add` sets the group tag to `"corrected"` and then forwards the caller's `color_tag`, which `_add` prefers when it is not `None` (`complete.py:673-680`, `474-475`). A corrected directory keeps the `dir` tag.
11. **Task status lines printed as messages always go to module-level `raw`**, that is the stderr channel with no tag, even for a `LogTask` (`io.py:4375`).
12. **The compact plain-text question appends the colon after the default marker**; the expanded one has no colon at all (`io.py:1778-1779` against `io.py:2020-2025`). In the widget form the colon is also dropped whenever details are present (`io.py:1767`, `1785`).

## 6. Full inventory

Kinds: **colour** (a colour path is resolved here), **decoration** (a decoration key is resolved here), **base** (a colour or path is handed down to go under something), **tag** (a tag is passed and becomes paths later), **path passed** (a path literal is given to another module to resolve), **inline** (colour tags or backticks in a message literal), **stripped** (colour removed or reset), **hard-coded** (drawn without the theme), **other**.

### 6.1 `yuio/io.py`

| Site and function | Kind | Path, verbatim | Values of the dynamic parts | What is drawn | Drawn inside |
|---|---|---|---|---|---|
| `io.py:1522` `_place_notice` | tag | `warning` (default of `channel.warning`) | — | a notice | the given channel |
| `io.py:1541` `_wait_for_foreground` | inline | backticks → `code` | — | ``fg <pid>`` | warning notice |
| `io.py:1589` `_report_skipped_question` | other | `colorize(msg, *args)` with no default colour; tags come from the caller's `msg` | `msg`: the `ask` caller's question | the question, quoted | a backtick span of the warning notice |
| `io.py:1593`, `1600` `_report_skipped_question` | inline | backticks → `code` (or `flag`) | — | quoted question, quoted default value | warning notice |
| `io.py:1613` `_details_str` | colour, then base | `{color_path}` | `menu/text/details:question` (`io.py:1953`), `msg/text/details:question` (`io.py:2004`) | details text of a question, tags inside included | question block |
| `io.py:1633`, `1731` `_getpass_fallback`, `_getpass` | tag | `warning` | — | "Warning: Password input may be echoed." | prompt channel |
| `io.py:1637`, `1660`, `1686`, `1735` `_read`, `_getpass`, `_do_read` | tag | none (`raw` without tag) | — | the pre-rendered input line | prompt channel |
| `io.py:1688-1689` `_do_read` | stripped | `str(prompt)` | — | prompt on Windows without a tty | console |
| `io.py:1716` `_do_read` | hard-coded | `*` | — | echo of a password character | console |
| `io.py:1758-1763` `_QuestionBlock.render` | other | wraps the question with `indent` / `continuation_indent` | plain form: the `question` decoration and matching spaces; widget form: `""` | question lines | question |
| `io.py:1768-1779` `_QuestionBlock.render` | colour (already resolved) | `{color}` | colour of `msg/text:question` (plain) or `menu/text:question` (widget) | `" ("`, `")"`, `" "`, `":"` | last line of the question |
| `io.py:1786-1791` `_QuestionBlock.render` | other | details wrapped with the continuation indent | — | details lines | question |
| `io.py:1799` `_QuestionBlock.render` | base | `{color}` under `listing.body` | colour of `msg/text:question` | `- value` listing lines (→ desc.py) | plain question, expanded |
| `io.py:1818` `_QuestionBlock._hint_str` | base | `{color}` under `ctx.str(hint)` | colour of `msg/text:question` | the hint (→ desc.py) | plain question |
| `io.py:1823-1828` `_QuestionBlock._note_line` | colour (already resolved) | `{color}` | colour of `msg/text:question` | `(note)` line | plain question, expanded |
| `io.py:1835` `_question_widget` | decoration, path passed | `menu/question/decoration` | — | `> ` | question widget (→ `widget.Text`) |
| `io.py:1836` `_question_widget` | colour, path passed | `menu/decoration:question` | — | colour of that decoration | question widget |
| `io.py:1842` `_error_widget` | base, path passed | `menu/text:question/error` | — | the `ParsingError` text | error line under the input widget |
| `io.py:1843` `_error_widget` | decoration, path passed | `menu/question/decoration_error` | — | `▲ ` / `! ` | error line |
| `io.py:1844` `_error_widget` | colour, path passed | `menu/decoration:question/error` | — | colour of that decoration | error line |
| `io.py:1866-1873` `_AskWidget.layout` | other | `VerticalLayoutBuilder`; `rc.bell()` on error | — | question, input widget, error line stacked | prompt terminal |
| `io.py:1928` `_ask` | colour | `msg/text:question` | — | question text (plain form and record) | question |
| `io.py:1929` `_ask` | base (`default_color`) | value of the row above; tags from `msg` | `msg`: caller's | question text | question |
| `io.py:1949` `_ask` | colour | `menu/text:question` | — | question text in the widget | question widget |
| `io.py:1951` `_ask` | base (`default_color`) | value of the row above | — | question text | question widget |
| `io.py:1953` `_ask` | path passed | `menu/text/details:question` | — | details | question widget |
| `io.py:1956` `_ask` | base | colour of `menu/text:question` as `_QuestionBlock.color` | — | the `:` | question widget |
| `io.py:1960-1964` `_ask` | other | `hint`, `default_description` given to `parser.widget` / `_secret_widget` | — | input widget (→ parse.py) | under the question |
| `io.py:1969` `_ask` | other | `widget.run(term, ctx.theme)` | — | the whole widget | prompt terminal |
| `io.py:1980-1983` `_ask` | colour (already resolved) | colour of `msg/text:question` | — | `:` and a space | answered-question record |
| `io.py:1984` `_ask` | colour | `code`, OR-ed onto `msg/text:question` | — | the answer | answered-question record |
| `io.py:1987` `_ask` | tag | `question` → `[D: question]`, `msg/decoration:question`, `msg/text:question` | — | the record line | prompt channel |
| `io.py:1995-2000` `_ask` | colour | `msg/text:question` for `[` `]`; `code` OR-ed on for the text (`io.py:1997`) | — | default marker `[value]` | plain question |
| `io.py:2004` `_ask` | path passed | `msg/text/details:question` | — | details | plain question |
| `io.py:2007` `_ask` | base | colour of `msg/text:question` as `_QuestionBlock.color` | — | punctuation, hint base, listing base | plain question |
| `io.py:2009` `_ask` | tag (to `_get_indent`) | `question` → `[D: question]`, `msg/decoration:question` | — | `> ` and the continuation indent | plain question |
| `io.py:2019`, `2025` `_ask` | hard-coded | `Esc(" ")` | — | space before the cursor | input line |
| `io.py:2022` `_ask` | other | the decoration reused as the start of the input line | — | `> ` | input line, expanded layout |
| `io.py:2032` `_ask` | tag | none | — | pre-rendered question lines | prompt channel |
| `io.py:2039` `_ask` | tag | `warning` (through `_report_skipped_question`) | — | "Not asking .." | prompt channel |
| `io.py:2053` `_ask` | tag | `error` → `msg/text:error` | — | "Input is required." | prompt channel |
| `io.py:2058` `_ask` | tag | `error` → `msg/text:error` | — | the `ParsingError` (→ string.py) | prompt channel |
| `io.py:2265` `wait_for_user` | inline | `<c note>` → `note` | — | the word "enter" | question text |
| `io.py:2291` `wait_for_user` | colour | `msg/text:question` | — | prompt text, plain form | prompt |
| `io.py:2292` `wait_for_user` | base (`default_color`) | value of the row above | — | prompt text | prompt |
| `io.py:2297` `wait_for_user` | colour | `menu/text:question` | — | prompt text, widget form | prompt widget |
| `io.py:2299-2300` `wait_for_user` | base (`default_color`) | value of the row above | — | prompt text | prompt widget |
| `io.py:2306`, `2310` `wait_for_user` | base | question colour as `_QuestionBlock.color` | menu or msg variant | (no punctuation is added: `needs_colon` is `False`) | prompt |
| `io.py:2308` `wait_for_user` | other | `_WaitForUserWidget(block).run(term, ctx.theme)`; widget built by `_question_widget` (`io.py:2248`) | — | prompt widget | prompt terminal |
| `io.py:2311` `wait_for_user` | tag (to `_get_indent`) | `question` | — | `> ` | plain prompt |
| `io.py:2316`, `2318` `wait_for_user` | tag | none | — | pre-rendered prompt lines | prompt channel |
| `io.py:2409`, `2449`, `2467`, `2572`, `2676` `edit`, `shell` | inline | backticks → `code` | — | names such as `$VISUAL`, the editor, the exit code | a `UserIoError` message, drawn by whoever reports it |
| `io.py:2594`, `2612`, `2634`, `2653` `shell` | hard-coded | yellow (`\e[33m`, `%F{yellow}`, `set_color yellow`, `-ForegroundColor Yellow`) | — | prompt marker | the child shell's prompt |
| `io.py:2816` `MessageChannelBase.info` | tag | `info` | — | info message | channel |
| `io.py:2838` `.warning` | tag | `warning` | — | warning message | channel |
| `io.py:2860` `.success` | tag | `success` | — | success message | channel |
| `io.py:2882` `.error` | tag | `error` | — | error message | channel |
| `io.py:2925` `.error_with_tb` | tag | `error`; `exc_info` forced at `io.py:2928` | — | error message and traceback | channel |
| `io.py:2948` `.failure` | tag | `failure` | — | failure message | channel |
| `io.py:2991` `.failure_with_tb` | tag | `failure`; `exc_info` forced at `io.py:2994` | — | failure message and traceback | channel |
| `io.py:3015` `.heading` | tag | `heading/{level}` | `level`: caller's, default 1 | heading | channel |
| `io.py:3031-3034` `.md` | tag, other | `info`; body is `yuio.string.Md(msg, dedent=, allow_headings=)` | — | Markdown document | info message |
| `io.py:3047-3050` `.rst` | tag, other | `info`; body is `yuio.string.Rst(..)` | — | RST document | info message |
| `io.py:3062` `.br` | tag | none | — | empty line | channel |
| `io.py:3081` `.hl` | tag, other | `info`; body is `yuio.string.Hl(msg, *args, syntax=, dedent=)` | `syntax`: caller's | highlighted code | info message |
| `io.py:3100-3103` `.hr` | tag, other | `info`; body is `yuio.string.Hr(.., weight=)` | `weight`: caller's, default 1 | horizontal rule | info message |
| `io.py:3125` `.raw` | tag (to `_get_indent`) | `{tag}` | any | indent pair | message |
| `io.py:3128-3130` `.raw` | colour, then base | `msg/text:{tag}` | `info`, `warning`, `success`, `error`, `failure`, `heading/{level}`, `question`, or a caller's tag | message body | message |
| `io.py:3133-3143` `.raw` | other | `yuio.string.Wrap` or `yuio.string.Indent` with the indent pair | — | wrapped or indented body | message |
| `io.py:3148` `.raw` | stripped, hard-coded | `Color.NONE` | — | reset before the newline | message |
| `io.py:3161-3164` `.raw` | other | `yuio.hl.get_highlighter("python-traceback")`, `.highlight(tb, theme=ctx.theme, syntax=..)`, `.indent()` | — | traceback (`tb/..` paths, → hl.py) | after the message body |
| `io.py:3201` `._get_indent` | decoration | `{tag}` | as above | first-line decoration | message |
| `io.py:3203` `._get_indent` | colour | `msg/decoration:{tag}` | as above | colour of the decoration | message |
| `io.py:3205` `._get_indent` | hard-coded | spaces, `indent.width` of them | — | continuation indent | message |
| `io.py:3219-3223`, `3355` `make_repr_context` | other | `ReprContext(term=, theme=, width=..)` | theme: channel's | — | — |
| `io.py:3365`, `3408` `_print` | other | `msg.as_code(term.color_support)` | — | escape codes for the destination | stream or display |
| `io.py:4375` `Task.set_status` | tag | none; body is the task widget (`widget.Task.__colorized_str__`) | status | one-line task status | stderr channel |
| `io.py:4499-4500` `_LogTaskChannel.make_repr_context` | other | width reduced by `(level - 1) * 2` | level | wrapping width | LogTask pane |
| `io.py:4508` `_LogTaskChannel._get_indent` | tag | `{tag}` (super call) | any | tag decoration | pane line |
| `io.py:4509` `_LogTaskChannel._get_indent` | decoration | `task/log` | — | ` │  ` / ` \|  ` on every line | pane line |
| `io.py:4512` `_LogTaskChannel._get_indent` | colour | `task/log` | — | colour of the pane decoration | pane line |
| `io.py:4526` `_LogTaskChannel._print` | colour, then base | `task/log` | — | everything in the message | pane line, or stderr when not live |
| `io.py:4536` `_LogTaskChannel._print` | other | `append_log_line(line)` | — | a pre-rendered line | LogTask widget (→ widget.py) |
| `io.py:4952` `_TaskTree.layout` | colour | `task/hole` (undefined) | — | " more" | task area |
| `io.py:4953` `_TaskTree.layout` | colour | `task/hole/num` (undefined) | — | "+N" | task area |
| `io.py:4969-4977`, `4985-4993`, `5002-5010` `_TaskTree.layout` | hard-coded | `"+"`, `" more"` in a `yuio.widget.Line` | N | hidden-tasks row | task area |
| `io.py:5042` `_TaskTree.draw` | hard-coded | `rc.frame((level - 1) * 2, ..)` | level | horizontal shift of a task row | task area |
| `io.py:5088` `Formatter.formatMessage` | other | `level = record.levelname.lower()` | any level name | — | — |
| `io.py:5095` `Formatter.formatMessage` | other | `ColorizedString(msg).percent_format(record.args, ctx)` | — | log message with formatted arguments | log line |
| `io.py:5104` `Formatter.formatMessage` | base, path passed | `log/{k}:{level}` | `k`: every record attribute, `defaults` key or `extra` key; `level`: lower-cased level name | each field | log line |
| `io.py:5110` `Formatter.formatMessage` | base, path passed (`default_color`) | `log:{level}` (undefined) | `level` as above | literal text of the format string; its colour tags and backticks | log line |
| `io.py:5113`, `5126` `Formatter` | other | `.as_code(ctx.term.color_support)` of the stderr terminal | — | escape codes baked into the string | log line |
| `io.py:5122-5125` `Formatter.formatStack` | other | `get_highlighter("python-traceback")`, `.highlight(.., theme=ctx.theme, ..)`, `.indent()` | — | traceback or stack | after the log line |
| `io.py:5144-5145` `Handler.emit` | tag | none: `channel._print` directly, bypassing `raw` | — | the finished log line | stderr channel |
| `io.py:5173`, `5214` `_Display` | other | `yuio.widget.RenderContext(term, theme)` | stderr theme | — | task area |
| `io.py:5579`, `5583` `_YuioOutputWrapper` | other | text passed to the display unchanged | — | output of `print` | above the task area |

### 6.2 Secondary modules

| Site and function | Kind | Path, verbatim | Values of the dynamic parts | What is drawn | Drawn inside |
|---|---|---|---|---|---|
| `complete.py:420`, `446`, `474-475`, `488` `CompletionCollector.add`, `_add` | tag passed | `{color_tag}` → `menu/..:choice/{status}/{color_tag}` in widget.py | see next rows | a completion candidate | completion list (→ widget.py:4439) |
| `complete.py:673` `_CorrectingCollector.add` | tag passed | `corrected` | — | a corrected candidate, comment `"corrected"` / `"corrected: .."` | completion list |
| `complete.py:705`, `708` `_CorrectingCollector.finalize` | tag passed | `original` | — | the text as typed, comment `"original"` | completion list |
| `complete.py:1067`, `1068`, `1071` `File._process` | tag passed | `dir` | — | `./`, `../`, `~/` | completion list |
| `complete.py:1076-1084` `File._process` | tag passed, hard-coded | `symlink` (suffix `@`) or `dir` | — | a directory | completion list |
| `complete.py:1089-1114` `File._process` | tag passed, hard-coded | `symlink` `@`, `exec` `*`, `file`, `socket` `=`, `pipe` `\|`, `block_device` `#`, `char_device` `%`, or none | — | a file | completion list |
| `complete.py:1207` `_OptionSerializer._process_help` | stripped | `yuio.string.strip_color_tags(help)` | — | help text | shell completion data |
| `complete.py:1446-1449` `_run_completer_at_index` | hard-coded | plain `print` to `sys.__stdout__` | — | candidates for a shell | stdout |
| `complete.py:1459-1463` `_write_completions` | tag, inline | `failure`; backticks → `code` (``python -m <module>``, `$PATH`) | — | failure message | stderr |
| `complete.py:1466` | tag | `failure` | — | failure message | stderr |
| `complete.py:1469-1473` | tag, inline | `failure`; backticks around `%r` → `code` | — | failure message | stderr |
| `complete.py:1478`, `1481` | tag, inline | `heading/1`; backticks → `code` | — | heading with the program name | stderr |
| `complete.py:1485-1489` | tag, inline | `warning`; backticks → `code` | — | warning | stderr |
| `complete.py:1513`, `1525`, `1536`, `1547`, `1558` | other | `yuio.io.Task(heading)`, `t.comment(..)` | status from the `with` block | task row | task area |
| `complete.py:1517-1519` | tag, inline | `info`; `<c note>` → `note`; `<c path>` → `path` | — | "Wrote completion data to FILE" | stderr |
| `complete.py:1522`, `1612`, `1653`, `1757`, `1836` | tag, inline | `info`; `<c path>` | — | "Removed FILE" | stderr |
| `complete.py:1569` | tag | `success` | — | "All done! .." | stderr |
| `complete.py:1571` | tag, inline | `info`; backticks → `code` | — | "Run `prog --completions uninstall` .." | stderr |
| `complete.py:1587-1589`, `1593`, `1628-1630`, `1634`, `1740-1742`, `1746`, `1777-1779`, `1793-1795`, `1799`, `1805-1807`, `1810-1812`, `1815-1817` | tag, inline | `warning`; `<c note>` on the shell name; backticks → `code` | — | "Skipped SHELL: .." | stderr |
| `complete.py:1609`, `1648`, `1754`, `1830-1832`, `1923` | tag, inline | `info`; `<c note>`, `<c path>` | — | "Wrote SHELL script to FILE" | stderr |
| `complete.py:1686-1688`, `1694-1696`, `1710-1712`, `1858-1860`, `1866-1868` | tag, inline | `info`; `<c note>` on "Note:"; `<c path>`; backticks (`fpath`) → `code` | — | a note | stderr |
| `complete.py:1912-1914` | tag, inline | `warning`; `<c note>` on "Note:"; `<c path>` | — | a note | stderr |
| `config.py:1329-1331` `Config.load_from_env` | inline, other | backticks → `code`; `yuio.string.Indent(e)` | — | "Can't parse environment variable `NAME`:" + indented cause | a `ParsingError`, drawn by its reporter |
| `config.py:1637-1639`, `1689-1691`, `1860-1862` | inline, other | `<c path>` → `path`; `Indent(e)` | — | "Invalid config FILE:" + indented cause | `ParsingError` |
| `config.py:1713` | inline | backticks → `code` | — | "Unknown field `name`" | `ParsingError` |
| `config.py:1937-1940` `_format_include_chain` | base, path passed | `JoinStr(chain, sep=" -> ", color="path")` → `path` | — | " (included from A -> B)" | `ParsingError` |
| `config.py:2038` | inline | `<c path>` | — | "unknown config format for FILE" | `ParsingError` |
| `config.py:2065`, `2092` | inline | `<c path>` | — | "Invalid config FILE (included from ..): .." | `ParsingError` |
| `config.py:2147-2154` | inline, other | `<c path>` inside each `Format`; `JoinStr(.., sep=" -> ")` with its default `color="code"`; `Indent(e)` | — | "included from A -> B:" + indented cause | `ParsingError` |
| `config.py:2667`, `2671` | inline | backticks → `code` | — | "Can't parse `value` as `JsonValue`" | `ParsingError` |
| `config.py:1331`, `2669`, `2680` | other | `yuio.string.Indent(e)` | — | nested error, indented | `ParsingError` |
| `exec.py:129-130` `_resolve_handler` | tag | `info` (the channel's `.info`) | — | one subprocess output line | the channel, a LogTask pane included |
| `exec.py:131-132` `_resolve_handler` | other | `logger.debug` → log level `debug` | — | one subprocess output line | log line |
| `exec.py:167`, `383` `with_prefix`, `exec` | hard-coded | `"-> "` | — | prefix of each stderr line | log line at debug |
| `exec.py:236` `ExecError.__str__` | hard-coded | `"\n\nStderr:\n"` | — | captured stderr | exception text |
| `git.py:1353`, `1357`, `1361` `RefCompleter._process` | other | `comment="branch"`, `"remote"`, `"tag"`; no colour tag | — | comment beside a candidate | completion list |
| `git.py:1391` `CommitParser` | inline | backticks → `code` | — | "invalid git ref `x`" | `ParsingError` |
| `git.py:1404` `CommitParser`; `git.py:1415` `_RefParserImpl.describe` | other | `desc="<commit>"`; `yuio.desc.Metavar(f"<{name}>")` | name: ref, tag, branch, remote | the hint | question, CLI help |
| `dbg.py:400-450` `print_report` | hard-coded | no theme: ` ``` `, `~` underline, right-aligned keys | — | the bug report | `sys.__stdout__` or `dest` |

`term.py`, `util.py`, `secret.py` and `json_schema.py` have no lookups, no styling arguments and no inline markup. `term.py` supplies the terminal facts that axes 19-21 depend on (`term.py:124-145`, `291-308`, `315-339`, `380-387`). `secret.py` renders a secret as `***` (`secret.py:65`).

### 6.3 Addendum: `yuio/desc.py` (in no agent's list; drawn inside plain questions)

| Site and function | Kind | Path, verbatim | What is drawn | Drawn inside |
|---|---|---|---|---|
| `desc.py:76` `_append_punct` | colour | `hl/punct:sh-usage` (resolves through `hl/punct`) | `{`, `\|`, `}`, `[`, `]`, `...]`, the overflow mark | hint |
| `desc.py:83` `_append_value` | colour | `hl/value:sh-usage` | the delimiter between tuple elements | hint |
| `desc.py:93` `_append_token` | colour | `{color}`: `hl/metavar:sh-usage` (`desc.py:262`) or `hl/value:sh-usage` (`desc.py:289`) | a metavar such as `<int>`; a literal value | hint |
| `desc.py:573` `Ellipsis.__colorized_str__` | decoration | `overflow`, with a literal `…` fallback | truncation mark | hint |
| `desc.py:353-360` `Choice.listing` | hard-coded | `"- "` bullets | listing body | plain question, expanded |
| `desc.py:583-588` `_delimiter_note` | hard-coded | "space-separated", "comma-separated", `separated by ".."` | note text | plain question, expanded |

## 7. Coverage

### 7.1 What was read

- `yuio/io.py`: lines 566-5642 read in full, except the bodies of `Task.progress_size`, `progress_scale`, `iter`, `iter_time` and `async_iter_time` (4104-4320), which were skimmed and only call `self._widget.progress*` and `_request_update`. The module docstring (1-565) was searched, not read; its only matches are colour-tag examples (lines 168-207).
- `yuio/theme.py`: 990-1320 and the tables at 1320-1880.
- Secondary modules: searched, then the matching regions read. `yuio/exec.py` and `yuio/dbg.py` were read almost in full.
- Enough of `yuio/string.py`, `yuio/widget.py`, `yuio/hl.py` and `yuio/desc.py` to name what io calls and to see how tags, backticks and base colours are resolved.

### 7.2 Searches and counts

| Search | Where | Count | Outcome |
|---|---|---|---|
| The floor pattern `get_color\|get_msg_decoration\|check_color\|set_color\(\|to_color\(\|color_path\|with_base_color\|base_color` | `io.py` | 31 lines | reconciled below |
| `tag\s*=\|"tag"` | `io.py` | 10 lines | 1 forward (`1506`), 1 explicit (`1987`), 8 defaults |
| `_path\s*=` | `io.py` | 4 lines | `1835`, `1836`, `1843`, `1844` |
| `default_color` | `io.py` | 6 lines | `1613`, `1929`, `1951`, `2292`, `2300`, `5110` |
| `<c [a-z]` | `io.py` | 6 lines | 5 in the module docstring, 1 in code (`2265`) |
| Backticks in message literals | `io.py` code | 8 literals | `1541`, `1593`, `1600`, `2409`, `2449`, `2467`, `2572`, `2676` |
| `get_highlighter` | `io.py` | 2 | `3161`, `5122` |
| `ColorizedString\(` | `io.py` | 16 | all in rows above (question block, indents, hole row, formatter, handler) |
| `raw\(` | `io.py` | 19 lines | 2 definitions, 1 forward (`1504`), 16 calls; every call is classified by tag in 3.1 |
| `\brc\.` | `io.py` | 15 lines | 2 lookups (`4952`, `4953`), `bell`, `frame`, `set_final_pos`, `prepare`, `finalize`, `render`, height reads |
| `Color\.` | `io.py` code | 1 | `3148` |
| The floor pattern | `exec.py`, `git.py`, `dbg.py`, `config.py`, `complete.py`, `util.py`, `secret.py`, `json_schema.py` | 0 each | no direct lookups |
| The floor pattern | `term.py` | 1 | a docstring mention of `get_color_setting` (`term.py:591`) |
| The floor pattern | `desc.py` | 4 | `76`, `83`, `93`, `573` |
| `<c [a-zA-Z#]` | `complete.py` | 29 lines | 24 `<c note>`, 19 `<c path>` |
| `<c [a-zA-Z#]` | `config.py` | 7 lines | 7 `<c path>` |
| `yuio\.io\.[a-z_]+\(` | `complete.py` | 37 | 17 info, 14 warning, 3 failure, 2 heading, 1 success |
| `color_tag\|color=` | `complete.py` | 36 lines | 7 places pass or set a tag (`673`, `705`, `1067`, `1068`, `1071`, `1082-1084`, `1114`), fed by 9 literal assignments (`1076`-`1112`); the rest are definitions and plumbing |
| `color=` | `config.py` | 1 | `1939` |
| `group_color_tag\|color_tag` | `yuio/*.py` outside `complete.py` | `widget.py` only | consumer at `widget.py:4439` |
| Lookups and styling arguments | `yuio/ext/**/*.py`, `yuio/scripts/*.py` | 0 | nothing there |
| Call sites of io message functions | `yuio/*.py` outside `io.py` | `app.py` 4 (plus 1 docstring), `cli.py` 3, `complete.py` 37 | `string.py` 7 and `__init__.py` 1 are docstring examples |

### 7.3 Reconciling the floor of 31

- 4 lines are not lookups: `get_color_setting` in the docstring, `__all__`, its definition and a docstring reference (`io.py:28`, `541`, `965`, `3332`).
- 27 lines are lookups or hand-downs, and every one has a row in 6.1: `1608`, `1613`, `1799`, `1818`, `1836`, `1842`, `1844`, `1928`, `1929`, `1949`, `1980`, `1984`, `1995`, `1997`, `1999`, `2007`, `2291`, `2297`, `3129`, `3201`, `3203`, `4509`, `4512`, `4526`, `4952`, `4953`, `5104`.

Sites the floor pattern misses, all in 6.1:

- Decoration keys passed as `decoration_path=`: `1835`, `1843`.
- Path literals passed positionally: `1953`, `2004`.
- Tags: `1987`, `2009`, `2311`, and the eight defaults at `2816`-`3015`.
- A path given as `default_color=`: `5110`.
- Colours resolved earlier and reused: `1951`, `1956`, `2292`, `2299-2300`, `2306`, `2310`.
- Inline markup: `2265` and the eight backtick literals.
- Hand-offs to other modules that carry styling: `3032`, `3048`, `3081`, `3101` (Md, Rst, Hl, Hr), `3161-3164` and `5122-5125` (traceback highlighter), `1960-1964` (parser widget), `1969` and `2308` (widget run with a theme), `4375` (task widget as a message), `4536` (pane lines), `5173` and `5214` (render context).
- Things drawn with no lookup at all: `1688-1689`, `1716`, `2594`, `2612`, `2634`, `2653`, `3148`, `3205`, `4969-5010`, `5042`.

### 7.4 Not covered

- What `yuio.string`, `yuio.widget`, `yuio.hl`, `yuio.parse`, `yuio.doc`, `yuio.cli` and `yuio.app` do with what io hands them; other agents own those.
- `yuio/md.py`, `yuio/rst.py`, `yuio/color.py`, `yuio/ty.py` and `yuio/__init__.py` were not audited. `__init__.py` was read only for `PrettyException` and the logger setup (`__init__.py:148-208`, `211-278`).
- `test/` and `examples/` were not searched; call sites are reported for `yuio/` only.
