# Current State Findings: Term, theme and policy split

## Provenance

Produced by this run's own discovery round on 2026-09-25: `han-core:structural-analyst`
(findings S1 to S16), `han-core:behavioral-analyst` (B-1 to B-31) and
`han-core:concurrency-analyst` (K-1 to K-14), each briefed with the area named in
`scope-boundary.md`. Their reports were merged by substance into the C-N entries below;
each entry names the originating identifiers. Line numbers are against commit `46c1ece`.

One earlier document, `docs/plans/term-object-model.md`, analysed part of the same area.
Its conclusions are superseded by the operator's decision (see `scope-boundary.md`), but
two evidence notes from it are carried here because the agents confirmed them: the
documented extension point on `Term.terminal_theme` (C-28) and the job-control tests that
depend on the forced question channel preferring the controlling tty (C-30).

## Project Context

- **Stack:** Python >= 3.10, runtime dependency `typing-extensions` only. pytest with
  sybil doctests, pyright strict plus ty and pyrefly, ruff, poethepoet, tox, uv.
- **Conventions source:** `CLAUDE.md` (project discovery and comment etiquette). No
  `project-discovery.md`.
- **ADRs found:** none under `docs/adr/`, `docs/decisions/`; `CLAUDE.md` states "ADRs:
  none tracked".
- **Coding standards found:** none under `docs/coding-standards/`. The comment etiquette
  in `CLAUDE.md` is the only written standard.
- **Recent churn:** over the last 90 days the area was touched by eight commits, almost
  all of it in `46c1ece` "IO devices and channels" and `18cb1eb` "WIP" (`yuio/io.py`
  8 commits, `yuio/string.py` 6, `yuio/theme.py`, `yuio/app.py`, `yuio/widget.py` 4
  each, `yuio/term.py` and `yuio/dbg.py` 1 each). The history is the channel rework
  itself, not independent evidence of volatility.

## Gaps

- No ADR or coding-standards directory exists, so no written rule governs module
  boundaries; conventions are inferred from the code and `CLAUDE.md`.
- Windows-only paths (`_enable_vt_processing`, `_set_console_vt_mode`, `_enter_raw_mode`,
  `CONIN$`/`CONOUT$` handling) were read but not executed; findings that rest on them
  say so.
- `yuio/doc.py`, `yuio/md.py`, `yuio/rst.py` were not traced below the `Md`/`Rst`
  wrappers in `yuio/string.py`; further `ctx.width` reads may exist there.
- The double-checked-locking pattern's safety on free-threaded CPython was not analysed
  here; the free-threaded build `3.14t` is first in the tox matrix, so the pattern already
  runs without the GIL on every CI run.

## Findings

### C-1: `Term` bundles device facts, duplex streams and process-wide policy

- **Claim:** `Term` is one frozen dataclass carrying an output stream, an input stream,
  colour support, two tty flags, the controlling terminal's theme and a unicode flag.
  Consumers split into output-only and input-needing groups that never overlap at a call
  site.
- **Location:** `yuio/term.py:289-408`
- **Evidence:**
  ```python
  @dataclass(frozen=True, slots=True)
  class Term:
      ostream: _t.TextIO
      istream: _t.TextIO
      color_support: ColorSupport = dataclasses.field(default=ColorSupport.NONE, kw_only=True)
      ostream_is_tty: bool = dataclasses.field(default=False, kw_only=True)
      istream_is_tty: bool = dataclasses.field(default=False, kw_only=True)
      terminal_theme: TerminalTheme | None = dataclasses.field(default=None, kw_only=True)
      is_unicode: bool = dataclasses.field(default=False, kw_only=True)
  ```
  Output-only consumers: `MessageChannel._print` (`yuio/io.py:3100-3104`), `Handler.emit`
  (`yuio/io.py:4855`), `RenderContext` canvas flush and `prepare`
  (`yuio/widget.py:1144-1148`, `1281-1315`), `ReprContext.get_msg_decoration` reading
  `is_unicode` (`yuio/string.py:2346`). Input-needing consumers: `_readline`
  (`yuio/io.py:1842`), `_wait_for_foreground` (`yuio/io.py:1561-1566`), `use_widget =
  channel.term.can_run_widgets` (`yuio/io.py:1740`, `2048`), `_getpass` fileno
  (`yuio/io.py:1870`), `edit`/`shell` handing both descriptors to a child
  (`yuio/io.py:2200`, `2343`), `Widget.run` (`yuio/widget.py:1492-1506`),
  `yuio/scripts/showkey.py:33-56`.
- **Raised by:** structural-analyst S1; behavioral-analyst B-2.
- **Confidence:** Verified.
- **Bears on:** S-1, S-2, S-32.

### C-2: `Term.terminal_theme` is process-wide controlling-terminal state stamped on every `Term`

- **Claim:** `get_term_from_stream` interrogates the controlling terminal when the given
  output stream is any tty, and assigns the cached global result to every `Term` it
  builds, including ones over files and over ttys that are not the controlling terminal.
- **Location:** `yuio/term.py:606-638`
- **Evidence:**
  ```python
  ostream_is_tty = _ostream_is_tty(ostream)
  istream_is_tty = _istream_is_tty(istream)
  if ostream_is_tty:
      _prepare_terminal_theme()
  ...
  return Term(
      ostream=ostream,
      istream=istream,
      color_support=color_support,
      ostream_is_tty=ostream_is_tty and not in_ci,
      istream_is_tty=istream_is_tty and not in_ci,
      terminal_theme=_TERMINAL_THEME,
      is_unicode=is_unicode,
  )
  ```
  `_interrogate_terminal` (`yuio/term.py:717-738`) queries `_TTY_OSTREAM`/`_TTY_ISTREAM`,
  not the stream passed in. A `Term` over a redirected stdout still carries the theme
  once stderr's `Term` populated the global (B-3). Under `prog 2>log`, the error term is
  built before the global is populated by the stdout term, so the field is an
  order-dependent snapshot.
- **Raised by:** structural-analyst S2; behavioral-analyst B-2, B-3.
- **Confidence:** Verified.
- **Bears on:** S-4, S-7.

### C-3: Building any `Term` scans argv and env, and a tty `Term` opens and queries the controlling terminal

- **Claim:** `get_term_from_stream` calls `_prepare_color_policy` unconditionally, so the
  first `Term` built anywhere, even over a log file, reads `sys.argv` and the colour env
  vars and, on Windows, flips console VT mode. A tty stream additionally opens `/dev/tty`
  and may write OSC queries.
- **Location:** `yuio/term.py:585-638`, `651-678`, `693-738`, `741-779`
- **Evidence:**
  ```python
  is_unicode = stream_is_unicode(ostream)
  _prepare_color_policy()
  ostream_is_tty = _ostream_is_tty(ostream)
  ```
  ```python
  def _resolve_color_support(explicit):
      ...
      # Always enable VT processing, but only raise a level we detected ourselves.
      vt_processing = os.name == "nt" and _enable_vt_processing()
  ```
  `_interrogate_terminal` guards, in order: tty handles present; on Windows VT enabled;
  `_COLOR_SUPPORT >= ANSI`; both handles foreground; not CI; `sys.__stdin__` is a tty
  (the canonical stream captured at import, `yuio/term.py:134-136`, not `sys.stdin`).
  Only then `_query_standard_colors` toggles raw mode and writes OSC 10/11/4 queries.
  `_find_tty` registers the opened descriptor with `atexit` for the process lifetime.
- **Raised by:** behavioral-analyst B-1, B-2, B-4, B-5.
- **Confidence:** Verified on Linux. The Windows console branch is Unverified (read, not
  executed).
- **Bears on:** S-5, S-7, S-8.

### C-4: `allow_env_overrides` only matters for non-tty streams; `--color=ansi-true` colours a redirected default stream

- **Claim:** For a tty stream `color_support` is always the global `_COLOR_SUPPORT`, so
  no tty `Term` can ignore `FORCE_COLOR` or `--color`. For a non-tty stream the global is
  applied only when `allow_env_overrides` is set, which `_build_output` always sets, so
  `--color=ansi-true` with stdout redirected writes ANSI codes into the file.
- **Location:** `yuio/term.py:616-620`, `yuio/io.py:613-618`
- **Evidence:**
  ```python
  if ostream_is_tty or (_EXPLICIT_COLOR_SUPPORT is not None and allow_env_overrides):
      color_support = _COLOR_SUPPORT
  else:
      color_support = ColorSupport.NONE
  ```
  ```python
  err_term = yuio.term.get_term_from_stream(orig_stderr(), sys.stdin, allow_env_overrides=True)
  out_term = yuio.term.get_term_from_stream(orig_stdout(), sys.stdin, allow_env_overrides=True)
  ```
  A user-built `MessageChannel(stream)` goes through `_as_term` with overrides off
  (`yuio/io.py:2462-2465`), so a log-file channel stays plain even with `--color` on
  argv.
- **Raised by:** behavioral-analyst B-6, B-8, B-9.
- **Confidence:** Verified.
- **Bears on:** S-5, S-19, S-20.

### C-5: The tty flags bake in "and not in CI", and two decisions rely on it

- **Claim:** `Term.ostream_is_tty` and `istream_is_tty` are policy results, not device
  facts: in CI they are `False` on a real terminal. `_build_channel` and
  `_Output._should_draw_interactive_tasks` read the baked flag; `_detect_prompt_state`
  uses the raw predicates and checks CI separately, so two notions of "is a tty" coexist.
- **Location:** `yuio/term.py:318-334`, `634-635`; `yuio/io.py:645-651`, `1600-1618`,
  `5123-5141`
- **Evidence:**
  ```python
  def _build_channel(term, task_term):
      # Only writes to the task terminal go through `_Output`.
      if term.ostream_is_tty and yuio.term._same_device(term.ostream, task_term.ostream):
          return _TtyChannel(term)
      return MessageChannel(term)
  ```
  ```python
  if yuio.term.detect_ci():
      return _PromptState.IN_CI
  # Must not build the output layer or wrap streams.
  istream, ostream = sys.stdin, orig_stderr()
  if not yuio.term._istream_is_tty(istream):
      return _PromptState.INPUT_NOT_A_TERMINAL
  ```
  The `istream_is_tty` docstring is a copy of the output one ("Output is connecter to a
  terminal", `yuio/term.py:327-334`).
- **Raised by:** behavioral-analyst B-21, B-22.
- **Confidence:** Verified.
- **Bears on:** S-1, S-15.

### C-6: `Term.make_dummy` and the `_ClosedIO` input substitute exist for callers that never read input

- **Claim:** `Term.make_dummy` has one production consumer, `ReprContext.make_dummy`, and
  `get_term_from_stream` substitutes `_ClosedIO()` when no input stream is given, so
  every output-only `Term` carries a fake input.
- **Location:** `yuio/term.py:395-408`, `627-628`; `yuio/string.py:2310-2319`
- **Evidence:**
  ```python
  @staticmethod
  def make_dummy(is_unicode: bool = True) -> Term:
      stream = io.StringIO()
      stream.close()
      return Term(istream=_ClosedIO(), ostream=_ClosedIO(), is_unicode=is_unicode)
  ```
  ```python
  if istream is None:
      istream = _ClosedIO()
  ```
  `ReprContext.make_dummy` is reached from `yuio/cli.py:2138`,
  `yuio/ext/sphinx/autodoc.py:429` and `yuio/string.py:3057`.
- **Raised by:** structural-analyst S3.
- **Confidence:** Verified.
- **Bears on:** S-3.

### C-7: Production builds `Term` in two places; tests build it directly at about 35 sites

- **Claim:** Inside `yuio/`, `Term(...)` is constructed only in `make_dummy` and
  `get_term_from_stream`; `examples/` and `docs/source/` never construct one. The test
  suite constructs raw instances at about 35 sites beyond the shared `make_term` fixture (26 in `test/test_io.py`, five in `test/test_theme.py`, one each in `test/test_doc.py`, `test/test_string.py` and `test/test_term.py`, and one doctest in the `WidgetChecker` docstring in `test/conftest.py`),
  several passing `None` streams under `# type: ignore`. `get_tty_ostream` and
  `get_tty_istream` have no in-tree callers.
- **Location:** `yuio/term.py:404`, `630`; `test/conftest.py:145-161`;
  `test/test_theme.py:529-607`; `test/test_term.py:251`; `test/test_io.py` (e.g. 1670,
  1926, 2427, 7854, 7873)
- **Evidence:**
  ```python
  def make_term(ostream, istream, **overrides) -> yuio.term.Term:
      ...
  ```
  `test/test_theme.py:529`: `yuio.term.Term(None, None, terminal_theme=..., ...)  # type: ignore`.
- **Raised by:** structural-analyst S4, S5.
- **Confidence:** Verified.
- **Bears on:** S-1, S-2.

### C-8: `yuio.term` keeps fourteen flat globals that `yuio.dbg` and the test fixtures read by name

- **Claim:** The module holds four `_PERFORMED`-gated groups (tty handles, colour policy,
  interactive policy, terminal theme) plus VT state and `_IN_CI`, all behind one
  reentrant lock. `yuio.dbg` and `test/conftest.py` read and write them by name, and
  `TestPublicationOrder` parses the module's source to pin the exact function set that
  manages them.
- **Location:** `yuio/term.py:110-131`, `641-720`; `yuio/dbg.py:306-322`;
  `test/conftest.py:298-311`, `368-421`; `test/test_term.py:888-940`
- **Evidence:**
  ```python
  # Reentrant: resolving color policy enables VT processing, which opens the tty,
  # and both take this lock.
  _LOCK = threading.RLock()

  # Each `_*_PERFORMED` flag is set after the globals it guards are assigned.
  _TTY_SETUP_PERFORMED: bool = False
  _TTY_OSTREAM: _t.TextIO | None = None
  _TTY_ISTREAM: _t.TextIO | None = None
  _COLOR_POLICY_PERFORMED: bool = False
  _EXPLICIT_COLOR_SUPPORT: ColorSupport | bool | None = None
  _COLOR_SUPPORT: ColorSupport = ColorSupport.NONE
  _INTERACTIVE_POLICY_PERFORMED: bool = False
  _EXPLICIT_INTERACTIVE: bool | None = None
  _TERMINAL_THEME_PERFORMED: bool = False
  _TERMINAL_THEME: TerminalTheme | None = None
  _VT_PROCESSING_PERFORMED: bool = False
  _VT_PROCESSING: bool = False
  ```
  ```python
  assert checked == {
      "_prepare_tty", "_prepare_color_policy", "_explicit_interactive",
      "_prepare_terminal_theme", "_enable_vt_processing",
  }
  ```
  Each `_prepare_*` uses double-checked locking; globals are published before the flag,
  and readers such as `get_tty_ostream` read them with no lock, relying on GIL
  visibility. `_LOCK` must be reentrant because `_prepare_color_policy` reaches
  `_enable_vt_processing`, which takes it again.
- **Raised by:** structural-analyst S6; concurrency-analyst K-1, K-2.
- **Confidence:** Verified. Free-threaded CPython behaviour Unverified.
- **Bears on:** S-8, S-35.

### C-9: `yuio.app`'s `--color` and `--interactive` options only validate; `yuio.term` scans argv on its own

- **Claim:** The two argv scanners in `yuio.term` are the ones that decide; `yuio.app`'s
  `_PreScannedOption` parses the same flags only to validate, provide help and
  completions, and discards the value. `setup` has no colour or interactive parameter;
  `App.run` calls `setup(theme=self.theme, wrap_stdio=True)`.
- **Location:** `yuio/term.py:940-1004`; `yuio/app.py:1279`, `1608-1627`, `1679-1713`
- **Evidence:**
  ```python
  # `yuio.app` registers these same flags, so both must agree.
  _COLOR_FLAG = "--color"
  _NO_COLOR_FLAG = "--no-color"
  _INTERACTIVE_FLAG = "--interactive"
  _NO_INTERACTIVE_FLAG = "--no-interactive"
  ```
  ```python
  # Can't use argparse: this runs before arguments are parsed.
  for arg in sys.argv[1:]:
      if arg == "--":
          break
      elif arg == _COLOR_FLAG:
          color_support = True
  ```
  ```python
  yuio.io.setup(theme=self.theme, wrap_stdio=True)
  ```
  `_explicit_interactive` has a single consumer, `_detect_prompt_state`
  (`yuio/io.py:1601`); no environment variable exists for interactivity. `--interactive`
  overrides everything including CI detection and non-tty streams (B-21).
- **Raised by:** structural-analyst S7; behavioral-analyst B-20, B-21.
- **Confidence:** Verified.
- **Bears on:** S-8, S-9.

### C-10: `_build_output` resolves stderr first, shares one theme, and decides channel kinds from the baked tty flag

- **Claim:** The output layer builds `err_term` then `out_term`, builds one theme from
  `err_term`, constructs `_Output` over `err_term`, builds both channels, publishes
  `_OUTPUT` last, then wraps stdio. Channel kind depends on `ostream_is_tty` and same
  device as stderr; colour policy never affects channel kind.
- **Location:** `yuio/io.py:601-651`
- **Evidence:**
  ```python
  output = _Output(err_term, theme_in_force)
  _STDERR_CHANNEL = _build_channel(err_term, err_term)
  _STDOUT_CHANNEL = _build_channel(out_term, err_term)
  # Assigned last: other threads check `_OUTPUT` without the lock.
  _OUTPUT = output
  if wrap_stdio:
      _wrap_streams(err_term.ostream)
  ```
  Same tty for both: two `_TtyChannel`s. Stdout redirected: stdout is a plain
  `MessageChannel` that bypasses the task display and suspension. CI on a real pty: both
  plain. The `theme is not None` re-set path on a built output runs outside the lock;
  `setup`'s docstring admits the non-atomicity (`yuio/io.py:707-711`).
- **Raised by:** behavioral-analyst B-7, B-8; concurrency-analyst K-5.
- **Confidence:** Verified.
- **Bears on:** S-11, S-15.

### C-11: `DefaultTheme.__init__` reads two `Term` fields, and four tests pin the resulting colours

- **Claim:** The default theme adapts only from `term.terminal_theme` and
  `term.supports_colors_true`, at construction, and the derived hex values are pinned
  by tests that build `Term(None, None, terminal_theme=...)` directly.
- **Location:** `yuio/theme.py:1707-1751`; `test/test_theme.py:527-609`
- **Evidence:**
  ```python
  def __init__(self, term: yuio.term.Term):
      super().__init__()
      if (colors := term.terminal_theme) is None:
          return
      # Gradients look bad in other modes.
      if term.supports_colors_true:
          for name in _COLOR_NAMES:
              self._set_color_if_not_overridden(
                  f"term/{name}", yuio.color.Color(fore=getattr(colors, name))
              )
      if colors.lightness == yuio.term.Lightness.UNKNOWN:
          return
  ```
  Pinned: `test_no_color_overrides` (`FORE_NORMAL_DIM`),
  `test_no_color_overrides_unknown_lightness` (`term/*` set, low-priority not),
  `test_dark_theme` (`#655151`, `#5A4949`), `test_light_theme` (`#00B231`, `#00BF35`).
- **Raised by:** behavioral-analyst B-17; structural-analyst S8.
- **Confidence:** Verified.
- **Bears on:** S-27, S-29.

### C-12: Theme override tracking works only inside a metaclass-wrapped `__init__`; `Theme` has no copy

- **Claim:** `_ThemeMeta` wraps each subclass `__init__` to set `__expected_source` to
  that class for the call's duration. `_set_color_if_not_overridden` raises outside such
  a call, and applies a value only when the previous source is the same class or a base
  of it. No `copy()` exists on `Theme`; only `_ImmutableDict.copy` does, and the colour
  cache lives in `Theme.__init__`.
- **Location:** `yuio/theme.py:616-633`, `739-750`, `870-884`, `979-1001`
- **Evidence:**
  ```python
  def _set_if_not_overridden(self, key, value, source):
      if source is None:
          raise TypeError(
              f"Theme._set_{self.__attr}_if_not_overridden can't be called outside of __init__"
          )
      prev_source = self.__sources.get(key)
      if prev_source is None or issubclass(source, prev_source):
          self._set(key, value, source)
  ```
  ```python
  @functools.wraps(init)
  def _wrapped_init(self, *args, **kwargs):
      prev_expected_source = self._Theme__expected_source
      self._Theme__expected_source = cls
      try:
          return init(self, *args, **kwargs)
      finally:
          self._Theme__expected_source = prev_expected_source
  ```
  Instance colour dicts are lazily copied from the class by `_ReadOnlyDescriptor`
  (`yuio/theme.py:637-660`) into `instance.__dict__["_Theme__colors"]` and siblings.
- **Raised by:** run's own read; structural-analyst S8.
- **Confidence:** Verified.
- **Bears on:** S-27, S-28.

### C-13: The theme-constructor callable type is duplicated eight times and always bound to stderr's `Term`

- **Claim:** `Theme | Callable[[Term], Theme] | None` appears verbatim at five sites in
  `yuio/app.py` and three in `yuio/io.py`. `_Output.set_theme` invokes a callable with
  `self._term`, the task terminal, so the stdout channel's own `Term` never influences
  the theme.
- **Location:** `yuio/app.py:523-524`, `543-544`, `562-563`, `796-797`, `941-943`;
  `yuio/io.py:602-604`, `663-665`, `4914-4928`; `yuio/theme.py:1754-1770`
- **Evidence:**
  ```python
  def set_theme(self, theme):
      with _IO_LOCK:
          self._clear_tasks()
          if isinstance(theme, yuio.theme.Theme):
              self.theme = theme
          else:
              self.theme = yuio.theme.load(self._term, theme)
          self.rc = yuio.widget.RenderContext(self._term, self.theme)
  ```
- **Raised by:** structural-analyst S9; behavioral-analyst B-18.
- **Confidence:** Verified.
- **Bears on:** S-10, S-30, S-31.

### C-14: `_build_output` is re-entrant through a theme constructor or the logging handler and publishes a second output layer

- **Claim:** A caller-supplied theme constructor that calls `get_theme()`, or a logging
  warning from `_prepare_terminal_theme` reaching `Handler.emit`, re-enters
  `_build_output` under the reentrant `_IO_LOCK` while `_OUTPUT` is still `None`. The
  inner call builds and publishes a full second `_Output`; the outer call then overwrites
  it. A background thread started on the inner instance is never stopped.
- **Location:** `yuio/io.py:610-638`, `4853-4855`; `yuio/term.py:708-714`
- **Evidence:**
  ```python
  if error is not None:
      # Logging may re-enter this function, so log with `_LOCK` released.
      try:
          yuio._logger.warning("terminal interrogation error", exc_info=error)
  ```
  ```python
  elif theme is not None:
      # A caller-supplied constructor is allowed to raise.
      theme_in_force = yuio.theme.load(err_term, theme)
  ```
  A raising caller-supplied constructor propagates out of `_build_output` and `_OUTPUT`
  stays unset, so the next call retries the whole build (B-29).
- **Raised by:** concurrency-analyst K-3, K-6; behavioral-analyst B-19, B-29. Previously
  noted in `docs/plans/term-object-model.md` "Found while validating, out of scope".
- **Confidence:** Verified.
- **Bears on:** S-11, S-31.

### C-15: Building a channel, calling `get_theme()` or formatting a log record builds the output layer and wraps stdio

- **Claim:** `_make_repr_context` calls `_output()` unconditionally, even when both `term`
  and `theme` are supplied. So the first message on `MessageChannel(open("log.txt", "w"))`
  builds `_Output`, resolves and possibly interrogates the controlling terminal, builds
  the theme for stderr, and wraps `sys.stdout` and `sys.stderr`. `get_theme()` and
  `Formatter.formatMessage` do the same.
- **Location:** `yuio/io.py:597-599`, `727-739`, `742-772`, `3082-3091`, `4792-4795`
- **Evidence:**
  ```python
  def _output() -> _Output:
      return _build_output()
  ```
  ```python
  def _make_repr_context(*, term=None, theme=None, multiline=None, highlighted=None,
                         max_depth=None, width=None):
      output = _output()
      if theme is None:
          theme = output.theme
      if term is None:
          term = output.term
  ```
  For the log-file channel the theme in force is stderr's, the width falls to
  `theme.fallback_width`, and colours stay off because the file `Term` was built with
  overrides off (C-4).
- **Raised by:** structural-analyst S10; behavioral-analyst B-9, B-25.
- **Confidence:** Verified.
- **Bears on:** S-11, S-13, S-14, S-24.

### C-16: Width is chosen on three paths, always resolves to an `int`, and about ten sites do arithmetic on it

- **Claim:** `_make_repr_context` measures the terminal when `ostream_is_tty or
  supports_colors`, else passes `None`; `ReprContext.__init__` turns any falsy width
  into `theme.fallback_width`; `RenderContext.prepare` always measures with
  `fallback_width` as fallback. Downstream formatters subtract, compare and clamp
  `ctx.width` with no `None` guard.
- **Location:** `yuio/io.py:760-763`, `4204-4212`; `yuio/string.py:2293`, `3591`,
  `3639`, `3702`, `3894`, `4044`; `yuio/widget.py:1144-1146`; `yuio/cli.py:2139`,
  `3335`, `3337`, `3761`; `yuio/theme.py:806-811`, `1779`, `1828-1829`
- **Evidence:**
  ```python
  if width is None and (term.ostream_is_tty or term.supports_colors):
      width = yuio.term.get_tty_size(term.ostream, fallback=(theme.fallback_width, 24)).columns
  ```
  ```python
  self.width: int = max(width or theme.fallback_width, 1)
  ```
  ```python
  new_ctx.width = max(1, new_ctx.width - tree_indent)   # _LogTaskChannel._make_ctx
  ```
  `Indent` computes `max(1, ctx.width - indent_width)`; `Wrap`, `Hr`, `Md` use
  `self._width or ctx.width`; `yuio/cli.py` compares `ctx.width >= 50` and takes
  `min(ctx.width, 80)`. The theme JSON loader accepts `fallback_width` from
  `YUIO_THEME_PATH`. `yuio/doc.py`, `md.py`, `rst.py` internals were not traced.
- **Raised by:** structural-analyst S11; behavioral-analyst B-10, B-11.
- **Confidence:** Verified for the listed sites; `yuio/doc.py`, `md.py`, `rst.py`
  Unverified.
- **Bears on:** S-24, S-25, S-26, S-32.

### C-17: `ignore_suspended` threads through six layers but only `_TtyChannel` acts on it

- **Claim:** The flag travels from module `raw()` through `MessageChannelBase.raw`, the
  `_print` hook and four overrides. `MessageChannel._print` ignores it,
  `SuspendOutput._print` and `_LogTaskChannel._print` forward it, only
  `_TtyChannel._print` passes it to `_Output.print`. The question channel builds a fresh
  `_TtyChannel(..., ignore_suspended=True)` per call, and a test does the same.
- **Location:** `yuio/io.py:1266-1318`, `1639-1647`, `2524-2527`, `2864-2865`,
  `3093-3123`, `3216-3223`, `4232-4255`; `test/test_io.py:8692-8695`
- **Evidence:**
  ```python
  def _question_channel() -> MessageChannelBase:
      if _prompt_state() is _PromptState.FORCED:
          tty = yuio.term.get_tty()
          if tty is not None:
              return _TtyChannel(tty, ignore_suspended=True)
      return _TtyChannel(_output().term, ignore_suspended=True)
  ```
  ```python
  def _print(self, msg, ctx, *, ignore_suspended):      # _TtyChannel
      term = self.term
      _output().print(msg.as_code(term.color_support), term.ostream,
                      ignore_suspended=ignore_suspended)
  ```
  A bypassing write reaches the terminal before lines queued earlier, which are replayed
  on resume (K-11). The `MessageChannel` docstring spends `yuio/io.py:3014-3020`
  explaining when the flag does nothing.
- **Raised by:** structural-analyst S12; behavioral-analyst B-14, B-15;
  concurrency-analyst K-11.
- **Confidence:** Verified.
- **Bears on:** S-17, S-18, S-21, S-23.

### C-18: `SuspendOutput` is a channel bound to stderr, with an unguarded resume flag

- **Claim:** `SuspendOutput` subclasses `MessageChannelBase`, takes stderr's channel and
  its `Term`, and prints through that channel regardless of its own `term`. There is no
  stdout counterpart. `resume()` is a plain check-then-act on `self._resumed`, so two
  threads sharing one instance can both decrement the suspension counter.
- **Location:** `yuio/io.py:3156-3229`, `5096-5121`
- **Evidence:**
  ```python
  def __init__(self):
      channel = _stderr_channel()
      super().__init__(channel.term, ignore_suspended=True)
      self._channel: MessageChannelBase = channel
      self._resumed = False
      _output().suspend()

  def resume(self):
      if not self._resumed:
          _output().resume()
          self._resumed = True
  ```
  `_Output._suspend`/`_resume` are counted and locked; `_resume` clamps at zero and logs
  "unequal number of suspends and resumes".
- **Raised by:** structural-analyst S13; behavioral-analyst B-12; concurrency-analyst
  K-10.
- **Confidence:** Verified.
- **Bears on:** S-22.

### C-19: The output layer holds only writes to the task terminal's device, and drops queued lines for a dead destination

- **Claim:** `_emit_lines` queues a write only when suspended, not bypassing, and the
  destination is the same device as the task terminal. A wrapped standard stream is held
  through `_YuioOutputWrapper.writelines`, not through channel logic. Live writes have no
  error handling; replay on resume or stop swallows exceptions per destination.
- **Location:** `yuio/io.py:5004-5011`, `5073-5115`, `5241-5242`
- **Evidence:**
  ```python
  stream = _unwrapped(self._term.ostream if stream is None else stream)
  on_tasks = yuio.term._same_device(stream, _unwrapped(self._term.ostream))
  if self._suspended and not ignore_suspended and on_tasks:
      self._suspended_lines.append((list(lines), stream))
  else:
      if on_tasks:
          self._clear_tasks()
      stream.writelines(lines)
  ```
  The write happens under `_IO_LOCK`, so a stalled pipe stalls every other writer (K-9).
- **Raised by:** behavioral-analyst B-13, B-16, B-30; concurrency-analyst K-9.
- **Confidence:** Verified.
- **Bears on:** Cut for Scope.

### C-20: Logging `Handler` and `Formatter` are hard-wired to the global output term and theme

- **Claim:** `Formatter.formatMessage` calls `_make_repr_context()` with no arguments, so
  it formats against stderr's `Term` and the global theme. `Handler.emit` prints through
  `_output()` to `output.term.ostream`, has no `stream` parameter, and has no
  `try`/`except`, so a failure inside the output layer propagates out of `logging` calls.
- **Location:** `yuio/io.py:4792-4834`, `4837-4855`
- **Evidence:**
  ```python
  def emit(self, record: LogRecord):
      output = _output()
      output.print([self.format(record).rstrip() + "\n"], output.term.ostream)
  ```
- **Raised by:** structural-analyst S14; behavioral-analyst B-25, B-26, B-27.
- **Confidence:** Verified.
- **Bears on:** S-33.

### C-21: `yuio.dbg` reads private `yuio.term` globals, builds the output layer, and loses a whole section on error

- **Claim:** `_terminal()` accesses `yuio.io.stderr.term` (which builds the output layer)
  and four private globals by name. `print_report` wraps each collector in one
  `try`/`except`, so if `_build_output` raises the entire terminal section is replaced by
  a traceback, including items appended before the failure.
- **Location:** `yuio/dbg.py:285-324`, `394-436`
- **Evidence:**
  ```python
  term = yuio.io.stderr.term
  ...
  yuio.term.get_tty()
  report.items.append(("tty output", repr(yuio.term._TTY_OSTREAM)))
  report.items.append(("tty input", repr(yuio.term._TTY_ISTREAM)))
  report.items.append(("explicit colors", repr(yuio.term._EXPLICIT_COLOR_SUPPORT)))
  report.items.append(("colors", repr(yuio.term._COLOR_SUPPORT)))
  ```
- **Raised by:** structural-analyst S6; behavioral-analyst B-23, B-24.
- **Confidence:** Verified.
- **Bears on:** S-13, S-35.

### C-22: `_prompt_state` and `detect_ci` memoise without a lock, assuming stable inputs

- **Claim:** Both use an unlocked "racing threads compute the same answer" idiom. The
  answer is stable only while `sys.argv`, the env, `sys.stdin` and `orig_stderr()` do
  not change during evaluation. `_PROMPT_STATE` is reset in tests only through the
  `MonkeyPatch` context unwinding.
- **Location:** `yuio/io.py:1590-1597`; `yuio/term.py:487-503`; `test/conftest.py:400`
- **Evidence:**
  ```python
  def _prompt_state() -> _PromptState:
      global _PROMPT_STATE
      # No lock: racing threads compute the same answer.
      if _PROMPT_STATE is None:
          _PROMPT_STATE = _detect_prompt_state()
      return _PROMPT_STATE
  ```
- **Raised by:** concurrency-analyst K-7, K-14.
- **Confidence:** Verified.
- **Bears on:** S-16.

### C-23: One reentrant lock per module, with a documented channel-lock ordering

- **Claim:** `_IO_LOCK` is the only lock in `yuio/io.py`; `TaskBase._lock` and
  `_Output._stop_condition` are the same object. The per-channel `_write_lock` is always
  taken after `_IO_LOCK` is released, documented at the one place it matters.
- **Location:** `yuio/io.py:579`, `3052-3080`, `3476-3485`, `4252-4255`, `4896`
- **Evidence:**
  ```python
  # Outside `owner._lock` (the global output lock), so the channel's
  # write lock isn't taken under it.
  if not in_pane:
      self._channel._print(msg, ctx, ignore_suspended=ignore_suspended)
  ```
- **Raised by:** concurrency-analyst K-4.
- **Confidence:** Verified.
- **Bears on:** S-22.

### C-24: The background update thread reads term, theme and render context under `_IO_LOCK`; `_Output._term` is never reassigned

- **Claim:** `_bg_update` holds `_IO_LOCK` around each iteration and reads
  `self.theme.spinner_update_rate_ms`, `self._term` and `self.rc`; every mutator of
  `theme` and `rc` runs under the same lock. `_setup_sigcont` only works on the main
  thread and is retried on each call.
- **Location:** `yuio/io.py:4880`, `4906-4987`, `5054-5071`
- **Evidence:**
  ```python
  if threading.current_thread() is not threading.main_thread():
      # `signal.signal` only works on the main thread; retried next time.
      return
  ```
- **Raised by:** concurrency-analyst K-8.
- **Confidence:** Verified for the locking; real `SIGCONT` delivery Unverified.
- **Bears on:** S-15.

### C-25: The theme colour cache is an unsynchronised dict whose `None` sentinel doubles as a recursion guard

- **Claim:** One shared `Theme` instance serves every channel. `__get_color` writes
  `None` into `__color_cache[path]` before computing, and reads `None` as "recursive
  colour path". Two threads formatting through channels that share the theme can hit a
  false recursion warning and an uncoloured fragment.
- **Location:** `yuio/theme.py:883-884`, `1000`, `1020`, `1091-1117`
- **Evidence:**
  ```python
  self.__color_cache[path] = None
  ...
  warnings.warn(f"recursive color path {path!r}", RecursiveThemeWarning)
  return yuio.color.Color.NONE
  ```
- **Raised by:** concurrency-analyst K-12.
- **Confidence:** Verified.
- **Bears on:** Cut for Scope.

### C-26: A `MessageChannel` reads `self.term` twice per message with no synchronisation

- **Claim:** `raw()` reads `self.term` once to build the formatting context and
  `_print` reads it again to pick the stream and encoding; the docstring invites live
  reassignment of `term`.
- **Location:** `yuio/io.py:2504-2513`, `2867`, `3100-3104`
- **Evidence:**
  ```python
  Assign to it to re-target a channel that has its own destination, such as
  a :class:`MessageChannel`; the next message goes to the new terminal.
  ```
- **Raised by:** concurrency-analyst K-13.
- **Confidence:** Verified.
- **Bears on:** S-17.

### C-27: Test fixtures install and reset the exact global set, and tests reach private classes

- **Claim:** `setup_io` asserts before each test that nine `yuio.term` globals are at
  their initial values, sets them by hand from the `term` fixture, installs `_Output`
  and both channels directly through `_install_io_state`, and after the test stops the
  output, calls `_reset_terminal_resolution` and force-resets the wrap globals.
  `test_term.py:365-427` unit-tests the argv scanners; `test_io.py` constructs
  `_TtyChannel(..., ignore_suspended=True)`.
- **Location:** `test/conftest.py:145-161`, `252-436`; `test/test_term.py:365-427`,
  `888-940`; `test/test_io.py:8196-8700`
- **Evidence:**
  ```python
  assert yuio.term._TTY_SETUP_PERFORMED is False, "previous test didn't clean up"
  assert yuio.term._COLOR_POLICY_PERFORMED is False, ...
  yuio.term._TTY_OSTREAM = term.ostream
  yuio.term._TTY_ISTREAM = term.istream
  yuio.term._TTY_SETUP_PERFORMED = True
  yuio.term._COLOR_SUPPORT = term.color_support
  yuio.term._COLOR_POLICY_PERFORMED = True
  ```
- **Raised by:** structural-analyst S16; concurrency-analyst K-14.
- **Confidence:** Verified.
- **Bears on:** Change Units 3 and 4.

### C-28: Docs, examples and the bundled agent skill document the APIs being removed

- **Claim:** `term.terminal_theme` inside a `DefaultTheme` subclass is a worked example
  in the docs, the examples and the skill reference; `fallback_width`, `ignore_suspended`
  and the theme constructor callable are documented as stable surface; the skill states
  that `yuio.term` scans argv.
- **Location:** `examples/docs/themes_dynamic_colors.py:11-17`;
  `docs/source/by_example/themes.rst:35-41`, `101-121`;
  `docs/source/cookbook/print_to_file.rst:83-89`;
  `.agents/skills/yuio/references/theming.md:141-145`, `168`, `195-225`;
  `.agents/skills/yuio/references/io-output.md:57-78`, `233-300`, `336`;
  `.agents/skills/yuio/references/io-tasks.md:144`, `318`;
  `.agents/skills/yuio/references/app-cli.md:561-569`
- **Evidence:**
  ```python
  if not term.terminal_theme:
      return
  background = term.terminal_theme.background
  magenta = term.terminal_theme.magenta
  match term.terminal_theme.lightness:
  ```
- **Raised by:** structural-analyst S15; `docs/plans/term-object-model.md` (extension
  point note).
- **Confidence:** Verified.
- **Bears on:** S-27, S-29.

### C-29: Interrogation errors are swallowed and never retried; `get_tty` failures degrade silently except in Windows raw mode

- **Claim:** `_prepare_terminal_theme` catches any exception, logs it once, and sets the
  performed flag so no retry happens. `_question_channel` falls back to stderr's `Term`
  without notice when `get_tty()` returns `None`. On Windows `_enter_raw_mode` raises
  `RuntimeError` with no controlling input, which `_ask` does not catch.
- **Location:** `yuio/term.py:699-714`, `1239-1270`; `yuio/io.py:1639-1647`, `1770-1777`
- **Evidence:**
  ```python
  if _ISTREAM_HANDLE is None:
      _prepare_tty()
      if _TTY_ISTREAM is None:
          raise RuntimeError("can't enter raw mode: no controlling terminal input")
  ```
- **Raised by:** behavioral-analyst B-14, B-28, B-31.
- **Confidence:** Verified on Linux; the Windows raw-mode path Unverified.
- **Bears on:** Cut for Scope.

### C-30: The forced question channel prefers the controlling tty, and job-control tests depend on it

- **Claim:** Under `--interactive`, `_question_channel` asks on `get_tty()` when it
  exists, bypassing a redirected stderr. `docs/plans/term-object-model.md` records that
  `TestPromptsUnderJobControl`, `TestStoppingLooksPastTheImmediateParent` and their
  siblings in `test/test_io.py` fail if that preference is removed.
- **Location:** `yuio/io.py:1639-1647`; `test/test_io.py` (job-control classes)
- **Evidence:** see C-17's excerpt of `_question_channel`.
- **Raised by:** behavioral-analyst B-14; prior document.
- **Confidence:** Verified for the code; the test dependency is taken from the prior
  document and was not re-run.
- **Bears on:** S-23.

### C-31: Raw widget drivers take `yuio.io.stderr.term` and gate on `can_run_widgets`

- **Claim:** Scripts that drive widgets directly, such as `yuio/scripts/showkey.py`, get
  their terminal from the default stderr channel and check `Term.can_run_widgets`, not
  prompt state.
- **Location:** `yuio/scripts/showkey.py:33-56`; `yuio/widget.py:1492-1506`
- **Evidence:** `docs/plans/term-object-model.md`: "every raw-widget driver in the repo,
  including `yuio/scripts/showkey.py`, imports `yuio.io` and takes
  `yuio.io.stderr.term`, and the gate they consult is `Term.can_run_widgets`".
- **Raised by:** structural-analyst S1; prior document.
- **Confidence:** Verified.
- **Bears on:** Change Units (Unit 3): the examples and `showkey.py` move to `yuio.io.get_term()`.

## Findings No Agent Could Audit

- Windows console behaviour: VT mode enabling, `CONIN$`/`CONOUT$` opening, raw mode.
  Closing it needs a Windows runner; the code was read but not executed.
- Free-threaded CPython visibility guarantees for the double-checked-locking pattern.
  Closing it needs a `--disable-gil` build.
- `yuio/doc.py`, `yuio/md.py`, `yuio/rst.py` width arithmetic below the `Md`/`Rst`
  entry points. Closing it is a grep the builder of the width unit runs first.
