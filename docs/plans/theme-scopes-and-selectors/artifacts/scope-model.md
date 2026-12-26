# Scope Model: How Yuio Names Its Own Scopes

Yuio's built-in scopes follow five rules, and every entry of today's default theme has a place under them. The
maintainer accepted the rules and this vocabulary on 2026-11-30
([D34](decision-log.md#d34-built-in-names-follow-five-rules)).

The names are a first cut. Their spelling belongs to OI-4 of the specification, and the entry-by-entry record that
[D15](decision-log.md#d15-scope-and-slot-names-come-from-an-audit) asks for is still owed. The last section says what
remains.

The evidence is the inventory in [scope-audit/](scope-audit/), taken at commit `297e775`. Its five reports cover
widgets, messages and logging, string formatting and highlighters, command-line help and documents, and what the
documentation says about paths.

## The five rules

1. **A name says what a thing is.** It never says where the thing is drawn or which variant it is. A name means the
   same thing wherever it appears.
2. **A variant, a state and anything from run-time data is an attribute.** A message's tag, a heading's level, a task's
   status and a log record's level are attribute values. So are a log field's name, a document role's name and a
   notice's kind, because a document or a caller supplies them. A narrower kind that code names is different: it nests
   inside the broader one, as each step of a token name does. So a hexadecimal literal is `lit num hex`, and an escape
   inside a string is `str esc`.
3. **Place is nesting, and only nesting.** A component opens its own scope and never names its container. A container
   may wrap a child in a scope that says what role the child plays, as `search` does around the input of a search
   row.
4. **A block's own colour is its text, and its leading glyph is `marker`.** There is no `text` part. The glyph's value
   is a slot read in the block. Its colour is the `marker` leaf inside the block.
5. **Inline spans reuse the colour names.** A backtick span, a usage token and a document role that are all flags open
   `flag`. No block or part may take a colour's name for something else.

## The vocabulary

Bracketed words are attribute names. `>` shows what sits inside what.

```
msg[tag]                 a message: info, warning, error, success, failure, or a caller's tag
  marker
heading[level]           io.heading, document headings, help sections, help-menu groups
  marker
question                 one scope for the widget form and the plain form
  marker  details  hint  default  answer
  msg[tag=error]         the line after a bad answer
hr[weight]
task[status]
  marker  sep  progress  aside
  bar > done, pending
  pane                   the messages shown under a task; holds msg
log[level]
  field[name]
traceback
  heading  message
  frame[origin] > path  lineno  func  error  hl[syntax=py]
hl[syntax]               highlighted code, usage lines, value hints, reprs
  kwd  punct  comment  key  anchor  prog  flag  metavar  value  meta  added  removed
  str > esc, prefix
  lit > builtin, date, num > dec, hex, oct, bin
  type > builtin, user
  doctest_marker > start, continue
  param  space           in a repr only
doc
  heading[level]  paragraph  break  footnote > marker
  list > item > marker
  quote > marker
  admonition[kind] > title > marker
                   > body > marker
  codeblock > marker, hl[syntax]
  role[name] > accelerator, variable, sep
  link
widget
  input > marker  placeholder  esc  error
  grid > option[active][selected][kind] > marker  prefix  suffix  aside
       > status > number
  search > input
  help-bar > action > kbd[key], sep
           > hint
  help-menu > marker  heading  search
            > action > kbd[key], sep
cli-help
  usage > hl[syntax=sh-usage]
  heading[level]
  row > hl[syntax=sh-usage]  doc  tail
cli-error
  echo > marker  hl[syntax=sh-usage]  error
  msg[tag=error]
  help > heading  doc

spans, anywhere:  code  flag  path  kbd  note  em  strong  gui  error  more
```

Four names are parts that play the same role in every block: `marker` is the leading glyph, `sep` is a separator
between items, `heading` is a title line, and `aside` is a remark attached to a thing.

### Attributes

| Scope | Attribute | Values | Set of values |
| --- | --- | --- | --- |
| `msg` | `tag` | `info`, `warning`, `success`, `error`, `failure`, or a caller's tag | open |
| `heading` | `level` | a number from 1 | open |
| `hr` | `weight` | `0`, `1`, `2`, or a caller's value | open |
| `hl` | `syntax` | the highlighter's canonical name, such as `py` or `sh-usage`; `repr` for values | open |
| `task` | `status` | `pending`, `running`, `done`, `error` | closed |
| `log` | `level` | the record's level name in lower case | open |
| `field` | `name` | the name of a log record's field | open |
| `frame` | `origin` | `usr`, `lib` | closed |
| `admonition` | `kind` | 17 kinds from the shipped parsers, or a document's own | open |
| `role` | `name` | 45 registered roles, or a document's own | open |
| `option` | `active` | `yes` on the option under the cursor | closed |
| `option` | `selected` | `yes` or `no` where options can be ticked; absent elsewhere | closed |
| `option` | `kind` | a completion's colour tag, such as `dir` or `exec` | open |
| `kbd` | `key` | a key's name, or a character | open |

### Slots

Slot names here are descriptions. A slot is an object with no name of its own, and the kinds are those of
[D26](decision-log.md#d26-a-slot-is-a-typed-property-that-rules-set-on-scopes) and
[D35](decision-log.md#d35-a-gradient-is-a-slot-laid-over-the-scopes-colour).

| Slot | Kind | What it replaces |
| --- | --- | --- |
| marker | text | every per-block decoration key: message tags, headings, questions, inputs, list bullets, quote and code prefixes |
| check mark | text | the selected and deselected marks of an option |
| key label | text | the 30 key and modifier labels of the help bar |
| separator | text | the separator of a menu-selection role |
| break | text | the thematic break |
| overflow | single cell | the one mark for "something was left out" |
| spinner | run of frames | the spinner pattern |
| the bar's parts | text and single cells | the five progress-bar keys |
| gradient | gradient | the start and end colours of the bar's done and pending parts |
| ruler | a ruler's parts | the seven keys of each ruler weight |

## Where today's entries go

A script matched every entry of the default theme against the families below on 2026-11-30: 285 colour entries and
77 decoration keys, with none left over. Each row is a family, so it shows the shape of the chain and not every chain.
The outermost scopes are left out where they do not matter: a widget's parts sit under `widget`, and a document's
blocks under `doc`.

### Colours

| Today | In the model | Note |
| --- | --- | --- |
| `heading_color`, `primary_color`, `accent_color`, `accent_color_2`, `secondary_color`, `error_color`, `warning_color`, `success_color`, `critical_color`, `low_priority_color_a`, `low_priority_color_b` | the same names in the colours table |  |
| `code`, `note`, `strong`, `em`, `path`, `flag`, `kbd`, `gui` | the same names in the colours table; each is also a span |  |
| styles and foregrounds (`bold`, `dim`, `red`, ...) | the same names in the colours table |  |
| `term/{name}` | `term_{name}` in the colours table | Renamed to plain words. Their only reader today is the bar's gradient. |
| `msg/decoration` | `marker` |  |
| `msg/decoration:heading` | `heading marker` |  |
| `msg/decoration:thematic_break` | `break` |  |
| `msg/text:thematic_break` | removed | Nothing reads it. |
| `msg/text:code` | `hl` | `msg/text:code/{syntax}` becomes `hl[syntax={syntax}]`. |
| `msg/text:heading` | `heading` |  |
| `msg/text:heading/1` | `heading[level=1]` |  |
| `msg/text:heading/section` | `cli-help heading` |  |
| `msg/text:heading/note` | `cli-error help heading` | The `Help:` label. |
| `msg/text:error/note` | `cli-error help` |  |
| `msg/text:help/tail` | `cli-help tail` |  |
| `msg/text:question`, `menu/text:question` | `question` | One scope for both forms. |
| `msg/text/details:question`, `menu/text/details:question` | `question details` |  |
| `msg/text:{tag}` | `msg[tag={tag}]` |  |
| `msg/text:admonition/{part}` | `admonition {part}` | `{part}` is `title` or `body`. |
| `msg/text:admonition/{part}/{kind}` | `admonition[kind={kind}] {part}` |  |
| `log/{field}` | `log field[name={field}]` |  |
| `log/{field}:{level}` | `log[level={level}] field[name={field}]` | `colMessage` mirrors `message` and `levelno` mirrors `levelname` today. |
| `task` | `task sep` | Today it colours the separators and is the fallback for every part. |
| `task/heading` | `task` | The message is the task's own text. |
| `task/decoration` | `task marker` |  |
| `task/decoration:{status}` | `task[status={status}] marker` |  |
| `task/progress` | `task progress` |  |
| `task/comment` | `task aside` |  |
| `task/log` | `task pane` |  |
| `task/progressbar/{part}` | `bar {part}` | `{part}` is `done` or `pending`. |
| `task/progressbar/done/start`, `.../end` | the gradient slot, set for `bar done` |  |
| `hl/{token}` | `{token}` | Each `/` step of a token name nests, so `hl/str/esc` is `str esc`. |
| `hl/flag` | no rule | The token opens `flag`, which is a colour name. |
| `hl/error` | `error` |  |
| `hl/{token}:sh-usage` | `hl[syntax=sh-usage] {token}` |  |
| `tb/heading` | `traceback heading` |  |
| `tb/message` | `traceback message` |  |
| `tb/frame/lib` | `frame[origin=lib]` |  |
| `tb/frame/usr/file/module`, `.../line`, `.../path` | `frame func`, `frame lineno`, `frame path` |  |
| `tb/frame/usr/code` | `frame hl` |  |
| `tb/frame/usr/highlight` | `frame error` | The caret line. |
| `tb/frame/lib/...` (five aliases of the `usr` entries) | no rule | The `frame` rules above apply whatever the origin. |
| `menu/text` | `widget` |  |
| `menu/text/heading` | `widget heading` |  |
| `menu/text:question/error` | `question msg[tag=error]` |  |
| `menu/text/help_info:help` | `help-bar hint` | An entry with no keys. |
| `menu/text/help_msg:help` | `help-bar action` | An entry with keys. |
| `menu/text/help_key:help` | `help-bar kbd` |  |
| `menu/text/help_sep:help` | `help-bar sep` |  |
| `menu/text/help_key:help_menu` | no rule | The key opens `kbd`, which is a colour name. |
| `menu/text/help_sep:help_menu` | `help-menu sep` |  |
| `menu/text/esc` | `input esc` |  |
| `menu/text/error` | `input error` |  |
| `menu/text/placeholder` | `input placeholder` |  |
| `menu/text/comment` | `option aside` |  |
| `menu/text/comment:choice/{status}/{tag}` | `option[kind={tag}] aside` |  |
| `menu/text:choice/active` | `option[active=yes]` |  |
| `menu/text:choice/active/selected` | `option[active=yes][selected=yes]` |  |
| `menu/text:choice/normal/selected` | `option[selected=yes]` |  |
| `menu/text:choice/normal/{tag}` | `option[kind={tag}]` |  |
| `menu/text/{part}:choice/normal` | `option {part}` | `{part}` is `prefix` or `suffix`. |
| `menu/text/{part}:choice/normal/selected` | `option[selected=yes] {part}` |  |
| `menu/text/{part}:choice/active` | `option[active=yes] {part}` |  |
| `menu/text/{part}:choice/active/selected` | `option[active=yes][selected=yes] {part}` |  |
| `menu/text:choice/status_line` | `grid status` |  |
| `menu/text:choice/status_line/number` | `grid status number` |  |
| `menu/decoration` | `widget marker` |  |
| `menu/decoration/comment` | no rule | The brackets round an aside open `punct`. |
| `menu/decoration:question` | `question marker` |  |
| `menu/decoration:question/error` | `question msg[tag=error] marker` |  |
| `menu/decoration:choice/normal` | `option marker` |  |
| `menu/decoration:choice/normal/selected` | `option[selected=yes] marker` |  |
| `menu/decoration:choice/active/selected` | `option[active=yes][selected=yes] marker` |  |
| `role/unknown` | `role` | The general rule; a role with no rule of its own gets it. |
| `role/cli/{kind}` | `role[name=cli:{kind}]` |  |
| `role/{name}` | `role[name={name}]` |  |
| `role/{name}/{part}` | `role[name={name}] {part}` | `{part}` is `accelerator` or `variable`. |

### Decorations

| Today's key | Slot | Read in | Coloured with |
| --- | --- | --- | --- |
| `heading/section` | marker | `cli-help heading` | `marker` |
| `heading/{level}` | marker | `heading[level={level}]` | `marker` |
| `question`, `menu/question/decoration` | marker | `question` | `marker` |
| `menu/question/decoration_error` | marker | `question msg[tag=error]` | `marker` |
| `task` | marker | `task` | `marker` |
| `task/log` | marker | `task pane` | `marker` |
| `thematic_break` | break | `break` | the scope itself |
| `list` | marker | `list item` | `marker` |
| `quote` | marker | `quote` | `marker` |
| `code` | marker | `codeblock` | `marker` |
| `admonition/{part}` | marker | `admonition {part}` | `marker` |
| `overflow` | overflow | every scope | the text it cuts, or `more` |
| `progress_bar/{part}` | the bar's parts | `bar` | `bar`, `done`, `pending` |
| `spinner/pattern` | spinner | `task` | `marker` |
| `spinner/static_symbol` | see "What the mapping exposed" | `task` | `marker` |
| `menuselection_separator` | separator | `role[name=menuselection]` | `sep` |
| `hr/{weight}/{part}` (seven parts) | ruler | `hr[weight={weight}]` | the scope itself |
| `menu/choice/decoration/active_item` | marker | `option[active=yes]` | `marker` |
| `menu/choice/decoration/selected_item`, `.../deselected_item` | check mark | `option[selected=yes]`, `option[selected=no]` | `marker` |
| `menu/input/decoration` | marker | `input` | `marker` |
| `menu/input/decoration_search` | marker | `search input` | `marker` |
| `menu/help/decoration` | marker | `help-menu` | `marker` |
| `menu/help/key/{key}` | key label | `kbd[key={key}]` | `kbd` |

## Words that are split

Each of these words means two or more unrelated things in today's paths.

| Word | Meanings today | In the model |
| --- | --- | --- |
| `code` | an inline span; a code block; a decoration | the span keeps `code`; highlighted code is `hl`; the document block is `codeblock` |
| `error` | a message tag, a task status, a log level, a notice kind; an offending span; a question's error line | the first four are attribute values; the span keeps `error`; the line is `msg[tag=error]` inside `question` |
| `heading` | a heading; a task's message | the task's message is the task's own text |
| `comment` | a code comment; the remark after a completion; the step text after a task | the token keeps `comment`; the other two are `aside` |
| `key` | a mapping key in YAML and TOML; a keyboard key | the token keeps `key`; a keyboard key is `kbd`, which is already a colour |
| `help` | a widget's help bar; the help screen; command-line help; the `Help:` note of an error | `help-bar`, `help-menu`, `cli-help`, and `help` inside `cli-error` |
| `note` | an inline span; a notice kind; the `Help:` note | the span keeps `note`; the kind is an attribute value; the note is `help` inside `cli-error` |
| `item` | a list item; an option in a grid | `item` and `option` |
| `log` | a log record; the messages shown under a task | the record keeps `log`; the other is `pane` inside `task` |
| `menu` | every widget; the menu-selection role | `widget`; the role is `role[name=menuselection]` |
| `decoration` | a block's glyph; the colour of that glyph | the glyph is a slot; its colour is `marker` |

## What the mapping exposed

These are details the entry-by-entry record has to settle. None of them changes the rules.

- **A finished task has two glyphs.** The live row draws the spinner's static symbol and the printed line draws the
  task decoration, and their defaults differ (`⣿` and `> `). Keeping the look needs two values, told apart by where
  the task is drawn or by a second slot.
- **Rules for an option depend on their order.** Active, selected and kind are independent now, so several rules with
  the same number of conditions match one option. Their order in the default theme has to reproduce today's look,
  including that the option under the cursor loses its kind colour.
- **Two attributes are on-off states.** `active` and `selected` are spelled `yes` and `no`. The deselected mark needs
  `selected=no`, so a test for presence alone would not replace the values.
- **A log record has mirrored fields.** `colMessage` mirrors `message`, and `levelno` mirrors `levelname`. Either the
  default theme writes each rule twice, or the formatter opens one name for both.
- **The terminal colour names have one reader.** The 16 `term_{name}` colours exist to feed the bar's gradient.
- **The syntax attribute holds the canonical name.** That is `py`, not `python`, and today's documentation shows the
  wrong one. Values are highlighted under the pseudo-syntax `repr`.
- **Some scopes have no rule in the default theme.** Code reads paths today that the theme never defined: a paragraph,
  a list item's text, a quote, a footnote, the literal text of a log line, the hidden-tasks row, and three repr tokens.
  They become scopes that a theme can style and the default theme leaves alone.
- **Some glyphs never go through the theme.** The help bar draws ` • ` on ASCII terminals too, and "something was left
  out" is drawn five ways. Which of these become slot values is not settled.

## What is still owed

[D15](decision-log.md#d15-scope-and-slot-names-come-from-an-audit) lists what completes the audit. The inventory, the
naming rules and the family-level table above are done. These are not:

- The entry-by-entry record: each entry's whole chain and what today's default theme produces for it on each kind of
  terminal, captured before the change, in a form a test can read.
- Each slot's kind, whether empty text fits it, the scope it is read in, the leaf it is coloured with, and where it is
  imported from.
- The check that each contextual rule in the default theme has more conditions than every general rule it has to beat.
- The published reference.
