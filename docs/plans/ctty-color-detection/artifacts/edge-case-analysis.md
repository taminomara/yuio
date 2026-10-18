# Edge Case Analysis: ctty colour detection (yuio/term.py, yuio/io.py, a8f5b62..HEAD)

## Scope

`git diff a8f5b62 HEAD -- yuio/term.py yuio/io.py` on feat/term-theme-policy-split. Callers read as evidence: yuio/widget.py:1146, yuio/dbg.py:338, test/test_term.py. Windows branches read only; not run.

## Summary

The colour table, the None/True/False/level handling, `_is_ctty` on POSIX, `get_tty`/`_find_tty` with no controlling terminal, `get_tty_size`, and the `yuio.io` pass-through are correct on inspection and well pinned by test/test_term.py. The residual risk is in the Windows branches, which no local test exercises, and in two small behaviour changes.

| Priority | Count |
|----------|-------|
| Critical | 0     |
| High     | 0     |
| Medium   | 1     |
| Low      | 2     |

Full analysis written to: /home/tami/p/yuio/docs/plans/ctty-color-detection/artifacts/edge-case-analysis.md

## Input Source Map

| Input | Origin | Type | Validated? |
|-------|--------|------|------------|
| `color_support` (get_term_from_stream) | caller; `setup(color=)` from `App._prescan` flag, default None | `ColorSupport \| bool \| None` | Identity checks for None/True/False; anything else goes to `ColorSupport(...)`, which raises ValueError for junk (after the VT side effect) |
| `NO_COLOR`, `FORCE_NO_COLOR`, `FORCE_COLOR` | environment | presence only | Value ignored (pre-existing) |
| `YUIO_FORCE_FULL_TERM_SUPPORT` | environment (docs tapes) | flag | `_env_flag_is_set` |
| `ostream` fd | `orig_stderr()`/`orig_stdout()`, `/dev/tty`, user streams | TextIO | `_is_ctty` swallows every exception |
| `COLUMNS`, `LINES` | environment | int | try/int, `<=0` falls through |
| `istream` fd (Windows raw mode, key read) | `sys.stdin` or `get_tty()` stream | TextIO | None |

## Findings

**EC1: Windows VT enable overwrites the console mode and now runs per call, including for pinned-NONE streams and every prompt**
- **Priority:** Medium
- **Dimension:** State dependency / Integration boundary
- **Input:** `ostream` that is a Windows console
- **Scenario:** `get_term_from_stream` calls `_enable_vt_processing(ostream)` whenever `is_ctty` holds (term.py:613), whatever `color_support` is: `MessageChannel.from_stream(sys.stderr)` with the default NONE, `color=False`, or `NO_COLOR`. `_prompt_channel` (io.py:1770) calls `get_tty(...)` on each question, so the mode is re-set on each prompt. `_enable_vt_processing` (term.py:1189-1208) calls `SetConsoleMode` with exactly three flags rather than OR-ing them into the current mode. The old code did this once per process, on the TTY stream. A caller who set other output flags (for example `DISABLE_NEWLINE_AUTO_RETURN`) loses them. A console where the call fails (pre-14931 Windows 10 or a restricted host) is handled by returning False.
- **Code location:** `yuio/term.py:613`, `yuio/term.py:1189`, `yuio/io.py:1770`
- **Current handling:** Documented in the docstring ("On Windows, VT processing is enabled for a console stream"). Failures return False. No Windows test runs locally.
- **Expected behavior:** Read the current mode with `GetConsoleMode`, OR in the flags, and skip the write if they are already set. Or enable VT only when the resulting level is at least ANSI.
- **Risk:** Silent console-mode change on a stream the caller asked to keep plain. Worst case is cosmetic.
- Unverified: could not run the Windows branches, because the sandbox is Linux and CI covers them.

**EC2: Windows raw mode and key reads now take the handle from whatever `istream` they are given**
- **Priority:** Low
- **Dimension:** Integration boundary
- **Input:** `istream` passed to `_enter_raw_mode` and `_read_keycode`
- **Scenario:** Both functions call `msvcrt.get_osfhandle(istream.fileno())` (term.py:1134-1142 and 1158-1162). Before, they used the cached handle of CONIN$ and raised a clear RuntimeError when there was none. An `istream` with no real fd (a replaced `sys.stdin`, `ClosedIO`) now raises ValueError or OSError from `fileno()`. `_enter_raw_mode` raises before `try/finally`, so nothing is left in raw mode. Callers gate on `can_run_widgets`/`is_tty`, so the case needs a stream that is tty-reporting but has a bad fd.
- **Code location:** `yuio/term.py:1134`, `yuio/term.py:1158`
- **Current handling:** None beyond the callers' gating.
- **Expected behavior:** Same exception family for "no usable console input"; one test with a non-console `istream`.
- **Risk:** A different exception type on a path that is already gated.
- Unverified: could not run the Windows branches, because the sandbox is Linux and CI covers them.

**EC3: `COLUMNS` and `LINES` are no longer honoured for a terminal that is not the controlling one**
- **Priority:** Low
- **Dimension:** Boundary values / behaviour change
- **Input:** `stream` given to `get_tty_size`
- **Scenario:** `get_tty_size` (term.py:419) applies the variables only if `_is_ctty(stream)`. The real caller `MessageChannel._default_width` (io.py:3099) passes `term.ostream` only when `ostream_is_tty`. So a tty that is not our ctty (stderr redirected to another pts, a pty fixture, a `setsid` program) now gets the measured size or the (80, 24) fallback where it used to get `COLUMNS`. A pipe was never measured there.
- **Code location:** `yuio/term.py:419`, `yuio/io.py:3099`
- **Current handling:** Deliberate (plan D10) and tested (test_term.py:1109-1130, `test_columns_and_lines_apply_only_to_the_controlling_terminal`).
- **Expected behavior:** As is; mention in the migration notes.
- **Risk:** Wrapping width differs in rare setups.

## Coverage Summary

- Total: 3 (Medium 1, Low 2).
- Already tested: the colour table for None/True/False/level/not-passed on ctty, other tty and pipe (test_term.py:506-590), the NO_COLOR/FORCE_COLOR rows, POSIX `_is_ctty` for the real terminal, `/dev/tty`, a foreign pty, a pipe, a file, `StringIO`, an odd stream and `/dev/null` (test_term.py:872-939), `get_tty_size` ctty gating, and `_same_setting` for bool versus IntEnum (io.py:805).
- Handled in code and untested locally: the Windows `_is_ctty`, `_enable_vt_processing(ostream)` and per-handle raw mode.
- No handling and no test: the Windows mode overwrite (EC1) and the Windows `fileno()` failure (EC2).
- Dimensions skipped: serialization round-trips and Unicode normalization (nothing in the diff touches them); cross-process races (the module state is guarded by the `_TTY_SETUP_PERFORMED` double-check, unchanged).
- Checked and found sound: no-controlling-terminal `_find_tty` (the `OSError` from `/dev/tty` and the `AttributeError` for `_WindowsConsoleIO` are caught, so `get_tty()` returns None and `get_tty_size()` falls to the fallback via the caught AttributeError); the fallback-platform `_enable_vt_processing` that raises is unreachable because `_is_ctty` is False there; `get_color_setting` reads the same `color` that `configure` stores.

## Dropped Edge Cases

- **Tty without a controlling terminal (`setsid`, `start_new_session=True`) gets no colour under None** — deliberate (plan D3), pinned by the table test. Revisit if users report lost colour or prompts under task runners.
  - **Discriminating power:** replacing `_is_ctty` with `isatty` would be caught by test_term.py `test_the_table["other tty"]` rows.
- **`FORCE_COLOR=0` forces colour and an empty `NO_COLOR` disables it** (term.py:621-626) — pre-existing semantics, unchanged by the diff. Revisit if the convention is adopted.
  - **Discriminating power:** none found (no test sets a falsy value).
- **POSIX `tcgetpgrp` succeeding on a pty master fd on Linux** — no yuio caller passes a master. Revisit if a caller does.
  - **Discriminating power:** none found.
- **`GetConsoleWindow` hidden under ConPTY, making `_has_console_window`/`is_foreground` False** — logic unchanged from before. Revisit if Windows Terminal reports non-interactive prompts.
  - **Discriminating power:** none found.
- **`get_color_setting()` creating the io state lazily** — worst case is benign: a later `setup(color=)` goes through `configure`, which rebuilds the terms.
  - **Discriminating power:** none found.
- **Invalid `color_support` value raising ValueError after the Windows VT side effect** — the only real caller (`App._prescan`) produces valid values.
  - **Discriminating power:** none found.
