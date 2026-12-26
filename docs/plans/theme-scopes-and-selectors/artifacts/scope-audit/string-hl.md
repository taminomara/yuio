# Path audit: `yuio/string.py`, `yuio/hl.py`, `yuio/desc.py`

Read-only inventory of the working tree at `297e775` (branch `feat/theme-scopes-and-selectors`). Nothing in the repo was changed and no tests were run.

Conventions used below:

- Line references are `file:line`; `string.py`, `hl.py`, `desc.py`, `theme.py` mean the files under `yuio/`.
- `A + B` means the colour combination `A | B`: field by field, `B` wins wherever it sets a field (`yuio/color.py:383-393`). The eight fields are fore, back, bold, dim, italic, underline, inverse, blink.
- "NONE" is `Color.NONE` (no field set).
- "(verified)" marks behaviour I confirmed by running small read-only probes against `DefaultTheme` with `.venv/bin/python -B`. The probe scripts are in `/tmp/claude-1000/-home-tami-p-yuio/4437f312-c696-4f1f-8b80-22f28ebe303a/scratchpad/audit/work-string-hl/`.
- "Undefined" means no key with that exact path exists in `BaseTheme.colors` (`theme.py:1336`) or `DefaultTheme.colors` (`theme.py:1550`).

## Lookup rules this audit relies on

- `Theme.get_color(paths)` splits the string on whitespace and combines the paths left to right (`theme.py:1184-1193`).
- One path is either a hex literal (`#rrggbb`, `bg#rrggbb`; `theme.py:1206-1217`) or `loc:ctx`, each part split on `/` (`theme.py:1176-1182`).
- The lookup walks the `loc` segments from the root. At every node that exists it walks the `ctx` segments, and it combines the colour of every node it passes, shallow to deep (`theme.py:1224-1246`). A missing segment stops that walk and contributes nothing. There is no warning for an unknown path.
- Consequence: `hl/str/esc:py` combines, in this order, `hl`, `hl:py`, `hl/str`, `hl/str:py`, `hl/str/esc`, `hl/str/esc:py`, for whichever of those are defined. A deeper `loc` overrides a shallower one even when the shallower one has the more specific context (verified with a toy theme).
- A table value may itself be a path string, resolved recursively (`theme.py:1248-1256`).
- `Theme.to_color(x)` maps `None` to NONE, returns a `Color` unchanged, and sends a string to `get_color` (`theme.py:1258-1271`).
- `Theme.get_msg_decoration(key, is_unicode=...)` is an exact dictionary lookup that returns `""` on a miss (`theme.py:1072-1081`).

## 1. Things drawn

Paths are in square brackets after each node. A node with no brackets performs no lookup of its own and shows whatever colour it is handed.

### 1.1 Message string

Entry point `colorize()` (`string.py:1665`). `Format` calls it (`string.py:3135-3136`); `yuio.io`, `yuio.widget` and `yuio.parse` call it directly (section 3).

- Whole message [`default_color` parameter, resolved with `ctx.to_color` at `string.py:1712`; a `Color` or a path string; default NONE]
  - Plain text run [colour on top of the tag stack, `string.py:1715, 1768`]
  - Colour-tag span `<c NAMES>...</c>` [`stack top + get_color(NAMES)`, `string.py:1746-1749`; NAMES is passed verbatim, so it is one or more paths]
    - anything a message can contain, recursively
  - Backtick code span, no-wrap [`stack top + code` (`string.py:1759`), or `stack top + flag` when the content looks like a CLI flag (`string.py:1756-1757`)]
    - text and interpolated values; tags are not parsed inside (verified)
  - Escaped punctuation `\X`, drawn as the literal `X` (`string.py:1764-1765`)
  - Interpolated value: a `%` spec (`string.py:1408-1418`) or a t-string `{...}` field (`string.py:1721-1738`) [base = the colour active at that position in the message]
    - `%s`, `{x}` → `ReprContext.str` (`string.py:2475`)
      - a `str`, or an object with its own `__str__`: plain text, never highlighted (`string.py:2837-2839`)
      - a type: `type_repr` text, highlighted only with the `#` flag (`string.py:2831-2833`)
      - an object with `__colorized_str__` (every helper in 1.3, every node in 1.6, any user object): its own drawing, with the base colour put under it (`string.py:1579`)
      - anything else: repr rendering (1.2)
    - `%r`, `%a`, `{x!r}`, `{x!a}` → repr rendering (1.2)
    - `%d`, `%f`, `%x` and other non-string conversions: Python's own `%` output as plain text in the message's active colour (`string.py:1483`); a `WithBaseColor` wrapper around the argument is honoured (`string.py:1458-1486`)
    - padding and fill characters from a width spec [message's active colour; the padding itself carries NONE, `string.py:1639`]
    - a t-string value with a custom `__format__` and no conversion (an `int`, a `datetime`): `format(value, spec)` as plain text (`string.py:1592-1593`)

### 1.2 Repr rendering

`ReprContext.repr`, `.str`, `.convert`, `.hl` (`string.py:2434-2728`). Drawn inside an interpolated value, `Repr(...)`, `TypeRepr(...)`, a `JoinRepr` element, or a direct `ctx.hl(...)` / `ctx.repr(...)` call from `yuio/cli.py` (section 3).

- Not highlighted: plain text with no lookups (`string.py:2402-2406`, `2874-2883`), except the line break below
- Highlighted (`highlighted=True`, the `#` flag):
  - base under every token [`msg/text:code/repr`, read once in `ReprContext.__init__`, `string.py:2337`]
  - class or container name [`hl/type:repr`] (`string.py:2889, 2903, 2918, 2932, 2964, 3011`)
  - brackets, `=`, `: `, `, `, `<`, `>` [`hl/punct:repr`] (`string.py:2379, 2890, 2899, 2904, 2911, 2915, 2919, 2929, 2933, 2942, 2946, 2965, 2975, 2980, 3010, 3015, 3041, 3046`)
  - field or keyword name [`hl/param:repr`, undefined] (`string.py:2941, 2974, 3040`)
  - elision `...` for recursion or depth limit [`hl/more:repr`, undefined] (`string.py:2817, 2892, 2906, 2921, 2935, 2968, 3018`)
  - the space after the class name in an angular repr [`hl/space:repr`, undefined] (`string.py:3013`)
  - leaf value text → the Python highlighter with syntax name `repr` and `default_color = msg/text:code/repr` (`string.py:2876-2881`) [`msg/text:code/repr` a second time through `hl.py:310-318`; `hl/{python token}:repr`]
  - output of a nested `__colorized_repr__` or `__colorized_str__`, inserted unchanged (`string.py:2982-3003`)
- Multiline mode (`multiline=True`, the `+` flag): line break plus two spaces per level [`msg/text:code/repr`, `string.py:2385-2390`], whether or not highlighting is on
- Failure inside a repr: the text `Type: message` [hard-coded `STYLE_INVERSE + FORE_RED`, `string.py:2804-2809`]

### 1.3 Formatting helpers

Each helper is a colourable object. It is drawn inside an interpolated value, inside another helper, or passed straight to a `yuio.io` function.

- `Format(msg, *args)` → message string (1.1) (`string.py:3135-3136`)
- `Repr(value)` → repr rendering (1.2) (`string.py:3178-3181`)
- `TypeRepr(ty)` → `ctx.hl(type_repr(ty))`, the Python highlighter with syntax `repr` (`string.py:3217-3223`); a string is passed through as is (`string.py:3218-3221`)
- Joined list: `JoinStr`, `JoinRepr`, `Or`, `And` (`string.py:3323-3364`)
  - element [caller's `color`, default path `code` (`string.py:3237`), put under the element's own colours (`string.py:3336, 3338, 3340, 3362`)]
    - `JoinStr` renders it with `ctx.str` (`string.py:3402`), `JoinRepr` with `ctx.repr` (`string.py:3440`)
  - separator text: `, `, ` or `, `, or `, ` and `, `, and `, or the caller's `sep` [no colour, `string.py:3339, 3358-3361`]
  - truncation tail `, +N more`, `, or N more`, `, and N more` [no colour, `string.py:3354-3356`]
  - fallback for an empty collection [caller's string, `string.py:3332-3334`]
- `Stack(*items)`: one item per line (`string.py:3498-3507`); the line break [hard-coded NONE, `string.py:3503`]
- `Indent(msg)`: a prefix on each line [caller's string or a number of spaces, `string.py:3610-3625`] and the child, rendered at a reduced width
- `Wrap(msg)`: the child's lines, wrapped (`string.py:3914-3953`)
  - first-line and continuation indents [caller's strings]
  - overflow marker when `overflow=True` [decoration `overflow`, `string.py:3930-3932`; drawn in the colour of the text it cuts, `string.py:1986-2005`]
- `Link(msg, url)`: the child inside a terminal hyperlink (`string.py:3558-3560`); when the terminal has no colours or CI is detected, the child followed by ` [url]` (`string.py:3550-3557`)
- `WithBaseColor(msg, base_color)`: the child with the caller's colour under it (`string.py:3989-3990`)
- `Hr(msg, weight)` (`string.py:4075-4192`)
  - ruler segments [colour `msg/decoration:hr/{weight}`, `string.py:4080`]
    - left of a message [decorations `hr/{weight}/left_start`, `left_middle`, `left_end`, `string.py:4119-4137`]
    - right of a message [decorations `hr/{weight}/right_start`, `right_middle`, `right_end`, `string.py:4139-4157`]
    - whole line when there is no message [decorations `hr/{weight}/left_start`, `middle`, `right_end`, `string.py:4159-4192`]
  - centred message: the child, in its own colours and not under the ruler colour (`string.py:4085, 4108, 4112`)
    - overflow marker [decoration `overflow`, `string.py:4090-4092`]
  - line break between message lines [hard-coded NONE, `string.py:4099`]
- `Hl(code, syntax=...)` → highlighted code (1.4) in a no-wrap region, then `%`-formatting of `args` into the highlighted result (`string.py:3819-3835`)
- `Md(...)`, `Rst(...)` → `yuio.doc.Formatter(ctx, allow_headings=...).format(...)` over `yuio.md.parse` / `yuio.rst.parse` output (`string.py:3667-3688, 3730-3753`); other agents cover those
- `Plural`, `Ordinal`: plain text (`string.py:4343-4348, 4351-4372`)

Not present in this area: there is no table helper and no number, duration or size formatter. `TableJunction` and the two box-drawing symbol tables in `theme.py:1957-2045` have no consumer anywhere under `yuio/`; `docs/plans/string-table-colorable/` describes a table that is not implemented.

### 1.4 Highlighted code

`SyntaxHighlighter.highlight` (`hl.py:285`). Drawn inside:

- the `Hl` helper (`string.py:3830`), which `yuio.io` reaches through `MessageChannelBase.hl` (`io.py:3081`) and `yuio.parse` through `_CodeRenderer` (`parse.py:6228`);
- a code block in rendered Markdown or RST (`doc.py:455-461`);
- a CLI usage line (`cli.py:3406-3414`);
- a traceback frame (1.5);
- repr values (`string.py:2724, 2876`).

Parts:

- code text between tokens [`default_color + msg/text:code/{syntax}`, `hl.py:310-318`]
- token [`default_color + msg/text:code/{syntax} + hl/{state base}:{syntax} + hl/{token}:{syntax}`, `hl.py:578-587`]; token kinds per syntax are in section 2
- `text` and unknown syntaxes: the whole text in `default_color + msg/text:code/{syntax}` (`hl.py:385-399`)
- Python doctest block, when the code starts with `>>>` (`hl.py:1020-1075`)
  - prompt `>>>` [`default_color + hl/doctest_marker/start:{syntax}`, `hl.py:1054-1057`]
  - continuation `...` [`default_color + hl/doctest_marker/continue:{syntax}`, `hl.py:1058-1061`]
  - code lines → Python tokens as above (`hl.py:1065-1071`)
  - expected-output lines [`default_color` alone, `hl.py:1053, 1073`]
- YAML block scalar body [`hl/str:yaml`, `hl.py:1580, 1594`]

### 1.5 Traceback

`_TbHighlighter.highlight` (`hl.py:1757`). Drawn inside the exception output of `MessageChannelBase.raw` (`io.py:3159-3164`), the log formatter's `formatStack` (`io.py:5120-5127`), `Hl(..., syntax="tb")`, and a code block whose syntax is one of the traceback aliases. Below, `D` is `default_color + msg/text:code/tb` (`hl.py:1766`).

- heading line `Traceback (most recent call last):` [`D + tb/heading`, `hl.py:1770, 1854-1857`]
- frame; its location is `usr` or `lib`, chosen by a regex on the file path (`hl.py:1791-1796`)
  - indent [hard-coded NONE, `hl.py:1798-1799`]
  - the words `File `, `, line `, `, in ` and the line end [`D + tb/frame/{loc}/file`, `hl.py:1731, 1800-1816`]
  - quoted path [`D + tb/frame/{loc}/file/path`, `hl.py:1732-1734, 1802-1803`]
  - line number [`D + tb/frame/{loc}/file/line`, `hl.py:1735-1737, 1806-1807`]
  - function name [`D + tb/frame/{loc}/file/module`, `hl.py:1738-1740, 1812-1813`]
  - source line → the Python highlighter, syntax `py`, `default_color = D + tb/frame/{loc}/code` (`hl.py:1741, 1823-1830`) [then `msg/text:code/py` and `hl/{token}:py`]
  - caret line (`^^^^`, `~~~~`) [`D + tb/frame/{loc}/highlight`, `hl.py:1742-1744, 1817-1821`]
- exception message lines [`D + tb/message`, `hl.py:1771, 1839-1842, 1866-1869`]
- indentation of heading and message lines [hard-coded NONE, `hl.py:1839-1840, 1854-1855, 1866-1867`]
- text outside any traceback [hard-coded NONE, `hl.py:1875-1876`]

### 1.6 Description nodes

`desc.py`. Drawn inside:

- CLI usage, option help and metavars (`cli._format_metavar`, `cli.py:3301-3304`), where callers put `msg/text:code/sh-usage` under the result;
- CLI error messages (`cli._CappedMetavar`, `cli.py:3308-3316`);
- the hint of a plain prompt (`io._QuestionBlock._hint_str`, `io.py:1816-1818`) and its listing (`io.py:1799`), under the question colour;
- widget help lines (`widget._render_help_msg` and `_wrap_help_msg`, `widget.py:2076-2100`).

Parts:

- `Metavar` text, no-wrap [`hl/metavar:sh-usage`, `desc.py:262`]
- `Text` literal, no-wrap [`hl/value:sh-usage`, `desc.py:289`]
- `Choice` `{a|b}`: braces and bars [`hl/punct:sh-usage`, `desc.py:335, 338, 341`] around item nodes; no braces for a single item (`desc.py:328`) or inside an `Optional` (`desc.py:347-348`)
- `List` `item[,...]`: the item node; `[` [`hl/punct:sh-usage`, `desc.py:401`]; the delimiter [`hl/value:sh-usage`, `desc.py:402`]; `...]` [`hl/punct:sh-usage`, `desc.py:403`]
- `Tuple`: item nodes joined by the delimiter [`hl/value:sh-usage`, `desc.py:460`]
- `Concat`: item nodes back to back (`desc.py:510-513`)
- `Optional` `[item]`: brackets [`hl/punct:sh-usage`, `desc.py:541, 543`] around the item
- `Ellipsis`: the glyph [decoration `overflow`, fallback `…`; colour `hl/punct:sh-usage`, `desc.py:573`]
- `Listing.body` from `Choice.listing`: `- ` bullets and line breaks [no colour, `desc.py:354-360`] before item nodes; `Listing.note` is a plain string (`desc.py:409-416, 583-588`)

## 2. Axes of variation

### 2.1 Summary

| # | Axis | Values | Closed or open | How it is encoded today |
|---|------|--------|----------------|-------------------------|
| 1 | Syntax of highlighted code | `text`, `py`, `sh`, `sh-usage`, `diff`, `json`, `yaml`, `toml`, `tb`, plus the pseudo-syntax `repr`; any name a caller registers; any unknown name a caller passes | Open. `register_highlighter` is public (`hl.py:324`), and an unknown name is passed through unchanged (`hl.py:372-382`) | `:context` suffix in `hl/{token}:{syntax}` (`hl.py:583, 585`); second context segment in `msg/text:code/{syntax}` (`hl.py:317`). Not encoded at all in `tb/...` paths |
| 2 | Token kind | Per syntax, see 2.2; hierarchical names such as `lit/num/dec` | Closed for the built-in syntaxes; open for a custom `ReSyntaxHighlighter`, where any string in `Rule.highlight` is a token (`hl.py:463-468`) | `loc` segments after `hl/` |
| 3 | State base token (`State.base_color`) | `str`, `str/esc`, `key` in the built-ins | Closed for built-ins, open for custom states (`hl.py:502-508`) | A second path `hl/{base}:{syntax}`, combined before the token's own path (`hl.py:582-585`) |
| 4 | Repr token kind | `type`, `punct`, `param`, `more`, `space`, plus every Python token kind | Closed (literals in `ReprContext`) | `hl/{tag}:repr` (`string.py:2405`) |
| 5 | Highlighting on or off | boolean: `highlighted` argument, `#` flag in `%#r` or `{x:#}` (`string.py:1560, 2635-2636`) | Closed | Not in any path. Off means no lookups happen (`string.py:2403, 2874`) |
| 6 | Multiline on or off | boolean: `multiline` argument, `+` flag (`string.py:1559, 2637-2638`) | Closed | Not in any path; it only adds line breaks, which read `msg/text:code/repr` (`string.py:2387`) |
| 7 | Conversion of an interpolated value | `s`, `r`, `a`, or a numeric/other `%` conversion; for t-strings also "has custom `__format__`" | Closed | Not in any path; picks the code branch (`string.py:1450-1451, 1586-1593, 2661-2697`) |
| 8 | Tag name in `<c ...>` | Any string of `[a-z0-9 _/@:-]+` (`string.py:1654`) | Open (written by whoever writes the message) | The tag body is the path string, verbatim |
| 9 | Kind of backtick span | `code`, `flag` | Closed | Two top-level paths, chosen by regex on the content (`string.py:1661-1662, 1756-1759`) |
| 10 | Colour of the surrounding text | Any `Color` | Open | Not a path: handed down as a base colour (section 4) |
| 11 | Joined-list element colour | `color` argument: a path string, a `Color`, or `None`; default `"code"` | Open | Separate path (`string.py:3237, 3329`) |
| 12 | `WithBaseColor` colour | `base_color` argument: path string or `Color` | Open | Separate path (`string.py:3980, 3990`) |
| 13 | Ruler weight | `weight: int \| str`; the theme defines decorations for `1` and `2` (`theme.py:1417-1430, 1488-1501`), the docs also name `0` (`string.py:4004-4006`) | Open | Second context segment of the colour path `msg/decoration:hr/{weight}` (`string.py:4080`) and second segment of the decoration key `hr/{weight}/{position}` |
| 14 | Ruler part | `left_start`, `left_middle`, `left_end`, `middle`, `right_start`, `right_middle`, `right_end` | Closed | Last segment of the decoration key (`string.py:4124-4174`). No per-part colour |
| 15 | Ruler has a message or not | boolean | Closed | Chooses which decoration keys are read (`string.py:4086-4088` versus `4111-4113`) |
| 16 | Overflow marker | `False`, `True`, or a caller's string (`string.py:3890, 4040`) | Open | `True` reads decoration `overflow` (`string.py:3932, 4092`); a string is used as is |
| 17 | Unicode or ASCII terminal | `term.is_unicode` | Closed | Selects the decoration table (`string.py:2375`); not in the key |
| 18 | Traceback frame location | `usr`, `lib` | Closed | `loc` segment in `tb/frame/{loc}/...` (`hl.py:1773-1774`) |
| 19 | Traceback part | `heading`, `message`, `file`, `file/path`, `file/line`, `file/module`, `code`, `highlight` | Closed | `loc` segments (`hl.py:1731-1744, 1770-1771`) |
| 20 | Doctest marker kind | `start`, `continue` | Closed | Last `loc` segment of `hl/doctest_marker/{kind}:{syntax}` (`hl.py:1055, 1059`) |
| 21 | Description node part | metavar, literal text, delimiter, punctuation, ellipsis | Closed | Token kinds `metavar`, `value`, `punct` under the fixed context `:sh-usage` (`desc.py:76, 83, 262, 289`) |
| 22 | Link rendering | hyperlink, or text followed by ` [url]` | Closed | Not in any path; depends on `term.supports_colors` and CI detection (`string.py:3550`) |
| 23 | Indent content | number of spaces, a string, or a colourized string | Open | Not a path; the caller's string carries its own colours (`string.py:1845-1862`) |

### 2.2 Syntaxes, aliases and token kinds

Names are normalised with `lower()` and `_` → `-` on registration and on lookup (`hl.py:340, 372`). The first name in each registration is the canonical one and is the name used in paths (`hl.py:338`).

| Canonical name | Aliases | Highlighter | Token kinds (`{token}` in `hl/{token}:{syntax}`) | State base tokens |
|---|---|---|---|---|
| `text` | `plain`, `plain-text` (`hl.py:402`) | `_DummySyntaxHighlighter` (`hl.py:385`) | none | none |
| `py` | `py3`, `py-3`, `python`, `python3`, `python-3`, `repr` (`hl.py:1078-1081`) | `_PyHighlighter` (`hl.py:1010`) around `_PY_HIGHLIGHTER_INNER` (`hl.py:835`) | `kwd` (844), `str/prefix` (848, 853-865), `str` (829, 853-865, 984), `error` (831, 853-865), `str/esc` (820-821, 914-934, 942-952, 973-975, 996-997), `lit/num/dec` (869, 873), `lit/num/hex` (877), `lit/num/oct` (881), `lit/num/bin` (885), `lit/builtin` (889), `type/builtin` (896), `type/user` (900), `punct` (904, 960-962, 966), `comment` (908); doctest only: `doctest_marker/start` (1055), `doctest_marker/continue` (1059) | `str` (832, 955, 999) |
| `sh` | `bash`, `console` (`hl.py:1103-1104`) | `ReSyntaxHighlighter` | `kwd` (1099, 1113-1125, 1135, 1150, 1154, 1172-1189, 1225, 1235, 1247), `prog` (1125, 1129, 1177, 1182), `punct` (1129, 1166, 1226-1243), `str` (1092, 1139, 1143, 1209), `comment` (1158), `flag` (1162), `str/esc` (1196, 1201, 1206, 1215) | `str` (1211, 1252), `str/esc` (1220) |
| `sh-usage` | `bash-usage` (`hl.py:1258-1259`) | `ReSyntaxHighlighter` | `kwd` (1267), `prog` (1271), `str` (1275, 1279), `comment` (1283), `flag` (1287, 1291), `metavar` (1295, 1307), `punct` (1299, 1303) | none |
| `diff` | none (`hl.py:1313-1314`) | `ReSyntaxHighlighter` | `meta` (1319), `added` (1323), `removed` (1327) | none |
| `json` | none (`hl.py:1333-1334`) | `ReSyntaxHighlighter` | `lit/builtin` (1340), `lit/num/dec` (1344), `str` (1348), `punct` (1352), `str/esc` (1359) | `str` (1362) |
| `yaml` | `yml` (`hl.py:1598`) | `_YamlHighlighter` (`hl.py:1552`) around `_YAML_HIGHLIGHTER` (`hl.py:1472`) | `key` (1403, 1407), `punct` (1403, 1407, 1489-1524), `type` (1411), `anchor` (1415), `str` (1419, 1423, 1467, 1580, 1594), `lit/builtin` (1432), `lit/date` (1440), `lit/num/hex` (1444), `lit/num/oct` (1448), `lit/num/bin` (1452), `lit/num/dec` (1460), `meta` (1477, 1481), `comment` (1485, 1509), `str/esc` (1534, 1543) | `str` (1537, 1546) |
| `toml` | none (`hl.py:1603-1604`) | `ReSyntaxHighlighter` | `punct` (1613, 1620, 1630, 1684, 1689, 1704), `comment` (1626), `str` (1634-1646), `lit/date` (1653, 1657), `lit/num/hex` (1661), `lit/num/oct` (1665), `lit/num/bin` (1669), `lit/num/dec` (1676), `lit/builtin` (1680), `str/esc` (1716) | `key` (1707), `str` (1719) |
| `tb` | `traceback`, `py-tb`, `py3-tb`, `py-3-tb`, `py-traceback`, `py3-traceback`, `py-3-traceback`, `python-tb`, `python3-tb`, `python-3-tb`, `python-traceback`, `python3-traceback`, `python-3-traceback` (`hl.py:1882-1899`) | `_TbHighlighter` (`hl.py:1726`) | no `hl/` tokens of its own; it reads `tb/...` paths and hands source lines to the `py` highlighter | none |
| `repr` (pseudo) | Not a canonical name: `get_highlighter("repr")` returns the Python highlighter with the name `py` (verified). `ReprContext` discards that name (`string.py:2336`) and passes the literal `"repr"` (`string.py:2725, 2879`) | the Python highlighter | every Python token, plus `type`, `punct`, `param`, `more`, `space` pushed by `ReprContext` | `str` |

In `toml`, `key` is never a token name; it appears only as the base token of the `key` state. Numbers in parentheses without a file are lines of `hl.py`.

### 2.3 How a token falls back

There is no fallback code in `hl.py`. `_HighlightContext.color` builds `hl/{base}:{syntax}` and `hl/{token}:{syntax}` (`hl.py:578-587`) and the theme's prefix walk does the rest.

- In `DefaultTheme` the only keys with a syntax suffix are `hl/metavar:sh-usage` and `hl/value:sh-usage` (`theme.py:1696-1697`). Every other built-in token resolves through its context-free prefix (verified for all tokens of all syntaxes).
- Sub-kinds have no keys of their own: `hl/lit/builtin`, `hl/lit/num/*`, `hl/lit/date` resolve to `hl/lit`; `hl/type/builtin` and `hl/type/user` to `hl/type`; `hl/str/prefix` to `hl/str`; `hl/doctest_marker/start` to `hl/doctest_marker` (`theme.py:1679-1695`).
- `hl/metavar` and `hl/value` have no context-free key, so `metavar` under any syntax other than `sh-usage` resolves to NONE.
- A token with no defined prefix keeps the code's default colour, because `hl` itself has no key.

### 2.4 Nested syntaxes

- States of one highlighter nest through `Nested(...)` for a capturing group and `push=` for a region (`hl.py:731-812`). A nested or pushed state uses its own base token; the outer state's base token is not carried in (`hl.py:502-508`, `798-812`). Nesting is capped at 32 levels (`hl.py:511, 757, 807`).
- `_PyHighlighter` calls `_PY_HIGHLIGHTER_INNER` with the same syntax name and the same `default_color` (`hl.py:1021-1023, 1066-1071`).
- `_YamlHighlighter` drives `_YAML_HIGHLIGHTER._highlight` over one shared `_HighlightContext`, so the syntax name is the same (`hl.py:1562-1595`).
- `_TbHighlighter` is the only highlighter that invokes a different syntax: it calls `get_highlighter("py")` (`hl.py:1768`) for each source line and passes `default_color = D + tb/frame/{loc}/code` (`hl.py:1825-1830`). The tokens are looked up as `hl/{token}:py`; the path does not record that the code sits inside a traceback.
- `ReprContext` invokes the Python highlighter under the name `repr` (`string.py:2724-2726, 2876-2881`).
- Outside this area, `doc.Formatter._format_Code` picks a highlighter from the code block's syntax (`doc.py:455`); `rst.py:598` builds doctest blocks with syntax `python`, `rst.py:444` literal blocks with `text`, `md.py:487` indented code with `""`, `md.py:688` fenced code with the fence's info string.

## 3. Caller-supplied styling

Call sites come from an AST scan of every `.py` file under `yuio/` (excluding `yuio/_dist`), so docstring examples are not counted. A variable is traced back to its literal where the trace stays inside one function or class.

### 3.1 `colorize(template, *args, ctx, default_color=NONE)` — `string.py:1665-1670`

`default_color` takes a `Color` or a path string and colours the whole message.

| Call site | Value passed as `default_color` |
|---|---|
| `string.py:3136` `Format.__colorized_str__` | not passed (NONE) |
| `io.py:1589` `_report_skipped_question` | not passed |
| `io.py:1612-1614` `_details_str` | `ctx.get_color(color_path)`; `color_path` is `"menu/text/details:question"` (`io.py:1953`) or `"msg/text/details:question"` (`io.py:2004`) |
| `io.py:1929` `_ask` | `ctx.get_color("msg/text:question")` (`io.py:1928`) |
| `io.py:1951` `_ask` | `ctx.get_color("menu/text:question")` (`io.py:1949`) |
| `io.py:2292` `wait_for_user` | `ctx.get_color("msg/text:question")` (`io.py:2291`) |
| `io.py:2299-2301` `wait_for_user` | `ctx.get_color("menu/text:question")` (`io.py:2297`) |
| `io.py:5109-5111` `Formatter.formatMessage` | path string `f"log:{level}"`, `level` = lower-cased log level name (`io.py:5088`) |
| `parse.py:6091-6092` `_PathRenderer.__colorized_str__` | not passed |
| `widget.py:2080-2082` `_render_help_msg` | `default_color or NONE`; the only caller that passes one gives `"menu/text/help_msg:help"` or `"menu/text/help_info:help"` (`widget.py:1803-1806`) |
| `widget.py:4894-4899` `Task._format_task_msg` | path string `f"task/heading:{self.status.value}"` |
| `widget.py:4914-4919` `Task._format_task_comment` | path string `f"task/comment:{self.status.value}"` |

### 3.2 `WithBaseColor(msg, base_color=...)` — `string.py:3975-3983`

`base_color` takes a `Color` or a path string.

| Call site | Value passed |
|---|---|
| `cli.py:519-522` `ArgumentError.to_colorable` | `"msg/text:error"` |
| `cli.py:557-560` `ArgumentError.to_colorable` | `"msg/text:failure"` |
| `cli.py:564-567` `ArgumentError.to_colorable` | `"msg/text:failure"` |
| `io.py:1842` `_error_widget` | `"menu/text:question/error"` |
| `io.py:3128-3130` `MessageChannelBase.raw` | `ctx.get_color(f"msg/text:{tag}")`; `tag` is the channel method's message tag (owned by the `io.py` audit) |
| `io.py:5104` `Formatter.formatMessage` | `f"log/{k}:{level}"` for every log-record attribute name `k` |
| `parse.py:6230-6232` `_CodeRenderer.__colorized_str__` | `"hl/error:sh-usage"` |

### 3.3 `ColorizedString.with_base_color(base_color)` — `string.py:996`

Takes a resolved `Color`.

| Call site | Value passed |
|---|---|
| `string.py:1579` `_percent_format_repl_str` | colour active in the message at the `%` spec (`string.py:1411`) |
| `string.py:1736` `colorize.append_to_res` | `res.active_color`, the colour active at the t-string field |
| `string.py:3336, 3338, 3340, 3362` `_JoinBase._render` | `theme.to_color(self._color)` (`string.py:3329`) |
| `string.py:3990` `WithBaseColor.__colorized_str__` | `ctx.to_color(self._base_color)` |
| `cli.py:352-354` `Argument.__colorized_str__` | `ctx.get_color("msg/text:code/sh-usage")` |
| `cli.py:1100, 1107` `Option.format_help_tail` | `ctx.get_color("msg/text:help/tail msg/text:code/sh-usage")` (`cli.py:1087`) |
| `cli.py:1163, 1242, 1248-1250, 1449` `format_default` | `ctx.get_color("code")`, applied to `ctx.hl(...)` output |
| `cli.py:3486, 3519, 3533, 3542-3544, 3575, 3594-3596` `_CliFormatter` | `self.base_color` = `ctx.get_color("msg/text:code/sh-usage")` (`cli.py:3354`) |
| `cli.py:3767` `_ShortUsageFormatter.__colorized_str__` | `ctx.get_color("msg/text:code/sh-usage")` (`cli.py:3744`) |
| `cli.py:3783` `_ShortUsageFormatter.__colorized_str__` | `ctx.get_color("msg/text:error/note")` (`cli.py:3742`) |
| `doc.py:302` `Formatter._format_Raw` | `self._text_color()`, the top of the formatter's text-colour stack (`doc.py:253-257`) |
| `io.py:1799` `_QuestionBlock.render` | `self.color`: `ctx.get_color("menu/text:question")` (`io.py:1949-1956, 2297-2306`) or `ctx.get_color("msg/text:question")` (`io.py:1928, 2007, 2291, 2310`) |
| `io.py:1818` `_QuestionBlock._hint_str` | same `self.color` |
| `io.py:4526` `_LogTaskChannel._print` | `ctx.get_color("task/log")` |
| `widget.py:2083` `_render_help_msg` | `ctx.to_color(default_color)`, see 3.1 |

### 3.4 Joined lists: `color=` on `JoinStr`, `JoinRepr`, `Or`, `And`, `.or_`, `.and_` — `string.py:3237, 3261, 3292`

Takes a path string, a `Color`, or `None`; the default is the path `"code"`.

| Call site | Value passed |
|---|---|
| `config.py:1939` `_format_include_chain` | `"path"` |
| `config.py:2149-2152` `IncludableConfig.__resolve_includes` | default; each element is `Format("<c path>%s</c>", p)`, so the element ends up `code + path` |
| `cli.py:2255-2257` `HelpOption.process` | `"msg/text:code/sh-usage hl/flag:sh-usage"` |
| `cli.py:2471-2478` `_SubCommandOption.process` | `"msg/text:code/sh-usage hl/flag:sh-usage"` |
| `cli.py:2717-2720` `CliParser._finalize` | `"msg/text:code/sh-usage hl/flag:sh-usage"` |
| `cli.py:2805-2807` `CliParser._parse_long_flag` | `"msg/text:code/sh-usage hl/flag:sh-usage"` |
| `cli.py:3080-3086` `_check_nargs` | `"msg/text:code/sh-usage"`; elements are description nodes |
| `app.py:1690`, `cli.py:2056`, `cli.py:2095`, `parse.py:752`, `parse.py:763`, `parse.py:2344`, `parse.py:2353`, `parse.py:2369`, `parse.py:3510` (`Or`) | default `"code"` |
| `parse.py:5611-5613` (`JoinRepr.or_`) | default `"code"` |
| `parse.py:2768` (`JoinRepr` inside a `__repr__`, rendered with `str()`) | default; no colours survive `str()` |

`And` has no caller in `yuio/`.

### 3.5 `Hr(msg, weight=..., overflow=..., left_start=... and six more)` — `string.py:4034-4048`

`weight` becomes a path segment. The seven `left_*`, `middle`, `right_*` arguments override single decorations.

| Call site | Value passed |
|---|---|
| `io.py:3101` `MessageChannelBase.hr` | `weight=kwargs.pop("weight", 1)` (`io.py:3099`), a caller-supplied `int \| str`; no decoration overrides; `overflow` left at `True` |

### 3.6 Highlighters: `highlight(code, theme=, syntax=, default_color=)` — `hl.py:285-293`; `get_highlighter(syntax)` — `hl.py:343`; `Hl(code, *args, syntax=)` — `string.py:3794-3801`

`syntax` becomes a path context; `default_color` takes a `Color`, a path string or `None`.

| Call site | `syntax` | `default_color` |
|---|---|---|
| `string.py:2336` `ReprContext.__init__` (`get_highlighter`) | looks up `"repr"`, discards the canonical name | — |
| `string.py:2724-2726` `ReprContext.hl` | literal `"repr"` | `self._base_color` = `msg/text:code/repr` |
| `string.py:2876-2881` `ReprContext._print_plain` | literal `"repr"` | `self._base_color` |
| `string.py:3822-3830` `Hl.__colorized_str__` | canonical name of the caller's `syntax` | not passed |
| `hl.py:1021-1023` `_PyHighlighter.highlight` | forwarded | forwarded |
| `hl.py:1066-1071` `_PyHighlighter.highlight` (doctest) | forwarded | `theme.to_color(default_color)` (`hl.py:1025`) |
| `hl.py:1768, 1825-1830` `_TbHighlighter.highlight` | canonical name of `"py"` | `D + tb/frame/{loc}/code` |
| `cli.py:3406-3414` `_CliFormatter._format_Usage` | canonical name of `"sh-usage"` | not passed |
| `doc.py:455-461` `Formatter._format_Code` | canonical name of `node.syntax` (from Markdown or RST source) | `self._text_color()` |
| `io.py:3161-3164` `MessageChannelBase.raw` | canonical name of `"python-traceback"`, that is `tb` | not passed |
| `io.py:5122-5124` `Formatter.formatStack` | canonical name of `"python-traceback"` | not passed |
| `io.py:3081` `MessageChannelBase.hl` (`Hl`) | caller's `syntax` keyword (`io.py:3079`) | — |
| `io.py:1466` module-level `hl` | forwards the caller's `syntax` | — |
| `parse.py:6228-6234` `_CodeRenderer.__colorized_str__` (`Hl`) | `"sh-usage"` | — |

`ReprContext.hl(value, highlighted=)` (`string.py:2701`) has callers at `string.py:3223` (`TypeRepr`) and `cli.py:1163, 1242, 1248, 1449`, the last four with no `highlighted` argument.

### 3.7 Highlighter definitions: `Rule.highlight`, `State(base_color=)`, `ReSyntaxHighlighter(base_color=)`, `register_highlighter(syntaxes, ...)`

All call sites are in `hl.py` and are listed in 2.2. `ReSyntaxHighlighter(patterns, base_color=...)` (`hl.py:673-679`) is never called with `base_color` inside `yuio/`; the only construction with the argument is the forwarding at `hl.py:681`. `register_highlighter` is called nine times, all in `hl.py` (402, 1078, 1103, 1258, 1313, 1333, 1598, 1603, 1882).

### 3.8 Wrapping and indenting: `overflow=`, `indent=`, `continuation_indent=`

`indent` and `continuation_indent` accept a number of spaces, a string, or anything a `ColorizedString` accepts, including `Color` objects (`string.py:1845-1862`). `overflow` accepts `False` or a marker string on `ColorizedString.wrap` (`string.py:1125`), and additionally `True` on `Wrap` and `Hr`.

| Call site | Value passed |
|---|---|
| `string.py:3937-3946` `Wrap.__colorized_str__` → `.wrap` | `overflow` = decoration `overflow` when `True`, else the caller's value; caller's indents |
| `string.py:4095-4097` `Hr.__colorized_str__` → `.wrap` | `overflow` as above; no indent |
| `string.py:3625` `Indent.__colorized_str__` → `.indent` | caller's indents |
| `hl.py:1071` `_PyHighlighter.highlight` → `.indent` | `>>>` and `...` in the doctest marker colours |
| `io.py:3133-3137` `MessageChannelBase.raw` → `Wrap` | `indent`, `continuation_indent` from `_get_indent(tag, ctx)` (`io.py:3125`): decoration `tag` in colour `msg/decoration:{tag}` (`io.py:3201-3205`); `overflow` not passed |
| `io.py:3139-3143` `MessageChannelBase.raw` → `Indent` | same indents |
| `io.py:3164`, `io.py:5125` → `.indent()` on a highlighted traceback | default two spaces |
| `io.py:1758-1763`, `io.py:1786-1791` `_QuestionBlock.render` → `.wrap` | indents supplied by the caller of `render`; no `overflow` |
| `doc.py:302-307`, `312-318`, `407-413` → `.wrap`; `doc.py:466-469` → `.indent` | `self._indent`, `self._continuation_indent` built by `Formatter._with_indent` (`doc.py:260-290`); no `overflow` |
| `cli.py:3420` `_CliFormatter._format_Usage` → `.indent` | `self._indent`, `self._continuation_indent` |
| `widget.py:2092, 2095, 2097-2099` `_wrap_help_msg` → `.wrap` | `continuation_indent="  "` on the third; no `overflow` |
| `widget.py:2706`, `3358`, `3370` → `.wrap` | no indent, no `overflow` |
| `cli.py:561`, `config.py:1331, 1639, 1691, 1862, 2153, 2669, 2680`, `parse.py:783, 2981, 2990` → `Indent(x)` | default two spaces |
| `parse.py:4937` → `Indent(error, indent=4)` | four spaces |

No caller in `yuio/` passes `overflow=` to `Wrap` or to `ColorizedString.wrap` other than `Wrap` and `Hr` themselves.

### 3.9 `ReprContext(...)` construction and repr flags

`multiline` and `highlighted` switch repr highlighting for the whole context (`string.py:2280-2305`).

| Call site | Value passed |
|---|---|
| `string.py:2346-2349` `make_dummy` | empty `Theme()`, no flags |
| `io.py:3219-3223` `MessageChannelBase.make_repr_context` | no flags |
| `io.py:3355` `MessageChannel.make_repr_context` | `**self._repr_ctx_kwargs` (owned by the `io.py` audit) |
| `widget.py:1118-1125` `RenderContext.make_repr_context` | forwards its own `multiline`, `highlighted`, `max_depth`, `width` |

### 3.10 `desc.py` helpers

`_append_token(res, ctx, s, color)` (`desc.py:87-97`) is the only function in `desc.py` with a path parameter. Its two callers pass `"hl/metavar:sh-usage"` (`desc.py:262`) and `"hl/value:sh-usage"` (`desc.py:289`). `_append_punct` (`desc.py:73-77`) and `_append_value` (`desc.py:80-84`) hard-code their paths. No description node constructor takes a colour.

### 3.11 Generic lookups on `ReprContext`, callers outside this area

These three methods delegate to the theme (`string.py:2351-2375`). The other audits own the meaning of each path; the lists are here so that every value reaching this area's parameters is on record. Calls made on a `Theme` object directly (`ctx.theme.get_color`, `rc.theme.get_color`) and on `widget.RenderContext` are not calls into this area and are left out: 21 `get_color` calls on a theme object (2 in `io.py`, 10 in `parse.py`, 9 in `widget.py`) and 33 `get_msg_decoration` calls on a `RenderContext` in `widget.py`.

`ReprContext.get_color(paths)` — callers outside this area (51 call sites)

| Call site | Enclosing function | Value passed |
|---|---|---|
| `yuio/app.py:1716` | `_PreScannedOption.format_alias_flags` | `"hl/flag:sh-usage"` |
| `yuio/app.py:1719` | `_PreScannedOption.format_alias_flags` | `"hl/punct:sh-usage"` |
| `yuio/cli.py:353` | `Argument.__colorized_str__` | `"msg/text:code/sh-usage"` |
| `yuio/cli.py:379` | `Flag.__colorized_str__` | `"msg/text:code/sh-usage hl/flag:sh-usage"` |
| `yuio/cli.py:1015` | `Option.format_usage` | `"hl/flag:sh-usage"` |
| `yuio/cli.py:1043` | `Option.format_metavar` | `"hl/punct:sh-usage"` |
| `yuio/cli.py:1087` | `Option.format_help_tail` | `"msg/text:help/tail msg/text:code/sh-usage"` |
| `yuio/cli.py:1136` | `Option.format_alias_flags` | `"hl/flag:sh-usage"` |
| `yuio/cli.py:1163` | `Option.format_default` | `"code"` |
| `yuio/cli.py:1242` | `ParserOption.format_default` | `"code"` |
| `yuio/cli.py:1249` | `ParserOption.format_default` | `"code"` |
| `yuio/cli.py:1411` | `BoolOption.format_alias_flags` | `"hl/flag:sh-usage"` |
| `yuio/cli.py:1439` | `BoolOption.format_alias_flags` | `"hl/punct:sh-usage"` |
| `yuio/cli.py:1449` | `BoolOption.format_default` | `"code"` |
| `yuio/cli.py:1619` | `ParseManyOption.format_alias_flags` | `"hl/flag:sh-usage"` |
| `yuio/cli.py:1622` | `ParseManyOption.format_alias_flags` | `"hl/punct:sh-usage"` |
| `yuio/cli.py:1624` | `ParseManyOption.format_alias_flags` | `"hl/str:sh-usage"` |
| `yuio/cli.py:1629` | `ParseManyOption.format_alias_flags` | `"hl/str:sh-usage"` |
| `yuio/cli.py:1827` | `CountOption.format_metavar` | `"hl/flag:sh-usage"` |
| `yuio/cli.py:3354` | `_CliFormatter.__init__` | `"msg/text:code/sh-usage"` |
| `yuio/cli.py:3355` | `_CliFormatter.__init__` | `"hl/prog:sh-usage"` |
| `yuio/cli.py:3356` | `_CliFormatter.__init__` | `"hl/punct:sh-usage"` |
| `yuio/cli.py:3357` | `_CliFormatter.__init__` | `"hl/metavar:sh-usage"` |
| `yuio/cli.py:3358` | `_CliFormatter.__init__` | `"hl/flag:sh-usage"` |
| `yuio/cli.py:3396` | `_CliFormatter._format_Usage` | `"msg/text:heading/section"` |
| `yuio/cli.py:3670` | `_CliFormatter._format_InheritedOpts` | `"secondary_color"` |
| `yuio/cli.py:3742` | `_ShortUsageFormatter.__colorized_str__` | `"msg/text:error/note"` |
| `yuio/cli.py:3743` | `_ShortUsageFormatter.__colorized_str__` | `"msg/text:heading/note"` |
| `yuio/cli.py:3744` | `_ShortUsageFormatter.__colorized_str__` | `"msg/text:code/sh-usage"` |
| `yuio/cli.py:3745` | `_ShortUsageFormatter.__colorized_str__` | `"hl/punct:sh-usage"` |
| `yuio/cli.py:3746` | `_ShortUsageFormatter.__colorized_str__` | `"hl/flag:sh-usage"` |
| `yuio/doc.py:336` | `Formatter._format_ThematicBreak` | `"msg/decoration:thematic_break"` |
| `yuio/doc.py:403` | `Formatter._format_Admonition` | `f"msg/text:admonition/title/{node.type}"` |
| `yuio/doc.py:430` | `Formatter._format_Footnote` | `"role/footnote"` |
| `yuio/doc.py:553` | `Formatter._format_inline_HighlightedRegion` | `node.color` |
| `yuio/io.py:1613` | `_details_str` | `color_path` |
| `yuio/io.py:1928` | `_ask` | `"msg/text:question"` |
| `yuio/io.py:1949` | `_ask` | `"menu/text:question"` |
| `yuio/io.py:1984` | `_ask` | `"code"` |
| `yuio/io.py:1997` | `_ask` | `"code"` |
| `yuio/io.py:2291` | `wait_for_user` | `"msg/text:question"` |
| `yuio/io.py:2297` | `wait_for_user` | `"menu/text:question"` |
| `yuio/io.py:3129` | `MessageChannelBase.raw` | `f"msg/text:{tag}"` |
| `yuio/io.py:3203` | `MessageChannelBase._get_indent` | `f"msg/decoration:{tag}"` |
| `yuio/io.py:4512` | `_LogTaskChannel._get_indent` | `"task/log"` |
| `yuio/io.py:4526` | `_LogTaskChannel._print` | `"task/log"` |
| `yuio/widget.py:1820` | `Widget.__help_menu_layout_inline` | `"menu/text/help_info:help"` |
| `yuio/widget.py:4873` | `Task._format_task` | `f"task/decoration:{status}"` |
| `yuio/widget.py:4877` | `Task._format_task` | `f"task:{status}"` |
| `yuio/widget.py:4879` | `Task._format_task` | `f"task/progress:{status}"` |
| `yuio/widget.py:4881` | `Task._format_task` | `f"task:{status}"` |

`ReprContext.to_color(color_or_path)` — callers outside this area (3 call sites)

| Call site | Enclosing function | Value passed |
|---|---|---|
| `yuio/doc.py:244` | `Formatter._with_color` | `color` |
| `yuio/doc.py:268` | `Formatter._with_indent` | `color` |
| `yuio/widget.py:2083` | `_render_help_msg` | `default_color` |

`ReprContext.get_msg_decoration(name)` — callers outside this area (12 call sites)

| Call site | Enclosing function | Value passed |
|---|---|---|
| `yuio/cli.py:3373` | `_CliFormatter._format_Heading` | `"heading/section"` |
| `yuio/doc.py:335` | `Formatter._format_ThematicBreak` | `"thematic_break"` |
| `yuio/doc.py:349` | `Formatter._format_Heading` | `f"heading/{level}"` |
| `yuio/doc.py:371` | `Formatter._format_ListItem` | `"list"` |
| `yuio/doc.py:384` | `Formatter._format_Quote` | `"quote"` |
| `yuio/doc.py:395` | `Formatter._format_Admonition` | `"admonition/title"` |
| `yuio/doc.py:416` | `Formatter._format_Admonition` | `"admonition/body"` |
| `yuio/doc.py:463` | `Formatter._format_Code` | `"code"` |
| `yuio/doc.py:583` | `Formatter._format_inline_DecorationRegion` | `node.decoration_path` |
| `yuio/io.py:3201` | `MessageChannelBase._get_indent` | `tag` |
| `yuio/io.py:4509` | `_LogTaskChannel._get_indent` | `"task/log"` |
| `yuio/widget.py:4872` | `Task._format_task` | `"task"` |

`ColorizedString.append_color(color)` — callers outside this area (66 call sites)

| File | Value passed | Lines |
|---|---|---|
| `yuio/app.py` | `ctx.get_color("hl/flag:sh-usage")` | 1716 |
| `yuio/app.py` | `ctx.get_color("hl/punct:sh-usage")` | 1719 |
| `yuio/cli.py` | `ctx.get_color("hl/flag:sh-usage")` | 1015, 1619 |
| `yuio/cli.py` | `ctx.get_color("hl/punct:sh-usage")` | 1043, 1439, 1622 |
| `yuio/cli.py` | `flag_color` | 1141, 1424, 1436, 3755, 3762 |
| `yuio/cli.py` | `ctx.get_color("hl/str:sh-usage")` | 1624, 1629 |
| `yuio/cli.py` | `self.prog_color` | 3462 |
| `yuio/cli.py` | `self.base_color` | 3466, 3471, 3477, 3497, 3513, 3530, 3546, 3563 |
| `yuio/cli.py` | `self.flag_color` | 3468, 3501, 3559, 3570, 3620, 3650 |
| `yuio/cli.py` | `self.punct_color` | 3479, 3499, 3509, 3517, 3521, 3525, 3539, 3551, 3568, 3618, 3648 |
| `yuio/cli.py` | `self.metavar_color` | 3548 |
| `yuio/cli.py` | `self.ctx.get_color("secondary_color")` | 3670 |
| `yuio/cli.py` | `heading_color` | 3749, 3770 |
| `yuio/cli.py` | `punct_color` | 3760 |
| `yuio/cli.py` | `note_color` | 3772 |
| `yuio/doc.py` | `default_color` | 535, 574 |
| `yuio/io.py` | `base_color` | 1980 |
| `yuio/io.py` | `base_color \| ctx.get_color("code")` | 1984 |
| `yuio/io.py` | `yuio.color.Color.NONE` | 3148 |
| `yuio/parse.py` | `punct_color` | 6099, 6106, 6114, 6122, 6126, 6224, 6239 |
| `yuio/parse.py` | `code_color` | 6116, 6124 |
| `yuio/parse.py` | `text_color` | 6241, 6245 |
| `yuio/parse.py` | `text_color \| ctx.theme.get_color("hl/error:text")` | 6243, 6254 |
| `yuio/parse.py` | `yuio.color.Color.NONE` | 6247 |
| `yuio/parse.py` | `text_color \| ctx.theme.get_color("hl/error:sh-usage")` | 6251 |

Other ways a colour enters a `ColorizedString` from outside this area, not enumerable by call name: `ColorizedString(...)` and `_ColorizedString(...)` constructor arguments (86 and 25 call sites under `yuio/`, 57 of the 86 inside this area) and `+=` with a `Color` on the right.

### 3.12 Tag names written in message strings

The body of a `<c ...>` tag is a path handed to `colorize` (`string.py:1747`). An AST scan of every string constant under `yuio/` that is not a docstring finds six distinct tag bodies, 87 occurrences in all.

| Tag body | Occurrences | Where |
|---|---|---|
| `path` | 44 | `complete.py` (19), `parse.py` (10: 3508, 3540, 3556, 3573, 3589, 3605, 3623, 3639, 3654, 3670), `ext/ai/__init__.py` (8: 68, 81, 90, 97, 103, 112, 135, 160), `config.py` (7: 1637, 1689, 1860, 2038, 2065, 2092, 2150) |
| `note` | 25 | `complete.py` (24), `io.py:2265` |
| `msg/text:code/sh-usage hl/flag:sh-usage` | 14 | `cli.py:529, 549, 2253, 2469, 2746, 2789, 2803, 2812, 2860 (twice), 2867, 2906, 2993 (twice)` |
| `msg/text:code/sh-usage` | 2 | `cli.py:543, 3063` |
| `b` | 1 | `scripts/showkey.py:75` |
| `d` | 1 | `scripts/showkey.py:56` |

`complete.py`, `config.py`, `ext/ai/__init__.py` and `scripts/showkey.py` are outside the eight files the other audits were given, so their tags are recorded here. `path`, `note`, `b` and `d` are defined keys (`theme.py:1344, 1341, 1352, 1354`); the two `sh-usage` bodies resolve through the prefixes discussed in 5.1.

Backtick spans are too common to list one by one: 109 non-docstring string constants under `yuio/` contain one, 61 of them in `parse.py`, 14 in `complete.py`, 8 in `io.py`, 7 in `widget.py`. Each resolves to `code` or `flag` by the rule in 2.1, row 9.

## 4. How surroundings affect style today

### 4.1 The two mechanisms in `ColorizedString`

A `ColorizedString` is a flat list of strings, `Color` objects, no-wrap markers and link markers (`string.py:709`). It carries the active colour, the last colour written, the active and last URL, and a no-wrap flag (`string.py:710-717`).

- **Isolation.** Appending a plain `str` uses the active colour (`string.py:823-842`). Appending another `ColorizedString` copies its parts with their own colours; the parent's active colour is not applied to them and is restored for the text that follows (`string.py:844-907`, class docstring `string.py:637-675`). A nested string that never set a colour therefore starts at NONE, not at the parent's colour.
- **Base colour.** `with_base_color(base)` rewrites every colour in the string to `base + colour` (`string.py:1030-1039`). This is the only way a nested string picks up its surroundings. With `base == NONE` the method returns the same object (`string.py:1027-1028`).

Every case below is one of the two.

### 4.2 Where a base colour is handed down

| Place | What is handed down | Code |
|---|---|---|
| Tag inside a tag | the outer tag's colour; a stack keeps the levels | `string.py:1715, 1746-1749, 1766-1768` |
| Backtick span inside a tag | the enclosing tag's colour, under `code` or `flag` | `string.py:1756-1759` |
| `%s`, `%r`, `%a` value inside a message | the colour active at the spec | `string.py:1411-1417, 1579` |
| `%d` and other non-string conversions | the colour active at the spec; text is appended in it directly | `string.py:1483-1487` |
| t-string field inside a message | the colour active at the field | `string.py:1735-1737` |
| `WithBaseColor` around a `%d`-style argument | unwrapped by hand, outermost first, so the inner wrapper wins (verified) | `string.py:1490-1499, 1484-1486` |
| Joined-list element | the list's `color` | `string.py:3329-3362` |
| Token in a highlighter state | the state's base token, as a second path under the same syntax | `hl.py:578-587` |
| Any highlighter | `default_color` argument, then `msg/text:code/{syntax}` on top | `hl.py:310-318` |
| Python source line in a traceback | `D + tb/frame/{loc}/code` | `hl.py:1825-1830` |
| Repr leaf value | `msg/text:code/repr` | `string.py:2876-2881` |
| Repr tokens pushed by `ReprContext` | `msg/text:code/repr` under `hl/{tag}:repr` | `string.py:2404-2406` |
| Description node in CLI help, a prompt hint, a widget | applied by the caller, outside this area | `cli.py:352, 3542-3596`, `io.py:1799, 1818`, `widget.py:2083` |

### 4.3 Where the surrounding colour is dropped or overridden

- **Code resets the foreground.** `DefaultTheme` sets `msg/text:code` to `primary_color`, which is `normal`, an explicit foreground (`theme.py:1574, 1558, 1367`). Every highlighter adds `msg/text:code/{syntax}` on top of the colour it is handed (`hl.py:316-318`), and `ReprContext` uses `msg/text:code/repr` as its base (`string.py:2337`). So a highlighted value or code block inside red text keeps the surrounding bold, dim, italic and underline but not the surrounding foreground (verified: `<c dim italic green>%#r</c>` gives dim italic tokens in their own colours; a JSON highlighter given `default_color=FORE_RED + STYLE_DIM` gives dim tokens, none red).
- **`Hr` message.** The message is appended as a nested string (`string.py:4108, 4112`), so it is not drawn in the ruler colour.
- **`Stack`, `Indent`, `Link`, description nodes.** Children are appended as nested strings with no base (`string.py:3505, 3551, 3560, 3625`; `desc.py:339, 400, 461, 512, 542`). Only an enclosing `%s` or `WithBaseColor` gives them a surrounding colour.
- **Line breaks.** `Stack` writes its line break in NONE (`string.py:3503`), `Hr` writes the break between message lines in NONE (`string.py:4099`), and `_apply_format` writes padding in NONE before the base colour is applied (`string.py:1639`).
- **Traceback.** Indentation and text outside a traceback are written in NONE (`hl.py:1798, 1818, 1823, 1839, 1854, 1866, 1875`), so they ignore both `default_color` and `msg/text:code/tb` (verified with an italic `default_color`: frames are italic, indents are not).
- **Doctest output.** Expected-output lines get `default_color` but not `msg/text:code/{syntax}` (`hl.py:1025, 1053, 1073`), unlike the code lines above them.
- **Nested state.** A pushed or nested highlighter state replaces the outer state's base token instead of adding to it (`hl.py:502-508, 731-812`). For example the shell `parameter` state has base `str/esc` and, inside a double-quoted string, is not also `str` (`hl.py:1204-1222`).
- **Nested links and no-wrap regions.** When the parent has an active URL, link markers of an appended string are dropped (`string.py:882-884`); inside a no-wrap region, nested no-wrap markers are dropped (`string.py:878-880`).
- **Indent prefixes.** `indent()` suspends the active link around the prefix (`string.py:1254-1258`), and the wrapper writes the continuation prefix before re-applying the active colour and URL (`string.py:1909-1915`). A prefix given as a plain string is drawn in NONE (`string.py:1848-1851`).
- **No colour support.** `as_code(ColorSupport.NONE)` returns only the strings (`string.py:1097-1098`).
- **Outside this area, noted because it consumes a description node:** the inline help bar converts a node to plain text and recolours it with `menu/text/help_info:help`, with the comment "The node's own colors are too loud for the bar" (`widget.py:1818-1821`).

### 4.4 Where one component chooses different paths by container or content

| Component | Choice | Decided by | Code |
|---|---|---|---|
| Python highlighter | `hl/{token}:py` or `hl/{token}:repr`; `msg/text:code/py` or `msg/text:code/repr` | the `syntax` string the caller passes; `ReprContext` passes `"repr"` | `string.py:2725, 2879`; `hl.py:583-585` |
| Backtick span | `code` or `flag` | regexes on the span's text: starts with `-` and is not a negative number | `string.py:1661-1662, 1756-1759` |
| Traceback frame | `tb/frame/usr/...` or `tb/frame/lib/...` | regexes on the file path (`site-packages`, `lib/python`) | `hl.py:1754-1755, 1791-1796` |
| Ruler | `left_*` and `right_*` keys, or `left_start` + `middle` + `right_end` | whether the message is empty | `string.py:4086-4088, 4111-4113` |
| Any decoration | Unicode or ASCII table | `term.is_unicode` | `string.py:2375` |
| Link | hyperlink escape or ` [url]` text | `term.supports_colors`, CI detection | `string.py:3550` |
| Interpolated value | highlighted repr or plain text | `#` flag; and for `%s`, whether the type defines `__str__` | `string.py:1560, 2635-2636, 2837-2842` |
| Description nodes | always `:sh-usage`, in a prompt, a widget, CLI help or an error | nothing; the context is a literal | `desc.py:76, 83, 262, 289` |
| Overflow marker | no colour of its own; takes the colour of the text it cuts | position in the wrapped line | `string.py:1993, 2003` |

### 4.5 `:context` suffixes read in this area

| Path | Context part | Source of the value |
|---|---|---|
| `hl/{token}:{syntax}` | `{syntax}` | caller of `highlight` (`hl.py:583-585`) |
| `hl/{tag}:repr` | `repr` | literal (`string.py:2405`) |
| `hl/doctest_marker/{kind}:{syntax}` | `{syntax}` | caller of `highlight` (`hl.py:1055, 1059`) |
| `msg/text:code/{syntax}` | `code/{syntax}` | caller of `highlight` (`hl.py:317`) |
| `msg/text:code/repr` | `code/repr` | literal (`string.py:2337`) |
| `msg/decoration:hr/{weight}` | `hr/{weight}` | caller of `Hr` (`string.py:4080`) |
| `hl/punct:sh-usage`, `hl/value:sh-usage`, `hl/metavar:sh-usage` | `sh-usage` | literals (`desc.py:76, 83, 262, 289`) |

`tb/...` paths have no context part (`hl.py:1731-1744, 1770-1771`).

## 5. Oddities

### 5.1 Paths looked up but not defined

Resolutions are against `DefaultTheme` (all verified).

| Path looked up | Lookup site | Resolves to |
|---|---|---|
| `hl/more:repr` | `string.py:2405` via `2817, 2892, 2906, 2921, 2935, 2968, 3018` | NONE: there is no `hl/more` and no `hl` key. The elision `...` is drawn in the repr base colour |
| `hl/param:repr` | `string.py:2405` via `2941, 2974, 3040` | NONE, same reason |
| `hl/space:repr` | `string.py:2405` via `3013` | NONE, same reason |
| `msg/text:code/repr` | `string.py:2337` | `msg/text:code` (`theme.py:1574`) |
| `msg/text:code/{syntax}` for every syntax | `hl.py:317` | `msg/text:code`; no syntax has its own key |
| `msg/decoration:hr/{weight}` | `string.py:4080` | `msg/decoration` (`theme.py:1571`); there is no `msg/decoration:hr` key, although the theme docs list the path (`theme.py:153`) |
| `tb/frame/usr/file` | `hl.py:1731` | NONE |
| `tb/frame/lib/file` | `hl.py:1731` | `tb/frame/lib`, which is `dim` (`theme.py:1705`) |
| `hl/doctest_marker/start:{syntax}` | `hl.py:1055` | `hl/doctest_marker` (`theme.py:1694`) |
| `hl/str/prefix`, `hl/lit/builtin`, `hl/lit/num/dec`, `hl/lit/num/hex`, `hl/lit/num/oct`, `hl/lit/num/bin`, `hl/lit/date`, `hl/type/builtin`, `hl/type/user`, each with `:{syntax}` | `hl.py:585` | the first-segment key: `hl/str`, `hl/lit`, `hl/type` (`theme.py:1680, 1684, 1685`) |
| every `hl/{token}:{syntax}` except two | `hl.py:583, 585` | the context-free key. Only `hl/metavar:sh-usage` and `hl/value:sh-usage` exist with a syntax (`theme.py:1696-1697`), and those two have no context-free key |
| decoration `hr/0/{position}` | `string.py:4124-4174` | `""`. Weight `0` is documented (`string.py:4004`, `theme.py:454-463`) but has no table entries; "no ruler" is the result of the miss plus the `or " "` filler (`string.py:4130, 4150, 4170`). Any unknown weight behaves the same (verified) |

Noticed in passing, outside this area: `parse.py:6082` looks up `hl:repr`, which has no key; `parse.py:6218, 6243, 6254` look up `hl/punct:text` and `hl/error:text`, tokens the `text` highlighter never emits; `theme.py:1725` maps `menu/text/esc` to `white on_magenta`, and `on_magenta` has no key, so it contributes nothing.

### 5.2 Colours that are hard-coded

- `STYLE_INVERSE + FORE_RED` for the "repr failed" text (`string.py:2807`).
- NONE written explicitly: padding (`string.py:1639`), `Stack` line break (`string.py:3503`), `Hr` line break (`string.py:4099`), the end of plain-text code (`hl.py:398`), and traceback indents and outside text (`hl.py:1798, 1818, 1823, 1839, 1854, 1866, 1875`).
- Hyperlink escape sequences are literals in `as_code` (`string.py:1103-1105, 1113`).

### 5.3 Symbols drawn without going through the theme

| Symbol | Where |
|---|---|
| Repr elision `...` | `string.py:2817, 2892, 2906, 2921, 2935, 2968, 3018` |
| Repr punctuation `, `, `: `, `=`, `(`, `)`, `<`, `>`, and the brackets of built-in containers | `string.py:2416, 2911, 2919-2946, 2965-2980, 3010-3046, 3049-3064` |
| Repr line break and two-space indent | `string.py:2388-2390` |
| Repr failure text `Type: message` | `string.py:2808` |
| List separators `, `, `, or `, ` or `, `, and `, ` and ` | `string.py:3233, 3277-3278, 3308-3309` |
| List tails `, +{n} more`, `, or {n} more`, `, and {n} more` | `string.py:3248, 3282, 3313` |
| Link fallback ` [` url `]` | `string.py:3552-3556` |
| Line breaks between stacked or wrapped lines | `string.py:3504, 3683, 3748, 3948, 4100` |
| Default indent of two spaces | `string.py:1219, 3598` |
| Ruler filler fallback (one space) and trailing pad | `string.py:4130, 4150, 4170, 4192, 4216, 4240` |
| Ruler width when the context has none: 80 | `string.py:4078` |
| Width-spec padding (space) | `string.py:1577, 1637-1648` |
| Plural suffix `s`; ordinal suffixes `st`, `nd`, `rd`, `th` | `string.py:4330, 4367-4370` |
| Doctest markers `>>>`, `...` | `hl.py:1056, 1060` |
| Traceback words `File `, `, line `, `, in ` (re-emitted, not copied from the input) | `hl.py:1801, 1805, 1811` |
| Choice `{`, `\|`, `}`; list `[`, `...]`; optional `[`, `]` | `desc.py:335-341, 401-403, 541-543` |
| List delimiter fallback: one space | `desc.py:402` |
| Ellipsis fallback `…` when the theme has no `overflow` decoration | `desc.py:573` |
| Listing bullets `- ` | `desc.py:355, 359` |
| Listing notes `space-separated`, `comma-separated`, `separated by "x"`, `, each ` | `desc.py:415, 583-588` |

### 5.4 One visual thing styled through more than one path

- **"Something was left out."** Five spellings and four colours: `Wrap` and `Hr` use decoration `overflow` in the colour of the cut text (`string.py:3932, 4092, 1993`); `desc.Ellipsis` uses decoration `overflow` with a `…` fallback in `hl/punct:sh-usage` (`desc.py:573`); repr uses the literal `...` in `hl/more:repr` (`string.py:2817`); `desc.List` uses the literal `...]` in `hl/punct:sh-usage` (`desc.py:403`); joined lists use the words `, +N more` in no colour (`string.py:3248`). The fallbacks also differ: with an empty theme, `Ellipsis` prints `…` while `Wrap` and `Hr` get `""` (verified with `ReprContext.make_dummy()`).
- **Inline code.** A backtick span uses the top-level `code` (`string.py:1759`), joined-list elements default to `code` (`string.py:3237`), and highlighted code uses `msg/text:code/{syntax}` (`hl.py:317`). `cli.py:1163, 1242, 1248, 1449` combine both by putting `code` under `ctx.hl(...)` output.
- **CLI flags.** A flag-looking backtick span uses the top-level `flag` (`string.py:1757`); the `sh` and `sh-usage` highlighters use `hl/flag:{syntax}` (`hl.py:1162, 1287, 1291`), which the theme aliases to `flag` (`theme.py:1689`).
- **Class names in a repr.** A name pushed by `ReprContext` is `hl/type:repr` (`string.py:2889, 2964, 3011`); the same kind of name inside a value that goes through `_print_plain` is tokenised by the Python highlighter as `hl/type/user:repr` or `hl/type/builtin:repr` (`hl.py:896, 900`).
- **Python code.** The same highlighter object yields `:py` paths for code and `:repr` paths for values, and `get_highlighter("repr")` reports the canonical name `py` (`hl.py:1078-1081`), so `Hl(x, syntax="repr")` reads `:py` paths while `ReprContext` reads `:repr` paths (`string.py:2336, 2725`; verified).
- **`sh-usage` tokens.** The highlighter emits `kwd`, `prog`, `str`, `comment`, `flag`, `metavar`, `punct` (`hl.py:1258-1311`). `desc.py` adds `value` by hand (`desc.py:83, 289`), and code outside this area builds the same tokens by hand from the same path strings: `cli.py` (62 path occurrences on 41 lines), `app.py:1716, 1719`, `parse.py:6214-6215, 6231, 6250-6251` (which also adds `error`). `value` and `error` are never emitted by the `sh-usage` highlighter.
- **Text between tokens versus text outside code.** In a traceback, frame text is `D + ...` while indents and outside text are NONE (5.2); in a doctest, output lines skip `msg/text:code/{syntax}` (`hl.py:1053`).

### 5.5 Other surprises

- **The documented context name is not the one looked up.** The theme docs give `hl/str/esc:python` as the example path (`theme.py:872`), but the canonical name of that syntax is `py` (`hl.py:1079`). A theme key `hl/str/esc:python` has no effect, while `hl/kwd:py` works (verified with a subclass of `DefaultTheme`).
- **Multiline repr without highlighting changes colour after the first line.** `_flush_line` sets the active colour to `msg/text:code/repr` before each line break (`string.py:2387`), and with highlighting off nothing sets it back (`string.py:2403`). In `<c red>%+r</c>` the opening bracket is red and everything after the first line break has the normal foreground (verified).
- **`mappingproxy` cannot be printed.** Its entry in `_CONTAINERS` is a one-argument lambda that returns a lambda (`string.py:3061-3063`), and the dispatcher calls it with two arguments (`string.py:2859`). The result is the hard-coded red error text `TypeError: <lambda>() takes 1 positional argument but 2 were given` (verified).
- **Angular rich repr loses the separator.** `_print_rich_repr` ends each item with `""` when `angular` is set (`string.py:3043`), giving `<A x=12>` for two items (verified); `repr_from_rich` uses a space for the same case (`string.py:541-542`).
- **A plain string is not a message.** `ctx.str("…")` prints a `str` as is (`string.py:2837-2839`), so tags and backticks inside a string passed to `Stack`, `Hr`, `Indent`, `Wrap`, `Link` or as a `%s` argument are shown literally (verified). Only `colorize` and `Format` parse markup.
- **Tags cannot carry a hex colour.** `Theme.get_color` accepts `#rrggbb` (`theme.py:1206`), but the tag pattern `[a-z0-9 _/@:-]+` excludes `#` and upper case (`string.py:1654`); `<c #ff0000>` is printed literally (verified). Hex colours do work through `default_color=`, `color=` and `base_color=` strings.
- **An unknown tag name is silent.** It resolves to NONE, still pushes a stack level, and gives no warning (`string.py:1746-1749`, `theme.py:1224-1235`; verified).
- **Backtick spans cannot cross a line.** The pattern is compiled without `DOTALL` (`string.py:1657-1659`), so the two `code.replace("\n", " ")` calls never find a newline (`string.py:1751, 1790`; verified).
- **`colorize` documents a parameter it does not have.** The docstring signature lists `parse_cli_flags_in_backticks` (`string.py:1672-1673`); the real signature does not (`string.py:1665-1671`). Flag detection in backticks is always on.
- **Joined-list docs disagree with the code.** The documented default tail is `"+{n} more"` (`string.py:3392, 3430`), the real one is `", +{n} more"` (`string.py:3248`); `JoinRepr` says the tail is `%`-formatted (`string.py:3428`), the code calls `str.format` (`string.py:3355`).
- **The overflow marker is assumed to be one column wide.** `_add_ellipsis` adds 1 to the line width whatever the marker is and replaces exactly one character (`string.py:1991-1994, 2003`).
- **`Wrap.__rich_repr__` omits `overflow`** (`string.py:3904-3912`).
- **`ReprContext` reads its base colour once**, at construction (`string.py:2337`); `_HighlightContext` and the theme each cache per path (`hl.py:574-587`, `theme.py:1196-1222`).
- **A redundant conversion.** `_percent_format_repl` calls `ctx.to_color` on a value `_unwrap_base_color` already resolved (`string.py:1485, 1494`).
- **Tracebacks treat following text as the message.** After an exception line, every non-empty line with the same indent keeps `tb/message` until a blank line (`hl.py:1836-1843`; verified with a line of plain text after `ValueError: bad`).
- **The traceback label colour has no key.** The words `File`, `line`, `in` read `tb/frame/{loc}/file` (`hl.py:1731`); the theme documents and defines only the three sub-paths (`theme.py:227-229, 1700-1702`).
- **No table support exists.** `TableJunction` and both symbol tables (`theme.py:1957-2045`) are unreachable from any code under `yuio/`.

## 6. Full inventory

One row per lookup site. Kinds: **colour** (a path or colour is resolved through the theme), **decoration** (a decoration key is read), **base passed** (a resolved colour is handed to something drawn inside), **hard-coded** (a colour written without a lookup), **delegator** (forwards a caller's value to the theme), **syntax passed** (a syntax name that becomes a path context is handed on).

### 6.1 `yuio/string.py`

| Site and function | Kind | Path, verbatim | Values of dynamic parts | What is drawn | Drawn inside |
|---|---|---|---|---|---|
| `string.py:1027-1039` `ColorizedString.with_base_color` | base passed | none; computes `base_color + part` for every colour | `base_color`: resolved `Color` from the callers in 3.3 | every part of the string | whatever the caller embeds it in |
| `string.py:1411-1417` `_percent_format` | base passed | none; `last_color = res.active_color` | colour active in the message at the `%` spec | the interpolated value | message string |
| `string.py:1485` `_percent_format_repl` | colour | `{added_color}` (already a `Color`) | combined colour of the `WithBaseColor` wrappers around the argument | value of a `%d`-style conversion | message string |
| `string.py:1486` `_percent_format_repl` | base passed | none; `base_color + added_color` | as above | value of a `%d`-style conversion | message string |
| `string.py:1494` `_unwrap_base_color` | colour | `{base_color}` | the `base_color` given to each `WithBaseColor` wrapper: path string or `Color` (3.2) | nothing itself; feeds the row above | message string |
| `string.py:1579` `_percent_format_repl_str` | base passed | none | colour active at the spec | value of `%s`, `%r`, `%a`, including its padding | message string |
| `string.py:1639` `_apply_format` | hard-coded | NONE | — | padding and fill characters | interpolated value |
| `string.py:1712` `colorize` | colour | `{default_color}` | path string or `Color` from the callers in 3.1; default NONE | the whole message | wherever the caller prints it |
| `string.py:1736` `colorize.append_to_res` | base passed | none; `res.active_color` | colour active at the t-string field | value of a t-string field | message string |
| `string.py:1747` `colorize` | colour | `{name}` | any tag body matching `[a-z0-9 _/@:-]+`; may hold several space-separated paths | text of a `<c ...>` span | message string, under the enclosing tag |
| `string.py:1757` `colorize` | colour | `flag` | — | backtick span whose text looks like a CLI flag | message string, under the enclosing tag |
| `string.py:1759` `colorize` | colour | `code` | — | any other backtick span | message string, under the enclosing tag |
| `string.py:2337` `ReprContext.__init__` | colour | `msg/text:code/repr` | — | base of every highlighted repr token; line breaks in multiline repr | repr rendering |
| `string.py:2357` `ReprContext.get_color` | delegator | `{paths}` | callers: 3.11 and rows of this table | — | — |
| `string.py:2367` `ReprContext.to_color` | delegator | `{color_or_path}` | callers: 3.11 and rows of this table | — | — |
| `string.py:2375` `ReprContext.get_msg_decoration` | delegator | `{name}`; table chosen by `term.is_unicode` | callers: 3.11 and rows of this table | — | — |
| `string.py:2387` `ReprContext._flush_line` | base passed | none; writes the stored `msg/text:code/repr` | — | line break and indent | multiline repr |
| `string.py:2405` `ReprContext._push_color` | colour | `hl/{tag}:repr` | `type` (2889, 2903, 2918, 2932, 2964, 3011); `punct` (2379, 2890, 2899, 2904, 2911, 2915, 2919, 2929, 2933, 2942, 2946, 2965, 2975, 2980, 3010, 3015, 3041, 3046); `param` (2941, 2974, 3040); `more` (2817, 2892, 2906, 2921, 2935, 2968, 3018); `space` (3013) | class names, punctuation, field names, elision, angular-repr space | highlighted repr |
| `string.py:2724-2726` `ReprContext.hl` | syntax passed, base passed | syntax `"repr"`; `default_color` = stored `msg/text:code/repr` | — | text the caller already has (a type repr, a default value) | `TypeRepr` (`string.py:3223`); CLI defaults (`cli.py:1163, 1242, 1248, 1449`) |
| `string.py:2807` `ReprContext._print` | hard-coded | `STYLE_INVERSE + FORE_RED` | — | "repr failed" text | wherever the repr was requested |
| `string.py:2876-2881` `ReprContext._print_plain` | syntax passed, base passed | syntax `"repr"`; `default_color` = stored `msg/text:code/repr` | — | text of a leaf value | highlighted repr |
| `string.py:3329` `_JoinBase._render` | colour | `{self._color}` | caller's `color`: 3.4; default `code` | list element | joined list |
| `string.py:3336, 3338, 3340, 3362` `_JoinBase._render` | base passed | none | the colour from the row above | list element | joined list |
| `string.py:3503` `Stack.__colorized_str__` | hard-coded | NONE | — | line break | stack |
| `string.py:3822-3830` `Hl.__colorized_str__` | syntax passed | canonical name of `{self._syntax}`; no `default_color` | caller's `syntax`: 3.6 | code block | wherever the `Hl` is printed |
| `string.py:3932` `Wrap.__colorized_str__` | decoration | `overflow` | — | marker at the end of a cut line | wrapped text |
| `string.py:3990` `WithBaseColor.__colorized_str__` | colour, base passed | `{self._base_color}` | caller's `base_color`: 3.2 | the wrapped child | wherever the wrapper is printed |
| `string.py:4080` `Hr.__colorized_str__` | colour | `msg/decoration:hr/{self._weight}` | caller's `weight`, `int` or `str`; default `1`; only caller passes its own caller's value (`io.py:3099-3101`) | ruler segments | ruler |
| `string.py:4092` `Hr.__colorized_str__` | decoration | `overflow` | — | marker at the end of a cut message | ruler message |
| `string.py:4099` `Hr.__colorized_str__` | hard-coded | NONE | — | line break between message lines | ruler |
| `string.py:4124` `Hr._make_left` | decoration | `hr/{weight}/left_start` | `weight` as above; skipped when the caller passed `left_start` | first glyph left of the message | ruler |
| `string.py:4129` `Hr._make_left` | decoration | `hr/{weight}/left_middle` | as above; `left_middle` override | repeated filler left of the message | ruler |
| `string.py:4134` `Hr._make_left` | decoration | `hr/{weight}/left_end` | as above; `left_end` override | glyph next to the message, left | ruler |
| `string.py:4144` `Hr._make_right` | decoration | `hr/{weight}/right_start` | as above; `right_start` override | glyph next to the message, right | ruler |
| `string.py:4149` `Hr._make_right` | decoration | `hr/{weight}/right_middle` | as above; `right_middle` override | repeated filler right of the message | ruler |
| `string.py:4154` `Hr._make_right` | decoration | `hr/{weight}/right_end` | as above; `right_end` override | last glyph right of the message | ruler |
| `string.py:4164` `Hr._make_whole` | decoration | `hr/{weight}/left_start` | as above; `left_start` override | first glyph of a ruler with no message | ruler |
| `string.py:4169` `Hr._make_whole` | decoration | `hr/{weight}/middle` | as above; `middle` override | repeated filler of a ruler with no message | ruler |
| `string.py:4174` `Hr._make_whole` | decoration | `hr/{weight}/right_end` | as above; `right_end` override | last glyph of a ruler with no message | ruler |

Helpers in `string.py` with no lookup of their own: `Format` (`3135`), `Repr` (`3178`), `TypeRepr` (`3217`, through `ReprContext.hl`), `Link` (`3548`), `Indent` (`3610`), `Md` (`3667`), `Rst` (`3730`), `Plural` (`4343`), `Ordinal` (`4351`), `_TextWrapper` (`1865-2217`), `ColorizedString.wrap`, `.indent`, `.splitlines`.

### 6.2 `yuio/hl.py`

| Site and function | Kind | Path, verbatim | Values of dynamic parts | What is drawn | Drawn inside |
|---|---|---|---|---|---|
| `hl.py:316` `SyntaxHighlighter._get_default_color` | colour | `{default_color}` | path string, `Color` or `None` from the callers in 3.6 | code text between tokens, and the base of every token | code block |
| `hl.py:317` `SyntaxHighlighter._get_default_color` | colour | `msg/text:code/{syntax}` | canonical names `text`, `py`, `sh`, `sh-usage`, `diff`, `json`, `yaml`, `toml`, `tb`; the literal `repr`; any registered or unknown name; `""` from `md.py:487` | same | code block |
| `hl.py:395-399` `_DummySyntaxHighlighter.highlight` | base passed, hard-coded | result of the two rows above, then a trailing NONE | — | the whole text | `text` or unknown-syntax code block |
| `hl.py:583` `_HighlightContext.color` | colour | `hl/{base}:{self.syntax}` | `base`: `str`, `str/esc`, `key` in the built-ins (2.2); `syntax` as above | every token of, and the text inside, a state with a base token | code block |
| `hl.py:585` `_HighlightContext.color` | colour | `hl/{token}:{self.syntax}` | `token`: the lists in 2.2 | one token | code block |
| `hl.py:719-721` `ReSyntaxHighlighter.highlight` | base passed | result of `_get_default_color` | — | root colour of the code | code block |
| `hl.py:1021-1023` `_PyHighlighter.highlight` | syntax passed, base passed | forwards `syntax` and `default_color` | — | Python code | code block, repr value, traceback frame |
| `hl.py:1025` `_PyHighlighter.highlight` | colour | `{default_color}` | as for `hl.py:316` | doctest output lines; base of the markers | doctest block |
| `hl.py:1055` `_PyHighlighter.highlight` | colour | `hl/doctest_marker/start:{syntax}` | `py`, or `repr` when called by `ReprContext` | `>>>` | doctest block |
| `hl.py:1059` `_PyHighlighter.highlight` | colour | `hl/doctest_marker/continue:{syntax}` | as above | `...` | doctest block |
| `hl.py:1066-1071` `_PyHighlighter.highlight` | syntax passed, base passed | forwards `syntax`; `default_color` = resolved colour of `hl.py:1025` | — | doctest code lines | doctest block |
| `hl.py:1562-1564` `_YamlHighlighter.highlight` | base passed | result of `_get_default_color` | — | root colour of the code | YAML code block |
| `hl.py:1580, 1594` `_YamlHighlighter.highlight` | colour | `hl/{token}:{syntax}` with `token = "str"`, through `ctx.append(None, "str", ...)` | — | body of a block scalar | YAML code block |
| `hl.py:1731` `_StackColors.__init__` | colour | `tb/frame/{tag}/file` | `usr`, `lib` (`hl.py:1773-1774`) | `File `, `, line `, `, in `, line end | traceback frame |
| `hl.py:1732-1734` `_StackColors.__init__` | colour | `tb/frame/{tag}/file/path` | `usr`, `lib` | quoted file path | traceback frame |
| `hl.py:1735-1737` `_StackColors.__init__` | colour | `tb/frame/{tag}/file/line` | `usr`, `lib` | line number | traceback frame |
| `hl.py:1738-1740` `_StackColors.__init__` | colour | `tb/frame/{tag}/file/module` | `usr`, `lib` | function name | traceback frame |
| `hl.py:1741` `_StackColors.__init__` | colour | `tb/frame/{tag}/code` | `usr`, `lib` | base of the source line | traceback frame |
| `hl.py:1742-1744` `_StackColors.__init__` | colour | `tb/frame/{tag}/highlight` | `usr`, `lib` | caret line | traceback frame |
| `hl.py:1766` `_TbHighlighter.highlight` | colour | `{default_color}` then `msg/text:code/{syntax}`, through `_get_default_color` | `syntax` is `tb` for every caller in `yuio/` | base `D` of every traceback colour | traceback |
| `hl.py:1768` `_TbHighlighter.highlight` | syntax passed | `get_highlighter("py")` | — | — | traceback frame |
| `hl.py:1770` `_TbHighlighter.highlight` | colour | `tb/heading` | — | `Traceback (most recent call last):` line | traceback |
| `hl.py:1771` `_TbHighlighter.highlight` | colour | `tb/message` | — | exception type and message lines | traceback |
| `hl.py:1798, 1818, 1823, 1839, 1854, 1866, 1875` `_TbHighlighter.highlight` | hard-coded | NONE | — | indentation; text outside a traceback | traceback |
| `hl.py:1825-1830` `_TbHighlighter.highlight` | syntax passed, base passed | syntax `py`; `default_color` = `D + tb/frame/{tag}/code` | — | source line | traceback frame |

Token-name literals, which are path segments rather than lookups: 213 slots in the rule tables of the seven regexp highlighters (84 `py`, 40 `sh`, 11 `sh-usage`, 3 `diff`, 6 `json`, 47 `yaml`, 22 `toml`), plus 11 `base_color=` arguments on built-in states (`hl.py:832, 955, 999, 1211, 1220, 1252, 1362, 1537, 1546, 1707, 1719`), forwarded at `hl.py:681` and `hl.py:727`. Line numbers per token are in 2.2.

### 6.3 `yuio/desc.py`

| Site and function | Kind | Path, verbatim | Values of dynamic parts | What is drawn | Drawn inside |
|---|---|---|---|---|---|
| `desc.py:76` `_append_punct` | colour | `hl/punct:sh-usage` | — | `{`, `\|`, `}` (335, 338, 341); `[`, `...]` (401, 403); `[`, `]` (541, 543); ellipsis glyph (573) | `Choice`, `List`, `Optional`, `Ellipsis` |
| `desc.py:83` `_append_value` | colour | `hl/value:sh-usage` | — | list delimiter (402); tuple delimiter (460) | `List`, `Tuple` |
| `desc.py:93` `_append_token` | colour | `{color}` | `hl/metavar:sh-usage` (262); `hl/value:sh-usage` (289) | placeholder text; literal text; both no-wrap | `Metavar`, `Text` |
| `desc.py:573` `Ellipsis.__colorized_str__` | decoration | `overflow` | — | ellipsis glyph, with `…` as fallback | `Ellipsis`, itself placed by `truncate` in `Choice` (366, 373-374), `Tuple` (477, 487-488), `Concat` (521), `Metavar` (269), `Text` (293) |

Nodes with no lookup of their own: `Concat` (`desc.py:507-513`), `Tuple` apart from its delimiter (`desc.py:454-462`), `Listing` (`desc.py:99-118`), and the listing body built at `desc.py:353-360`.

## 7. Coverage

### 7.1 Searches run

| Search | Scope | Result |
|---|---|---|
| The floor grep `get_color\|get_msg_decoration\|check_color\|set_color\(\|to_color\(\|color_path\|with_base_color\|base_color` | the three files | 64 lines in `string.py`, 50 in `hl.py`, 4 in `desc.py`; reproduced |
| Full read of the three files | `string.py` 4372 lines, `hl.py` 1900, `desc.py` 598 | every function read |
| AST scan of calls by name | all `.py` under `yuio/` except `_dist` | `get_color` 98, `get_msg_decoration` 59, `to_color` 12, `append_color` 90, `with_base_color` 27, `WithBaseColor` 7, `colorize` 12, `highlight` 10, `get_highlighter` 7, `register_highlighter` 9, `Hl` 2, `hl` 6, `Hr` 1, `Or` 13, `JoinStr` 3, `JoinRepr` 1, `or_` 1, `Wrap` 1, `Indent` 13, `.indent` 6, `.wrap` 15 (one of them a parser method), `percent_format` 6, `Stack` 5, `Md` 1, `Rst` 1, `Plural` 1, `TypeRepr` 2, `ReprContext` 4, `make_dummy` 3, `State` 13, `ReSyntaxHighlighter` 7, `ColorizedString` 86, `_ColorizedString` 25, `_append_punct` 8, `_append_value` 2, `_append_token` 2 |
| AST scan of path-shaped string constants and f-strings | the three files, docstrings excluded | `string.py`: `code`, `flag`, `overflow`, `msg/text:code/repr`, `hl/{tag}:repr`, `msg/decoration:hr/{weight}`, seven `hr/{weight}/...` keys. `hl.py`: `msg/text:code/{syntax}`, `hl/{base}:{syntax}`, `hl/{token}:{syntax}`, two `hl/doctest_marker/...`, six `tb/frame/{tag}/...`, `tb/heading`, `tb/message`, and the token names. `desc.py`: three `hl/...:sh-usage` paths and `overflow`. Nothing outside the inventory |
| AST scan of `<c ...>` tag bodies and backtick spans in string constants | all `.py` under `yuio/` | 6 distinct tag bodies, 87 occurrences; 109 constants with a backtick span (3.12) |
| Grep for `Color.NONE`, `Color.STYLE_*`, `Color.FORE_*`, `Color.BACK_*` | the three files | 12 code sites that write a colour directly (5.2); the rest are comparisons, defaults and docstrings |
| Grep for `hl/`, `sh-usage`, `msg/text:code`, `"tb/` | `yuio/` outside `hl.py` and `theme.py` | 41 lines in `cli.py`, 12 in `parse.py`, 4 in `desc.py`, 2 in `app.py`, 2 in `string.py` |
| Grep for `default_color`, `overflow=`, `highlighted=`, `multiline=`, `_isolate_colors`, `Esc(`, `Link(`, `TableJunction`, `_TABLE_SYMBOLS` | `yuio/` | `overflow=` has no caller outside `string.py`; `Link(` has no caller in `yuio/`; `_isolate_colors=False` has one (`widget.py:911`); the table symbols have none |
| Token walk over the compiled rule tables at run time | the seven regexp highlighters | 213 token slots; the per-syntax token sets in 2.2 |
| Probes against `DefaultTheme` | 4 scripts | every path in sections 1 and 5 resolved; every "(verified)" claim |

### 7.2 Reconciling the floor

**`string.py`, 64 lines.**

| Lines | Count | Where they are in this audit |
|---|---|---|
| 55, 57 | 2 | docstring example; not lookups |
| 996, 1000, 1002, 1015, 1027, 1034, 1037, 1039 | 8 | `with_base_color` definition, docstring and body: one inventory row |
| 1442, 1451, 1458, 1468, 1478, 1485, 1486 | 7 | `_percent_format_repl`: two rows (1485, 1486); the rest pass the value along |
| 1490, 1493, 1494, 1496, 1498 | 5 | `_unwrap_base_color`: one row (1494) |
| 1506, 1579 | 2 | `_percent_format_repl_str`: one row (1579) |
| 1712, 1736, 1747, 1757, 1759 | 5 | `colorize`: five rows |
| 2337, 2351, 2357, 2359, 2367, 2369, 2375, 2387, 2405, 2725, 2880 | 11 | `ReprContext`: 2337, three delegators (2357, 2367, 2375; 2351, 2359, 2369 are their `def` lines), 2387, 2405, and the two highlighter calls |
| 3329, 3336, 3338, 3340, 3362 | 5 | `_JoinBase._render`: two rows |
| 3932 | 1 | `Wrap`: one row |
| 3962, 3966, 3970, 3980, 3983, 3987, 3990 | 7 | `WithBaseColor`: three docstring lines, parameter, attribute, repr, and one row (3990) |
| 4080, 4092, 4124, 4129, 4134, 4144, 4149, 4154, 4164, 4169, 4174 | 11 | `Hr`: eleven rows |

Found beyond the floor in `string.py`:

- the base colour taken from the message's active colour (`1411-1417`), which has no keyword the grep could match;
- hard-coded colours at `1639`, `2807`, `3503`, `4099`;
- the `Hl` → highlighter call (`3822-3830`) and `get_highlighter("repr")` (`2336`);
- 35 `_push_token` / `_push_color` call sites whose literal tag is the `{tag}` of `hl/{tag}:repr` (6 `type`, 18 `punct`, 3 `param`, 7 `more`, 1 `space`);
- the `"code"` defaults of the three joined-list signatures (`3237, 3261, 3292`).

**`hl.py`, 50 lines.**

| Lines | Count | Where they are in this audit |
|---|---|---|
| 135, 200, 664, 665 | 4 | docstrings |
| 316 | 1 | `_get_default_color`: two rows (the statement spans 316-318) |
| 502 | 1 | `State.base_color` field (2.1, axis 3) |
| 583, 585 | 2 | `_HighlightContext.color`: two rows |
| 600, 603, 618, 678, 681, 683, 684, 727, 739, 743, 764, 773, 777, 780, 790, 792, 794, 796, 804, 808 | 20 | plumbing that carries the state's base token to `color()`; no lookup |
| 832, 955, 999, 1211, 1220, 1252, 1362, 1537, 1546, 1707, 1719 | 11 | `base_color=` on built-in states (2.2) |
| 1025, 1055, 1059 | 3 | `_PyHighlighter`: three rows |
| 1731, 1732, 1735, 1738, 1741, 1742 | 6 | `_StackColors`: six rows |
| 1770, 1771 | 2 | traceback heading and message: two rows |

Found beyond the floor in `hl.py`:

- four `_get_default_color` calls (`396, 720, 1563, 1766`) and three `default_color=` forwards (`1022, 1070, 1829`), which the grep misses because `default_color` is not `base_color`;
- `get_highlighter("py")` inside the traceback highlighter (`1768`);
- the YAML block-scalar token written by hand (`1580, 1594`);
- eight hard-coded NONE sites (`398, 1798, 1818, 1823, 1839, 1854, 1866, 1875`);
- the 213 token-name slots, which are path segments.

**`desc.py`, 4 lines.** `76`, `83`, `93`, `573` are the four inventory rows. Beyond the floor: the two path literals passed to `_append_token` (`262, 289`) and the ten call sites of `_append_punct` and `_append_value` (`335, 338, 341, 401, 402, 403, 460, 541, 543, 573`).

### 7.3 Not covered

- Message strings in other modules were not read for meaning; 3.12 records only their tag bodies and counts backtick spans.
- Call sites on `Theme` and `widget.RenderContext` objects outside this area are counted in 3.11 but not listed.
- `yuio/ext/sphinx/` was scanned by the AST pass (one `ReprContext.make_dummy()` call, `ext/sphinx/autodoc.py:470`) but not read.
- Resolutions were checked against `DefaultTheme` only, without a terminal palette, so `for_term` adjustments (`theme.py:1825-1876`) were not exercised; none of them touches a path read in this area.
