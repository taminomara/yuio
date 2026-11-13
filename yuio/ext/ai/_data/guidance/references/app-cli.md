# CLI building (`yuio.app` / `yuio.cli` / `yuio.complete` + constants)

`App` and the decorator that builds it live in `yuio.app`, as do `CommandInfo`
and `SubcommandRegistrar`. `Option` (the base class and every subclass:
`BoolOption`, `CountOption`, `StoreConstOption`, `ParseOneOption`,
`ParseManyOption`, `CollectOption`, `StoreTrueOption`, `StoreFalseOption`) is
canonical in `yuio.cli` and is **not** re-exported by `yuio.app` — it's the
lower-level API, reached for only when no `*_option()` factory (Option shapes,
below) fits. Import it from `yuio.cli` directly.

Every other canonical location is stated where its symbol is documented below:
the option factories (Option shapes), the group classes and singletons (Groups),
completion providers (Completions), and the `yuio`-root sentinels (Constants &
env).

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
    force: bool = False,
):
    ...
# CLI: prog <input> [extra_paths ...] [--force]
```

A plain `bool` parameter with default `False`/`True` gets an implicit negation flag
(`--force`/`--no-force`); whichever flag merely restates the current default is
hidden from the default `--help` listing while remaining fully parseable
(`BoolOption.primary_long_flags`) — e.g. `default=False` hides
`--no-force`, `default=True` hides `--force` instead. For an App function, only a
preceding `#:` comment documents a parameter — `yuio.util.find_docs`'s function branch
scans preceding `#:` comments and nothing else (util.md).
The class-style trailing attribute-docstring form is `Config`-only (config.md) and
does not apply to function parameters; a string literal placed as the first statement
of the function body just becomes the function's own `__doc__`, i.e.
`App.description`, so the parameter gets no help from it. `App.help` (used when this
app is listed as someone else's subcommand) defaults to the first `\n\n`-separated
paragraph of `description`.

`App.doc_format` (also an `app()`/`App()` kwarg) controls how `description`/`epilog`/
field help are parsed for `--help` rendering: **default is `"rst"`**, also accepts
`"md"` (CommonMark plus MyST roles and directives) or a custom `yuio.doc.DocParser`
instance. See docstrings.md for the authoring
forms (`#:` vs trailing literal), the capitalization convention, and which RST/Markdown
markup each parser supports.

**Gotcha:** the root app's `doc_format` parses *everything* reachable from it —
subcommands, config classes, enum members. It's a project-wide choice: pick one at
the start and don't mix formats across the codebase.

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
`subcommand()` at all — those three only ever affect the root app. Every setting
is also assignable after the fact (`main.epilog = "..."`), read when `run()` builds
the CLI:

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
`is_dev_mode`/`doc_format`. A subcommand's own displayed name comes from
`subcommand(name=...)` (defaulting to the dash-cased function name), never from
`prog`.

`main.run(args=None)` parses `args` (default `sys.argv[1:]`), sets up `yuio.io` and
logging, invokes the command, and **always calls `sys.exit`** (`NoReturn`) — see the
exit-code table in Error handling below. `main.wrapped` is the app's dispatch-entry
closure, not the raw pre-decoration function — see Subcommands below for what it
actually does and the caveat on invoking it directly.

**Gotcha:** `field(flags=yuio.POSITIONAL)` and `yuio.app.positional()` both exist, but
both raise a `YuioPendingDeprecationWarning` at call time ("prefer using
positional-only function arguments instead") — use a real positional-only parameter
(`arg: T, /`) instead. `Config` fields can't be positional at all.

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
- Keep an env-sourced field visible in `--help` without printing a misleading
  `None` default. For a token or password, type it `SecretString` so the value is
  masked wherever it's printed (secrets.md):

  ```python
  token: yuio.secret.SecretString | None = yuio.app.field(
      default=None,
      default_desc="Read from MYAPP_TOKEN",
      usage=True,
  )
  ```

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
`subcommand_required` passed to `subcommand()` are ignored in that case.

That also makes a module both a `lazy_subcommand` target and independently runnable
via its own `if __name__ == "__main__": main.run()` — but **avoid it**: run as a
subcommand the parent's function body runs first and can do setup (load config, open
a repo); run as a root app it doesn't, and the command silently sees different state.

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
through the App dispatch machinery, which always returns `False`
(`CommandInfo.__call__`) — never the wrapped function's own return
value. `_command_info.subcommand()` has the same caveat. Fine for side-effecting
composition; don't write `result = other.wrapped(...)` expecting `other`'s return
value.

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
re-exports both classes and the group singletons.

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

**Help groups are usually derived, not declared.** A nested-config parameter gets
its own group automatically, titled from the first paragraph of its `#:` comment
with the rest as the group's help. So the canonical way to group related flags is
to move them into a `Config` and take it as a parameter:

```python
class GlobalConfig(yuio.config.Config):
    retries: int = 3
    timeout: float = 30.0

@yuio.app.app
def main(
    #: Global options.
    #:
    #: These override values from ``./app_config.json`` and the environment.
    config: GlobalConfig = yuio.config.field(flags="--cfg"),
):
    ...
# --help lists --cfg-retries and --cfg-timeout under a "Global options" heading
```

Declare a `HelpGroup` by hand only for flags that don't belong to a config.

`HelpGroup(title, *, help="", collapse=False)` — `title` positional, `help`/`collapse`
keyword-only. Assign a field to it via `help_group=`:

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

`collapse=True` replaces the group's individual options with a single wildcard
entry built from their common flag prefix (`--*` when there's no shared prefix),
keeping the group's title and help. Use it for a group with many options that
shouldn't dominate the default listing; `--help=all` expands it.

```
Global options:
  --cfg-*                   These options override ones given in
                            ./app_config.json and in environment variables.
```

Singletons, all re-exported by `yuio.app`: `MISC_GROUP` ("Misc options" — e.g.
`--help`/`--version`/`--verbose`/`--completions`/`--color`/`--no-color`/
`--interactive`/`--no-interactive`/`--bug-report`), `OPTS_GROUP` ("Options", the
default for flags), and `SUBCOMMANDS_GROUP` ("Subcommands").

`help_group=yuio.COLLAPSE` (nested-config fields only) is sugar for the derived
group above with `collapse=True` — same title and help from the field's `#:`
comment, options folded into one wildcard entry. Distinct from
`usage=yuio.COLLAPSE`, which only shortens the usage synopsis.

## Completions (`--completions`, `yuio.complete`)

Every root `App` unconditionally gets a `--completions` flag
(`yuio.cli.CompletionOption`, help-group `MISC_GROUP`), which installs (or with
argument `uninstall`, removes) generated completion scripts for `bash`, `zsh`, `fish`,
and `pwsh` — or all of them at once with no argument / `all`. There is no `App` setting
to opt out of it.

**Each field's completer is inferred from its parser**, which is itself inferred
from the type hint — `pathlib.Path` completes files, an enum completes its
members, `yuio.git.Ref` completes refs. Attach one explicitly only when the
inferred completer isn't useful, via the `field(completer=...)` shortcut or by
wrapping the type in `Annotated[T, yuio.parse.WithMeta(completer=...)]`.
**`WithMeta` is defined in `yuio.parse`, not `yuio.complete`** (it overrides a
parser's metadata generally — `desc` as well as `completer`):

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

**Gotcha:** a custom `Completer` runs by re-invoking your script with the
`--yuio-custom-completer--` argument, which `App.run()` handles before parsing
anything. Anything your module does at import time — connecting to a service,
reading a large file, writing state — therefore runs on every Tab press. Keep
module scope side-effect-free and do setup inside the command function.

## Error handling

Raise `yuio.app.AppError` to report a runtime failure cleanly — no traceback, exit
code 1:

```python
@yuio.app.app
def main():
    if not path.exists():
        raise yuio.app.AppError("Config file `%s` does not exist", path)
```

Which exception to raise, message conventions, composing errors, exit codes, and
testing against them — errors.md.

`App.is_dev_mode` (defaults to whether `"dev"` appears in `version`, override with the
`is_dev_mode=` kwarg) enables extra internal-logging/warning visibility; it only
matters on the root app.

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
read by `yuio.term.get_term_from_stream` under `color_support=None`, which
resolves the program's own standard streams. `--color`/`--no-color` (always
present on root apps) override them.

`--interactive`/`--no-interactive` are also always present on root apps. `App.run`
pre-scans `args` for both pairs before parsing and hands them to
`yuio.io.setup(color=..., interactive=..., wrap_stdio=True)`, so they take effect
before a parser exists. A script that uses `yuio.io` without `yuio.app` gets no
flag handling and has to call `setup` itself. `--interactive` overrides
`yuio.io.interactive()`, which decides whether `ask`/`edit`/`shell`/`wait_for_user`
do anything (see io-interaction.md). There is no environment variable
counterpart.

`YUIO_DEBUG` / `YUIO_DEBUG_FILE` env vars, checked at import time, turn on yuio's own
internal debug logging automatically; the same can be done programmatically with
`yuio.enable_internal_logging(path=None, level=None, propagate=None,
add_handler=False)` — `add_handler=True` attaches a `yuio.io.Handler()` so internal
messages actually get printed before/without full app setup.
