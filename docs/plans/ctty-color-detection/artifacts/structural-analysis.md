# Structural analysis: yuio/term.py, yuio/io.py, yuio/dbg.py (a8f5b62..HEAD)

All findings are SUGG. Git churn analysis was not run; judgement rests on the diff only.

**S1: io still reaches into three private term names (SUGG)**
- Dimension: Coupling / Boundaries
- File(s): yuio/io.py:1752, 1760, 2112; yuio/widget.py:1501, 5026
- Finding: `yuio.term._may_stop_on(term.ostream)`, `yuio.term._pause()` and `yuio.term._has_console_window()` are called from io. The change adds `_has_console_window` as a new private seam of the same shape as the predicate it just made public (`is_foreground`). On Windows the bodies overlap: `_has_console_window` is `window = _GetConsoleWindow(); return bool(window) and bool(_IsWindowVisible(window))`, and `is_foreground` is `if not window: return False; return bool(_IsWindowVisible(window))`. On POSIX `_has_console_window()` returns `True` while `is_foreground(None)` returns `False`, so the two predicates disagree on the same input.
- Impact: io depends on an unpublished surface of its sibling; the author concern persists for these names. widget.py private uses are a locked premise and not counted.

**S2: Sibling entry points have different defaults for the same parameter (SUGG)**
- Dimension: Abstraction (inconsistent)
- File(s): yuio/term.py (`get_tty`, `get_term_from_stream`, `get_interactive_term_from_streams`), yuio/io.py (`MessageChannel.from_stream`, `get_color_setting`)
- Finding: `get_term_from_stream(..., color_support=ColorSupport.NONE)`, `get_interactive_term_from_streams` and `MessageChannel.from_stream` default to plain, while `get_tty(color_support=None)` (docstring: "The default detects") defaults to detection. All take `ColorSupport | bool | None`. Swapping `get_tty()` for `get_interactive_term_from_streams(...)` silently changes behaviour. `get_color_setting()` returns the raw unresolved setting, so every consumer re-runs resolution itself.
- Impact: the meaning of omitting the argument differs per entry point; callers must read each docstring.

**S3: get_term_from_stream mixes description, environment policy and a side effect (SUGG)**
- Dimension: Boundaries / Abstraction
- File(s): yuio/term.py (`get_term_from_stream`, `_enable_vt_processing`, `_is_ctty`)
- Finding: the function now (a) probes the device (`_is_ctty`, `_ostream_is_tty`), (b) mutates the console via `vt_processing = is_ctty and _enable_vt_processing(ostream)` on every call, (c) reads four env flags, and (d) carries the demo-recording `YUIO_FORCE_FULL_TERM_SUPPORT` early return in the public path. The removed `_resolve_term_capabilities`/`_TermCapabilities` kept policy apart from construction. The env override also moved under `color_support is None`, so an explicit `False` or level no longer honours it (previously unconditional): an implicit coupling between the docs-demo convention and call sites.
- Impact: the public describe function cannot be called without console side effects on Windows; policy is not testable apart from construction.

**S4: Public is_foreground docstring is copied into three platform branches (SUGG)**
- Dimension: Duplication (structural)
- File(s): yuio/term.py (posix branch ~L955, nt branch ~L1100, fallback branch ~L1215)
- Finding: the same docstring, including the Windows-only sentence "`stream` is ignored", appears three times, and the public signature `stream: TextIO | None` exposes a `None` that only internal callers needed.
- Impact: three places to edit when the public contract changes.

**S5: Stream-derived Windows state coexists with global tty state (SUGG)**
- Dimension: Coupling
- File(s): yuio/term.py (`_TTY_OSTREAM`, `_TTY_ISTREAM`, `get_tty_size`, nt `_enter_raw_mode`/`_read_keycode`)
- Finding: nt raw mode and key reads now derive the handle from the `istream` argument (an improvement). `get_tty_size(None)` and `get_tty` still depend on the `_TTY_*` globals, and `get_tty_size` calls `_is_ctty(stream)` (a syscall) each time to decide whether COLUMNS/LINES apply. Two models of "which terminal" remain.
- Impact: low.

## Negative results
- No import cycles: io -> term and dbg -> term only; term does not import io.
- dbg.py change is a minimal, correct adaptation to the removed `get_tty_ostream/istream`.
- `same_device` promotion is a straight move; every io call site was updated and no `_same_device`/`_is_foreground`/`_ostream_is_tty` remain referenced outside term.
- Per-handle Windows console state removes the `_ISTREAM_HANDLE` and `_VT_PROCESSING` globals and the `__std*__` copies: net decoupling.

## Structural summary
- Focus area analysed: yuio/term.py, yuio/io.py, yuio/dbg.py; one layer out: yuio/widget.py private imports and a grep of all `yuio.term._*` users.
- Key concerns: S1 (residual private seam with divergent predicate semantics), S2 (inconsistent defaults across sibling entry points), S3 (policy and side effects inside the public describe function).
- Well-structured: per-handle Windows state; the dbg seam; removal of duplicated std-stream copies.
- Skipped: churn analysis (not run). Windows branches were read statically only.
  Unverified: could not execute the nt branch, because the host is Linux.

## YAGNI
None raised.
