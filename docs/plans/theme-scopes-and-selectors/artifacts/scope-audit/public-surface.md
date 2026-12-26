# Theme paths: the public surface outside the rendering code

Read-only inventory of what yuio tells users about colour paths, decoration
paths and colour tags, and which paths anything outside the package's rendering
code depends on. Nothing in the repo was changed and no tests were run. The
tables in `yuio/theme.py` were read by importing the module, which is how the
"defined" columns below were checked.

Paths are relative to `/home/tami/p/yuio`.

## Headline findings

- The whole contract lives in one module docstring and one attribute docstring:
  `yuio/theme.py:64-537` (reference of paths) and `yuio/theme.py:855-914`
  (`Theme.colors`, the only human-facing prose on path syntax). The by-example
  page `docs/source/by_example/themes.rst` adds no rules, only examples and links.
- The merged `DefaultTheme` tables hold 285 colour keys, 76 ASCII decorations and
  77 Unicode decorations. 178 of the 285 colour keys match a documented name or
  pattern; 107 do not. 83 of those 107 are two families no documentation
  mentions at all: `role/*` (51) and `msg/text:admonition/*` (32). The
  decorations those families use are undocumented too.
- The AI guidance (`yuio/ext/ai/_data/guidance/references/theming.md`) documents
  more than the human docs do: hex literals, the `tag=` lever, `strong`/`em`/
  `kbd`/`gui`/`black`/`white`, and the "dead key" `msg/decoration:task`.
- Tests pin the lookup semantics (prefix inheritance, context fallback, value
  redirection, whitespace-combined values, hex literals) far more precisely than
  any prose does: `test/test_theme.py:73-164`.
- 14 real names appear inside `<c ...>` tags across the repo (155 tag
  occurrences). Two of them are full paths with a context, used only by
  `yuio/cli.py`: `msg/text:code/sh-usage` and `hl/flag:sh-usage`.

How "defined" is used below:

- **exact**: the string is a key of the merged `DefaultTheme` table.
- **inherits**: no exact key, but lookup lands on a defined ancestor, so it has a
  default colour.
- **none**: no key and no ancestor with a value; lookup returns `Color.NONE`.

---

## 1. The documented contract

### 1.1 Colour paths and the `:context` suffix

The only prose that defines the syntax, `yuio/theme.py:857-888` (docstring of
`Theme.colors`):

> Mapping of color paths to actual colors.
>
> Themes use color paths to describe styles and colors for different parts of an
> application. Color paths are similar to file paths, they use snake case
> identifiers separated by slashes, and consist of two parts separated by a colon.
>
> The first part represents an object, i.e. what we're coloring.
>
> The second part represents a context, i.e. what is the state or location of an
> object that we're coloring.
>
> For example, a color for the filled part of the task's progress bar has path
> `"task/progressbar/done"`, a color for a text of an error log record has path
> `"log/message:error"`, and a color for a string escape sequence in a
> highlighted python code has path `"hl/str/esc:python"`.
>
> A color at a certain path is propagated to all sub-paths. For example, if
> `"task/progressbar"` is bold, and `"task/progressbar/done"` is green, the final
> color will be bold green.
>
> Each color path can be associated with an instance of `Color` or with another
> path. [...] If path is mapped to another path, then the path is associated with
> the color value for that other path (please don't create recursions here).
>
> You can combine multiple paths within the same mapping by separating them with
> whitespaces. In this case colors for those paths are combined.

Followed by the example at `yuio/theme.py:892-900` (`"tb/heading": "heading_color
error_color"`), and:

- Inheritance between theme classes, `yuio/theme.py:902-904`: "When deriving from
  a theme, you can override this mapping. When looking up colors via `get_color`,
  base classes will be tried for color, in order of method resolution."
- Immutability, `yuio/theme.py:906-908`: "This mapping becomes immutable once a
  theme class is created. The only possible way to modify it is by using
  `set_color` or `_set_color_if_not_overridden`."
- Threading, `yuio/theme.py:910-912`: "A theme is not synchronized. Set its
  colors before passing it to `yuio.io.setup`". Same warning on the class,
  `yuio/theme.py:819-822`.

What the prose promises about naming and structure:

| Promise | Where |
| --- | --- |
| Identifiers are snake case, separated by `/` | `yuio/theme.py:860-861` |
| Exactly two parts separated by `:`; first is the object, second the context (state or location) | `yuio/theme.py:861-867` |
| A colour at a path propagates to all sub-paths | `yuio/theme.py:874-876` |
| A value is a `Color` or another path; several paths separated by whitespace are combined | `yuio/theme.py:878-888` |
| Every colour of `DefaultTheme` other than the main colours is "expressed in terms of main colors, so changing a main color will have an effect on the entire theme" | `yuio/theme.py:1385-1387` |
| `black`, `white` and background tags are deliberately not defined | `yuio/theme.py:95-102` |
| "Any item added to `Theme.colors` will be available for use as color tag" | `docs/source/by_example/themes.rst:72-73` |

Nothing in the human docs explains how the context part falls back (what
`x/a/q:y` resolves to), that hex literals are accepted as values, or that a
context may itself contain `/`. The AI guidance states part of it,
`yuio/ext/ai/_data/guidance/references/theming.md:39-43`:

> A path is `loc/segments:ctx/segments` — `loc` (what's being colored [...]) and
> `ctx` (its state/location, e.g. `running`) each split on `/`; either half may
> be empty. A color at a path propagates to every sub-path [...].

and the value forms at `theming.md:45-60`, including "a literal hex color:
`"#RRGGBB"` (foreground) or `"bg#RRGGBB"` (background, case-insensitive `bg#`
prefix)".

### 1.2 Decorations

- `yuio/theme.py:826-835`, `Theme.msg_decorations_unicode`: "Decorative symbols
  for certain text elements, such as headings, list items, etc. This mapping
  becomes immutable once a theme class is created."
- `yuio/theme.py:837-841`, `Theme.msg_decorations_ascii`: "Like
  `msg_decorations_unicode`, but suitable for non-unicode terminals."
- `yuio/theme.py:1072-1081`, `get_msg_decoration(key, /, *, is_unicode)`: "Get
  message decoration by name." The body returns `""` for an unknown key.
- The reference of decoration names is `yuio/theme.py:330-537`. It never calls
  them "paths" in prose, but the directive is `.. decoration-path::`
  (`docs/source/_extensions/yuio_objects.py:38-39`) and widget parameters are
  named `decoration_path` (`yuio/widget.py:2603-2606`, `2661-2665`, `2865-2866`).
- Decoration keys have no `:context` part and no inheritance. No document says
  so; it follows from the lookup being a plain dict `get` (`yuio/theme.py:1081`).
- `hr` styles are extensible by adding decorations: "Additional styles can be
  added through `Theme.msg_decorations`", `yuio/io.py:1407-1408` and
  `yuio/string.py:4008-4009`.
- Width constraints stated in prose: `overflow` "Must be one character wide"
  (`yuio/theme.py:385`); `done_symbol`, `pending_symbol` and each character of
  `transition_pattern` must be one character wide (`yuio/theme.py:396-407`).

### 1.3 Colour tags

`yuio/io.py:156-209`, section "Coloring the output" (label `color-tags`):

> By default, all messages are colored according to their level (i.e. which
> function you use to print them).
>
> If you need inline colors, you can use special tags in your log messages:
> `yuio.io.info("Using the <c code>code</c> tag.")`
>
> You can combine multiple colors in the same tag:
> `yuio.io.info("<c bold green>Success!</c>")`
>
> Only tags that appear in the message itself are processed [...]
>
> See full list of tags in `yuio.theme <common-tags>`.

Backticks and escaping are covered at `yuio/io.py:196-207`. The tutorial repeats
the pointer: `docs/source/by_example/hello_world.rst:50-52` ("`<c ...>` is a
color tag. Read about its syntax in yuio.io, see full list of tags in
yuio.theme") and `docs/source/by_example/interactive_things.rst:37-38, 53, 65`.
`interactive_things.rst:134-135` says, about the `color="magenta"` argument of
`JoinRepr`: "You can pass multiple color tags in the same string, just separate
them with spaces."

The link between tags and paths is stated once for humans,
`docs/source/by_example/themes.rst:72-73`, and once in the class docstring,
`yuio/theme.py:1331-1332` ("This theme defines common colors that are commonly
used in inline color tags"). The guidance says it directly, `theming.md:67`:
"Adding any key to `colors` makes it usable as an inline `<c key>` tag".

### 1.4 The message-level `tag`

`yuio/io.py:1486-1492`, the `tag` parameter of `raw`:

> tag that will be used to add color and decoration to the message. Decoration
> is looked up by path `{tag}` (see `Theme.msg_decorations`), and color is looked
> up by path `msg/text:{tag}` (see `Theme.colors`).

The decoration's own colour, `msg/decoration:{tag}`, is not mentioned there; it
is documented in the reference at `yuio/theme.py:135-154`. The guidance explains
the custom-tag workflow at `theming.md:77-98` and
`yuio/ext/ai/_data/guidance/references/io-output.md:77-80`.

### 1.5 How a user is told to customise

1. Subclass `DefaultTheme` and install an instance:
   `docs/source/by_example/themes.rst:10-41`.
2. "The easiest way to customize default theme is to change main colors":
   `themes.rst:50`, with `examples/docs/themes_accent_colors.py:6-11`.
3. Add a key to `colors` to get a new tag: `themes.rst:72-78`,
   `examples/docs/themes_tags.py:5-12`.
4. "All other colors can be configured in the same way": `themes.rst:95-98`,
   pointing at `Theme.colors` and the `all-color-paths` reference.
5. Override `for_term` for per-destination colours and return the copy from
   `super().for_term(...)`: `themes.rst:104-108`,
   `examples/docs/themes_dynamic_colors.py`, docstring at
   `yuio/theme.py:958-986`.
6. Decorations: override `msg_decorations_unicode` / `msg_decorations_ascii`:
   `themes.rst:128-168` (examples only, no prose), `docs/source/cookbook/log_tasks.rst:72-84`.
7. `_set_color_if_not_overridden` / `_set_msg_decoration_*_if_not_overridden`:
   "should be called from `__init__` or `for_term` implementations [...] It will
   only set the color if it was not overridden by any child class",
   `yuio/theme.py:1089-1096`, `996-1004`, `1037-1045`.
8. `Theme.check()`: "Check theme for recursion. This method is slow, and should
   be called from unit tests of your application", `yuio/theme.py:1274-1279`.

---

## 2. Documented paths

### 2.1 `yuio/theme.py` module docstring, colour section (lines 64-328)

**Common tags** (`yuio/theme.py:71-102`). All exact, in `BaseTheme.colors`
(`yuio/theme.py:1336-1377`): `code`, `note`, `path`, `flag`, `bold`, `b`, `dim`,
`d`, `italic`, `i`, `underline`, `u`, `inverse`, `regular`, `normal`, `muted`,
`red`, `green`, `yellow`, `blue`, `magenta`, `cyan`. The note at lines 97-102
says `black`, `white` and background tags are not defined; `black` and `white`
are exact keys (`yuio/theme.py:1369`, `1376`).

**Main colours** (`yuio/theme.py:106-120`). All exact (`yuio/theme.py:1557-1567`):
`heading_color`, `primary_color`, `accent_color`, `accent_color_2`,
`secondary_color`, `error_color`, `warning_color`, `success_color`,
`critical_color`, `low_priority_color_a`, `low_priority_color_b`.

**`term/{color}`** (`yuio/theme.py:124-133`): 18 names. All exact, generated at
`yuio/theme.py:1760` with value `Color.NONE` and filled in by
`DefaultTheme.for_term` (`yuio/theme.py:1837-1841`).

**`msg/decoration:{tag}`** (`yuio/theme.py:135-154`):

| Documented | Status | Table line |
| --- | --- | --- |
| `msg/decoration:info`, `:warning`, `:error`, `:success`, `:failure`, `:question`, `:list`, `:quote`, `:code` | inherits `msg/decoration` | 1571 |
| `msg/decoration:heading/{level}`, `msg/decoration:heading/section` | inherits `msg/decoration:heading` | 1572 |
| `msg/decoration:thematic_break` | exact | 1573 |
| `msg/decoration:hr/{weight}` | inherits `msg/decoration` | 1571 |

**`msg/text:{tag}`** (`yuio/theme.py:156-164`):

| Documented | Status | Table line |
| --- | --- | --- |
| `msg/text:info` "and all other tags from `msg/decoration`" | `info` 1586, `warning` 1583, `error` 1581, `success` 1584, `failure` 1585, `heading` 1575, `heading/1` 1576, `heading/section` 1577, `question` 1579, `code` 1574, `thematic_break` 1587 exact; `list`, `quote`, `hr/{weight}` none | |
| `msg/text:paragraph` | none | |
| `msg/text/details:question` | exact | 1580 |
| `msg/text:code/{syntax}` | inherits `msg/text:code` | 1574 |

**`task/...:{status}`** (`yuio/theme.py:166-185`), `status` is `running`, `done`
or `error`:

| Documented | Status | Table line |
| --- | --- | --- |
| `task/decoration` | exact, and the only one with `:running`, `:done`, `:error` keys | 1664-1667 |
| `task/progressbar/done`, `/done/start`, `/done/end` | exact | 1668-1670 |
| `task/progressbar/pending` | exact | 1671 |
| `task/progressbar/pending/start`, `/pending/end` | inherits `task/progressbar/pending` | 1671 |
| `task/heading`, `task/progress`, `task/comment` | exact | 1672-1674 |

**`hl/{token}:{syntax}`** (`yuio/theme.py:187-217`):

| Documented | Status | Table line |
| --- | --- | --- |
| `hl/comment`, `hl/kwd`, `hl/lit`, `hl/key`, `hl/anchor`, `hl/punct`, `hl/str`, `hl/str/esc`, `hl/type`, `hl/meta`, `hl/added`, `hl/removed`, `hl/prog`, `hl/flag` | exact | 1679-1692 |
| `hl/lit/builtin`, `hl/lit/num`, `hl/lit/num/bin`, `/oct`, `/dec`, `/hex`, `hl/lit/date` | inherits `hl/lit` | 1684 |
| `hl/str/prefix` | inherits `hl/str` | 1680 |
| `hl/type/builtin`, `hl/type/user` | inherits `hl/type` | 1685 |
| `hl/metavar`, `hl/value` | none as written; only `hl/metavar:sh-usage` and `hl/value:sh-usage` are keys | 1696-1697 |

**Tracebacks** (`yuio/theme.py:219-234`): `tb/heading`, `tb/message`,
`tb/frame/{location}/file/module`, `/file/line`, `/file/path`, `/code`,
`/highlight` with `location` in `lib`, `usr`. All 12 exact
(`yuio/theme.py:1698-1710`).

**`log/{part}:{level}`** (`yuio/theme.py:236-245`): a pattern, no names listed.
36 keys exist (`yuio/theme.py:1624-1659`).

**Input widget** (`yuio/theme.py:247-255`): `menu/decoration:input`,
`menu/text:input`, `menu/text/esc:input`, `menu/text/error:input`,
`menu/text/placeholder:input`. None exact; each inherits its context-free parent
(`menu/decoration` 1753, `menu/text` 1714, `menu/text/esc` 1725,
`menu/text/error` 1726, `menu/text/placeholder` 1752).

**Grid widgets** (`yuio/theme.py:257-299`): six templates
`menu/{decoration|decoration/comment|text|text/comment|text/prefix|text/suffix}:choice/{status}/{color_tag}`,
`status` in `normal`, `active`; `color_tag` in `none`, `selected`, `dir`, `exec`,
`symlink`, `socket`, `pipe`, `block_device`, `char_device`, `original`,
`corrected`. 25 concrete keys exist (`yuio/theme.py:1728-1749`, `1757-1759`).
Plus `menu/text:choice/status_line` (1750) and
`menu/text:choice/status_line/number` (1751), both exact.

**Question widget** (`yuio/theme.py:301-309`): `menu/decoration:question` (1755),
`menu/text:question` (1716), `menu/text/details:question` (1717),
`menu/decoration:question/error` (1756), `menu/text:question/error` (1718). All
exact.

**Full-screen help menu** (`yuio/theme.py:311-318`):
`menu/text/help_key:help_menu` (1723) and `menu/text/help_sep:help_menu` (1724)
exact; `menu/text/heading:help_menu` inherits `menu/text/heading` (1715);
`menu/decoration:help_menu` inherits `menu/decoration` (1753).

**Inline help** (`yuio/theme.py:320-327`): `menu/text/help_info:help`,
`menu/text/help_msg:help`, `menu/text/help_key:help`, `menu/text/help_sep:help`.
All exact (1719-1722).

### 2.2 `yuio/theme.py` module docstring, decoration section (lines 330-537)

| Documented | Status |
| --- | --- |
| `info`, `warning`, `error`, `success`, `failure` (335-353) | not in either table; lookup gives `""` |
| `heading/{level}` (355) | `heading/1` .. `heading/6` in both (1393-1398, 1472-1477) |
| `heading/section`, `question`, `list`, `quote`, `code`, `thematic_break`, `overflow` (359-385) | both tables |
| `progress_bar/{start_symbol, done_symbol, pending_symbol, end_symbol, transition_pattern}` (387-407) | both tables (1409-1413, 1502-1506) |
| `spinner/pattern`, `spinner/static_symbol` (440-452) | both tables |
| `hr/{weight}/{left_start, left_middle, left_end, middle, right_start, right_middle, right_end}`, weights `0`, `1`, `2` (454-480) | weights `1` and `2` in both tables (1417-1430, 1488-1501); weight `0` has no entries |
| `menu/input/decoration`, `menu/input/decoration_search` (504-509) | both tables |
| `menu/question/decoration`, `menu/question/decoration_error` (511-516) | both tables |
| `menu/choice/decoration/active_item`, `/selected_item`, `/deselected_item` (518-524) | both tables |
| `menu/help/decoration` (530) | Unicode only (1517) |
| `menu/help/key/{key}`: `ctrl`, `shift`, `enter`, `escape`, `insert`, `delete`, `backspace`, `tab`, `home`, `end`, `page_up`, `page_down`, `arrow_up`, `arrow_down`, `arrow_left`, `arrow_right`, `space`, `f1`..`f12` (531-536) | both tables (1439-1467, 1519-1547) |

### 2.3 Other docstrings in `yuio/`

| Where | Names or patterns | Status |
| --- | --- | --- |
| `yuio/theme.py:869-872` | `task/progressbar/done`, `log/message:error`, `hl/str/esc:python` | first exact; other two inherit (`log/message` 1651, `hl/str/esc` 1681) |
| `yuio/theme.py:875` | `task/progressbar` | not a key (illustration) |
| `yuio/theme.py:894-900` | `heading_color`, `error_color`, `tb/heading` | exact |
| `yuio/theme.py:982` (`for_term` example) | `accent` | none; the main colour is `accent_color` |
| `yuio/theme.py:431-438` (progress bar example) | five `progress_bar/*` keys, set on an attribute named `msg_decorations` | keys exact; the attribute does not exist (see 7) |
| `yuio/io.py:168`, `174`, `207` | tags `code`, `bold`, `green`, `red` | exact |
| `yuio/io.py:1489-1491` | `{tag}`, `msg/text:{tag}` | patterns |
| `yuio/io.py:4566` (`LogTask`) | `task/log` "theme entry" | exact as colour (1675) and as decoration (1401, 1480) |
| `yuio/io.py:5056-5058` (`Formatter`) | `log/{name}:{level}`, `log/asctime:info` | inherits `log/asctime` (1631) |
| `yuio/widget.py:3524-3528` (`Option.color_tag`) | `menu/{element}:choice/{status}/{color_tag}` | pattern |
| `yuio/widget.py:2603-2606`, `2661-2665`, `2865-2866` | parameters `decoration_path`, `decoration_color_path` | no names given |
| `yuio/complete.py:431-432`, `502-506` | parameter `color_tag`, "See `yuio.widget.Option.color_tag`" | no names given |
| `yuio/hl.py:60-63`, `75-90` | token names `lit/builtin`, `lit/num`, `str`, `punct` | resolve under `hl/` as in 2.1 |
| `yuio/hl.py:659-660` | `hl/{token}:{syntax}` | pattern |
| `yuio/hl.py:302-304` | "theme that will be used to look up color tags"; `default_color`: "color or color path" | no names |
| `yuio/string.py:1688-1689` (`colorize`) | `default_color`: "color or color tag to apply to the entire text" | no names |
| `yuio/string.py:2351-2375` | `ReprContext.get_color`, `to_color`, `get_msg_decoration` | no names |
| `yuio/string.py:4001-4030`, `yuio/io.py:1400-1408` | `hr` weights `0`, `1`, `2`; overrides `left_start` .. `right_end` | as in 2.2 |

### 2.4 `docs/source/`

| Where | Names | Status |
| --- | --- | --- |
| `docs/source/index.rst:52` | tag `bold` | exact |
| `docs/source/by_example/hello_world.rst:50` | `<c ...>` (placeholder) | |
| `docs/source/cookbook/custom_tasks.rst:49` | `:color-path:` reference to `task/...:{status}` | pattern |
| `docs/source/cookbook/log_tasks.rst:75-84` | decoration `task/log`, colour `task/log` | exact |
| `docs/source/by_example/themes.rst` | no path named in prose; all through `literalinclude` (see 3) | |
| `docs/source/internals/theme.rst:1-4` | `.. automodule:: yuio.theme` only | |

The other 40 `.rst` files name no path, tag or decoration.

### 2.5 `yuio/ext/ai/_data/guidance/`

`references/theming.md`:

| Lines | Names | Status |
| --- | --- | --- |
| 14-17 | `bold`/`b`, `dim`/`d`, `italic`/`i`, `underline`/`u`, `inverse`, `normal`, `muted`, `black`, `red`, `green`, `yellow`, `blue`, `magenta`, `cyan`, `white`, `code`, `note`, `strong`, `em`, `path`, `flag`, `kbd`, `gui` | all exact; `regular` is missing from this list |
| 17-18 | trees `msg/*`, `task/*`, `hl/*`, `menu/*` | families |
| 31-33, 53-55, 71 | `accent_color`, `task/progressbar/done/start`, `/end`, `term/bright_yellow`, `term/bright_red`, `heading_color`, `error_color`, `tb/heading`, `custom_tag` | exact, except user-defined `custom_tag` |
| 40-42 | `task/progressbar/done`, `task/progressbar`, context `running` | first exact |
| 77-98 | `msg/text:<tag>`, `msg/decoration:<tag>`, tags `info`, `warning`, `error`, `success`, `failure`, `question`, `task`, `heading/1`..`heading/6`, `heading/section`, `list`, `quote`, `code`, `mytag` | as in 2.1 and 2.2 |
| 100-110 | `msg/decoration:task` (described as having no effect), `task/decoration` (+`:running`, `:done`, `:error`), `task/heading`, `task/progress`, `task/comment`, `task/log`, `task/progressbar/done` (+`/start`, `/end`), `task/progressbar/pending`, `secondary_color` | exact, except `msg/decoration:task` which inherits `msg/decoration` |
| 158-163 | decorations `heading/1`..`heading/6`, `list`, `quote`, `code`, `task`, `task/log`, `progress_bar/*`, `spinner/pattern`, `spinner/static_symbol`, "the `hr/*` and `menu/*` families" | exact |
| 175-177 | `progress_bar/done_symbol`, `progress_bar/pending_symbol`, `spinner/pattern` | exact |
| 220, 234-237 | `dark_magenta_bg` (user-defined), `term/<name>`, `term/bright_blue` | `term/*` exact |
| 274-275 | `task/progressbar/done/start`, `/end` | exact |

Other guidance files:

| Where | Names | Status |
| --- | --- | --- |
| `references/io-output.md:43-45` | tags `info`, `warning`, `heading/{level}` | |
| `references/io-output.md:77-80`, `437`, `471` | `{tag}`, `msg/text:{tag}`, `msg/text:<name>` | patterns |
| `references/io-output.md:100`, `118` | tags `bold`, `magenta`, `red` | exact |
| `references/io-output.md:107-113` | `code`, `flag`, `path`, `note`, `strong`, `em`, `kbd`, `gui`, `b`/`bold`, `d`/`dim`, `i`/`italic`, `u`/`underline`, `inverse`, `red`, `green`, `blue`, `magenta`, `cyan`, `yellow`, `black`, `white`, `normal`, `muted` | all exact |
| `references/io-output.md:132-135` | `base_color="red"`, `"yellow"`, `"green"` | exact |
| `references/io-output.md:238` | `msg/text:code/{syntax}` | inherits |
| `references/io-output.md:423` | `log/{field}:{level}` | pattern |
| `references/io-tasks.md:207-211` | decoration `spinner/pattern`; colours `task/decoration:running`, `task/heading:running` | first two exact; third inherits `task/heading` |
| `references/io-tasks.md:220-223` | `task/...`, `msg/decoration:task` ("a dead key: nothing reads it") | |
| `references/io-tasks.md:261-264`, `316` | `task/log` | exact |
| `references/widgets.md:89` | `rc.set_color_path("bold")` | exact |
| `references/widgets.md:208`, `213`, `236` | default `decoration_path="menu/input/decoration"` | exact |
| `index.md:105` | tag `green` | exact |

`yuio/ext/sphinx/` mentions no theme path, tag or colour (0 hits for
`theme|color`, case-insensitive).

### 2.6 `CHANGELOG.md` and `README.md`

`README.md` has no mention of themes, colours or tags. `examples/README.md:19`
lists `theme.py` as "custom theme".

| `CHANGELOG.md` line | Names | Status |
| --- | --- | --- |
| 220 | decoration `overflow` | exact |
| 314-315 | `task/log` "theme entries (decoration and color)" | exact |
| 327-330 | `hl/value:sh-usage`, `hl/metavar`, `hl/punct` | exact; `hl/metavar` only with `:sh-usage` |
| 346-348 | `hl/key`, `hl/anchor`, `hl/lit/date` | first two exact; third inherits |
| 353-356 | decorations `menu/question/decoration`, `menu/question/decoration_error`; colours `menu/decoration:question`, `menu/decoration:question/error`, `menu/text:question`, `menu/text/details:question`, `menu/text:question/error`, `msg/text/details:question`; style `regular` | all exact |
| 359-361 | parameters `decoration_path`, `decoration_color_path` | |
| 436 | decoration `question` | exact |
| 713-714, 727-728 | `_set_color_if_not_overridden("accent_color", ...)` | exact |
| 1102 | "Export RGB colors in theme under `term/` path" | family |
| 1130-1131 | split of `Theme.msg_decorations` into `_unicode` and `_ascii` | |
| 1230 | "Documented available message decorations and color paths" | |

---

## 3. Paths used by examples and docs themes

### 3.1 Theme definitions

| File | Theme | Sets |
| --- | --- | --- |
| `examples/theme.py:7-32` | `BlockProgressTheme(DefaultTheme)` | `spinner_update_rate_ms = 100`; Unicode decorations `progress_bar/start_symbol`, `/end_symbol`, `/done_symbol`, `/pending_symbol`, `/transition_pattern`, `spinner/pattern`; colours `accent_color`, `accent_color_2`, `msg/text:heading/1` (to `heading_color`), `task/progressbar/done/start` (to `term/bright_yellow`), `task/progressbar/done/end` (to `term/bright_red`) |
| `examples/docs/themes_accent_colors.py:6-11` | `Theme(DefaultTheme)` | colours `accent_color`, `task/progressbar/done/start`, `task/progressbar/done/end` with values `red`, `term/bright_yellow`, `term/bright_red` |
| `examples/docs/themes_tags.py:5-12` | `Theme(DefaultTheme)` | colour `custom_tag` = `bold magenta inverse`; used as `<c custom_tag>` at line 12 |
| `examples/docs/themes_dynamic_colors.py:7-41` | `Theme(DefaultTheme)` overriding `for_term` | `_set_color_if_not_overridden("dark_magenta_bg", Color(back=...))` at 33-35; used as `<c dark_magenta_bg>` at 41 |
| `examples/docs/themes_message_decorations.py:5-13` | `Theme(DefaultTheme)` | decorations `heading/1` and `info`, in both tables |
| `examples/docs/themes_progress_bars.py:6-17` | `Theme(DefaultTheme)` | `spinner_update_rate_ms = 100`; the same six Unicode decorations as `examples/theme.py` |
| `examples/cookbook/custom_task.py:89-97` | `CustomTheme(DefaultTheme)` | `spinner_update_rate_ms = 100`; `spinner/pattern` in both tables |
| `docs/source/cookbook/log_tasks.rst:82-84` | `MyTheme(DefaultTheme)` (marked `skip: next`) | Unicode decoration `task/log`; colour `task/log` = `blue dim` |

Each example theme is installed with `main.theme = Theme()` or
`yuio.io.setup(theme=...)`: `examples/theme.py:36`,
`examples/cookbook/custom_task.py:103`, `themes_accent_colors.py:22`,
`themes_dynamic_colors.py:43`, `themes_message_decorations.py:20`,
`themes_progress_bars.py:29`, `themes_tags.py:14`.

### 3.2 Lookups by path in examples

| File | Call |
| --- | --- |
| `examples/cookbook/custom_task.py:20` | `rc.get_msg_decoration("spinner/pattern")` |
| `examples/cookbook/custom_task.py:22` | `rc.set_color_path("task/decoration:running")` |
| `examples/cookbook/custom_task.py:34` | `rc.set_color_path("task:running")` |
| `examples/cookbook/custom_task.py:36` | `rc.set_color_path("task/heading:running")` |
| `examples/io_colored_output.py:91` | `yuio.io.get_theme().get_color("msg/decoration")` |
| `examples/widgets/help.py:60` | `rc.set_color_path("code")` |
| `examples/docs/io_join.py:10`, `examples/docs/io_join_t.py:9` | `JoinRepr(..., color="magenta")` |
| `examples/io_colored_output.py:7-9`, `71`, `97` | `hr(weight=2)`, `hr(..., weight=0)`, `Hr(..., weight=0)` with explicit `right_start`, `right_middle` etc. keyword overrides (66-76) |

Seven widget examples fetch the theme with `yuio.io.get_theme()` and pass it to
`widget.run(term, theme)`: `examples/widgets/choice.py:6`,
`completion.py:7`, `completion_file.py:7`, `help.py:82`, `input.py:6`,
`multiselect.py:6`, `vertical_layout.py:45`.

### 3.3 Colour tags in examples

| File | Tags |
| --- | --- |
| `examples/io_colored_output.py:8`, `19`, `20` | `bold`; `red bold`; `code` |
| `examples/git.py:16`, `37`, `49`, `71` | `note` (4) |
| `examples/io_interactive_shell.py:21` | `kbd` |
| `examples/docs/hw_something_colorful.py:6` | `bold green` |
| `examples/docs/io_colors.py:6`, `11`, `16`, `19`; `io_colors_t.py` same lines | `bold green`; `red` (3 each, shown as escaped or unprocessed) |
| `examples/docs/themes_tags.py:12` | `custom_tag` |
| `examples/docs/themes_dynamic_colors.py:41` | `dark_magenta_bg` |

### 3.4 `docs/source/_tapes/`

- `theme.json:2-19` sets 16 colours, `term/black` .. `term/bright_white`, to
  `#rrggbb` literals. It does not set `term/background` or `term/foreground`.
- `theme_custom.json:1-6` includes `theme.json` and adds
  `"dark_magenta_bg": "bg#321032"`.
- `_config.tape:11` sets `YUIO_THEME_PATH` to `theme.json` for every recording.
  `docs/source/by_example/themes.rst:62`, `86`, `119` override it with
  `theme_custom.json` for three of the five theme recordings.
- `demo.tape:79` types `<c bold green>`. No other tape names a tag or path.

The JSON keys the loader accepts are `include`, `progress_bar_width`,
`spinner_update_rate_ms`, `msg_decorations_unicode`, `msg_decorations_ascii`,
`colors` (`yuio/theme.py:1894-1909`). No human-facing page documents the file
format. A source comment calls it beta (`yuio/theme.py:1886`), and the guidance
repeats that (`theming.md:149-150`).

---

## 4. Paths tests depend on

### 4.1 `TestTheme` in `test/conftest.py:41-91`

Base class is `yuio.theme.Theme`, not `BaseTheme` or `DefaultTheme`, so it starts
from empty tables and inherits no colour.

- `progress_bar_width = 5` (line 42).
- `msg_decorations_ascii` (43-46): every entry of
  `DefaultTheme.msg_decorations_ascii`, then `spinner/pattern` = `#`.
- `msg_decorations_unicode` (47-50): every entry of
  `DefaultTheme.msg_decorations_unicode`, then `spinner/pattern` = `⣿`.
- `colors` (51-91), 39 entries:

| Group | Entries |
| --- | --- |
| Semantic tags | `code` = `magenta`, `note` = `cyan`, `path` = `code`, `flag` = `note` |
| Styles | `bold` = `STYLE_BOLD`, `b` = `bold`, `dim` = `STYLE_DIM`, `d` = `dim`, `italic` = `STYLE_ITALIC`, `i` = `italic`, `underline` = `STYLE_UNDERLINE`, `u` = `underline`, `inverse` = `STYLE_INVERSE`, `regular` = `STYLE_NORMAL` |
| Foregrounds | `normal` = `FORE_NORMAL`, `muted` = `FORE_NORMAL_DIM`, `black`, `red`, `green`, `yellow`, `blue`, `magenta`, `cyan`, `white` = the matching `FORE_*` |
| Messages | `msg/decoration` = `magenta`, `msg/text:heading` = `bold`, `msg/text:question` = `blue`, `msg/text:error` = `red`, `msg/text:failure` = `bold red`, `msg/text:warning` = `yellow`, `msg/text:success` = `green`, `msg/text:info` = `cyan`, `msg/text/details:question` = `regular muted` |
| Menu | `menu/text/error` = `bold red`, `menu/decoration:question` = `msg/decoration`, `menu/decoration:question/error` = `msg/decoration`, `menu/text:question` = `msg/text:question`, `menu/text:question/error` = `regular msg/text:error`, `menu/text/details:question` = `regular muted` |

Differences from the default tables: `code` is magenta instead of bold, `path`
is `code` instead of underline, and there is no `strong`, `em`, `kbd`, `gui`,
no main colour (`accent_color` etc.), and no `task/*`, `hl/*`, `tb/*`, `log/*`,
`role/*`, `term/*` entry. Anything in those families renders uncoloured unless a
test adds it.

The `theme` fixture returns `TestTheme()` (`test/conftest.py:148-150`). The
output-layer fixture falls back to `yuio.theme.load()` when given no theme
(`test/conftest.py:401`). Rendered-screen expectations take a parallel colour
grid (`expect_screen(screen, colors, ...)`, `test/conftest.py:1071-1078`); there
are 223 `expect_screen(` calls in `test/test_io.py` and 145 in
`test/test_widget.py`, so those colour grids encode `TestTheme`'s entries. The
golden files in `test/regression_data/` were out of scope and not inspected.

### 4.2 `test/test_theme.py` (42 tests)

Themes defined:

| Lines | Theme | Entries |
| --- | --- | --- |
| 74-80 | `A(Theme)` | `x`, `x/y`, `x/z`, `y/y` |
| 96-108 | `A(Theme)` | `t_r`, `t_g`, `t_b`, `t_d`, `b`, `x` = `t_b`, `x/y` = `t_r`, `y` = `t_d`, `y/y` = `x/y`, `z` = `x/y y/y b` |
| 133-140 | `A(Theme)` | `x`, `x:y`, `x:y/z`, `x:a`, `q/q` |
| 167-185 | `A`, `B`, `C(A, B)` | `t_a`, `t_b`, `t_c`, `t_ab`, `t_abc` |
| 202-223 | `A` with `__init__`, `B(A)`, `C(B)` | `t_a`, `t_b`, `t_b_2`; `__init__` calls `_set_color_if_not_overridden` and `set_color` (212-214) |
| 254-256, 273-275 | `A(Theme)` | `x` |
| 398-434 | `A`, `B(A)`, `C(B)` | decorations `t_a`, `t_b`, `t_b_2` in both tables; all four decoration setters (414-420) |
| 484-499 | `RecursiveTheme`, `ThemeEmptyKey`, `ThemeEmptyValue` | `a` = `b`, `b` = `c`, `c` = `a`; `""` = `bold`; `bold` = `""` |
| 634-644 | `InPlace`, `Forgetful` | `for_term` overrides that return `self` or nothing |
| 650, 686-702, 714 | `MyTheme`, `Base`, `Child` (all `DefaultTheme`) | `code`; `for_term` calling `_set_color_if_not_overridden("code", ...)` |
| 725-770 | JSON theme files | `progress_bar_width`, `spinner_update_rate_ms`, `separate_headings`, colours `red`, `green`, `bold_red` = `bold red`, Unicode decoration `heading/1`, `include` |

Paths asserted on:

- Against `TestTheme` (36-63): `code`, `note`, `bold`, `b`, `dim`, `d`,
  `normal`, `red`, `green`, `yellow`, `blue`, `magenta`, `cyan`; hex literals
  `#ff0000`, `bg#ff0000`, `#00ff00 bg#ff0000`; invalid `#ffxxyy` and
  `bg#ffxxyy` warn and give `Color.NONE`.
- Semantics pinned with synthetic paths: sub-path inherits parent (84-93);
  redirect and whitespace-combined values (112-130); context lookups, including
  `x/a/q:y` resolving to `x` plus `x:y` and `q/q:y` resolving to `q/q`
  (144-164); MRO merge (195-199); override rules (229-251); `set_color`
  invalidating the cache (261-270).
- Decorations (353-375): `heading/1` is `⣿ ` and `# `; `unknown` is `""`;
  `menu/question/decoration` is `> ` in both; `menu/question/decoration_error`
  is `▲ ` and `! `.
- Against `DefaultTheme` (377-395): `menu/text:question` equals
  `msg/text:question`; `menu/decoration:question` equals
  `msg/decoration:question`; `menu/decoration:question/error` equals
  `msg/decoration:error`; `menu/text:question` is bold;
  `menu/text:question/error` has the foreground of `msg/text:error` and is not
  bold; `msg/text/details:question` and `menu/text/details:question` have the
  foreground of `secondary_color` and are not bold.
- `DefaultTheme.for_term` (550-614): `low_priority_color_a`,
  `low_priority_color_b`, `task/progressbar/done/start`,
  `task/progressbar/done/end`, `term/red`.
- `DefaultTheme().check()` passes (616-617).
- Highlighter defaults (619-623): `hl/key:yaml` is bold; `hl/anchor:yaml` equals
  `accent_color`; `hl/lit/date:toml` equals `hl/lit:toml`.
- Copies and `for_term` (626-720): `code`.
- `load()` (781-834): `red`, `green`, `bold_red`, `progress_bar_width`,
  `spinner_update_rate_ms`; stale keys `separate_headings` and `fallback_width`
  are ignored.

### 4.3 Other test files

| File | Themes defined | Entries set | Paths asserted or looked up |
| --- | --- | --- | --- |
| `test/test_hl.py:39-107` (autouse fixture on `theme`) | none | `set_color` for `:py`: `hl/kwd`, `hl/str`, `hl/str/prefix`, `hl/str/esc`, `hl/lit/num/dec`, `/hex`, `/oct`, `/bin`, `hl/lit/builtin`, `hl/type/builtin`, `hl/type/user`, `hl/punct`, `hl/comment`, `hl/error` (43-56); `:sh`: `hl/kwd`, `hl/prog`, `hl/str`, `hl/str/esc`, `hl/flag`, `hl/punct`, `hl/comment` (59-65); `:json`: `hl/lit/builtin`, `hl/lit/num/dec`, `hl/str`, `hl/str/esc`, `hl/punct` (68-72); `:yaml` and `:toml`: `hl/key`, `hl/str`, `hl/str/esc`, `hl/lit`, `hl/lit/builtin`, `hl/lit/date`, `hl/punct`, `hl/comment` (75-83); `hl/meta:yaml`, `hl/type:yaml`, `hl/anchor:yaml` (84-86); `hl/meta:diff`, `hl/added:diff`, `hl/removed:diff` (89-91); `tb/heading`, `tb/message`, `tb/frame/usr/file`, `/file/path`, `/file/line`, `/file/module`, `/code`, `/highlight` and the same under `tb/frame/lib` (94-107) | results compared by colour |
| `test/test_hl.py:1115-1638` | none | synthetic `hl/{label}:test` with labels `x`, `outer`, `a`, `b`, `bold`, `open`, `close`, `bold_b`, `number`, `word`, `base`, `quote`, `content`, `content2`, `inner` | |
| `test/test_string.py:38-47`, `test/test_string_314.py:11-18` (autouse) | none | `hl/kwd:repr`, `hl/str:repr`, `hl/str/esc:repr`, `hl/punct:repr`, `hl/comment:repr`, `hl/lit:repr`, `hl/type:repr`, `hl/more:repr` | `ctx.theme.get_color("red")` at `test_string.py:3360`, `3363` |
| `test/test_desc.py:185-191`, `353` | none; uses `ReprContext.make_dummy()` (bare `Theme()`) | `hl/metavar:sh-usage`, `hl/punct:sh-usage`, `hl/value:sh-usage`; ASCII decoration `overflow` | `ctx.get_color` of the same three paths (206-256) |
| `test/test_cli.py:1739-1745` | none; `make_dummy()` | `hl/metavar:sh-usage`, `hl/punct:sh-usage`, `hl/str:sh-usage`, `hl/value:sh-usage` | |
| `test/test_io.py` | `Marking` (807, 10451), `Broken` (1014, 1029), `Nosy` (1052), `Slow`/`Fast` (1138-1142), `FastTheme` (1879), `MagentaTheme` (9536), `Recording` (6608), all on `Theme` | `MagentaTheme.colors` = `msg/text:info` (9537); `Marking.colors` = `log:info` (10452) and `set_color("log:info", ...)` in `for_term` (10456); `set_color` of `log`, `log:info`, `log/add_data:info`, `log/name:info`, `log/levelname:info`, `log/colMessage:info` (10395-10400); decorations `hr/1/middle` (1646-1647), `question` in both tables (5488-5489), `spinner/pattern` (7672), five `progress_bar/*` (8666-8670, 8712-8716); `spinner_update_rate_ms` 200, 50, 60 | `low_priority_color_a` (3689); `WithBaseColor(..., base_color="bold")` (10420); `hr(weight=2)` (2320) |
| `test/test_widget.py` | `_BrightNodeTheme(TestTheme)` (4623-4629) | colours `hl/value:sh-usage` = `green`, `menu/text/help_info:help` = `cyan`; decorations `custom_decoration` (821, 2103, 2129), `menu/choice/decoration/active_item`, `/selected_item`, `/deselected_item` (3306-3308) | `rc.set_color_path` with `red`, `green`, `yellow` (294-299, 570); `Line` and `Text` with `decoration_path="menu/question/decoration"`, `decoration_color_path="menu/decoration:question"` (623, 702); `Input(decoration_path="custom_decoration")` (833) and `""` (857); `Grid(active_item_decoration_path="custom_decoration")` (2116, 2142) |
| `test/test_doc.py:78`, `89`, `125`, `159` | none | | `HighlightedRegion(color=...)` with `em`, `code`, `em`, `strong` |
| `test/test_complete.py:209` | none | | `add_group(color_tag="yellow")` |
| `test/test_parse.py` (12 places, first at 562) | none | | `Option(..., color_tag="none")` |
| `test/test_utils.py:469`, `476`, `484` | none | | `tag=` here is `StatefulUserString`'s own argument, unrelated to themes |

Tags inside tests: `bold` and `green` (`test/test_string.py:570`, `587`, `665`,
`670`; `test/test_io.py:2091`, `2094`), `bold magenta`
(`test/test_string_314.py:161`).

Docs are tests too: the root `conftest.py:51` collects code blocks and doctests
through Sybil, so `yuio/theme.py` docstring examples and `.rst` code blocks that
are not marked `skip` are executed.

---

## 5. Public theme API named in docs

Counts are regex matches per area; they are indicative, not exact call counts.

| API | Documented at | Examples | Tests |
| --- | --- | --- | --- |
| `Theme.colors` | `yuio/theme.py:39`, `855-914`; `themes.rst:72`, `96`; `theming.md:22-60` | 3 themes set it | 21 `colors = {` |
| `Theme.msg_decorations_unicode` | `yuio/theme.py:27`, `826-835`; `log_tasks.rst:83`; `theming.md:155-163` | 4 | 41 mentions |
| `Theme.msg_decorations_ascii` | `yuio/theme.py:33`, `837-841`; `theming.md:155-163` | 2 | 38 mentions |
| `Theme.progress_bar_width` | `yuio/theme.py:23`, `843-847`; `theming.md:166` | 0 | 11 |
| `Theme.spinner_update_rate_ms` | `yuio/theme.py:25`, `849-853`; `theming.md:166`; `io-tasks.md:216`; `widgets.md:59` | 3 | 6 |
| `Theme.get_color(paths)` | `yuio/theme.py:45`, `1184-1188`; `theming.md:62` | 1 (`examples/io_colored_output.py:91`) | about 103, plus 7 through `ctx.get_color` |
| `Theme.to_color(color_or_path)` | `yuio/theme.py:47`, `1258-1264`; `theming.md:63-65` | 0 | 3 (`test/test_theme.py:66-69`) |
| `Theme.set_color(path, color)` | `yuio/theme.py:41`, `1107-1116`; `theming.md:117` | 0 | about 111 |
| `Theme._set_color_if_not_overridden` | `yuio/theme.py:43`, `1083-1096`; `for_term` example `979-984`; `theming.md:120-124`, `201-221`; `CHANGELOG.md:713`, `727` | 1 (`examples/docs/themes_dynamic_colors.py:33`) | 6 |
| `Theme.set_msg_decoration_unicode` | `yuio/theme.py:29`, `1013-1022`; `theming.md:118` | 0 | 21 |
| `Theme.set_msg_decoration_ascii` | `yuio/theme.py:35`, `1054-1063`; `theming.md:118` | 0 | 3 |
| `Theme._set_msg_decoration_unicode_if_not_overridden`, `_ascii_` | `yuio/theme.py:31`, `37`, `990-1004`, `1031-1045`; `theming.md:121` | 0 | 4 (`test/test_theme.py:414-419`) |
| `Theme.get_msg_decoration(key, *, is_unicode)` | docstring `yuio/theme.py:1072-1076` only; not in the `automethod` list at `yuio/theme.py:17-49`; `theming.md:89` | 0 direct (1 through `rc`) | 8 |
| `Theme.for_term(term, palette)` | `yuio/theme.py:19`, `952-986`; `themes.rst:104-108`; `theming.md:197-232`; `CHANGELOG.md:17-23`, `701-743` | 1 override | 43 mentions |
| `Theme.__copy__` / `copy.copy(theme)` | `yuio/theme.py:21`, `932-940`; `theming.md:199`; `CHANGELOG.md:617`, `735-736` | 0 | `test/test_theme.py:649-683` |
| `Theme.check()` | `yuio/theme.py:49`, `1273-1279`; `theming.md:124-127`; `CHANGELOG.md:1200` | 0 | 4 (`test/test_theme.py:517`, `524`, `531`, `617`) |
| `yuio.theme.load()` | `yuio/theme.py:57`, `1879-1884`; `theming.md:146-151`; `CHANGELOG.md:19`, `619` | 0 | 6 (`test/conftest.py:401`, `test/test_theme.py:783-832`) |
| `YUIO_THEME_PATH` | `yuio/theme.py:1881-1882`; `theming.md:148-151`; used in `_tapes/_config.tape:11`, `themes.rst:62`, `86`, `119` | 0 | 11 |
| `BaseTheme` | `yuio/theme.py:59`, `1329-1334`; `theming.md:13-17`; `io-output.md:107` | 0 | 0 |
| `DefaultTheme` | `yuio/theme.py:61`, `1380-1389`; `themes.rst:11`; `theming.md:17-20` | 7 subclasses | 24 mentions |
| `ThemeWarning`, `RecursiveThemeWarning` | in `__all__` (`yuio/theme.py:564`, `567`), no docstring and no `autoclass`; `theming.md:48`, `125-127` | 0 | 7 and 4 |
| `TableJunction` | in `__all__` (`yuio/theme.py:565`), no docstring, not in any doc | 0 | 0 |
| `yuio.io.setup(theme=)` | `yuio/io.py:867-868`; `themes.rst:41`; `theming.md:138` | 2 | 26 |
| `App.theme` | `yuio/app.py:935-943`; `themes.rst:20-35`; `theming.md:135` | 5 | 1 |
| `yuio.io.get_theme()` | `yuio/io.py:24`, `937-948`; `theming.md:145`; `CHANGELOG.md:22`, `745-747` | 8 | 9 |
| `RenderContext.set_color_path(path)` | `yuio/widget.py:824-828`; `widgets.md:64`; `io-tasks.md:217` | 4 | 4 |
| `RenderContext.get_msg_decoration(name)` | `yuio/widget.py:850-854`; `widgets.md:70`; `io-tasks.md:216` | 1 | 0 direct |
| `RenderContext.theme` | `yuio/widget.py:583-589`; `widgets.md:58` | 0 | |
| `ReprContext.get_color`, `to_color`, `get_msg_decoration` | `yuio/string.py:2351-2375`; `references/strings.md:43`, `70` | 0 | 7 `ctx.get_color` |
| Path-taking parameters: `raw(tag=)`, `Option.color_tag`, `add_group(color_tag=)`, `Line`/`Text`/`Input(decoration_path=, decoration_color_path=)`, `Grid`/`Choice`/`Multiselect(*_decoration_path=)`, `JoinRepr(color=)`, `WithBaseColor(base_color=)`, `colorize(default_color=)`, `SyntaxHighlighter.highlight(default_color=)` | `yuio/io.py:1486-1492`; `yuio/widget.py:3522-3528`, `2603-2606`, `2661-2665`, `2865-2866`; `yuio/complete.py:431-432`, `502-506`; `yuio/string.py:1688-1689`, `3385-3386`, `3970-3971`; `yuio/hl.py:303-304`; `widgets.md:208-236` | `JoinRepr(color=)` twice | see 4.3 |

---

## 6. Colour tag names in use

Search: regex `<c ([^<>]*)>` over `yuio/`, `examples/`, `docs/source/`, `test/`
(excluding `test/regression_data/`), `README.md`, `CHANGELOG.md`. 155 tag
occurrences in 29 files; names split on whitespace give 20 distinct tokens, of
which 14 are real names and 6 are placeholders in prose.

| Name | Count | In default tables | Where (count) | One location |
| --- | --- | --- | --- | --- |
| `path` | 44 | exact | `yuio/` 44 | `yuio/complete.py:1518` |
| `note` | 30 | exact | `yuio/` 26, `examples/` 4 | `examples/git.py:16` |
| `bold` | 17 | exact | `yuio/` 4, `examples/` 5, `test/` 6, `docs/` 2 | `docs/source/index.rst:52` |
| `msg/text:code/sh-usage` | 16 | inherits `msg/text:code` | `yuio/cli.py` 16 | `yuio/cli.py:529` |
| `hl/flag:sh-usage` | 14 | inherits `hl/flag` | `yuio/cli.py` 14 | `yuio/cli.py:529` |
| `green` | 12 | exact | `yuio/` 2, `examples/` 3, `test/` 6, `docs/` 1 | `examples/docs/hw_something_colorful.py:6` |
| `red` | 9 | exact | `yuio/` 2, `examples/` 7 | `examples/io_colored_output.py:19` |
| `b` | 4 | exact | `yuio/` 4 | `yuio/__init__.py:172` |
| `magenta` | 4 | exact | `yuio/` 3, `test/` 1 | `test/test_string_314.py:161` |
| `code` | 2 | exact | `yuio/` 1, `examples/` 1 | `examples/io_colored_output.py:20` |
| `custom_tag` | 2 | user-defined in the example | `examples/` 1, guidance 1 | `examples/docs/themes_tags.py:12` |
| `d` | 1 | exact | `yuio/` 1 | `yuio/scripts/showkey.py:56` |
| `kbd` | 1 | exact | `examples/` 1 | `examples/io_interactive_shell.py:21` |
| `dark_magenta_bg` | 1 | user-defined in the example | `examples/` 1 | `examples/docs/themes_dynamic_colors.py:41` |

Placeholders, not real names: `...` (14, for example
`docs/source/by_example/hello_world.rst:50`), `…` (3), `color` (2,
`yuio/io.py:186`, `193`), `key` (1, `theming.md:67`), `name` (1,
`io-output.md:96`), `%s` (1, `io-output.md:124`, shown as something that does
not work).

Per-file totals: `yuio/complete.py` 43, `yuio/cli.py` 16, `yuio/parse.py` 10,
`yuio/ext/ai/__init__.py` 8, `test/test_string.py` 8, `yuio/config.py` 7,
`yuio/io.py` 6, guidance files 27 in total, examples 19 in total, tests 12 in
total, `docs/source/` 3.

Observations:

- Combined forms seen in one tag: `bold green`, `red bold`, `bold magenta`,
  `msg/text:code/sh-usage hl/flag:sh-usage`.
- Only `yuio/cli.py` writes a full path with a context inside a tag
  (`yuio/cli.py:529`, `543`, `549` and 13 more).
- Executable package code writes four flat names in tags: `path` (42 lines in
  `yuio/complete.py`, `yuio/parse.py`, `yuio/config.py`,
  `yuio/ext/ai/__init__.py`), `note` (24 lines in `yuio/complete.py`), `b` and
  `d` (`yuio/scripts/showkey.py:75`, `56`), plus the two paths above. `bold`,
  `code`, `green`, `red` and `magenta` occur under `yuio/` only in docstrings and
  the guidance (`yuio/io.py:168`, `174`, `207`; `yuio/string.py:3471`;
  `yuio/__init__.py:172`).
- The tag grammar is `<c (?P<tag_open>[a-z0-9 _/@:-]+)>` (`yuio/string.py:1654`):
  lowercase only, with `-` and `@` allowed.

---

## 7. Mismatches

### 7.1 Documented but not defined, or documented wrongly

1. **`black` and `white`.** `yuio/theme.py:97-98` says "We don't define `black`
   and `white`". Both are keys (`yuio/theme.py:1369`, `1376`), and the guidance
   lists them as usable (`theming.md:15`, `io-output.md:112`).
2. **Background tags.** `yuio/theme.py:100-102` says no background tags are
   defined. The default table's own value for `menu/text/esc` is
   `"white on_magenta"` (`yuio/theme.py:1725`); `on_magenta` is not a key and
   resolves to `Color.NONE`. `Theme.check()` does not flag it.
3. **`for_term` docstring example** sets `"accent"` (`yuio/theme.py:981-983`).
   No such path exists; the main colour is `accent_color`. The changelog's copy
   of the same example uses `accent_color` (`CHANGELOG.md:727-728`).
4. **Progress-bar example** assigns `msg_decorations = {...}`
   (`yuio/theme.py:431-438`). That attribute was split into
   `msg_decorations_unicode` and `msg_decorations_ascii`
   (`CHANGELOG.md:1130-1132`); the metaclass manages only those two and `colors`
   (`yuio/theme.py:748`), so the example as written sets a plain class attribute
   with no effect.
5. **`msg_decorations_unicode` docstring** names the ASCII setters as the way to
   modify it (`yuio/theme.py:831-833`).
6. **`msg/text:paragraph`** (`yuio/theme.py:161`), and `msg/text:list`,
   `msg/text:quote` implied by `yuio/theme.py:160`: no key and no ancestor.
   Default colour is none.
7. **`hl/metavar`, `hl/value`** (`yuio/theme.py:216-217`): only the `:sh-usage`
   contexts are keys (`yuio/theme.py:1696-1697`).
8. **`task/progressbar/pending/start`, `/pending/end`**
   (`yuio/theme.py:177-180`): no keys; they inherit `task/progressbar/pending`,
   so there is no default gradient for the pending part.
9. **Decorations `info`, `warning`, `error`, `success`, `failure`**
   (`yuio/theme.py:335-353`): documented, absent from both tables. The docs
   example `examples/docs/themes_message_decorations.py:8`, `12` sets `info`.
   The guidance states the absence (`theming.md:94-95`).
10. **`hr` weight `0`** (`yuio/theme.py:461`): described as a weight the default
    theme defines; there are no `hr/0/*` entries.
11. **`menu/help/decoration`** (`yuio/theme.py:530`): Unicode table only
    (`yuio/theme.py:1517`).
12. **"Snake case identifiers"** (`yuio/theme.py:860-861`). 15 keys are not:
    `hl/metavar:sh-usage`, `hl/value:sh-usage`, both
    `msg/text:admonition/*/unknown-dir`, and 11 camelCase `log/*` keys such as
    `log/funcName`, `log/colMessage:info` (`yuio/theme.py:1629-1659`).
13. **"All other colors are expressed in terms of main colors"**
    (`yuio/theme.py:1386-1387`). 19 of `DefaultTheme`'s own entries use a named
    colour directly, for example `msg/text:heading/section` = `green` (1577),
    `hl/str` = `yellow` (1680), `hl/comment` = `green` (1683),
    `menu/text:choice/normal/dir` = `blue` (1731).
14. **"Any item added to `Theme.colors` will be available for use as color
    tag"** (`themes.rst:72-73`). The tag grammar accepts lowercase only
    (`yuio/string.py:1654`), so the camelCase `log/*` keys cannot be written in a
    tag. This is an inference from the regex; it was not run.
15. **`Option.color_tag` docstring** has broken markup, `:samp:` followed by
    double backticks (`yuio/widget.py:3528`), and a typo "looked up py path"
    (3527).
16. **`DefaultTheme.colors` trailing docstring** stops mid-sentence: "You'll
    probably want to override" (`yuio/theme.py:1817-1823`).
17. **`spinner/static_symbol` description** stops mid-sentence
    (`yuio/theme.py:452`).
18. **`log_tasks.rst:75-76`** gives the `task/log` decoration as `"│ "` and
    `"| "`; the tables hold `" │  "` and `" |  "` (`yuio/theme.py:1480`, `1401`).
19. **Guidance counts.** `theming.md:25-26` says "~275 color entries and ~75
    decoration entries (74 ASCII, 75 Unicode)". The tables hold 285, 76 and 77.
20. **Guidance tag list** at `theming.md:14-17` omits `regular`, which
    `yuio/theme.py:85` and `CHANGELOG.md:356` document.
21. **`raw(tag=)` docstring** (`yuio/io.py:1489-1492`) names the decoration key
    and `msg/text:{tag}` but not `msg/decoration:{tag}`, which the reference
    documents (`yuio/theme.py:135`).

### 7.2 Defined, user-facing, and not documented anywhere

Checked against `yuio/theme.py` docstrings, `docs/source/`, the guidance,
`CHANGELOG.md` and `README.md`.

| Keys | Count | Table lines | Note |
| --- | --- | --- | --- |
| `role/*` colours | 51 | 1764-1815 | 0 mentions in any doc. Read by `yuio/doc.py:1273-1422` as `role/{name}`, `/accelerator`, `/variable`, `/separator`. `role/menuselection/separator` is commented out in the table (1799) |
| `msg/text:admonition/title[/{type}]`, `msg/text:admonition/body[/{type}]` | 32 | 1589-1620 | 0 mentions. `yuio/doc.py:397`, `419` also reads `msg/decoration:admonition/...`, which has no key |
| Decorations `admonition/title`, `admonition/body` | 2 | 1406-1407, 1485-1486 | 0 mentions |
| Decoration `menuselection_separator` | 1 | 1416, 1509 | 0 mentions |
| `msg/text:heading/note`, `msg/text:error/note`, `msg/text:help/tail` | 3 | 1578, 1582, 1588 | 0 mentions |
| `hl/error`, `hl/doctest_marker`, `hl/doctest_marker/continue` | 3 | 1693-1695 | not in the token list at `yuio/theme.py:191-217`; `test/test_hl.py:56` sets `hl/error:py` |
| Decoration `menu/help/key/alt` | 1 | 1438, 1518 | the key list at `yuio/theme.py:533-536` omits `alt` |
| Decoration `task` | 1 | 1400, 1479 | only the guidance mentions it (`theming.md:96`, `158`) |
| Colour `task` (bare) | 1 | 1663 | undocumented; `examples/cookbook/custom_task.py:34` uses `task:running` |
| Colour and decoration `task/log` | 2 | 1675, 1401, 1480 | documented in `CHANGELOG.md:314`, `log_tasks.rst:75-84`, `yuio/io.py:4566` and the guidance, but absent from the reference at `yuio/theme.py:166-183` and `330-537` |
| `strong`, `em`, `kbd`, `gui` | 4 | 1342-1347 | absent from the common-tags list at `yuio/theme.py:76-93`; guidance only. `examples/io_interactive_shell.py:21` uses `kbd`; `test/test_doc.py:78`, `159` uses `em`, `strong` |
| Parent nodes: `menu/text`, `menu/text/heading`, `menu/text/esc`, `menu/text/error`, `menu/text/comment`, `menu/text/placeholder`, `menu/decoration`, `menu/decoration/comment`, `msg/decoration:heading`, `msg/text:heading`, `tb/frame/lib` | 11 | 1714-1754, 1572, 1575, 1705 | the docs name only their children or context forms (for example `menu/text:input`), never the node that actually carries the default |

Also undocumented for humans: hex-literal values `#RRGGBB` and `bg#RRGGBB`
(guidance and tests only: `theming.md:58-60`, `test/test_theme.py:50-63`), and
the JSON theme file format (3.4).

### 7.3 Examples and docs themes using something the docs do not explain

1. `examples/cookbook/custom_task.py:34` uses `task:running`: a bare `task` node
   with a context. Neither the bare node nor a context on it is documented; the
   annotation at `docs/source/cookbook/custom_tasks.rst:49` points at
   `task/...:{status}`.
2. `examples/cookbook/custom_task.py:36` and `io-tasks.md:211` use
   `task/heading:running`. The reference says `status` applies to the task
   paths (`yuio/theme.py:166`, `185`), but only `task/decoration` has status
   keys, so the context changes nothing by default.
3. `docs/source/_tapes/theme.json` and `theme_custom.json` rely on hex literals
   and on the JSON loader, neither documented for humans.
4. `themes.rst:62`, `86`, `119` set `YUIO_THEME_PATH` for recordings of scripts
   that install their own theme with `main.theme = Theme()`. `load()` runs only
   when no theme is given (`yuio/io.py:664-668`; pinned by
   `test/test_io.py:101-104`), so the file appears to have no effect on those
   three recordings, including its `dark_magenta_bg` entry. Inferred from the
   code path; the recordings were not run.
5. `examples/docs/io_join.py:10` passes `color="magenta"`. The parameter is
   documented as "color applied to elements of the collection"
   (`yuio/string.py:3385-3386`), with no statement that it takes a path string;
   only the tutorial annotation says so (`interactive_things.rst:134-135`).
6. `examples/io_colored_output.py:83-85` uses `Color.STYLE_BLINK`. There is no
   `blink` tag in the tables.
7. `examples/theme.py:28` overrides `msg/text:heading/1`. The reference covers
   it only through "and all other tags from `msg/decoration`"
   (`yuio/theme.py:160`).

### 7.4 Things tests rely on that no prose states

- Context fallback: `x/a/q:y` resolves to `x` plus `x:y`
  (`test/test_theme.py:153-156`); `q/q:y` resolves to `q/q` (164).
- A context may contain `/` and inherits along it: `x:y/z` is `x` + `x:y` +
  `x:y/z` (`test/test_theme.py:157-162`).
- A redirected value is itself resolved with inheritance: `y/y` = `x/y` yields
  `y` + `x` + `x/y` (`test/test_theme.py:118-123`).
- Synthetic tokens such as `hl/more:repr` and `hl/number:test` work without
  registration (`test/test_string.py:47`, `test/test_hl.py:1550`), and so do
  arbitrary decoration names such as `custom_decoration`
  (`test/test_widget.py:821-833`).
- `log:info` and `log` (a context on the family root, and the bare root) colour
  log records (`test/test_io.py:10395-10396`, `10452`).

---

## 8. Coverage

Files in scope: 44 `.rst` under `docs/source/`, 11 files under
`docs/source/_tapes/`, 28 `yuio/*.py`, 31 files under `yuio/ext/` (19 guidance
`.md`), 72 files under `examples/`, 31 `test/*.py`, `CHANGELOG.md`, `README.md`.

| # | Search | Scope | Hits |
| --- | --- | --- | --- |
| 1 | `theme\|color.?path\|color.?tag\|decoration\|get_color\|set_color\|<c ` (case-insensitive) | `docs/source/`, `README.md`, `CHANGELOG.md` | 142 lines; `README.md` 0 |
| 2 | `:color-path:\|:decoration-path:\|color path\|color tag\|color-tags\|decoration path\|common-tags\|main-colors\|term-colors\|all-color-paths\|all-decorations\|colour` | `yuio/` (`.py`, `.md`, `.rst`) | 49 lines |
| 3 | Path-shaped RST literals and `:samp:`, `:color-path:`, `:decoration-path:` roles | `yuio/*.py`, `yuio/ext/sphinx/*.py`, `yuio/ext/ai/*.py`, minus `theme.py` | 11 lines (3 are git ref paths) |
| 4 | `:param` names containing `tag`, `decoration` or `color` | `yuio/*.py` | 26 |
| 5 | Path families, `*_color`, `msg_decorations`, colour API names, `color_tag`, `tag=`, `decoration` | guidance, minus `theming.md` (read in full) | 49 lines |
| 6 | Tags, paths, theme and colour keywords | `examples/` | 82 lines |
| 7 | `<c \|tag=\|set_color_path\|get_msg_decoration\|get_color(\|color-path\|decoration-path\|literalinclude` | `docs/source/**/*.rst` | 48 lines (44 are `literalinclude`) |
| 8 | `YUIO_THEME_PATH` | all areas in scope | 19 lines |
| 9 | `role/\|admonition/\|menuselection_separator` | `docs/source/`, guidance, `CHANGELOG.md`, `README.md` | 0 |
| 10 | `theme\|color` (case-insensitive) | `yuio/ext/sphinx/` | 0 |
| 11 | `<c ([^<>]*)>` | `yuio/`, `examples/`, `docs/source/`, `test/` (no `regression_data`), `README.md`, `CHANGELOG.md` | 155 occurrences, 29 files, 20 tokens |
| 12 | AST scan: calls to `set_color`, `get_color`, `to_color`, `set_color_path`, the decoration setters and getter, the `_if_not_overridden` variants; keyword arguments `tag`, `color_tag`, `*decoration_path`, `decoration_color_path`, `color`, `base_color`, `default_color`; classes with a `*Theme` base and their dict entries | `test/` (no `regression_data`) | 440 records in 13 files |
| 13 | Same AST scan | `examples/`, `docs/source/` | 49 records in 9 files |
| 14 | Import of `yuio.theme`, dump of merged tables | | 285 colour keys (28 in `BaseTheme`), 76 ASCII, 77 Unicode decorations |
| 15 | Documented names and patterns from `yuio/theme.py:64-537` matched against the tables | | 178 of 285 colour keys covered, 107 not; 6 decoration keys not covered |
| 16 | Resolution spot-check with `DefaultTheme().get_color(...)` | 24 paths | used for the "inherits" and "none" labels |

Read in full: `yuio/theme.py:1-610`, `689-1392` and `1815-1957` (the tables at
`1336-1816` were also dumped by script);
`docs/source/by_example/themes.rst`; every file in `docs/source/_tapes/`;
`yuio/ext/ai/_data/guidance/references/theming.md`; `examples/theme.py`; the
five `examples/docs/themes_*.py`; `test/conftest.py:36-152`. `test/test_theme.py`
was read in part (lines 1-42, 73-232, 353-397, 432-482, 533-625) and outlined by
grep for the rest.

Not covered:

- `test/regression_data/` (out of scope by instruction).
- `docs/plans/` and `docs/research/` (not in the brief).
- Rendering code inside `yuio/` beyond a handful of greps used to label a path
  as read or unread (`yuio/doc.py`, `yuio/widget.py`, `yuio/cli.py`,
  `yuio/io.py`, `yuio/string.py`). Those labels are grep-level, not a trace.
- Rendered Sphinx output; claims about what the docs show come from the source.
- API usage counts in section 5 are regex matches and include some unrelated
  hits (for example `.check()` on test helpers was excluded by hand for
  `Theme.check`, but `set_color` counts were not hand-filtered).
