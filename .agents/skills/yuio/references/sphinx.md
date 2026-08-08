# Sphinx docs & dual-mode docstrings (`yuio.ext.sphinx`)

## Sphinx extension (`yuio.ext.sphinx`)

```python
# conf.py
extensions = ["yuio.ext.sphinx"]
```

Registers a `cli` domain with two separate namespaces for the same
documented object: **cfg** (its Python name, e.g. `main.quiet`) and **cmd**
(its CLI-visible name, e.g. `my-app --quiet`) — flags/commands are looked up
by cmd name, configs/fields by cfg (dotted) name.

The directive you actually write by hand is `cli:autoobject`; the other
`cli:*` directives below are its generated targets (write them directly only
for hand-documented CLIs with no live Python object to point at):

```rst
.. cli:autoobject:: mypkg.cli.main
    :prog: my-app
    :subcommands:
```

- Argument is a dotted Python path to an `App`, a `Config` class, an `Enum`
  class, or a field/enumerator reachable from one of those; `.` traverses
  attributes/fields, `#` traverses into subcommands:
  `mypkg.app#process.inputs` documents field `inputs` of subcommand
  `process` on app `mypkg.app`. Prefix with `module.path:` to hint where the
  module ends: `mypkg.cli:main.timeout`.
- `:subcommands:` — also recurse into and document every subcommand.
- `:prog: <name>` — override the root program name (needed when documenting
  a command directly, not its top-level `App`).
- `:flags:`/`:flag-prefix: <str>` and `:env:`/`:env-prefix: <str>` — only
  apply when documenting a `Config`: turn on generation of flag/env
  field-lists for its fields, with the given prefix.
- `:name:`, `:display-name:`, `:parent-command:`, `:annotation:` — shared
  with the manual directives below.
- `:by-name:`/`:no-by-name:`/`:to-dash-case:`/`:no-to-dash-case:` — override
  how an enum's members are named in the docs; default falls back to the
  enum's own `__yuio_by_name__`/`__yuio_to_dash_case__` markers
  (parse.md).

Manual/generated-target directives: `.. cli:command:: cmd-name`,
`.. cli:flag:: -f, --flag <metavar>`, `.. cli:argument:: <metavar>`,
`.. cli:config:: Name`, `.. cli:field:: name: type = default`,
`.. cli:envvar:: NAME: type = default`. Inside a directive body, associate
flags/env-vars/default via RST field-list syntax: `:flag --example:`,
`:flag-alias --example={true|false}:`, `:env APP_EXAMPLE:`, `:default:`.

The `cli` domain registers 11 roles:

| namespace | roles | targets |
|---|---|---|
| cmd | `cli:cmd`, `cli:flag`, `cli:arg`, `cli:opt`, `cli:cli` | commands / flags / arguments (`opt` = flag-or-argument, `cli` = any of the three) |
| cfg | `cli:cfg`, `cli:field`, `cli:obj` | configs / fields / (`obj` = either) |
| env | `cli:env` | environment variables |
| any | `cli:any` | searches cfg only if target is a dotted-identifier shape (`_SIG_RE`), then cmd, then env (`domain.py:1086-1089`) |
| — | `cli:_auto` | internal; not hand-written |

Runtime order is cfg-then-cmd-then-env, gated on `_SIG_RE`.

Plus a standalone `:flag:` role (outside the domain, no cross-reference)
for inline flag-styled text: `` :flag:`--flag` ``. Prefer the specific-namespace
role when you know which one you mean; reach for `cli:any`/`cli:obj` only
when you don't, and expect a "duplicate/ambiguous reference" build warning
if the name collides across namespaces. Target modifiers follow standard
Sphinx xref syntax: `` :cli:field:`~Config.field` `` shows only the last
path component; a leading `.`/`. ` searches from the current object first.

See config.md for `Config.to_json_schema`/JSON-schema doc
generation and wiring a `write-started`-hook drift check into the Sphinx
build.

## Dual-mode docstrings (conditional-content directives)

Author help text once; it renders differently under `--help` (parsed by
yuio's own `doc.DocParser`) vs. under Sphinx (parsed by the directives
`yuio.ext.sphinx.setup` registers). Works inside `#:` field docs,
class/function docstrings, `App.description`, and `App.epilog`:

| directive | `--help` | Sphinx |
|---|---|---|
| `.. if-sphinx::` | dropped | kept |
| `.. if-not-sphinx::` | kept | dropped |
| `.. if-opt-doc::` | kept | kept only inside a command/flag/argument's own docs, dropped inside a bare config/field doc |
| `.. if-not-opt-doc::` | dropped | the inverse of `if-opt-doc` |
| `.. cut-if-not-sphinx::` | truncates the rest of the docstring | no effect (content after it still renders) |

```python
class ContainerConfig(yuio.config.Config):
    #: .. if-opt-doc::
    #:
    #:      Maximum CPU cores the container can use.
    #:
    #:      Default is set via :cli:field:`config.default_container_config.cpu`.
    #:
    #: .. if-not-opt-doc::
    #:
    #:      Default value for maximum CPU cores the container can use.
    cpu: yuio.ty.PosFloat = yuio.app.field(default=1.0, default_desc="")
```

```python
@yuio.app.app(...)
def main(
    #: .. if-sphinx::
    #:
    #:      See :cli:cfg:`config documentation <config>` for details.
    #:
    #: .. if-not-sphinx::
    #:
    #:      See `config documentation`__ for details.
    #:
    #:      __ https://example.com/docs
    config: GlobalConfig = yuio.config.field(...),
): ...
```

To avoid a `cut-if-not-sphinx` on every field of one config, set
`__yuio_short_help__ = True` on the `Config` subclass instead: every field's
docstring is then auto-cut after its first paragraph when rendering
`--help`, with the rest showing only in Sphinx:

```python
class MyConfig(yuio.config.Config):
    __yuio_short_help__ = True

    socket: str | None = None
    """
    First paragraph is always visible in --help.

    Everything after this only shows up in Sphinx.
    """
```

## See also

- Authoring forms (`#:`/trailing literal), the capitalization convention, the
  `doc_format` syntax choice, and supported RST/Markdown markup — docstrings.md.
- `__yuio_by_name__`/`__yuio_to_dash_case__` enum markers — parse.md.
- `Config.to_json_schema`/JSON-schema doc generation, `write-started` drift
  hook — config.md.
