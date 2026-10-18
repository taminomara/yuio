# Behavioral Analysis — `term-theme-policy-split`

Scope: `yuio/app.py`, `yuio/cli.py`, `yuio/dbg.py`, `yuio/io.py`, `yuio/parse.py`,
`yuio/string.py`, `yuio/term.py`, `yuio/theme.py`, `yuio/widget.py` on
`feat/term-theme-policy-split` vs `main`. Analysis is runtime/behavioral: data flow across
module boundaries, error propagation, state-management hazards, and integration-boundary
assumptions. Severities follow the calibration in the task: default `SUGG`, escalate to
`WARN` only where this change actively introduces/worsens the issue, `WARN`→`CRIT` only for
security/data-loss/data-corruption issues regardless of origin (none found).

No tests were run, per instructions. All findings are from reading the diff and the
resulting source.

---

## Findings

### B1: `--yuio-bug-report--` and `--yuio-custom-completer--` never see `--color`/`--interactive`

- **Dimension:** Data Flow / Integration Boundaries
- **Severity:** WARN
- **File(s):** `yuio/app.py` (`App.run`, `_prescan`), `yuio/dbg.py` (`_terminal`), `yuio/term.py` (`_resolve_term_support`)

**Finding:** `App.run` now short-circuits two flags *before* it ever prescans `args` for
`--color`/`--no-color`/`--interactive`:

```python
if "--yuio-bug-report--" in args:
    from yuio.dbg import print_report
    print_report(settings=self.bug_report, app=self)
    sys.exit(0)

color, interactive = _prescan(args)
yuio.io.setup(
    theme=self.theme, color=color, interactive=interactive, wrap_stdio=True
)
```
(`yuio/app.py`, `App.run`)

`_prescan` is the **only** place in the codebase that still reads `sys.argv`/`args` for
`--color`/`--no-color`/`--interactive`/`--no-interactive` — `yuio.term` no longer does this
at all (`_resolve_term_support` only reads `NO_COLOR`/`FORCE_NO_COLOR`/`FORCE_COLOR` env
vars, never `sys.argv`). Before this change, `yuio.term._detect_explicit_color_settings()`
scanned raw `sys.argv[1:]` itself, lazily, the first time any code touched
`yuio.term`/`yuio.io` — so it didn't matter which code path reached it first; a
`--yuio-bug-report--` invocation still resolved `--color`/`--no-color` correctly. Now that
resolution is exclusively gated behind `_prescan(args)` + `setup(color=..., interactive=...)`,
which `App.run` only calls on the path *after* the bug-report/custom-completer shortcuts.

The effect is directly visible in the diagnostic tool this most matters for. `yuio.dbg._terminal()`
reports the very setting a user would pass `--color`/`--no-color` to debug:

```python
with report_exc(report, "colors"):
    report.items.append(("color setting", repr(state.color)))
    report.items.append(("stderr colors", repr(state.stderr_term.color_support)))
    report.items.append(("stdout colors", repr(state.stdout_term.color_support)))
    report.items.append(("interactive", repr(state.interactive)))
```
(`yuio/dbg.py`, `_terminal`)

`state` here comes from `yuio.io._state()`, which — because `_prescan`/`setup` was never
called on this path — is built with `color=None, interactive=None` (autodetected) instead of
whatever the user typed. Running `myapp --no-color --yuio-bug-report--` will print
`color setting: None` and full autodetected `stderr colors`/`stdout colors`, silently
discarding the flag, whereas the pre-diff bug report's "explicit colors" line correctly
reflected `sys.argv` regardless of code path (it read `yuio.term._EXPLICIT_COLOR_SUPPORT`,
populated by a global, path-independent `sys.argv` scan). `--yuio-custom-completer--` doesn't
print colorized output, so it isn't materially affected, but it shares the same gap.

**Impact:** A bug-report generated alongside `--color`/`--no-color`/`--interactive` — the
exact combination a user would try when debugging a color-detection problem — misreports the
setting that was actually passed on the command line. This is a regression specific to this
refactor (moving argv-reading out of `yuio.term` and into `yuio.app._prescan`, then gating
the latter behind the main run path) rather than a pre-existing gap; the CHANGELOG documents
what the new report shows but not that flags are dropped for this path.

---

### B2: A raising `Theme.for_term` during a `setup(color=...)` reconfigure splits `get_term()` from what the built-in channels actually use

- **Dimension:** Error Propagation / State Management
- **Severity:** WARN
- **File(s):** `yuio/io.py` (`_IoState._adapt_themes`, `_configure`, `get_term`, `_stderr_channel`)

**Finding:** `_configure` eagerly rebinds `state.stderr_term`/`state.stdout_term` to the new
terminals *before* `_adapt_themes()` runs, and there is no rollback if adaptation fails:

```python
if color is not yuio.MISSING and not _same_setting(color, state.color):
    state.color = color
    # Over the streams captured when the state was built, not whatever
    # `sys.stderr` and `sys.stdout` hold now.
    state.stderr_term, state.stdout_term = _make_terms(
        color, state.stderr_term.ostream, state.stdout_term.ostream
    )
    state._themes_adapted = False
    state._palette_known = False
    state._palette_value = None
...
state._adapt_themes()
return state
```

`_adapt_themes()` only writes the new term/theme onto the channels *after* `for_term`
succeeds; on failure it resets the retry flag and re-raises, leaving the channels untouched:

```python
def _adapt_themes(self) -> None:
    with _IO_LOCK:
        if self._themes_adapted:
            return
        self._themes_adapted = True
        try:
            stderr_theme = self.theme.for_term(self.stderr_term, self._palette())
            ...
        except BaseException:
            self._themes_adapted = False
            raise
        for channel in (self.stderr_channel, self.bypass_stderr):
            channel.term = self.stderr_term
            channel._theme = stderr_theme
        ...
```

So immediately after a `setup(color=...)` call whose theme's `for_term` raises (propagation is
"by design" per the intended contract), `state.stderr_term` already points at the *new*
terminal, but `state.stderr_channel.term`/`.theme` — and therefore everything `yuio.io.info()`
et al. actually print with — are still the *old* ones. `get_term()` reads `state.stderr_term`
directly and has no adaptation dependency:

```python
def get_term() -> yuio.term.InteractiveTerm:
    ...
    return _state().stderr_term
```

so `yuio.io.get_term()` reports the attempted new terminal while `yuio.io.get_theme()` /
`yuio.io.info()` either keep using the old terminal/theme (if the caller never retries) or
raise again on every subsequent call (since `_stderr_channel()` re-invokes `_adapt_themes()`,
which retries `for_term` and fails identically for a deterministic bug). `get_term()` is new in
this change (it didn't exist before this branch), so this specific divergence — "the terminal
`get_term()` reports" vs "the terminal/theme the default channels are actually printing
with" — is a hazard this refactor introduces, not a pre-existing one. Widget drivers are
explicitly told to pair the two: `widget.run(yuio.io.get_term(), yuio.io.get_theme())`; code
that catches the `setup()` exception and separately calls `get_term()` (e.g. to build its own
`MessageChannel` over the attempted new terminal) can end up with a terminal that doesn't match
what `stderr`/`stdout` are still using.

**Impact:** Once a custom theme's `for_term` throws, the process's notion of "the current
terminal" (`get_term()`) and "the terminal the default channels print through" can disagree
until adaptation next succeeds. Since propagation-on-failure is an intentional contract, this
isn't a defect in that choice itself, but the *partial* application (term fields updated
eagerly, channel fields updated only on success, no rollback) is a new, user-visible
inconsistency window worth a second look, especially since `yuio.dbg._terminal()` also reads
`state.stderr_term` directly and would report the "new" terminal even while output is still
using the stale one.

---

### B3: Redirected output is no longer wrapped at a fallback width; only `Hr`/help text keep an 80-column floor

- **Dimension:** Data Flow
- **Severity:** SUGG
- **File(s):** `yuio/io.py` (`MessageChannelBase._default_width`), `yuio/string.py` (`ReprContext`, `Hr.__colorized_str__`), `yuio/theme.py` (removal of `fallback_width`)

**Finding:** `Theme.fallback_width` is gone, and `ReprContext.width` can now be `None`, meaning
"don't wrap":

```python
def _default_width(self) -> int | None:
    term = self.term
    if term.ostream_is_tty:
        return yuio.term.get_tty_size(term.ostream, fallback=(80, 24)).columns
    return None
```
(`yuio/io.py`, `MessageChannelBase._default_width`)

Previously, any non-tty destination got `theme.fallback_width` (80 by default) as its width, so
`yuio.io.info("long message...")` redirected to a log file was still wrapped to a readable
column count. Now that destination gets `width=None`, and `ColorizedString.wrap` special-cases
it to mean "no line is ever too long" (`width = sys.maxsize`). Most call sites were updated to
treat `None` correctly (`Indent`, `Wrap`, `_CodeRenderer` all guard on `ctx.width is None`), and
`Hr` explicitly falls back to a informational width of 80 for the ruler itself even though the
context is otherwise unwrapped, and `_CliFormatter`/`_ShortUsageFormatter` (CLI help/usage
text) still explicitly clamp to `min(ctx.width or 80, 80)` — so help text and horizontal rules
keep the old 80-column behavior, but ordinary message text does not.

**Impact:** This is called out as intentional in the branch context ("Width is per
destination: `None` means no wrapping") and in the CHANGELOG, so it's a deliberate,
documented trade-off rather than an oversight — but it does mean log files/pipes fed by
`yuio.io` message functions will now contain long unwrapped lines where they previously had
readable ~80-column paragraphs, while `--help` output piped to a file keeps wrapping. Worth
confirming this asymmetry (help wraps, messages don't) matches intent for any downstream
tooling that parses or displays redirected `yuio.io` output.

---

### B4: A `for_term` override that re-enters `get_theme()` sees different results on first build vs. a later reconfigure

- **Dimension:** State Management
- **Severity:** SUGG
- **File(s):** `yuio/io.py` (`_IoState._adapt_themes`), `yuio/theme.py` (`Theme.for_term`)

**Finding:** `_adapt_themes` sets `_themes_adapted = True` *before* calling `for_term`, and the
built-in channels' `._theme` field is only overwritten *after* `for_term` returns:

```python
def _adapt_themes(self) -> None:
    with _IO_LOCK:
        if self._themes_adapted:
            return
        # Set first, so a `for_term` that reaches `get_theme()` sees the
        # base theme instead of re-entering.
        self._themes_adapted = True
        try:
            stderr_theme = self.theme.for_term(self.stderr_term, self._palette())
            ...
        for channel in (self.stderr_channel, self.bypass_stderr):
            channel.term = self.stderr_term
            channel._theme = stderr_theme
```

If a custom `Theme.for_term` implementation calls `yuio.io.get_theme()` internally (a plausible
thing for a theme author to do, e.g. to read some already-resolved reference color), the
result it gets depends on *when* it's called: on the very first build,
`stderr_channel._theme` is still `None`, so `get_theme()` falls back to `_state().theme` (the
un-adapted base theme); on a later reconfigure (e.g. after `setup(color=...)`),
`stderr_channel._theme` still holds the *previous* successfully-adapted theme, so `get_theme()`
returns that instead. Both are documented as intentional in the branch context, but the
`for_term` docstring itself doesn't mention this reentrancy asymmetry, so a theme author relying
on `get_theme()` from inside `for_term` gets silently different answers across the process's
lifetime with no error or warning.

**Impact:** Low likelihood (requires a theme author to call `get_theme()` from `for_term`,
which is an unusual pattern) but silent: there's no assertion or warning that would surface the
inconsistency to someone who tries it, only a value that quietly differs between the first call
and later ones.

---

### B5: `stdout`'s adapted theme never gets a real palette when stdout and stderr are different devices, even if stdout is itself an interactive terminal

- **Dimension:** Data Flow / Integration Boundaries
- **Severity:** SUGG
- **File(s):** `yuio/io.py` (`_IoState._adapt_themes`, `_IoState._palette`)

**Finding:**

```python
stderr_theme = self.theme.for_term(self.stderr_term, self._palette())
same = yuio.term._same_device(self.stdout_term.ostream, self.stderr_term.ostream)
stdout_theme = (
    stderr_theme
    if same
    else self.theme.for_term(self.stdout_term, None)
)
```

Only the terminal on the *stderr* device is ever OSC-queried for its palette
(`_palette()` is keyed off `self.stderr_term`). When `stdout` points at a different device than
`stderr` (e.g. `prog > out.txt` with stderr still on the tty, or the less common case of stderr
redirected but stdout an interactive terminal), `stdout_theme` is adapted with `palette=None`
unconditionally — `DefaultTheme.for_term` then skips all of the palette-derived colors
(gradients, background-aware low-priority colors) for stdout, even if stdout is itself a fully
capable, foreground, colour-supporting terminal that could have answered the same OSC query.

**Impact:** This is an explicit scope decision (only "the controlling terminal", defined as
whichever device stderr is on, ever gets queried, to avoid double-querying/garbling two TTYs),
not a bug, but it means colour fidelity on `stdout` silently degrades to defaults whenever
stdout and stderr diverge, regardless of stdout's own capabilities. Worth confirming this
matches the intended scope, since it's easy to read `Theme.for_term(self.stdout_term, ...)`
and expect it to reflect stdout's own terminal when stdout is itself interactive.

---

### B6: `atexit`-registered stream restoration is now conditional on the background-update thread starting

- **Dimension:** State Management
- **Severity:** SUGG
- **File(s):** `yuio/io.py` (`_Display.wrap_streams`, `_Display._ensure_bg_updates`, `_Display.stop`)

**Finding:** Previously, `_wrap_streams()` unconditionally registered `atexit.register(restore_streams)`
the moment it wrapped `sys.stdout`/`sys.stderr`. That registration is gone; cleanup now happens
only via `_Display.stop()`, which is only ever `atexit`-registered from inside
`_ensure_bg_updates()`:

```python
def wrap_streams(self):
    if self.streams_wrapped:
        return
    with _IO_LOCK:
        ...
        self.streams_wrapped = True
    # (no atexit registration here)

def _ensure_bg_updates(self):
    ...
    if self._thread is None:
        thread = threading.Thread(target=self._bg_update, ...)
        thread.start()
        self._thread = thread
        atexit.register(self.stop)   # <- the only registration site
```

`setup()` always calls `display.ensure_bg_updates()` right before (conditionally)
`display.wrap_streams()`, so the normal `setup(wrap_stdio=True)` path is unaffected. But the
module-level `yuio.io.wrap_streams()` function itself does not call `ensure_bg_updates()`;
`_ensure_bg_updates()` is otherwise only reached from inside `_emit_lines()`, i.e. once
something is actually printed through the wrapped stream. A program that calls
`yuio.io.wrap_streams()` directly (without `setup()`) and then never prints anything through
`yuio.io` or the wrapped `sys.stdout`/`sys.stderr` for the rest of its life leaves those
streams wrapped with no `atexit` cleanup registered, whereas before this change the wrap alone
was enough to guarantee eventual restoration.

**Impact:** Narrow and low-severity — the process is exiting either way, and
`_YuioOutputWrapper` forwards `flush()`/`close()` to the underlying stream, so interpreter
shutdown still behaves reasonably; the only observable difference is that `sys.stdout`/`sys.stderr`
are left as wrapper objects instead of being swapped back to the originals in this specific
"wrap and never print" combination.

---

### B7: A palette-query failure logged through an installed `Handler` can construct the task display with a stale, pre-adaptation theme before it self-heals

- **Dimension:** State Management / Error Propagation
- **Severity:** SUGG
- **File(s):** `yuio/io.py` (`_display`, `_IoState._adapt_themes`, `_IoState._palette`, `Handler.emit`)

**Finding:** `_display()` explicitly documents that it can be re-entered through a log handler:

```python
def _display() -> _Display:
    with _IO_LOCK:
        state = _state()
        # The push can build a display re-entrantly through a log handler, so
        # the absence check comes after it.
        state._adapt_themes()
        if state.display is None:
            state.display = _Display(state.stderr_term, state.stderr_channel.theme)
        return state.display
```

If `query_terminal_palette` raises inside `_palette()`, the failure is logged via
`yuio._logger.warning(...)`, which — with `yuio.io.Handler` installed (as `App.run` does by
default via `logging.basicConfig(handlers=[yuio.io.Handler()], ...)`) — synchronously calls
`Handler.emit` → `_stderr_channel()._print(...)`. If stderr is the task terminal, that channel
is a `_DisplayChannel`, whose `_print` calls `_display()` again, re-entrantly, from *inside* the
outer `_adapt_themes()` call that triggered the log in the first place — before that outer call
has updated `stderr_channel.term`/`.theme`. On the very first build, the reentrant `_display()`
call can therefore construct the `_Display` using `state.stderr_channel.theme` while that
property is still falling back to the un-adapted base theme (paired with the already-correct
new `state.stderr_term`), and print the warning message itself through that mismatched
pairing. The outer `_adapt_themes()` call reconciles the mismatch immediately afterward via
`self.display.reconfigure(self.stderr_term, stderr_theme)`, so the state converges correctly by
the time `_adapt_themes()` returns — this is self-healing, not a lasting corruption.

**Impact:** Very narrow (requires a palette-query failure, a `Handler` on the root logger, and
stderr being the task terminal, all at once) and self-correcting, but it is a real, reachable
reentrancy path, and the one diagnostic message describing the failure itself can render with a
term/theme pairing that was never actually committed to `state`.

---

## YAGNI Review

Two-pass procedure (evidence test, then anti-pattern match) applied to the notable structural
additions in this diff:

- **`InteractiveTerm` split from `Term`.** Evidence: concrete — `Term` (output-only) is used
  for plain channels/streams that never need input (e.g. `MessageChannel.from_stream`), while
  `InteractiveTerm` is required wherever input is read (widgets, `ask`, `edit`, `shell`).
  Not speculative; both variants are exercised by existing call sites. No finding.
- **`bypass_stderr`/`bypass_stdout` channels and `_bypass_twin`.** Evidence: concrete — these
  back the new `SuspendOutput.stderr`/`.stdout` properties, which replace the removed
  `ignore_suspended=` flag mechanism with an equivalent capability. Not a speculative
  abstraction; it's a like-for-like replacement of an existing feature. No finding.
- **`MessageChannel.from_stream` classmethod.** Evidence: concrete — required once
  `MessageChannelBase.__init__` started rejecting non-`Term` arguments; without it, building a
  channel over a raw stream would have no entry point. No finding.
- **`_PromptIo` dataclass bundling `channel` + `term`.** Evidence: concrete — needed because
  `--interactive` can now move the *input* side to `get_tty()` while the *channel* (prompt/notice
  destination) stays on `stderr`'s bypass channel; a single `MessageChannelBase.term` could not
  represent that split. No finding.
- **`query_terminal_palette` made public and non-caching.** Evidence: concrete — it's the
  natural complement of the new public `Theme.for_term(term, palette)` extension point (the
  docstring example shows overriding `for_term`; a theme wanting to query a *different* terminal
  than the one it was given would need this). No finding.

No YAGNI anti-pattern matches (speculative generality, unused configurability, or premature
abstraction) were found in the reviewed files; the additions above all trace to a concrete,
exercised need introduced by this same change.

---

## Behavioral Summary

- **Focus area analyzed:** The `_IoState` lifecycle in `yuio/io.py` end-to-end — lazy build via
  `_state()`, explicit reconfiguration via `_configure()`/`setup()`, theme adaptation via
  `_adapt_themes()` (including the palette-query guard chain in `_palette()`), lazy display
  construction via `_display()`, stream wrapping/restoration in `_Display`, and `SuspendOutput`'s
  bypass channels; the colour-resolution chain from `yuio.app._prescan` through `setup()` →
  `_configure()` → `_make_terms()` → `yuio.term._resolve_term_support()`; `Handler.emit`'s path
  through `_stderr_channel()`; and the `width=None` flow from `Term`/`ReprContext` into
  `ColorizedString.wrap`, `Hr`, `_CodeRenderer` (`yuio/parse.py`) and `_CliFormatter`
  (`yuio/cli.py`). Traced one layer outward into `yuio/dbg.py`, `yuio/widget.py`,
  `yuio/theme.py`, and `yuio/string.py` as requested. `yuio/cli.py` and `yuio/parse.py` changes
  in this diff are small and were traced specifically for the `width=None` propagation.
- **Key concerns:** (1) the bug-report/custom-completer shortcuts in `App.run` bypass the new
  single argv-reading point (`_prescan`), so the diagnostic tool most likely to be used for
  debugging colour/interactivity issues silently ignores the flags that would trigger it (B1);
  (2) a raising `Theme.for_term` during a reconfigure leaves `get_term()` and the actual
  printing channels pointing at different terminals until the next successful adaptation, a
  hazard that is new because `get_term()` itself is new in this change (B2); (3) the width
  policy change (no wrapping for redirected output) is intentional and documented but is a
  material behavior shift for anything consuming `yuio.io` message output from a file/pipe (B3).
- **Well-handled areas:** `Theme.copy()`'s cache-sharing design is subtle but consistently
  applied — every colour/decoration cache invalidation site was changed from `.clear()` to
  reassignment (`self.__color_cache = {}`) specifically so that a copy's cache invalidation
  can't clobber the original's shared cache dict; this was verified across all three
  invalidation sites in `yuio/theme.py`. The `width=None` propagation was checked across every
  consumer found (`Indent`, `Wrap`, `Md`/`Rst`, `Hr`, `_CodeRenderer`, `_CliFormatter`,
  `RenderContext.make_repr_context`) and each one correctly guards on `None` rather than doing
  unchecked arithmetic on it. `Handler.emit` switching from an unconditional direct write to
  routing through `_stderr_channel()` actually *fixes* a pre-existing ordering bug where log
  records always went through the suspension-aware output layer regardless of whether stderr
  was redirected, while plain `stderr.info()` messages bypassed it when redirected — the two
  now consistently follow the same channel. The `ostream_is_tty`/CI semantic narrowing (device
  fact vs. "not in CI") was audited across `_make_channel`, `_should_draw_interactive_tasks`,
  and `_detect_prompt_state`, all of which add their own explicit `detect_ci()` guard; the one
  behavior change found (a real pty inside CI can now run a full widget under forced
  `--interactive`, where it previously always degraded to a plain prompt) is explicitly called
  out and accepted in the CHANGELOG, so it is not reported as a separate finding here.
- **Skipped dimensions:** None of the four dimensions were skipped. Recency/git-blame analysis
  was available and used (via `git diff main...HEAD`) rather than skipped.

## Finding Counts

- CRIT: 0
- WARN: 2 (B1, B2)
- SUGG: 5 (B3, B4, B5, B6, B7)
- YAGNI: 0 findings (5 candidates reviewed, none matched)
