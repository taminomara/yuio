# Style-path audit: `cli.py`, `app.py`, `parse.py`, `doc.py`, `md.py`, `rst.py`

Read-only inventory of what these six files draw today and which theme paths they read.
Every claim carries a `file:line`. Paths are quoted verbatim; `{name}` marks a part built at run time.
"Defined" means the exact key exists in `BaseTheme.colors` (`yuio/theme.py:1336`) or `DefaultTheme.colors` (`yuio/theme.py:1550`), or in the decoration tables (`yuio/theme.py:1391`, `yuio/theme.py:1470`). I checked definitions by loading `DefaultTheme` and testing each key.

Lookup rules that matter for reading this file (`yuio/theme.py:1184-1256`):

- A colour string is split on whitespace; each path is looked up and the results are merged left to right with `|` (`yuio/theme.py:1190-1193`).
- A path is `loc:ctx`. Both halves are `/`-separated. Lookup walks `loc` as far as it exists, and at every node on the way walks `ctx` as far as it exists, merging every colour it passes (`yuio/theme.py:1224-1246`). So an undefined path silently inherits from its defined prefixes, and a path with no defined prefix yields `Color.NONE`.
- A decoration lookup is an exact dictionary `get` with `""` as the fallback; there is no prefix fallback (`yuio/theme.py:1071-1081`).
- `ReprContext.get_color`, `to_color` and `get_msg_decoration` forward to the theme; the decoration table is chosen by `term.is_unicode` (`yuio/string.py:2351-2375`).

Short names used below:

- **SHU** is `msg/text:code/sh-usage`. It is not defined; it resolves through `msg/text:code` (`yuio/theme.py:1574`).
- **doc formatter** is `yuio.doc.Formatter` (`yuio/doc.py:185`). **CLI formatter** is its subclass `yuio.cli._CliFormatter` (`yuio/cli.py:3333`).
- **colour stack** is `Formatter._colors`, pushed by `_with_color` (`yuio/doc.py:242-251`).

---

## 1. Things drawn

Four top-level things are drawn from this area: the help screen, a command-line error, a parsing error, and a rendered document. Three smaller outputs follow them. Sub-trees that appear in several containers are defined once (1.E, 1.F, 1.G) and referenced from each container.

### 1.A Help screen

Built by `_HelpFormatter.add_command` (`yuio/cli.py:3135-3146`), rendered by the CLI formatter (`yuio/cli.py:3151-3162`), printed with `yuio.io.stdout.raw(formatter, add_newline=True)` (`yuio/cli.py:2276`). No tag is passed, so nothing sits underneath the screen.

```
Help screen                                              [no base colour]
├─ Usage line  (_Usage → _format_Usage, cli.py:3393-3424)
│   ├─ "Usage:" prefix                                   [msg/text:heading/section]  cli.py:3395-3397
│   ├─ one space after the prefix                        [SHU]                       cli.py:3398-3399
│   └─ usage body, one of:
│       ├─ custom usage text (Command.usage), highlighted by the "sh-usage" highlighter,
│       │  then %(prog)s substituted                     [hl.py builds: SHU + hl/{token}:sh-usage]  cli.py:3405-3414
│       └─ built usage (_build_usage, cli.py:3426-3554)
│           ├─ program name and subcommand path          [SHU | hl/prog:sh-usage]    cli.py:3462-3463
│           ├─ "<options>" stand-in for collapsed flags  [SHU | hl/flag:sh-usage]    cli.py:3468-3469
│           ├─ mutually exclusive group
│           │   ├─ "(" ")" when required, "[" "]" otherwise, "|" between  [SHU | hl/punct:sh-usage]  cli.py:3479-3488
│           │   └─ option signature (1.F) per member, re-based on SHU     cli.py:3485-3486
│           ├─ merged short flags "[-abc]"
│           │   ├─ "[" and "]"                           [SHU | hl/punct:sh-usage]   cli.py:3499-3500, 3509-3510, 3525-3526
│           │   └─ "-" and the letters                   [SHU | hl/flag:sh-usage]    cli.py:3501-3505
│           ├─ single flag
│           │   ├─ "[" and "]" when not required         [SHU | hl/punct:sh-usage]   cli.py:3516-3522
│           │   └─ option signature (1.F), re-based on SHU                 cli.py:3519
│           ├─ positional: option signature (1.F), re-based on SHU         cli.py:3529-3534
│           ├─ subcommand slot
│           │   ├─ "[" and "]" when optional             [SHU | hl/punct:sh-usage]   cli.py:3538-3552
│           │   ├─ subcommand metavar (drawn by desc.py), re-based on SHU  cli.py:3541-3545
│           │   └─ "..."                                 [SHU | hl/metavar:sh-usage] cli.py:3548-3549
│           └─ spaces between parts                      [SHU]                       cli.py:3466-3467, 3477-3478, 3513-3514, 3530-3531, 3546-3547
├─ Command description  (Command.desc parsed by the doc parser, cli.py:3139-3140)
│   └─ document blocks (1.E) drawn at the top level of the screen; headings use the section style (1.A "Section heading")
├─ Section, one per help group  (cli.py:3169-3197 positionals, 3199-3223 subcommands, 3225-3296 flags)
│   ├─ Section heading  (Heading level=1; ":" appended when the title ends in a letter or digit, cli.py:3366-3371)
│   │                                                    [decoration heading/section; msg/decoration:heading/section; msg/text:heading/section]  cli.py:3373-3378
│   │   └─ inline content of the title (1.G), parsed with parse_paragraph   cli.py:3186, 3212, 3255
│   ├─ two-space indent for everything until the next level-1 heading  [no colour]  cli.py:3380-3381
│   ├─ Group help  (NoHeadings around the parsed HelpGroup.help, cli.py:3190-3192, 3215-3217, 3283-3285)
│   │   └─ document blocks (1.E); a heading here is drawn as a paragraph  [msg/text:paragraph]  doc.py:516-522, cli.py:3361-3364
│   ├─ Row group  (_HelpArgGroup: no blank lines between rows, headings off, cli.py:3674-3679)
│   │   ├─ Positional row  (_HelpArg, cli.py:3593-3611)
│   │   │   ├─ lead: first metavar (drawn by desc.py), re-based on SHU      cli.py:3594-3596
│   │   │   ├─ padding to the description column         [SHU]              cli.py:3681-3683
│   │   │   └─ option help (1.A "Option help")
│   │   ├─ Flag row  (_HelpOpt, cli.py:3556-3591)
│   │   │   ├─ lead
│   │   │   │   ├─ short flag                            [SHU | hl/flag:sh-usage]   cli.py:3559-3560
│   │   │   │   ├─ four spaces when there is no short flag  [SHU]                   cli.py:3563-3564
│   │   │   │   ├─ ", " between flags                    [SHU | hl/punct:sh-usage]  cli.py:3568-3569
│   │   │   │   ├─ long flags                            [SHU | hl/flag:sh-usage]   cli.py:3570-3571
│   │   │   │   └─ metavar part (1.F), re-based on SHU                     cli.py:3574-3576
│   │   │   ├─ padding to the description column         [SHU]              cli.py:3681-3683
│   │   │   └─ option help (1.A "Option help")
│   │   ├─ Subcommand row  (_HelpSubCommand, cli.py:3613-3637)
│   │   │   ├─ names                                     [SHU | hl/flag:sh-usage]   cli.py:3620-3621
│   │   │   ├─ ", " between names                        [SHU | hl/punct:sh-usage]  cli.py:3618-3619
│   │   │   └─ subcommand help: document blocks (1.E), headings off         cli.py:3636-3637
│   │   └─ Inherited-options note "+N global option(s), --help=all to show"  [secondary_color]  cli.py:3667-3672
│   └─ Collapsed group row  (_CollapsedOpt, cli.py:3639-3665; replaces the row group when HelpGroup.collapse is set, cli.py:3259-3280)
│       ├─ flag prefix such as "--foo-*"                 [SHU | hl/flag:sh-usage]   cli.py:3650-3651
│       └─ group help: document blocks (1.E), headings off, no blank lines  cli.py:3660-3665
├─ Option help  (defined once here; it sits under every positional row and flag row above, and under the "Help:" note in 1.B; _parse_option_help, cli.py:3789-3801)
│   ├─ document blocks (1.E) from Option.help; headings off; text colour stack is empty
│   └─ Help tail  (Raw node, cli.py:3798-3799; built by Option.format_help_tail, cli.py:1071-1112)
│       ├─ labels "Alias: " / "Aliases: ", ", ", "; ", "Default: ", "."   [msg/text:help/tail msg/text:code/sh-usage]  cli.py:1087-1110
│       ├─ alias flag                                    [hl/flag:sh-usage, re-based on the tail colour]  cli.py:1136-1144, 1100
│       ├─ boolean alias "--flag={true|false}" (only with --help=all)
│       │   ├─ flag [hl/flag:sh-usage], "=" [hl/punct:sh-usage]            cli.py:1434-1440
│       │   └─ choice (drawn by desc.py)                                   cli.py:1441
│       ├─ list alias "--flag='<metavar>'" (only with --help=all)
│       │   ├─ flag [hl/flag:sh-usage], "=" [hl/punct:sh-usage], quotes [hl/str:sh-usage]  cli.py:1617-1630
│       │   └─ metavar (drawn by desc.py)                                  cli.py:1626-1628
│       ├─ pre-scanned alias "--color={true|false|ansi|...}"
│       │   ├─ flag [hl/flag:sh-usage], "=" [hl/punct:sh-usage]            app.py:1714-1720
│       │   └─ choice (drawn by desc.py)                                   app.py:1721-1722
│       └─ default value
│           ├─ ctx.hl(text) from the repr highlighter, re-based on [code], then on the tail colour  cli.py:1163, 1242, 1248-1250, 1449, 1107
│           └─ fallback ctx.repr(default), re-based on the tail colour only  cli.py:1251-1252
└─ Epilog  (indent reset by _SetIndentation, cli.py:3144-3146, 3387-3391)
    └─ document blocks (1.E); headings use the section style
```

### 1.B Command-line error

Built by `ArgumentError.to_colorable` (`yuio/cli.py:518-581`). `yuio.app` prints it with `yuio.io.raw(e, add_newline=True, wrap=True)` (`yuio/app.py:1300-1302`): no tag, so no base colour from the printer.

```
Command-line error
├─ Command-line echo  (_CodeRenderer with as_cli=True; cli.py:583-624, parse.py:6133-6260)
│   ├─ "$ " prompt                                       [msg/text:code/sh-usage hl/punct:sh-usage]  parse.py:6214-6216, 6224-6225
│   ├─ the command line, highlighted by yuio.string.Hl(syntax="sh-usage")      parse.py:6226-6236
│   │   └─ offending argument                            [hl/error:sh-usage as the base colour]      parse.py:6230-6232
│   ├─ "..." where the line was cut to fit               [whatever colour the neighbouring text has] parse.py:6165-6209
│   └─ "~~~~" underline on the next line                 [msg/text:code/sh-usage | hl/error:sh-usage]  parse.py:6249-6257
├─ Location heading "Error in flag X, in <metavar>, in $.path:"   [msg/text:failure]   cli.py:552-562  (drawn only when a flag is known, see 5.5)
│   ├─ flag                                              [<c msg/text:code/sh-usage hl/flag:sh-usage>]  cli.py:528-531
│   ├─ metavar (drawn by desc.py)                        [<c msg/text:code/sh-usage>]                   cli.py:540-544
│   └─ config path (1.C "Config path")                   [<c msg/text:code/sh-usage hl/flag:sh-usage>]  cli.py:546-550
├─ Message                                               [msg/text:error]                               cli.py:519-522
│   ├─ under a location heading: indented by yuio.string.Indent              cli.py:561
│   ├─ with no location heading: also wrapped in [msg/text:failure]          cli.py:563-567
│   └─ message parts (1.D)
└─ "Help:" note  (_ShortUsageFormatter, cli.py:626-630, 3730-3786; only when the failing option has help text)
    ├─ "Help: " label                                    [msg/text:heading/note]                        cli.py:3743, 3749-3750
    ├─ flags                                             [SHU | hl/flag:sh-usage]                       cli.py:3755-3763
    ├─ ", " between flags                                [SHU | hl/punct:sh-usage]                      cli.py:3760-3761
    ├─ metavar part (1.F), re-based on SHU                                    cli.py:3766-3768
    └─ option help (1.A "Option help") drawn by a fresh CLI formatter, indented two spaces,
       every line re-based on                            [msg/text:error/note]                          cli.py:3774-3784
```

### 1.C Parsing error

Built by `ParsingError.to_colorable` (`yuio/parse.py:777-791`). `yuio.app` prints it with `yuio.io.failure(e)` (`yuio/app.py:1303-1305`). Widgets and config loading print it too; those callers are outside this area. A `ParsingError` raised while an option is processed is converted to a command-line error and drawn as 1.B (`yuio/cli.py:3026-3029`, `yuio/cli.py:2735-2741`).

```
Parsing error
├─ Source echo  (_CodeRenderer with as_cli=False; parse.py:785-790, 6133-6260; skipped when the error spans the whole string)
│   ├─ "> " prompt                                       [msg/text:code/text hl/punct:text]            parse.py:6218, 6239-6240
│   ├─ text before and after the error                   [msg/text:code/text]                          parse.py:6238, 6241-6242, 6245-6246
│   ├─ offending span                                    [msg/text:code/text | hl/error:text]          parse.py:6243-6244
│   └─ "~~~~" underline on the next line                 [msg/text:code/text | hl/error:text]          parse.py:6252-6257
├─ "In `path`:" line  (parse.py:779-784)
│   └─ Config path  (_PathRenderer, parse.py:6075-6130), inside a backtick span so it sits over [code]
│       ├─ "$" root and key names                        [msg/text:code/repr hl:repr]                  parse.py:6082, 6085, 6105, 6113, 6116-6117, 6121, 6124-6125
│       ├─ ".", "[", "]", ".<", ">", ", "                [msg/text:code/repr hl/punct:repr]            parse.py:6083, 6099-6100, 6106-6109, 6114-6115, 6122-6127
│       └─ key description such as "key of element #3", through yuio.string.colorize  parse.py:6089-6094
└─ Message, indented  (yuio.string.Indent, parse.py:783)
    ├─ message parts (1.D)
    └─ for a union: "Can't parse `value`:" then one "Trying as `X`:" block per alternative, each holding a nested parsing error  parse.py:4924-4942
```

### 1.D Message parts (inside 1.B and 1.C messages)

These are pieces of message strings. `yuio.string.colorize` and `%`-formatting draw them; this area only chooses the text and the colour arguments.

```
Message text
├─ colour-tagged value  <c msg/text:code/sh-usage hl/flag:sh-usage>...</c>   flags, subcommand names, an unexpected positional  (cli.py, 16 tags, see section 6)
├─ colour-tagged value  <c msg/text:code/sh-usage>...</c>                    a positional's metavar  cli.py:543, 3063
├─ colour-tagged value  <c path>...</c>                                       a file-system path      parse.py:3508-3670 (10 sites)
├─ backtick span                                         [code, or flag when the text looks like a flag; chosen in string.py:1756-1759]
│                                                        cli.py:2093, 3070, 3093; app.py:1739, 1759; parse.py (59 sites, see section 6)
├─ "a, b, or c" list of candidates  (yuio.string.Or / JoinStr / JoinRepr.or_)
│   ├─ items over [msg/text:code/sh-usage hl/flag:sh-usage]                   cli.py:2255-2257, 2471-2478, 2717-2720, 2805-2807
│   ├─ items over [msg/text:code/sh-usage]                                    cli.py:3080-3086
│   └─ items over the default [code]                                          cli.py:2095; app.py:1690; parse.py:752, 763, 2344, 2353, 2369, 3510, 5611-5613
├─ type name  (yuio.string.TypeRepr)                                          parse.py:752-753, 763-764
└─ metavar (drawn by desc.py; capped to 50 columns)                           cli.py:3301-3316
```

### 1.E Document blocks (drawn by the doc formatter)

A document is drawn in four containers. The tree below is the same in each; only what lies underneath differs.

| Container | Formatter | What lies underneath the document |
| --- | --- | --- |
| Help screen: description, group help, option help, subcommand help, epilog | CLI formatter | nothing (`yuio/cli.py:2276`; colour stack starts empty, `yuio/doc.py:236`) |
| "Help:" note in a command-line error | CLI formatter | `msg/text:error/note`, applied to finished lines (`yuio/cli.py:3783`) |
| Plain message `yuio.io.md` / `yuio.io.rst` | doc formatter via `yuio.string.Md` / `Rst` (`yuio/string.py:3673`, `yuio/string.py:3736`) | `msg/text:info`, because `Channel.md` calls `self.info(...)` and `info` sets `tag="info"` (`yuio/io.py:3031-3034`, `yuio/io.py:2816`, `yuio/io.py:3127-3130`) |
| Any other colourable that embeds `yuio.string.Md` / `Rst` | doc formatter | whatever the embedding code applies |

```
Document  (root; doc.py:331-332)
├─ Heading  (doc.py:339-357)
│   ├─ decoration, first line only                       [decoration heading/{level}; colour msg/decoration:heading/{level}]  doc.py:349-351
│   ├─ text                                              [msg/text:heading/{level}]                                           doc.py:352
│   │   └─ inline content (1.G)
│   ├─ blank line before (unless first) and after                              doc.py:345-346, 356
│   └─ when headings are off: drawn as a paragraph       [msg/text:paragraph]                                                 doc.py:340-343
│   (CLI formatter replaces all of this: every level uses heading/section, cli.py:3360-3385)
├─ Paragraph                                             [msg/text:paragraph]                                                 doc.py:359-361
│   └─ inline content (1.G)
├─ Thematic break                                        [decoration thematic_break; colour msg/decoration:thematic_break]    doc.py:334-337
├─ List  (doc.py:472-514)
│   └─ List item  (doc.py:363-381)
│       ├─ marker, first line only: the "list" decoration for bullets, or "1." "a." "A." "i." "I." for numbered lists
│       │                                                [decoration list; colour msg/decoration:list]                        doc.py:371-378, 476-488
│       └─ body                                          [msg/text:list]                                                      doc.py:379
│           └─ any document blocks
├─ Quote  (doc.py:383-391)
│   ├─ decoration, repeated on every line                [decoration quote; colour msg/decoration:quote]                      doc.py:384-388
│   └─ body                                              [msg/text:quote]                                                     doc.py:389
│       └─ any document blocks
├─ Admonition  (doc.py:393-425; also every RST definition-list item, RST field-list item, and unknown directive)
│   ├─ title
│   │   ├─ decoration, repeated on every title line      [decoration admonition/title; colour msg/decoration:admonition/title/{type}]  doc.py:395-400
│   │   └─ title text                                    [msg/text:admonition/title/{type}]                                   doc.py:401-406
│   │       └─ inline content (1.G)
│   └─ body
│       ├─ decoration, repeated on every body line       [decoration admonition/body; colour msg/decoration:admonition/body/{type}]  doc.py:416-422
│       └─ body text                                     [msg/text:admonition/body/{type}]                                    doc.py:423
│           └─ any document blocks
├─ Code block  (doc.py:451-470)
│   ├─ decoration, first line only                       [decoration code; colour msg/decoration:code]                        doc.py:463-464
│   └─ highlighted code                                  [hl.py builds: msg/text:code/{syntax} + hl/{token}:{syntax}, over the current text colour]  doc.py:455-461
├─ Footnote container  (doc.py:439-449; RST only)
│   ├─ thematic break (as above)                                               doc.py:446
│   └─ Footnote  (doc.py:427-437)
│       ├─ marker up to two columns wide: used as the indent  [msg/decoration:footnote]                                       doc.py:432-434
│       ├─ wider marker: on its own line                 [role/footnote]                                                      doc.py:428-430
│       └─ body                                          [msg/text:footnote]                                                  doc.py:435
│           └─ any document blocks
├─ Raw  (an already coloured string; doc.py:301-308)     [its own colours, re-based on the current text colour]
└─ NoHeadings  (draws its children with headings off; doc.py:516-522)
```

CLI-only block nodes (`yuio/cli.py:3686-3727`) are listed in 1.A: `_Usage`, `_HelpArgGroup`, `_HelpArg`, `_HelpOpt`, `_HelpSubCommand`, `_CollapsedOpt`, `_InheritedOpts`, `_SetIndentation`.

Blocks nest freely. A list item, quote, admonition body or footnote can hold any block, including another of the same kind (`yuio/doc.py:381`, `yuio/doc.py:391`, `yuio/doc.py:425`, `yuio/doc.py:437`).

### 1.F Option signature (drawn by `Option` hooks)

The same fragment is drawn in four containers: the usage line, a flag row's lead, the help tail's alias list, and the "Help:" note. Each container re-bases it with `with_base_color`.

```
Option signature  (Option.format_usage, cli.py:989-1020)
├─ flag name                                             [hl/flag:sh-usage]                  cli.py:1015-1016
└─ metavar part  (Option.format_metavar, cli.py:1022-1069)
    ├─ leading space, "[", "]", " [", " ...]"            [hl/punct:sh-usage]                 cli.py:1043-1067
    ├─ metavar per argument (drawn by desc.py through ctx.str(desc.truncate(ctx, 50)))       cli.py:1050, 1055, 1064, 3301-3304
    │                                                    [desc.py reads hl/metavar:sh-usage, hl/value:sh-usage, hl/punct:sh-usage, decoration overflow; desc.py:76-93, 262, 289, 573]
    └─ CountOption replaces the whole part with "..."    [hl/flag:sh-usage]                  cli.py:1826-1827
```

### 1.G Inline content (inside headings, paragraphs, admonition titles)

```
Inline content  (doc.py:524-584)
├─ plain text                                            [current text colour]               doc.py:534-536
├─ emphasis                                              [em]                                md.py:779-783; rst.py:1188-1189
├─ strong emphasis                                       [strong]                            md.py:781-783; rst.py:1190-1191
├─ emphasis and strong together (Markdown only)          [em strong]                         md.py:778-783
├─ inline code, in a no-wrap region                      [role/code]                         md.py:936; rst.py:1383-1385
├─ inline math (Markdown only)                           [role/math]                         md.py:962
├─ RST interpreted text with no role                     [role/literal]                      rst.py:1490-1493
├─ role with a known name, in a no-wrap region           [role/{name}]                       doc.py:1272-1293
├─ role in the cli domain                                [role/cli/{kind}]                   doc.py:1305-1331
├─ role with an unknown name                             [role/unknown/{role}]               doc.py:1209-1214
├─ guilabel / menuselection
│   ├─ label text                                        [role/{name}]                       doc.py:1339, 1348
│   ├─ accelerator letter                                [role/{name}/accelerator]           doc.py:1344-1346
│   └─ menu separator                                    [decoration menuselection_separator; colour role/menuselection/separator]  doc.py:1372-1378
├─ file / samp
│   ├─ literal text                                      [role/{name}]                       doc.py:1402-1404, 1422
│   └─ "{variable}"                                      [role/{name}/variable]              doc.py:1405-1407
├─ footnote reference "[n]" (RST only), in a no-wrap region  [role/footnote]                 rst.py:1198-1206
└─ link  (doc.py:565-577)                                [no path]
    ├─ link text: inline content, wrapped in a terminal hyperlink
    └─ " [url]" appended when the terminal has no colour support          [current text colour]  doc.py:573-575
```

### 1.H Smaller outputs

```
Version line                 the version string, or "<unknown version>"; yuio.io.stdout.raw, no colour   cli.py:1959-1963
Bug report                   drawn by yuio.dbg.print_report; nothing is styled in this area              cli.py:2026; app.py:1267
Shell-completion descriptions  first line of each option's help, rendered by a CLI formatter with a colourless
                             dummy context and converted to plain text                                   cli.py:2129-2142
Sphinx usage block           CLI formatter with a dummy context, prefix "", converted to plain text      ext/sphinx/autodoc.py:669-680
Application failures         yuio.io.failure(e), yuio.io.failure("Received Keyboard Interrupt, stopping now"),
                             yuio.io.failure_with_tb("Error: %s", e); drawn by io.py                     app.py:1303-1311
Input widgets for a value    Input / InputWithCompletion / SecretInput with placeholder text, Choice and
                             Multiselect with option text and comment, an "Input Format" help entry;
                             drawn by widget.py, no colour or path passed                                parse.py:1452-1466, 2239-2273, 2376-2433, 3936-3950, 4055-4056, 5013-5020, 5621-5655, 5799-5825
```

---

## 2. Axes of variation

Each axis is a property that changes how the same thing looks. "Closed" means an enum or fixed literals in the code. "Open" means a caller or the document author supplies the value.

### Documents

| # | Axis | Values | Closed or open | Encoding today |
| --- | --- | --- | --- | --- |
| D1 | Heading level | Integer from 1. Markdown gives 1-6 (`yuio/md.py:562`, `yuio/md.py:670`). RST gives 1, 2, 3... with no upper bound, one per distinct underline style (`yuio/rst.py:425-430`). | Open-ended integer | Last segment of the context: `msg/text:heading/{level}`, `msg/decoration:heading/{level}`, and decoration name `heading/{level}` (`yuio/doc.py:348-352`). Only `msg/text:heading/1` and decorations `heading/1`..`heading/6` are defined. |
| D2 | Headings on or off | on, off | Closed | A different path: off draws the heading as `msg/text:paragraph` with no decoration (`yuio/doc.py:340-343`). Set by the `allow_headings` argument (`yuio/doc.py:201`), by a `NoHeadings` node (`yuio/doc.py:516-522`), and by CLI row groups (`yuio/cli.py:3662`, `yuio/cli.py:3676`). |
| D3 | Heading in help or in a plain document | plain, help | Closed | A different path chosen by the formatter class: the CLI formatter uses `heading/section` for every level and ignores D1 (`yuio/cli.py:3373-3378`). |
| D4 | Admonition kind | `attention`, `caution`, `danger`, `error`, `hint`, `important`, `note`, `seealso`, `tip`, `warning` (`yuio/doc.py:1119-1134`); `admonition` (`yuio/doc.py:1137-1139`); `versionadded`, `versionchanged`, `deprecated` (`yuio/doc.py:1142-1160`); `unknown-dir` (`yuio/doc.py:1102`); `field`, `definition` (`yuio/rst.py:788-805`) | Closed in the shipped parsers, 17 literals. `Admonition.type` is a plain `str` on a public class (`yuio/doc.py:817`), so open to anyone who builds nodes. | Last segment of the context: `msg/text:admonition/title/{type}`, `msg/text:admonition/body/{type}`, `msg/decoration:admonition/title/{type}`, `msg/decoration:admonition/body/{type}` (`yuio/doc.py:397-423`). The decoration names do not vary by kind. |
| D5 | Admonition part | title, body | Closed | Context segment before the kind (`admonition/title/...`, `admonition/body/...`), and separate decoration names. |
| D6 | Code syntax | Any string. `""` for Markdown indented code (`yuio/md.py:487`), the info string for fenced code (`yuio/md.py:546-547`), the directive argument (`yuio/doc.py:1116`), `"text"` for RST literal blocks (`yuio/rst.py:444`), `"python"` for RST doctest blocks (`yuio/rst.py:598`). | Open | Not encoded in this area. `yuio.hl.get_highlighter` maps the string to a canonical name (`yuio/doc.py:455`); hl.py then reads `msg/text:code/{syntax}` and `hl/{token}:{syntax}` (`yuio/hl.py:316-317`, `yuio/hl.py:583-585`). |
| D7 | List kind | bullet or numbered. `enumerator_kind` is one of five `ListEnumeratorKind` values, a bullet character, or `None` (`yuio/doc.py:966`). `marker_kind` is `DOT`, `PAREN`, `ENCLOSED` or `None` (`yuio/doc.py:972`). | Closed | Not encoded in any path. Both kinds read `msg/decoration:list` and `msg/text:list`. The kind only changes the marker text (`yuio/doc.py:476-488`). `marker_kind` and the bullet character are never read by the formatter. |
| D8 | Footnote marker width | up to 2 columns, wider | Closed | A different path and layout: narrow markers use `msg/decoration:footnote`, wide ones use `role/footnote` on a line of their own (`yuio/doc.py:428-434`). |
| D9 | Inline role name | 45 registered names (`yuio/doc.py:1249-1385`) plus any other name the author writes | Open | Path segment: `role/{name}`; a `:` in the name becomes `/` (`yuio/doc.py:1305`, `yuio/doc.py:1323`). An unregistered name becomes `role/unknown/{role}` (`yuio/doc.py:1211-1213`). |
| D10 | Part within a role | main text, `accelerator`, `separator`, `variable` | Closed | Extra path segment: `role/{name}/accelerator`, `role/menuselection/separator`, `role/{name}/variable`. |
| D11 | Emphasis | em, strong, both | Closed | Separate top-level paths `em` and `strong`; "both" is the two-path string `em strong` (`yuio/md.py:777-783`). |
| D12 | Link target and terminal | has a URL or not; terminal has colour support or not | Closed | No path. The URL is printed as ` [url]` only without colour support (`yuio/doc.py:573-575`). |
| D13 | Terminal character set | Unicode, ASCII | Closed | Separate decoration table, chosen in `ReprContext.get_msg_decoration` (`yuio/string.py:2375`). |
| D14 | Enclosing blocks | Any chain of list item, quote, admonition body, footnote, heading | Open (any nesting) | Base colour: each block pushes its text colour onto the colour stack and children draw over the top of it (`yuio/doc.py:242-251`). Indent prefixes are concatenated (`yuio/doc.py:280-281`). Not in any path. |
| D15 | Paragraph spacing | separated, compact | Closed | Layout only. Compact inside a footnote container (`yuio/doc.py:444`), in CLI row groups (`yuio/cli.py:3661`, `yuio/cli.py:3675`), and for lists whose items are all single paragraphs (`yuio/doc.py:503-508`). |
| D16 | Source format | Markdown, RST, a custom `DocParser` | Open (`yuio/app.py:989-991`) | Decides which nodes exist (footnotes, field lists and definition lists are RST only; inline math is Markdown only). No effect on paths. |

### Command-line help

| # | Axis | Values | Closed or open | Encoding today |
| --- | --- | --- | --- | --- |
| H1 | Usage token kind | `prog`, `flag`, `punct`, `metavar`, `str` in this area; `value` in desc.py | Closed | Path segment under `hl/`, always with the `:sh-usage` context: `hl/{token}:sh-usage` (`yuio/cli.py:3355-3358`, `yuio/cli.py:1624`). |
| H2 | Help group (section) | Four built in: "Arguments", "Subcommands", "Options", "Misc options" (`yuio/cli.py:725-743`). Any other `HelpGroup` a caller creates. | Open | Not encoded. Every section heading uses `msg/text:heading/section`. |
| H3 | Row kind | positional, flag, subcommand, collapsed group, inherited-options note | Closed | Separate node classes (`yuio/cli.py:3699-3727`). Flags, subcommand names and collapsed prefixes all use `hl/flag:sh-usage`; positionals use the metavar colours from desc.py; the note uses `secondary_color`. |
| H4 | Flag form | short, long, alias, negative, merged short group | Closed | Not encoded. Same `hl/flag:sh-usage`; only position and punctuation differ. |
| H5 | Required or optional | option required or not; mutually exclusive group required or not; subcommand required or not | Closed | Punctuation only: nothing or `[ ]` for options, `( )` or `[ ]` for groups (`yuio/cli.py:3480-3488`, `yuio/cli.py:3516-3522`, `yuio/cli.py:3538-3552`). |
| H6 | Argument count | `nargs` is 0, a positive integer, or `"+"`; `allow_no_args` | Closed | Punctuation only: `[X]`, `X [X ...]`, `[X ...]` (`yuio/cli.py:1047-1067`). |
| H7 | Help scope | normal, `--help=all` | Closed | Not a style axis: it adds aliases and inherited options (`yuio/cli.py:1413-1442`, `yuio/cli.py:3242-3244`). |
| H8 | Help-tail part | alias list, default value | Closed | Both share the base `msg/text:help/tail msg/text:code/sh-usage`. |
| H9 | Source of the default text | `default_desc`, the parser's `describe_value`, fallback `repr` | Closed | Base colour: the first two are drawn over `code`, the fallback is not (`yuio/cli.py:1241-1252`). |
| H10 | Usage source | built from options, or custom text | Closed | The custom text goes through the `sh-usage` highlighter; the built one is assembled token by token. Both end on the same paths. |
| H11 | Width | under 50 columns, 50 or more; capped at 80 | Closed | Layout only: description column at 8 or 26 (`yuio/cli.py:3346-3349`). |
| H12 | Where an option's help is shown | help screen, "Help:" note of an error, completion description, Sphinx | Closed | Base colour (`msg/text:error/note` for the note) or colours dropped (completion, Sphinx). |

### Errors

| # | Axis | Values | Closed or open | Encoding today |
| --- | --- | --- | --- | --- |
| E1 | Echo flavour | command line, plain text | Closed (`as_cli` flag, `yuio/parse.py:6134`) | The `:context` suffix and a segment of the base path: `...code/sh-usage` with `hl/...:sh-usage`, or `...code/text` with `hl/...:text` (`yuio/parse.py:6213-6254`). |
| E2 | Message layer | `error`, `failure`, `error/note`, `heading/note` | Closed | The context of `msg/text:...`. `note` is a second context segment (`yuio/cli.py:3742-3743`). |
| E3 | Has a location | flag, metavar, config path present or not | Closed | Structure: with a location there is a `msg/text:failure` heading and the message is indented under it; without one the message itself carries `msg/text:failure` (`yuio/cli.py:552-567`). |
| E4 | Config path key | identifier-like, other, described | Closed | Punctuation only: `.key`, `[repr]`, `.<desc>` (`yuio/parse.py:6088-6127`). |
| E5 | What a value in a message is | flag or subcommand, metavar, file path, generic value, type | Closed | A separate colour string per kind: `msg/text:code/sh-usage hl/flag:sh-usage`, `msg/text:code/sh-usage`, `path`, backtick (`code` or `flag`), `TypeRepr`. |
| E6 | Backtick text looks like a flag | yes, no | Closed | A different path, `flag` or `code`, chosen by a regex in string.py (`yuio/string.py:1756-1759`). |

---

## 3. Caller-supplied styling

Part 3.1 lists parameters defined in this area that take a path, a colour, or a value that becomes a path segment, with every caller in `yuio/`. Part 3.2 lists the styling arguments this area passes into other modules.

### 3.1 Parameters defined in this area

**`Formatter._with_color(color: Color | str | None)`** — `yuio/doc.py:243`. Pushes `top_of_stack | to_color(color)`. Private, but the CLI formatter calls it.

| Caller | Value passed |
| --- | --- |
| `yuio/doc.py:341` | `"msg/text:paragraph"` |
| `yuio/doc.py:352` | `f"msg/text:heading/{level}"` |
| `yuio/doc.py:360` | `"msg/text:paragraph"` |
| `yuio/doc.py:379` | `"msg/text:list"` |
| `yuio/doc.py:389` | `"msg/text:quote"` |
| `yuio/doc.py:423` | `f"msg/text:admonition/body/{node.type}"` |
| `yuio/doc.py:435` | `"msg/text:footnote"` |
| `yuio/cli.py:3362` | `"msg/text:paragraph"` |
| `yuio/cli.py:3376` | `"msg/text:heading/section"` |

**`Formatter._with_indent(color: Color | str | None, s, *, continue_with_spaces=True)`** — `yuio/doc.py:260`. The colour applies to the indent text only; it is not merged with the colour stack (`yuio/doc.py:268-270`).

| Caller | Colour passed | Indent text | Continuation |
| --- | --- | --- | --- |
| `yuio/doc.py:351` | `f"msg/decoration:heading/{level}"` | decoration `heading/{level}` | spaces |
| `yuio/doc.py:378` | `"msg/decoration:list"` | decoration `list`, or a padded number marker | spaces |
| `yuio/doc.py:386-388` | `"msg/decoration:quote"` | decoration `quote` | repeated |
| `yuio/doc.py:396-400` | `f"msg/decoration:admonition/title/{node.type}"` | decoration `admonition/title` | repeated |
| `yuio/doc.py:418-422` | `f"msg/decoration:admonition/body/{node.type}"` | decoration `admonition/body` | repeated |
| `yuio/doc.py:434` | `"msg/decoration:footnote"` | the marker padded to 4 columns, or 4 spaces | spaces |
| `yuio/doc.py:464` | `"msg/decoration:code"` | decoration `code` | spaces |
| `yuio/cli.py:3375` | `"msg/decoration:heading/section"` | decoration `heading/section` | spaces |
| `yuio/cli.py:3381` | `None` | `"  "` | spaces |
| `yuio/cli.py:3391` | `None` | `node.indent` (`""` or `"  "`) | spaces |
| `yuio/cli.py:3418` | `None` | the already coloured "Usage: " prefix | spaces |
| `yuio/cli.py:3586`, `3606`, `3632`, `3656` | `None` | spaces to the description column | spaces |
| `yuio/cli.py:3588`, `3608`, `3634`, `3658` | `None` | the already coloured row lead plus padding | spaces |

**`Formatter._format_inline(items, *, default_color: Color)`** — `yuio/doc.py:524`.

| Caller | Value passed |
| --- | --- |
| `yuio/doc.py:311` | `self._text_color()` (top of the colour stack) |
| `yuio/doc.py:401-406` | `self.ctx.get_color(f"msg/text:admonition/title/{node.type}")`, not merged with the stack |
| `yuio/doc.py:547`, `554`, `561`, `571` | the colour received, passed down; `554` first merges `get_color(node.color)` into it |

**`HighlightedRegion(*content, color: str)`** — `yuio/doc.py:680`. The string is a path, or several space-separated paths; the formatter reads it with `get_color` (`yuio/doc.py:553`). No caller outside `doc.py`, `md.py`, `rst.py`.

| Caller | Value passed |
| --- | --- |
| `yuio/doc.py:1213` | `f"role/unknown/{role}"`, `role` being the author's role name with `:` replaced by `/` |
| `yuio/doc.py:1273` | `f"role/{name}"`, name in `flag code literal math abbr command dfn mailheader makevar mimetype newsgroup program regexp cve cwe pep rfc manpage kbd` |
| `yuio/doc.py:1293` | `f"role/{name}"`, name in `any doc download envvar keyword numref option cmdoption ref term token eq` |
| `yuio/doc.py:1308-1310` | `f"role/{name}"`, name in `cli/cfg cli/field cli/obj cli/env cli/any` |
| `yuio/doc.py:1326-1329` | `f"role/{name}"`, name in `cli/cmd cli/flag cli/arg cli/opt cli/cli` |
| `yuio/doc.py:1339`, `1348` | `f"role/{name}"`, name in `guilabel menuselection` |
| `yuio/doc.py:1345` | `f"role/{name}/accelerator"`, same names |
| `yuio/doc.py:1374-1377` | `f"role/{name}/separator"`, name is `menuselection` |
| `yuio/doc.py:1380` | `region.color`, copied from a region made at `1339` or `1348` |
| `yuio/doc.py:1403`, `1422` | `f"role/{name}"`, name in `file samp` |
| `yuio/doc.py:1406` | `f"role/{name}/variable"`, same names |
| `yuio/md.py:783` | `"em"`, `"strong"`, or `"em strong"` |
| `yuio/rst.py:1189` | `"em"` |
| `yuio/rst.py:1191` | `"strong"` |
| `yuio/rst.py:1204` | `"role/footnote"` |

**`DecorationRegion(decoration_path: str)`** — `yuio/doc.py:698`. One caller: `yuio/doc.py:1375` passes `"menuselection_separator"`.

**`_process_role(text, role)`** — `yuio/doc.py:1203`. The role name becomes a path segment.

| Caller | Role passed |
| --- | --- |
| `yuio/md.py:936` | the MyST role name, or `"code"` for a bare backtick span |
| `yuio/md.py:962` | `"math"` |
| `yuio/rst.py:1383-1385` | `"code"` (double-backtick literal) |
| `yuio/rst.py:1490-1493` | the prefix or suffix role name, or `"literal"` when none is given |

**Node fields whose value becomes a path segment or picks a path**

| Field | Caller | Value passed |
| --- | --- | --- |
| `Heading.level` (`yuio/doc.py:781`) | `yuio/md.py:562-567` | 1 for `=` underline, 2 for `-` underline |
| | `yuio/md.py:670-676` | number of `#` characters |
| | `yuio/rst.py:426`, `430` | order in which the underline style was first seen |
| | `yuio/cli.py:3185-3187`, `3212`, `3254-3256` | always 1 |
| `Admonition.type` (`yuio/doc.py:817`) | `yuio/doc.py:1102` | `"unknown-dir"` |
| | `yuio/doc.py:1134` | the directive name, one of the ten standard admonitions |
| | `yuio/doc.py:1139` | `"admonition"` |
| | `yuio/doc.py:1151-1160` | `versionadded`, `versionchanged`, `deprecated` |
| | `yuio/rst.py:788-792` | `"field"` |
| | `yuio/rst.py:801-805` | `"definition"` |
| `Code.syntax` (`yuio/doc.py:872`) | `yuio/doc.py:1116` | the directive argument |
| | `yuio/md.py:485-488` | `""` |
| | `yuio/md.py:546-547` | the fence info string, sent through the `code-block` directive |
| | `yuio/rst.py:444` | `"text"` |
| | `yuio/rst.py:598` | `"python"` |
| `List.enumerator_kind`, `List.marker_kind` (`yuio/doc.py:966`, `972`) | `yuio/md.py:707-713` | `NUMBER` or `None`; marker kind never set |
| | `yuio/rst.py:509-511` | the bullet character; marker kind `None` |
| | `yuio/rst.py:578-580` | one of the five enumerator kinds and one of the three marker kinds |
| `Footnote.marker` (`yuio/doc.py:844`) | `yuio/rst.py:701-704` | the footnote label or an auto-generated one |
| `Raw.raw` (`yuio/doc.py:620`) | `yuio/cli.py:3799` | the help tail, an already coloured string |

**`Formatter(ctx, *, allow_headings=True)`** — `yuio/doc.py:197-202`.

| Caller | Value passed |
| --- | --- |
| `yuio/string.py:3673-3676` | `allow_headings=self._allow_headings`, from `Md(...)`; reached from `yuio.io.md` (`yuio/io.py:3030-3033`) |
| `yuio/string.py:3736-3739` | the same for `Rst(...)`; reached from `yuio.io.rst` (`yuio/io.py:3046-3049`) |
| `yuio/cli.py:3352` | `allow_headings=True` |

**`_CliFormatter(parser, ctx, *, all=False)`** — `yuio/cli.py:3334-3341`. Takes no colour; it reads its five colours itself.

| Caller | Context passed |
| --- | --- |
| `yuio/cli.py:3153` | the caller's context; whole help screen |
| `yuio/cli.py:3776` | the caller's context narrowed by 2 columns; "Help:" note |
| `yuio/cli.py:2134` | `ReprContext.make_dummy(is_unicode=False)` with width 60; colours dropped |
| `yuio/ext/sphinx/autodoc.py:670-672` | `ReprContext.make_dummy()` with width `None`; colours dropped |

**`_CodeRenderer(code, pos, as_cli=False)`** — `yuio/parse.py:6134`.

| Caller | Value passed |
| --- | --- |
| `yuio/parse.py:788` | default, `as_cli=False` |
| `yuio/cli.py:622` | `as_cli=True` |

**`_Usage(prog, cmd, inherited, prefix="Usage:")`** — `yuio/cli.py:3692-3696`.

| Caller | Value passed |
| --- | --- |
| `yuio/cli.py:3167` | default prefix |
| `yuio/ext/sphinx/autodoc.py:674-676` | `prefix=""` |

**`_SetIndentation(indent="")`** — `yuio/cli.py:3687-3688`. Callers: `yuio/cli.py:3145` (default), `yuio/cli.py:3779` (`"  "`).

**`Option` hooks that return already coloured strings** — `format_usage` (`yuio/cli.py:989`), `format_metavar` (`yuio/cli.py:1022`), `format_help_tail` (`yuio/cli.py:1071`), `format_alias_flags` (`yuio/cli.py:1114`), `format_default` (`yuio/cli.py:1147`). They take only a `ReprContext`. They are public override points, so a subclass decides the colours. Overrides in `yuio/`: `yuio/cli.py:1238`, `1400`, `1445`, `1606`, `1826`; `yuio/app.py:1703`. Callers: `yuio/cli.py:1017`, `1091`, `1103`, `3485`, `3491`, `3533`, `3575`, `3767`, `3798`; `yuio/ext/sphinx/autodoc.py:1015`, `1040`, `1078`, `1129`, `1155` (all converted to plain text with `str`).

**`App(theme=...)`** — `yuio/app.py:792`, stored at `yuio/app.py:935`, passed to `yuio.io.setup(theme=self.theme, color=color, interactive=interactive, wrap_stdio=True)` at `yuio/app.py:1271-1273`. `color` there is a colour-support setting from `--color`, not a path (`yuio/app.py:1607-1633`).

### 3.2 Styling arguments this area passes to other modules

| Callee | Call site | Styling arguments |
| --- | --- | --- |
| `yuio.string.WithBaseColor(msg, base_color=)` | `yuio/cli.py:519-522` | `"msg/text:error"` |
| | `yuio/cli.py:557-560` | `"msg/text:failure"` |
| | `yuio/cli.py:564-567` | `"msg/text:failure"` |
| | `yuio/parse.py:6230-6232` | `"hl/error:sh-usage"` |
| `yuio.string.Or(items, color=)` | `yuio/cli.py:2255-2257`, `2471-2478`, `2717-2720`, `2805-2807` | `"msg/text:code/sh-usage hl/flag:sh-usage"` |
| | `yuio/cli.py:2095`; `yuio/app.py:1690`; `yuio/parse.py:752`, `763`, `2344`, `2353`, `2369`, `3510` | nothing; the default is `"code"` (`yuio/string.py:3261`) |
| | `yuio/cli.py:2056` | nothing; the result is turned into plain text inside an f-string and becomes help text |
| `yuio.string.JoinStr(items, color=)` | `yuio/cli.py:3080-3086` | `"msg/text:code/sh-usage"` |
| `yuio.string.JoinRepr.or_(items, limit=)` | `yuio/parse.py:5611-5613` | nothing; default `"code"` |
| `yuio.string.Hl(code, *args, syntax=)` | `yuio/parse.py:6228-6234` | `syntax="sh-usage"` |
| `SyntaxHighlighter.highlight(code, theme=, syntax=, default_color=)` | `yuio/doc.py:456-461` | `default_color=self._text_color()`, `syntax` from `get_highlighter(node.syntax)` |
| | `yuio/cli.py:3410-3414` | `syntax` from `get_highlighter("sh-usage")`; no `default_color` |
| `ReprContext.hl(text)` | `yuio/cli.py:1163`, `1242`, `1248`, `1449` | none; the result is re-based on `get_color("code")` |
| `ReprContext.repr(value)` | `yuio/cli.py:1252` | none |
| `ReprContext.str(desc)` | `yuio/cli.py:3304`, `1441`; `yuio/app.py:1722` | none |
| `yuio.string.colorize(text, ctx=)` | `yuio/parse.py:6090-6093` | no `default_color` |
| `ColorizedString.with_base_color(color)` | `yuio/cli.py:352-354` | `get_color("msg/text:code/sh-usage")` |
| | `yuio/cli.py:1100`, `1107` | `get_color("msg/text:help/tail msg/text:code/sh-usage")` |
| | `yuio/cli.py:1163`, `1242`, `1248-1250`, `1449` | `get_color("code")` |
| | `yuio/cli.py:3486`, `3519`, `3533`, `3544`, `3575`, `3594-3596` | `self.base_color`, which is `get_color("msg/text:code/sh-usage")` |
| | `yuio/cli.py:3767` | `code_color`, the same path |
| | `yuio/cli.py:3783` | `note_color`, which is `get_color("msg/text:error/note")` |
| | `yuio/doc.py:302` | `self._text_color()` |
| `yuio.io.stdout.raw(msg, add_newline=True)` | `yuio/cli.py:1961`, `1963`, `2276` | no tag |
| `yuio.io.raw(e, add_newline=True, wrap=True)` | `yuio/app.py:1301` | no tag |
| `yuio.io.failure(...)`, `yuio.io.failure_with_tb(...)` | `yuio/app.py:1304`, `1307`, `1310` | none; io.py sets the tag |
| `yuio.widget.Input`, `InputWithCompletion`, `SecretInput` | `yuio/parse.py:1457-1464`, `3941-3948`, `4539-4546`, `5821-5823` | `placeholder=` text only |
| `yuio.widget.Option`, `Choice`, `Multiselect` | `yuio/parse.py:2239-2240`, `2259-2273`, `2395-2397`, `2429-2433`, `4056`, `5014-5020`, `5623`, `5651-5655` | `display_text`, `comment`, `default_index`; never `color_tag` |
| `Input.err_region = (start, end)` | `yuio/parse.py:5792-5794` | the span of the input to mark as wrong |
| `help_data.with_action(group="Input Format", msg=, prepend=True, prepend_group=True)` | `yuio/parse.py:5800-5806` | the input description, a `Desc` |
| `yuio.dbg.print_report(settings=, app=)` | `yuio/cli.py:2026`; `yuio/app.py:1267` | none |

---

## 4. How surroundings affect style today

**4.1 The colour stack hands a block's text colour to its children.** `_with_color` pushes `parent | own` (`yuio/doc.py:243-247`). `_format_Text` draws inline content over the top of the stack (`yuio/doc.py:311`). So a paragraph in a list item in a quote in an admonition body is drawn over `admonition body | quote | list | paragraph`, in that order. A code block passes the top of the stack as `default_color` to the highlighter, so code inside an admonition body is tinted by it (`yuio/doc.py:456-461`). A `Raw` node is re-based on it (`yuio/doc.py:302`).

**4.2 Some things ignore the colour stack.** The admonition title takes `get_color("msg/text:admonition/title/{type}")` directly (`yuio/doc.py:401-406`). Every decoration colour is looked up on its own (`yuio/doc.py:268-270`). The thematic break and the wide footnote marker also read their colour directly (`yuio/doc.py:336-337`, `yuio/doc.py:430`). An admonition title inside a quote therefore does not get the quote's colour, while the admonition's body does.

**4.3 Indent prefixes accumulate, each keeping its own colour.** `_with_indent` appends its coloured prefix to the current one (`yuio/doc.py:280-281`). Quote and admonition prefixes repeat on every line; list, heading, code and footnote prefixes turn into spaces after the first line (`yuio/doc.py:275-278`).

**4.4 The `:context` suffix names the kind of block or the syntax.** In `msg/text:{...}` and `msg/decoration:{...}` the context is the block kind and its sub-kind (`heading/1`, `admonition/body/warning`, `help/tail`, `error/note`). In `hl/{token}:{syntax}` it is the syntax: `sh-usage` for anything command-line shaped, `text` for the source echo of a parsing error, `repr` for config paths (`yuio/cli.py:3354-3358`, `yuio/parse.py:6082-6083`, `yuio/parse.py:6213-6254`).

**4.5 Headings change with the container.** In a plain document a heading reads `heading/{level}` paths (`yuio/doc.py:348-352`). On the help screen the CLI formatter reads `heading/section` paths for every level, appends ":" to level 1, and indents what follows a level-1 heading by two spaces (`yuio/cli.py:3366-3381`). With headings off, a heading is a paragraph (`yuio/doc.py:340-343`, `yuio/cli.py:3361-3364`). Headings are off inside group help (`NoHeadings`, `yuio/cli.py:3191`, `3216`, `3273`, `3284`), inside row groups, so in option and subcommand help (`yuio/cli.py:3676`), inside a collapsed group (`yuio/cli.py:3662`), and where a caller passes `allow_headings=False` (`yuio/io.py:3030-3033`).

**4.6 Paragraph spacing changes with the container.** See axis D15.

**4.7 The same option signature is drawn in four places, told apart only by the base colour laid under it.** `Option.format_usage` and `format_metavar` return strings coloured with bare `hl/flag:sh-usage` and `hl/punct:sh-usage` (`yuio/cli.py:1015`, `1043`). The usage line and the flag row re-base them on SHU (`yuio/cli.py:3486`, `3519`, `3533`, `3575`). The help tail re-bases alias flags on `msg/text:help/tail msg/text:code/sh-usage` (`yuio/cli.py:1100`). The "Help:" note re-bases on SHU (`yuio/cli.py:3767`). Error messages get the same look a different way, with the tag `<c msg/text:code/sh-usage hl/flag:sh-usage>` (`yuio/cli.py:529` and thirteen more lines).

**4.8 An option's help document is drawn over a different colour in each place it appears.** On the help screen nothing lies underneath (`yuio/cli.py:2276`). In the "Help:" note every finished line is re-based on `msg/text:error/note` (`yuio/cli.py:3783`). For shell completion and Sphinx the document is rendered with a dummy context, whose theme is the empty base `Theme`, and then converted to plain text (`yuio/cli.py:2130-2140`, `yuio/string.py:2346-2349`, `yuio/ext/sphinx/autodoc.py:469-472`).

**4.9 A document in a plain message has `msg/text:info` underneath; a document in help has nothing.** See the table in 1.E.

**4.10 The command-line error layers three message colours.** The inner message is wrapped in `msg/text:error` (`yuio/cli.py:519-522`). With a location, a heading in `msg/text:failure` goes above it and the message is indented (`yuio/cli.py:556-562`). Without one, `msg/text:failure` is laid under the already wrapped message, so the text is `failure | error` (`yuio/cli.py:564-567`).

**4.11 The config path is drawn by one renderer inside two different wrappers.** In a parsing error it sits inside a backtick span, so over `code` (`yuio/parse.py:781-782`). In a command-line error it sits inside `<c msg/text:code/sh-usage hl/flag:sh-usage>` (`yuio/cli.py:549-550`). Its own colours, `msg/text:code/repr hl:repr` and `msg/text:code/repr hl/punct:repr`, are merged on top in both cases (`yuio/parse.py:6082-6085`).

**4.12 The source echo picks its paths from a flag.** `as_cli=True` selects `sh-usage` paths, the `$ ` prompt and the highlighter; `as_cli=False` selects `text` paths and the `> ` prompt (`yuio/parse.py:6213-6254`).

**4.13 The default value in the help tail sits over three bases.** `ctx.hl` highlights it with the `repr` syntax over `msg/text:code/repr` (`yuio/string.py:2724-2726`, `yuio/string.py:2337`); the option re-bases that on `code` (`yuio/cli.py:1163`); the tail re-bases it again on `msg/text:help/tail msg/text:code/sh-usage` (`yuio/cli.py:1107`).

**4.14 The terminal decides two things.** Unicode or ASCII picks the decoration table (`yuio/string.py:2375`). Colour support decides whether a link prints its URL (`yuio/doc.py:573-575`).

**4.15 A backtick span picks `flag` or `code` from its own text**, and merges it over whatever tag is open around it (`yuio/string.py:1756-1759`).

**4.16 Width changes layout, not colour.** The CLI formatter clamps the width to 80 and picks the description column from it (`yuio/cli.py:3346-3350`). The "Help:" note narrows the width by 2 (`yuio/cli.py:3775`). The source echo trims the line with `...` to fit (`yuio/parse.py:6150-6209`).

---

## 5. Oddities

### 5.1 Paths looked up but not defined in `yuio/theme.py`

All of these work only through prefix fallback, or yield no colour at all.

| Path read | Read at | What it resolves to |
| --- | --- | --- |
| `msg/text:paragraph` | `yuio/doc.py:341`, `360`; `yuio/cli.py:3362` | nothing (`Color.NONE`); no prefix is defined |
| `msg/text:list` | `yuio/doc.py:379` | nothing |
| `msg/text:quote` | `yuio/doc.py:389` | nothing |
| `msg/text:footnote` | `yuio/doc.py:435` | nothing |
| `hl:repr` | `yuio/parse.py:6082` | nothing; there is no colour on the `hl` node itself |
| `msg/decoration:list`, `msg/decoration:quote`, `msg/decoration:code`, `msg/decoration:footnote` | `yuio/doc.py:378`, `387`, `464`, `434` | `msg/decoration` (`yuio/theme.py:1571`) |
| `msg/decoration:admonition/title/{type}`, `msg/decoration:admonition/body/{type}` | `yuio/doc.py:397`, `419` | `msg/decoration`, for every kind |
| `msg/decoration:heading/{level}`, `msg/decoration:heading/section` | `yuio/doc.py:351`; `yuio/cli.py:3375` | `msg/decoration:heading` (`yuio/theme.py:1572`), for every level |
| `msg/text:heading/{level}` for level 2 and up | `yuio/doc.py:352` | `msg/text:heading`; only level 1 has its own key (`yuio/theme.py:1575-1576`) |
| `msg/text:admonition/title/note`, `.../body/note`, `.../title/admonition`, `.../body/admonition` | `yuio/doc.py:404`, `423` | `msg/text:admonition/title`, `msg/text:admonition/body`; the other 15 kinds have their own keys (`yuio/theme.py:1589-1620`) |
| `msg/text:code/sh-usage`, `msg/text:code/text`, `msg/text:code/repr` | `yuio/cli.py:353`, `3354`, `3744` and tags; `yuio/parse.py:6082-6083`, `6215-6253` | `msg/text:code` (`yuio/theme.py:1574`) |
| `hl/flag:sh-usage`, `hl/punct:sh-usage`, `hl/prog:sh-usage`, `hl/str:sh-usage`, `hl/error:sh-usage` | `yuio/cli.py:1015`, `1043`, `3355-3358`, `1624`; `yuio/parse.py:6231`, `6251` | `hl/flag`, `hl/punct`, `hl/prog`, `hl/str`, `hl/error`; the only `:sh-usage` keys defined are `hl/metavar:sh-usage` and `hl/value:sh-usage` (`yuio/theme.py:1696-1697`) |
| `hl/punct:text`, `hl/error:text`, `hl/punct:repr` | `yuio/parse.py:6218`, `6243`, `6254`, `6083` | `hl/punct`, `hl/error` |
| `role/menuselection/separator` | `yuio/doc.py:1376` | `role/menuselection`; the specific key is commented out at `yuio/theme.py:1799` |
| `role/unknown/{role}` | `yuio/doc.py:1213` | `role/unknown` (`yuio/theme.py:1815`) |
| decoration `heading/{level}` for level 7 and up | `yuio/doc.py:349` | `""`; RST can produce such levels (`yuio/rst.py:428`) |

Defined but not read by any literal in `yuio/`: `msg/text:thematic_break` (`yuio/theme.py:1587`). The formatter reads `msg/decoration:thematic_break` instead (`yuio/doc.py:336`). It may still be reached through io.py's `msg/text:{tag}`.

All 45 registered roles have an exact `role/...` key.

### 5.2 Colours taken without a semantic path

- `Color.NONE` is appended by hand before the line break in the source echo (`yuio/parse.py:6247`).
- The inherited-options note reads the palette entry `secondary_color` directly (`yuio/cli.py:3670`).
- Default values read the inline tag colour `code` directly (`yuio/cli.py:1163`, `1242`, `1249`, `1449`).
- The CLI formatter merges colours itself with `|` at construction (`yuio/cli.py:3355-3358`), so `self.flag_color` is a finished colour, not a path.

### 5.3 Symbols drawn without going through the theme

| Symbol | Where |
| --- | --- |
| Numbered-list markers `1.` `a.` `A.` `i.` `I.`, always with a dot | `yuio/doc.py:478-486` |
| Footnote reference brackets `[n]` | `yuio/rst.py:1201` |
| Link suffix ` [url]` | `yuio/doc.py:575` |
| Admonition titles: the capitalised directive name, `"Added in version X"` and the like, `"name: arg"` for unknown directives | `yuio/doc.py:1134`, `1152-1156`, `1101` |
| Field-list title suffix `\ :` | `yuio/rst.py:790` |
| `:` appended to section headings | `yuio/cli.py:3371` |
| `Usage:` | `yuio/cli.py:3696` |
| Usage punctuation `[` `]` `(` `)` `\|` `-` `...` and `<options>` | `yuio/cli.py:3469-3552` |
| Metavar punctuation `[`, `]`, ` [`, ` ...]` and CountOption's `...` | `yuio/cli.py:1049-1067`, `1827` |
| `, ` between flags or names; four-space gap for a missing short flag | `yuio/cli.py:3564`, `3569`, `3619`, `3649`, `3761` |
| Help tail words `Alias: `, `Aliases: `, `Default: `, `; `, `, `, `.` | `yuio/cli.py:1093-1110` |
| `=` and quotes `'` in alias forms | `yuio/cli.py:1440`, `1623-1630`; `yuio/app.py:1720` |
| `  +N global option(s), --help=all to show`, with its two leading spaces | `yuio/cli.py:3671` |
| `--*` and `-*` suffix for a collapsed group | `yuio/cli.py:3267-3272` |
| `Help: ` | `yuio/cli.py:3750` |
| `Error `, `in flag `, `in `, `, `, `:` in the location heading | `yuio/cli.py:529-554` |
| Echo prompts `$ ` and `> `, underline `~`, cut marker `...` (the theme's `overflow` decoration is not used) | `yuio/parse.py:6225`, `6240`, `6257`, `6165-6209` |
| Config path punctuation `$`, `.`, `[`, `]`, `.<`, `>`, `, ` | `yuio/parse.py:6100-6127` |
| Default metavars `<argument>`, `<subcommand>`, `<shell>` | `yuio/cli.py:1178`, `1183`, `2398`, `2423`, `2068` |
| `<unknown version>` | `yuio/cli.py:1963` |
| `...` after a cut completion description | `yuio/cli.py:2140` |

### 5.4 One visual thing styled through two different paths

- **A flag name** is drawn with `hl/flag:sh-usage` in help (`yuio/cli.py:3358`), with the two-path tag `msg/text:code/sh-usage hl/flag:sh-usage` in errors (`yuio/cli.py:379`, `529`), with `flag` when a message puts it in backticks (`yuio/string.py:1757`), and with `role/flag`, `role/option`, `role/cmdoption` or `role/cli/flag` when a document names it (`yuio/doc.py:1249-1293`, `1314-1331`). All end at the `flag` key.
- **Subcommand names and collapsed-group prefixes are drawn as flags.** Both use `hl/flag:sh-usage` (`yuio/cli.py:3620`, `3650`, `2469`). In the usage line the subcommand slot is a metavar instead (`yuio/cli.py:3541-3549`).
- **The footnote marker** uses `msg/decoration:footnote` when narrow and `role/footnote` when wide (`yuio/doc.py:428-434`).
- **The default value** is over `code` when it comes from `default_desc` or `describe_value`, and not when it falls back to `ctx.repr` (`yuio/cli.py:1241-1252`).
- **Inline code** in a document is `role/code` (`yuio/md.py:936`); a backtick span in a message is `code` (`yuio/string.py:1759`).
- **The offending argument** gets `hl/error:sh-usage` as a base colour through `WithBaseColor` in the echoed line, and `SHU | hl/error:sh-usage` merged by hand in the underline (`yuio/parse.py:6230-6232`, `6250-6251`).
- **The config path** is over `code` in one error and over the flag tag in the other (4.11).
- **A flag colour applied twice.** `Flag.__colorized_str__` already applies `msg/text:code/sh-usage hl/flag:sh-usage` (`yuio/cli.py:377-381`), and four messages put a `Flag` object inside a tag with the same paths (`yuio/cli.py:2789-2790`, `2803-2804`, `2812-2813`, `2993-2995`).
- **A candidate list is coloured in one message and not in its sibling.** "Unknown flag X, can be ..." passes the candidates through `Or(color=...)` (`yuio/cli.py:2803-2807`); "Unknown flag X, did you mean %s?" passes the candidate as a bare string, so it has no colour (`yuio/cli.py:2789-2792`).
- **An unexpected positional is drawn as a flag**, and as a `repr` on top: `<c msg/text:code/sh-usage hl/flag:sh-usage>%r</c>` (`yuio/cli.py:2906`).

### 5.5 Other surprises

- **Three unrelated constructs are admonitions.** RST field-list items and definition-list items are built as `Admonition` nodes with kinds `field` and `definition` (`yuio/rst.py:788-805`), and any unknown directive becomes an admonition of kind `unknown-dir` (`yuio/doc.py:1100-1102`). The module docstrings say unknown directives render as un-highlighted code (`yuio/md.py:48`, `yuio/rst.py:49`).
- **List properties are parsed and then ignored.** `marker_kind` is read only by the RST parser to group items; the formatter never reads it, and never reads the bullet character (`yuio/doc.py:472-488`). A list written `1)` or `(1)` is printed as `1.`.
- **Links have no colour path.** A link is a terminal hyperlink around unstyled text (`yuio/doc.py:565-577`).
- **Help headings lose their level.** Every heading on the help screen uses `heading/section`, whatever its level (`yuio/cli.py:3373-3378`).
- **The help section is not visible to the theme.** All groups share one heading path (axis H2).
- **The location heading of a command-line error appears only when a flag is known.** `sep` is set only in the flag branch (`yuio/cli.py:528-531`); the metavar and config-path parts are collected but dropped when there is no flag (`yuio/cli.py:540-552`).
- **The inherited-options note ignores the current indent.** It is appended as a bare line with two literal spaces (`yuio/cli.py:3671-3672`); every other row is `self._indent + lead`.
- **The help-tail labels are drawn over a code colour.** "Alias:" and "Default:" sit over `msg/text:help/tail msg/text:code/sh-usage` (`yuio/cli.py:1087-1106`).
- **`help/tail`, `error/note` and `heading/note` are contexts that name no message tag.** They are used only by `yuio/cli.py:1087`, `3742`, `3743`.
- **Alias comments are dropped on the terminal.** `format_alias_flags` may return `(string, comment)`; the help tail keeps only the string (`yuio/cli.py:1096-1097`, `1631-1634`). Only Sphinx shows the comment (`yuio/ext/sphinx/autodoc.py:1042-1058`).
- **The CLI formatter changes the context it is given.** It sets `ctx.width` (`yuio/cli.py:3350`), and appends ":" to the heading node it is drawing (`yuio/cli.py:3371`).
- **`Cut` has no formatter method.** Dispatch is by class name (`yuio/doc.py:298-299`), and there is no `_format_Cut`; the parsers remove `Cut` nodes first (`yuio/doc.py:1514-1550`, `yuio/md.py:363`, `yuio/rst.py:334`).
- **An empty role name maps to `default`, which is not registered**, so it would read `role/unknown/default` (`yuio/doc.py:1204-1213`). Neither parser passes an empty name (`yuio/md.py:936`, `yuio/rst.py:1492`).
- **The two `menuselection_separator` decorations differ in spacing**: `" → "` in Unicode, `"->"` in ASCII (`yuio/theme.py:1509`, `1416`). The role strips the spaces around `-->` first (`yuio/doc.py:1371`).
- **Several decorations are empty by default**, so their colour paths paint nothing: `heading/section`, `heading/2`..`heading/6`, `admonition/title` (`yuio/theme.py:1392-1398`, `1406`).
- **Neither parser has tables.** There is no table node in `yuio/doc.py`; both module docstrings say tables are unsupported (`yuio/md.py:11`, `yuio/rst.py:11`).
- **`md.py` and `rst.py` read no theme path.** They only build nodes and store path strings in `HighlightedRegion.color` (section 7).

---

## 6. Full inventory

One row per lookup site. Sites that are the same lookup repeated on several lines share a row, and the row lists every line. Kinds:

- **colour** — a colour path is read here, or handed to a helper that reads it.
- **colour (stored)** — a path string is put into the document tree here and read later at `yuio/doc.py:553`.
- **decoration** — a decoration name is read.
- **base passed** — an already resolved colour is laid under something drawn elsewhere.
- **stripped** — colours are dropped.
- **other** — a value that picks a path later, or a symbol drawn with no lookup.

"SHU" in the last two columns means `msg/text:code/sh-usage`.

### 6.1 `yuio/doc.py`

| Site | Kind | Path | Dynamic values | What is drawn | Drawn inside |
| --- | --- | --- | --- | --- | --- |
| `doc.py:244` `Formatter._with_color` | colour | `{color}` | every value in the first table of 3.1 | a block's text colour, merged over its parent's | any block |
| `doc.py:268` `Formatter._with_indent` | colour | `{color}` | every value in the second table of 3.1, or `None` | the colour of an indent prefix | any block |
| `doc.py:302` `_format_Raw` | base passed | top of the colour stack | — | an already coloured string | any block; in practice the help tail under option help |
| `doc.py:311` `_format_Text` | base passed | top of the colour stack | — | inline content | paragraph, heading |
| `doc.py:335` `_format_ThematicBreak` | decoration | `thematic_break` | — | the break line | any container; also the top of a footnote container (`doc.py:446`) |
| `doc.py:336` `_format_ThematicBreak` | colour | `msg/decoration:thematic_break` | — | the break line | same |
| `doc.py:341` `_format_Heading` | colour | `msg/text:paragraph` | — | a heading drawn as a paragraph | any container with headings off |
| `doc.py:349` `_format_Heading` | decoration | `heading/{level}` | integer from 1 | heading prefix | any container |
| `doc.py:351` `_format_Heading` | colour | `msg/decoration:heading/{level}` | integer from 1 | heading prefix | any container |
| `doc.py:352` `_format_Heading` | colour | `msg/text:heading/{level}` | integer from 1 | heading text | any container |
| `doc.py:360` `_format_Paragraph` | colour | `msg/text:paragraph` | — | paragraph text | any container |
| `doc.py:371` `_format_ListItem` | decoration | `list` | — | the bullet; also the minimum width of a number marker | list |
| `doc.py:374` `_format_ListItem`, `doc.py:478-486` `_format_List` | other | none | `{n}.`, letters, roman numerals | the number marker | list |
| `doc.py:378` `_format_ListItem` | colour | `msg/decoration:list` | — | bullet or number marker | list |
| `doc.py:379` `_format_ListItem` | colour | `msg/text:list` | — | item body | list |
| `doc.py:384` `_format_Quote` | decoration | `quote` | — | quote prefix on every line | any container |
| `doc.py:387` `_format_Quote` | colour | `msg/decoration:quote` | — | quote prefix | any container |
| `doc.py:389` `_format_Quote` | colour | `msg/text:quote` | — | quote body | any container |
| `doc.py:395` `_format_Admonition` | decoration | `admonition/title` | — | title prefix on every title line | any container |
| `doc.py:397` `_format_Admonition` | colour | `msg/decoration:admonition/title/{type}` | the 17 kinds of axis D4 | title prefix | any container |
| `doc.py:403-405` `_format_Admonition` | colour | `msg/text:admonition/title/{type}` | the 17 kinds | title text; not merged with the colour stack | any container |
| `doc.py:416` `_format_Admonition` | decoration | `admonition/body` | — | body prefix on every body line | any container |
| `doc.py:419` `_format_Admonition` | colour | `msg/decoration:admonition/body/{type}` | the 17 kinds | body prefix | any container |
| `doc.py:423` `_format_Admonition` | colour | `msg/text:admonition/body/{type}` | the 17 kinds | body text | any container |
| `doc.py:430` `_format_Footnote` | colour | `role/footnote` | — | a footnote marker wider than 2 columns, on its own line | footnote container |
| `doc.py:432-434` `_format_Footnote` | colour | `msg/decoration:footnote` | — | a narrow marker used as the indent, or four spaces | footnote container |
| `doc.py:435` `_format_Footnote` | colour | `msg/text:footnote` | — | footnote body | footnote container |
| `doc.py:455-461` `_format_Code` | base passed | top of the colour stack as `default_color`; syntax `{syntax}` | any string (axis D6) | highlighted code; hl.py reads `msg/text:code/{syntax}` and `hl/{token}:{syntax}` | any container |
| `doc.py:463` `_format_Code` | decoration | `code` | — | code prefix, first line | any container |
| `doc.py:464` `_format_Code` | colour | `msg/decoration:code` | — | code prefix | any container |
| `doc.py:535` `_format_inline` | base passed | the inline colour received | — | a run of plain text | inline content |
| `doc.py:553` `_format_inline_HighlightedRegion` | colour | `{node.color}` | every value in the `HighlightedRegion` table of 3.1 | a highlighted run, merged over the inline colour around it | inline content |
| `doc.py:573-575` `_format_inline_LinkRegion` | other | none | — | ` [url]` after a link, in the inline colour, only without colour support | inline content |
| `doc.py:583` `_format_inline_DecorationRegion` | decoration | `{node.decoration_path}` | `menuselection_separator` | the decoration text, in the inline colour | inline content |
| `doc.py:1102` `_process_directive` | other | admonition kind `unknown-dir` | — | an unknown directive | any container |
| `doc.py:1116` `_process_code_directive` | other | code syntax `{arg}` | any string | a code block | any container |
| `doc.py:1134` `_process_admonition_directive` | other | admonition kind `{name}` | `attention caution danger error hint important note seealso tip warning` | an admonition | any container |
| `doc.py:1139` `_process_custom_admonition_directive` | other | admonition kind `admonition` | — | an admonition with a custom title | any container |
| `doc.py:1151-1160` `_process_version_directive` | other | admonition kind `{name}` | `versionadded versionchanged deprecated` | a version note | any container |
| `doc.py:1213` `_process_role` | colour (stored) | `role/unknown/{role}` | any role name not registered, `:` turned into `/` | role text | inline content |
| `doc.py:1273` `_process_simple_role` | colour (stored) | `role/{name}` | `flag code literal math abbr command dfn mailheader makevar mimetype newsgroup program regexp cve cwe pep rfc manpage kbd` | role text | inline content |
| `doc.py:1293` `_process_ref_role` | colour (stored) | `role/{name}` | `any doc download envvar keyword numref option cmdoption ref term token eq` | reference title | inline content |
| `doc.py:1308-1310` `_process_cli_cfg_role` | colour (stored) | `role/{name}` | `cli/cfg cli/field cli/obj cli/env cli/any` | config reference | inline content |
| `doc.py:1326-1329` `_process_cli_cmd_role` | colour (stored) | `role/{name}` | `cli/cmd cli/flag cli/arg cli/opt cli/cli` | command or flag reference | inline content |
| `doc.py:1339`, `1348` `_process_gui_label_role` | colour (stored) | `role/{name}` | `guilabel menuselection` | label text | inline content |
| `doc.py:1345` `_process_gui_label_role` | colour (stored) | `role/{name}/accelerator` | `guilabel menuselection` | the accelerator letter | inline content |
| `doc.py:1375` `_process_menuselection_role` | decoration (stored) | `menuselection_separator` | — | the separator between menu items | inline content |
| `doc.py:1376` `_process_menuselection_role` | colour (stored) | `role/{name}/separator` | `menuselection` | the separator | inline content |
| `doc.py:1380` `_process_menuselection_role` | colour (stored) | `{region.color}` | `role/menuselection`, `role/menuselection/accelerator` | a menu item | inline content |
| `doc.py:1403`, `1422` `_process_samp_role` | colour (stored) | `role/{name}` | `file samp` | literal text | inline content |
| `doc.py:1406` `_process_samp_role` | colour (stored) | `role/{name}/variable` | `file samp` | a `{variable}` part | inline content |

### 6.2 `yuio/md.py` and `yuio/rst.py`

Neither file reads a path. These rows are where they store one, or set a value that picks one.

| Site | Kind | Path | Dynamic values | What is drawn | Drawn inside |
| --- | --- | --- | --- | --- | --- |
| `md.py:783` `_InlineParser.run` | colour (stored) | `{colors}` joined by a space | `em`, `strong`, `em strong` | emphasised text | inline content |
| `md.py:798` `_InlineParser.run` | other | none | — | a link or an image shown as a link | inline content |
| `md.py:936` `_InlineParser._parse_code` | colour (stored) through `_process_role` | `role/{role}` or `role/unknown/{role}` | `code` for a bare backtick span, otherwise the MyST role name | inline code or a role | inline content |
| `md.py:962` `_InlineParser._parse_math` | colour (stored) through `_process_role` | `role/math` | — | inline math | inline content |
| `md.py:485-488` `_flush_Code` | other | code syntax `""` | — | an indented code block | any container |
| `md.py:546-555` `_flush_FencedCode` | other | directive `code-block` with argument `{syntax}`, or the MyST directive `{name}` | any string | a fenced code block or a directive | any container |
| `md.py:562-567` `_handle_line_Paragraph` | other | heading level `{level}` | 1, 2 | a setext heading | any container |
| `md.py:670-676` `_handle_line_Default` | other | heading level `{level}` | 1 to 6 | an ATX heading | any container |
| `md.py:707-713` `_handle_line_Default` | other | list kind | `NUMBER` or `None` | a list | any container |
| `rst.py:1189` `_InlineParser.run` | colour (stored) | `em` | — | emphasis | inline content |
| `rst.py:1191` `_InlineParser.run` | colour (stored) | `strong` | — | strong emphasis | inline content |
| `rst.py:1197` `_InlineParser.run` | other | none | — | a hyperlink reference | inline content |
| `rst.py:1201-1205` `_InlineParser.run` | colour (stored) | `role/footnote` | — | a footnote reference `[n]` | inline content |
| `rst.py:1383-1385` `_InlineParser._parse_inline_literal` | colour (stored) through `_process_role` | `role/code` | — | an inline literal | inline content |
| `rst.py:1490-1493` `_InlineParser._parse_interpreted_text` | colour (stored) through `_process_role` | `role/{role}` or `role/unknown/{role}` | the role name, or `literal` when none is given | interpreted text | inline content |
| `rst.py:426`, `430` `_process_title` | other | heading level `{level}` | 1, 2, 3... | a section title | any container |
| `rst.py:444` `_try_process_literal_text` | other | code syntax `text` | — | a literal block | any container |
| `rst.py:598` `_process_doctest_block` | other | code syntax `python` | — | a doctest block | any container |
| `rst.py:509-511` `_process_bullet_list`, `rst.py:578-580` `_try_process_numbered_list` | other | list kind and marker kind | bullet character; five enumerator kinds; three marker kinds | a list | any container |
| `rst.py:701-704` `_parse_footnote` | other | footnote marker `{auto_name}` | a label, a number, or a symbol | a footnote | footnote container |
| `rst.py:788-792` `_process_field_list` | other | admonition kind `field` | — | a field-list item | any container |
| `rst.py:801-805` `_process_def_list` | other | admonition kind `definition` | — | a definition-list item | any container |

### 6.3 `yuio/cli.py`

| Site | Kind | Path | Dynamic values | What is drawn | Drawn inside |
| --- | --- | --- | --- | --- | --- |
| `cli.py:352-354` `Argument.__colorized_str__` | base passed | `msg/text:code/sh-usage` | — | an argument's metavar | a message that formats an `Argument` |
| `cli.py:378-381` `Flag.__colorized_str__` | colour | `msg/text:code/sh-usage hl/flag:sh-usage` | — | a flag name | a message that formats a `Flag` (`cli.py:2790`, `2804`, `2813`, `2994-2995`) |
| `cli.py:519-522` `ArgumentError.to_colorable` | base passed | `msg/text:error` | — | the error message | command-line error |
| `cli.py:529` `to_colorable` | colour | `<c msg/text:code/sh-usage hl/flag:sh-usage>` | — | the flag in the location heading | command-line error, location heading |
| `cli.py:543` `to_colorable` | colour | `<c msg/text:code/sh-usage>` | — | the metavar in the location heading | location heading |
| `cli.py:549-550` `to_colorable` | colour | `<c msg/text:code/sh-usage hl/flag:sh-usage>` | — | the config path in the location heading | location heading |
| `cli.py:557-560` `to_colorable` | base passed | `msg/text:failure` | — | the location heading | command-line error |
| `cli.py:564-567` `to_colorable` | base passed | `msg/text:failure` | — | the whole message when there is no heading | command-line error |
| `cli.py:622` `_make_commandline` | other | `as_cli=True` | — | the command-line echo (rows for `parse.py:6213-6257`) | command-line error |
| `cli.py:1015` `Option.format_usage` | colour | `hl/flag:sh-usage` | — | the flag name of an option signature | usage line, help tail, "Help:" note |
| `cli.py:1043` `Option.format_metavar` | colour | `hl/punct:sh-usage` | — | space and brackets around metavars | usage line, flag row, "Help:" note |
| `cli.py:1050`, `1055`, `1064` `format_metavar` | other | none here; desc.py draws | — | each metavar | same |
| `cli.py:1087` `Option.format_help_tail` | colour | `msg/text:help/tail msg/text:code/sh-usage` | — | the help tail's labels and punctuation | option help |
| `cli.py:1089` `format_help_tail` | base passed | the colour from `1087` as the string's first colour | — | same | option help |
| `cli.py:1100` `format_help_tail` | base passed | the colour from `1087` | — | each alias | help tail |
| `cli.py:1107` `format_help_tail` | base passed | the colour from `1087` | — | the default value | help tail |
| `cli.py:1136` `Option.format_alias_flags` | colour | `hl/flag:sh-usage` | — | an alias flag | help tail |
| `cli.py:1163` `Option.format_default` | base passed | `code` | — | the default description, highlighted by `ctx.hl` | help tail |
| `cli.py:1242` `ParserOption.format_default` | base passed | `code` | — | the same | help tail |
| `cli.py:1248-1250` `ParserOption.format_default` | base passed | `code` | — | the default value as text from `describe_value`, highlighted by `ctx.hl` | help tail |
| `cli.py:1252` `ParserOption.format_default` | other | none; `ctx.repr` draws | — | the default value as a repr | help tail |
| `cli.py:1411` `BoolOption.format_alias_flags` | colour | `hl/flag:sh-usage` | — | alias and negative flags | help tail |
| `cli.py:1439` `BoolOption.format_alias_flags` | colour | `hl/punct:sh-usage` | — | `=` in `--flag={true\|false}` | help tail |
| `cli.py:1441` `BoolOption.format_alias_flags` | other | none here; desc.py draws | — | the choice `{true\|false}` | help tail |
| `cli.py:1449` `BoolOption.format_default` | base passed | `code` | — | the default description | help tail |
| `cli.py:1619` `ParseManyOption.format_alias_flags` | colour | `hl/flag:sh-usage` | — | the flag in `--flag='...'` | help tail |
| `cli.py:1622` same | colour | `hl/punct:sh-usage` | — | `=` | help tail |
| `cli.py:1624`, `1629` same | colour | `hl/str:sh-usage` | — | the two quotes | help tail |
| `cli.py:1626-1628` same | other | none here; desc.py draws | — | the metavar between the quotes | help tail |
| `cli.py:1827` `CountOption.format_metavar` | colour | `hl/flag:sh-usage` | — | `...` after a counting flag | usage line, flag row, "Help:" note |
| `cli.py:1961`, `1963` `VersionOption.process` | other | none | — | the version line | standard output |
| `cli.py:2093-2095` `CompletionOption.process` | colour | backtick span (`code`); `Or(...)` default `code` | — | the bad shell name; the list of shells | command-line error message |
| `cli.py:2130-2140` `CompletionOption._dump` | stripped | none | — | an option's help as plain text | completion data |
| `cli.py:2253` `HelpOption.process` | colour | `<c msg/text:code/sh-usage hl/flag:sh-usage>` | — | the bad help scope | command-line error message |
| `cli.py:2255-2257` `HelpOption.process` | colour | `Or(color="msg/text:code/sh-usage hl/flag:sh-usage")` | — | the allowed scope | command-line error message |
| `cli.py:2469` `_SubCommandOption.process` | colour | `<c msg/text:code/sh-usage hl/flag:sh-usage>` | — | the unknown subcommand | command-line error message |
| `cli.py:2471-2478` same | colour | `Or(color="msg/text:code/sh-usage hl/flag:sh-usage")` | — | the known subcommands | command-line error message |
| `cli.py:2717-2720` `CliParser._finalize` | colour | `Or(color="msg/text:code/sh-usage hl/flag:sh-usage")` | — | the flags of a required group | command-line error message |
| `cli.py:2746` `_finalize_unused_flag` | colour | `<c msg/text:code/sh-usage hl/flag:sh-usage>` | — | a missing required flag | command-line error message |
| `cli.py:2789` `_parse_long_flag` | colour | `<c msg/text:code/sh-usage hl/flag:sh-usage>` | — | an unknown flag; the suggested flag after it has no colour | command-line error message |
| `cli.py:2803` `_parse_long_flag` | colour | `<c msg/text:code/sh-usage hl/flag:sh-usage>` | — | an unknown flag | command-line error message |
| `cli.py:2805-2807` `_parse_long_flag` | colour | `Or(color="msg/text:code/sh-usage hl/flag:sh-usage")` | — | the candidate flags | command-line error message |
| `cli.py:2812` `_parse_long_flag` | colour | `<c msg/text:code/sh-usage hl/flag:sh-usage>` | — | an unknown flag | command-line error message |
| `cli.py:2860` `_detect_short_flag` | colour | `<c msg/text:code/sh-usage hl/flag:sh-usage>`, twice | — | an unknown short flag and the argument it is in | command-line error message |
| `cli.py:2867` `_detect_short_flag` | colour | `<c msg/text:code/sh-usage hl/flag:sh-usage>` | — | an unknown flag | command-line error message |
| `cli.py:2906` `_handle_positional` | colour | `<c msg/text:code/sh-usage hl/flag:sh-usage>` around `%r` | — | an unexpected positional | command-line error message |
| `cli.py:2993` `_eval_option` | colour | `<c msg/text:code/sh-usage hl/flag:sh-usage>`, twice | — | two conflicting flags | command-line error message |
| `cli.py:3063` `_check_nargs` | colour | `<c msg/text:code/sh-usage>` | — | a missing positional's metavar | command-line error message |
| `cli.py:3070` `_check_nargs` | colour | backtick spans (`code`) | — | `1` and `0` | command-line error message |
| `cli.py:3080-3086` `_check_nargs` | colour | `JoinStr(color="msg/text:code/sh-usage")` | — | missing positionals' metavars | command-line error message |
| `cli.py:3093` `_check_nargs` | colour | backtick spans (`code`) | — | expected and actual counts | command-line error message |
| `cli.py:3354` `_CliFormatter.__init__` | colour | `msg/text:code/sh-usage` | — | `self.base_color` | help screen, "Help:" note |
| `cli.py:3355` same | colour | `hl/prog:sh-usage`, merged over SHU | — | `self.prog_color` | same |
| `cli.py:3356` same | colour | `hl/punct:sh-usage`, merged over SHU | — | `self.punct_color` | same |
| `cli.py:3357` same | colour | `hl/metavar:sh-usage`, merged over SHU | — | `self.metavar_color` | same |
| `cli.py:3358` same | colour | `hl/flag:sh-usage`, merged over SHU | — | `self.flag_color` | same |
| `cli.py:3362` `_CliFormatter._format_Heading` | colour | `msg/text:paragraph` | — | a heading drawn as a paragraph | group help, option help, subcommand help |
| `cli.py:3371` same | other | none | — | `:` added to a level-1 heading | help screen |
| `cli.py:3373` same | decoration | `heading/section` | — | heading prefix, for every level | help screen |
| `cli.py:3375` same | colour | `msg/decoration:heading/section` | — | heading prefix | help screen |
| `cli.py:3376` same | colour | `msg/text:heading/section` | — | heading text | help screen |
| `cli.py:3381`, `3391` `_format_Heading`, `_format_SetIndentation` | other | `None` | — | the section indent | help screen |
| `cli.py:3396` `_format_Usage` | colour | `msg/text:heading/section` | — | the `Usage:` prefix | usage line |
| `cli.py:3398` `_format_Usage` | base passed | `self.base_color` | — | the space after the prefix | usage line |
| `cli.py:3406-3414` `_format_Usage` | other | syntax `sh-usage`; hl.py draws | — | custom usage text | usage line |
| `cli.py:3462` `_build_usage` | colour | `self.prog_color` | — | program name | usage line |
| `cli.py:3466`, `3471`, `3477`, `3497`, `3513`, `3530`, `3546` `_build_usage` | base passed | `self.base_color` | — | spaces between parts | usage line |
| `cli.py:3468` `_build_usage` | colour | `self.flag_color` | — | `<options>` | usage line |
| `cli.py:3479`, `3499`, `3509`, `3517`, `3521`, `3525`, `3539`, `3551` `_build_usage` | colour | `self.punct_color` | — | `(` `)` `[` `]` and the bar between group members | usage line |
| `cli.py:3501` `_build_usage` | colour | `self.flag_color` | — | `-` and merged short-flag letters | usage line |
| `cli.py:3486`, `3519` `_build_usage` | base passed | `self.base_color` | — | an option signature | usage line |
| `cli.py:3533` `_build_usage` | base passed | `self.base_color` | — | a positional's signature | usage line |
| `cli.py:3541-3545` `_build_usage` | base passed | `self.base_color` | — | the subcommand metavar | usage line |
| `cli.py:3548` `_build_usage` | colour | `self.metavar_color` | — | `...` after the subcommand metavar | usage line |
| `cli.py:3559`, `3570` `_format_HelpOpt` | colour | `self.flag_color` | — | short and long flags | flag row |
| `cli.py:3563` `_format_HelpOpt` | base passed | `self.base_color` | — | four spaces in place of a short flag | flag row |
| `cli.py:3568` `_format_HelpOpt` | colour | `self.punct_color` | — | `, ` | flag row |
| `cli.py:3575` `_format_HelpOpt` | base passed | `self.base_color` | — | the metavar part | flag row |
| `cli.py:3586`, `3588`, `3606`, `3608`, `3632`, `3634`, `3656`, `3658` row formatters | other | `None` | — | the indent that holds a row's description | every row |
| `cli.py:3594-3596` `_format_HelpArg` | base passed | `self.base_color` | — | a positional's metavar | positional row |
| `cli.py:3618` `_format_HelpSubCommand` | colour | `self.punct_color` | — | `, ` | subcommand row |
| `cli.py:3620` `_format_HelpSubCommand` | colour | `self.flag_color` | — | subcommand names | subcommand row |
| `cli.py:3648` `_format_CollapsedOpt` | colour | `self.punct_color` | — | `, ` | collapsed group row |
| `cli.py:3650` `_format_CollapsedOpt` | colour | `self.flag_color` | — | the flag prefix | collapsed group row |
| `cli.py:3670` `_format_InheritedOpts` | colour | `secondary_color` | — | the inherited-options note | row group |
| `cli.py:3682-3683` `_make_lead_padding` | base passed | `self.base_color` | — | padding after a row's lead | every row |
| `cli.py:3742` `_ShortUsageFormatter.__colorized_str__` | colour | `msg/text:error/note` | — | the base of the option help | "Help:" note |
| `cli.py:3743` same | colour | `msg/text:heading/note` | — | the `Help: ` label | "Help:" note |
| `cli.py:3744` same | colour | `msg/text:code/sh-usage` | — | the base of the signature | "Help:" note |
| `cli.py:3745` same | colour | `hl/punct:sh-usage`, merged over SHU | — | `, ` | "Help:" note |
| `cli.py:3746` same | colour | `hl/flag:sh-usage`, merged over SHU | — | flags | "Help:" note |
| `cli.py:3767` same | base passed | `code_color` | — | the metavar part | "Help:" note |
| `cli.py:3783` same | base passed | `note_color` | — | each line of the option help | "Help:" note |
| `cli.py:3799` `_parse_option_help` | other | none | — | the help tail, added as a `Raw` node | option help |

### 6.4 `yuio/app.py`

| Site | Kind | Path | Dynamic values | What is drawn | Drawn inside |
| --- | --- | --- | --- | --- | --- |
| `app.py:1271-1273` `App.run` | other | `theme=self.theme` | a `Theme` or `None` | — | the whole program |
| `app.py:1301` `App.run` | other | no tag | — | a command-line error | standard error |
| `app.py:1304`, `1307`, `1310` `App.run` | other | none; io.py sets the tag | — | an application or parsing error, an interrupt notice, an unexpected error with traceback | standard error |
| `app.py:1687-1693` `_PreScannedOption.process` | colour | `Or(...)` default `code` | — | the accepted values | command-line error message |
| `app.py:1716` `_PreScannedOption.format_alias_flags` | colour | `hl/flag:sh-usage` | — | `--color` or `--interactive` | help tail |
| `app.py:1719` same | colour | `hl/punct:sh-usage` | — | `=` | help tail |
| `app.py:1721-1722` same | other | none here; desc.py draws | — | the value choice | help tail |
| `app.py:1739`, `1759` `_ColorOption._PARSE_ERROR`, `_InteractiveOption._PARSE_ERROR` | colour | backtick span (`code`) | — | the bad value | command-line error message |

### 6.5 `yuio/parse.py`

Messages raised here are drawn inside a parsing error (1.C). When raised while options are parsed they are drawn inside a command-line error (1.B).

| Site | Kind | Path | Dynamic values | What is drawn | Drawn inside |
| --- | --- | --- | --- | --- | --- |
| `parse.py:751-753` `ParsingError.type_mismatch` | colour | backtick spans (`code`); `Or(...)` default `code` | — | expected types, actual type, the value | error message |
| `parse.py:762-764` same | colour | backtick span (`code`); `Or(...)` default `code` | — | the same without the value | error message for a secret |
| `parse.py:781-783` `ParsingError.to_colorable` | colour | backtick span (`code`) around the config path | — | the "In `path`:" line | parsing error |
| `parse.py:788` `ParsingError.to_colorable` | other | `as_cli=False` (default) | — | the source echo | parsing error |
| `parse.py:1894` `Regex.mapper` | colour | backtick spans (`code`) | — | the pattern and the value | error message |
| `parse.py:2134`, `2176`, `2788`, `2802`, `2849`, `2856`, `2892`, `2899`, `3080`, `3159`, `3228`, `3320`, `3327`, `3346`, `3432` in the `Int`, `Float`, `Decimal`, `Fraction`, `DateTime`, `Date`, `Time`, `TimeDelta`, `Seconds` parsers | colour | backtick spans (`code`) | — | the value and the type name in "Can't parse `value` as `type`" | error message |
| `parse.py:2137`, `2179`, `2220`, `2791`, `2805`, `2852`, `2859`, `2877`, `2885`, `2895`, `2902`, `2983`, `3083`, `3162`, `3231`, `3323`, `3330`, `3349`, `3367`, `3435` `fallback_msg` of the same parsers, plus `Bool` and `Json` | colour | backtick span (`code`) | — | the type name in "Can't parse value as `type`" | error message for a secret |
| `parse.py:2217` `Bool.parse_with_ctx` | colour | backtick spans (`code`) | — | the value, the type name, and the four accepted words | error message |
| `parse.py:2341-2344`, `2350-2353`, `2366-2369` `_EnumBase.parse_with_ctx`, `_EnumBase.parse_config_with_ctx` | colour | backtick spans (`code`); `Or(..., limit=10)` default `code` | — | the value, the enum name, the candidates | error message |
| `parse.py:2873`, `2881` `Fraction.parse_config_with_ctx` | colour | backtick spans (`code`) | — | `num/den` and the type name | error message |
| `parse.py:2979` `Json.parse_with_ctx` | colour | backtick spans (`code`) | — | the value and `JsonValue` | error message |
| `parse.py:3317` `TimeDelta._parse` | colour | backtick span (`code`) | — | `timedelta` | error message |
| `parse.py:3363` `TimeDelta._parse` | colour | backtick spans (`code`) | — | the value, the type name, the unknown unit | error message |
| `parse.py:3508-3510` `Path._validate` | colour | `<c path>`; `Or(...)` default `code` | — | the file path; the allowed extensions | error message |
| `parse.py:3540`, `3556`, `3573`, `3589`, `3605`, `3623`, `3639`, `3654`, `3670` `_validate` of `NonExistentPath`, `ExistingPath`, `File`, `ExistingFile`, `NonExistentFile`, `Dir`, `ExistingDir`, `NonExistentDir`, `GitRepo` | colour | `<c path>` | — | the file path | error message |
| `parse.py:4441`, `4459`, `4479`, `4589` `Tuple.parse_with_ctx`, `Tuple.parse_many_with_ctx`, `Tuple.parse_config_with_ctx`, `_DictElementParser.parse_config_with_ctx` | colour | backtick span (`code`) | — | the value | error message |
| `parse.py:4935` `Union._make_error` | colour | backtick span (`code`) | — | the alternative's description in "Trying as `X`:" | error message |
| `parse.py:4941` `Union._make_error` | colour | backtick span (`code`) | — | the value | error message |
| `parse.py:5110`, `5117`, `5126`, `5133` `_BoundImpl._validate` | colour | backtick spans (`code`) | — | the bound and the value | error message |
| `parse.py:5609-5613` `OneOf._validate` | colour | backtick span (`code`); `JoinRepr.or_(..., limit=10)` default `code` | — | the value; the allowed values | error message |
| `parse.py:5792-5794` `_WidgetResultMapper.mapper` | other | `err_region` | a span, or `None` | the wrong part of the typed text; widget.py draws | input widget |
| `parse.py:6082` `_PathRenderer.__colorized_str__` | colour | `msg/text:code/repr hl:repr` | — | the `$` root and key names | config path |
| `parse.py:6083` same | colour | `msg/text:code/repr hl/punct:repr` | — | `.`, `[`, `]`, `.<`, `>`, `, ` | config path |
| `parse.py:6090-6093` same | colour | whatever tags the description holds; `yuio.string.colorize` reads them | `"key of element #%(key)r"` (`parse.py:4600`, `4624`) | a key description | config path |
| `parse.py:6214-6216` `_CodeRenderer.__colorized_str__` | colour | `msg/text:code/sh-usage hl/punct:sh-usage` | — | the `$ ` prompt | command-line echo |
| `parse.py:6218` same | colour | `msg/text:code/text hl/punct:text` | — | the `> ` prompt | source echo |
| `parse.py:6228-6234` same | other | syntax `sh-usage`; `yuio.string.Hl` draws | — | the command line | command-line echo |
| `parse.py:6230-6232` same | base passed | `hl/error:sh-usage` | — | the offending argument | command-line echo |
| `parse.py:6238` same | colour | `msg/text:code/text` | — | text before and after the error | source echo |
| `parse.py:6243` same | colour | `hl/error:text`, merged over `msg/text:code/text` | — | the offending span | source echo |
| `parse.py:6247` same | other | `Color.NONE`, written in code | — | the line break | both echoes |
| `parse.py:6250` same | colour | `msg/text:code/sh-usage` | — | base of the underline | command-line echo |
| `parse.py:6251` same | colour | `hl/error:sh-usage`, merged over the line above | — | the `~` underline | command-line echo |
| `parse.py:6253` same | colour | `msg/text:code/text` | — | base of the underline | source echo |
| `parse.py:6254` same | colour | `hl/error:text`, merged over the line above | — | the `~` underline | source echo |

---

## 7. Coverage

### Searches run and their counts

| Search | cli.py | app.py | parse.py | doc.py | md.py | rst.py |
| --- | --- | --- | --- | --- | --- | --- |
| The floor pattern `get_color\|get_msg_decoration\|check_color\|set_color\(\|to_color\(\|color_path\|with_base_color\|base_color` (lines) | 57 | 2 | 11 | 15 | 0 | 0 |
| `_with_color(` call sites with a literal path | 2 | 0 | 0 | 7 | 0 | 0 |
| `_with_indent(` call sites with a literal path | 1 | 0 | 0 | 7 | 0 | 0 |
| `_with_indent(None, ...)` call sites | 11 | 0 | 0 | 0 | 0 | 0 |
| `<c ...>` tags in non-docstring strings | 16 tags on 14 lines | 0 | 10 | 0 | 0 | 0 |
| Backtick spans in message strings | 3 lines | 2 lines | 59 lines | 0 | 0 | 0 |
| `color=` passed to `Or` / `JoinStr` | 5 | 0 | 0 | 0 | 0 | 0 |
| `Or(` / `JoinRepr.or_(` with the default colour | 1 (plus 1 turned into plain text) | 1 | 7 | 0 | 0 | 0 |
| `HighlightedRegion(...)` constructions | 0 | 0 | 0 | 13 | 1 | 3 |
| `DecorationRegion(...)` constructions | 0 | 0 | 0 | 1 | 0 | 0 |
| `WithBaseColor(` | 3 | 0 | 1 | 0 | 0 | 0 |
| Highlighter calls (`get_highlighter`, `.highlight(`, `ctx.hl(`, `string.Hl(`) | 6 | 0 | 1 | 2 | 0 | 0 |
| `yuio.color.Color.` constants | 0 | 0 | 1 (`6247`) | 1 (`257`, the empty-stack default) | 0 | 0 |

Other searches:

- **Path-shaped literals.** I parsed each file with `ast`, dropped docstrings, and listed every string constant shaped like a path (`a/b`, `a:b`, several space-separated paths, and the single-word colour names of `BaseTheme`). This found two lookups the floor pattern also has but that are easy to miss as paths: `secondary_color` (`yuio/cli.py:3670`) and `code` (`yuio/cli.py:1163`, `1242`, `1249`, `1449`). It found no path held in a class attribute or module constant in these six files.
- **Context use.** `ctx\.(repr|str|hl|term|theme|width|with_settings)` in `cli.py`, `app.py`, `doc.py`: 13 lines that are not already floor lines, all placed in section 3.2 or 4.
- **Callers across the package.** I searched all of `yuio/` for `HighlightedRegion(`, `DecorationRegion(`, `Formatter(`, `_CliFormatter(`, `_CodeRenderer(`, `_PathRenderer(`, `_ShortUsageFormatter(`, `_HelpFormatter(`, `_Usage(`, `_SetIndentation`, `allow_headings`, the node constructors, the five `Option.format_*` hooks, and `yuio.doc.` / `yuio.md.` / `yuio.rst.`. Callers outside the six files: `yuio/string.py:3673`, `3681`, `3736`, `3745`; `yuio/io.py:3030-3033`, `3046-3049`; `yuio/ext/sphinx/autodoc.py:670-676`, `1015`, `1040`, `1078`, `1129`, `1155`.
- **Theme check.** I loaded `DefaultTheme` and tested every path in sections 5 and 6 for an exact key, for the keys it falls back through, and for whether it resolves to `Color.NONE`. I also compared the 45 registered roles and the 17 admonition kinds with the theme's keys.

### Reconciling with the floor

Every one of the 85 floor lines is in section 6: the 57 `cli.py` lines in 6.3, the 15 `doc.py` lines in 6.1, the 11 `parse.py` lines in 6.5, and the 2 `app.py` lines in 6.4. `md.py` and `rst.py` have none.

The floor pattern misses these forms, all now in section 6:

1. **Literal paths passed to `_with_color` and `_with_indent`**: 14 call sites in `doc.py` (`341`, `351`, `352`, `360`, `378`, `379`, `387`, `389`, `397`, `419`, `423`, `434`, `435`, `464`) and 3 in `cli.py` (`3362`, `3375`, `3376`). The pattern matches only the two `to_color` lines inside the helpers. This is where every `msg/text:...` and most `msg/decoration:...` document paths are.
2. **Paths stored in the tree**: 17 `HighlightedRegion(color=...)` sites and 1 `DecorationRegion(...)` site. All `role/...`, `em` and `strong` lookups come from these.
3. **Colour tags in message strings**: 26 tags.
4. **`color=` arguments to `Or` and `JoinStr`**: 5 sites.
5. **Backtick spans in message strings**: 64 lines. Each reads `code` or `flag` in `yuio/string.py:1756-1759`.
6. **Values that become path segments later**: admonition kind, heading level, code syntax, role name, `as_cli`.

### Limits

- I ran no tests and rendered nothing. Statements about what a path resolves to come from the theme tables and the lookup code, not from terminal output.
- Where this area calls `io.py`, `string.py`, `hl.py`, `desc.py` or `widget.py`, I recorded the call and its styling arguments and stopped. I read three things across that line to state facts correctly: the backtick rule (`yuio/string.py:1750-1763`), the `Or` / `JoinStr` default colour (`yuio/string.py:3237`, `3261`), and the tag that `Channel.info` sets (`yuio/io.py:2816`, `3127-3130`).
- `parse.py:1405` and `parse.py:6606` hold backticks inside `TypeError` / `RuntimeError` text. They are never colourised and are not in the inventory. The same holds for `cli.py:3040`.
- Custom `Option` subclasses and custom `DocParser` implementations outside `yuio/` can return any colours or node values. Section 3.1 lists the hooks.

### Outside every assigned area

These files have colour tags or draw output and are in no audit area I know of:

| File | Lines with `<c ...>` tags | Note |
| --- | --- | --- |
| `yuio/complete.py` | 29 | messages printed while installing completions; tags `note` and `path` |
| `yuio/config.py` | 7 | "Invalid config `<c path>`..." messages |
| `yuio/ext/ai/__init__.py` | 8 | `<c path>` messages |
| `yuio/scripts/showkey.py` | 2 | not read |
| `yuio/dbg.py` | 0 | draws the bug report; the floor pattern finds nothing in it |
