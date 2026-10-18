# Test Plan: ctty-based colour detection (a8f5b62..HEAD) in yuio/term.py, yuio/io.py, yuio/dbg.py

## Scope

Diff `a8f5b62..HEAD` on `feat/term-theme-policy-split`, limited to `yuio/term.py`, `yuio/io.py`, `yuio/dbg.py` and their tests (`test/test_term.py`, `test/test_io.py`, `test/test_dbg.py`, `test/conftest.py`, `test/test_conftest.py`). Windows branches were read but not run (Linux host).

## Summary

The change is well covered: the colour table (argument x ctty / other tty / pipe), NO_COLOR / FORCE_COLOR / YUIO_FORCE_FULL_TERM_SUPPORT precedence, `get_color_setting`, `get_tty` without a ctty, `same_device`, and the pty-backed end-to-end probe all have discriminating tests. One real gap remains: `get_tty_size()` with no argument now takes COLUMNS/LINES from the ctty only, and no test drives that path.

| Priority | Count |
|----------|-------|
| High     | 0 |
| Medium   | 1 |
| Low      | 0 |
| Skipped  | 4 |

Full analysis written to: /home/tami/p/yuio/docs/plans/ctty-color-detection/artifacts/test-plan.md

## Coverage Assessment

Tested: `get_term_from_stream` / `get_interactive_term_from_streams` for every `color_support` value (test_term.py `TestColorDetection`, `test_term_detects_only_on_the_controlling_terminal` on a real pty); `is_unicode=` removal; `_is_ctty` (`TestIsCtty`); per-stream VT switching (`TestVtProcessing`); `get_tty` colour and no-ctty result (`TestFindTty`, `TestGetTtyColor`); `same_device` and publicness; `query_terminal_palette` gates; `get_tty_size` with an explicit stream, including the ctty-only rule for an explicit stream; `setup(color=)` passthrough, `get_color_setting`, `MessageChannel.from_stream(color_support=None)` (test_io.py `TestColorSetting`, `TestSetupKnobs`); dbg label rename.
Gap: the no-argument `get_tty_size()` branch (`stream = _TTY_OSTREAM`, then the ctty check).

## Findings

**T1: `get_tty_size()` without an argument honours COLUMNS/LINES for the controlling terminal and ignores them when there is none**
- **Priority:** Medium
- **Test level:** Unit
- **Entry point:** `yuio/term.py:399` (`get_tty_size`, the `stream is None` branch and the `_is_ctty` guard just below it)
- **Gap type:** Partially tested
- **Test approach:**
  - **Behavior:** `get_tty_size()` is the default, public form. It measures the opened controlling terminal, and COLUMNS/LINES override that measurement. With no controlling terminal there is nothing for the variables to describe, so the fallback is returned. This branch changed: before, COLUMNS/LINES applied to everything, and the measured stream fell back to the standard streams.
  - **Stubs:** set `COLUMNS=50`, `LINES=10`. Case A: `_TTY_SETUP_PERFORMED=True`, `_TTY_OSTREAM` a `StringIO` (no fileno), `_is_ctty` patched to True. Case B: same stream, `_is_ctty` patched to False. Case C: `_TTY_OSTREAM=None`. Use the monkeypatch idiom of `TestTtySize.test_columns_and_lines_apply_only_to_the_controlling_terminal`.
  - **Input/Action:** `yuio.term.get_tty_size(fallback=(80, 24))` in each case.
  - **Expected output:** A: `(50, 10)`. B: `(80, 24)`. C: `(80, 24)`.
- **Brittleness assessment:** Asserts public return values only and reuses an existing patching idiom. `_is_ctty` is already patched by neighbouring tests, so no new coupling.
- **Discriminating power:** Mutants: (a) the `stream is None` path skips the `_is_ctty` guard or reads the env vars regardless; (b) it forgets to assign `_TTY_OSTREAM` and measures `None`. Predicted from reading, not run: `test_columns_and_lines_apply_only_to_the_controlling_terminal` always passes an explicit stream, and `test_the_stream_given_is_the_one_measured` sets COLUMNS but only on non-ctty ptys, asserting `(100, 40)`. No existing test fails under (a) in case A or C.

## Deferred / Skipped Tests

**S1: Windows per-handle `_with_raw_mode` / `_read_keycode` / `_enable_vt_processing`**
- **Entry point:** `yuio/term.py` Windows branch (`_with_raw_mode`, `_read_keycode`, `_enable_vt_processing`)
- **Reason:** Windows-only ctypes calls. A local test would mock `_GetConsoleMode`/`_SetConsoleMode` and assert on the mock calls, which is test-the-mock. Trigger: a Windows regression, or a Windows pseudo-console harness in CI. `TestVtProcessing` and the `@pytest.mark.windows` `_is_ctty` test already pin the observable part.
- **Discriminating power:** not determined; the Windows branches cannot be run on this host.

**S2: dbg report prints the `get_tty()` value for "controlling terminal"**
- **Entry point:** `yuio/dbg.py:338`
- **Reason:** Existing assertions check only the label. Pinning the repr is string-coupled to a diagnostic, and a wrong value is not a realistic failure.
- **Discriminating power:** none found for a wrong repr. This is a deliberate skip on brittleness grounds, not a deferral to other coverage.

**S3: `_Display` `reaches_the_tasks` now uses `self._term.ostream_is_tty` instead of the stream's own tty check**
- **Entry point:** `yuio/io.py` (`_Display`, `reaches_the_tasks`)
- **Reason:** The display only exists for a task terminal, whose `ostream_is_tty` is true, and `same_device` already implies the stream is that terminal. The change preserves behaviour, so no mutant is distinguishable. YAGNI: no realistic failure mode.
- **Discriminating power:** none found; old and new conditions are equivalent whenever a display exists.

**S4: direct tests of the real `is_foreground` / POSIX `_has_console_window`**
- **Entry point:** `yuio/term.py` (`is_foreground`, `_has_console_window`)
- **Reason:** Mostly a rename. `TestThePaletteOnARealTerminal` (test_io.py) exercises the real foreground check on a pty, and the other tests patch it deliberately.
- **Discriminating power:** an `is_foreground` that always returns False should fail `test_a_program_on_a_terminal_gets_the_terminals_palette`. Unverified: could not run the pty tests, because this was a read-only analysis, so this is a prediction from reading the assertion.

## Coverage Estimate

After T1, every non-Windows behaviour the diff introduces has at least one discriminating test. Remaining untested items are the Windows-only branches (S1, covered by CI by intent) and the intentionally skipped S2 to S4.
