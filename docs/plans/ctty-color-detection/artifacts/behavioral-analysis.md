# Behavioral Analysis: `a8f5b62..HEAD` (yuio/term.py, yuio/io.py)

Produced by the behavioral-analyst agent for the `/code-review` run on branch
`feat/term-theme-policy-split`. All findings are SUGG; none reach WARN or CRIT.
Nothing was run. Windows paths were read only.

## Findings

### B1: `_is_ctty` collapses every failure into "not the controlling terminal", which silently turns colour off

- **Dimension:** Error Propagation
- **File(s):** yuio/term.py (`_is_ctty`, POSIX and Windows branches)
- **Finding:** On POSIX the check is `os.tcgetpgrp(stream.fileno())` inside
  `try ... except Exception: return False`. ENOTTY (a pipe, a file, or a tty that
  is not ours) is the intended "no". The same `False` also covers a closed stream
  (ValueError), a stream with no `fileno` (AttributeError or
  `io.UnsupportedOperation`), and a wrapper that raises for any other reason. The
  Windows version has the same shape. In `get_term_from_stream`, `None` then
  resolves to `ColorSupport.NONE` for any of these. Before the change,
  `_ostream_is_tty` alone enabled env-based colour. `except Exception` does not
  swallow KeyboardInterrupt or SystemExit, which is correct.
- **Impact:** Colour is lost without a diagnostic on a tty that is not the
  controlling terminal. Detection is fail-closed (plain output), so the harm is
  cosmetic. This is documented intent, but it narrows the old behaviour.

### B2: `COLUMNS` and `LINES` are no longer honoured for redirected or non-controlling streams

- **Dimension:** Data Flow
- **File(s):** yuio/term.py (`get_tty_size`); callers yuio/io.py:3099, yuio/widget.py:1146
- **Finding:** The env override now sits under `if stream is not None and _is_ctty(stream)`.
  Before the change, `COLUMNS` applied to any measured stream, so `COLUMNS=200 prog | less`
  used the env width. Now `os.get_terminal_size(fileno)` fails on a pipe and the
  result is `fallback`. `stream=None` with no controlling terminal skips the env
  too and returns the fallback. Every call also costs one extra `tcgetpgrp` syscall.
- **Impact:** Users who set `COLUMNS` to control wrapping of piped output now get 80
  columns. `shutil.get_terminal_size` honours `COLUMNS` for any stream. This is
  intentional under the plan (D10), so it is a contract change rather than a defect.

### B3: Invalid `setup(color=)` values fail inside `configure` after the state is already mutated

- **Dimension:** State Management
- **File(s):** yuio/io.py (`_IoState.configure`), yuio/term.py (`get_term_from_stream`)
- **Finding:** `configure` assigns `self.color = color` before `_make_terms` runs.
  `color` reaches `get_term_from_stream` unresolved and the final branch is
  `ColorSupport(color_support)`, which raises ValueError for a string or an
  out-of-range int. If it raises, `get_color_setting()` returns the bad value
  while the terms, channels, policy and palette still reflect the previous one.
  For a first `setup`, `from_std_streams` raises before `_STATE` is assigned, so
  that path is clean.
- **Impact:** A reconfigure with a bad value leaves `yuio.io` half-updated. The
  trigger is a programmer error.

### B4: Windows console output mode is rewritten on every term construction

- **Dimension:** State Management
- **File(s):** yuio/term.py (`_enable_vt_processing`, `get_term_from_stream`)
- **Finding:** The `_VT_PROCESSING_PERFORMED` cache is gone. `get_term_from_stream`
  runs `vt_processing = is_ctty and _enable_vt_processing(ostream)` on every call,
  even with `color_support=False` or the default. On Windows that runs
  `_SetConsoleMode(handle, PROCESSED_OUTPUT | WRAP_AT_EOL_OUTPUT | VIRTUAL_TERMINAL_PROCESSING)`,
  writing the whole flag set without reading the current mode first (already the
  case before). Constructions repeat on each `setup(color=)` change and on each
  `ask()` under `--interactive`. Other flags set by the host are reset each time.
- **Impact:** Repeated mode clobbering of the output handle. Previously once per
  process. Limited to exotic console flags. Windows path unverified locally.

### B5: Windows raw mode and key reads now require the caller's `istream` to be a console handle

- **Dimension:** Integration Boundaries
- **File(s):** yuio/term.py (`_enter_raw_mode` on nt, `_read_keycode`)
- **Finding:** These used to use a cached `CONIN$` handle; they now derive the
  handle from the `istream` passed. A redirected `sys.stdin`, a pipe, or `ClosedIO`
  makes `fileno()` or `GetConsoleMode` fail with OSError or WinError. The old code
  raised `RuntimeError("can't enter raw mode: no controlling terminal input")`
  only when there was no `CONIN$`. Safety depends on callers gating on
  `can_run_widgets` or `istream_is_tty`. Pre-existing: `raise ctypes.WinError()`
  inside `finally` replaces any in-flight exception.
- **Impact:** A Windows widget path with a non-console `istream` fails with a
  different error where it used to use `CONIN$`. Windows path unverified locally.

### B6: `get_color_setting()` conflates "never set" with "set to None", and calling it creates the global I/O state

- **Dimension:** State Management
- **File(s):** yuio/io.py (`get_color_setting`)
- **Finding:** `return _state().color`. `_state()` builds the whole `_IoState` on
  first use: loads the theme, constructs both terms (VT side effect on Windows)
  and captures `orig_stderr()`/`orig_stdout()`. A library calling it before the
  app's `setup(...)` freezes the streams captured at that moment. `None` means
  both "detect" and "setup never called"; callers that pass the result on get
  detection in both cases, which is intended.
- **Impact:** A getter with initialisation side effects and ordering sensitivity.
  The effect is small.

### B7: `get_tty()` defaults to detecting colour, and a `None` result has no standard-stream fallback

- **Dimension:** Data Flow
- **File(s):** yuio/term.py (`get_tty`, `_find_tty`, `_prepare_tty`), yuio/io.py (`_prompt_channel`), yuio/dbg.py:338
- **Finding:** `get_tty(*, color_support=None)` while the two stream constructors
  default to `ColorSupport.NONE`. `_find_tty` ends after the `/dev/tty` or `CONIN$`
  open with no fallback; `_TTY_SETUP_PERFORMED = True` is set even when the open
  failed, so a failure at first use is permanent for the process. Every traced
  caller handles `None`: `_prompt_channel` (falls back to `state.bypass_stderr`),
  `dbg.py` (`repr`), and `get_tty_size(None)` (AttributeError path then fallback).
  `get_tty` returns `None` both when the tty cannot be opened and when its two
  sides are different devices; callers cannot tell the two apart.
- **Impact:** Callers are handled. Residual: asymmetric defaults, a `None` with
  no reason, and a cached negative result for the process lifetime.

### B8: Negative results (checked and found sound)

- `same_device` and the `reaches_the_tasks` rewrite are equivalent to the old logic;
  `same_device(stream, tasks)` implies equal tty-ness. The Windows zero-inode branch
  is preserved. Any exception returns `False`.
- `_console_is_attached` is unchanged on POSIX (`True`) and on Windows
  (`GetConsoleWindow` plus visible).
- The `_IsWindowVisible.restype` fix corrects an earlier typo.
- On the unsupported-platform branch, `_is_ctty` returns `False`, so the
  `raise OSError` in `_enable_vt_processing` is unreachable.
- Removing `__stdin`/`__stdout`/`__stderr` leaves no remaining references.
  `get_tty_ostream`, `get_tty_istream` and `stream_is_unicode` have no remaining
  references in `yuio/` or `docs/source`.
- `YUIO_FORCE_FULL_TERM_SUPPORT` is honoured only for `None`; an explicit
  `--color=false` wins over it, which is deliberate.

## Behavioral Summary

- **Focus area analyzed:** the diffs of yuio/term.py and yuio/io.py in
  `a8f5b62..HEAD`, tracing `setup(color=)` through `_IoState`, `_make_terms`,
  `get_interactive_term_from_streams` and `get_term_from_stream`, plus `get_tty`,
  `_find_tty`, `get_tty_size`, `_is_ctty`, the Windows per-handle code, and the
  callers in io.py, widget.py and dbg.py.
- **Key concerns (all SUGG):** B1, B2, B3, B4.
- **Well-handled areas:** every `get_tty()` caller handles `None`; `same_device`
  is unchanged in behaviour; detection precedence is clear.
- **Skipped dimensions:** none. Windows branches (B4, B5) read only.

## YAGNI

None raised.
