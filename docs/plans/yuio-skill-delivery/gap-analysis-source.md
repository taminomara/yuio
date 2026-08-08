# Gap Analysis: Human Sphinx docs vs. AI agent skill (`yuio`)

## Comparison Direction

**Current state** (checked for gaps): the human-facing Sphinx documentation at
`/home/taminomara/p/yuio/docs/source` — both its hand-written prose
(`by_example/*.rst`, `cookbook/*.rst`, `index.rst`, `installation.rst`,
`ext/*.rst`) **and** its autodoc-rendered surface, i.e. the docstrings in
`/home/taminomara/p/yuio/yuio/*.py` and `/home/taminomara/p/yuio/yuio/ext/sphinx/*.py`
that the thin `main_api/*.rst` / `internals/*.rst` stubs (`.. automodule::` /
`cli:autoobject`) pull in at build time.

**Desired state** (reference standard): the AI coding-agent skill at
`/home/taminomara/p/yuio/.agents/skills/yuio` — `SKILL.md` (router: Foundations,
Coverage map, Canonical-location traps, Routing table, 9 Cross-cutting traps,
Off-map rule) plus 11 `references/*.md` files.

Comparison is **unidirectional**: every finding below is a case where the AI
draft covers something (a fact, trap, or code-contrast) that the human docs
fail to establish for a reader, in whole or in part. Content that only the
human docs cover (tutorials, cookbook recipes, GIF demos, full Sphinx-domain
directive reference) is out of scope by design and is not reported as a gap.

## Scope

Comparison areas (mirroring the AI draft's reference files, each cross-checked
against the corresponding `.rst` prose and Python module docstrings):

- App/CLI building — `yuio.app`, `yuio.cli`, `yuio.complete`, `yuio` sentinels
  vs. `by_example/cli.rst`, `by_example/hello_world.rst`, `app.py`, `cli.py`,
  `complete.py`.
- Auxiliary — `yuio.secret`, `yuio.dbg`, `yuio.util`, `yuio.PrettyException`,
  `yuio.ext.sphinx`, dual-mode docstrings, PEP 723 pattern vs.
  `by_example/dbg.rst`, `ext/sphinx.rst`, `secret.py`, `dbg.py`, `util.py`,
  `ext/sphinx/__init__.py`, `ext/sphinx/domain.py`.
- Config — `yuio.config`, `yuio.json_schema` vs. `by_example/configs.rst`,
  `cookbook/generate_schema.rst`, `config.py`, `json_schema.py`.
- Exec/Git — `yuio.exec`, `yuio.git` vs. `exec.py`, `git.py`, relevant tips in
  `by_example/interactive_things.rst` and `cookbook/log_tasks.rst`.
- Foundations/parse — `yuio.parse`, `yuio.ty`, `yuio.string` type-hint pipeline
  vs. `by_example/parsers.rst`, `parse.py`, `ty.py`, `string.py`.
- IO interaction — `ask`/`edit`/`shell`/`wait_for_user` vs.
  `by_example/interactive_things.rst`, `io.py`.
- IO output — print functions, `raw()`, `MessageChannel`, logging wiring vs.
  `by_example/interactive_things.rst`, `cookbook/print_to_file.rst`, `io.py`,
  `hl.py`.
- Tasks — `Task`, `LogTask`, `SuspendOutput`, waiting vs.
  `by_example/interactive_things.rst`, `cookbook/concurrent_tasks.rst`,
  `cookbook/custom_tasks.rst`, `cookbook/log_tasks.rst`, `io.py`, `widget.py`.
- Themes/colors — `yuio.theme`, `yuio.color`, `yuio.term` vs.
  `by_example/themes.rst`, `theme.py`, `color.py`, `term.py`.
- Widgets — `yuio.widget` vs. `internals/widget.rst` stub, `widget.py`.

Excluded from deep line-by-line comparison (noted under "Areas Needing
Separate Analysis"): the full RST/Markdown/highlighting parser internals
(`yuio.md`/`yuio.rst`/`yuio.hl`/`yuio.doc` beyond the `hl()`/`Hl` syntax
argument), and the complete Sphinx `cli` domain role/directive reference
(verified as broadly well-covered; only one stale-docstring conflict is
reported).

## Actors and Modes Observed

The AI draft (`SKILL.md` frontmatter) explicitly names its addressee as an AI
coding agent: "Use when the request names yuio, when `import yuio` / `yuio.*`
appears, or when the project depends on yuio, and you are building or
debugging any of the above." Its content is organized as a router + trap list
optimized for an agent generating or reviewing code from memory, with no
distinction between interactive/batch modes of the agent itself.

The human docs address human readers in at least two distinct modes:
learners working sequentially through `by_example/*.rst` tutorials (with
generated terminal-recording GIFs), and reference-lookup readers landing
directly on an autodoc-rendered API page (`main_api/*.rst`,
`internals/*.rst`) or a `cookbook/*.rst` recipe for a narrow task. Neither
artifact addresses an end-user of a yuio-built CLI (that audience is instead
served indirectly, by the `--help` text yuio itself generates) or a
programmatic/API consumer distinct from "a person writing Python against
yuio." No actor served by the AI draft is entirely unaddressed by the human
docs — the gap is in depth/explicitness of specific facts (below), not in
audience coverage.

## Summary

Compared the human-facing Sphinx documentation (prose `.rst` files plus the
Python docstrings that the thin `main_api/`/`internals/` autodoc stubs
render) against the AI agent skill at `.agents/skills/yuio`, in the direction
current (human docs) → desired (AI draft). 27 gaps were found; the human docs
fully cover the remaining bulk of the AI draft's content (canonical-location
facts for most re-exports, the parser/config/task/theme reference material,
and nearly all of the bundled Sphinx extension's directives/roles), which is
reflected in the "no gap" areas noted throughout.

| Category | Count | Description |
|----------|-------|-------------|
| Missing | 8 | Elements in desired state with no current state correspondence |
| Partial | 11 | Elements present in both but incompletely covered |
| Divergent (Conflicting) | 7 | Elements addressing same concern in incompatible ways |
| Implicit | 1 | Assumed capabilities neither confirmed nor denied |

Full analysis written to: `/home/taminomara/p/yuio/docs/plans/yuio-skill-delivery/gap-analysis-source.md`

## Findings

**GAP-001: No `default_factory=` on `field()`**
- **Category:** Missing
- **Feature/Behavior:** `yuio.app.field()`/`yuio.config.field()` have no `default_factory=` parameter — `default=` (a literal value, e.g. `default=[]`) is the only mechanism, unlike `dataclasses.field`.
- **Current State:** `field()`'s docstring (`yuio/config.py:900-970`) documents every real parameter (`default`, `parser`, `env`, `flags`, ...) but never states that `default_factory` does not exist; a reader has to notice its absence from the signature rather than being warned against reaching for it.
- **Desired State:** app-cli.md, "Fields" section: "**There is no `default_factory=` parameter — `default=` is the only mechanism.** For a mutable default (list/dict/set), pass the literal value directly (`default=[]`)."
- **Why it matters:** an agent trained on `dataclasses`/pydantic conventions is likely to guess `default_factory=list` and get a `TypeError`/silently-wrong keyword; the human docs never pre-empt this guess.

**GAP-002: `BoolOption` auto-hides the flag that restates the current default**
- **Category:** Missing
- **Feature/Behavior:** A plain `bool` field with `default=False`/`default=True` gets an implicit negation flag; whichever of the two flags merely restates the current default is hidden from the default `--help` listing (still fully parseable) — `default=False` hides `--no-verbose`, `default=True` hides `--verbose`.
- **Current State:** `yuio/cli.py:1258-1300` (`BoolOption` class docstring) documents the pos/neg-flag mechanics and the `nargs=0` inline-argument requirement in detail, but never mentions listing-visibility. The actual hiding logic lives in `BoolOption.primary_long_flags` (`yuio/cli.py:1388-1401`), a `@functools.cached_property` override with **no docstring at all**.
- **Desired State:** app-cli.md, "Building an app" section: "...whichever flag merely restates the current default is hidden from the default `--help` listing while remaining fully parseable (`BoolOption.primary_long_flags`, `cli.py:1388-1401`)."
- **Why it matters:** an agent reviewing generated `--help` output (or writing tests against it) could conclude a flag is missing/broken when it is intentionally hidden but still functional.

**GAP-003: `App`/`app()`/`subcommand()` typed-kwarg subset mismatch**
- **Category:** Partial
- **Feature/Behavior:** Only `prog`/`usage`/`description`/`epilog`/`version`/`bug_report`/`is_dev_mode`/`doc_format` are typed kwargs of the `@app(...)` decorator; `help`, `subcommand_required`, `allow_abbrev`, `setup_logging`, `theme` are missing from both `app()` overloads (though the untyped implementation accepts them) — `App()`'s constructor types all five, `subcommand()`'s overloads type only `help`.
- **Current State:** `yuio/app.py:512-537` (the `app()` overloads) and `yuio/app.py:1072-1105` (`subcommand()` overloads) show the reduced parameter sets in their signatures, which autodoc renders, but no prose anywhere explains that the remaining five settings must be set via `App(...)` construction or by attribute assignment (`main.subcommand_required = False`) to stay `pyright --strict`-clean. `app.py`'s module docstring "App settings" section (lines ~148-170) lists all settings as `.. autoattribute::` entries without flagging the typing asymmetry.
- **Desired State:** app-cli.md, "Building an app" section, second-to-last paragraph: full explanation of which five settings are typed where, and the "Stay pyright-clean" recommendation.
- **Why it matters:** code that looks correct at a glance (`@app(subcommand_required=False)`) runs successfully at runtime but fails a strict type-check — a silent trap for agents that also run/trust `pyright --strict`.

**GAP-004: `.wrapped(...)` composition caveat (always returns `False`)**
- **Category:** Partial
- **Feature/Behavior:** `other.wrapped(...)` (composing one already-built `App`'s dispatch from another) marshals arguments into a `Config` and runs the full App dispatch machinery, which always returns `False` (`CommandInfo.__call__`) — never the wrapped function's own return value.
- **Current State:** `yuio/app.py:1063-1069` (`App.wrapped` property docstring) says only "The original callable what was wrapped by `app`." `CommandInfo.__call__`'s docstring (`yuio/app.py:661-666`) says only "Execute this command." — the `-> _t.Literal[False]` return type is visible in the rendered signature, but no prose connects this to the `.wrapped(...)` composition caveat. `by_example/cli.rst` shows `main.wrapped(greeting="sunshine")` with no caveat about return values.
- **Desired State:** app-cli.md, "Subcommands" section, "Idiom"/"Caveat": explicit warning not to write `result = other.wrapped(...)` expecting the wrapped function's own return value.
- **Why it matters:** an agent composing subcommands via `.wrapped()` (the documented idiom in `by_example/cli.rst`) could easily write `if other.wrapped(...): ...` expecting the inner function's boolean return, and get silently-wrong `False` every time.

**GAP-005: `main.run()` exit-code table**
- **Category:** Missing
- **Feature/Behavior:** `main.run()` exit codes: `0` on normal completion; `1` on `AppError`/`ParsingError`/`yuio.cli.ArgumentError` (no traceback); `130` on `KeyboardInterrupt`; `3` on any other exception (with traceback).
- **Current State:** `yuio/app.py:1231-1242` (`App.run` docstring) only says "this method does not return, it exits the program instead." The actual codes (`sys.exit(0)`/`sys.exit(1)`/`sys.exit(130)`/`sys.exit(3)`) appear only in the method body (`yuio/app.py:1290-1302`), not in any docstring, so they do not render into `main_api/app.rst`.
- **Desired State:** app-cli.md, "Error handling" section: full exit-code table with which exception maps to which code and print path.
- **Why it matters:** an agent writing shell-level tests or CI checks against a yuio CLI's exit status has no documented reference for what code to expect for a given failure mode.

**GAP-006: `yuio.GROUP` deprecated alias of `COLLAPSE`**
- **Category:** Missing
- **Feature/Behavior:** `yuio.GROUP` is a deprecated alias of `yuio.COLLAPSE` (`GROUP = COLLAPSE` in `yuio/__init__.py:124`) and is intentionally excluded from `__all__`, so it never appears in autodoc output.
- **Current State:** `docs/source/main_api/util.rst` documents `yuio.COLLAPSE` via `.. autodata::` but has no entry for `GROUP` anywhere (confirmed: `GROUP` is absent from `yuio/__init__.py`'s `__all__`, so `sphinx.ext.autodoc`/`autosummary` would not surface it even if referenced).
- **Desired State:** app-cli.md, "Constants & env" section, last line: "`yuio.GROUP` is a **deprecated alias of `COLLAPSE`**... and is **not** in `__all__` — use `COLLAPSE` in new code."
- **Why it matters:** an agent that encounters `GROUP` in older code (or guesses the name) has no documented signal that it's deprecated or what to migrate to.

**GAP-007: PEP 723 single-file script adopter pattern**
- **Category:** Missing
- **Feature/Behavior:** Shipping a yuio CLI as a single self-contained script via inline PEP 723 metadata (`# /// script` / `dependencies = ["yuio"]`) run with `uv run --script`, instead of an installed package.
- **Current State:** No match for "PEP 723" or "uv run --script" anywhere under `docs/source` or in any `yuio/*.py` docstring (grep confirmed zero hits). `installation.rst` only covers `pip install` and wheel-file installation.
- **Desired State:** auxiliary.md, "PEP 723 single-file scripts (adopter pattern)" section: full worked example with shebang, inline metadata block, and run instructions.
- **Why it matters:** this is a complete, self-contained usage pattern (relevant to yuio's "dependency-free... perfect for use in un-configured environments" pitch on the index page) that a reader/agent has no way to discover from the human docs at all.

**GAP-008: Config constructor/`update()`/`|`/`|=` never invoke a parser**
- **Category:** Missing
- **Feature/Behavior:** `Config(...)`, `update()`, `|`, `|=` assign values verbatim (already-Python-typed values expected); no parser runs. `MyConfig(n="5").n` is the string `"5"`, not `5`. Only `load_from_*`/`ask`/CLI/env go through a parser.
- **Current State:** `Config`'s class docstring (`yuio/config.py:1092-1107`) and the module docstring's "Merging configs" section describe *what* `update()`/`|`/`|=` merge (only explicitly-set fields) but never state that no parsing/coercion happens on construction — there is no `n="5"` counter-example anywhere in `config.py` or `by_example/configs.rst`. `by_example/configs.rst`'s worked examples always pass already-correctly-typed values (`Config(a="custom a", b="custom b")` where the fields are typed `str`), so the verbatim-assignment behavior is never exercised or called out.
- **Desired State:** SKILL.md, "Cross-cutting traps" #1: "**Parsing happens only on the type-hint pipeline.** Constructors, `Config(...)`, `update()`, `\|`, `\|=` assign values **verbatim** — no parser runs. `MyConfig(n="5").n` is the string `"5"`, not `5`." Also config.md, "Defining and instantiating" section.
- **Why it matters:** this is flagged as a cross-cutting trap in the AI draft precisely because it "silently produces code that imports and runs but is wrong" — an agent building a config from mixed-type kwargs (e.g. copying CLI-arg strings straight into a keyword constructor call) would get silently wrong values with no type error, and the human docs give no warning.

**GAP-009: `exec()`'s `env=` replaces, not merges, the child environment**
- **Category:** Partial
- **Feature/Behavior:** `env=` is forwarded verbatim to `subprocess.Popen(env=...)`: a non-`None` value **replaces** the entire child environment (dropping `PATH` too); use `env={**os.environ, "FOO": "bar"}` to extend instead. Same applies to `yuio.git.Repo(..., env=...)`.
- **Current State:** `exec()`'s docstring (`yuio/exec.py`, `:param env:` entry) says only "define the environment variables for the command" — no mention of full-replacement semantics or the `PATH`-dropping footgun. `yuio.git.Repo`'s constructor has no docstring covering `env=` at all beyond the signature.
- **Desired State:** exec-git.md, "`yuio.exec.exec`" section, bullet 2: explicit `env=` replacement warning and the `{**os.environ, ...}` fix, cross-referenced to `Repo(..., env=...)`.
- **Why it matters:** a very common and easy-to-write mistake (`env={"FOO": "bar"}` intending to *add* a variable) silently breaks the subprocess (no `PATH`, no locale, etc.) with no warning anywhere in the rendered docs.

**GAP-010 (Conflicting): `LogTask.channel` docstring claims a fallback that the implementation doesn't provide**
- **Category:** Divergent (Conflicting)
- **Feature/Behavior:** Whether `t.channel.info(...)` (and friends) still reach the user when the task widget isn't being drawn (non-interactive output, CI, redirected streams, `--quiet`).
- **Current State:** `LogTask`'s class docstring (`yuio/io.py:3914-3934`, rendered into `main_api/io.rst`) states: "Otherwise, output falls back to the regular message pipeline so messages are still visible in non-interactive shells." The actual implementation, `_LogTaskChannel._print` (`yuio/io.py:3892-3911`), does `if not owner._widgets_are_displayed(): return` — i.e. it **drops the line silently**, with no fallback to the regular pipeline. `docs/source/cookbook/log_tasks.rst` ("Non-interactive fall-back" section) repeats the same incorrect claim in prose: "the channel routes the same calls through the standard `MessageChannel` output... so messages still land in the log stream -- nothing is silently dropped."
- **Desired State:** tasks.md, "LogTask" section: "The `LogTask` docstring claims that when the widget isn't drawn..., `channel` falls back to the regular message pipeline. The implementation doesn't:... `t.channel.info(...)` is a silent no-op outside an interactive terminal. For guaranteed CI-visible logging, use the module-level `yuio.io.info`/... instead of `t.channel`."
- **Why it matters:** this is an active correctness bug in the published documentation (both the docstring and the cookbook prose): an agent following the human docs' explicit guidance would conclude `t.channel.*` calls are CI-safe, when in fact any log line written that way is silently lost outside an interactive terminal — a real production logging gap. Flagging as Conflicting rather than accepting at face value because the AI draft's claim is independently verifiable from `_LogTaskChannel._print`'s source, which was confirmed to match the AI draft's account, not the docstring's.

**GAP-011 (Conflicting): `LogTask.max_lines` default is documented inconsistently with itself**
- **Category:** Divergent (Conflicting)
- **Feature/Behavior:** The default value of `LogTask`'s `max_lines` parameter.
- **Current State:** `LogTask.__init__`'s two `@overload` signatures and the concrete `__init__` (`yuio/io.py:3956-3980`) all set `max_lines: int = 10`, but the class docstring one line above (`yuio/io.py:3915-3916`, and again at `:param max_lines:` in the docstring body) states the signature as `max_lines: int = 5` and "Defaults to ``5``." — a self-contradiction within the same rendered `main_api/io.rst` page. The underlying `yuio.widget.LogTask` widget's own default is a third value, also `5`.
- **Desired State:** tasks.md, "LogTask" section: "`max_lines` has an inconsistent default across layers — pass it explicitly rather than relying on it: the `LogTask.__init__` keyword default is `10`, its docstring/examples say `5`, and the underlying `yuio.widget.LogTask` widget's own default is `5`."
- **Why it matters:** an agent reading only the docstring (as rendered in `main_api/io.rst`) would reasonably expect `max_lines=5` and could get surprised by a pane holding twice as many lines as documented.

**GAP-012 (Conflicting): `git.Status` has_staged_changes/has_unstaged_changes docstrings have staged/unstaged swapped**
- **Category:** Divergent (Conflicting)
- **Feature/Behavior:** Which of `has_staged_changes()`/`get_staged_changes()` vs. `has_unstaged_changes()`/`get_unstaged_changes()` actually reports staged vs. unstaged changes.
- **Current State:** `yuio/git.py:1197-1249` — `has_staged_changes()`'s docstring reads "Return `True` if there are **unstaged** changes..."; `get_staged_changes()`'s docstring reads "Return iterator over all **unstaged** changes..."; `get_unstaged_changes()`'s docstring reads "Return iterator over all **staged** changes..." — i.e. every one of the four docstrings names the wrong category, exactly inverted, and this text renders directly into `main_api/git.rst`. The implementations are correct (`get_staged_changes` filters on `change.staged`; `get_unstaged_changes` filters on `change.tree`/`UnmergedFileStatus`) — only the prose is wrong.
- **Desired State:** exec-git.md, "Git status & commit types" section: "Their docstrings in source have 'staged'/'unstaged' swapped — trust the method names and the fields above, not the docstring text."
- **Why it matters:** this is a verified, exact documentation bug in the published API reference — a reader who trusts the rendered docstring text (rather than the method name) will use the wrong method and get the opposite of the intended change set (e.g. building a "you have uncommitted staged changes, commit them" check that actually fires on unstaged changes).

**GAP-013: `RefCompleter`'s default `modes` not spelled out in prose**
- **Category:** Partial
- **Feature/Behavior:** `RefCompleter(repo, modes=None)` defaults to `{BRANCH, TAG, HEAD}` — `REMOTE` is *not* included by default and must be passed explicitly.
- **Current State:** `yuio/git.py:1312-1324` — `RefCompleter`'s `:param modes:` docstring says only "which objects to complete"; the actual default set is visible only by reading the `__init__` body (`self._modes = modes or {RefCompleterMode.BRANCH, RefCompleterMode.TAG, RefCompleterMode.HEAD}`, `yuio/git.py:1327-1331`), which is not rendered as prose (only the `modes: set[RefCompleterMode] | None = None` signature renders, which doesn't reveal what `None` resolves to).
- **Desired State:** exec-git.md, "Git ref parsers & completion" section: "Default `modes` is **`{BRANCH, TAG, HEAD}`** — `REMOTE` is *not* included by default, pass it explicitly."
- **Why it matters:** an agent wiring up branch/tag/remote completion could reasonably assume `REMOTE` refs complete by default and be surprised when they silently don't.

**GAP-014: `ask`'s parser-driven widget-dispatch table**
- **Category:** Missing
- **Feature/Behavior:** Which `yuio.parse.Parser` subclass produces which interactive widget under `ask[T]` — e.g. `Enum` → single-choice list, `Bool` → yes/no choice, any `is_secret()` parser → masked input (checked first), `Set` with an inner `.options()`-supporting parser and ≤25 options → `Multiselect`, other `List`/`Set`/scalar parsers → plain text `Input`, `Union` where every arm has `.options()` → one combined `Choice`, `Union` with any arm lacking `.options()` → falls back to a single text `Input` for the whole union.
- **Current State:** `ask`'s class docstring (`yuio/io.py:1409-1479`) only says "`ask` accepts generic parameters, which determine how input is parsed... if you're asking for an enum element, Yuio will show user a choice widget" — one example (`Enum`), no table, no mention of the secret/`Multiselect`/`Union` dispatch rules. The base `Parser.widget()` abstract method's docstring (`yuio/parse.py:1251-1269`) is generic ("Return a widget for reading values of this parser") with no cross-parser overview; the dispatch logic is spread across 14 separate `.widget()` implementations in `parse.py` with no single documented summary.
- **Desired State:** io-interaction.md, "Widget dispatch is parser-driven, not `ask`-driven" section: full table plus the `ctx.term.can_run_widgets` gating condition and the raw-input fallback branch.
- **Why it matters:** an agent trying to predict or control which widget `ask[T]` shows for a given type (a common customization request) has to reverse-engineer this from 14 scattered implementations; nothing in the human docs assembles the rule set in one place.

**GAP-015 (Conflicting): `Literal`'s docstring claims it respects `__yuio_to_dash_case__`, but the check is a no-op**
- **Category:** Divergent (Conflicting)
- **Feature/Behavior:** Whether `yuio.parse.Literal(*SomeEnumMembers)` dash-cases tokens when the enum sets `__yuio_to_dash_case__ = True`.
- **Current State:** `Literal`'s class docstring (`yuio/parse.py:2697-2711`) states: "If instances of `enum.Enum` are passed, `Literal` will rely on enum's `__yuio_by_name__` and `__yuio_to_dash_case__` attributes to parse these values." The implementation (`yuio/parse.py:2718-2731`) reassigns `value = value.name`/`value.value` *before* checking `getattr(type(value), "__yuio_to_dash_case__", False)` — at that point `type(value)` is `str`/`int`, not the enum class, so the `getattr` always returns `False` and dash-casing silently never happens for `Literal` (it does work correctly for the plain `Enum` parser, which checks the marker before reassigning).
- **Desired State:** foundations.md, "Class-level magic markers" section: "`Literal(...)` has no override and, for enum-valued literals, reads `__yuio_by_name__` off each value's class correctly... Its `__yuio_to_dash_case__` read is a no-op... A `Literal(SomeEnum.A, SomeEnum.B)` built from members of an enum with `__yuio_to_dash_case__ = True` still parses/serializes plain, non-dash-cased tokens — don't rely on `Literal` for dash-casing; use the `Enum` parser directly instead."
- **Why it matters:** an agent that read the `Literal` docstring at face value and set `__yuio_to_dash_case__ = True` expecting dash-cased CLI tokens from `Literal(...)` would ship a parser that silently accepts only the un-dash-cased original names — verified as an exact behavioral/documentation mismatch by reading `yuio/parse.py`'s `Literal.__init__`.

**GAP-016: `YUIO_THEME_PATH` env var and its beta status are undocumented**
- **Category:** Missing
- **Feature/Behavior:** `yuio.theme.load()` overlays a theme from a JSON file named by the `YUIO_THEME_PATH` env var, on top of whatever `Theme` class was passed; this JSON-based loading path is marked internally as beta/not-yet-ready.
- **Current State:** `load()`'s only docstring text (`yuio/theme.py:1762-1768`) is "Loads a default theme." — the entire `YUIO_THEME_PATH` mechanism (env var name, JSON schema via the internal `ThemeData` config, merge/include behavior) is documented only via a source-code comment, `# NOTE: loading themes from json is beta, don't use it yet.` (`yuio/theme.py:1772`), which is **not** a docstring and does not render into Sphinx output. `docs/source/main_api/util.rst`'s "Environment variables" section lists `YUIO_DEBUG`, `YUIO_DEBUG_FILE`, `FORCE_COLOR`, `NO_COLOR`, `FORCE_NO_COLOR` but has no entry for `YUIO_THEME_PATH`. (`by_example/themes.rst`'s `vhs-inline` blocks set `Env "YUIO_THEME_PATH" ...` to script GIF recordings, but that source text is a build-time recording script, not prose rendered for readers.)
- **Desired State:** themes-colors.md, "Applying a theme" section: "`load()` additionally overlays a theme from the `YUIO_THEME_PATH` JSON file if that env var is set — inline source comments mark this JSON-based loading as beta, so don't build a theme-authoring workflow around it yet."
- **Why it matters:** a reader/agent has no documented way to discover this env var exists at all, let alone that it's beta and shouldn't be relied on for a themeing workflow — the only way to find it is reading `theme.py`'s `load()` function body.

**GAP-017 (Conflicting): `VerticalLayout.builder()` doesn't exist, but its own docstring's example calls it**
- **Category:** Divergent (Conflicting)
- **Feature/Behavior:** How to construct a `VerticalLayout` that forwards keyboard events to one of its children.
- **Current State:** `VerticalLayoutBuilder`'s class docstring (`yuio/widget.py:2324-2340`, rendered into `internals/widget.rst`) shows the usage example `widget = VerticalLayout.builder() \` `.add(...)`  `.add(..., receive_events=True)` `.build()`. Grepping `widget.py` confirms **no `def builder` exists anywhere in the module** — `VerticalLayout.builder()` is not a real method; the documented example would raise `AttributeError` if copy-pasted verbatim. The correct construction is `VerticalLayoutBuilder()` directly.
- **Desired State:** widgets.md, "Stacking widgets: `VerticalLayout`" section: "**`VerticalLayout.builder()` does not exist**, despite appearing in the module's own docstring example — construct `VerticalLayoutBuilder()` directly."
- **Why it matters:** this is a verified, broken code example in the published API reference (`internals/widget.rst`) — an agent copying the documented idiom verbatim gets a runtime `AttributeError`.

**GAP-018: `Widget.run()`'s un-overridable key interceptions are undocumented**
- **Category:** Partial
- **Feature/Behavior:** `Ctrl+C` (raises `KeyboardInterrupt`), `Ctrl+L` (redraw), and `F1` (toggle help menu) are intercepted by `Widget.run()` before `@bind` dispatch and cannot be overridden by a widget's own bindings.
- **Current State:** `Widget.run()`'s docstring (`yuio/widget.py:1490-1494`) is just "Read user input and run the widget." The module docstring (`yuio/widget.py:60-75`, "Widget help" section) documents that `F1` opens the help menu, but nowhere states that `F1`/`Ctrl+C`/`Ctrl+L` are reserved and take priority over any `@bind`-registered handler on the same keys.
- **Desired State:** widgets.md, "The `Widget[T]` contract" section: "`Ctrl+C` (raises `KeyboardInterrupt`), `Ctrl+L` (redraw), and `F1` (toggle help menu) are intercepted by `run()` before dispatch — they can't be overridden by a widget's own bindings."
- **Why it matters:** an agent building a custom widget that tries to `@bind(Key.F1)` (or Ctrl+C/Ctrl+L combos) for its own purpose would silently never see that binding fire, with no documented explanation why.

**GAP-019 (Conflicting): Sphinx extension's own docstring states a stale cross-reference search order**
- **Category:** Divergent (Conflicting)
- **Feature/Behavior:** The lookup order `:cli:any:`/`cli:obj`-style ambiguous cross-references use across the cfg/cmd/env namespaces.
- **Current State:** `yuio/ext/sphinx/__init__.py`'s module docstring, `cli:any` role entry: "References any Yuio object. First it tries to look up object in |cmd| namespace, then in |cfg| namespace, and finally in namespace for environment variables" (renders into `docs/source/ext/sphinx.rst` via `.. automodule:: yuio.ext.sphinx`). The actual implementation, `AnyXRefRole` resolution in `yuio/ext/sphinx/domain.py:1085-1089`, does `if _SIG_RE.match(target): search cfg` **first**, then `search_in_cmd`, then `search_in_env` — i.e. cfg-then-cmd-then-env, not cmd-then-cfg-then-env as the docstring states.
- **Desired State:** app-cli.md ... auxiliary.md, "Sphinx extension" section: "Runtime order is cfg-then-cmd-then-env, gated on `_SIG_RE`; the extension's own docstring... says cmd-then-cfg-then-env — that docstring is stale, trust the code."
- **Why it matters:** verified as an exact inversion between the published docstring and the actual resolution code — a reader relying on the documented order to predict which object an ambiguous `:cli:any:`/`:cli:obj:` reference resolves to (e.g. when names collide across namespaces) will draw the wrong conclusion.

**GAP-020 (Conflicting): `Hl`/`hl()` docstrings advertise `SyntaxHighlighter`-instance support that doesn't work**
- **Category:** Divergent (Conflicting)
- **Feature/Behavior:** Whether `syntax=` on `yuio.string.Hl`/`yuio.io.hl()` accepts a `yuio.hl.SyntaxHighlighter` instance directly, or only a registered syntax-name string.
- **Current State:** Both `Hl`'s docstring (`yuio/string.py:3720-3735`, `:param syntax:` — "name of syntax or a `yuio.hl.SyntaxHighlighter` instance") and `hl()`'s docstring (`yuio/io.py`, same wording) advertise instance support. Passing a `SyntaxHighlighter` instance does not raise at the call site; `get_highlighter`'s internal `syntax.lower()` call throws `AttributeError` on a non-string, and that exception is caught by `ReprContext._print`'s broad `except Exception` swallow, which prints inline `AttributeError: 'YourHighlighter' object has no attribute 'lower'` text instead of highlighting the code or raising a clear error.
- **Desired State:** io-output.md, "Markdown, RST, and syntax highlighting" section: "`syntax` is a **required keyword** and takes a registered syntax-name string only... **not** a `yuio.hl.SyntaxHighlighter` instance, despite the `hl()`/`Hl` docstrings advertising instance support... To use a custom highlighter, register it first — `yuio.hl.register_highlighter([name], highlighter)` — then pass `name`."
- **Why it matters:** an agent following the documented "instance accepted" claim would pass a highlighter object and get a confusing inline error message baked into the printed output rather than a clear exception — a debugging trap directly caused by the docstring being wrong.

**GAP-021: Same-named-but-distinct-type collisions are not cross-referenced from either definition**
- **Category:** Partial
- **Feature/Behavior:** `yuio.complete.Option(completion, comment)` vs. `yuio.widget.Option(value, display_text)`; `yuio.parse.Map`/`Apply` (parser wrappers) vs. `yuio.widget.Map`/`Apply` (widget wrappers); `yuio.widget.Task.Status` vs. no `yuio.io.Status`.
- **Current State:** Each type is correctly and separately documented on its own module page (`internals/complete.rst`/`internals/widget.rst` via `yuio/complete.py:841-847`, `yuio/widget.py:3373-3378`, etc. — field orders and semantics are individually accurate). None of the docstrings cross-reference the identically-named counterpart in the other module or warn that the two are unrelated; a reader who has only seen one of the two pages has no signal that a same-named-but-different type exists elsewhere.
- **Desired State:** SKILL.md, "Canonical-location traps" table: explicit rows for `Option` ("two distinct types"), `Map`/`Apply` ("two distinct types"), `Task.Status` ("there is no `yuio.io.Status`").
- **Why it matters:** an agent recalling "yuio has an `Option` type with fields `(value, display_text)`" from having read `yuio.widget`'s docs could apply that field order when actually working with `yuio.complete.Option(completion, comment)`, producing a `TypeError` or (worse) silently-swapped-argument bugs if both are two-field constructors of compatible-looking types — the human docs give no proactive warning that this collision exists, unlike the AI draft's dedicated trap table.

**GAP-022: `App`'s `_command_info` parameter naming/leading-underscore rule**
- **Category:** Partial
- **Feature/Behavior:** Any parameter name is allowed only if it is not leading-underscore, except the exact name `_command_info` (typed `yuio.app.CommandInfo`), which opts into subcommand-dispatch control; any other leading-underscore parameter name raises `TypeError`.
- **Current State:** `app.py`'s module docstring, "Controlling how sub-commands are invoked" section (lines ~206-230), documents `_command_info` itself and its usage thoroughly, but never states that *other* leading-underscore parameter names are rejected with `TypeError` — that behavior exists only in code (`yuio/app.py:1048-1054` region checks specifically for `_command_info`, with rejection logic for other underscore-prefixed names elsewhere in the same file, undocumented).
- **Desired State:** app-cli.md, "Building an app" section: "A special parameter `_command_info: yuio.app.CommandInfo`... opts into inspecting/controlling subcommand dispatch... Any other leading-underscore parameter name raises `TypeError`."
- **Why it matters:** an agent adding a private-looking helper parameter (e.g. `_internal_flag`) to an app function for its own bookkeeping would hit an undocumented `TypeError` with no cross-reference back to why underscore-prefixed names are special.

**GAP-023: `MessageChannel.raw()`/module-level `raw()` default-resolution split is not spelled out for readers**
- **Category:** Partial
- **Feature/Behavior:** `raw()` exists twice — `MessageChannel.raw()` (used by custom channel instances, whose parameters default to `yuio.MISSING` and get resolved against the channel's own stored per-message defaults) and the module-level `yuio.io.raw()` (which `info`/`warning`/etc. delegate to, exposing the same parameters with concrete `False`/`None` defaults that never resolve against a channel). Defaults are irrelevant when calling either one directly with explicit kwargs; the distinction only matters when subclassing `MessageChannel` or reading source.
- **Current State:** `MessageChannel`'s docstring documents its constructor kwargs as becoming "per-message defaults," and the module-level `raw()`'s own docstring (`yuio/io.py:1211` region) documents each parameter individually, but neither docstring cross-references the other or explains that there are two `raw()` implementations with different default-resolution behavior.
- **Desired State:** io-output.md, "`raw()` — the primitive every print function delegates to" section: explicit two-paragraph explanation of `MessageChannel.raw()` vs. module-level `yuio.io.raw()` and when the distinction matters.
- **Why it matters:** an agent implementing a custom `MessageChannel` subclass and inspecting `raw()`'s defaults for guidance could be misled by which `raw()` they're looking at; the human docs don't flag that there are two.

**GAP-024: `CommandInfo`/`SubcommandRegistrar` typed-Protocol nature of `subcommand()`'s no-callable return**
- **Category:** Partial
- **Feature/Behavior:** `main.subcommand(...)` called without a callable (`@main.subcommand(aliases=[...])` decorator-factory form) returns a `SubcommandRegistrar` — a `Protocol` typing the decorator-factory — which then applies to either a bare function or an already-built `App`; passing an already-`@app`-decorated `App` object (a plain call, not decorator syntax) reuses that object's own settings, and `usage`/`description`/`epilog`/`subcommand_required` passed to `subcommand()` are ignored in that case.
- **Current State:** `app.py`'s module docstring covers the basic `@main.subcommand` decorator pattern and `lazy_subcommand`, but the specific "passing an already-built `App` object silently ignores the `usage=`/`description=`/... kwargs you gave `subcommand()`" nuance, and the `SubcommandRegistrar` `Protocol` type's existence/purpose, are not covered in prose anywhere; they are visible only via the `subcommand()` overload signatures (`yuio/app.py:1072-1105`).
- **Desired State:** app-cli.md, "Subcommands" section: "Passing an already `@app`-decorated `App` object as the callable... reuses that object's own settings — `usage`/`description`/`epilog`/`subcommand_required` passed to `subcommand()` are ignored in that case. This is how a module can be both a `lazy_subcommand` target and independently runnable via its own `if __name__ == '__main__': main.run()`."
- **Why it matters:** an agent trying to override a reused sub-`App`'s description/epilog by passing them to the parent's `subcommand(...)` call would have those arguments silently no-op, with no documented explanation.

**GAP-025: `WithMeta`'s canonical-module trap is not called out as a trap**
- **Category:** Partial
- **Feature/Behavior:** `WithMeta` (used to attach a completer or override description text) is canonical in `yuio.parse`, not `yuio.complete`, even though its main practical use is attaching a `yuio.complete.Completer`.
- **Current State:** `WithMeta`'s class docstring (`yuio/parse.py:5601-5617`) documents its parameters correctly, and its placement in `parse.py` (rendered on `main_api/parse.rst`) is itself evidence of the canonical module — but no docstring anywhere (in `parse.py` or `complete.py`) proactively warns a reader who is working in `yuio.complete` that the class they need for wiring a completer onto a field actually lives in `yuio.parse`.
- **Desired State:** SKILL.md, "Canonical-location traps" table: "`WithMeta` (with `completer=`) | `yuio.parse` | **not** `yuio.complete`." Also app-cli.md, "Completions" section: "**`WithMeta` is defined in `yuio.parse`, not `yuio.complete`**, even though its main use is attaching a completer."
- **Also applies to (same pattern, not separately itemized):** `ARGS_GROUP` (`yuio.cli`, not re-exported by `yuio.app`) and `get_term_from_stream` (`yuio.term`, not `yuio.io`) — both are correctly documented in their true home module (confirmed: `app.py`'s re-export list at lines 439-444/473-481 conspicuously omits `ARGS_GROUP`, and `term.py`'s module docstring documents `get_term_from_stream`), so these two are implicitly discoverable by absence rather than actively mis-documented; `WithMeta` is flagged specifically because an agent's most natural search path (looking inside `yuio.complete` for anything completion-related) would not find it there at all.
- **Why it matters:** an agent searching `yuio.complete` for how to attach a completer via `Annotated` (rather than `field(completer=...)`) would not find `WithMeta` there and might either miss the feature or misattribute it.

**GAP-026: `Task.Status` widget re-used across `Task`/`LogTask`/custom tasks and the "no `yuio.io.Status`" trap**
- **Category:** Implicit
- **Feature/Behavior:** `Task.Status` (used throughout `yuio.io.Task`'s public API, e.g. `initial_status=Task.Status.RUNNING`) is actually `yuio.widget.Task.Status` re-exported by name only, with no `yuio.io.Status` type existing at all.
- **Current State:** `Task`'s docstring and signature in `io.py` use `Task.Status` consistently and correctly, and `yuio.widget.Task.Status` is separately documented on `internals/widget.rst`. The human docs never state (because there's no natural place to state a negative) that `yuio.io.Status` does not exist as a separate symbol — this is a case where the desired state's claim is about an absence, and the current state is simply silent on that absence (as opposed to actively contradicting it).
- **Desired State:** SKILL.md, "Canonical-location traps" table: "`Task.Status` | `yuio.widget.Task.Status` | there is no `yuio.io.Status`."
- **Why it matters:** recorded as Implicit per the evidence-rule guidance for desired-state claims about a current-state absence — flagged for completeness, but this is the lowest-confidence/lowest-impact finding in this report since an agent would only hit it by guessing an unqualified `yuio.io.Status` import and getting an immediate, unambiguous `ImportError`.

**GAP-027: `Secret`'s error-scrubbing mechanism (`_replace_error`) is not documented on the public `Secret` class**
- **Category:** Partial
- **Feature/Behavior:** `Secret(inner)` rewrites any `ParsingError` raised by the inner parser to hide the raw value, keeping only `fallback_msg` (or a generic fallback) in the re-raised error, so a custom parser wrapped in `Secret` must always pass a safe `fallback_msg` that never embeds the value.
- **Current State:** `Secret`'s public class docstring (`yuio/parse.py:3605-3612`) says only "Wraps result of the inner parser into `SecretValue` and ensures that `ask` doesn't show value as user enters it" — it does not mention the error-scrubbing behavior at all. (`ParsingError`'s own `fallback_msg` parameter docstring, `yuio/parse.py:584-614`, *does* thoroughly explain the "must not include the faulty value" contract and even carries a `.. warning::` block — so the general `fallback_msg` mechanism is well documented; only the specific connection "this is exercised automatically by `Secret`" is missing from `Secret`'s own docstring.)
- **Desired State:** auxiliary.md, "Secrets" section: "It also rewrites any `ParsingError` raised by the inner parser to hide the raw value, keeping only `fallback_msg`... in the re-raised error (`Secret._replace_error`, `parse.py:3646-3661`) — so always pass a safe `fallback_msg` on custom parsers wrapped in `Secret`."
- **Why it matters:** an agent writing a custom `ValidatingParser` intended for use inside `Secret(...)` would need to know specifically that `Secret` is what enforces the "no raw value in the error" contract at the point where it's wrapped — without that connection stated on `Secret` itself, the general `fallback_msg` advice (which does exist) is easy to miss as applying here.

**GAP-028 (Conflicting): Human docs teach the "similar to dataclasses" analogy that primes coercion-on-construction (amplifies GAP-008)** *(surfaced by swarm — han-core:junior-developer actor sweep, PNG-A)*
- **Category:** Divergent (Conflicting)
- **Feature/Behavior:** The human docs repeatedly analogize `Config` to a dataclass and, where they do contrast the two, pick the wrong axis — priming a reader/agent to expect pydantic-style coercion (`Config(n="5").n == 5`) that never happens.
- **Current State:** `docs/source/by_example/configs.rst:35` ("Configs are **similar to dataclasses**"); `yuio/config.py:13` ("define config fields using type annotations, **just like `dataclasses`**"); `yuio/config.py:1105` ("**Unlike dataclasses**, Yuio does not provide an option to create new instances...") — the one place the docs contrast with dataclasses picks instance-creation, staying silent on the axis that bites (no parsing/coercion on construction).
- **Desired State:** SKILL.md cross-cutting trap #1 and config.md: constructors assign verbatim, no parser runs; `MyConfig(n="5").n` is the string `"5"`.
- **Why it matters:** sharper than GAP-008's "silence" framing — the analogy *actively reinforces* the wrong model. An agent carrying pydantic priors reads "similar to dataclasses" as confirmation. Fix requires a counter-example (`MyConfig(n="5").n == "5"`), not just a caveat.

**GAP-029 (Conflicting): Tutorial frames `.wrapped()` as "invoke the original function," priming reliance on its return value (amplifies GAP-004)** *(surfaced by swarm — han-core:junior-developer actor sweep, PNG-B)*
- **Category:** Divergent (Conflicting)
- **Feature/Behavior:** The human docs present `.wrapped()` as being the original function, priming `result = other.wrapped(...)` — but it runs full App dispatch and always returns `False`.
- **Current State:** `docs/source/by_example/cli.rst:42-46` ("You can **invoke the original main function** using `wrapped`"); `App.wrapped` docstring (`yuio/app.py:1063-1069`, "The **original callable** what was wrapped by `app`").
- **Desired State:** app-cli.md, "Subcommands": `.wrapped(...)` marshals args and runs dispatch, always returning `False` — never the wrapped function's own value.
- **Why it matters:** the docs don't just omit the caveat (GAP-004), they teach a model that contradicts it. A fix must correct the framing, not append a note.

**GAP-030 (Conflicting): Theme tutorial uses `YUIO_THEME_PATH` with no beta warning, so a repo-reading agent over-trusts a beta knob (inverse of GAP-016)** *(surfaced by swarm — han-core:junior-developer actor sweep, PNG-C)*
- **Category:** Divergent (Conflicting)
- **Feature/Behavior:** For the AI-reading-the-raw-repo consumer, `YUIO_THEME_PATH` is visibly present and used matter-of-factly in the theming tutorial with no qualifier — the opposite failure from GAP-016 (where the *rendered* docs hide it entirely).
- **Current State:** `docs/source/by_example/themes.rst:62,86,117` each set `Env "YUIO_THEME_PATH" "...theme_custom.json"` inside `vhs` recording blocks with zero explanation; the only caveat is a non-rendering source comment (`# NOTE: loading themes from json is beta, don't use it yet.`, `yuio/theme.py:1772`).
- **Desired State:** themes-colors.md: the `YUIO_THEME_PATH` JSON-loading path is beta — don't build a theme-authoring workflow around it.
- **Why it matters:** same symbol as GAP-016, opposite gap, different consumer. An agent ingesting raw `.rst` treats the env var as a stable, supported knob and recommends building on exactly what the source says not to.

## Round 2 Dispositions (post-swarm)

Recorded after the validator-augmenter swarm and the bounded round-2 analyzer pass. See `gap-analysis-round2-delta.md` for the full reasoning.

- **GAP-002 — WITHDRAWN.** The `yuio.app` **module** docstring (`yuio/app.py:63-68`) already documents the `--no-verbose` auto-hide via a worked-example comment that renders into `main_api/app.rst`. Round 1 checked only the `BoolOption` class docstring. No longer counted as an active gap.
- **GAP-018 — NARROWED and recategorized Partial → Missing.** `bind()`'s docstring (`yuio/widget.py:2027-2029`) already documents Ctrl+L and F1 as reserved (renders into `internals/widget.rst`). Only **Ctrl+C** is genuinely undocumented — zero correspondence remains for the narrowed claim, so it is Missing, not Partial.
- **Precision corrections (facts, not withdrawals):** GAP-003's `help` sub-claim is inaccurate (`help` isn't accepted by `app()` at all); GAP-009's `Repo` has a one-line `env=` docstring (still lacking the replace-semantics warning); GAP-012 is 3-of-4 docstrings inverted (`has_unstaged_changes` is correct). All three core findings stand.
- **Round-2 new-gap scan:** 0 additional gaps in the "prose primes a wrong model" class survived the evidence-pair requirement (a `Config.__eq__` candidate was noted but rejected — the AI draft is itself silent on equality, so no current→desired pair forms).

## Areas Needing Separate Analysis

- **Full Sphinx `cli` domain reference** (roles/directives beyond `cli:autoobject` and the `cli:any` search-order bug in GAP-019): the `yuio.ext.sphinx.__init__` module docstring was found to be extremely thorough (directive-by-directive, role-by-role, with worked examples) and largely matches auxiliary.md's coverage. A dedicated pass comparing every directive option one-for-one would be needed to rule out smaller gaps with confidence, but spot-checking found no further discrepancies worth reporting here.
- **`yuio.md`/`yuio.rst`/`yuio.doc` parser internals**: io-output.md only lightly touches these (the `Hl` `syntax=` trap covered in GAP-020, plus the `DocParser` ABC shape); a focused comparison of Markdown/RST subset coverage (e.g. "no tables/field-lists") against the AI draft would need its own pass, since these modules' docstrings are large and were only spot-checked here.
- **`yuio.hl` custom-highlighter authoring** (`ReSyntaxHighlighter`, nested highlighters, token/color-path naming): well covered by `hl.py`'s own tutorial-style module docstring; not compared against the AI draft in depth because the AI draft itself only briefly touches this area (registry/registration, not authoring).
- **`yuio.complete` custom `Completer` authoring beyond the built-ins**: `CompletionCollector.add(...)`'s full parameter set (`dprefix`, `dsuffix`, `color_tag`) was only spot-checked, not exhaustively diffed against `complete.py`'s docstrings.
- **`yuio.json_schema` type-zoo details** (`OneOf`/`AnyOf`/`AllOf` flattening via `__new__`, `Opaque`, `Meta`): config.md's JSON-schema section was cross-checked only against `cookbook/generate_schema.rst` and the `Config.to_json_schema`/`JsonSchemaContext` docstrings at a high level; the finer type-zoo semantics were not individually verified against `json_schema.py`.
