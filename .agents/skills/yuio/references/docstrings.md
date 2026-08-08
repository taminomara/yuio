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
and field lists; literal, line, and quote blocks; doctest blocks; directives
(`code-block`, admonitions, `versionadded`/`versionchanged`/`deprecated`);
hyperlink targets; footnotes; thematic breaks; inline emphasis, strong, literal,
roles, and hyperlink references.
**RST — not supported:** tables and option lists (both fall back to a plain
paragraph). Substitution references `|x|` and inline internal targets `` _`x` ``
parse but have no effect.

**Markdown/MyST (`yuio.md`, `doc_format="md"`) — supported:** ATX and Setext
headings; bullet and numbered lists; fenced and indented code; quote blocks; inline
links and link reference definitions; images `![alt](url)` (rendered as a link
showing the alt text); thematic breaks; emphasis and strong; inline code; inline
math `$...$`; MyST roles `` {role}`text` ``; MyST directives (admonitions,
`code-block`, the conditional directives below).
**Markdown — not supported:** tables (fall back to a paragraph); raw HTML and
autolinks (`<...>` renders as literal text); CommonMark's two-trailing-space hard
break (use a backslash before the newline).

## Roles and Sphinx-only directives

The standalone `` :flag:`--flag` `` role styles inline flag text and renders in
`--help`. The `cli:*` cross-reference roles (`:cli:flag:`, `:cli:field:`,
`:cli:cfg:`, ...) and the dual-mode conditional directives (`if-sphinx`,
`if-not-sphinx`, `cut-if-not-sphinx`, `if-opt-doc`, `if-not-opt-doc`) target the
Sphinx build — see sphinx.md. A CLI that never builds Sphinx docs needs none of
them; in `--help` the `cli:*` roles render as styled text without resolving to
links.
