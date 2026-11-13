# Documenting apps, configs, fields & enums (`#:` comments, docstrings, help text)

How to document apps, configs, fields, flags, and enums, and what markup the text
may contain. This is the authoring surface for `--help` and, through the Sphinx
extension, generated docs. Field/group *behavior* knobs (`help`, `default_desc`,
`usage`, `help_group`) live in app-cli.md; enum-member docs in the JSON schema in
parse.md; the `cli:*` cross-reference roles and Sphinx-only conditional directives
in sphinx.md.

## Where documentation comes from

| Object | Documented by |
|---|---|
| App / subcommand description | the function's docstring (`App.description`); its first paragraph becomes `App.help`, the blurb shown when the command is listed as a subcommand |
| App epilog | `App.epilog` (an `app()`/`App()` kwarg) |
| Flag / positional (an `@app` parameter) | a preceding `#:` comment **only** |
| `Config` field | a preceding `#:` comment **or** a trailing string literal after the assignment |
| Enum member | same as a `Config` field — `#:` or trailing literal; the doc also flows into the JSON schema (parse.md) |

A `#:` block is contiguous lines on their own line immediately above the target; a
blank line or an inline `x  #: ...` breaks it. For a field or member documented
**both** ways, the trailing string literal wins. `field(help=...)` overrides any
`#:`/literal for that field. (`yuio.util.find_docs`, util.md.)

```python
@yuio.app.app
def main(
    #: Input file to process.
    input: pathlib.Path,
    /,
    #: Overwrite the output if it already exists.
    force: bool = False,
):
    """Convert INPUT to the output format."""
```

## Capitalize the text

Write docs as capitalized, punctuated sentences, like yuio's own built-in help
("Print this message and exit."). yuio does not auto-capitalize the text or lint
for it (the same convention as `AppError` messages, app-cli.md).

## Syntax: RST by default, Markdown via `doc_format`

The default markup is RST. Set `doc_format="md"` on the **root** app to author in
Markdown/MyST instead; subcommands ignore their own `doc_format`. The chosen format
parses `description`, `epilog`, and every field `help`/`#:`, for both `--help` and
Sphinx (`App.doc_format`, app-cli.md).

## Supported markup

yuio ships its own small parsers, not full docutils or CommonMark. Unsupported
block constructs degrade to a plain paragraph; an unknown directive renders as a
plain admonition and an unknown role as a doc reference.

**RST (`yuio.rst`, default) — supported:** headings; bullet, numbered, definition,
and field lists; literal, line, and quote blocks; doctest blocks; directives and
roles (enumerated below); hyperlink targets; footnotes; thematic breaks; inline
emphasis, strong, literal, and hyperlink references.
**RST — not supported:** tables and option lists (both fall back to a plain
paragraph). Substitution references `|x|` and inline internal targets `` _`x` ``
parse but have no effect.

**Markdown/MyST (`yuio.md`, `doc_format="md"`) — supported:** ATX and Setext
headings; bullet and numbered lists; fenced and indented code; quote blocks; inline
links and link reference definitions; images `![alt](url)` (rendered as a link
showing the alt text); thematic breaks; emphasis and strong; inline code; inline
math `$...$`; MyST roles `` {role}`text` `` and MyST directives (both enumerated
below).
**Markdown — not supported:** tables (fall back to a paragraph); raw HTML and
autolinks (`<...>` renders as literal text); CommonMark's two-trailing-space hard
break (use a backslash before the newline).

## Inline code and references

Both formats share one role table, so the same roles work in RST and MyST — only
the plain-backtick spelling differs:

| Write | RST | Markdown/MyST | Renders as |
|---|---|---|---|
| A literal value, filename, or shell word | `` ``value`` `` | `` `value` `` | `code` |
| A CLI flag, unlinked | `` :flag:`--force` `` | ``{flag}`--force` `` | `flag` |
| A cross-reference resolved by Sphinx | `` :cli:flag:`--force` `` | ``{cli:flag}`--force` `` | `flag`, linked in Sphinx |

In RST a **single**-backtick span is the `literal` role, which renders as
*emphasis*, not code — always double the backticks for values. In Markdown the
single backtick is the code span, and there is no double-backtick form.

```python
#: Print diff to ``stdout`` instead of writing. Implies :cli:flag:`--diff`.
```

Every `cli:*` role also works standalone in `--help`, styled but unresolved.
Cross-reference roles: `cli:cmd`, `cli:flag`, `cli:arg`, `cli:opt`, `cli:cli` for
command-line objects; `cli:cfg`, `cli:field`, `cli:obj`, `cli:env`, `cli:any` for
config objects — target syntax and resolution rules in sphinx.md.

## Supported directives and roles

`--help` and the Sphinx build run the same parser, so everything below is
recognized in both.

**Directives:** `code-block`/`sourcecode`/`code`; the admonitions `attention`,
`caution`, `danger`, `error`, `hint`, `important`, `note`, `seealso`, `tip`,
`warning`, plus generic `admonition`; `versionadded`/`versionchanged`/
`deprecated`; and the dual-mode conditionals `if-sphinx`, `if-not-sphinx`,
`if-opt-doc`, `if-not-opt-doc`, `cut-if-not-sphinx` (sphinx.md).

**Styling roles** (render their text, resolve nothing): `flag`, `code`,
`literal`, `math`, `abbr`, `command`, `dfn`, `mailheader`, `makevar`, `mimetype`,
`newsgroup`, `program`, `regexp`, `cve`, `cwe`, `pep`, `rfc`, `manpage`, `kbd`,
plus `guilabel`/`menuselection` (`&` marks an accelerator, `-->` a separator) and
`file`/`samp` (`{braces}` mark a variable part).

**Reference roles** (accept `` `title <target>` ``): `any`, `doc`, `download`,
`envvar`, `keyword`, `numref`, `option`, `cmdoption`, `ref`, `term`, `token`,
`eq`, and the `cli:*` family above.
