# Concurrency Analysis: `feat/term-theme-policy-split`

## Scope

Branch `feat/term-theme-policy-split` (repo `/home/taminomara/p/yuio`), diffed against
`main` (`git diff main...HEAD`, 51 files, 9758 lines). Focus area requested by the caller:
`yuio/io.py`, `yuio/term.py`, `yuio/theme.py`, `yuio/widget.py`, as they stand on the
branch, read together with the branch diff for these four files
(`yuio/io.py`: 1828 diff lines; `yuio/term.py`: 658; `yuio/theme.py`: 332;
`yuio/widget.py`: 85) and the corresponding test diffs (`test/test_io.py`,
`test/test_term.py`, `test/test_theme.py`).

## Initial detection

Concurrency patterns are present and central to this change:

- `yuio/io.py` — a process-wide `threading.RLock` (`_IO_LOCK`), a module-level mutable
  state object (`_STATE: _IoState | None`) built with double-checked locking, a
  background refresh thread (`_Display._bg_update`, `threading.Thread(daemon=True)`), a
  `threading.Condition` for shutdown signalling, per-channel `threading.RLock` write
  locks, and a `contextvars.ContextVar` (`_CURRENT_TASK`, untouched by this diff) that
  cooperates with `asyncio`.
- `yuio/term.py` — a module-level `threading.RLock` (`_LOCK`) guarding one-time tty/VT
  setup, and a newly public, explicitly uncached terminal-interrogation function
  (`query_terminal_palette`) that manipulates raw terminal mode.
- `yuio/theme.py` — a new `Theme.copy()`/`Theme.for_term()` pair designed to be called
  repeatedly, at runtime, on a single long-lived shared `Theme` instance, from whichever
  thread first touches a destination.
- `yuio/widget.py` — no new concurrency primitives; the diff here is a type rename
  (`Term` → `InteractiveTerm` in `Widget.run`'s signature and doctests) and a
  `width=yuio.MISSING` sentinel change. No finding raised for this file.

Full analysis follows.

## Findings

### C1: `_IoState._palette()` logs while holding `_IO_LOCK`, inverting lock order against `logging.Handler.lock`

- **Dimension:** Deadlock
- **Severity:** Medium (full process hang if triggered; gated behind a non-default
  configuration, so not default-path reachable)
- **File(s):** `yuio/io.py` (`_IoState._palette`, lines 609–640; `Handler.emit`, lines
  ~4992–4996); `yuio/__init__.py` (`_logger`, `enable_internal_logging`, lines 211–283)
- **Finding:** `_IoState._palette()` holds `_IO_LOCK` for its *entire* body, including the
  error-logging call:

  ```python
  def _palette(self) -> yuio.term.TerminalPalette | None:
      with _IO_LOCK:
          if not self._palette_known:
              ...
              if error is not None:
                  try:
                      yuio._logger.warning(
                          "terminal palette query error", exc_info=error
                      )
                  except Exception:
                      # A failed warning must not raise.
                      pass
          return self._palette_value
  ```

  `yuio.io.Handler.emit()` is the module's own `logging.Handler` subclass, meant to be
  attached to a user's logger (or to `yuio._logger`/`py.warnings` via
  `yuio.enable_internal_logging(add_handler=True)`, which is also what the `YUIO_DEBUG`
  environment variable triggers at import time). `logging.Handler.handle()` (stdlib)
  acquires the handler's own `self.lock` *before* calling `emit()`:

  ```python
  def emit(self, record: LogRecord):
      channel = _stderr_channel()
      msg = yuio.string.ColorizedString(self.format(record).rstrip() + "\n")
      channel._print(msg, channel.make_repr_context())
  ```

  `channel._print(...)` (for the default `stderr`/`stdout` channels, a `_DisplayChannel`)
  reaches `_display().print(...)`, which acquires `_IO_LOCK`. So the *normal* logging path
  establishes the order `Handler.lock → _IO_LOCK`. `_palette()`'s error path establishes
  the opposite order, `_IO_LOCK → Handler.lock` (through `yuio._logger.warning(...)`), the
  moment a `yuio.io.Handler` instance is attached to `yuio._logger` (or `py.warnings`).
  Two threads that take these two paths concurrently — one already inside
  `logging.Handler.handle()` for an unrelated log record, one inside a
  `setup()`/first-use call whose palette query raised — deadlock: each holds the lock the
  other needs.

  This is a regression, not a novel category of bug: the function `_palette()` replaces,
  `yuio.term._prepare_terminal_theme()`, deliberately logged *after* releasing its lock,
  with a comment explaining exactly this hazard (pre-diff `yuio/term.py`):
  `# Logging may re-enter this function, so log with _LOCK released.` The refactor carried
  the query and the error handling into `_IoState._palette()` but dropped that ordering.
  (The file also has one pre-existing instance of the same anti-pattern —
  `_Display._resume()`'s `yuio._logger.warning("unequal number of suspends and resumes")`,
  called from `resume()` under `_IO_LOCK` — untouched by this diff, so not itself a new
  finding, but it confirms the hazard is real in this codebase and that this diff adds a
  second, more easily triggered instance of it: a failing palette query is far likelier to
  fire during normal use than a suspend/resume imbalance.)
- **Impact:** With a `yuio.io.Handler` attached to `yuio._logger`/`py.warnings` (i.e.
  `YUIO_DEBUG` set, or `yuio.enable_internal_logging(add_handler=True)` called — both
  documented, supported configurations, and the ones most likely to be active exactly when
  someone is debugging a flaky terminal), a terminal-palette query that raises (e.g. a
  `termios` error, an interrupted read) while another thread is concurrently logging
  through the same handler deadlocks both threads. The process hangs completely and needs
  an external kill; this is worse than "an operator sees an error and retries."
  Unverified: could not reproduce this interleaving with a live two-thread run, because
  the task instructions asked not to run tests; the lock-order argument is based on static
  reading of `logging.Handler.handle`/`emit` in the stdlib and of the code quoted above.

### C2: `query_terminal_palette` is public, uncached, and unlocked — concurrent callers race on the same raw terminal

- **Dimension:** Resource Contention
- **Severity:** Medium (transient garbled terminal state / wrong colors baked into the
  process-lifetime theme; recoverable, not data loss)
- **File(s):** `yuio/term.py` (`query_terminal_palette`, `_query_term`, `_query_standard_colors`,
  `_enter_raw_mode`, lines 721–745, 786–921); `yuio/io.py` (`_IoState._palette`, lines
  609–640)
- **Finding:** Before this diff, all terminal interrogation went through one path,
  `yuio.term._prepare_terminal_theme()`, memoized behind `_TERMINAL_THEME_PERFORMED` and
  serialized by `yuio.term._LOCK`:

  ```python
  def _prepare_terminal_theme() -> None:
      ...
      if not _TERMINAL_THEME_PERFORMED:
          error: Exception | None = None
          with _LOCK:
              if not _TERMINAL_THEME_PERFORMED:
                  try:
                      _TERMINAL_THEME = _interrogate_terminal()
                  ...
  ```

  The new `query_terminal_palette` is public (`yuio/term.py:48` docs, `__all__`), performs
  the identical raw-mode OSC exchange, but is explicitly uncached and takes no lock at all:

  ```python
  def query_terminal_palette(term: InteractiveTerm, /) -> TerminalPalette | None:
      """
      ...
      This writes escape sequences to the terminal and waits for the reply, so
      ask once and keep the answer; :mod:`yuio.io` does this for the terminal
      it prints to. Nothing is cached here, and errors propagate.
      """
      ...
      return _query_standard_colors(term.ostream, term.istream)
  ```

  `_query_term` (unchanged by this diff) writes `\x1b[2h` to lock the keyboard, enters raw
  mode via `_enter_raw_mode` (which saves/restores `termios` state — POSIX — with no
  locking of its own), writes the OSC query, reads the reply with a 0.25 s per-read
  timeout, and finally writes `\x1b[2i` to unlock the keyboard. None of this is guarded by
  any lock in the new code.

  `yuio.io`'s own use of this function (`_IoState._palette()`) *is* serialized, because it
  runs under `_IO_LOCK` and `_STATE` is a single global — but the branch's own design
  documents (`docs/plans/term-theme-policy-split/artifacts/change-decision-log.md`, D-3)
  explicitly recommend calling `query_terminal_palette` directly for any destination other
  than the two default channels: `theme=my_theme.for_term(term, yuio.term.query_terminal_palette(term))`.
  If that destination's terminal is the same physical tty as `yuio.io`'s controlling
  terminal (a realistic case — e.g. a channel built over `yuio.term.get_tty()` for a
  secondary UI), and this call runs concurrently with `yuio.io`'s own automatic
  adaptation (first use of `stderr`/`stdout`, or a `setup(color=...)` call, both of which
  can happen on a different thread), two independent, unlocked raw-mode sequences race on
  the same file descriptor.
- **Impact:** Interleaved writes/reads on the same tty can corrupt both queries' replies:
  `_query_standard_colors`'s regex matching can fail (silently returning `None`, losing
  the palette for one or both callers) or, worse, match truncated/concatenated escape
  data that happens to parse as a *plausible but wrong* color, which then gets baked into
  the adapted theme (`DefaultTheme.for_term`) for the rest of the process's life. The
  `\x1b[2h`/`\x1b[2i` keyboard-lock pair can also interleave so that one query's "unlock"
  fires while the other is still mid-query, or the net effect leaves the keyboard locked
  after both finish — visible as the user's terminal becoming unresponsive to input until
  they reset it. This is a direct behavioral regression from the pre-diff code, which
  serialized every interrogation through one lock and one memo regardless of caller.
  Unverified: could not exercise a live concurrent query against a real or pseudo tty,
  because the task instructions asked not to run tests; this is a static read of the
  locking (or its absence) in `yuio/term.py`.

### C3: `Theme.__expected_source` races across concurrent `for_term()` calls on the same shared theme instance

- **Dimension:** Race Conditions
- **Severity:** Medium (silently wrong color-override attribution, or a spurious
  `TypeError` surfacing from correctly written user theme code; recoverable by retry, not
  data loss)
- **File(s):** `yuio/theme.py` (`_ThemeMeta.__new__`'s `for_term` wrapper, lines
  ~752–767 as diffed; `Theme.__expected_source`, `Theme._set_color_if_not_overridden`,
  `_ImmutableDict._set_if_not_overridden`, lines 882–948, 1042–1064, 618–632)
- **Finding:** `_ThemeMeta` wraps every subclass's `for_term` so that color/decoration
  mutators inside it record "which class is currently adapting":

  ```python
  if for_term := cls.__dict__.get("for_term", None):
      @functools.wraps(for_term)
      def _wrapped_for_term(self, *args, **kwargs):
          prev_expected_source = self._Theme__expected_source
          self._Theme__expected_source = cls
          try:
              result = for_term(self, *args, **kwargs)
          finally:
              self._Theme__expected_source = prev_expected_source
          result._Theme__expected_source = prev_expected_source
          return result
      setattr(cls, "for_term", _wrapped_for_term)
  ```

  This save/mutate/restore happens on `self` — a plain instance attribute, not
  thread-local, not lock-protected. The equivalent wrapper already existed for `__init__`
  before this diff, but `__init__` runs exactly once per object, during construction, so
  two threads calling it concurrently on the *same* not-yet-published instance was never a
  realistic scenario. `for_term()` is different by design: it is meant to be called
  repeatedly, throughout the process's life, on one shared, long-lived `Theme` instance —
  `yuio.io._IoState.theme` is exactly that instance, and it is the same object the caller
  passed to `setup(theme=...)` and may still hold a reference to. `yuio.io._adapt_themes()`
  calls `self.theme.for_term(...)` under `_IO_LOCK`, but nothing stops user code from
  calling `.for_term()` on that same object directly and concurrently — which is the
  documented pattern for adapting a theme to a custom destination (see C2's citation of
  `change-decision-log.md` D-3).

  If thread A (`yuio.io`'s internal push) and thread B (a user's own `for_term()` call
  on a custom destination) both call `state.theme.for_term(...)` at the same time, their
  save/restore sequences interleave on the same `__expected_source` slot. Thread A can
  observe thread B's class (or `None`, if B's own `finally` fires mid-A) while running its
  own `for_term` body, before it calls `theme._set_color_if_not_overridden(...)`:

  ```python
  def _set_color_if_not_overridden(self, path, color, /):
      ...
      proxy._set_if_not_overridden(path, color, self.__expected_source)
      ...

  def _set_if_not_overridden(self, key, value, source):
      if source is None:
          raise TypeError(
              f"Theme._set_{self.__attr}_if_not_overridden can't be called "
              "outside of __init__ or for_term"
          )
      prev_source = self.__sources.get(key)
      if prev_source is None or issubclass(source, prev_source):
          self._set(key, value, source)
  ```
- **Impact:** Two observable failure modes, both purely from the race, not from any bug in
  the theme author's code: (1) `source` resolves to the *wrong* class, so
  `issubclass(source, prev_source)` makes the wrong override decision — a color set by a
  subclass can be silently clobbered by a base class's default, or vice versa, and the
  wrong colors persist in the adapted theme for as long as it's in use; (2)
  `__expected_source` is transiently `None` (another thread's `finally` firing at the
  wrong moment), which raises `TypeError` out of `_set_color_if_not_overridden` — and per
  this branch's own decision (D-28, `for_term` exceptions are never caught anywhere) that
  `TypeError` propagates all the way out of `setup()` or the first `yuio.io.info()`/etc.
  call, crashing the caller with no indication it's a threading artifact. Neither
  `test/test_theme.py` nor `test/test_io.py`'s two-thread test
  (`test_two_threads_touching_the_channels_both_see_adapted_themes`) exercises this path:
  that test drives both threads through `yuio.io.stderr`/`stdout`, which only ever call
  `for_term()` once, from inside `_adapt_themes()` under `_IO_LOCK`; it does not cover a
  second, independent `for_term()` caller racing the push on the same theme object.
  Unverified: could not run a live two-thread reproduction, because the task instructions
  asked not to run tests; this is a static trace of the wrapper and the mutator it guards.

### C4: A channel's `.term`/`.theme` pair can be read torn across a `setup()` re-adaptation

- **Dimension:** Race Conditions
- **Severity:** Low (one message briefly rendered with a mismatched terminal/theme pair;
  self-corrects on the next call)
- **File(s):** `yuio/io.py` (`_IoState._adapt_themes`, lines 642–669;
  `MessageChannelBase.term`/`.theme`, lines 2623–2658; `MessageChannel.make_repr_context`,
  lines 3211–3223)
- **Finding:** `_adapt_themes()` retargets the default channels with two separate,
  unsynchronized-from-the-reader's-perspective attribute writes per channel:

  ```python
  for channel in (self.stderr_channel, self.bypass_stderr):
      channel.term = self.stderr_term
      channel._theme = stderr_theme
  ```

  `_stderr_channel()`/`_stdout_channel()` (and the module-level `yuio.io.stderr`/`stdout`
  accessors) call `state._adapt_themes()` *before* returning the channel, so a caller that
  always re-fetches through those accessors sees a consistent pair (this is exactly what
  the existing two-thread test in `test/test_io.py` verifies). But `MessageChannelBase.term`
  is a plain, publicly documented, assignable attribute (`"Assign to it to re-target a
  channel..."`), and `.theme` is a property backed by the equally plain `_theme` attribute;
  code that holds a channel reference across time — e.g. `channel = yuio.io.stderr` cached
  once, then used later, or `_LogTaskChannel.__init__`'s `self._channel = _stderr_channel()`
  captured once and read repeatedly via `make_repr_context()` — reads `self.term` and
  `self.theme` as two independent, lock-free reads. If a `setup(color=...)` call on another
  thread interleaves between them, the reader can observe the *new* terminal paired with
  the *old* theme, or vice versa. Before this diff, a channel's `term` never changed after
  construction (only the single process-wide theme did), so this specific mismatch
  (wrong-terminal-with-theme, not just wrong-theme) was not reachable; now `_adapt_themes()`
  mutates both `term` and `theme` on the shared default channel objects.
- **Impact:** A message can be colorized for the *previous* terminal's capabilities while
  measured/wrapped for the *new* one's width (or the reverse) — a cosmetic rendering
  glitch limited to the message(s) formatted during the race window. This is partially
  disclosed by `setup()`'s own docstring warning ("can pair the new terminal with the
  previous theme"), which was carried forward from the pre-diff code, but that warning
  predates `.term` becoming part of what can be paired wrongly, so it understates the new
  surface.

### C5: `_Display.stop()` restores streams before taking `_IO_LOCK`, opening a re-wrap window

- **Dimension:** Resource Contention
- **Severity:** Low (cosmetic: streams stay wrapped by a display whose refresh has ended;
  writes through them still work correctly)
- **File(s):** `yuio/io.py` (`_Display.stop`, lines 5181–5212; `_Display.wrap_streams`,
  lines 5071–5104)
- **Finding:** `stop()` now calls `self.restore_streams()` (which takes and releases
  `_IO_LOCK` on its own) *before* acquiring `_IO_LOCK` for the rest of its body:

  ```python
  def stop(self):
      if self._stop:
          return
      self.restore_streams()
      with _IO_LOCK:
          if self._stop:
              return
          ...
          self._stop = True
          ...
  ```

  Between `restore_streams()` releasing the lock and `stop()` re-acquiring it to set
  `self._stop = True`, another thread can call `yuio.io.wrap_streams()` (or `setup(wrap_stdio=True)`),
  which re-wraps `sys.stdout`/`sys.stderr` through this same (about-to-stop) `_Display`.
  `stop()` does not re-check `streams_wrapped` after taking the lock, so it proceeds to
  flush suspended lines and join the background thread while the streams remain wrapped.
- **Impact:** After `stop()` returns (typically from `atexit`, at interpreter shutdown, or
  after an explicit call), `sys.stdout`/`sys.stderr` can still be `_YuioOutputWrapper`
  instances pointing at a `_Display` whose background refresh thread has exited. Writes
  through them still work (`_Display.print`/`_emit_lines` don't gate on `_stop`), so this
  is not data loss, but it is a real, diff-introduced ordering change (the old code path
  registered plain `restore_streams` with `atexit`, decoupled from `stop()`'s lock-held
  section; the new code folds restoration into `stop()` but does so partly outside the
  lock that makes the rest of `stop()` atomic). Reaching this requires a `wrap_streams()`
  call racing process shutdown, which is an unusual but not impossible pattern (e.g. an
  atexit handler registered after Yuio's own that re-enables wrapping).

## Verified negative results

- **Task lock and IO lock are the same lock.** `TaskBase._lock` is a property that returns
  `_IO_LOCK` directly (`yuio/io.py:3627`). There is exactly one process-wide lock guarding
  state, channels, the display and the task tree, so the classic "lock A then lock B
  elsewhere in the opposite order" hazard does not arise between tasks and the rest of
  `yuio.io` — every acquisition site takes the same `RLock`, and `RLock` reentrancy covers
  same-thread nesting (e.g. `_display()` calling `_state()._adapt_themes()` under the lock
  it already holds).
- **The first-adaptation race is correctly handled and tested.** `_adapt_themes()` guards
  the push with `_IO_LOCK` and a `_themes_adapted` flag; two threads racing to touch
  `yuio.io.stderr`/`stdout` for the first time both block on the lock and both observe the
  fully-adapted theme, never a half-pushed one. This is exercised by
  `test/test_io.py::TestStdoutStderrChannels::test_two_threads_touching_the_channels_both_see_adapted_themes`
  and by `test_concurrent_setups_build_once_and_lose_no_ones_theme` for the very first
  `_build_state()` race (double-checked locking, only one `_IoState` gets built, the
  "assigned last" publish pattern is intact).
- **A failing `for_term` doesn't leave channels half-updated.** `_adapt_themes()` computes
  both `stderr_theme` and `stdout_theme` before touching any channel; if either `for_term`
  call raises, none of the four channels are retargeted and `_themes_adapted` is reset so
  the next call retries from scratch. The update is all-or-nothing as a group, even though
  (per C4) it is not atomic with respect to lock-free readers.
- **The shared color-cache/color-tree aliasing in `Theme.copy()` is a known, deferred
  design tradeoff, not re-reported here.** `copy()` deliberately shares `__color_cache`
  and the cached `__color_tree` between a theme and its copy until either side calls a
  mutator (which replaces the reference rather than clearing in place). Under concurrent
  use, this can let one theme's in-flight recursion-sentinel (`self.__color_cache[path] =
  None`) be observed by a different, logically-unrelated copy evaluating the same color
  path, producing a spurious `RecursiveThemeWarning` and a blank color. This matches the
  branch context's own description of an already-deferred item ("a recursion sentinel in
  the shared colour cache, pre-existing wart"), so it is not raised as a new finding here.
  Plain-dict `.get`/`__setitem__`/`.copy()` operations on the shared cache are individually
  GIL-atomic, so this manifests as wrong-but-harmless output, not a crash or corrupted dict
  state.
- **No async/await, `Promise`-style, or `asyncio.gather`-style fan-out changes are in this
  diff.** `_CURRENT_TASK` (a `contextvars.ContextVar`) and `async_wait`/`_async_iter_time`
  are untouched by the branch; the Async Error Handling dimension has no findings because
  there is nothing new to evaluate — the only asynchronous-adjacent code in the focus area
  (widget rendering, task display) is driven by a background thread and synchronous
  callers, unchanged in shape by this diff.
- **`yuio/widget.py` has no concurrency-relevant changes.** The diff there is limited to
  the `Term` → `InteractiveTerm` type rename in `Widget.run`'s signature/doctests and a
  `width=yuio.MISSING` sentinel default; no new shared state, locking, or threading.

## YAGNI check (two-pass procedure applied to concurrency-relevant additions)

- **`_IoState` as a dataclass replacing several loose globals** — Pass 1 (evidence test):
  the state now carries per-destination terms, a lazily-adapted palette and theme pair,
  and a display, all of which the per-destination theme-adaptation feature directly
  requires; every field is read by `_adapt_themes()`, `_configure()`, or the public
  accessors. Pass 2: no speculative-generality or premature-abstraction pattern matched —
  this is a straightforward consolidation of state that used to be five separate module
  globals (`_OUTPUT`, `_STDERR_CHANNEL`, `_STDOUT_CHANNEL`, `_STREAMS_WRAPPED`,
  `_PROMPT_STATE`) into one object, not new scaffolding. Not flagged.
- **`Theme.copy()`/`for_term()` and the `_ThemeMeta` wrapper extension** — Pass 1: directly
  required to let a theme differ per destination (stderr vs. stdout vs. a user's own
  channel), which is the change's stated purpose. Pass 2: no unused generality found (no
  hook or parameter added "for future use" beyond what `DefaultTheme.for_term` and the
  documented override pattern consume). Not flagged.
- **`query_terminal_palette` made public rather than kept private** — this is a scope/API
  decision, not a speculative-generality one; the branch's own decision log (D-3) records
  the operator overriding a reviewer's "keep it private" recommendation. No evidence-test
  failure (there is a real, documented consumer pattern for it), so not a YAGNI finding —
  but see C2, which is a concurrency-safety gap this same decision opened up, not a YAGNI
  issue.
- No new locks, thread pools, queues, or async primitives were added beyond what the
  per-destination adaptation and the pre-existing background-refresh thread already
  needed; no "just in case" concurrency scaffolding was found in the four focus files.

## Concurrency Summary

- **Focus area analyzed:** `yuio/io.py`, `yuio/term.py`, `yuio/theme.py`,
  `yuio/widget.py` on `feat/term-theme-policy-split`, against `main`.
- **Concurrency model:** A single process-wide `threading.RLock` (`yuio.io._IO_LOCK`)
  guards a lazily-built, in-place-mutated state object, four default message channels, a
  background task-refresh thread, and the task tree; a second, narrower lock
  (`yuio.term._LOCK`) guards one-time tty discovery and Windows VT setup. Terminal palette
  interrogation is raw-mode terminal I/O with per-read timeouts. No async/await or
  `asyncio` fan-out is involved in this diff.
- **Key concerns:** (1) C1 — a dropped "log after releasing the lock" safeguard reintroduces
  a lock-order inversion between `_IO_LOCK` and `logging.Handler.lock`, reachable with
  debug logging enabled; (2) C2 — promoting terminal interrogation to a public, uncached,
  unlocked function removes the serialization that previously made concurrent queries to
  the same tty safe; (3) C3 — `for_term()`, unlike the `__init__` wrapper it reuses
  machinery from, is designed for repeated, potentially concurrent calls on one shared
  theme instance, and the instance-attribute-based bookkeeping it relies on isn't
  synchronized for that use.
- **Well-handled areas:** the first-adaptation push (`_adapt_themes()`'s own guard, tested
  with two threads), the task lock/IO lock unification (no lock-ordering surface between
  them because they're the same lock), the all-or-nothing channel update on a failed
  `for_term`, and the double-checked-locking publish of `_STATE` itself.
- **Skipped dimensions:** Async Error Handling has no findings — this diff makes no
  async/await or fan-out changes in the focus area; the dimension was still checked
  (searched for `async`/`await`/`Future`/`gather` across the four diffed files, none
  found) rather than skipped outright.
