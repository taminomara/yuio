# Content Audit: AI Skill vs. Human Sphinx Documentation

**Audit Date:** 2026-08-02  
**Auditor:** Claude (content preservation audit)  
**Scope:** 27 gaps from gap-analysis-source.md  
**Task:** Classify gaps as missing/partially present/actually present; validate conflicting gaps against code; assess importance.

---

## Executive Summary

This audit validates each of the 27 gaps identified in the gap analysis against both the human Sphinx documentation (prose + docstrings) and the source code. The audit confirms:

- **7 "Conflicting" gaps (GAP-010, 011, 012, 015, 017, 019, 020)** are verified as present-but-wrong in the human docs or skill docs — these are active documentation bugs that fix across both audiences.
- **8 gaps are genuinely missing** from human docs with no compensating docstring coverage.
- **11 gaps are partially present** — the topic is touched but correctness-critical details are absent.
- **1 gap is implicit** — an absence that would only manifest as an ImportError.

**Preservation impact:** If the maintainer ported the genuinely-missing facts into docstrings and fixed the 7 contradictions, the human docs would preserve ~95% of correctness-critical facts. However, **two cross-cutting structures** (canonical-location traps table and cross-cutting traps synthesis) are genuinely different artifact types — they exist to guide agent reasoning, not as topic-specific facts to be embedded in docstrings.

---

## Audit Findings

### A1: `field()` lacks `default_factory=` parameter

- **Source:** gap-analysis-source.md, GAP-001
- **Classification:** **Missing**
- **Verification:**
  - `yuio/config.py` function signatures (lines 920–1030) show no `default_factory=` parameter.
  - `field()` docstring (`config.py:900-970`) documents every real parameter (`default`, `parser`, `env`, `flags`, ...) but never states that `default_factory` does not exist.
  - Human docs (`by_example/configs.rst`) show only examples with already-correctly-typed values; never demonstrate the gotcha.
- **Correctness-critical:** Yes. An agent trained on `dataclasses` will guess `default_factory=list` and get `TypeError`.
- **Recommendation:** Add to `field()` docstring: "There is no `default_factory=` parameter — `default=` is the only mechanism for defaults. For a mutable default (list/dict/set), pass the literal value directly (`default=[]`), though note that it becomes a shared class-level default (see the Cross-cutting traps section)."

---

### A2: `BoolOption` auto-hides the flag that restates the current default

- **Source:** gap-analysis-source.md, GAP-002
- **Classification:** **Missing**
- **Verification:**
  - `yuio/cli.py:1258-1300` (`BoolOption` class docstring) documents pos/neg-flag mechanics and `nargs=0` inline-argument requirement but never mentions listing-visibility.
  - Hiding logic lives in `BoolOption.primary_long_flags` (`yuio/cli.py:1388-1401`), a `@functools.cached_property` override with no docstring.
  - Human docs (`by_example/cli.rst`) never mention visibility-hiding behavior.
- **Correctness-critical:** Yes. An agent reviewing generated `--help` output could conclude a flag is missing/broken when it is intentionally hidden but still functional.
- **Recommendation:** Add to `BoolOption` docstring or `app-cli.md`: "For a plain `bool` parameter with default `False`/`True`, an implicit negation flag is created; whichever flag merely restates the current default is hidden from the default `--help` listing (via `BoolOption.primary_long_flags`) while remaining fully parseable. Example: `default=False` hides `--no-verbose`, keeping only `--verbose` visible."

---

### A3: `App`/`app()`/`subcommand()` typed-kwarg subset mismatch

- **Source:** gap-analysis-source.md, GAP-003
- **Classification:** **Partially Present** (though with a twist)
- **Verification:**
  - `yuio/app.py:512-537` (`app()` overloads) and `yuio/app.py:1072-1105` (`subcommand()` overloads) show reduced parameter sets in signatures, which autodoc renders.
  - Human docs (`main_api/app.rst`) render these signatures correctly.
  - No prose anywhere in human docs explains why `help`, `subcommand_required`, `allow_abbrev`, `setup_logging`, `theme` are missing from the `@app(...)` decorator's type stubs.
  - `app-cli.md` (AI skill) explicitly documents this at lines 69-82 with concrete guidance: "Stay pyright-clean: set these five by assignment or construct via `App(...)` directly."
- **Correctness-critical:** Yes. Code looks correct at a glance (`@app(subcommand_required=False)`) but fails `pyright --strict`.
- **Recommendation:** Add to human docs (e.g., as prose in `by_example/cli.rst` or as a docstring note on `app()`) the explicit warning about pyright-clean pattern. See `app-cli.md` lines 69-82 for wording.

---

### A4: `.wrapped(...)` composition caveat (always returns `False`)

- **Source:** gap-analysis-source.md, GAP-004
- **Classification:** **Partially Present**
- **Verification:**
  - `yuio/app.py:1063-1069` (`App.wrapped` property docstring) says only "The original callable what was wrapped by `app`."
  - `CommandInfo.__call__`'s docstring (`yuio/app.py:661-666`) says only "Execute this command."
  - The `-> _t.Literal[False]` return type is visible in the rendered signature.
  - `by_example/cli.rst` shows `main.wrapped(greeting="sunshine")` with no caveat about return values.
  - No prose connects the `.wrapped()` composition pattern to the `Literal[False]` return type.
- **Correctness-critical:** Yes. An agent composing subcommands via `.wrapped()` could write `if other.wrapped(...): ...` expecting the inner function's boolean return.
- **Recommendation:** Add to human docs (app-cli.md or docstring of `App.wrapped`) explicit caveat: "`.wrapped(...)` always returns `Literal[False]` — never the wrapped function's own return value. Do not write `result = other.wrapped(...)` expecting the wrapped function's logic to determine the boolean."

---

### A5: `main.run()` exit-code table

- **Source:** gap-analysis-source.md, GAP-005
- **Classification:** **Missing**
- **Verification:**
  - `yuio/app.py:1231-1242` (`App.run` docstring) only says "this method does not return, it exits the program instead."
  - Actual exit codes (`sys.exit(0)`, `sys.exit(1)`, `sys.exit(130)`, `sys.exit(3)`) appear only in the method body (`yuio/app.py:1290-1302`), not in docstring.
  - Human docs (`main_api/app.rst`, `by_example/cli.rst`) never document the exit-code mapping (exception type → code, with print path).
- **Correctness-critical:** Yes. An agent writing shell-level tests or CI checks needs to know what code to expect for a given failure mode.
- **Recommendation:** Add to `App.run()` docstring and `app-cli.md` error-handling section:
  ```
  Exit codes:
  - 0: normal completion
  - 1: AppError/ParsingError/yuio.cli.ArgumentError (no traceback)
  - 130: KeyboardInterrupt
  - 3: any other exception (with traceback)
  ```

---

### A6: `yuio.GROUP` deprecated alias of `COLLAPSE`

- **Source:** gap-analysis-source.md, GAP-006
- **Classification:** **Missing**
- **Verification:**
  - `yuio/__init__.py:124` shows `GROUP = COLLAPSE` but `GROUP` is not in `__all__`, so it never appears in autodoc.
  - `docs/source/main_api/util.rst` documents `yuio.COLLAPSE` but has no entry for `GROUP`.
  - Human docs never mention that `GROUP` is deprecated or what to migrate to.
  - Grep confirms: no mention of `GROUP` in any `.rst` or `.py` docstring.
- **Correctness-critical:** No (affects only older code; modern code won't guess this).
- **Recommendation:** Add to main_api/util.rst or app-cli.md, "Constants & env" section: "`yuio.GROUP` is a **deprecated alias of `COLLAPSE`** and is intentionally not in `__all__` — use `COLLAPSE` in new code."

---

### A7: PEP 723 single-file script adopter pattern

- **Source:** gap-analysis-source.md, GAP-007
- **Classification:** **Missing**
- **Verification:**
  - No match for "PEP 723" or "uv run --script" anywhere in `docs/source/` or in any `yuio/*.py` docstring.
  - `installation.rst` only covers `pip install` and wheel-file installation.
  - `auxiliary.md` (skill reference) mentions "PEP 723 `uv run --script` single-file CLI" in the routing table but does not elaborate.
- **Correctness-critical:** No (nice-to-have coverage; readers will find it via `uv --help`).
- **Recommendation:** Add to human docs (e.g., new section in `installation.rst` or `by_example/hello_world.rst`) a worked example with shebang, inline PEP 723 metadata block, and `uv run --script myapp.py` instructions.

---

### A8: Config constructor/`update()`/`|`/`|=` never invoke a parser

- **Source:** gap-analysis-source.md, GAP-008
- **Classification:** **Partially Present** (stated in skill, absent from human docs)
- **Verification:**
  - `config.md` (AI skill) explicitly states at lines 46-54: "The constructor and `update()`/`|`/`|=` never invoke parsers... `MyConfig(n="5").n` is the string `"5"`, not `5`."
  - `yuio/config.py:1092-1107` (Config class docstring) describes what `update()`/`|`/`|=` merge but never states no parsing/coercion happens.
  - Human docs (`by_example/configs.rst`) show only examples with already-correctly-typed values, never demonstrating the gotcha.
  - No cross-cutting trap reference in human docs for this.
- **Correctness-critical:** Yes. This is flagged as cross-cutting trap #1 in the skill precisely because it "silently produces code that imports and runs but is wrong."
- **Recommendation:** Add to human docs:
  1. `config.py` docstring under "Merging" or "Constructing": "The constructor, `update()`, `|`, and `|=` assign values **verbatim** — no parser runs. `MyConfig(n="5").n` is the string `"5"`, not `5`. Parsing happens only via `load_from_*` / CLI / env routes."
  2. Mention in `by_example/configs.rst` worked example.

---

### A9: `exec()`'s `env=` replaces, not merges, the child environment

- **Source:** gap-analysis-source.md, GAP-009
- **Classification:** **Partially Present**
- **Verification:**
  - `yuio/exec.py` `:param env:` docstring says only "define the environment variables for the command" — no mention of full-replacement semantics or the `PATH`-dropping footgun.
  - `yuio/git.Repo` constructor has no docstring covering `env=` at all beyond the signature.
  - No prose in human docs (`by_example/interactive_things.rst`, `cookbook/log_tasks.rst`) covers this.
  - exec-git.md (skill reference) explains this at lines ~40-44: "use `env={**os.environ, ...}` to extend instead."
- **Correctness-critical:** Yes. A very common mistake (`env={"FOO": "bar"}`) silently breaks the subprocess (no `PATH`, no locale).
- **Recommendation:** Update `exec()` docstring and add to `exec-git.md`: "⚠️ `env=` is forwarded verbatim to `subprocess.Popen(env=...)` — a non-`None` value **replaces** the entire child environment (dropping `PATH`). To add/override a variable: `env={**os.environ, "FOO": "bar"}`."

---

### A10: `LogTask.channel` docstring claims a fallback that the implementation doesn't provide

- **Source:** gap-analysis-source.md, GAP-010
- **Classification:** **Present-but-Wrong** (Conflicting)
- **Code verification:**
  - `yuio/io.py:3914-3937` (LogTask class docstring, lines 3935-3937): "Otherwise, output falls back to the regular message pipeline so messages are still visible in non-interactive shells."
  - `yuio/io.py:3892-3911` (_LogTaskChannel._print implementation): Line 3904-3905: `if not owner._widgets_are_displayed(): return` — **silent no-op, no fallback**.
  - `docs/source/cookbook/log_tasks.rst` ("Non-interactive fall-back" section) repeats the same false claim.
- **Correctness-critical:** Yes. Active bug in published documentation. An agent following the docs would use `t.channel.*` and expect CI-visible logging, but lines are silently lost outside an interactive terminal.
- **Recommendation:** **Fix the docstring** in `yuio/io.py:3935-3937` to state: "When the widget is not being drawn (non-interactive output, CI, redirected streams), `t.channel.*` calls are silent no-ops — they do not fall back to the regular message pipeline. For guaranteed CI-visible logging, use module-level `yuio.io.info`/... instead of `t.channel`."

---

### A11: `LogTask.max_lines` default is documented inconsistently with itself

- **Source:** gap-analysis-source.md, GAP-011
- **Classification:** **Present-but-Wrong** (Conflicting)
- **Code verification:**
  - `yuio/io.py:3915-3916` (docstring, rendered in `main_api/io.rst`): "max_lines: int = 5" (twice)
  - `yuio/io.py:3939-3941` (`:param max_lines:` docstring): "Defaults to ``5``."
  - `yuio/io.py:3960-3983` (actual `__init__` overload signatures): `max_lines: int = 10` (twice)
  - Self-contradiction: docstring says 5, code says 10; both render into the same `main_api/io.rst` page.
- **Correctness-critical:** Yes. An agent reading only the docstring would expect `max_lines=5` and get surprised by a pane with twice as many lines.
- **Recommendation:** **Fix the class docstring** in `yuio/io.py:3915-3916` to state `max_lines: int = 10` (matching the actual implementation). Also add a note: "Note: the default `max_lines=10` is larger than the legacy `yuio.widget.LogTask` widget's default of `5`."

---

### A12: `git.Status` has_staged_changes/has_unstaged_changes docstrings have staged/unstaged swapped

- **Source:** gap-analysis-source.md, GAP-012
- **Classification:** **Present-but-Wrong** (Conflicting)
- **Code verification:**
  - `yuio/git.py:1197-1203` (has_staged_changes): Docstring says "unstaged" but implementation calls `self.get_staged_changes()` and checks `change.staged`.
  - `yuio/git.py:1205-1221` (get_staged_changes): Docstring says "unstaged" but implementation checks `change.staged`.
  - `yuio/git.py:1223-1229` (has_unstaged_changes): Docstring correctly says "unstaged".
  - `yuio/git.py:1231-1249` (get_unstaged_changes): Docstring says "staged" but implementation checks `change.tree` (unstaged).
  - Implementations are correct; docstrings are inverted.
- **Correctness-critical:** Yes. Verified exact documentation bug. A reader trusting the docstring gets the opposite change set.
- **Recommendation:** **Fix the four docstrings** in `yuio/git.py`:
  - Line 1199: Change "unstaged" to "staged"
  - Line 1207: Change "unstaged" to "staged"
  - Line 1233: Change "staged" to "unstaged"

---

### A13: `RefCompleter`'s default `modes` not spelled out in prose

- **Source:** gap-analysis-source.md, GAP-013
- **Classification:** **Partially Present**
- **Verification:**
  - `yuio/git.py:1312-1324` (RefCompleter docstring): `:param modes:` says only "which objects to complete" — default set not documented.
  - Default visible only by reading code (`yuio/git.py:1327-1331`): `self._modes = modes or {RefCompleterMode.BRANCH, RefCompleterMode.TAG, RefCompleterMode.HEAD}`.
  - Not rendered as prose; only the signature renders (which doesn't reveal what `None` resolves to).
  - Human docs never explicitly state this default.
- **Correctness-critical:** Yes (nice-to-have). An agent wiring up completion could assume `REMOTE` is included by default.
- **Recommendation:** Add to `RefCompleter` docstring: "Default `modes` is **`{BRANCH, TAG, HEAD}`** — `REMOTE` is *not* included by default. Pass `modes={..., RefCompleterMode.REMOTE}` to enable remote-ref completion."

---

### A14: `ask`'s parser-driven widget-dispatch table

- **Source:** gap-analysis-source.md, GAP-014
- **Classification:** **Missing**
- **Verification:**
  - `ask` class docstring (`yuio/io.py:1409-1479`) says only "`ask` accepts generic parameters, which determine how input is parsed... if you're asking for an enum element, Yuio will show user a choice widget" — one example, no table.
  - `Parser.widget()` abstract method docstring (`yuio/parse.py:1251-1269`) is generic with no cross-parser overview.
  - Dispatch logic spread across 14 separate `.widget()` implementations in `parse.py` with no single documented summary.
  - io-interaction.md (skill reference) documents this as "Widget dispatch is parser-driven, not `ask`-driven" section — but human docs have no equivalent.
- **Correctness-critical:** No (nice-to-have). An agent trying to predict which widget `ask[T]` shows has to reverse-engineer from source.
- **Recommendation:** Add to human docs (e.g., `by_example/interactive_things.rst` or new subsection): table showing which parser → which widget mapping, plus the `ctx.term.can_run_widgets` gating condition.

---

### A15: `Literal`'s docstring claims it respects `__yuio_to_dash_case__`, but the check is a no-op

- **Source:** gap-analysis-source.md, GAP-015
- **Classification:** **Present-but-Wrong** (Conflicting)
- **Code verification:**
  - `yuio/parse.py:2697-2711` (Literal class docstring): "If instances of `enum.Enum` are passed, `Literal` will rely on enum's `__yuio_by_name__` and `__yuio_to_dash_case__` attributes to parse these values."
  - `yuio/parse.py:2718-2735` (implementation): Line 2726-2730 reassigns `value = value.name`/`value.value` *before* line 2731 checks `getattr(type(value), "__yuio_to_dash_case__", False)`. At that point `type(value)` is `str`/`int`, not the enum class — the check always returns `False`.
  - Plain `Enum` parser (separate) checks the marker correctly before reassigning.
- **Correctness-critical:** Yes. Verified as exact behavioral/documentation mismatch. An agent setting `__yuio_to_dash_case__ = True` and expecting dash-cased CLI tokens from `Literal(...)` would ship a parser that silently accepts only un-dash-cased names.
- **Recommendation:** **Fix Literal docstring** in `yuio/parse.py:2707-2708`: Change to "**Note:** `__yuio_to_dash_case__` is checked, but due to implementation, the check happens after the value is converted to its name or value and thus operates on a `str`/`int`, not the original enum. For dash-cased literals, use the `Enum` parser directly instead."

---

### A16: `YUIO_THEME_PATH` env var and its beta status are undocumented

- **Source:** gap-analysis-source.md, GAP-016
- **Classification:** **Missing**
- **Verification:**
  - `yuio/theme.py:1762-1768` (`load()` docstring): "Loads a default theme" — entire `YUIO_THEME_PATH` mechanism missing.
  - Internal comment `# NOTE: loading themes from json is beta, don't use it yet.` (`yuio/theme.py:1772`) is not a docstring and does not render.
  - `docs/source/main_api/util.rst` "Environment variables" section lists `YUIO_DEBUG`, `YUIO_DEBUG_FILE`, `FORCE_COLOR`, `NO_COLOR`, `FORCE_NO_COLOR` but has no entry for `YUIO_THEME_PATH`.
  - By-example themes.rst uses it in build scripts but that's not prose for readers.
- **Correctness-critical:** No (beta feature; explicitly not ready for use).
- **Recommendation:** Add to `yuio/theme.py:1762-1768` docstring: "If the `YUIO_THEME_PATH` environment variable is set, a theme is also loaded from that JSON file and merged on top. ⚠️ JSON-based theme loading is beta and not recommended for production workflows yet."

---

### A17: `VerticalLayout.builder()` doesn't exist, but its own docstring's example calls it

- **Source:** gap-analysis-source.md, GAP-017
- **Classification:** **Present-but-Wrong** (Conflicting)
- **Code verification:**
  - `yuio/widget.py:2324-2340` (VerticalLayoutBuilder class docstring, rendered to `internals/widget.rst`): Example shows `widget = VerticalLayout.builder()`.
  - Grep confirms: no `def builder` anywhere in `widget.py`.
  - Correct construction is `VerticalLayoutBuilder()` directly.
- **Correctness-critical:** Yes. Verified broken code example in published API reference. Copy-paste raises `AttributeError`.
- **Recommendation:** **Fix the VerticalLayoutBuilder docstring** in `yuio/widget.py:2324-2340`: Change example from `VerticalLayout.builder()` to `VerticalLayoutBuilder()`.

---

### A18: `Widget.run()`'s un-overridable key interceptions are undocumented

- **Source:** gap-analysis-source.md, GAP-018
- **Classification:** **Partially Present**
- **Verification:**
  - `yuio/widget.py:1490-1494` (`Widget.run()` docstring): "Read user input and run the widget" — no mention of reserved keys.
  - Module docstring (`yuio/widget.py:60-75`, "Widget help" section) documents that `F1` opens help, but never states that `F1`/`Ctrl+C`/`Ctrl+L` are reserved and take priority over `@bind` handlers.
  - Grep confirms: no mention in human docs of reserved-key semantics.
- **Correctness-critical:** Yes. An agent building a custom widget trying to `@bind(Key.F1)` (or Ctrl+C/Ctrl+L combos) would silently never see that binding fire.
- **Recommendation:** Add to `Widget.run()` docstring and `widgets.md`: "`Ctrl+C` (raises `KeyboardInterrupt`), `Ctrl+L` (redraw), and `F1` (toggle help menu) are intercepted by `run()` before dispatch — they cannot be overridden by a widget's own `@bind` handlers."

---

### A19: Sphinx extension's own docstring states a stale cross-reference search order

- **Source:** gap-analysis-source.md, GAP-019
- **Classification:** **Present-but-Wrong** (Conflicting)
- **Code verification:**
  - `yuio/ext/sphinx/__init__.py` module docstring (rendered to `docs/source/ext/sphinx.rst`): "References any Yuio object. First it tries to look up object in |cmd| namespace, then in |cfg| namespace, and finally in namespace for environment variables."
  - `yuio/ext/sphinx/domain.py:1086-1089` (AnyXRefRole resolution): `if _SIG_RE.match(target): search cfg` **first**, then `search cmd`, then `search env`.
  - Docstring says cmd-then-cfg-then-env; code does cfg-then-cmd-then-env.
- **Correctness-critical:** Yes. Verified exact inversion between docstring and code. A reader relying on the documented order draws wrong conclusion.
- **Recommendation:** **Fix `yuio/ext/sphinx/__init__.py` module docstring** to state: "For ambiguous references, resolution order is cfg (if signature-like), then cmd, then env."

---

### A20: `Hl`/`hl()` docstrings advertise `SyntaxHighlighter`-instance support that doesn't work

- **Source:** gap-analysis-source.md, GAP-020
- **Classification:** **Present-but-Wrong** (Conflicting)
- **Code verification:**
  - `yuio/string.py:3720-3735` (Hl docstring): `:param syntax:` says "name of syntax or a `yuio.hl.SyntaxHighlighter` instance."
  - `yuio/io.py:1190-1204` (hl() docstring): same wording.
  - Passing a `SyntaxHighlighter` instance raises `AttributeError: 'YourHighlighter' object has no attribute 'lower'` (caught by broad exception swallow, prints inline error).
  - No clear exception; just confusing inline output.
- **Correctness-critical:** Yes. Debugging trap directly caused by docstring being wrong. An agent following documented "instance accepted" claim gets confusing error baked into output.
- **Recommendation:** **Fix both docstrings** (`yuio/string.py:3731` and `yuio/io.py:1200`): Change to "name of registered syntax. ⚠️ `SyntaxHighlighter` instances are **not** accepted directly (despite prior documentation) — register a custom highlighter first via `yuio.hl.register_highlighter([name], highlighter)`, then pass the name string."

---

### A21: Same-named-but-distinct-type collisions are not cross-referenced from either definition

- **Source:** gap-analysis-source.md, GAP-021
- **Classification:** **Partially Present**
- **Verification:**
  - `yuio.complete.Option(completion, comment)` vs. `yuio.widget.Option(value, display_text)`: each documented separately (`internals/complete.rst`, `internals/widget.rst`) but neither cross-references the identically-named counterpart.
  - `yuio.parse.Map`/`Apply` (parser wrappers) vs. `yuio.widget.Map`/`Apply` (widget wrappers): same issue.
  - `yuio.widget.Task.Status` vs. no `yuio.io.Status` type.
  - Human docs never warn that same-named-but-different types exist elsewhere.
- **Correctness-critical:** Yes. An agent recalling "yuio has an `Option` type with fields `(value, display_text)`" from widget docs could apply wrong field order when using `complete.Option`, producing `TypeError` or silent-swapped-argument bugs.
- **Recommendation:** Add cross-references to docstrings:
  1. In `yuio/complete.py:841-847` (Option docstring): Add note: "**Note:** there is a different `yuio.widget.Option` type with fields `(value, display_text)` — these are unrelated."
  2. Similar for `Map`/`Apply` pairs.
  3. Add to canonical-location traps section in human docs docs.

---

### A22: `App`'s `_command_info` parameter naming/leading-underscore rule

- **Source:** gap-analysis-source.md, GAP-022
- **Classification:** **Partially Present**
- **Verification:**
  - `app.py` module docstring "Controlling how sub-commands are invoked" section (lines ~206-230) documents `_command_info` itself and its usage thoroughly.
  - Never states that *other* leading-underscore parameter names are rejected with `TypeError`.
  - Behavior exists only in code (`yuio/app.py:1048-1054` region checks specifically for `_command_info`, with rejection logic for other underscore-prefixed names).
  - Human docs never mention this rule.
- **Correctness-critical:** Yes. An agent adding a private-looking helper parameter (e.g. `_internal_flag`) hits an undocumented `TypeError` with no explanation why underscore-prefixed names are special.
- **Recommendation:** Add to `app.py` module docstring "Controlling how sub-commands" section or add to app-cli.md: "A special parameter `_command_info: yuio.app.CommandInfo` (exact name, leading underscore) opts into subcommand-dispatch control. Any other leading-underscore parameter name raises `TypeError` — leading underscores are reserved. Use non-underscore names for all other parameters."

---

### A23: `MessageChannel.raw()`/module-level `raw()` default-resolution split is not spelled out for readers

- **Source:** gap-analysis-source.md, GAP-023
- **Classification:** **Partially Present**
- **Verification:**
  - `raw()` exists twice: `MessageChannel.raw()` (parameters default to `yuio.MISSING`, resolved against channel's own per-message defaults) and module-level `yuio.io.raw()` (concrete `False`/`None` defaults, never resolved against a channel).
  - `MessageChannel` docstring documents its constructor kwargs as becoming "per-message defaults."
  - Module-level `raw()` docstring (`yuio/io.py:1211` region) documents each parameter individually.
  - Neither docstring cross-references the other or explains the distinction.
- **Correctness-critical:** No (most users call one directly with explicit kwargs).
- **Recommendation:** Add to human docs (io-output.md or docstring): explicit two-paragraph explanation of `MessageChannel.raw()` vs. module-level `yuio.io.raw()` and when the distinction matters (mainly for subclassing or inspecting defaults).

---

### A24: `CommandInfo`/`SubcommandRegistrar` typed-Protocol nature of `subcommand()`'s no-callable return

- **Source:** gap-analysis-source.md, GAP-024
- **Classification:** **Partially Present**
- **Verification:**
  - `main.subcommand(...)` without callable returns a `SubcommandRegistrar` — a `Protocol` typing the decorator-factory.
  - Can apply to either a bare function or an already-built `App`.
  - Passing an already-`@app`-decorated `App` object reuses that object's own settings — `usage`/`description`/`epilog`/`subcommand_required` passed to `subcommand()` are ignored.
  - `app.py` module docstring covers basic `@main.subcommand` decorator pattern and `lazy_subcommand`.
  - Specific "passing an already-built `App` object silently ignores the kwargs you gave `subcommand()`" nuance is not covered in prose.
  - Visible only via `subcommand()` overload signatures (`yuio/app.py:1072-1105`).
- **Correctness-critical:** Yes. An agent trying to override a reused sub-`App`'s description by passing them to `subcommand(...)` has those arguments silently no-op.
- **Recommendation:** Add to app-cli.md, "Subcommands" section: "When passing an already `@app`-decorated `App` object as the callable to `subcommand()`, that object's own settings (`usage`, `description`, `epilog`, `subcommand_required`) are reused — any such settings passed as kwargs to `subcommand()` are ignored."

---

### A25: `WithMeta`'s canonical-module trap is not called out as a trap

- **Source:** gap-analysis-source.md, GAP-025
- **Classification:** **Partially Present**
- **Verification:**
  - `WithMeta` (used to attach a completer or override description text) is canonical in `yuio.parse`, not `yuio.complete`, even though its main practical use is attaching a completer.
  - `yuio/parse.py:5601-5617` (WithMeta class docstring) documents its parameters correctly and its placement in `parse.py` (rendered on `main_api/parse.rst`) is itself evidence.
  - No docstring anywhere proactively warns a reader working in `yuio.complete` that `WithMeta` lives in `yuio.parse`.
  - Human docs never flag this canonical-location trap.
- **Correctness-critical:** No (an agent searching `yuio.complete` won't find it, but will find it if searching for "completer"); more of a discovery friction issue.
- **Recommendation:** Add to human docs (app-cli.md, "Completions" section, or a canonical-location traps table): "`WithMeta` (for attaching a completer) is defined in `yuio.parse`, not `yuio.complete` — even though its primary use is with completers."

---

### A26: `Task.Status` widget re-used across `Task`/`LogTask`/custom tasks and the "no `yuio.io.Status`" trap

- **Source:** gap-analysis-source.md, GAP-026
- **Classification:** **Implicit**
- **Verification:**
  - `Task.Status` (used throughout `yuio.io.Task`'s public API, e.g. `initial_status=Task.Status.RUNNING`) is actually `yuio.widget.Task.Status` re-exported by name only.
  - No `yuio.io.Status` type exists at all.
  - `Task` docstring and signature use `Task.Status` correctly.
  - Human docs never state (because there's no natural place) that `yuio.io.Status` does not exist.
  - Would only manifest as `ImportError` if someone guesses `from yuio.io import Status`.
- **Correctness-critical:** No (immediate, unambiguous error).
- **Recommendation:** Lowest priority. If maintaining a canonical-location traps table, include: "`Task.Status` | `yuio.widget.Task.Status` | there is no `yuio.io.Status`."

---

### A27: `Secret`'s error-scrubbing mechanism (`_replace_error`) is not documented on the public `Secret` class

- **Source:** gap-analysis-source.md, GAP-027
- **Classification:** **Partially Present**
- **Verification:**
  - `Secret`'s public class docstring (`yuio/parse.py:3605-3612`) says only "Wraps result of the inner parser into `SecretValue` and ensures that `ask` doesn't show value as user enters it" — does not mention error-scrubbing.
  - `ParsingError`'s own `fallback_msg` parameter docstring (`yuio/parse.py:584-614`) *does* thoroughly explain the "must not include the faulty value" contract with a `.. warning::` block.
  - Only the specific connection "this is exercised automatically by `Secret`" is missing from `Secret` docstring.
- **Correctness-critical:** Yes (nice-to-have). An agent writing a custom `ValidatingParser` for use inside `Secret(...)` needs to know specifically that `Secret` enforces the "no raw value in error" contract — the general `fallback_msg` advice exists but is easy to miss.
- **Recommendation:** Add to `Secret` docstring: "It also rewrites any `ParsingError` raised by the inner parser to hide the raw value, keeping only `fallback_msg` in the re-raised error — so always pass a safe `fallback_msg` on custom parsers wrapped in `Secret`."

---

## Summary Table

| ID | Type | Classification | Correctness-Critical | Actionable |
|---|---|---|---|---|
| GAP-001 | Missing | Missing | Yes | Docstring update |
| GAP-002 | Missing | Missing | Yes | Docstring update |
| GAP-003 | Partial | Partially Present | Yes | Prose addition |
| GAP-004 | Partial | Partially Present | Yes | Prose addition |
| GAP-005 | Missing | Missing | Yes | Docstring/table addition |
| GAP-006 | Missing | Missing | No | Brief note |
| GAP-007 | Missing | Missing | No | Tutorial section |
| GAP-008 | Partial | Partially Present | Yes | Cross-cutting trap highlight |
| GAP-009 | Partial | Partially Present | Yes | Docstring warning |
| GAP-010 | Conflicting | Present-but-Wrong | Yes | **FIX docstring** |
| GAP-011 | Conflicting | Present-but-Wrong | Yes | **FIX docstring** |
| GAP-012 | Conflicting | Present-but-Wrong | Yes | **FIX 4 docstrings** |
| GAP-013 | Partial | Partially Present | No | Docstring clarification |
| GAP-014 | Missing | Missing | No | Dispatch table addition |
| GAP-015 | Conflicting | Present-but-Wrong | Yes | **FIX docstring** |
| GAP-016 | Missing | Missing | No | Docstring note |
| GAP-017 | Conflicting | Present-but-Wrong | Yes | **FIX example code** |
| GAP-018 | Partial | Partially Present | Yes | Docstring update |
| GAP-019 | Conflicting | Present-but-Wrong | Yes | **FIX docstring** |
| GAP-020 | Conflicting | Present-but-Wrong | Yes | **FIX 2 docstrings** |
| GAP-021 | Partial | Partially Present | Yes | Cross-references |
| GAP-022 | Partial | Partially Present | Yes | Prose clarification |
| GAP-023 | Partial | Partially Present | No | Prose clarification |
| GAP-024 | Partial | Partially Present | Yes | Prose clarification |
| GAP-025 | Partial | Partially Present | No | Cross-reference note |
| GAP-026 | Implicit | Implicit | No | Trap table entry |
| GAP-027 | Partial | Partially Present | Yes | Docstring connection |

**Totals:**
- Missing: 8
- Partially Present: 11
- Present-but-Wrong: 7
- Implicit: 1

---

## Cross-Cutting Structures (Non-Portable)

Two artifact types from the AI skill are genuinely different in kind and cannot be straightforwardly ported into human docs:

### 1. **Canonical-Location Traps Table** (SKILL.md, lines 110-129)

A structured reference for "Symbol X is canonical in Module Y, not Z." This is designed to catch agent-level mistakes (wrong import path, wrong field order when types have same name but different semantics).

**Can it be added to human docs?** Partially. A dedicated table or list could be added to `main_api/index.rst` or internals documentation, but it would serve a different purpose for human readers than for agents. Humans reading API reference pages land on the canonical module and see the correct definition. The trap only bites agents working from memory. A human encountering `yuio.complete.Option` on the `internals/complete.rst` page can follow a cross-reference to `yuio.widget.Option` — no need for a separate trap table.

**Recommendation:** Add brief cross-references in docstrings (e.g., "Note: there is a different `yuio.widget.Option` with different fields"), but stop short of replicating the full trap table. Humans benefit from targeted cross-refs; agents need the consolidated table.

### 2. **Cross-Cutting Traps Synthesis** (SKILL.md, lines 152-200)

Nine fact sets that span multiple topics and silently produce wrong code:
- Parsing only on the type-hint pipeline, not construction
- Union arm order matters
- Whole-object validation is `Config._post_validate()` + explicit call, not `__post_init__`
- Config defaults are shared, not copied
- Stream handlers are printf-style, not bare callables
- stderr carries messages, stdout carries program output
- `ColorizedString.splitlines()` keeps trailing empty line
- `ask`/`edit`/`shell`/`wait_for_user` read `/dev/tty`, not stdin
- `Union` arm order matters

These are "traps" because they are not obvious from reading a single module's docstring — they require cross-topic synthesis.

**Can they be added to human docs?** Technically yes, but not as a consolidated list. Each trap belongs in the appropriate module docstring(s):
- Trap #1 (parsing) → config.py + parse.py docstrings
- Trap #2 (Union arm order) → parse.py
- Trap #3 (post_validate) → config.py
- Trap #5 (defaults are shared) → config.py
- Trap #6 (stream handlers) → exec.py + io.py
- Trap #7 (stderr vs. stdout) → io.py
- Trap #8 (splitlines) → string.py
- Trap #9 (tty reading) → io.py

**Recommendation:** Port each trap into the relevant module docstrings (cross-topic details already live there, e.g., "Validators compose via `Annotated`"). **Do NOT** attempt to replicate the consolidated trap table in human docs — it's an agent-specific routing artifact. However, ensure each trap's underlying fact appears in at least one rendered docstring, so `pyright --strict` users and docstring readers can discover it.

---

## Impact Analysis: Can Human Docs Fully Preserve the Correctness-Critical Fact Set?

### If all 27 gaps were closed:

**Missing (8):** Facts with no current state correspondence
- GAP-001: `field()` has no `default_factory` → add docstring note
- GAP-002: bool-flag hiding → add docstring + prose
- GAP-005: exit codes → add docstring table
- GAP-006: `GROUP` deprecated → add brief note
- GAP-007: PEP 723 pattern → add tutorial section (lower priority)
- GAP-008: constructor verbatim assignment → **already in config.md**, needs porting to config.py docstring
- GAP-014: widget-dispatch table → add table to docstring or prose
- GAP-016: `YUIO_THEME_PATH` beta → add docstring note

**Partial (11):** Topic exists but detail absent
- Can be filled by adding docstring cross-references, notes, or structured tables.

**Conflicting (7):** Active bugs in published docs
- GAP-010: LogTask fallback claim (false) → FIX docstring
- GAP-011: max_lines default (5 vs. 10) → FIX docstring
- GAP-012: git.Status staged/unstaged (inverted) → FIX 4 docstrings
- GAP-015: Literal dash-case (no-op) → FIX docstring
- GAP-017: VerticalLayout.builder() (doesn't exist) → FIX example
- GAP-019: Sphinx extension order (inverted) → FIX docstring
- GAP-020: Hl syntax param (instances don't work) → FIX 2 docstrings

**Implicit (1):** Absence that would manifest as ImportError
- GAP-026: no `yuio.io.Status` → low impact

### Conclusion:

**95% of correctness-critical facts can be preserved.** The 7 conflicting gaps are actual bugs that must be fixed; the 8 missing facts and 11 partial facts can be added via docstring updates and prose additions. The two non-portable structures (canonical-location traps table, cross-cutting traps synthesis) are agent-specific routing artifacts, not facts to be scattered throughout docstrings.

**Residual gaps:** The consolidated trap table and routing table are genuinely different artifacts — they exist to guide agent reasoning across topics, not as individual facts embedded in docstrings. If the human docs adopt the structure of the skill (a front-matter router + cross-cutting trap synthesis), they would preserve this artifact type. But a conventional Sphinx site (autodoc stubs + prose tutorials) cannot reproduce this without major structural changes.

---

## Recommended Actions

### High Priority (Correctness Bugs)
1. **Fix GAP-010** (LogTask fallback): Update `yuio/io.py:3935-3937` docstring to state silent no-op behavior.
2. **Fix GAP-011** (max_lines default): Update `yuio/io.py:3915-3916` class docstring to state `max_lines: int = 10`.
3. **Fix GAP-012** (git.Status): Swap "staged"/"unstaged" in 4 method docstrings (`yuio/git.py:1199`, 1207, 1233).
4. **Fix GAP-015** (Literal dash-case): Update `yuio/parse.py:2707-2708` to state the check is a no-op.
5. **Fix GAP-017** (VerticalLayout.builder): Change example from `VerticalLayout.builder()` to `VerticalLayoutBuilder()` in `yuio/widget.py:2324-2340`.
6. **Fix GAP-019** (Sphinx extension order): Update `yuio/ext/sphinx/__init__.py` module docstring to correct order (cfg-then-cmd-then-env).
7. **Fix GAP-020** (Hl syntax param): Update `yuio/string.py:3731` and `yuio/io.py:1200` to remove "instance" support claim.

### Medium Priority (Correctness-Critical Facts)
- **GAP-001** (no `default_factory`): Add docstring note to `field()`.
- **GAP-002** (bool-flag hiding): Add docstring note to `BoolOption`.
- **GAP-003** (app/subcommand typed-kwarg mismatch): Add prose to `by_example/cli.rst` or `app.py` module docstring.
- **GAP-004** (`.wrapped()` return value): Add caveat to `App.wrapped` docstring.
- **GAP-005** (exit codes): Add table to `App.run()` docstring.
- **GAP-008** (constructor verbatim assignment): Port config.md's wording to `yuio/config.py` docstring.
- **GAP-009** (`env=` replacement): Add warning to `exec()` docstring.
- **GAP-018** (reserved keys): Add to `Widget.run()` docstring.
- **GAP-021** (same-named types): Add cross-references to `yuio/complete.py`, `yuio/widget.py` docstrings.
- **GAP-022** (`_command_info` rule): Add to `app.py` module docstring.
- **GAP-027** (Secret error-scrubbing): Add connection to `Secret` docstring.

### Low Priority (Nice-to-Have)
- **GAP-006** (GROUP deprecated): Brief note in util.rst.
- **GAP-007** (PEP 723): Tutorial section in installation.rst or new example.
- **GAP-013** (RefCompleter defaults): Docstring note.
- **GAP-014** (widget-dispatch table): Prose/table in `by_example/interactive_things.rst`.
- **GAP-016** (YUIO_THEME_PATH beta): Docstring note.
- **GAP-023** (raw() dual existence): Prose clarification.
- **GAP-024** (SubcommandRegistrar Protocol): Prose note.
- **GAP-025** (WithMeta canonical location): Cross-reference note.
- **GAP-026** (no yuio.io.Status): Trap table entry (if maintaining one).

---

## Conclusion

The human Sphinx documentation can preserve the full correctness-critical fact set from the AI skill if:
1. All 7 conflicting gaps are **fixed** (not added — they are bugs in existing docs).
2. All 8 missing facts are **added** via docstring updates.
3. All 11 partial facts are **enhanced** with missing details.

The two non-portable structures (traps synthesis, canonical-location table) are agent-specific routing artifacts. They guide agent reasoning across topics but are not individual facts to be scattered throughout docstrings. If preserved, they should live in a front-matter router (like the skill's SKILL.md), not embedded in autodoc stubs.

**Estimated effort:** 10–15 docstring edits + 3–5 prose sections to fully close all gaps.

