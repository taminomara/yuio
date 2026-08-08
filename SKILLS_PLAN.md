# yuio AI Skills — Knowledge Scopes, Common Tasks, and Routing Table

Built from: a full adversarial re-verification of every scope below against the
**current `yuio/` source** (not a stale generated-docs snapshot), the
`[Unreleased]` (3.0) section of `CHANGELOG.md`, the `docs/source` tree, all
`examples/`, plus a fresh scan of real-world usage in `cl-keeper` and the
`~/p/cl` adopters (`deploy-tools`, `whitelists`, `jira-ci`,
`gitlab-token-watcher`, `mrs`, `ai-provision`). **Precedence rule used
throughout: yuio's own source/docs are authoritative; adopter code is evidence
of real-world need, never an override.**

> **This plan describes yuio's *current* API as the single source of truth**
> (verified against the `main` source tree; `file:line` citations throughout). It
> teaches the API as it is — not how it differs from older releases. 2.x is not
> widely adopted, so version-migration notes are deliberately out of scope.

**What changed in this revision (for the reviewer).** The bookshelf of scopes is
structurally sound, but the previous draft had three classes of defect, all now
fixed: (1) **hard falsifications** an agent would copy into broken code —
`field(default_factory=)` does not exist (scope 4), `Option(display, value)` is
reversed (scope 37), `CommitParser` is keyword-only (scope 42), the `-v`
verbosity mapping was off-by-one (scope 32), and `msg/decoration:task` /
SQL-highlighting / `Color.darken` were fabricated (scopes 33, 23, 35); (2)
**module-location errors** attributing symbols to the re-exporting module instead
of the canonical one (see [Part 5](#part-5--module-location-cheat-sheet)); and
(3) it **omitted a swath of the current API** — the `ExecResult`/handler model of
`exec`, contextvar task auto-parenting, and `IncludableConfig`, `LogTask`,
`wait`/`iter_time`, and `Config.post_validate` — and it recommended `__post_init__`
for cross-field validation, which is not how yuio does it.

---

## Part 1 — Knowledge Scopes (the bookshelf)

Topic clusters. Each becomes one skill file (or a skill family). Numbered for
cross-reference from the routing table. `✅` = verified accurate as previously
written; `✏️` = corrected/expanded this revision; `🆕` = new scope.

### Foundations
1. **`yuio-overview`** ✅ — what yuio is, deps-free philosophy (`typing-extensions`
   only), when to reach for it vs argparse/click/rich/pydantic, module map. Add a
   pointer to the `yuio.string` module (scope 48) and the module-location cheat
   sheet (Part 5).
2. **`yuio-type-hint-pipeline`** ✏️ — how `from_type_hint()` (in `yuio.parse`) +
   `Annotated` + `yuio.ty` + the class-level magic markers
   (`__yuio_by_name__` / `__yuio_to_dash_case__` / `__yuio_doc_inline__` on
   enums; `__yuio_short_help__` on Config) compose. Markers are read via
   `getattr` at class level, **not** constructor args (`parse.py:2495-2570`,
   `config.py:1169`). Note: `__yuio_to_dash_case__` now also propagates into
   JSON-schema **and** `to_json_value` output, not just CLI parsing
   (`parse.py:2631-2638`), so serialized tokens match parsed input.
48. **`yuio-string-module`** 🆕 (foundational; was an API gap) — `yuio.string` is a
   real, separate module and the canonical home of the pure
   formatting/colorization types (`Format`, `JoinStr`, `JoinRepr`, `And`, `Or`,
   `Plural`, `Link`, `Indent`, `Stack`, `Hr`, `Wrap`, `ColorizedString`, `Repr`,
   `TypeRepr`, `Ordinal`, `WithBaseColor`, `Printable`, `Md`/`Rst`/`Hl`,
   `colorize`, `ReprContext`, `line_width` (measures rendered text width, used in
   `examples/widgets/vertical_layout.py`), and the `__colorized_*__`/`__rich_repr__`
   protocols). `yuio.io` re-exports **most** but not all (e.g. `Printable` is
   **not** re-exported — import it from `yuio.string`). Idiomatic to import
   `yuio.string` directly in a data/model layer with no I/O dependency
   (cl-keeper, whitelists). Everything under scopes 21–22 lives here.

### CLI building (`yuio.app`)
3. **`yuio-app-basics`** ✏️ — `@yuio.app.app()` (works with or without parens),
   function-signature → CLI mapping (positional-only params **and** `*args` →
   positional CLI args; keyword params → flags; `app.py:1458-1471`), `#:` doc
   comments, docstring → description, `main.run()` (exits the process, `NoReturn`).
   Fix: `doc_format` default is **`"rst"`** and accepts `"md"|"rst"|DocParser`
   (`app.py:985-987`). Field docs may be authored **either** as a preceding `#:`
   comment **or** as a trailing attribute-docstring string literal —
   `find_docs` supports both (`util.py:143-201`).
4. **`yuio-app-field`** ✏️ — the `yuio.config.field()` / `yuio.app.field()`
   indirection. **HARD FIX: there is no `default_factory` parameter** — the only
   default mechanism is `default=` (`config.py:840-857`). Confirmed params:
   `flags`, `env`, `parser`, `default`, `mutex_group`, `help_group`, `usage`,
   `option_ctor`, `merge`, **plus the previously-omitted** `completer`,
   `metavar`, `required`, `help`, `default_desc`, `show_if_inherited`. Constants:
   `yuio.DISABLED` / `yuio.MISSING` / `yuio.POSITIONAL` / `yuio.COLLAPSE` (drop
   `yuio.GROUP` — deprecated alias of `COLLAPSE`, see scope 46).
5. **`yuio-app-subcommands`** ✏️ — `@main.subcommand`, `aliases`,
   `subcommand_required`, parent-runs-first semantics,
   `App.lazy_subcommand(path, name, /, *, aliases, help)` (path may be
   `"module:dotted.path"`; `app.py:1167-1218`), `CommandInfo`,
   `SubcommandRegistrar`. **Adopter idioms:** call another subcommand's
   undecorated implementation via its `.wrapped` property to compose commands
   without re-parsing args (`app.py:1062-1069`; cl-keeper); hide a whole
   subcommand from `--help` with `@main.subcommand(help=yuio.DISABLED)`;
   dual-mode modules that are both a `lazy_subcommand` target and independently
   runnable via `if __name__ == "__main__": main.run()`.
6. **`yuio-app-option-shapes`** ✏️ — `bool_option()`, `count_option()`,
   `store_const_option()`, `store_true_option()` / `store_false_option()`,
   `parse_one_option()`, `parse_many_option()`, **`collect_option()`** (appends
   each occurrence into a list; `config.py:2392`), plus custom `option_ctor=`.
   The `option_ctor=` callable **receives** an `OptionSettings` (`config.py:2121`)
   and **returns** a `yuio.cli.Option[T]` — the `OptionCtor` type alias is
   `Callable[[OptionSettings], yuio.cli.Option[T]]` (`config.py:2223`); built-ins
   like `collect_option` return a `yuio.cli.Option` subclass.
7. **`yuio-app-groups`** ✏️ — **canonical module is `yuio.cli`** (re-exported by
   `yuio.app`): `MutuallyExclusiveGroup(*, required=False)` (`cli.py:751`),
   `HelpGroup(title, *, help, collapse)` (`cli.py:698`), and the group
   singletons `MISC_GROUP` (`cli.py:743`), `OPTS_GROUP` (`cli.py:737`),
   `SUBCOMMANDS_GROUP` (`cli.py:731`) — all re-exported by `yuio.app` — plus
   `ARGS_GROUP` (positional-args group, `cli.py:725`, **not** re-exported by
   `yuio.app`). Paragraph splitting in help.
8. **`yuio-app-completions`** ✏️ — the `--completions` flag is provided by
   `yuio.cli.CompletionOption` (installs bash/zsh/fish/pwsh scripts, supports
   `uninstall`; `cli.py:2038`). Attach a completer via
   `yuio.parse.WithMeta(completer=...)` (**`WithMeta` is in `yuio.parse`, not
   `yuio.complete`**, `parse.py:5601`) or the simpler `field(completer=...)`
   shortcut. Completers `File, Dir, Choice, List, Tuple, Alternative, Empty` in
   `yuio.complete`; `Choice` takes `yuio.complete.Option(completion, comment)`
   items (**distinct from `yuio.widget.Option`**). Subclass the `Completer` ABC;
   `Completion`/`CompletionCollector` are the public collector API.
9. **`yuio-app-error-handling`** ✏️ — `yuio.app.AppError` for runtime errors,
   `yuio.parse.ParsingError` for input errors, `App.is_dev_mode`. `yuio.io.Md` is
   a re-export of `yuio.string.Md`. `AppError` is a good base class to subclass
   for rich, typed exceptions — raise domain-specific subclasses and catch them at
   the right boundary. **Testing note:** messages can carry `<c ...>` tags and
   backtick code-spans; `__str__` strips the markup (stable), so
   `pytest.raises(match=...)` can target the un-marked-up substring — but wrapping
   and features like `yuio.string.Md` are not stable, so keep match patterns
   simple (jira-ci).

### Configs (`yuio.config`)
10. **`yuio-config-basics`** ✏️ — `yuio.config.Config`, fields-from-annotations,
    defaults live on the class and are never copied into instances,
    `Config(field=value)` init. **Cross-field validation is now first-class**
    (see gotcha #8 and scope 18): override the zero-arg `Config._post_validate()`
    raising `yuio.parse.ParsingError`, then call `Config.post_validate(*, path=,
    ctx=)` after loading/merging (`config.py:1759-1864`).
11. **`yuio-config-loading`** ✏️ — `load_from_json_file`, `load_from_yaml_file`,
    `load_from_toml_file`, `load_from_env(prefix=)`, `load_from_parsed_file`,
    precedence by call order. File loaders take keyword-only
    `ignore_unknown_fields=` and `ignore_missing_file=` (`config.py:1473-1481`).
    Add `IncludableConfig.load_with_includes()` as a real loading entry point
    (scope 49). The **documented env-under-CLI precedence pattern** is `cfg |=
    Config.load_from_env(prefix=...)` (or `config.update(...)`): env fills in what
    the CLI didn't set (`by_example/configs.rst:73`, `index.rst:88`).
12. **`yuio-config-merging`** ✏️ — `update()` / `|=` mutate in place and only
    override explicit (non-`MISSING`) fields; `l | r` returns a new config;
    custom per-field `merge=` functions; `yuio.util.merge_dicts` /
    `merge_dicts_opt` (None-aware; `util.py:298`). **Adopter idiom:** paired
    `extra_X` fields with a custom `merge=` (dict/set union) so user configs
    *add* entries instead of replacing the whole collection (cl-keeper).
13. **`yuio-config-nested`** ✏️ — nested Config fields auto-prefix flags/env by
    the containing field name. **There is no per-field `prefix=` parameter**;
    override or disable the prefix with `field(flags=, env=)` on the sub-config
    field (empty string disables). The only `prefix=` is the classmethod
    `load_from_env(prefix=)`. `yuio.config.inline()` (== `yuio.app.inline()`)
    flattens via `flags=""`/`env=""`.
14. **`yuio-config-schema`** ✏️ — `Config.to_json_schema(ctx)` returns a `Ref`;
    you **must** call `ctx.render(root, id=)` on the **same** `JsonSchemaContext`
    (`ctx = JsonSchemaContext(); schema = MyConfig.to_json_schema(ctx);
    ctx.render(schema, id=)`) to emit serializable JSON — render serializes that
    ctx's accumulated `$defs`, so a fresh context yields dangling `$ref`s
    (`generate_schema.rst:25-27`). Add
    `Config.to_json_value(include_defaults=)` for instance serialization and the
    `json_schema` type zoo (`Object/Ref/Array/Tuple/Dict/String/Integer/Number/
    Boolean/Null/Enum/OneOf/AnyOf/AllOf/Any/Never/Opaque/JsonValue`). **Adopter
    integration:** a `schema --check` subcommand diffing on-disk vs freshly
    rendered schema, wired into pre-commit **and** pytest (gitlab-token-watcher),
    alongside the Sphinx `write-started` hook.
49. **`yuio-config-includes`** 🆕 — `IncludableConfig`
    (`config.py:1912`): loaded files reference others via an `include` field
    (`list[str]|str|None`, hidden from env/CLI via `env=DISABLED`/`flags=DISABLED`).
    `load_with_includes(path)` resolves includes **depth-first** (each fully
    resolved, then merged into the including file via `Config.update`, so
    include-list order is merge order and **last include wins for scalars** while
    `merge=` callbacks run in include order). Paths resolve relative to the
    including file; `.json/.yaml/.yml/.toml` dispatch via `_load_one`; missing
    files and cycles raise `ParsingError` (customizable via `_on_missing` /
    `_on_cycle`). **Gotcha:** `post_validate()` is **not** run automatically after
    include resolution — call it yourself. This is the first-class way to do
    file-include resolution (hand-rolling one, as some projects have, is no longer
    necessary).

### Parsing & validation (`yuio.parse` + `yuio.ty`)
15. **`yuio-parsers-catalog`** ✏️ — full inventory verified: `Str, Int, Float,
    Bool, Decimal, Fraction, DateTime, Date, Time, TimeDelta, Seconds, Enum,
    Literal, Path, ExistingPath, NonExistentPath, File, Dir, GitRepo, Json, List,
    Set, FrozenSet, Dict, Tuple, Optional, Union, Regex, Bound, OneOf, Map, Apply,
    Lower, Upper, CaseFold, Strip, WithMeta, Secret`. Note `Gt/Ge/Lt/Le` and
    `LenGt/LenGe/LenLt/LenLe` are module-level **factory functions** returning
    `Bound`/`LenBound`, not classes. The module also exports the parser base
    classes (`ValueParser, WrappingParser, MappingParser, ValidatingParser,
    CollectionParser, PartialParser, Parser`) and contexts (`StrParsingContext,
    ConfigParsingContext`).
16. **`yuio-parsers-composition`** ✅ — `Gt(Int(), 0)` wrapping, `parse()` /
    `parse_many()` / `parse_config()`, partial parsers in `Annotated`,
    `from_type_hint()`, `register_type_hint_conversion` (decorator + `uses_delim=`),
    `suggest_delim_for_type_hint_conversion`. Accurate.
17. **`yuio-parsers-pitfalls`** ✅ — Union order (`Str()` last, it never fails),
    `parse()` splits on delimiter vs `parse_many()` does not, `Map` needs a
    reverse, partial parsers raise `TypeError("requires an inner parser")` if you
    call `.parse()` directly. Accurate.
18. **`yuio-parsers-custom`** ✏️ — implement `ValidatingParser` (override
    `_validate`; `parse.py:2036`) as the documented base for custom validators,
    or `Apply`/`Map` with custom validators. `Parser.post_validate` /
    `post_validate_with_ctx` hooks and `StrParsingContext`/`ConfigParsingContext`.
    Raise `ParsingError` with `fallback_msg` for secrets; register new type-hint
    conversions. **For whole-config invariants, point at `Config._post_validate`
    + `Config.post_validate()`, NOT a hand-rolled `Apply`/`Map` and NOT
    `__post_init__`.**
19. **`yuio-ty-shortcuts`** ✏️ — `PosInt, NonNegInt, PosFloat, NonNegFloat,
    NonEmptyStr, NonEmptyList, NonEmptySet, NonEmptyFrozenSet, NonEmptyDict,
    Pair` (`Annotated[tuple[K,V], Tuple(delimiter=":")]`), `Seconds, PosSeconds,
    NonNegSeconds, Path, ExistingPath, NonExistentPath, File, Dir, GitRepo`, and
    the `TimeDelta` family (`PosTimeDelta`/`NonNegTimeDelta` carry a
    `WithMeta(desc="HH:MM:SS")` annotation).

### IO: output (`yuio.io` print side)
20. **`yuio-io-printing`** ✏️ — `info/warning/success/error/failure/heading/hr/br`,
    level conventions, `error_with_tb`, `failure_with_tb`, and the general-purpose
    `raw()` primitive they all delegate to (exposes `tag`/`wrap`/`to_stdout`/
    `to_stderr`/`exc_info`; `io.py:1211`). Note these module-level functions are
    now thin proxies over a singleton `_DEFAULT_MESSAGE_CHANNEL`
    (`io.py:2815`) — relevant when swapping the default channel.
21. **`yuio-io-format-syntax`** ✏️ — color tags `<c ...>`, backtick code, escaping
    (`\<`, `\\`), printf flags `%r %#r %+r %#+r`, t-string flags `{x:#+}`. The
    format machinery (`colorize`/`ReprContext`/protocols) lives in **`yuio.string`**
    (scope 48), consumed via `yuio.io`. Rich-repr family is broader than one
    method: `__colorized_str__`, `__colorized_repr__`, **and** `__rich_repr__`.
    **Adopter idiom:** pass `wrap=False` to `info()` when building fixed-width
    printf-column tabular output, else yuio reflows the columns (whitelists).
22. **`yuio-io-helpers`** ✏️ — `JoinStr`, `JoinRepr`, `And`, `Or`, `Plural`,
    `Link`, `Indent`, `Stack`, `Hr`, `Format`, `Wrap`, `ColorizedString`, plus
    the omitted `Repr`, `TypeRepr`, `Ordinal`, `WithBaseColor`, `Md`, `Rst`, `Hl`.
    **All defined in `yuio.string`** and re-exported into `yuio.io`
    (`io.py:444-464`); `And`/`Or`/`Ordinal` are helper callables, not classes.
    `ColorizedString.splitlines() -> list[ColorizedString]` (`string.py:1033`)
    **keeps the trailing empty line** (unlike `str.splitlines`).
    `yuio.string.Printable` is **not** re-exported into `yuio.io`.
23. **`yuio-io-rst-md-hl`** ✏️ — `yuio.io.md()` / `rst()`; `hl(msg, /, *args,
    syntax, dedent=True)` (**first param is `msg`, `syntax` is a required keyword**
    accepting a name string or a `SyntaxHighlighter`). Parsers are
    `yuio.md.MdParser` / `yuio.rst.RstParser` (+ module-level `yuio.md.parse` /
    `yuio.rst.parse`) feeding the `yuio.doc` AST layer (`DocParser`, `Document`,
    `Formatter`). Highlighting registration via
    `yuio.hl.register_highlighter`/`get_highlighter`. **FALSIFIED: there is no SQL
    highlighter** — registered syntaxes are only `text/plain`, `py`/`python`/`repr`,
    `sh`/`bash`/`console`, `sh-usage`, `diff`, `json`, and the traceback family.
24. **`yuio-io-channels`** ✏️ — `MessageChannel` is **keyword-only** with many
    params: `MessageChannel(*, ignore_suspended, term, to_stdout, to_stderr,
    theme, multiline, highlighted, max_depth, width)`. It now **owns the render
    pipeline** (`raw()` resolves kwargs → `_make_ctx` → `_get_indent` → wrap →
    `_print`); the protected override hooks `_print` / `_make_ctx` / `_get_indent`
    (+ `make_repr_context`) are how custom channels redirect output — *override,
    do not call* (`io.py:2709-2794`). `get_term_from_stream` lives in
    **`yuio.term`** (not `yuio.io`): `get_term_from_stream(ostream, istream=None,
    /, *, allow_env_overrides=False)`. stderr vs stdout separation
    (`to_stdout=True`), `FORCE_COLOR`/`NO_COLOR`/`FORCE_NO_COLOR`/`--color`,
    `Theme.fallback_width=80`, `yuio.term.detect_ci()` as a runtime gate.

### IO: interaction (`yuio.io` input side)
25. **`yuio-io-ask`** ✏️ — `yuio.io.ask[T](msg, default=)` (**first param is `msg`,
    positional-only**). Widget dispatch is **parser-driven** (`parser.widget()`),
    not decided by `ask` itself: `Enum`→single-choice, `SecretString`→masked
    confirmed directly; `set[Enum]`/`list[T]`/`bool` dispatch is delegated to the
    parser. `parser=` override, `default_non_interactive=`, `/dev/tty` reads on
    Unix. **Adopter idiom:** `ask[bool | Literal["shell"]]` inside a `while ok is
    None:` loop to add a named escape-hatch (drop-to-shell) to a yes/no prompt
    (cl-keeper).
26. **`yuio-io-editor-shell`** ✏️ — `edit(text, /, *, comment_marker=None,
    editor=None, file_ext=".txt", fallbacks=None, dedent=False)`;
    `shell(*, shell=None, fallbacks=None, prompt_marker="")` (`prompt_marker` only
    works for Bash/Zsh/Fish/PowerShell); `wait_for_user()`, `detect_editor()`,
    `detect_shell()`. **Adopter idiom:** `edit(comment_marker=None)` disables
    auto-stripping so the app strips its own comment block via regex (cl-keeper).

### Tasks & progress (`yuio.io.Task` + custom widgets)
27. **`yuio-tasks-basics`** ✏️ — `yuio.io.Task(msg)` (**`msg` positional-only**),
    `progress(p)`, `progress(done, total, unit)`, `progress_size`, `progress_scale`,
    `progress(None)` to clear, `iter(seq)` **now with keyword-only `total=`** for
    unsized iterators / `as_completed` (raises `TypeError` if omitted for a
    non-`Sized` iterable; `io.py:3502-3569`), `comment(fmt, *args)`,
    `set_status(Task.Status.DONE/ERROR/RUNNING/PENDING)` (**it's `Task.Status`;
    there is no `yuio.io.Status`**). Convenience `running()/pending()/done()/
    error()`. `persistent=` is a top-level `Task.__init__` kwarg. Cross-link
    `LogTask` (50) and wait/poll (51).
28. **`yuio-tasks-nested`** ✏️ — Tasks **auto-attach to the enclosing
    `current_task()`** at construction (contextvar-backed; `io.py:3327-3330`), so a
    `Task` opened inside a `with task.subtask(...)` block nests automatically — no
    manual threading needed. The parent kwarg is **`parent=`** (a `Task` or
    `None`), **not `parent_task=`**; pass `parent=None` to force a root task.
    `subtask(msg, /, *, comment, persistent, initial_status)` hard-wires
    `parent=self`. **Subtasks are non-persistent by default** and auto-detach on
    `DONE`/`ERROR`. Task-tree visualization, priority-based auto-hide.
    `current_task()` / `copy_current_context()` are the propagation mechanism.
29. **`yuio-tasks-threading`** ✏️ — For
    `ThreadPoolExecutor`, wrap the submitted callable with
    `yuio.io.copy_current_context()` **at the submit boundary** (threads don't
    copy contextvars) so worker Tasks auto-nest; asyncio copies contextvars
    automatically (no helper). Drive completion with
    `Task.iter(as_completed(futures), total=len(futures))`. Confirmed protected
    primitives for custom tasks: `_lock`, `_request_update()`,
    `_widgets_are_displayed()`.
30. **`yuio-tasks-suspend`** ✏️ — `yuio.io.SuspendOutput()` (now explicitly a
    `MessageChannel` subclass whose prints bypass suppression); `orig_stdout()` /
    `orig_stderr()` are **module-level functions in `yuio.io`**, not methods; add
    `SuspendOutput.resume()` to resume before `__exit__`. When to use for
    subprocess control.
31. **`yuio-tasks-custom-widget`** ✏️ — subclass `TaskBase`, implement the
    **abstract** `_get_widget()` / `_get_priority()`; `attach()` / `detach()` are
    concrete inherited methods you **call** (typically from `__enter__`/`__exit__`).
    New `_make_widget(msg, *args, comment)` / `_widget_class` override hook for a
    custom task widget (LogTask uses it to pass `max_lines`). `Widget[Never]` base,
    `layout(rc)` / `draw(rc)`; `RenderContext` members `spinner_state`,
    `get_msg_decoration`, `set_color_path`, `write`, `move_pos`.
50. **`yuio-tasks-log`** 🆕 — `LogTask(Task)` (`io.py:3914`): a
    Task variant with a fixed-size rolling pane of recent log lines below the
    header, fed via `task.channel.info/warning/success/error` (a `MessageChannel`).
    `max_lines` controls pane size (**doc/code default inconsistency: 10 in code,
    5 in docstring/examples — flag it**). Non-interactive/CI falls back to the
    normal message pipeline (nothing dropped). Canonical example of the new
    channel override hooks (scope 24) and of streaming subprocess output straight
    into a pane via `exec(stdout=task.channel.info, stderr=task.channel.warning)`.
    New theme entries `task/log` color+decoration (scope 33/34).
51. **`yuio-tasks-wait-poll`** 🆕 (may fold into scope 27) —
    module-level `yuio.io.wait(duration, msg="Waiting", *, interval=0.1, unit="s")`
    / `async_wait(...)` show a Task and drive the bar for a fixed duration; backing
    them, `Task.iter_time(duration, *, interval=0.1)` / `async_iter_time(...)`
    yield elapsed `timedelta` on a wall-clock-aligned cadence, **clamping the final
    tick to `duration`** so a `for/else` (or `async for/else`) runs the `else`
    branch only on true timeout — the polling-until-ready idiom. `interval` must be
    `>0`. `Task` is a **synchronous** context manager even in asyncio (use plain
    `with` inside `async def`).

### Logging integration
32. **`yuio-logging`** ✏️ — **FIX the off-by-one:** default (no flag) → `WARNING`;
    `-v` → `INFO`; `-vv` (and beyond) → `DEBUG` (`app.py:1283-1286`). `-v/--verbose`
    is a `CountOption` on dest `_verbose`. `yuio.io.Handler()`, `yuio.io.Formatter`,
    `main.setup_logging = False` (also removes `--verbose`). **Adopter idiom:**
    `setup_logging=False` to install a custom `logging.Handler`+`Filter`, attaching
    the `Filter` to the `yuio.io.Handler` instance so child-logger records get
    tagged (whitelists). **Warnings:** route through Python's native `warnings`
    module (which already de-duplicates "once per location" — no hand-rolled
    dedup), then surface them through yuio's log handler by calling
    `logging.captureWarnings(True)` and configuring `warnings.filterwarnings(...)`
    once during main-app setup.

### Themes & colors (`yuio.theme` + `yuio.color`)
33. **`yuio-themes-basics`** ✏️ — subclass `DefaultTheme` (base classes
    `Theme`/`BaseTheme` also public), `colors` dict with path syntax. **FALSIFIED:
    `msg/decoration:task` is not a valid path** — the `msg/decoration` namespace
    has `info/warning/error/success/failure/heading/...`, while task colors live
    under the separate `task/...` namespace (e.g. `task/heading`,
    `task/progressbar/done/start`). Valid mixed examples: `msg/decoration:info`,
    `msg/text:heading/1`. Apply via `App.theme =`, `yuio.io.setup(theme=)`, or
    `load(term, theme_ctor=None)` / `Theme.set_color(path, color)`. New from
    LogTask: `task/log` color (`theme.py:1573`) + decoration (`theme.py:1304/1381`).
    **Adopter idiom:** pass `tag="<name>"` to `info/warning` to select a custom
    `msg/text:<name>` color path defined in a `Theme` subclass (cl-keeper).
34. **`yuio-themes-decorations`** ✏️ — `msg_decorations_unicode` vs
    `msg_decorations_ascii`, spinner pattern + `spinner_update_rate_ms`, progress
    bar symbols, `separate_headings`. Add the `spinner`/`static_symbol` decoration
    key (`theme.py:1318`), the numeric `progress_bar_width` attribute
    (`theme.py:796`), and the `task/log` decoration entry.
35. **`yuio-themes-adaptive`** ✏️ — **module fixes:** `darken`/`lighten`/
    `match_luminosity` are methods of **`ColorValue`** (yuio.color), **not `Color`**
    (`Color` has only `lerp` — `Color.darken` raises `AttributeError`). The
    `Lightness` enum (members `UNKNOWN`, `DARK`, `LIGHT` — `UNKNOWN` is first and
    is the default/failure branch to handle) and
    the `TerminalTheme` dataclass live in **`yuio.term`**; `term.terminal_theme` is
    `TerminalTheme | None` (guard for `None`); fields `background`, `magenta`,
    `lightness`. `Theme._set_color_if_not_overridden`.
36. **`yuio-color-api`** ✏️ — `Color`, `ColorValue`, `fore_from_rgb/hex`,
    `back_from_rgb/hex` (+ `kwargs` for styles), `|` composition, style/palette
    constants (`STYLE_DIM/ITALIC/UNDERLINE/...`, `FORE_*`/`BACK_*`). **Fixes:**
    `NO_WRAP_START`/`NO_WRAP_END` are in **`yuio.string`** (`string.py:566/579`),
    not `yuio.color`; `as_code()` **requires a `color_support: ColorSupport`
    argument** (not zero-arg). `ColorSupport` (`NONE/ANSI/ANSI_256/ANSI_TRUE`,
    `color.py:765`) is public.

### Widgets (low-level, `yuio.widget`)
37. **`yuio-widgets-builtins`** ✏️ — `Choice`, `Multiselect`, `Input`,
    `InputWithCompletion`, `VerticalLayout` (+ `VerticalLayoutBuilder`), `Line`,
    and the omitted `Grid`, `Text`, `Empty`, `SecretInput`. **FIX `Option`:** it is
    a dataclass `Option(value, display_text, *, ...)` — **`value` first,
    `display_text` second** (the plan had them reversed; `widget.py:3373-3395`);
    `display_text_prefix`/`display_text_suffix` are kw-only. **Standalone
    bootstrap** (the documented way to drive a widget outside an app, used in every
    `examples/widgets/*.py`): `term = yuio.io.get_term(); theme =
    yuio.io.get_theme(); result = widget.run(term, theme)`.
38. **`yuio-widgets-custom`** ✏️ — `Widget[T]` subclass, `layout(rc)→(min_height,
    max_height)`, `draw(rc)`, `event(KeyboardEvent)→Result[T]|None`,
    `@bind(Key.X, show_in_inline_help=True)`, multi-key bind, `Key.{ENTER, ESCAPE,
    ARROW_*}`, `WidgetHelp`, `help_data.with_action(...)`. Name the public types
    `Result[T]` and `RenderContext` (both in `widget.__all__`).

### Subprocess & git (`yuio.exec` + `yuio.git`)
39. **`yuio-exec`** ✏️ — `exec(*args, cwd, env, input,
    capture_io, stdout, stderr, text)` returns **`ExecResult[str]`** (or
    `ExecResult[bytes]` when `text=False`, or `None` when `capture_io=False`)
    carrying **both `.stdout` and `.stderr`**. **There is no `logger=`/`level=`**;
    routing is per-stream `stdout=`/`stderr=` `Handler`s
    (callable | `MessageChannel` | `Logger`/`LoggerAdapter` | logger-name `str` |
    list). Handlers are **printf-style `handler("%s", line)`** — a bare
    `Callable[[str], None]` must be wrapped with `yuio.exec.as_line_handler`; use
    `yuio.exec.with_prefix` for a per-line prefix. Default `stderr` (left
    `MISSING`) forwards to `logging.getLogger("yuio.exec")` at DEBUG with a `"-> "`
    prefix; pass `stderr=None` to silence. `ExecError` subclasses
    `subprocess.CalledProcessError` → 3rd arg is **`output=`**, not `stdout`.
40. **`yuio-git-repo`** ✏️ — `Repo(path, env)`, `.git(*args)`
    **returns `yuio.exec.ExecResult[bytes]`, not bytes** (`text` fixed `False`;
    `git.py:347-383`) — unwrap via `.git("rev-parse","HEAD").stdout.decode()` (and
    `.stderr` is available). `.status()`,
    `.print_status()`, `.log(*refs, max_entries)`, `.show(ref)`, `.trailers()`,
    `.branches()`/`.tags()`/`.remotes()`, plus read-only `.path`, `.root` (cached
    toplevel), `.git_dir`. **Adopter testing idiom:** exercise `Repo` code against
    real throwaway git repos built via subprocess fixtures, not mocks (jira-ci,
    whitelists).
41. **`yuio-git-types`** ✏️ — `Status` (changes/branch/upstream/ahead/behind),
    `Modification` enum, base `PathStatus` (`Status.changes` is `list[PathStatus]`)
    → `FileStatus`/`SubmoduleStatus` and → `UnmergedFileStatus`/
    `UnmergedSubmoduleStatus`, `Commit` (+ `.short_hash`, `.orig_ref`),
    `CommitTrailers`, `GitError` hierarchy. **`ongoing_operation` is NOT a Status
    field** — use methods `get_ongoing_operation() ->
    Literal["cherry_pick","merge","rebase","revert","bisect"] | None` and
    `has_ongoing_operation()`. Add `get/has_staged_changes`,
    `get/has_unstaged_changes`.
42. **`yuio-git-parsers`** ✏️ — `RefParser`, `TagParser`, `BranchParser`,
    `RemoteParser`; **`CommitParser` is a keyword-only factory: `CommitParser(*,
    repo)`** (positional raises `TypeError`). The `Ref`/`Tag`/`Branch`/`Remote`
    `NewType` markers in `yuio.git` drive those parsers via type-hint conversion
    (`ref: yuio.git.Ref`) — this is how adopters trigger them. `RefCompleter(repo
    | None, modes=None)` default set is **`{BRANCH, TAG, HEAD}`** (`REMOTE` is
    **not** in the default set).

### Auxiliary
43. **`yuio-secret`** ✏️ — `SecretValue(data)` (frozen/slots; masked: `str()` →
    `"***"`, `repr()` → `"SecretValue(***)"`), `SecretString = SecretValue[str]`
    (`.data` is a plain `str`),
    `parse.Secret(inner)` drives the masked `ask` widget, `ParsingError.fallback_msg`
    for safe error text. **Refine the `# type: ignore` note:** ordinary
    `SecretValue`/`.data` usage needs no ignore (cl-keeper/jira-ci use zero); the
    one place that needed a suppression is assigning `ask[SecretString](...)` back
    into a config field. Note adopters use Astral **`ty`**, so the suppression is
    `# ty:ignore[invalid-assignment, no-matching-overload]` (deploy-tools
    `notify.py:91`, gitlab-token-watcher), not pyright's `# type: ignore`.
44. **`yuio-dbg`** ✏️ — `bug_report=True` (or `ReportSettings`) on `@app()` adds
    `--bug-report`; `yuio.dbg.{print_report, ReportSettings, Report, EnvCollector}`
    and `report_exc` (a public context manager that swallows exceptions while
    collecting a report item). **Define the app outside `__main__`** so
    `_versions` can resolve package + dependency versions (gotcha #6).
45. **`yuio-sphinx-ext`** ✏️ — register `"yuio.ext.sphinx"`. The primary
    author-written directive is **`.. cli:autoobject::`** (pointed at Apps, Config
    classes, enums); the finer `cli:command/flag/argument/config/field/envvar` are
    generated targets. The `cli` domain registers **11 roles** (add `cli:arg`,
    `cli:opt`, `cli:cli`, `cli:obj`, `cli:env`, `cli:any` to the previously-listed
    `cli:cmd/flag/cfg/field`). Plus the conditional-content directives (scope 52).
46. **`yuio-constants-and-env`** ✏️ — **live constants: `DISABLED`, `MISSING`,
    `POSITIONAL`, `COLLAPSE`.** `yuio.GROUP` is a **deprecated alias of `COLLAPSE`**
    (not in `__all__`) — use `COLLAPSE`. Note the
    env-axis of `DISABLED`: `env=yuio.DISABLED` excludes a field from env loading
    (distinct from `flags=DISABLED` removing it from the CLI). `FORCE_COLOR` /
    `NO_COLOR` / `FORCE_NO_COLOR` (in `yuio.term`), `YUIO_DEBUG` /
    `YUIO_DEBUG_FILE`, `yuio.enable_internal_logging(...)`.
47. **`yuio-util`** ✏️ — `to_dash_case`, `dedent`, `find_docs` (extracts **both**
    `#:` comments and trailing attribute-docstrings), `merge_dicts`,
    `merge_dicts_opt`, `commonprefix`, `ClosedIO`, `UserString`. **`PrettyException`
    is `yuio.PrettyException` (defined in `yuio/__init__.py`), NOT `yuio.util`.**
52. **`yuio-sphinx-dual-mode-docs`** 🆕 — **officially demonstrated in yuio's own
    `examples/app`** (not just an adopter idiom): author one docstring that renders
    differently for `--help` vs Sphinx HTML using the conditional-content
    directives `.. if-opt-doc::` / `.. if-not-opt-doc::` / `.. if-sphinx::` /
    `.. if-not-sphinx::` inside command docstrings, `.description`, `.epilog`, and
    field docs, plus the cross-ref roles `:cli:cmd:`/`:cli:field:`/`:cli:cfg:`/
    `:cli:flag:` and the standalone `:flag:` role (`examples/app:26-46,88-194`).
    A fifth directive, `.. cut-if-not-sphinx::`, also exists (`doc.py:1176`,
    registered by `yuio/ext/sphinx/setup.py`) but is not shown in `examples/app`.
53. **`yuio-pep723-scripts`** 🆕 (adopter) — ship a yuio CLI as a self-contained
    PEP 723 single-file script (inline `# dependencies = ["yuio"]`,
    `#!/usr/bin/env -S uv run --script` shebang) run via `uv run --script`, rather
    than an installed package with a `[project.scripts]` entry point. A distinct
    distribution pattern (ai-provision cl-standup/cl-report bins,
    gitlab-token-watcher) the package-centric plan didn't cover.

---

## Part 2 — Common-Task Skills (the how-to)

### CLI scaffolding
- **Create a minimal CLI app** → 3
- **Add a `--verbose` count flag** → 6, 32 _(default→WARNING, `-v`→INFO, `-vv`→DEBUG)_
- **Add a positional path argument with completion** → 3, 4, 8, 19
- **Define short flag aliases (`-g`/`--greeting`)** → 4
- **Use Markdown/RST in help text** → 3, 23
- **Author one docstring for both `--help` and Sphinx** → 52
- **Add subcommands with aliases and shared setup** → 5
- **Compose one command from another (`.wrapped`) / hide a subcommand** → 5
- **Lazy-load subcommands to keep startup fast** → 5
- **Prevent two flags from being used together** → 7
- **Group flags into help sections** → 7
- **Generate shell completions for my CLI** → 8
- **Raise a rich error from inside a command** → 9, 23
- **Ship a CLI as a single-file `uv run --script`** → 53

### Configs
- **Load config from TOML, then env, then CLI with precedence** → 10, 11, 12
- **Include/compose config files (`include:` + base overrides)** → 49
- **Make a nested config; prefix or flatten its CLI flags** → 13, 4
- **Override a single env-var name or hide a field from CLI** → 4, 46
- **Custom merge for a `list[]` or `dict[]` field (add vs replace)** → 12
- **Validate cross-field constraints in a Config** → 10, 18 _(now first-class:
  `_post_validate` + `post_validate()`)_
- **Generate a JSON schema for IDE autocomplete; check drift in CI** → 14

### Input parsing
- **Validate "positive integer" / "non-empty string"** → 15, 19
- **Parse comma- or colon-separated lists** → 15, 17
- **Accept a `dict[str, int]` on the command line** → 15, 17
- **Parse a `Union[Enum, str]` argument the right way** → 17 _(Str last)_
- **Accept a value as JSON** → 15
- **Make an enum that parses by name and uses dash-case** → 15, 2 _(class-level markers)_
- **Lowercase / strip user input automatically** → 15, 18
- **Register a parser for a custom `NewType`** → 16, 18

### Output & formatting
- **Print success/warning/error with color** → 20, 21
- **Build color/format objects with no I/O dependency** → 48
- **Pretty-print a dataclass / dict with colors and multi-line** → 21
- **Print a list as "a, b, and c"** → 22
- **Render Markdown or RST block** → 23
- **Highlight a code snippet (JSON, Python, sh, diff — no SQL)** → 23
- **Print formatted output to a file / custom channel** → 24
- **Make my own object render with colors (`__colorized_str__`)** → 21, 48
- **Print to stdout (vs stderr) while keeping colors when not piped** → 24

### Interaction
- **Ask the user for a string / number** → 25
- **Ask for an enum choice; for a multi-select set** → 25
- **Ask for a password (masked)** → 25, 43
- **Yes/no prompt with a "drop to shell" escape hatch** → 25, 26
- **Open `$EDITOR` to edit a value, strip comment lines** → 26
- **Drop the user into a sub-shell and resume after** → 26
- **Allow `default_non_interactive` so it works in CI** → 25

### Progress & tasks
- **Show a spinner during a slow operation** → 27
- **Show a progress bar of N/total or bytes downloaded** → 27
- **Track completion of an unsized iterator / `as_completed`** → 27 _(`iter(total=)`)_
- **Show a rolling log pane for a long task** → 50
- **Wait/sleep with a progress bar; poll with a timeout** → 51
- **Stack nested subtasks for multi-stage work** → 28
- **Nest a subtask automatically (no manual threading)** → 28 _(`current_task()`)_
- **Run a subprocess while keeping the spinner clean / stream into a pane** → 30, 39, 50
- **Hand off to an interactive process and resume** → 26, 30
- **Build a custom task widget (Tox-style status line)** → 31, 38
- **Update task state from worker threads safely** → 29 _(`copy_current_context`)_

### Themes
- **Override a few colors only** → 33
- **Add a new `tag=` color I can use in messages** → 33
- **Adapt to light vs dark terminal background** → 35
- **Use ASCII decorations when unicode isn't supported** → 34

### Subprocess & git
- **Run a command; capture stdout, route stderr to a log/handler** → 39
- **Get git status / branch / ahead-behind** → 40, 41
- **Read the last N commits with bodies and trailers** → 40, 41
- **Tab-complete git refs in a `--branch` flag** → 8, 42
- **Detect an in-progress rebase/merge/cherry-pick/bisect** → 41

### Operations
- **Add a `--bug-report` flag with custom collectors** → 44
- **Document my CLI in Sphinx with cross-references** → 45, 52
- **Force colors on / off from env or flags** → 24, 46

---

## Part 3 — Routing Table (triggers → skills)

| User says / code shows | Primary | Also load |
|---|---|---|
| `@yuio.app.app`, `main.run()`, "CLI app" | 3 | 2, 4 |
| `yuio.app.field(...)`, `field(parser=)`, `field(completer=)` | 4 | 2, 15, 8 |
| `@main.subcommand`, `lazy_subcommand`, `.wrapped` | 5 | 3, 4 |
| "verbose flag", `-vv`, `count_option` | 6 | 32 |
| `MutuallyExclusiveGroup`, `HelpGroup`, "can't use both" | 7 | 4 |
| `--completions`, `WithMeta(completer=)`, "tab complete" | 8 | 42 (git refs) |
| `AppError`, `ParsingError`, "error message" | 9 | 21, 23 |
| `yuio.config.Config`, "load config" | 10 | 11, 12, 13 |
| `load_from_toml_file`, `load_from_env` | 11 | 12, 49 |
| `IncludableConfig`, `include:`, "base config", ".yaml include" | 49 | 11, 12 |
| `.update()`, `\|=`, `\|`, `merge=`, "merge configs" | 12 | 47 |
| nested Config, "prefix flags", `inline()` | 13 | 4, 10 |
| `to_json_schema`, `JsonSchemaContext`, `render()` | 14 | 45 |
| `post_validate`, `_post_validate`, "cross-field validation" | 10 | 18 |
| `from_type_hint`, `Annotated`, "type-driven" | 2 | 15, 16 |
| `yuio.parse.X`, "validate input", "positive int" | 15 | 17, 19 |
| `Union(...)`, "always returns string" | 17 | 15 |
| `Apply`, `Map`, `ValidatingParser`, `register_type_hint_conversion` | 18 | 15, 16 |
| `yuio.ty.PosInt`, `NonEmptyStr`, `Pair` | 19 | 15 |
| `yuio.io.info`, `success`, `error`, `raw`, "print colored" | 20 | 21 |
| `yuio.string`, `Format`, `colorize`, `Printable` (no I/O) | 48 | 21, 22 |
| `<c ...>`, backtick, `%#+r`, `__colorized_str__` | 21 | 48, 36 |
| `JoinStr`, `Plural`, `And/Or`, `Link`, `splitlines` | 22 | 48 |
| `yuio.io.md`, `rst`, `hl(msg, syntax=)`, "syntax highlight" | 23 | 21 |
| `MessageChannel`, `to_stdout`, `_print`/`_make_ctx`, "print to file" | 24 | 20, 50 |
| `get_term_from_stream` | 24 (via `yuio.term`) | — |
| `yuio.io.ask[...]`, "prompt user" | 25 | 15, 43 |
| `yuio.io.edit`, `shell`, `wait_for_user` | 26 | 30 |
| `yuio.io.Task`, "spinner", "progress bar" | 27 | 28, 50, 51 |
| `LogTask`, `task.channel`, "rolling log pane" | 50 | 27, 24 |
| `wait`, `iter_time`, `async_iter_time`, "poll with timeout" | 51 | 27 |
| `subtask`, `parent=`, `current_task`, "nested tasks" | 28 | 27 |
| `ThreadPoolExecutor` + Task, `copy_current_context`, "threads" | 29 | 28 |
| `SuspendOutput`, subprocess + spinner | 30 | 39 |
| `TaskBase` subclass, `_make_widget`, custom task widget | 31 | 38 |
| `-v`, `logging`, `yuio.io.Handler`, `setup_logging=False` | 32 | 24 |
| `DefaultTheme` subclass, `colors = {...}`, `tag=` | 33 | 34, 35 |
| spinner pattern, progress bar symbols, decorations | 34 | 33 |
| terminal background, light/dark, `Lightness` (`yuio.term`) | 35 | 33, 36 |
| `Color.fore_from_hex`, `lerp`, `ColorValue.darken`, `as_code(support)` | 36 | 35, 48 |
| `widget.run`, `Choice`, `Input`, `Option(value, display_text)` | 37 | 8 |
| `Widget[T]` subclass, `layout`, `draw`, `@bind` | 38 | 37 |
| `yuio.exec.exec`, `ExecResult`, `Handler`, "run subprocess" | 39 | 30, 50 |
| `yuio.git.Repo`, `.git().stdout`, `.status()` | 40 | 41 |
| `Modification`, `FileStatus`, `Commit`, `get_ongoing_operation` | 41 | 40 |
| `yuio.git.Ref`, `RefParser`, `CommitParser(*, repo)`, `RefCompleter` | 42 | 8, 40 |
| `SecretString`, `SecretValue`, `parse.Secret`, masked input | 43 | 25 |
| `bug_report=True`, `--bug-report`, `Report`, `report_exc` | 44 | 3 |
| Sphinx, `cli:autoobject`, `:cli:cmd:`, `if-sphinx` | 45 | 52, 14 |
| `.. if-sphinx::`, dual-mode docstrings | 52 | 45 |
| PEP 723, `uv run --script`, single-file CLI | 53 | 3 |
| `yuio.DISABLED`, `COLLAPSE`, `MISSING`, `POSITIONAL` | 46 | 4, 13 |
| `yuio.GROUP` (deprecated) | 46 | 4 |
| `__yuio_by_name__`, `__yuio_to_dash_case__` | 2 | 15 |
| `yuio.PrettyException`, `to_dash_case`, `merge_dicts` | 47 | — |

---

## Part 4 — Best Practices & Gotchas (cross-cutting)

Genuine traps in the *current* API that a first-time user hits. (Plain "the
function returns X" facts live in the scope bodies, not here.)

1. **Union parser order.** Strict parsers first; `Str()` is unfailing so it must
   be last. **Scope 17.**
2. **`ask()` reads from `/dev/tty`, not stdin.** Always provide a non-tty
   fallback (CLI arg, env var, `default_non_interactive=True`). **Scope 25.**
3. **`config.update()` only overrides explicit (non-default) fields.** Corollary:
   a `dict`/`list`-typed field with no default is left "not configured", so reading
   it raises `AttributeError` — use `getattr(cfg, name, default)`; avoid shared
   mutable class-level defaults by providing an `empty()`/`load()` classmethod
   factory instead of a bare `Config()` (whitelists). **Scope 12, 10, 11.**
4. **`Map`/custom parser needs a reverse function** to render JSON/repr/docs.
   **Scope 18.**
5. **`usage=yuio.COLLAPSE` collapses the field in the usage synopsis** (into a
   single `<options>` token) — it does **not** hide the field from the options
   listing. To hide from help use **`help=yuio.DISABLED`**; to drop from usage use
   **`usage=False`**; `flags=yuio.DISABLED` removes it from the CLI entirely
   (`config.py:911-919`). **Scope 4, 46.**
6. **Define the `@app`-decorated function outside `__main__`** for `--bug-report`
   dependency introspection. **Scope 44.**
7. **`parser=` and `Annotated[T, X]` both work; prefer `Annotated` for
   reusability** (all adopters do). **Scope 4, 15.**
8. **Cross-field config validation → override `Config._post_validate()`**
   (zero-arg, raise `yuio.parse.ParsingError`) and call
   `Config.post_validate(path=..., ctx=...)` after loading/merging (recurses
   bottom-up, decorates errors with path/ctx). It is **not** `__post_init__` (the
   common wrong guess) and is **not** automatic on construction — you must call it
   (`config.py:1759-1864`). **Scope 10, 18.**
9. **Enums opt into name/dash-case via class-level magic markers**
   (`__yuio_by_name__`, `__yuio_to_dash_case__`). Common alternative: a plain
   `enum.Enum` with a lowercase-dash string `.value` plus a `__str__` override,
   relying on yuio's **default value-based** parsing (`by_name` defaults to
   `False`). cl-keeper uses both deliberately. **Scope 2.**
10. **`Task.progress(None)` clears the bar but keeps the comment.** **Scope 27.**
11. **Call `_request_update()` before `yuio.io.info()` inside a task** to minimize
    redraws (verbatim in `examples/cookbook/custom_task.py:70-73`). **Scope 27, 31.**
12. **`SuspendOutput()` disables all output** incl. `sys.stdout`/`stderr`; bypass
    with `orig_stdout()`/`orig_stderr()`. **Scope 30.**
13. **Task colors live under the `task/...` namespace, not `msg/decoration`** —
    e.g. `task/progressbar/done/start`, `task/heading`; `msg/decoration:task` is
    not a valid path. Color paths mix `/` and `:` as namespaces
    (`msg/decoration:info`, `msg/text:heading/1`). (Note: yuio's own
    `examples/theme.py:30` ships a dead `msg/decoration:task` key — the real path
    is `task/decoration` — so don't copy it.) **Scope 33.**
14. **Custom widgets must `layout()` before `draw()`** every frame; layout can
    decide visibility. **Scope 38.**
15. **stderr is for messages; stdout is for program output.** Use `to_stdout=True`
    or a `MessageChannel`. **Scope 24.**
16. **exec's default stderr forwards to `logging.getLogger("yuio.exec")` at
    DEBUG** (with a `"-> "` prefix) — invisible unless you attach a handler. Pass
    `stderr=None` to silence, or a channel (e.g. `task.channel.warning`) to
    redirect it into a `LogTask` pane. **Scope 39, 50.**
17. **exec `Handler`s are printf-style `handler("%s", line)`** — a bare
    `Callable[[str], None]` does not satisfy `Handler`; wrap with
    `yuio.exec.as_line_handler`. **Scope 39.**
18. **A `Task` created inside another Task's `with`-block nests under it**
    (auto-attach to `current_task()`); the kwarg is `parent=` (not `parent_task=`)
    — pass `parent=None` for a root task. **Subtasks are non-persistent by
    default** and vanish on `DONE`/`ERROR` unless you pass `persistent=True`.
    **Scope 27, 28.**
19. **For `ThreadPoolExecutor`, wrap the submitted callable with
    `yuio.io.copy_current_context()`** at the submit boundary so worker Tasks nest
    (threads don't copy contextvars; asyncio does). **Scope 29.**
20. **`ColorizedString.splitlines()` preserves the trailing empty line** (unlike
    `str.splitlines`). **Scope 22.**

---

## Part 5 — Module-Location Cheat Sheet

The single biggest source of drift: symbols attributed to the module that
**re-exports** them instead of the one that **defines** them. An agent should
import from the canonical module (or the documented re-export), never guess.

| Symbol(s) | Canonical module | Notes |
|---|---|---|
| `MutuallyExclusiveGroup`, `HelpGroup`, `MISC_GROUP`, `OPTS_GROUP`, `SUBCOMMANDS_GROUP`, `ARGS_GROUP` | `yuio.cli` | `yuio.app` re-exports all **except** `ARGS_GROUP` |
| `WithMeta` (with `completer=`) | `yuio.parse` | not `yuio.complete` |
| `Option(completion, comment)` (Choice items) | `yuio.complete` | distinct from `yuio.widget.Option(value, display_text)` |
| `Format`, `JoinStr`, `And`, `Or`, `Plural`, `Link`, `Indent`, `Stack`, `Hr`, `Wrap`, `ColorizedString`, `Repr`, `TypeRepr`, `Ordinal`, `WithBaseColor`, `Md`, `Rst`, `Hl` | `yuio.string` | re-exported into `yuio.io` |
| `Printable` | `yuio.string` | **not** re-exported into `yuio.io` |
| `colorize`, `ReprContext`, `__colorized_*__`/`__rich_repr__` | `yuio.string` | used via `yuio.io` |
| `make_repr_context` | `yuio.io` | **NOT** `yuio.string` (`io.py:663`); `yuio.string` calls it as `yuio.io.make_repr_context` |
| `get_term_from_stream` | `yuio.term` | **not** in `yuio.io`; first param `ostream` |
| `ColorValue.darken/lighten/match_luminosity` | `yuio.color` | `Color` has only `lerp` (`Color.darken` → `AttributeError`) |
| `Lightness` (UNKNOWN/DARK/LIGHT), `TerminalTheme` | `yuio.term` | not `yuio.theme`/`yuio.color` |
| `NO_WRAP_START`, `NO_WRAP_END` | `yuio.string` | not `yuio.color` |
| `ColorSupport` | `yuio.color` | required arg to `Color.as_code()` |
| `PrettyException` | `yuio` (`__init__.py`) | **not** `yuio.util` |
| `merge_dicts`, `merge_dicts_opt` | `yuio.util` | aliased into `yuio.config` |
| `collect_option`, `OptionSettings`, `OptionCtor` | `yuio.config` | re-exported by `yuio.app` |
| `Ref`/`Tag`/`Branch`/`Remote` NewType markers | `yuio.git` | drive the git ref parsers via type-hint conversion |
| `Md` (`yuio.io.Md`) | `yuio.string` | `yuio.io.Md` is a re-export |

---

## Part 6 — Real-World Adopter Idioms (reviewed & pruned)

> Pruned and reframed per review. Idioms that were really project-specific
> engineering decisions were cut; a few were folded into their scopes (AppError
> subclassing and the exception-markup testing note → scope 9; env-under-CLI
> precedence → scope 11, where it's documented). Two remain open (flagged ⚠️).
> Attribution + scope in parentheses.

- **Compose commands by factoring functions, not `.wrapped`** — to share logic
  between subcommands, extract plain functions with a stable API and call them
  from each command; prefer this over invoking another subcommand's `.wrapped`
  (cl-keeper uses `.wrapped`; the factored form is cleaner) (5).
- **Hide a whole subcommand** — `@main.subcommand(help=yuio.DISABLED)`
  (cl-keeper; 5).
- **`field(completer=...)` direct kwarg** over `Annotated[T, WithMeta(completer=)]`
  when no other `WithMeta` customization is needed (whitelists, cl-keeper; 4/8).
- **Documented optional default** — `default=None, default_desc="Read from ENV_VAR",
  usage=True` keeps a secret/env field visible in `--help` with a human
  description instead of `None` (jira-ci, mrs, deploy-tools; 4/43).
- **`env=yuio.DISABLED`** to exclude a complex nested/list field from env loading
  while still allowing YAML/CLI (distinct from `flags=DISABLED`) (jira-ci; 4/46).
- **Union types for an alternative / escape-hatch parse** — `ask[bool |
  Literal["shell"]]` adds a named escape hatch to a yes/no prompt, and the same
  works in config **fields** (`field: SomeEnum | int`, `T | Literal[...]`); arms
  are tried in order (keep `Str` last — scope 17) (cl-keeper; 25, 15/17).
- **`tag=`-driven theming** — pass `tag="<name>"` to `info/warning` to select a
  `msg/text:<name>` color path (a documented `raw()` param) defined in a `Theme`
  subclass, so domain severities drive color without per-call `<c>` tags
  (cl-keeper; 20/33).
- **Field docs — `#:` or attribute-docstring** — both are officially supported;
  follow the project's house style, defaulting to `#:` (which yuio's own docs
  use) (3/47).
- **Real-repo git tests** — exercise `yuio.git` code against throwaway git repos
  built via subprocess fixtures, not `Repo` mocks (jira-ci, whitelists; 40/41).

---

## Appendix — Verification Provenance

- **Method:** 8 adversarial-validator agents (Opus) re-checked every scope against
  current source with `file:line` citations; 1 explorer (Opus) mapped the newest
  (unreleased-on-`main`) API surface; 5 explorers (Sonnet) re-scanned adopters; results
  reconciled by a synthesis pass under the yuio-docs-precedence rule. The
  `deploy-tools` scan was re-run on Opus after the first returned an empty result.
- **Note on the original draft:** it referenced a "Part 5" that did not exist and
  was built from a stale generated-docs snapshot; both are resolved here.
- **Provenance settled:** the `deploy-tools` re-scan confirmed the two original
  claims were grounded but imprecise — the `.base` overlay was a deploy-tools
  app-level convention (reviewed and cut as an idiom), and `parent_task=` was
  deploy-tools' own helper parameter, not a yuio API (yuio's parameter is
  `parent=`; scope 28).
- **Docs/examples harvest complete:** a dedicated pass over yuio's own `docs/` and
  `examples/` (the first pass only spot-checked them) confirmed every scope
  against the guide docs/cookbook and corrected three misattributions — dual-mode
  docs are yuio-demonstrated (scope 52), env-under-CLI precedence is the canonical
  documented recipe (scope 11), and `Link.from_path` is yuio-documented — plus
  added `get_term()`/`get_theme()` (scope 37) and `line_width` (scope 48).
