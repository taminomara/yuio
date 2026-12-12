# yuio source bugs — verification status and units of work

Triage of [yuio-source-bugs.md](yuio-source-bugs.md) (documentation and parser subsystem) and [yuio-io-source-bugs.md](yuio-io-source-bugs.md) (output and formatting subsystem, plus a tail of feature requests). Every item was re-checked against `main` at `a408af2` (clean tree, 2026-11-13); reproductions were run with `uv run python`. Line numbers below are current at that commit and will drift.

The IO file reuses two IDs. Here `BUG-A12 (deadlock)` is the lock-order inversion and `BUG-A12 (config)` is the nested-configs-in-unions item; `BUG-A13 (set_status)` is the print-under-lock item and `FEATURE-A13` is the config-key request.

## Verification status

### Documentation and parser subsystem

The file's "Resolution status (uncommitted)" header is stale: those changes are committed.

| Item | Status | Evidence |
|---|---|---|
| BUG-1 image crash | Fixed | `![alt](url)` parses to `LinkRegion(content=['alt'], url=...)`; `match` cases at `yuio/md.py:796,802` |
| BUG-2 `RstParser` docstring | Fixed | `yuio/rst.py:311` reads "Parses subset of ReStructuredText" |
| BUG-3 `doc_inline` docstring | Fixed | `yuio/parse.py:2458-2466` scoped to JSON schema, "does not affect ... Sphinx" |
| BUG-4 `yuio.md` docstring | Fixed | `yuio/md.py:10-13` names tables, raw HTML, autolinks, backslash hard break |
| BUG-5 `doc_format` test | Fixed | `test/test_app.py:1823-1874` |
| BUG-6 `__yuio_short_help__` test | Fixed | `test/test_ext_sphinx.py:57,156`, `test/test_app.py:1676` |
| BUG-7 conditional directives test | Fixed | `test/test_doc.py:765-797`, `test/test_ext_sphinx.py:21,47` |
| BUG-8 md image test | Fixed | `test/test_md.py:450-454` |
| BUG-9 unknown-directive title | Fixed | `yuio/doc.py:1101` builds `f"{name}: {arg}"`, syntax-neutral |
| BUG-10 RST substitutions inert | Open, documented | TODOs at `yuio/rst.py:632,1618`; limitation stated at `yuio/rst.py:60-61` |

### Output and formatting subsystem

The architecture moved on from what the file describes: there is no `_IoManager`, `make_repr_context` module function, `_REPR_CONTEXT_FACTORY`, or `_make_ctx`. The output layer is `_IoState` (`yuio/io.py:624`) and `_Display` (`:5136`); channels are `MessageChannelBase` (`:2704`), `MessageChannel` (`:3216`), `_StdChannel` (`:3352`).

| Item | Status | Evidence |
|---|---|---|
| BUG-A1 worker-thread first touch raises | Fixed | both reproductions pass; `_StrBase.__str__` uses `ReprContext.make_dummy()` (`yuio/string.py:3083`); SIGCONT install skipped off the main thread (`yuio/io.py:5259-5261`); `TestFirstTouch` in `test/test_io.py:1153` |
| BUG-A2 `str()` side effects | Fixed | no thread, atexit, or handler after `str(Format(...))`; `yuio.io` not imported; `TestStrWithoutTheOutputLayer` in `test/test_string.py:7167` |
| BUG-A3 `theme` discarded | Fixed | channel `theme=` honoured (`yuio/io.py:2760-2772, 3327-3339`); per-call `theme=` rejected with `TypeError`, not dropped |
| BUG-A4 `_update_kwargs` inert | Fixed | removed; `CHANGELOG.md:150` |
| BUG-A5 channel contract too narrow | Confirmed, narrowed | `_LogTaskChannel` (`yuio/io.py:4473-4526`) touches `owner._lock`, `_widgets_are_displayed`, `_widget.append_log_line`, `_request_update`, `ctx.width`, and another channel's `_print`; `Handler.emit` (`:5125-5128`) also calls `_print` directly though it is documented "do not call directly" (`:3160-3164`) |
| BUG-A12 (deadlock) | Confirmed in `io.py`; `term.py` half gone | `yuio._logger.warning` under `_IO_LOCK` at `yuio/io.py:737` (`palette()`) and `:5445` (`_resume`, called under the lock from `:5359-5361` and `:3487-3490`); `Handler.emit` reaches `_IO_LOCK` via `_display().print` and `adapted_themes()`; `yuio/term.py` has no logger calls any more |
| BUG-A13 (set_status) | Confirmed, latent | reproduction prints `[True, True]`; `Task.set_status` (`yuio/io.py:4340-4357`) calls `raw()` inside `with self._lock`; no reverse `_write_lock -> _IO_LOCK` edge exists in-tree, so no live hang |
| BUG-A6 open-coded `get_msg_decoration` | Confirmed | 7 sites, all in `Task._draw_task_progressbar` (`yuio/widget.py:4968-5005`); wrapper at `yuio/widget.py:852-858` |
| BUG-A7 theme import cycle | Confirmed, latent | `yuio/theme.py:1881-1882` inside `load()`, gated at `:1878`; "beta" note at `:1876` |
| BUG-A8 `Theme.set_color` unsynchronised | Confirmed as doc gap | `yuio/theme.py:1099-1116`; no thread-safety contract at `:902-904`; also a `None` sentinel race in `__get_color` (`:1187-1213`) that can raise `RecursiveThemeWarning` under concurrent first reads |
| BUG-A9 `get_tty()` rebuilds `Term` | Confirmed | `yuio/term.py:528-560` builds a new `InteractiveTerm` per call; `_prompt_channel` (`yuio/io.py:1530-1537`) builds a new channel per prompt |
| BUG-A11 `_REPR_CONTEXT_FACTORY` | Fixed | slot removed in the channels merge; `ReprContext` built explicitly with `term=`/`theme=` |
| SMELL-A18 caller-chosen colour paths | Confirmed | `yuio/widget.py:1804-1823` (help bar), `:2607-2623, 2666-2683` (`decoration_color_path`), `:3391-3392` (`Input`); `yuio/io.py:1815-1827` |
| BUG-27 `TERM=dumb` vs `COLORTERM` | Confirmed | `_detect_color_support_from_env` (`yuio/term.py:866-887`) checks `COLORTERM` first and never special-cases `dumb`; `TERM=dumb COLORTERM=truecolor` yields `ANSI_TRUE` on a real pty |
| Report-19 §1 trailing space after wrapped list | Confirmed | `JoinStr.or_` at width 14 gives `['use promql, ', 'use loki, or ', 'use tempo']`; `_TextWrapper.wrap` flushes pending whitespace eagerly at part boundaries (`yuio/string.py:2036-2047`) |
| Report-19 §2 punctuation after code span starts a line | Confirmed | width 10 gives `['use promql', ', then', ...]`; each part is word-split independently (`yuio/string.py:2093`) |
| Report-19 §3 `<c path>` wraps badly | Confirmed | `path` is only a colour (`yuio/theme.py:1336,1791`), so long paths are hard-broken mid-segment |
| Report-19 §4 completion install | Confirmed | `yuio/complete.py:1676-1691` appends to `.zprofile` without creating its parent (`_write_script` at `:1895` does); zsh completions go to `~/.local/share/zsh/completions/`, not `site-functions` |
| BUG-A12 (config) | Confirmed | `Sub \| None` and `Sub \| Literal \| None` fields are leaf fields (`yuio/config.py:524`): shared on `copy()` (`:1432, 1216-1218`), replaced not merged on `update()` (`:1256-1264`), parsed as a JSON string on CLI/env (`:2620-2643`) while config files accept structured values (`:2645-2654`); `ConfigParser` has no `describe()`; `_post_validate` is zero-arg by design (`:1837-1849`) |
| BUG-31 timedelta | Confirmed (behaviour was never intended) | grammar mirrors `str(timedelta)` (`yuio/parse.py:3256-3268`): a two-component clock is `H:MM`, so `5:00` is 5 hours; two independent signs, so `-1d 05:00:00` is `days=-1, +5h` (the report's `days=-5` is a typo) while `-1d5h` is `-(1d+5h)`; `to_json_value` emits Python's form (`:3395-3398`), e.g. `-1 day, 23:55:00` for -5 minutes; the tests at `test/test_parse.py:1703-1711` pin the current reading but date from 2023 (`5ca7892`) and do not reflect intent |
| FEATURE-A13 `config_key` | Nothing exists | `field()` at `yuio/config.py:843-860`; name used at `:1684-1702, 1743-1759, 1876-1890, 1805-1821` |
| FEATURE-A14 `type T = ...` | Confirmed gap | `from_type_hint(T)` raises `unsupported type T` (`yuio/parse.py:6249-6288`); no `TypeAliasType` reference anywhere |
| FEATURE-A15 simpler registration | Nothing exists | `register_type_hint_conversion(cb, *, uses_delim)` at `yuio/parse.py:6291-6333` |
| FEATURE-A16 `Dir` variants | Nothing exists | `Dir(ExistingPath)` at `yuio/parse.py:3556`; aliases at `yuio/ty.py:253-283` |
| FEATURE-A17 path + position in errors | Partially possible | `ParsingError` has both `path` and `raw/pos` slots (`yuio/parse.py:581-700`) but a context fills one; config loaders stringify the inner error (`yuio/config.py:1611-1615, 1661-1666`); no line/col from file loaders |
| FEATURE-A20 per-option docs | Partial, `Enum` only | `Enum._get_docs` (`yuio/parse.py:2597-2609`) feeds widget and completion comments; `Literal`/`OneOf` have no way to pass them; CLI help never shows them |
| FEATURE-A21 inherited docs | Confirmed gap | docs survive for inherited-not-redeclared fields, lost on redeclaration; `find_docs` reads one class (`yuio/util.py:143-240`) |
| FEATURE-A22 provenance | Nothing exists | includes exist (`IncludableConfig`, `yuio/config.py:1913-2120`) but merge via `update` drops origin |
| ISSUE-25 `--interactive` | Exists | `yuio/app.py:1566-1567, 1589-1635, 1754-1768`; consumed by `yuio.io.setup(interactive=)` (`yuio/io.py:840-905`) |
| FEATURE-26 `--yes` | Nothing exists | `_ask` returns caller's `default` when non-interactive (`yuio/io.py:1560-1586`); `setup` docs mention `--yes` only as a reason to pass `interactive=False` (`:870`) |
| FEATURE-28 explanation under `ask` | Already implemented | `details=` on `ask` (`yuio/io.py:1877`, docs `:2161-2164`), rendered by `_QuestionBlock` (`:1722`) |
| FEATURE-29 Esc cancel | Confirmed gap | `Widget.event` returns `Result \| None` only (`yuio/widget.py:1449`); Esc already bound by `Choice` `:4119`, `Multiselect` `:4289`, `InputWithCompletion` `:4452`, `_WaitForUserWidget` (`yuio/io.py:2243`) |
| FEATURE-30 timer redraw / async completion | Confirmed gap | `_EventStreamState.load` (`yuio/widget.py:5121`) blocks in `_read_keycode(timeout=0)` (`yuio/term.py:1022-1033`); completions synchronous at `yuio/widget.py:4427-4447` |
| FEATURE-A23 richer choice widgets | Confirmed gap | `Option.comment` rendered inline only (`yuio/widget.py:3875-3935`); no runtime add; `InputWithCompletion` is the only custom-value path |
| FEATURE-A24 custom widget for `ask` | Nothing exists | widget chosen at `yuio/io.py:1941-1946` from `parser.widget(...)`; no parameter |
| FEATURE-32 suffixed timedelta help | Confirmed gap | `describe()` returns `[+|-]HH:MM:SS` (`yuio/parse.py:3363-3366`); units only in the JSON-schema title (`:3390`) |

## Units of work

Status (2026-11-13): U-2, U-3, U-4, U-6, U-7, U-9, and U-11 are implemented on branch
`source-bugs-small-units`, uncommitted, each with tests; U-6 includes type
parameters, and alias unwrapping is a fallback after registered converters.
U-1, U-5, U-8, and U-10 were re-scoped after review and are not started.

Ordered by readiness: units that need no design decision first, then units with one decision to make, then design tracks. `U-N` numbers are for cross-reference in this file only.

### Ready: small, no design decision

#### U-2 — `TERM=dumb` wins over `COLORTERM`
Items: BUG-27.
Change: in `_detect_color_support_from_env` (`yuio/term.py:866-887`) return `NONE` for `TERM=dumb` before the `COLORTERM` branches. `FORCE_COLOR` currently floors the result to `ANSI` (`:609-627`); keep that.
Tests: env-matrix cases in `test/test_term.py`.
Size: trivial.

#### U-3 — Completion installer robustness
Items: Report-19 §4.
Change: create the parent directory before appending to `.zprofile` at `yuio/complete.py:1676-1691`, mirroring `_write_script` at `:1895`. Decide separately whether to also install into `~/.local/share/zsh/site-functions/`; the current `~/.local/share/zsh/completions/` plus an `fpath` line in `.zprofile` works.
Size: trivial for the mkdir; small if the location changes.

#### U-4 — Theme and widget hygiene
Items: BUG-A6, BUG-A8.
Change: replace the seven `rc.theme.get_msg_decoration(..., is_unicode=rc.term.is_unicode)` calls in `Task._draw_task_progressbar` (`yuio/widget.py:4968-5005`) with `rc.get_msg_decoration(...)`. Document on `Theme` (`yuio/theme.py:902-904`) that a theme handed to `setup()` is not mutated afterwards and is not thread-safe. The `None` sentinel race in `__get_color` (`:1187-1213`) is recorded as BUG-33 in the IO bug list and left open.
Size: trivial.

#### U-6 — Parser derivation ergonomics
Items: FEATURE-A14, FEATURE-A15.
Change: in `_from_type_hint` (`yuio/parse.py:6249-6288`) unwrap `typing.TypeAliasType` via `__value__`, using the `typing_extensions` fallback on 3.10/3.11. Parametrised aliases (`type Pair[A] = tuple[A, A]`, used as `Pair[int]`) are in scope: `get_origin` is the alias, `get_args` the arguments, and `__type_params__` are substituted into `__value__` before recursing. Add `register_type_hint_conversion_for(Foo, cb)` as a thin wrapper over `register_type_hint_conversion` (`:6291-6333`) that matches `ty is Foo or origin is Foo`.
Size: small to medium.

#### U-7 — Path parser variants
Items: FEATURE-A16.
Change: `Dir`/`File` inherit `ExistingPath` (`yuio/parse.py:3508-3573`). Either relax them to "if it exists it must be a dir/file" and add `ExistingDir`/`ExistingFile`, or keep them and add `MaybeDir`/`MaybeFile`. Mirror in `yuio/ty.py:253-283`. Relaxing `Dir` is a behaviour change and needs a changelog note.
Size: small.

#### U-9 — Config file key override
Items: FEATURE-A13.
Change: add `config_key=` to `field()` (`yuio/config.py:843-860`), `_FieldSettings` (`:495-512`), `_Field` (`:702-721`); default to the attribute name; use it at load (`:1684-1702`), `to_json_value` (`:1743-1759`), `to_json_schema` (`:1876-1890`), and `post_validate` paths (`:1805-1821`); add a reverse map for the unknown-key check. Leave env and flag derivation alone. `IncludableConfig`'s hard-coded `include` key (`:1936-1970`) is the in-repo use case.
Size: small to medium.

#### U-11 — Cache the interactive terminal
Items: BUG-A9.
Change: `get_tty()` (`yuio/term.py:528-560`) returns a new `InteractiveTerm` on each call, and `_prompt_channel` (`yuio/io.py:1530-1537`) wraps a new channel per prompt. Memoise per `color_support` in `yuio.term`, or cache the prompt channel on `_IoState`.
Size: small.

### Medium: one design decision each

#### U-5 — TimeDelta grammar: clock reading and sign scoping
Items: BUG-31, FEATURE-32.
Change: the grammar at `yuio/parse.py:3256-3268` and `_parse` (`:3293-3361`) read a two-component clock as `H:MM` and apply two independent signs, one to the suffixed components and one to the clock part. Neither was intended. Decide and implement: a two-component clock is `MM:SS` (so `5:00` is five minutes, `0:05:00` and `5:00:00` keep their meaning); one leading sign applies to the whole value (so `-1d 05:00:00` is `-(1d + 5h)`), and a second sign before the clock part is rejected. Serialisation must follow: `to_json_value` (`:3395-3398`) and the value description use `str(timedelta)`, whose negative form (`-1 day, 19:00:00` for -5h) would be re-read as -43h under the new rule, so emit yuio's own form instead (sign plus a positive magnitude, e.g. `-5h` or `-0:05:00`). Update the JSON-schema pattern and title (`:3376-3392`), the docstring (`:3271-3275`) with the full grammar and the suffixed units, and `describe()` (`:3363-3366`) to mention the suffixed form. Rewrite the tests at `test/test_parse.py:1703-1711`. Changelog: a behaviour change, and negative values serialised by older yuio in Python's form are reinterpreted.
Size: medium.

#### U-8 — Per-choice customisation for `Enum`, `Literal`, `OneOf`, and inherited field docs
Items: FEATURE-A20, FEATURE-A21.
Change: a `docs=` mapping is the wrong shape because it customises one field of an option. The choice parsers build `yuio.widget.Option` and `yuio.complete.Option` at `yuio/parse.py:2362-2381, 5541-5544` and expose only the comment, derived from `Enum._get_docs` (`:2597-2609`). Design a per-choice customisation that reaches every option field (display text, prefix and suffix, comment, colour tag, and whatever CLI help will need), works for `Literal` and `OneOf` where there is no class to attach docs to, and lets `Enum` override what `find_docs` found. Separately, in `Config.__get_fields` (`yuio/config.py:1157-1159`) fall back to the base field's help when a redeclared field has none; that part is small and independent.
Size: medium (design for the option shape; small for inherited docs).

#### U-10 — Custom widget for `ask`
Items: FEATURE-A24. FEATURE-28 is already implemented and closes without work.
Change: adding a `widget=` parameter to `_ask` (`yuio/io.py:1868`) and the `ask` overloads (`:2050-2090, 2200-2230`) is the easy part. The hard part is the result: `Parser.widget()` (`yuio/parse.py:1214`) returns `Widget[T | MISSING]` already wrapped in the parser's validation (`Map`/`Apply`, `_WidgetResultMapper` at `:5680`), so a user-supplied widget's result has to be mapped back onto the parser's type and validated, and the `MISSING`-means-default and `is_secret()` branches at `:1941-1946` have to keep working. Decide whether the widget yields raw strings that go through `parser.parse`, or typed values that go through `parser.validate`, or either via an explicit mapper.
Size: medium.

#### U-12 — Text wrapper: part boundaries and paths
Items: Report-19 §1–3.
Change: `_TextWrapper.wrap` (`yuio/string.py:2036-2047`) flushes pending whitespace when a `_Color`, `LinkMarker`, or `NO_WRAP_START` part arrives, before knowing whether the next word fits, and splits each part independently (`:2093`) so a part boundary is a break opportunity. Carry the word in progress across part boundaries and defer whitespace until the next word is placed; that fixes §1 and §2 together. For §3 add a `/`-aware soft break for the `path` colour (`yuio/theme.py:1336,1791`) or mark it no-wrap. Golden files under `test/regression_data/` will change.
Size: medium.

#### U-13 — Interactivity flags: drop `--interactive`, add `--yes`
Items: ISSUE-25, FEATURE-26.
Change: remove `_InteractiveOption`, the prescan branch, constants, and reserved dest (`yuio/app.py:1270-1273, 1350-1351, 1488, 1566-1635, 1754-1768`); keep `yuio.io.setup(interactive=)`. Add an "assume yes" policy knob on `_IoState`/`setup`, a rule in `_ask` (`yuio/io.py:1868-2040`) for when it overrides `default` (bool parsers only, or any parser with `default_interactive`), skip-report wording (`:1560-1586`), and a prescanned `--yes` option. Breaking change; changelog and migration note.
Size: medium.

#### U-14 — Nested configs inside unions, optionals, and collections
Items: BUG-A12 (config), including its type-alias route (`type Sub = SubConfig` used as a field type is a leaf field today).
Change: decide the semantics for `Config` values that are not directly a field's type (`yuio/config.py:524`); resolve type aliases before the nested-config check so an alias of a `Config` is not silently a JSON leaf: deep-copy them in `__copy__` (`:1432`) and merge compatible `Config` instances in `update` (`:1256-1264`), with an explicit call on `list[Sub]` (a test at `test/test_config.py:978-986` asserts shallow sharing for `list[int]`). Add `ConfigParser.describe()` so help and union errors stop printing `<config-parser>`, and extend its docstring (`:2594-2601`) to cover `Sub | None`. Give `_post_validate` an optional context argument (`:1837-1849`). Structured parsing on CLI/env instead of a JSON string is a separate design question.
Size: medium.

#### U-15 — Move the JSON theme loader out of `yuio.theme`
Items: BUG-A7.
Change: `load()` imports `yuio.config` and `yuio.parse` at `yuio/theme.py:1881-1882`, closing the cycle theme -> config -> parse -> widget -> theme. Relocate the loader above `config` in the graph (`yuio.io`, which already calls it at `yuio/io.py:665`, or a small `yuio/_theme_file.py`), or delete it if JSON themes are not shipping.
Size: medium.

#### U-16 — Structured parsing errors with file context
Items: FEATURE-A17, first step.
Change: `ParsingError` (`yuio/parse.py:581-700`) already renders a rustc-style snippet for string positions and a `$.key` prefix for config paths, but config loaders flatten the inner error to text at `yuio/config.py:1611-1615, 1661-1666, 1830, 2104-2112, 2634-2643`. Add a `file` (or `source`) attribute and keep the inner error structured. Line and column inside config files need position-aware loaders and belong to U-20.
Size: medium. U-20 depends on this.

### Design tracks

#### U-1 — Output-lock emission discipline and re-entrant paths
Items: BUG-A12 (deadlock), BUG-A13 (set_status).
Scope: not a mechanical move. Before relocating the three call-outs made under `_IO_LOCK` (`yuio/io.py:737` in `palette()`, `:5445` in `_resume`, and the `raw()` call in `Task.set_status` at `:4340-4357`), establish what runs on the re-entrant paths and what it may touch: a `yuio.io.Handler` invoked from a log record emitted under the lock, the `SIGCONT` handler (`:5284-5288`, lock-free by design), and user code in `Theme.for_term` run inside `adapted_themes` (`:755-772`, acknowledged at `:820-822`). The output is the invariant for which operations may re-enter, tests that pin it, and then the relocations. `_IO_LOCK` stays an `RLock`. The BUG-A13 reproduction (a `_print` override asserting `_IO_LOCK._is_owned()` is false) becomes one of the tests.
Size: medium to design. Supersedes the separate audit previously listed as U-17.

#### U-18 — Channel extension contract
Items: BUG-A5.
Scope: `MessageChannelBase` documents `_is_enabled`, `_print`, `_get_indent` (`yuio/io.py:2704-2731`); `_LogTaskChannel` (`:4473-4526`) and `Handler.emit` (`:5125-5128`) both call another channel's `_print`, which is documented "do not call directly". Decide whether delegation is permitted and document it (small), or give `LogTask` a narrow method and route through it (design).
Size: small or design, per the decision.

#### U-19 — Widget colour-path composition
Items: SMELL-A18.
Scope: the help bar strips a `Desc` node's colours (`yuio/widget.py:1804-1823`); `Line`/`Text` take `decoration_color_path` (`:2607-2623, 2666-2683`) while `Input` hardcodes `menu/decoration:input` (`:3391-3392`) and `yuio/io.py:1815-1827` passes paths by hand. Wants a theme-level answer: derive decoration colour from the decoration path, or a "quiet" rendering mode for `Desc`.
Size: medium to design.

#### U-20 — Config provenance and positions
Items: FEATURE-A22, the positions half of FEATURE-A17.
Scope: a per-field origin map on `Config` instances, set by file/env/CLI loading, propagated by `update` and `merge`, carried through `IncludableConfig` (`yuio/config.py:1913-2120`); position-aware file loaders to supply line and column.
Size: large. Depends on: U-16.

#### U-21 — Esc cancellation and event propagation in widgets
Items: FEATURE-29.
Scope: `Widget.event` returns only `Result | None` (`yuio/widget.py:1449`), so a container cannot tell whether a child consumed a key. Needs a handled/unhandled signal, a cancel result that `_ask` maps to `default` or `UserIoError`, and a rule for widgets that already use Esc as mode-exit (`:4119, 4289, 4452`; `yuio/io.py:2243`).
Size: medium to design.

#### U-22 — Timer-driven redraw and asynchronous completion
Items: FEATURE-30.
Scope: the input loop blocks in `_read_keycode(timeout=0)` (`yuio/widget.py:5121`, `yuio/term.py:1022-1033`; Windows `_ReadConsoleW` at `:1142` has no timeout). Needs a polled read at `_update_rate_us` (`yuio/widget.py:1130-1136`), a tick event or hook, and a threaded `Completer.complete` with cancellation (`:4427-4447`).
Size: large.

#### U-23 — Richer choice widgets
Items: FEATURE-A23.
Scope: `Option.comment` is inline-only (`yuio/widget.py:3875-3935`); no detail pane, no runtime "add" or "add custom", and `Set.widget` needs a fixed `options()` list. Option help text (medium) can be split from the selected-only composite widget (large). Overlaps U-8, which supplies the per-option text.
Size: large.

#### U-24 — RST substitutions and inline targets
Items: BUG-10.
Scope: store substitution definitions at `yuio/rst.py:632`, apply references at `:1618`, register inline internal targets. Or leave as the documented limitation at `:60-61`.
Size: medium.

#### U-25 — error messages for confits that can hold secrets should not leak those secrets
Scope: either disable error messages per-config, or detect secret items automatically by traveling parsers.

#### U-26 — ForwardingParser
Scoe: make a simple parser that forwards every call to its inner parser (derive from `WrappingParser`), for situations where user needs to adjust one function without making full new parser.

## Closed without work

BUG-1 through BUG-9; BUG-A1, BUG-A2, BUG-A3, BUG-A4, BUG-A11; FEATURE-28.
