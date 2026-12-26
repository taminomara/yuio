# Yuio

## Foundations

**Dependency-free by design.** Yuio has no required runtime dependency — it uses
`typing-extensions` when installed, else a bundled fallback — targets Python
`>=3.10`, and covers in one coherent API what would otherwise be
argparse/click + pydantic + rich: `yuio.app`/`yuio.config` (CLI + config),
`yuio.parse`/`yuio.ty` (parsing/validation), `yuio.io`/`yuio.string`/
`yuio.theme`/`yuio.color` (terminal IO). Optional file formats load lazily
(`load_from_yaml_file` needs PyYAML; `load_from_toml_file` uses `toml` or stdlib
`tomllib`).

**The type-hint → parser pipeline is the spine of the library.** `yuio.parse.from_type_hint(ty, /)`
turns a (possibly `Annotated`) type hint into a `Parser`. `Config` fields and
`@app()` function parameters both resolve their parser by running this same
pipeline on their annotation — you rarely call it directly.

- `Annotated[T, X, Y]` resolves `T`, then folds each `PartialParser` annotation
  onto it via `.wrap()`, left to right. Validators compose this way:
  ```python
  from typing import Annotated
  import yuio.parse
  Age = Annotated[int, yuio.parse.Ge(0), yuio.parse.Le(150)]  # 0 <= x <= 150
  ```
- **A parser built without its inner parser is a `PartialParser`** — it only
  becomes complete once folded onto a resolved type. `Ge(0)`, `List()`,
  `Optional()` are partial and belong inside `Annotated`; `Ge(Int(), 0)`,
  `List(Int())` are complete parsers usable on their own.
- `yuio.ty` packages the common cases as ready-made aliases (`PosInt`,
  `NonEmptyStr`, `NonEmptyList`, `Pair`, `ExistingPath`, `Seconds`, ...) — use
  `count: yuio.ty.PosInt` instead of respelling the `Annotated` chain.
- **Enum/Config behaviors are declared as class-level markers** read via
  `getattr`: `__yuio_by_name__` / `__yuio_to_dash_case__` / `__yuio_doc_inline__`
  on an enum, `__yuio_short_help__` on a `Config`. Each mirrors a parser
  constructor argument (`parse.Enum(by_name=...)`, ...) that overrides it per
  call site — declare the marker so every use of the class behaves uniformly
  without repeating an `Annotated` chain. A marker changes parsing **and**
  `to_json_schema`/`to_json_value`, so tokens round-trip (full marker table —
  parse.md).
  ```python
  class LogLevel(enum.Enum):
      __yuio_by_name__ = True
      __yuio_to_dash_case__ = True
      DEBUG_VERBOSE = 0
  # parses "debug-verbose" -> LogLevel.DEBUG_VERBOSE; serializes back the same
  ```

## Common patterns

Shapes to reach for; full APIs via the feature guide below.

**A minimal app.** Positional-only params and `*args` become positional CLI
arguments, every other param becomes a flag, and the docstring becomes the
command description.

```python
import yuio.app

@yuio.app.app
def main(input: str, /, *extra: str, force: bool = False):
    """One-line description."""
    ...

if __name__ == "__main__":
    main.run()   # runs the command, always sys.exit (NoReturn)
```

`main.run()` installs yuio's IO and `logging` setup itself — `-v`/`-vv` set log
verbosity; pass `setup_logging=False` to opt out.

**Documenting fields and params.** A preceding `#:` comment works everywhere;
`Config` fields and enum members may use a trailing string literal instead. Text
is RST by default (Markdown via `doc_format="md"` on the root app), written as
capitalized sentences, with ``` ``literal`` ``` for values and `:cli:flag:` for
cross-references — docstrings.md.

```python
class ServerConfig(yuio.config.Config):
    """Server connection settings."""

    #: Host to bind to.
    host: str = "localhost"

    port: int = 8080
    """Port to bind to. Must be free at startup."""
```

**Loading and merging config.** Merge lowest-priority source first; each `|=`
overrides only the fields its right operand explicitly set.

```python
@yuio.app.app
def main(cli_config: ServerConfig = yuio.app.field()):
    config = ServerConfig.load_from_json_file("app.json", ignore_missing_file=True)
    config |= ServerConfig.load_from_env(prefix="APP")
    config |= cli_config      # CLI wins wherever the user passed a flag
    config.post_validate()    # cross-field validation is never automatic
```

**Printing.** Severity funcs take `<c ...>` color tags, backtick code-spans, and
`%`-args; `And`/`Or`/`Plural` format lists and counts lazily.

```python
yuio.io.info("Built <c green>%s</c> in `%s`", name, out_dir)
yuio.io.warning("Skipped %s", yuio.string.And(missing))            # "a, b, and c"
yuio.io.success("Ran %s", yuio.string.Plural(n, "{n} check", "{n} checks"))
```

**Progress bar / spinner** — a context manager; `.iter` drives the bar.

```python
with yuio.io.Task("Uploading") as task:
    for item in task.iter(items):
        upload(item)
```

**Failing cleanly** — no traceback, exit 1; capitalize the message, which takes
the same tags and `%`-args. Off the CLI-exit path, subclass `AppError`'s base
`yuio.PrettyException` directly (errors.md).

```python
raise yuio.app.AppError("Config `%s` not found", path)
```

**Guarding a clean git tree** before mutating it:

```python
status = yuio.git.Repo(".").status()
if status.has_staged_changes() or status.has_unstaged_changes():
    raise yuio.app.AppError("Commit or stash your changes first")
if op := status.get_ongoing_operation():   # rebase/merge/cherry-pick/revert/bisect
    raise yuio.app.AppError("Finish the in-progress %s first", op)
```

## What yuio does — feature guide

Find the capability, open its **Reference**, and load the **Co-load** files when
the task touches them. Each row lists the reference's key contents (symbols and
owning modules) so a symbol you see in code is greppable here. A symbol that
appears in **no** row may still live in its routed reference — see the Off-map rule.

### Building CLIs & config

| Capability | Key contents (symbols · modules) | Reference | Co-load |
|---|---|---|---|
| Turn a typed function into a CLI — flags, positionals, subcommands, mutually-exclusive & help groups, shell completion, exit codes | `@app`/`App`, CLI-side `field()` (flags/env/help/completer), `subcommand`/`lazy_subcommand`, `bool_option`/`count_option`/`collect_option`/`option_ctor`, `MutuallyExclusiveGroup`/`HelpGroup`, `--completions` + `yuio.complete.Completer`, sentinels `DISABLED`/`COLLAPSE`/`MISSING`/`POSITIONAL` (`yuio` root) · `yuio.app`/`yuio.cli`/`yuio.complete` | app-cli.md | parse.md, config.md, errors.md |
| Define typed config; load & merge from files/env/CLI; cross-field validation; JSON-Schema export | `Config`, `field`/`inline`/`positional`, `load_from_{json,yaml,toml}_file`/`load_from_env`, `update`/`\|`/`\|=`/`merge=`, nested-config prefixing, `_post_validate`/`post_validate`, `to_json_schema`/`JsonSchemaContext`, `IncludableConfig` · `yuio.config`/`yuio.json_schema` | config.md | parse.md, app-cli.md, util.md |
| Parse & validate strings→typed values; compose parsers/validators; map type hints to parsers | catalog (`Str`/`Int`/`Enum`/`Path`/`List`/`Dict`/`Union`/…), `from_type_hint`/`register_type_hint_conversion`, bounds (`Gt`/`Ge`/`OneOf`/`Regex`/`Len*`), `Map`/`Apply`, custom `ValidatingParser`, enum markers, `WithMeta`, `yuio.ty` aliases · `yuio.parse`/`yuio.ty` | parse.md | — |
| Accept/store/print API tokens & passwords without leaking them | `SecretValue`/`SecretString` (auto-masked, no `parser=` needed), `parse.Secret`, masked `ask` dispatch, `fallback_msg` error-scrubbing, optional-env-secret field idiom · `yuio.secret` | secrets.md | io-interaction.md, parse.md |

### Terminal output & formatting

| Capability | Key contents (symbols · modules) | Reference | Co-load |
|---|---|---|---|
| Print colored/semantic messages, headings, Markdown/RST/highlighted code; wire `-v` → logging | `info`/`warning`/`success`/`error`/`error_with_tb`/`heading`/`hr`/`raw`, `<c …>` tags + backtick spans + `%#r`/`%+r`/t-string flags, `md`/`rst`/`hl`, `MessageChannel` + `yuio.io.stdout`/`yuio.io.stderr`, `Handler`/`Formatter` logging, `enable_internal_logging` · `yuio.io`/`yuio.md`/`yuio.rst`/`yuio.hl` | io-output.md | strings.md, theming.md, io-tasks.md |
| Build colorized/formatted message value types in an I/O-free model layer | `Format`/`JoinStr`/`And`/`Or`/`Plural`/`Ordinal`/`Link`/`Indent`/`Wrap`/`Stack`/`ColorizedString`, `__rich_repr__`/`__colorized_str__`, `ReprContext`/`make_repr_context`/`colorize`, `Printable`, `line_width`, `NO_WRAP_START/END` · `yuio.string` | strings.md | io-output.md |
| Customize colors, decorations & spinner/progress glyphs; adapt to light/dark terminal | `DefaultTheme` subclass + `colors={}` (color names) and `rules={}` (selectors over scopes such as `msg[tag=…]`, `task[status=…]`), `tag=` severities, slots (`MARKER`, `SPINNER`, `BAR_*`, `GRADIENT`), `ThemeError`/`check()`, `Color`/`ColorValue` (`darken`/`lighten`/`match_luminosity`/`lerp`), `for_term(term, palette)`, `TerminalPalette`/`Lightness`, `ColorSupport`, `get_term_from_stream` · `yuio.theme`/`yuio.color`/`yuio.term` | theming.md | io-output.md, strings.md |

### Prompts, progress & widgets

| Capability | Key contents (symbols · modules) | Reference | Co-load |
|---|---|---|---|
| Prompt the user for typed input; open `$EDITOR`; drop to a sub-shell | `ask[T]` (parser-driven widget dispatch), `edit`, `shell`, `wait_for_user`, `detect_editor`/`detect_shell`, `interactive()` + `--interactive`/`--no-interactive`, `default=` vs `default_interactive=` · `yuio.io` | io-interaction.md | parse.md, secrets.md, widgets.md |
| Show progress bars, spinners & rolling log panes for long or concurrent work | `Task` + `progress*`/`iter`, `subtask` + `copy_current_context`, `LogTask`/`task.channel`, `SuspendOutput`, `wait`/`iter_time`/`async_iter_time`, custom `TaskBase` · `yuio.io` | io-tasks.md | io-output.md, widgets.md, exec.md |
| Build custom interactive TUI widgets (pickers, inputs, layouts) beyond `ask` | `Widget[T]` (`layout`/`draw`/`event`) + `.run`, `RenderContext`, `@bind`/`Key`/`WidgetHelp`, `VerticalLayout`, catalog (`Input`/`SecretInput`/`Choice`/`Multiselect`/`InputWithCompletion`/`Grid`/`Option`) · `yuio.widget` | widgets.md | app-cli.md, theming.md |

### Running commands & git

| Capability | Key contents (symbols · modules) | Reference | Co-load |
|---|---|---|---|
| Run subprocesses and route their output into logs/tasks | `yuio.exec.exec`, `ExecResult`/`ExecError`, `Handler` (printf-style) + `as_line_handler`/`with_prefix`, `capture_io=False`, `env=` replaces (not merges) the child env · `yuio.exec` | exec.md | io-tasks.md |
| Read git status/log/refs from Python; validate & complete git-ref CLI args | `Repo` + `.git()`/`.status()`/`.log()`/`.show()`, `Status`/`Commit`/`Modification`/`FileStatus`, `get_ongoing_operation`, `Ref`/`Tag`/`Branch`/`Remote` + non-validating `*Parser` vs. validating `CommitParser`, `RefCompleter`, `GitError` family · `yuio.git` | git.md | exec.md, io-tasks.md, app-cli.md |

### Packaging, docs & utilities

| Capability | Key contents (symbols · modules) | Reference | Co-load |
|---|---|---|---|
| Add a `--bug-report` diagnostics dump, extensible via collectors & entry-point plugins | `bug_report=`/`ReportSettings`, `Report`/`EnvCollector`/`report_exc`/`print_report`, `yuio.dbg.env_collector` plugin group · `yuio.dbg` | dbg.md | app-cli.md |
| Ship a yuio CLI as one self-contained PEP 723 script (no install) | inline `# /// script` metadata, `uv run --script` shebang, minimal `@app` + `main.run()` · adopter pattern | scripts.md | app-cli.md |
| Document apps/flags/configs/fields/enums; RST-vs-Markdown syntax (`doc_format`); supported markup; how docs reach `--help` & JSON schema | `#:` comment vs trailing literal, `find_docs`, `App.doc_format`, `yuio.rst`/`yuio.md` markup matrix, capitalization convention · `yuio.util`/`yuio.app`/`yuio.rst`/`yuio.md` | docstrings.md | app-cli.md, config.md, parse.md |
| Generate Sphinx docs; author `--help`-vs-Sphinx dual-mode docstrings | `yuio.ext.sphinx` `cli` domain, `cli:autoobject` + manual `cli:*` directives, 11 xref roles, `if-sphinx`/`if-opt-doc`/`cut-if-not-sphinx`, `__yuio_short_help__` · `yuio.ext.sphinx` | sphinx.md | config.md, parse.md |
| Reach for a small text/dict/stream helper directly | `to_dash_case`, `dedent`, `find_docs` (`#:`/docstring extraction), `merge_dicts`/`merge_dicts_opt` (for `field(merge=)`), `commonprefix`, `ClosedIO`, `UserString` · `yuio.util` | util.md | config.md, app-cli.md |
| Raise, print & test errors; map them to exit codes | `PrettyException` (in `yuio/__init__`, **not** `yuio.util`), `AppError`/`ParsingError`, `<c …>`-formatted messages, `error_with_tb`/`failure_with_tb`, `run()` exit-code table, `Yuio*Warning` family · `yuio` root/`yuio.app` | errors.md | io-output.md, app-cli.md |

## Canonical-location traps (re-export vs. definition)

The single biggest drift is attributing a symbol to a module that only
re-exports it (or to no module at all). Import from the left column:

| Symbol | Canonical | Trap |
|---|---|---|
| `Printable` | `yuio.string` | **not** re-exported into `yuio.io` (most other format types are) |
| `make_repr_context` | a channel (`yuio.io.stderr.make_repr_context()`) | **not** in `yuio.string`; there is no module-level `yuio.io.make_repr_context` |
| `get_term_from_stream` | `yuio.term` | **not** in `yuio.io`; first param `ostream` |
| `WithMeta` (with `completer=`) | `yuio.parse` | **not** `yuio.complete` |
| `darken`/`lighten`/`match_luminosity` | `ColorValue` (`yuio.color`) | `Color` has only `lerp`; `Color.darken` → `AttributeError` |
| `as_code(color_support)` | `Color` (`yuio.color`) | requires a `ColorSupport` arg — not zero-arg |
| `Lightness`, `TerminalPalette`, `query_terminal_palette` | `yuio.term` | **not** `yuio.theme`/`yuio.color` |
| `NO_WRAP_START`/`NO_WRAP_END` | `yuio.string` | **not** `yuio.color` |
| `PrettyException` | `yuio` root | **not** `yuio.util` |
| `DISABLED`/`COLLAPSE`/`MISSING`/`POSITIONAL` | `yuio` root | **not** `yuio.app`/`yuio.cli`/`yuio.complete` |
| `Option` | two distinct types | `yuio.complete.Option(completion, comment)` ≠ `yuio.widget.Option(value, display_text)` |
| `Map` / `Apply` | two distinct types | `yuio.parse.Map`/`Apply` (parser wrappers) ≠ `yuio.widget.Map`/`Apply` (widget wrappers) |
| `Task.Status` | `yuio.widget.Task.Status` | there is no `yuio.io.Status` |

## Cross-cutting traps

Topic-local traps live in the routed reference. These span topics or silently
produce code that imports and runs but is wrong — load the named reference for
the full rule and example:

1. **Only the type-hint pipeline parses.** Constructors, `Config(...)`, `update()`,
   `|`/`|=` assign verbatim; values parse only via `load_from_*`/`ask`/CLI/env.
   (config + parse — config.md)
2. **`Union`/`Optional` arm order matters** — put never-failing parsers (`Str()`)
   last, else later arms never run; same for `field: Enum | int` and `ask[...]`.
   (parse + config + ask — parse.md)
3. **Cross-field validation is `Config._post_validate()` plus an explicit
   `post_validate()` call** — never `__post_init__`, never automatic.
   (config + parse — config.md)
4. **Prefer `Annotated[T, ...]` over `field(parser=)`/constructors for anything
   reused** — it composes and shares as a type alias. (app + config + parse — app-cli.md)
5. **`Config` defaults live on the class and are shared, never copied** — seed
   per-instance values; a no-default field raises `AttributeError` on read.
   (config — config.md)
6. **`exec`/`Repo.git`/`LogTask.channel` handlers are printf-style
   `handler("%s", line)`** — wrap a plain callable with `yuio.exec.as_line_handler`.
   (exec + git + tasks + logging — exec.md)
7. **stderr carries messages, stdout carries program output.** `info`/`warning`/...
   go through `yuio.io.stderr`; use `yuio.io.stdout.info(...)` for stdout.
   There is no `to_stdout=` argument. (io + tasks + exec — io-output.md)
8. **`ask`/`edit`/`shell`/`wait_for_user` all check one process-wide
   `yuio.io.interactive()`**, true only when stdin and stderr are the same
   terminal and no CI was detected, so `prog < answers.txt` and `prog 2>log`
   both disable them (`prog > out.txt` doesn't). Give a non-interactive path or
   they raise/no-op. (io-interaction — io-interaction.md)

## Off-map rule

Feature-guide rows list each reference's **key contents**, not every symbol it
documents — so a symbol you don't see in a row may still be covered by the
reference that owns its topic. Route to that reference and check there first.

A symbol absent from **every** row **and** from its routed reference is
**uncovered**. Before using it, verify it against the installed yuio source
(read the module, or `python -c "import yuio.<mod>; help(yuio.<mod>.<name>)"`) —
do not infer its module, signature, argument order, keyword-only-ness, or
defaults. If yuio isn't importable (e.g. a fresh PEP 723 script whose deps
aren't resolved yet — scripts.md), install it first (`uv add yuio` /
`pip install yuio`) or read the pinned version's published docs; never fall
back to guessing from memory. yuio re-exports heavily and ships several
same-named-but-distinct types; assume a re-export exists only where the feature
guide or the canonical-location traps say so.
