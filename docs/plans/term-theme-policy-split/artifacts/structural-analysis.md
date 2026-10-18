# Structural analysis: `feat/term-theme-policy-split`

Scope: `yuio/app.py`, `yuio/cli.py`, `yuio/dbg.py`, `yuio/doc.py`,
`yuio/ext/sphinx/autodoc.py`, `yuio/io.py`, `yuio/parse.py`,
`yuio/scripts/showkey.py`, `yuio/string.py`, `yuio/term.py`, `yuio/theme.py`,
`yuio/widget.py`, and one layer outward (their direct importers/imports:
`yuio/color.py`, `yuio/complete.py`, `yuio/config.py`, `yuio/hl.py`,
`yuio/util.py`). Compared against `main` via `git diff main...HEAD`.

Severity policy applied per instructions: default SUGG; WARN only where the
diff actively introduces/worsens an issue; CRIT reserved for
security/data-loss/data-corruption regardless of origin (none found).

---

## Findings

### S1: `yuio.dbg._terminal()` reaches through two layers of `yuio.io` private state, where it used to go through public attributes

- **Dimension:** Coupling (leaky abstraction across a module boundary)
- **File(s):** `yuio/dbg.py:311-333`, `yuio/io.py:583-668`
- **Finding:** Before this branch, the "Term" section of `_terminal()` read
  terminal facts off a fully public path:
  `yuio.io.stderr.term` (a documented public attribute) and
  `term.terminal_theme` (a public dataclass field on the old `Term`):

  ```python
  term = yuio.io.stderr.term
  report.items.append(("color support", repr(term.color_support)))
  ...
  report.items.append(("has terminal theme", repr(term.terminal_theme is not None)))
  ```

  After this branch, the same section reaches straight into `yuio.io`'s
  private module function and the private dataclass it returns, including a
  private method:

  ```python
  with report_exc(report, "io state"):
      state = yuio.io._state()

      with report_exc(report, "colors"):
          report.items.append(("color setting", repr(state.color)))
          report.items.append(
              ("stderr colors", repr(state.stderr_term.color_support))
          )
          ...
      with report_exc(report, "palette"):
          report.items.append(
              ("has terminal palette", repr(state._palette() is not None))
          )
  ```

  `_state()` and `_IoState._palette()` are underscore-prefixed by design — the
  task's own invariant check (`grep -n "^_[A-Z_]* *[:=]" yuio/io.py` →
  `_IO_LOCK`, `_STATE`, `_CURRENT_TASK` only) confirms `_STATE`/`_IoState` are
  meant to stay internal to `yuio.io`. `yuio.dbg` is the only module in the
  package (outside `yuio/io.py` and test fixtures) that reaches across this
  boundary: `app.py`, `cli.py`, and `widget.py` never touch `yuio.io._state`,
  `yuio.io._STATE`, or `yuio.io._IoState`.

  The one improvement in the same diff (the "TTY" section switched from the
  private globals `yuio.term._TTY_OSTREAM`/`_EXPLICIT_COLOR_SUPPORT`/
  `_COLOR_SUPPORT` to the public `yuio.term.get_tty_ostream()`/
  `get_tty_istream()`) does not offset this: the "Term"/"io state" section
  moved in the opposite direction, from public to private.
- **Impact:** `yuio.dbg`, a first-party but independently-evolving module, now
  depends on `_IoState`'s private field names (`color`, `interactive`,
  `stderr_term`, `stdout_term`) and on a private method with a real side
  effect (`_palette()` performs an OSC terminal query with a network-like
  round-trip timeout the first time it runs). A future rename or
  restructuring of `_IoState` — explicitly described as an internal
  implementation detail — has no public contract to preserve here and will
  silently need to also touch `dbg.py`, even though nothing in `yuio/io.py`'s
  public surface documents that obligation. This is reachable from the live
  `--bug-report` flag (`yuio.cli.BugReportOption.process()` →
  `yuio.dbg.print_report()` → `_terminal()`), not just from the internal
  `--yuio-bug-report--` code path in `yuio/app.py` that appears to have no
  caller anywhere in the repository.

---

### S2: The "resolved width, but `None` means unwrapped" idiom is duplicated five times across four files with no shared helper

- **Dimension:** Duplication / Abstraction (missing abstraction)
- **File(s):** `yuio/string.py:3612` (`Indent`), `yuio/string.py:3661`
  (`Md`), `yuio/string.py:3725` (`Rst`), `yuio/string.py:3918-3920` (`Wrap`),
  `yuio/string.py:4069-4070` (`Hr`), `yuio/cli.py:3334`, `yuio/cli.py:3762`,
  `yuio/io.py:4355-4360` (`_LogTaskChannel.make_repr_context`),
  `yuio/parse.py:6136` (`_CodeRenderer.__colorized_str__`)
- **Finding:** Before this branch, `ReprContext.width` was always an `int`
  (unset values fell back to `Theme.fallback_width`), so narrowing it for
  indentation/padding was a single, un-guarded subtraction:
  `width = max(1, ctx.width - indent_width)`. This branch removes
  `fallback_width` and makes `width: int | None` mean "no wrapping"
  (`yuio/string.py` diff, `ReprContext.__init__`). Every call site that used
  to subtract from `ctx.width` now re-derives its own guard for the `None`
  case, independently:

  ```python
  # yuio/string.py:3612 (Indent.__colorized_str__)
  width = None if ctx.width is None else max(1, ctx.width - indent_width)

  # yuio/string.py:3918-3920 (Wrap.__colorized_str__)
  width = ctx.width if self._width is yuio.MISSING else self._width
  ...
  inner_width = None if width is None else max(1, width - indent_width)

  # yuio/cli.py:3762 (_ShortUsageFormatter.__colorized_str__)
  with ctx.with_settings(width=None if ctx.width is None else ctx.width - 2):

  # yuio/io.py:4357-4360 (_LogTaskChannel.make_repr_context)
  if ctx.width is not None:
      tree_indent = (self._owner._tree_level() - 1) * 2
      ctx.width = max(1, ctx.width - tree_indent)

  # yuio/parse.py:6136 (_CodeRenderer.__colorized_str__)
  if ctx.width is not None:
      width = ctx.width - 2  # Account for indentation.
      ...
  ```

  Separately, the `width = ctx.width if self._width is yuio.MISSING else
  self._width` line (resolving an overridable width against the context) is
  copy-pasted verbatim across `Md` (3661), `Rst` (3725), `Wrap` (3918) and
  `Hr` (4069) — four `_StrBase` subclasses in the same file, none of which
  factor it into a shared method on `_StrBase` even though they already share
  that base class.
- **Impact:** No shared helper (e.g. a `narrow_width(width: int | None, by:
  int) -> int | None` free function, or a `_StrBase._resolve_width(ctx)`
  method) means the "subtract but preserve `None`" rule has to be
  independently re-derived at every future call site that reads `ctx.width`;
  a future contributor extending one of the five sites without knowing about
  the other four risks a `TypeError: unsupported operand type(s) for -:
  'NoneType' and 'int'` the None-unguarded way, or silently wrapping at 80
  when a caller expected no wrapping.

---

### S3: `_ThemeMeta.__new__` grew a second, near-identical closure to patch `for_term`, duplicating the `__init__` wrapper it sits next to

- **Dimension:** Duplication
- **File(s):** `yuio/theme.py:741-770`
- **Finding:** The metaclass's existing pattern for tracking
  `__expected_source` around `__init__` is copied almost verbatim for the new
  `for_term` hook this branch adds:

  ```python
  # Patch `__init__` so that it handles `__expected_source`.
  if init := cls.__dict__.get("__init__", None):

      @functools.wraps(init)
      def _wrapped_init(self, *args, **kwargs):
          prev_expected_source = self._Theme__expected_source
          self._Theme__expected_source = cls
          try:
              return init(self, *args, **kwargs)
          finally:
              self._Theme__expected_source = prev_expected_source

      setattr(cls, "__init__", _wrapped_init)

  # Patch `for_term` so that colors set inside it record this class, and
  # so the copy it returns records the caller's class next.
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

  The two blocks differ only in that `_wrapped_for_term` also stamps the
  *returned* theme's `__expected_source`, which `_wrapped_init` doesn't need
  (there's no separate return value). The save/restore-around-a-call
  machinery itself is identical.
- **Impact:** Low risk in isolation — both blocks live a few lines apart
  inside the file's own "BEWARE OF MAGIC" section and are covered by the same
  docstring. Still, this is the kind of already-subtle metaclass code where a
  future third hook (or a fix applied to one wrapper but not the other) is
  easy to get wrong; a small `_wrap_with_expected_source(cls, fn, *,
  propagate_to_result=False)` helper would remove the duplication and make
  the "these two wrappers must stay in sync" fact explicit in code rather
  than only in reviewers' heads.

---

### S4: The main/bypass channel pairs in `_IoState` are two independent objects kept in sync by hand, not a single source of truth

- **Dimension:** Abstraction (missing abstraction) / Duplication
- **File(s):** `yuio/io.py:642-668` (`_IoState._adapt_themes`),
  `yuio/io.py:816-820` (`_bypass_twin`)
- **Finding:** `SuspendOutput.stderr`/`.stdout` (per the intended design) need
  a channel that bypasses suspension. Rather than making "bypass" a
  call-time flag on the *same* channel object (the pre-branch shape, where
  `ignore_suspended` was passed per call), this branch builds a second,
  parallel `_DisplayChannel` instance up front:

  ```python
  def _bypass_twin(channel: MessageChannelBase) -> MessageChannelBase:
      # Only a display channel can be paused, so only it needs a bypassing twin.
      if isinstance(channel, _DisplayChannel):
          return _DisplayChannel(channel.term, bypass_suspension=True)
      return channel
  ```

  Every time the theme or color setting changes, `_adapt_themes()` has to
  remember to push the recomputed `term`/`_theme` onto *both* instances by
  hand, in a loop over a literal tuple:

  ```python
  for channel in (self.stderr_channel, self.bypass_stderr):
      channel.term = self.stderr_term
      channel._theme = stderr_theme
  for channel in (self.stdout_channel, self.bypass_stdout):
      channel.term = self.stdout_term
      channel._theme = stdout_theme
  ```
- **Impact:** `stderr_channel`/`bypass_stderr` (and the `stdout` pair)
  represent the same logical destination but are two mutable objects with
  independent `term`/`_theme` attributes. Today they're only written in this
  one place, so they can't currently drift — but any future field added to a
  channel that varies with the destination (not just `term`/`_theme`) has to
  remember to update this same tuple-loop pattern in two places instead of
  having the bypass channel simply delegate to its twin (e.g. `term`/`theme`
  as properties reading from the paired channel, with only the suspend-bypass
  flag differing).

---

### S5: Four near-identical three-line accessor functions replaced two, with no shared helper

- **Dimension:** Duplication
- **File(s):** `yuio/io.py:3264-3284`
- **Finding:** Before this branch there were two lookup functions
  (`_stderr_channel`, `_stdout_channel`), each asserting the output layer was
  built and returning one field. This branch adds two more with the same
  three-line body, to support `SuspendOutput.stderr`/`.stdout`:

  ```python
  def _stderr_channel() -> MessageChannelBase:
      state = _state()
      state._adapt_themes()
      return state.stderr_channel


  def _stdout_channel() -> MessageChannelBase:
      state = _state()
      state._adapt_themes()
      return state.stdout_channel


  def _bypass_stderr_channel() -> MessageChannelBase:
      state = _state()
      state._adapt_themes()
      return state.bypass_stderr


  def _bypass_stdout_channel() -> MessageChannelBase:
      state = _state()
      state._adapt_themes()
      return state.bypass_stdout
  ```
- **Impact:** Purely cosmetic today (each function is three lines and
  private to the module), but it's the same "build the state, adapt the
  theme, return one field" sequence copy-pasted four times instead of
  parameterized once (e.g. `_channel(attr: str)` or a `functools.partial`).
  Low risk, flagged for completeness since it's new duplication the branch
  introduces rather than something pre-existing.

---

## Verified invariants (negative results — the architecture holds here)

These were explicitly called out for scrutiny; each was checked directly
against the current tree and holds:

- **`sys.argv` is read only where the intended chain says it should be**:
  `grep -n "sys.argv" yuio/` matches real reads only in `yuio/app.py`
  (`App.run`) and pre-existing, unrelated reads in `yuio/cli.py:2644`
  (`CliParser.parse`'s own default-args fallback) and `yuio/complete.py`
  (program-name inference for completion scripts). Both of the latter are
  untouched by this diff (confirmed via `git diff main...HEAD --
  yuio/cli.py`) and are not part of the color/interactive policy chain this
  branch builds — `_prescan`/`_ColorOption`/`_InteractiveOption` are the only
  argv consumers for that policy, and they moved from `yuio.term` to
  `yuio.app` intact.
- **`yuio/io.py` has exactly the three intended module-level names**:
  `grep -n "^_[A-Z_]* *[:=]" yuio/io.py` → `_IO_LOCK`, `_STATE`,
  `_CURRENT_TASK` only. The old `_OUTPUT`, `_STDERR_CHANNEL`,
  `_STDOUT_CHANNEL`, `_STREAMS_WRAPPED`, `_ORIG_STDERR`, `_ORIG_STDOUT`,
  `_PROMPT_STATE` globals are gone, folded into `_IoState`/`_Display`
  instance fields.
- **`_resolve_term_support` has exactly the two intended callers**:
  `yuio/term.py:554` (`get_tty`) and `yuio/io.py:688` (`_make_terms`); no
  other caller in the tree.
- **`yuio.term` never reads `sys.stdout`/`sys.stderr` directly**: `grep -n
  "sys\.std" yuio/term.py` is empty; the module only reads the canonical,
  never-monkeypatched `sys.__stdin__`/`sys.__stdout__`/`sys.__stderr__` once,
  at import time (`yuio/term.py:132-134`).
- **Import graph matches the intended layering, no cycle**: `yuio/term.py`
  imports only `yuio.color`; `yuio/theme.py` imports `yuio.color` and
  `yuio.term`; `yuio/io.py` imports `yuio.term`/`yuio.theme` (plus
  `yuio.widget`/`yuio.parse`, pre-existing and unchanged by this diff); none
  of `yuio/term.py`, `yuio/theme.py`, `yuio/widget.py`, `yuio/cli.py`, or
  `yuio/doc.py` import `yuio.io`. `yuio/app.py` is the only file in the focus
  set that imports all of `cli`, `io`, `term`, and `theme`.
- **No stale references to the removed API survive**: `grep -rn
  "fallback_width|ignore_suspended|terminal_theme\b" yuio/` (excluding
  `test/`) returns nothing — the sweep that removed `Theme.fallback_width`,
  `ignore_suspended=`, and `Term.terminal_theme` is complete across the
  package.
- **`DefaultTheme` no longer performs I/O in its constructor**:
  `DefaultTheme.__init__` used to take a `Term` and read
  `term.terminal_theme` (an implicit OSC query prior to this branch, since
  `Term` cached it); now `DefaultTheme()` takes no arguments, and the
  terminal-adaptive color logic moved to `for_term(term, palette)`, called
  explicitly by `_IoState._adapt_themes()`. This removes a side-effecting
  constructor, a genuine improvement.
- **`SuspendOutput` is no longer a `MessageChannelBase` masquerading as a
  channel**: it's a plain context manager exposing `.stderr`/`.stdout`
  bypass channels, matching the intended shape and improving cohesion over
  the previous design where a context manager also had to satisfy the
  channel interface.

---

## Structural Summary

- **Focus area analyzed:** `yuio/term.py`, `yuio/theme.py`, `yuio/io.py`,
  `yuio/app.py`, `yuio/cli.py`, `yuio/dbg.py`, `yuio/doc.py`,
  `yuio/string.py`, `yuio/parse.py`, `yuio/widget.py`,
  `yuio/ext/sphinx/autodoc.py`, `yuio/scripts/showkey.py`, one layer outward
  (their direct import/importer neighbors: `yuio/color.py`,
  `yuio/complete.py`, `yuio/config.py`, `yuio/hl.py`, `yuio/util.py`).
  Compared against `main` via the branch diff.
- **Key concerns:**
  1. `yuio/dbg.py`'s bug-report collector reaches two layers into `yuio.io`'s
     private `_IoState`/`_state()`/`_palette()` where it used to go through a
     public attribute chain (S1) — the one boundary violation in this diff
     that crosses a module the diff doesn't otherwise own.
  2. The new `width: int | None` semantics (removing `Theme.fallback_width`)
     introduced the same "narrow width but keep `None` as `None`" guard
     independently in five places across `string.py`, `cli.py`, `io.py`, and
     `parse.py`, with no shared helper (S2).
  3. Two smaller, contained duplications inside `io.py`/`theme.py` (S3, S4,
     S5) — all low-risk today because they're small and localized, but all
     newly introduced by this branch rather than pre-existing.
- **Well-structured areas:** The core dependency chain the branch set out to
  build — `yuio.term` (device facts) ← `yuio.theme` (`for_term`) ←
  `yuio.io` (private `_IoState`) ← `yuio.app` (argv) — holds exactly as
  specified, verified by direct inspection rather than by trusting the
  docstrings: the import graph has no cycle, the module-level globals in
  `io.py` are reduced to the three intended names, `_resolve_term_support`
  has exactly its two intended callers, and `yuio.term` never touches
  `sys.stdout`/`sys.stderr` directly. The old-API sweep (`fallback_width`,
  `ignore_suspended`, `terminal_theme`) left no stragglers in package code.
  `DefaultTheme`'s constructor no longer performs implicit terminal I/O.
- **Skipped dimensions:** None of the five required dimensions were skipped.
  Git-based churn analysis (dimension 3) was available (`git log`) but not
  load-bearing for any finding here: every file in scope has a single,
  cohesive commit sequence for this branch (`826e6f4`..`7c2a423`, 19 commits), all
  feature commits building toward the documented architecture, not
  bug-fix churn on a volatile file — so no churn-based risk finding was
  raised.

---

## YAGNI review

Applied the two-pass procedure (evidence test, then anti-pattern match) to
every new class, method, parameter, and helper introduced in the diff.

- **`MessageChannel.from_stream`** (`yuio/io.py:3190-3208`): passes Pass 1 —
  direct dependency from documented call sites
  (`docs/source/cookbook/print_to_file.rst`, the CHANGELOG's migration
  guidance for the old dual-mode constructor). Not YAGNI.
- **`_PromptIo`** (`yuio/io.py:750-765`): passes Pass 1 — an existing code
  path (`_ask`, `wait_for_user`, `edit`, `shell`) needs to carry a channel
  and a terminal together once `_question_channel()` stopped being able to
  return a single object that was both; the simpler form (two separate
  parameters threaded through every prompt helper) was considered and
  rejected implicitly by every call site consistently using the bundled
  form. Not YAGNI.
- **`yuio.app._prescan` / `_COLOR_SETTINGS` / `_INTERACTIVE_SETTINGS`**
  (`yuio/app.py:1560-1631`): passes Pass 1 — replaces logic that
  demonstrably existed before (in `yuio.term`, scanning `sys.argv`
  directly); relocating it to satisfy the "only `yuio.app` reads argv"
  invariant is a named, direct requirement of this change, not speculative.
  Not YAGNI.
- **`_IoState.color` / `_IoState.interactive` fields** (`yuio/io.py:585`ff.):
  pass Pass 1 — `setup(color=, interactive=)` is a documented, exercised
  parameter pair with call sites in `yuio/app.py`; storing what was last
  configured is required to implement "every call re-applies the settings it
  is given. A setting that is not given keeps its previous value." Not
  YAGNI.
- **`MessageChannelBase.__init__`'s `isinstance(term, yuio.term.Term)` runtime
  guard** (`yuio/io.py:2636-2640`): borderline defensive-guard shape, but
  fails the anti-pattern match: this is a *public* constructor boundary (not
  a trusted internal one), and it replaces previously-valid behavior
  (`MessageChannel(some_stream)` used to silently coerce via `_as_term`).
  Without the guard, a caller who doesn't update their code after this
  breaking change gets a confusing `AttributeError` deep inside formatting
  instead of a `TypeError` at construction. Not YAGNI.

No new class, method, parameter, or helper introduced by this diff matched
the single-implementation-abstraction, speculative-config-knob, or
symmetry/"future flexibility" anti-patterns strongly enough to flag.
