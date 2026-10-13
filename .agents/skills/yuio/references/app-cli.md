# CLI building (`yuio.app` / `yuio.cli` / `yuio.complete` + constants)

`App` and the decorator that builds it live in `yuio.app`, as do `CommandInfo`
and `SubcommandRegistrar`. `Option` (the base class and every subclass:
`BoolOption`, `CountOption`, `StoreConstOption`, `ParseOneOption`,
`ParseManyOption`, `CollectOption`, `StoreTrueOption`, `StoreFalseOption`) is
canonical in `yuio.cli` and is **not** re-exported by `yuio.app` — import it from
`yuio.cli` directly.
> XXX: option is not re-exported because it's a lower level API; most users
> only need `*_option(...)` from option shapes section.

Every other canonical location is stated where its symbol is documented below:
the option factories (Option shapes), the group classes and singletons including
`ARGS_GROUP` (Groups), completion providers (Completions), and the `yuio`-root
sentinels (Constants & env).

## Building an app (`yuio.app.app`, `App`)

`app` works as a bare decorator or a parameterized one:

```python
@yuio.app.app
def main(): ...

@yuio.app.app(prog="myapp", version="1.2.3", doc_format="md")
def main(): ...
```

Function-signature → CLI mapping: positional-only parameters and a bare `*args`
become positional CLI arguments; every other parameter (positional-or-keyword,
keyword-only) becomes a flag. `**kwargs` is rejected (`TypeError`). A `*args` parameter
gets its annotation wrapped in `list[...]` automatically:

```python
@yuio.app.app
def main(
    #: Input file.
    input: str,
    /,
    *extra_paths: str,
    verbose: bool = False,
):
    ...
# CLI: prog <input> [extra_paths ...] [--verbose]
```

> XXX: `verbose` here will collide with verbose flag that's added automatically
> when setup logging is enabled (default True), so example may be misleading.
> Use something else, e.g. `force`.

A plain `bool` parameter with default `False`/`True` gets an implicit negation flag
(`--verbose`/`--no-verbose`); whichever flag merely restates the current default is
hidden from the default `--help` listing while remaining fully parseable
(`BoolOption.primary_long_flags`, `cli.py:1388-1401`) — e.g. `default=False` hides
`--no-verbose`, `default=True` hides `--verbose` instead. For an App function, only a
preceding `#:` comment documents a parameter — `yuio.util.find_docs`'s function branch
scans preceding `#:` comments and nothing else (`util.py:211-237`; see util.md).
The class-style trailing attribute-docstring form is `Config`-only (config.md) and
does not apply to function parameters; a string literal placed as the first statement
of the function body just becomes the function's own `__doc__` (`app.py:827-828` →
`App.description`), so the parameter gets no help from it. `App.help` (used when this
app is listed as someone else's subcommand) defaults to the first `\n\n`-separated
paragraph of `description`.

> XXX: don't cite line numbers, they go stale.

`App.doc_format` (also an `app()`/`App()` kwarg) controls how `description`/`epilog`/
field help are parsed for `--help` rendering: **default is `"rst"`**, also accepts
`"md"` or a custom `yuio.doc.DocParser` instance. See docstrings.md for the authoring
forms (`#:` vs trailing literal), the capitalization convention, and which RST/Markdown
markup each parser supports.

> XXX: gotcha: doc_format affects parsing of everything reachable from app,
> including configs and enums. Choose format when starting development, and don't mix
> formats throughout your codebase.
> XXX: `md` supports MyST syntax, maybe mention it here shortly.

A special parameter `_command_info: yuio.app.CommandInfo` (exact name, leading
underscore) opts into inspecting/controlling subcommand dispatch — see Subcommands
below. Any other leading-underscore parameter name raises `TypeError`.

`App` settings (`prog`, `usage`, `description`, `help`, `epilog`, `subcommand_required`,
`allow_abbrev`, `setup_logging`, `theme`, `version`, `bug_report`, `is_dev_mode`,
`doc_format`) are plain mutable attributes. The `@app(...)` decorator types every one
of them as a kwarg **except `help`** (both overloads) — so
`@app(subcommand_required=False)`, `@app(theme=...)`, etc. are pyright-clean. `help`
is not an `app()` parameter (there's no `**kwargs`), so `@app(help=...)` is a runtime
`TypeError`; set `help` by assignment (`main.help = "..."`) or, for a child command,
via `subcommand(help=...)`. `App()`'s constructor types all of them; `subcommand()`'s function/decorator
overloads type `subcommand_required`, `help`, `usage`, `description`, and
`epilog`, but `allow_abbrev`/`setup_logging`/`theme` aren't accepted by
`subcommand()` at all — those three only ever affect the root app. Any of these
still work by assignment too (`main.epilog = "..."`):

> XXX: for later, accept help and everything else in the app decorator.
> XXX: "Any of these still work by assignment too" -- IIRC they have no effect in this case.

```python
@yuio.app.app
def main(force: bool = False):
    """A simple tool for creating ``.bak`` files."""

main.epilog = """
Usage examples
--------------
-   Copy ``./prod.sqlite3`` to ``./prod.sqlite3.bak``:

    .. code-block:: bash

        python main.py backup ./prod.sqlite3
"""
```

`allow_abbrev` (default `False`) allows unambiguous flag abbreviation. `setup_logging`
(default `True`) wires `-v/--verbose` to `logging.basicConfig` — see io-output.md for
the verbosity mapping; `main.setup_logging = False` also removes `--verbose` entirely.
These settings only take effect on the **root** app — subcommands ignore their own
copies of `prog`/`allow_abbrev`/`setup_logging`/`theme`/`version`/`bug_report`/
`is_dev_mode`/`doc_format`.

> XXX: IIRC subcommands use `prog` to override subcommand name - please check.

`main.run(args=None)` parses `args` (default `sys.argv[1:]`), sets up `yuio.io` and
logging, invokes the command, and **always calls `sys.exit`** (`NoReturn`) — see the
exit-code table in Error handling below. `main.wrapped` is the app's dispatch-entry
closure, not the raw pre-decoration function — see Subcommands below for what it
actually does and the caveat on invoking it directly.

**Gotcha:** `field(flags=yuio.POSITIONAL)` and `yuio.app.positional()` both exist, but
both raise a `YuioPendingDeprecationWarning` at call time ("prefer using
positional-only function arguments instead") — for an `App` function, use a real
positional-only parameter (`arg: T, /`) instead. `positional()`/`flags=POSITIONAL`
remain relevant only for the rare case of a `Config` subclass explicitly opted into
positionals; ordinary `Config` fields cannot be positional at all.

> XXX: "only for the rare case of a `Config` subclass explicitly opted into positionals" -
> that's undocumented internal option, users should not opt custom configs into positionals
> manually. Don't mention this at all.

## Fields (`yuio.config.field` / `yuio.app.field`, `positional`, `inline`)

`yuio.app.field` is the exact same function object as `yuio.config.field` (direct
re-export, not a wrapper). It is **entirely keyword-only** and returns an opaque
sentinel (`_FieldSettings`) that the enclosing `App`/`Config` machinery consumes at
class-definition time — type-checked as returning `T` via overloads, so assigning it as
a parameter/field default type-checks correctly despite not being a real `T` at
runtime.

```python
def field(
    *,
    default: T | yuio.Missing = yuio.MISSING,
    parser: yuio.parse.Parser[T] | None = None,
    env: str | yuio.Disabled | None = None,
    flags: str | list[str] | yuio.Positional | yuio.Disabled | None = None,
    required: bool | None = None,
    completer: yuio.complete.Completer | None | yuio.Missing = yuio.MISSING,
    merge: Callable[[T, T], T] | None = None,
    mutex_group: yuio.cli.MutuallyExclusiveGroup | None = None,
    option_ctor: OptionCtor[T] | None = None,
    help: str | yuio.Disabled | None = None,
    help_group: yuio.cli.HelpGroup | yuio.Collapse | None | yuio.Missing = yuio.MISSING,
    metavar: str | None = None,
    usage: yuio.Collapse | bool | None = None,
    default_desc: str | None = None,
    show_if_inherited: bool | None = None,
) -> T: ...
```

**There is no `default_factory=` parameter — `default=` is the only mechanism.**
For a mutable default (list/dict/set), pass the literal value directly
(`default=[]`); see config.md for the sharing implications of doing so on a `Config`
class.

Notes on individual params:

- `help` — the option's help string; overrides the `#:`/docstring form and is
  formatted per `App.doc_format` (see docstrings.md), e.g. `field(help="Path to the
  config file.")`. `yuio.DISABLED` hides the field from `--help` entirely.
- `env` defaults to the field/parameter name upper-cased; `yuio.DISABLED` excludes the
  field from `Config.load_from_env()` only — see Constants & env below for why this
  axis doesn't touch CLI parsing.
- `flags` defaults to `["--" + name.replace("_", "-")]`. Accepts a `list[str]`, or a
  single string that's split on `,` if it contains one, else on whitespace — so
  `flags=["-g", "--greeting"]`, `flags="-g, --greeting"`, and `flags="-g --greeting"`
  are equivalent; `yuio.DISABLED` drops the field from the CLI (see Constants & env).
- `required` — force the field to be mandatory/optional on the CLI, overriding
  whatever yuio would otherwise infer (roughly: required when no `default=` was
  given).
- `metavar` — value placeholder shown in `--help`/usage for this field (e.g.
  `<path>`); equivalent to overriding `desc` via `yuio.parse.WithMeta`.
- `completer` — equivalent to wrapping the field's parser in
  `yuio.parse.WithMeta(completer=...)`; see Completions below.
- `option_ctor` — overrides how CLI arguments for this field are parsed/rendered; see
  Option shapes below.
- `mutex_group` — see Groups below. Positional fields can't join a mutex group.
- `help_group` — see Groups below.
- `usage` — `False` removes the field from the usage synopsis line; `yuio.COLLAPSE`
  omits it and folds it into a single `<options>` token instead (it does **not**
  remove the field from the options listing — pair it with `help=yuio.DISABLED` if you
  also want it gone from there). `None` (default) inherits from the containing scope.
- `default_desc` — overrides the default-value text shown in `--help`; pass `""` to
  hide it.
- `show_if_inherited` — for fields with flags, show them again in a subcommand's own
  `--help` (they're inherited from the parent command's namespace either way).
  Inherited flags left hidden are summarized as `+N global options, --help=all to
  show`; `--help=all` reveals them and expands collapsed groups. `--help` has only
  two levels — default and `all`.

`positional()` and `inline()` are two convenience wrappers around `field()`:
`positional(...)` == `field(flags=yuio.POSITIONAL, ...)` (subject to the same
deprecation note above); `inline(...)` == `field(env="", flags="", ...)`, used to
flatten a nested `Config` field's flags/env instead of prefixing them — see config.md
for the full nested-config story.

**Idioms:**

- Prefer `Annotated[T, some_parser_or_meta]` over `field(parser=...)` for anything
  reusable across multiple fields — both work identically, but `Annotated` composes
  and can be shared as a type alias.
- Keep a secret/env-sourced field visible in `--help` without printing a misleading
  `None` default:

  ```python
  token: str | None = yuio.app.field(
      default=None,
      default_desc="Read from MYAPP_TOKEN",
      usage=True,
  )
  ```

  > XXX: misleading example, secrets should use SecretString.

## Subcommands

`@main.subcommand` registers a function (or an already-built `App`) as a child
command; `main()` always runs first, then the subcommand (if any):

```python
@yuio.app.app
def main(force: bool = False): ...

@main.subcommand(aliases=["b"])
def backup(file: pathlib.Path, /):
    """Move ``file`` to ``file.bak``."""
    ...
```

`main.subcommand(...)` called without a callable (as above) returns a
`SubcommandRegistrar` — a `Protocol` typing the decorator-factory — which then applies
to either a bare function or an existing `App`. Default subcommand name is the
dash-cased function name (override with `name=`); `aliases=[...]` adds extra invocation
names. `help=yuio.DISABLED` hides a subcommand from the parent's `--help` entirely
while keeping it invocable. Passing an already `@app`-decorated `App` object as the
callable (`main.subcommand(other_app)`, a plain call rather than `@main.subcommand`
decorator syntax) reuses that object's own settings — `usage`/`description`/`epilog`/
`subcommand_required` passed to `subcommand()` are ignored in that case. This is how a
module can be both a `lazy_subcommand` target and independently runnable via its own
`if __name__ == "__main__": main.run()`.

> XXX: making sual-purpose apps is discouraged: main app can perform setup which will
> not run when using sub-app as root.

Controlling dispatch — accept `_command_info: yuio.app.CommandInfo` to inspect or
drive it:

```python
@yuio.app.app
def main(_command_info: yuio.app.CommandInfo):
    if _command_info.subcommand is not None:
        ...            # a subcommand was invoked
        _command_info.subcommand()   # manually invoke it
    return False       # returning False from main suppresses auto-invocation
```

`App.subcommand_required` (default `True`) forces the user to pick a subcommand when
any exist; set `main.subcommand_required = False` to allow running that app alone
without picking a child.

`App.lazy_subcommand(path, name, /, *, aliases=None, help=None)` defers import until
the subcommand is actually invoked (or its help is expanded, unless `help=` is given
up front, which avoids the import even for `--help`):

```python
# my_app/commands/run.py
@yuio.app.app
def command(): ...

# my_app/main.py
@yuio.app.app
def main(): ...

main.lazy_subcommand("my_app.commands.run:command", "run")
```

`path` is a module path, optionally with a `:`-separated dotted attribute path into
that module (`"module.submodule:class.method"`); without a `:`, yuio tries
progressively shorter prefixes as the importable module.

**Idiom:** yuio itself exposes `.wrapped` so one subcommand
can call another's implementation directly without re-parsing CLI args — but prefer
extracting shared logic into a plain function that both subcommands call, and reserve
`.wrapped` for composing pre-existing App objects you don't control. **Caveat:**
`other.wrapped(...)` marshals its arguments into a `Config` and runs the command
through the App dispatch machinery (`app.py:1011-1058`), which always returns `False`
(`CommandInfo.__call__`, `app.py:661-678`) — never the wrapped function's own return
value. Fine for side-effecting composition; don't write `result = other.wrapped(...)`
expecting `other`'s return value.

> XXX: for later: make sure type hints reflect return value gotcha, or pass whatever
> subcommand returned outside; same with _command_info.subcommand()

## Option shapes (`option_ctor=`)

Without an explicit `option_ctor`, yuio auto-selects: `bool_option()` for bool-typed
non-positional fields, `parse_many_option()` if the parser supports
`parse_many` (most collection types), else `parse_one_option()`. All factories live in
both `yuio.config` (canonical) and `yuio.app` (re-export), and share the shape
`OptionCtor[T] = Callable[[OptionSettings], yuio.cli.Option[T]]` — calling the factory
(e.g. `count_option()`, `bool_option()`, `store_const_option(1)`) returns the
`OptionCtor` callable that `field(option_ctor=...)` consumes:

```python
@yuio.app.app
def main(
    json: bool = yuio.app.field(default=False, option_ctor=yuio.app.bool_option()),
    quiet: int = yuio.app.field(
        default=0, flags=["-q", "--quiet"], option_ctor=yuio.app.count_option(),
    ),
):
    ...
```

- `bool_option(*, neg_flags=None)` — `BoolOption`. Without `neg_flags`, the negation
  flag is derived by adding `no-` before the first long flag's name
  (`--json`→`--no-json`); pass `neg_flags=["--disable-json"]` to override.
- `count_option()` — `CountOption`; counts occurrences (`-qq` → `2`). Equivalent to
  `store_const_option(1)` with `merge=lambda a, b: a + b`.
- `store_true_option()` / `store_false_option()` — `StoreTrueOption`/`StoreFalseOption`;
  no-argument flags that set the field to `True`/`False`.
- `store_const_option(const)` — `StoreConstOption`; no-argument flag that writes
  `const` verbatim.
- `parse_one_option()` — `ParseOneOption`; forces single-argument parsing
  (`Parser.parse`) even for a field whose parser could otherwise take several bare
  arguments.
- `parse_many_option()` — `ParseManyOption`; the field consumes multiple bare CLI
  arguments in one flag occurrence, via `Parser.parse_many`.
- `collect_option()` — `CollectOption`; each occurrence of the flag takes exactly
  **one** argument, and all occurrences' string values are collected and run through
  `Parser.parse_many` together once parsing finishes:

  ```python
  files: list[str] = yuio.app.field(
      default=[], flags="--file", option_ctor=yuio.app.collect_option(),
  )
  # --file a.txt --file b.txt   -> ok, files == ["a.txt", "b.txt"]
  # --file a.txt b.txt          -> error, --file takes one argument
  ```

A custom `option_ctor` is any `Callable[[OptionSettings], yuio.cli.Option[T]]`.
`OptionSettings` (keyword-only dataclass, canonical in `yuio.config`, re-exported by
`yuio.app`) carries everything the field/App machinery resolved for this option:
`name`, `qualname`, `default`, `parser`, `flags`, `required`, `merge`, `mutex_group`,
`dest`, `help`, `help_group`, `usage`, `default_desc`, `show_if_inherited`, and
`long_flag_prefix` (the `--`/`--nested-` prefix already applied to `flags`). For
finer control than any factory offers, subclass `yuio.cli.Option` directly and tune
`nargs`, `allow_no_args`, `allow_inline_arg`, `allow_implicit_inline_arg` — see
`yuio.cli` for the base class contract.

## Groups

`MutuallyExclusiveGroup` and `HelpGroup` are canonical in `yuio.cli`; `yuio.app`
re-exports both classes plus three of the four group singletons.

`MutuallyExclusiveGroup(*, required=False)` — a dataclass sentinel; give the same
instance to every mutually-exclusive `field()`'s `mutex_group=`. `required=True` means
exactly one of the group must be given (not zero):

```python
RELEASE_KIND = yuio.app.MutuallyExclusiveGroup()

@yuio.app.app
def main(
    release: str,
    alpha: bool = yuio.app.field(default=False, mutex_group=RELEASE_KIND),
    beta: bool = yuio.app.field(default=False, mutex_group=RELEASE_KIND),
    rc: bool = yuio.app.field(default=False, mutex_group=RELEASE_KIND),
):
    ...
```

`HelpGroup(title, *, help="", collapse=False)` — `title` positional, `help`/`collapse`
keyword-only. `collapse=True` hides the group's options from the listing while still
showing the group's title/help line. Assign a field to a custom group via
`help_group=`:

```python
CONFIG_GROUP = yuio.app.HelpGroup("Config")

@yuio.app.app
def main(
    config: pathlib.Path | None = yuio.app.field(
        default=None, help_group=CONFIG_GROUP,
    ),
    machine_readable: bool = yuio.app.field(
        default=False, help_group=yuio.app.MISC_GROUP,
    ),
):
    ...
```

Singletons: `MISC_GROUP` ("Misc options" — e.g. `--help`/`--version`/`--verbose`/
`--completions`/`--color`/`--no-color`/`--interactive`/`--no-interactive`/
`--bug-report`), `OPTS_GROUP` ("Options", the
default for flags), and
`SUBCOMMANDS_GROUP` ("Subcommands"), all re-exported by `yuio.app`. `ARGS_GROUP`
("Arguments", for positionals) exists in `yuio.cli` but is **not** re-exported by
`yuio.app` — import it from `yuio.cli` directly if you need it.

`help_group=yuio.COLLAPSE` (nested-config fields only) collapses a whole sub-config
into one group whose title and help come from that field's own docstring (first
paragraph → title, rest → help) — see config.md. This is distinct from
`usage=yuio.COLLAPSE`, which only shortens the usage synopsis.

## Completions (`--completions`, `yuio.complete`)

Every root `App` unconditionally gets a `--completions` flag
(`yuio.cli.CompletionOption`, help-group `MISC_GROUP`), which installs (or with
argument `uninstall`, removes) generated completion scripts for `bash`, `zsh`, `fish`,
and `pwsh` — or all of them at once with no argument / `all`. There is no `App` setting
to opt out of it.

> XXX: by default, completers are infered from parser (which is usually inferred from type hint),
> passing custom completer is a rare case when default completer is not useful.

Attach a completer to a field either via the `field(completer=...)` shortcut, or by
wrapping the type in `Annotated[T, yuio.parse.WithMeta(completer=...)]` — **`WithMeta`
is defined in `yuio.parse`, not `yuio.complete`**, even though its main use is
attaching a completer:

> XXX: "even though its main use is attaching a completer" - not really, it's used to override
> descs and other stuff as well.

```python
branch: Annotated[
    str,
    yuio.parse.WithMeta(
        completer=yuio.complete.Choice([
            yuio.complete.Option("main"),
            yuio.complete.Option("staging", "deploy target"),
        ])
    ),
]
```

Built-in completers (all in `yuio.complete`): `File(extensions=None)` (extensions
should include the leading dot — matching is a plain suffix check), `Dir` (subclasses
`File`, directories only), `Choice(choices,
/)` (takes a `Collection[Option]`), `List(inner, /, *, delimiter=None,
allow_duplicates=False)`, `Tuple(*inner, delimiter=None)`, `Alternative(completers,
/)` (a `list[tuple[str, Completer]]`, first element is a group label), `Empty()`.
`Option(completion, comment=None)` — **`completion` first, `comment` second** — is
`yuio.complete`'s own type, distinct from `yuio.widget.Option(value, display_text)`.

Subclass the `Completer` ABC for anything custom — implement `_process(self, collector:
CompletionCollector, /)` and feed it via `collector.add(...)`:

```python
class EnvVarCompleter(yuio.complete.Completer):
    def _process(self, collector: yuio.complete.CompletionCollector):
        for var in os.environ.keys():
            collector.add(var)
```

`collector.add(completion, /, *, comment=None, dprefix="", dsuffix="", color_tag=None)`
is the primary write API; `Completion` is the (read-only) result type you'd only touch
when writing a completer that inspects previously-collected results. For CLI
completion tied to git refs/branches/tags, see git.md (`RefCompleter`).

## Error handling

`yuio.app.AppError` subclasses `yuio.PrettyException`, which is canonical in the `yuio`
package root (`yuio/__init__.py`), not `yuio.util`. `AppError` is for runtime/
business-logic errors a command wants to report cleanly, without a traceback.
`yuio.parse.ParsingError` is the counterpart for
input errors — raise it from a custom parser/validator (`ValidatingParser._validate`,
`Apply`, etc., see parse.md) when a *value* fails to parse or validate, rather than
when something goes wrong at runtime:

```python
class ConfigNotFoundError(yuio.app.AppError):
    pass

@yuio.app.app
def main():
    if not path.exists():
        raise ConfigNotFoundError("Config file `%s` does not exist", path)
```

**Convention: capitalize the message.** yuio's own errors read like sentences
("Config file `%s` does not exist", "Can't parse ...") — it does **not**
auto-capitalize, so start your own `AppError`/`ParsingError`/`PrettyException`
messages with a capital letter.

**Compose an error from a caught one by indenting it** with `yuio.string.Indent`
(the message is a `Colorable`, so the inner exception renders under a heading):

```python
try:
    deploy()
except DeployError as e:
    # 3.14+: t-string
    raise yuio.app.AppError(t"Deployment failed:\n{yuio.string.Indent(e)}") from e
    # any version: pass Indent(e) as a %s arg
    raise yuio.app.AppError("Deployment failed:\n%s", yuio.string.Indent(e)) from e
```

`main.run()` exit codes: `0` on normal completion; `1` on `AppError`/`ParsingError`
(printed via `yuio.io.failure`) or yuio's own `yuio.cli.ArgumentError` for malformed CLI
input such as a missing required flag (printed via `yuio.io.raw`) — either way, no
traceback; `130` on `KeyboardInterrupt`; `3` on any other exception (printed via
`yuio.io.failure_with_tb`, with traceback). Subclass `AppError` for each distinct
failure domain and catch the specific subclass at whatever boundary needs to react to
it — don't rely on string matching.

`App.is_dev_mode` (defaults to whether `"dev"` appears in `version`, override with the
`is_dev_mode=` kwarg) enables extra internal-logging/warning visibility; it only
matters on the root app.

Separately: `yuio.io.Md` is a re-export of `yuio.string.Md` (canonical location) — see
io-output.md for message-markup syntax.  XXX: why mention it here?

**Testing note:** messages can carry `<c ...>` color tags and backtick code-spans;
`PrettyException.__str__` (which `AppError`/`ParsingError` inherit) strips all markup
down to plain text, so `pytest.raises(match=...)` can target the plain substring.
Because the exact wrapping/highlighting behavior isn't a stability guarantee, keep
`match=` patterns to short, markup-free substrings rather than whole-message regexes.

## Constants & env (`yuio`, `yuio.term`)

Four sentinels live at the `yuio` package root (not `yuio.app`, not `yuio.cli`):

- `yuio.MISSING` — sentinel meaning "no default was given"; it's `field(default=...)`'s
  own default value, and marks a field as required unless overridden.
- `yuio.DISABLED` — axis-specific "turn this off": `env=yuio.DISABLED` excludes a field
  from `Config.load_from_env()` only (CLI/file loading still work; the App's CLI
  parser never reads environment variables in the first place, so this axis has no
  effect on `main.run()`); `flags=yuio.DISABLED` excludes it from the CLI only;
  `help=yuio.DISABLED` hides it from `--help` text while leaving it loadable; passed to
  a subcommand's `help=`, it hides the subcommand from listings while keeping it
  invocable.
- `yuio.POSITIONAL` — marks a field as a positional CLI argument (pending-deprecated
  spelling — see the app-basics gotcha above; prefer real positional-only parameters).
- `yuio.COLLAPSE` — used with `usage=` (folds a field into `<options>` in the usage
  synopsis without hiding it from the options list) and with `help_group=` (only valid
  for nested-config fields; see config.md).

`yuio.GROUP` is a **deprecated alias of `COLLAPSE`** (`GROUP = COLLAPSE` in
`yuio/__init__.py`) and is **not** in `__all__` — use `COLLAPSE` in new code.

Terminal-color environment overrides (`FORCE_COLOR`, `NO_COLOR`, `FORCE_NO_COLOR`) are
read by `yuio.term.get_term_from_stream` under `color_support=None`, which is how
the program's own standard streams are resolved. Pass `--color`/`--no-color`
(always present on root apps) to force color support detection one way or the
other.

`--interactive`/`--no-interactive` are also always present on root apps and work the
same way. `App.run` pre-scans `args` for both pairs before parsing and hands them to
`yuio.io.setup(color=..., interactive=..., wrap_stdio=True)`, so they take effect
before a parser exists; a script that uses `yuio.io` without `yuio.app` gets no flag
handling and has to call `setup` itself. `--interactive` overrides
`yuio.io.interactive()`, which decides whether `ask`/`edit`/`shell`/`wait_for_user`
do anything; see io-interaction.md. There is no environment variable counterpart.

`YUIO_DEBUG` / `YUIO_DEBUG_FILE` env vars, checked at import time, turn on yuio's own
internal debug logging automatically; the same can be done programmatically with
`yuio.enable_internal_logging(path=None, level=None, propagate=None,
add_handler=False)` — `add_handler=True` attaches a `yuio.io.Handler()` so internal
messages actually get printed before/without full app setup.
