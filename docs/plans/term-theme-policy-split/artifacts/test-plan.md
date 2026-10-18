# Test Plan: `feat/term-theme-policy-split` — Term/InteractiveTerm split, io state, theme adaptation

## Scope

Branch `feat/term-theme-policy-split` (repo `/home/taminomara/p/yuio`, base `main`), 51 files
changed / 3669+ / 2029-. Analysis covers the source files `yuio/app.py`, `yuio/cli.py`,
`yuio/dbg.py`, `yuio/doc.py`, `yuio/io.py`, `yuio/parse.py`, `yuio/string.py`, `yuio/term.py`,
`yuio/theme.py`, `yuio/widget.py` and their test files `test/conftest.py`, `conftest.py`,
`test/test_app.py`, `test/test_dbg.py`, `test/test_io.py`, `test/test_parse.py`,
`test/test_string.py`, `test/test_term.py`, `test/test_theme.py`, `test/test_exec.py`,
`test/test_doc.py`. `test/test_widget.py` was additionally inspected because `yuio/widget.py`
is in scope even though its test file wasn't in the assigned list and wasn't touched by the
diff.

Focus areas called out for extra scrutiny: the `Term`/`InteractiveTerm` split and constructors
in `yuio/term.py`, `_resolve_term_support` and `query_terminal_palette`; the `_IoState`
lifecycle in `yuio/io.py` (`_state`, `_configure`, `_display`, `_adapt_themes`, `setup`,
`get_term`, `get_theme`, `MessageChannel.from_stream`, `SuspendOutput`, `Handler.emit`);
`Theme.copy`/`Theme.for_term`/`DefaultTheme.for_term` in `yuio/theme.py`; `_prescan` in
`yuio/app.py`; `width=None` handling in `yuio/string.py`, `yuio/parse.py`, `yuio/cli.py`.

## Summary

Analyzed the `feat/term-theme-policy-split` branch's `Term`/`InteractiveTerm` split, the new
`yuio.io` `_IoState` lifecycle, per-destination theme adaptation, and `width=None` propagation
across `string.py`/`parse.py`/`cli.py`. The existing suite (especially `test_io.py`,
`test_term.py`, `test_theme.py`, `test_string.py`) already gives this branch unusually thorough
behavioral coverage; the gaps that remain concentrate in the wiring between modules (`App.run`
→ `yuio.io.setup`, `_IoState._palette`'s CI gate, `_same_setting`'s type discrimination) and in
`yuio.dbg`'s new nested-guard error isolation, none of which have a test that would fail if the
behavior regressed.

| Priority | Count |
|----------|-------|
| High     | 1     |
| Medium   | 3     |
| Low      | 1     |
| Skipped  | 2     |

Full analysis written to: /home/taminomara/p/yuio/docs/plans/term-theme-policy-split/artifacts/test-plan.md

## Coverage Assessment

This is one of the most thoroughly tested branches this reviewer has seen: `test_io.py` alone
added ~1300 lines covering `setup`'s knob semantics (`MISSING` keeps, `None` autodetects),
concurrent `setup()` calls, theme adaptation per destination (same-device vs. split-device),
palette-query gating on color support and device match, `SuspendOutput`'s bypass channels,
`Handler.emit`'s pause behavior on a file vs. the task terminal, and `MessageChannel.from_stream`
across a wide range of destination types. `test_term.py` and `test_theme.py` were similarly
rewritten to exercise the `Term`/`InteractiveTerm` split, `_resolve_term_support`'s full
precedence table, and `DefaultTheme.for_term`'s dark/light/unknown/no-true-color branches.
`width=None` propagation through `ReprContext`, `Wrap`, `Hr`, `Indent`, `Md` and the CLI's
`_CodeRenderer` has a dedicated `TestUnlimitedWidth` class and a `test_code_is_not_truncated_
without_a_width` case, plus an integration-level `TestHelpWidthOffATerminal` in `test_app.py`.

The remaining gaps are boundary/wiring behaviors rather than core logic: whether `App.run`'s
prescan of `--color`/`--interactive` actually reaches `yuio.io.setup` (only the prescan's own
parsing and manual `setup()` calls are tested, never `App.run(...)` end-to-end against
`yuio.io` state); whether the CI gate inside `_IoState._palette()` actually suppresses the OSC
query; whether `yuio.dbg`'s new nested `report_exc` guards actually isolate one broken group
from the others, as opposed to one guard around the whole section; and whether `_configure`'s
`_same_setting` helper actually treats `True` and `ColorSupport.ANSI` as different settings
despite `True == ColorSupport.ANSI` under `IntEnum` equality.

## Findings

**T1: `App.run` actually plumbs prescanned `--color`/`--interactive` into `yuio.io.setup`**
- **Priority:** High
- **Test level:** Integration
- **Entry point:** `yuio/app.py:1236` (`App.run`), specifically the `_prescan`/`setup` wiring at
  `yuio/app.py:1269-1272`
- **Gap type:** Untested
- **Test approach:**
  - **Behavior:** `App.run(args)` calls `color, interactive = _prescan(args)` and then
    `yuio.io.setup(theme=self.theme, color=color, interactive=interactive, wrap_stdio=True)`,
    so a `--color`/`--no-color`/`--interactive`/`--no-interactive` flag on the command line must
    change the process-wide `yuio.io` state, not just be accepted/rejected by argument parsing.
  - **Stubs:** none; use the existing `install_output`/`setup_io` autouse fixture (which
    pre-installs an `InteractiveTerm` with `ColorSupport.ANSI_TRUE`) as the starting state, plus
    a trivial `@app def main(): pass`.
  - **Input/Action:** call `main.run(["--no-color"])` inside `pytest.raises(SystemExit)`, then
    read `yuio.io.get_term().color_support`; separately call `main.run(["--no-interactive"])`
    and read `yuio.io.interactive()`.
  - **Expected output:** `yuio.io.get_term().color_support is yuio.term.ColorSupport.NONE`
    after `--no-color` (down from the fixture's `ANSI_TRUE`); `yuio.io.interactive()` is
    `False` after `--no-interactive`.
  - **Expected commands:** none (this is a query-side assertion on process state, not a
    collaborator interaction to mock).
- **Brittleness assessment:** Durable — it asserts on the same public entry points
  (`yuio.io.get_term()`, `yuio.io.interactive()`) that dozens of other tests already use, and it
  doesn't touch parsing internals. It would break only if the CLI's flag semantics changed, which
  is exactly what it's meant to catch.
- **Discriminating power:** A mutant that drops `color=color, interactive=interactive` from the
  `yuio.io.setup(...)` call in `App.run` (leaving them `MISSING`, i.e. "keep whatever was
  there") would not be caught by any existing test. `test_prescan_color`/`test_prescan_interactive`
  in `test/test_app.py:674,704` only assert on `_prescan`'s return value, never on `App.run`'s
  effect on `yuio.io`. `TestColorFlag`/`TestInteractiveFlag` (`test/test_app.py:785,797`) assert
  only on the process exit code (parse accepted/rejected), never on `yuio.io.get_term()` or
  `yuio.io.interactive()`. No test in `test/test_app.py` references `yuio.io` at all (confirmed
  by search). This is a prediction from reading the assertions, not an executed result.

**T2: `_IoState._palette()` does not query the terminal when a CI environment is detected**
- **Priority:** Medium
- **Test level:** Unit
- **Entry point:** `yuio/io.py:609-640` (`_IoState._palette`), specifically the
  `and not yuio.term.detect_ci()` guard at `yuio/io.py:619`
- **Gap type:** Untested
- **Test approach:**
  - **Behavior:** even when stderr has ANSI+ color support and matches the controlling tty
    device (the two conditions that otherwise trigger a query), `_palette()` must not call
    `yuio.term.query_terminal_palette` when `yuio.term.detect_ci()` is true — the method's own
    comment states "nothing is asked in CI."
  - **Stubs:** monkeypatch `yuio.term.query_terminal_palette` to append to a list and return a
    sentinel palette (as `TestThemeAdaptation`'s `redirected` fixture already does); set a CI
    env var (e.g. `GITHUB_ACTIONS=true`) and reset `yuio.term._IN_CI` so `detect_ci()` reflects it.
  - **Input/Action:** build the io state with stderr on the same device as the mocked tty (as in
    `TestThemeAdaptation`), then read `yuio.io.stderr` (which forces `_adapt_themes` → `_palette`).
  - **Expected output:** the query-tracking list stays empty; `yuio.io._state()._palette()` is
    `None`.
  - **Expected commands:** none (this asserts the *absence* of a call to
    `yuio.term.query_terminal_palette`, an incoming query the state decides not to make).
- **Brittleness assessment:** Durable — reuses the exact `TestThemeAdaptation` fixture pattern
  already used for `test_no_colour_means_no_query` and `test_with_stderr_redirected_nothing_is_
  queried`; only the CI env var is new. Not tied to call ordering or internals beyond the one
  guard being asserted.
- **Discriminating power:** A mutant that deletes `and not yuio.term.detect_ci()` from
  `_palette()`'s guard would not be caught by any existing test. `TestCiRuleAtTheChannel`
  (`test/test_io.py:2971-2989`) exercises the *different* CI gate inside `_make_channel` (which
  controls whether the task display animates), not the one inside `_palette()`. None of
  `TestThemeAdaptation`'s tests (`test/test_io.py:515-784`) set a CI marker. The real-world
  cost of this gap: an OSC palette query on a CI runner's pty can behave unpredictably (fake or
  absent terminal, no reply), and the CI guard is the only thing that prevents it from running
  there at all.

**T3: `yuio.dbg`'s nested `report_exc` guards isolate one broken group from the others**
- **Priority:** Medium
- **Test level:** Unit
- **Entry point:** `yuio/dbg.py:285-341` (`_terminal`), specifically the nested `with
  report_exc(report, "colors")` / `"streams"` / `"palette"` blocks at `yuio/dbg.py:310-333`
- **Gap type:** Untested
- **Test approach:**
  - **Behavior:** the code comment states "a group that can't be read costs its own line, not
    the groups after it" — i.e. if the "colors" sub-group raises, "streams" and "palette" must
    still be collected and printed, because each has its own `report_exc` guard rather than one
    guard around the whole `with report_exc(report, "io state")` block.
  - **Stubs:** none needed as a collaborator stub; break just the "colors" group by monkeypatching
    an attribute read inside it (e.g. set `yuio.io._state().color` to an object whose `__repr__`
    raises, since `report.items.append(("color setting", repr(state.color)))` is the first line
    of that nested block).
  - **Input/Action:** call `yuio.dbg.print_report(dest=io.StringIO())`.
  - **Expected output:** the rendered report contains the streams group's keys (`"ostream is
    tty"`) and the palette group's key (`"has terminal palette"`), and also contains one "can't
    collect this item" line for the broken "colors" group.
  - **Expected commands:** none.
- **Brittleness assessment:** Durable — matches the existing `test_terminal_section_survives_a_
  broken_io_state` pattern (assert on substring presence in the rendered text), not on internal
  call structure.
- **Discriminating power:** A mutant that collapses the three nested `with report_exc(...)`
  blocks into the single outer `with report_exc(report, "io state")` guard (i.e. reverts to
  "one guard for the whole section") would not be caught by any existing test. The only related
  test, `test_terminal_section_survives_a_broken_io_state` (`test/test_dbg.py:38-49`), breaks
  `yuio.io._state` itself, which is caught by the *outer* guard regardless of whether the inner
  guards exist — so it can't distinguish "nested guards" from "one guard." This is a prediction
  from reading `test_terminal_section_survives_a_broken_io_state`'s assertions and the
  `_terminal` source, not an executed result.

**T4: `setup(color=...)` treats `True` and an equal-valued `ColorSupport` as different settings**
- **Priority:** Medium
- **Test level:** Unit
- **Entry point:** `yuio/io.py:745-748` (`_same_setting`), used from `_configure` at
  `yuio/io.py:771`
- **Gap type:** Untested
- **Test approach:**
  - **Behavior:** `ColorSupport` is an `IntEnum` with `ANSI = 1`, so `True == ColorSupport.ANSI`
    under plain equality; `_same_setting`'s `type(a) is type(b) and a == b` check exists
    specifically so that switching from `color=True` to `color=ColorSupport.ANSI` (or vice
    versa) is treated as a real change and re-resolves the terminal, rather than being skipped
    as a no-op. The two settings can produce different resolved `color_support` (`True` maxes
    with what the environment detects; an explicit `ColorSupport.ANSI` pins exactly that level).
  - **Stubs:** none; set an environment that makes `True` resolve to something other than plain
    `ANSI` (e.g. `COLORTERM=truecolor`, giving `color=True` → `ColorSupport.ANSI_TRUE`).
  - **Input/Action:** `yuio.io.setup(color=True, wrap_stdio=False)`, confirm
    `yuio.io.get_term().color_support is ColorSupport.ANSI_TRUE`; then
    `yuio.io.setup(color=yuio.term.ColorSupport.ANSI, wrap_stdio=False)`.
  - **Expected output:** after the second call, `yuio.io.get_term().color_support is
    yuio.term.ColorSupport.ANSI` (changed, not left at `ANSI_TRUE`) — proving the terminal was
    actually re-derived rather than the call being treated as "no change."
  - **Expected commands:** none.
- **Brittleness assessment:** Durable — same pattern as the existing `TestSetupKnobs` class
  (`test/test_io.py:342-457`), asserting on `yuio.io.get_term().color_support`, a value already
  used as the assertion target throughout that class.
- **Discriminating power:** A mutant that simplifies `_same_setting` to `a == b` (dropping the
  `type(a) is type(b)` guard) would not be caught by any existing test. `test_a_setup_that_
  changes_nothing_leaves_the_display_alone` (`test/test_io.py:444-457`) tests the reverse
  direction (two literally-identical `color=True` calls must *not* re-adapt); it can't detect a
  false "no change" verdict on `True` vs. `ColorSupport.ANSI` because it never mixes the two
  representations. No other test in `TestSetupKnobs` mixes a bare bool and a `ColorSupport`
  value across two `setup()` calls.

**T5: `query_terminal_palette` parses a real OSC reply into a `TerminalPalette`**
- **Priority:** Low
- **Test level:** Unit
- **Entry point:** `yuio/term.py:721-746` (`query_terminal_palette`), delegating to
  `_query_standard_colors` at `yuio/term.py:789-884`
- **Gap type:** Untested
- **Test approach:**
  - **Behavior:** on a terminal that answers the OSC 10/11/4 color queries, `query_terminal_
    palette` must return a `TerminalPalette` whose 16 named colors and `lightness` match the
    parsed reply, not just "a truthy object" — this is the one behavior the whole query
    machinery exists to produce, and it's now a public, documented entry point
    (`__all__` includes `query_terminal_palette`; it has an `.. autofunction::` in the module
    docstring).
  - **Stubs:** none needed beyond what's already in `test/test_term.py`: the file already
    defines `MockOStream`/`MockIStream`/`mock_term_io(should_query_osc=True, osc_response=...)`
    with a canned `_OSC_R` reply, but no test in the current suite sets `should_query_osc=True`
    to exercise it.
  - **Input/Action:** build an `InteractiveTerm` over `mock_term_io(o_tty=True, i_tty=True,
    should_query_osc=True, is_foreground=True)`'s streams (with `is_same_device`-equivalent
    setup) and call `yuio.term.query_terminal_palette(term)`.
  - **Expected output:** the returned `TerminalPalette` equals (or has fields matching) the
    `palette_for_tests` fixture already defined at `test/test_term.py:219-239`, which currently
    exists but whose expected values are only ever compared by identity (`is palette_for_tests`)
    against a monkeypatched stub in `test_nothing_is_cached`, never derived from real parsing.
  - **Expected commands:** none.
- **Brittleness assessment:** Some risk — the OSC wire format in `MockOStream._OSC_Q`/`_OSC_R` is
  hand-maintained ANSI escape sequences, so this test is more implementation-coupled than most in
  this suite. Keep the assertion on the resulting `TerminalPalette`'s field values, not on
  intermediate parsing state, to limit brittleness.
- **Discriminating power:** A mutant that swaps `red=colors[1]` and `blue=colors[4]` (or any
  other field mix-up) in the `TerminalPalette(...)` construction at `yuio/term.py:864-884`, or
  that breaks the luma/lightness threshold, would not be caught by any existing test — every
  current caller of `_query_standard_colors` is monkeypatched out (`test/test_io.py:538,764`;
  `test/test_term.py:800-823` all monkeypatch `_query_standard_colors` itself rather than letting
  it run). This is pre-existing (the parsing function itself is unchanged by this branch, only
  renamed/exposed), which is why it is Low rather than Medium/High: the branch widens the
  function's public commitment but does not touch its parsing logic.

## Deferred / Skipped Tests

**S1: `RenderContext.make_repr_context(width=None)` explicitly disables wrapping**
- **Entry point:** `yuio/widget.py:1080` (`RenderContext.make_repr_context`), the
  `if width is yuio.MISSING: width = self._frame_w` sentinel swap
- **Reason:** No internal caller in `yuio/widget.py` passes `width=None` (the one caller that
  passes an explicit width, `yuio/widget.py:1722`, passes a computed int, not `None`); this is a
  public-API-only path. The `None`-disables-wrapping semantic it delegates to is the same
  `yuio.string.ReprContext` behavior already covered thoroughly by `TestUnlimitedWidth` in
  `test/test_string.py:6347-6403`. The risk this test would catch — swapping the `MISSING`
  sentinel check back to a `None` check — would break the *default* (no-`width`-argument) call
  path used by virtually every widget test in `test/test_widget.py` and the `io_mocker`-driven
  widget tests in `test/test_io.py` (since default calls would then compare `yuio.MISSING is
  None`, stay `False`, and pass the sentinel object itself into `ReprContext(width=...)`,
  raising immediately on the first `max(width, 1)`), so that regression is already caught
  broadly even without a dedicated test.
- **Discriminating power:** A mutant that reverts `is yuio.MISSING` to `is None` would be caught
  by essentially any widget-rendering test that calls `rc.make_repr_context()` with no `width`
  argument (e.g. `test/test_widget.py`'s layout tests, or `TestTask`/`TestAsk` in `test_io.py`
  which exercise widget rendering through `io_mocker`), because the sentinel object would then
  reach `ReprContext(..., width=<MissingType>)` and raise on the first width comparison. Trigger
  to revisit: if a caller starts passing `width=None` to `make_repr_context` explicitly (e.g. a
  future widget that wants unlimited-width formatting), add a dedicated test then.

**S2: `_ShortUsageFormatter`'s `width=None` guard on the usage-hint width computation**
- **Entry point:** `yuio/cli.py:3758-3765` (`_ShortUsageFormatter`'s option-help block), the
  `width=None if ctx.width is None else ctx.width - 2` guard
- **Reason:** if this guard is removed (reverting to unconditional `ctx.width - 2`), the failure
  mode is a loud `TypeError` (`unsupported operand type(s) for -: 'NoneType' and 'int'`) the
  first time this code path runs with `ctx.width is None`, not a silent formatting difference.
  That self-diagnosing failure mode is a low-value target for a dedicated regression test: any
  exploratory or CI run that exercises a plain-stream usage hint with an unset width surfaces it
  immediately as a hard crash, and `_CliFormatter` (the far more common width=None caller) is
  already covered by `TestHelpWidthOffATerminal` in `test/test_app.py:1695-1740`.
- **Discriminating power:** not determined — I did not trace whether any existing `test_app.py`
  or `test/test_string.py` scenario currently drives `ctx.width` to `None` at the specific point
  `_ShortUsageFormatter` reads it (it depends on whether the containing `_CliFormatter` has
  already clamped `ctx.width` to a concrete int by the time this nested formatter runs, which
  requires tracing option-help rendering order I did not fully verify).
  Unverified: could not inspect the full call sequence from `_CliFormatter.__init__` through to
  `_ShortUsageFormatter.format` reading `ctx.width`, because it depends on live formatting order
  across multiple option-rendering paths in `yuio/cli.py` that were not traced line-by-line in
  this review.

## Coverage Estimate

After T1-T4 are added, the wiring boundaries this branch introduces (`App.run` → `yuio.io.setup`,
the CI gate on palette queries, `yuio.dbg`'s nested error isolation, and the `_same_setting`
type-discrimination) all have at least one test with real discriminating power. T5 closes the
last gap in the newly-public `query_terminal_palette`'s success path, though it's lower priority
since the parsing logic it targets predates this branch.

Remaining consciously-deferred items (S1, S2) are narrow, fail-loud code paths whose default
call patterns are already protected indirectly by the breadth of existing widget/CLI tests;
they're deferred rather than dropped, with the trigger noted for each. No behavior in the
explicitly-named focus areas (`Term`/`InteractiveTerm` split, `_resolve_term_support`, the
`_IoState` lifecycle, `Theme.copy`/`for_term`, `_prescan`, `width=None` handling) was found
entirely untested; every finding above is a partially-tested boundary condition, not a missing
happy path.
