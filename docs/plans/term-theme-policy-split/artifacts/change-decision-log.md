# Change Decision Log: Term, theme and policy split

This file records every decision committed while planning the Term, theme and policy
split. The plan lives in [../change-plan.md](../change-plan.md). Evidence about the code
as it stands today lives in [current-state-findings.md](current-state-findings.md) as
numbered C-N findings. Decisions the operator took in conversation are quoted from
[scope-boundary.md](scope-boundary.md). Review findings are cited by the reviewer's own
IDs: JD-N (junior developer), R-N (risk analyst), TE (test engineer), OCE-N (on-call
engineer); their reports are summarised in the plan's Review Findings section. The
iterative review's findings are F-N in [review-findings.md](review-findings.md).

Code sketches in this file are for the reader. Comments inside them that cite a decision
or finding ID are annotations and are not carried into the implementation
(`CLAUDE.md`, comment etiquette rule 5).

## Trivial decisions

- D-18: `interactive()` reads the state — `_detect_prompt_state` takes the explicit
  interactive setting and the three stream facts (`istream_is_tty`, `ostream_is_tty`,
  `is_tty` for split devices) from the state's primary terminal instead of
  `yuio.term._explicit_interactive()` and raw stream predicates; the cached prompt state
  lives on the state, read and written under `_IO_LOCK` like the palette, because
  `setup(interactive=)` can now change its inputs after first use, which is what today's
  lock-free memo assumed away (C-22; review F15). The state is cheap (D-6), which is what
  the earlier document lacked when it wanted this single-sourcing. — Referenced in plan:
  Surface Delta (S-16).
- D-19: `YUIO_FORCE_FULL_TERM_SUPPORT` moves into the resolver — it forces `ANSI_TRUE`
  and unicode, exists for recording docs demos, and applies to the process's own
  terminals and the tty only, never to a terminal built over an arbitrary stream
  (operator: "should only force full support for default streams and tty, not arbitrary
  get_term_from_stream calls"). The resolver therefore returns a named pair,
  `_TermSupport(color_support, is_unicode)`, and the two stream constructors gain
  `is_unicode: bool | None = None`, `None` meaning detect from the stream as today, so
  the resolver's callers can pass the forced value through. The variable wins over the
  flag, as today. — Referenced in plan: Surface Delta (S-5).
- D-20: `_detect_color_support_from_env` stays private — `_resolve_term_support` is its
  only caller, and the stream constructors never call the resolver, so a terminal over
  an arbitrary stream never consults it; `True` on a constructor is plain `ANSI` (review
  F32, F61). — Referenced in plan: Surface Delta (S-8).
- D-21: `get_tty_ostream` and `get_tty_istream` stay public — `yuio.dbg` becomes their
  in-tree caller (D-16). — Referenced in plan: Surface Delta (S-6).
- D-22: The Windows VT flip stays inside the terminal functions — colour output on
  Windows needs it before anything else runs, so `get_term_from_stream` enables VT
  processing for a console stream, and `get_tty` does the same and opens the controlling
  terminal; those are their only side effects. — Referenced in plan: Surface Delta (S-5).
- D-23: `Handler.emit` gains no `try`/`except` — a raising theme raises out of a
  `logging` call today too, through a raising constructor, and the plan keeps that
  policy (D-28). — Referenced in plan: Surface Delta (S-33).
- D-24: The state's publish-before-flag order is pinned by behaviour, not by parsing
  source — `TestPublicationOrder` keeps checking `yuio.term` with its shrunken function
  set; a test in Unit 5 stubs the terminal query to raise while a `yuio.io.Handler` is
  attached to Yuio's logger and asserts the terminal palette is `None`, one warning was
  emitted and no recursion occurred. The AST walk cannot see attribute assignments on a
  dataclass (TE, R-7). — Referenced in plan: Change Units (Unit 5).
- D-25: The Python 3.10 slots wart is accepted — `slots=True` on the subclass re-declares
  inherited slot names on 3.10 only; four extra pointers on a handful of instances. —
  Referenced in plan: Surface Delta (S-2).
- D-26: Docs, examples and skill references change inside the unit that invalidates them
  — the root `conftest.py` runs Sybil over `examples/**/*.py` and `docs/source/**/*.rst`
  as part of `poe test`, and `examples/` is type-checked, so they cannot lag. —
  Referenced in plan: Change Units.
- D-27: Every unit adds its own 💥 entry under Unreleased in `CHANGELOG.md`, written
  around the observable (for example "output redirected to a file is no longer wrapped"),
  not the mechanism (R-2, R-3). — Referenced in plan: Change Units.
- D-31: `ask()` reads the prompt state once — it passes the state it decided on to
  `_prompt_io(prompt_state)`, so a `setup(interactive=...)` from another thread cannot split a
  question between a forced destination and a non-forced one (OCE-11). — Referenced in plan: Surface Delta (S-23).
- D-32: The forced question path builds one `_DisplayChannel` per question — it is reached
  only under `--interactive` with stderr redirected, the object holds no state, and the
  state cannot cache it without holding the controlling terminal's `Term` (JD-12). —
  Referenced in plan: Surface Delta (S-23).
- D-33: `poe doc` joins the per-unit green gate — Sybil runs code blocks but does not
  resolve Sphinx roles, and the build is nitpicky, so a dangling `:attr:` role after a
  removal fails only there (JD-15). — Referenced in plan: Change Units.
- D-34: `MessageChannel.from_stream` lands in Unit 4 — it needs the `color_support`
  argument that Unit 4 adds (JD-3). `yuio.io.get_term() -> InteractiveTerm` returns the
  state's primary terminal and lands in Unit 3 over `_output().term`. The operator had
  dropped it as unused and kept it on two grounds the review surfaced (F2): a widget
  driver needs the configured terminal, with the `--color` flag applied, which a
  `yuio.term` function cannot give, and needs it typed `InteractiveTerm`, which
  `yuio.io.stderr.term` is not. Confirmed by the operator. — Referenced in plan: Surface Delta (S-20, S-41).
- D-38: Unit 2 starts by cherry-picking `b21cc26` from `feat/string-table-colorable` — it
  fixes `_TextWrapper._append_word_with_breaks` never returning when the continuation
  indent is wider than the width, the loop the width unit edits, and it is the only
  change on that branch to pre-existing wrapping code; the branch's line-break fixes
  (`f6f7b11`, `472e259`) live in the table code the branch appends and stay with it. The
  table code assumes an integer width in four places, so whichever of the two lands
  second adopts the other's `None` and `MISSING` rules (operator's note). The pick
  conflicts on `main`: `docs/plans/yuio-string-source-bugs.md`, which the commit edits,
  no longer exists, and its hunk is dropped; `test/test_string.py` has an import-line
  clash; `yuio/string.py` merges clean (review F7). — Referenced in plan: Change Units (Unit 2).
- D-41: Internal names follow what the things are — `_IoState`/`_STATE`/`_state()` for
  the module's live state, `_configure()` for the private build-or-reconfigure step,
  `_Display`/`_display()`/`reconfigure()` for the task display, `_DisplayChannel` for the
  channel that prints through it, `bypass_suspension` for the display's print parameter,
  `stderr_term`/`stdout_term`/`color`/`interactive` for the state's fields, `_adapt_themes()`,
  `_PromptIo`/`_prompt_io()`, `_make_channel(term, display_ostream)`, `is_same_device`, and
  `TerminalPalette`/`query_terminal_palette`/`palette` for the terminal's own colours
  (operator: "TerminalTheme is confusingly close to Theme"). — Referenced in plan: Surface Delta (S-40).
- D-35: The state's base theme during Unit 4 comes from today's `load(term)` — the
  argument-free `load()` arrives with Unit 5; until then the state calls `load` with its
  primary term, exactly as `_build_output` does today (JD-3). — Referenced in plan: Change Units (Unit 4).

## Full decisions

### D-1: Term split shape

- **Question:** How is `Term` split so that output-only consumers stop carrying a fake
  input stream?
- **Decision:** Two frozen, slotted dataclasses, the second inheriting the first:
  ```python
  @dataclass(frozen=True, slots=True)
  class Term:
      ostream: TextIO
      color_support: ColorSupport = field(default=ColorSupport.NONE, kw_only=True)
      ostream_is_tty: bool = field(default=False, kw_only=True)
      is_unicode: bool = field(default=False, kw_only=True)
      # supports_colors, supports_colors_256, supports_colors_true: unchanged properties

  @dataclass(frozen=True, slots=True)
  class InteractiveTerm(Term):
      istream: TextIO
      istream_is_tty: bool = field(default=False, kw_only=True)   # isatty
      is_same_device: bool = field(default=False, kw_only=True)       # one file at both ends (D-37)

      @property
      def is_tty(self) -> bool: ...            # ostream_is_tty and istream_is_tty and is_same_device
      @property
      def can_run_widgets(self) -> bool: ...   # is_tty and color_support >= ANSI
  ```
  Generated signature of the subclass:
  `InteractiveTerm(ostream, istream, *, color_support=..., ostream_is_tty=..., is_unicode=..., istream_is_tty=..., is_same_device=...)`.
  `ostream_is_tty` and `istream_is_tty` are plain `isatty` facts (D-5). `color_support`
  and `is_unicode` describe the output stream; the docstring says so.
- **Rationale:** The consumer tally in C-1 shows output-only and input-needing consumers
  never overlap at a call site. A base class typed for the output side serves channels,
  contexts and logging; the subclass serves widgets, prompts and child processes.
- **Evidence:** C-1, C-6, C-7, C-31; operator decision 1 in `scope-boundary.md`. The
  architect executed the dataclass layout on CPython 3.10 and 3.14.
- **Behavior impact:** Changing. `Term` loses `istream`, `istream_is_tty`, `is_tty`,
  `can_run_widgets`, `terminal_theme`, `make_dummy`; in CI the tty flags now report the
  device fact rather than `False`, with the consequences D-5 enumerates. Operator: "Split
  Term into a base with ostream, ostream_is_tty, color_support, is_unicode, and an
  InteractiveTerm subclass".
- **Rejected alternatives:**
  - One output-biased type used for both ends — rejected because the input side would
    carry colour fields that mean nothing (`docs/plans/term-object-model.md` shape 1).
  - Output-only end object with `Term` keeping a raw `istream` — rejected because the
    operator chose the base-plus-subclass shape and it leaves `_ClosedIO` in place.
  - A third capability-only type — rejected because `Term(ClosedIO())` already serves
    the one capability-only caller (D-2).
- **Revisit criterion:** A third flavour of terminal appears, or a public API must accept
  a channel narrowed to `InteractiveTerm`.
- **Dissent (if any):** none.
- **Settles delta entry:** S-1, S-2, S-6, S-32
- **Dependent decisions:** D-2, D-5, D-6, D-12, D-36, D-37.
- **Referenced in plan:** Target State, Surface Delta (S-1, S-2, S-6, S-32).

### D-2: Capability-only repr context

- **Question:** How do `ReprContext.make_dummy` and its three callers build a context with
  no terminal once `Term.make_dummy` is gone?
- **Decision:**
  ```python
  @staticmethod
  def make_dummy(is_unicode: bool = True) -> ReprContext:
      return ReprContext(
          term=yuio.term.Term(yuio.util.ClosedIO(), is_unicode=is_unicode),
          theme=yuio.theme.Theme(),
          width=80,
      )
  ```
  `yuio.util.ClosedIO` is already public. Width 80 is what `theme.fallback_width` gave
  today. `yuio/cli.py:2138` keeps assigning `ctx.width = 60`;
  `yuio/ext/sphinx/autodoc.py:429` assigns `ctx.width = None` instead of `10000`.
- **Rationale:** `Term.make_dummy` lives in `yuio.term` but is consumed only by
  `yuio.string`; the dummy terminal is a repr-machinery detail and moves there.
- **Evidence:** C-6; `yuio/string.py:2311-2319` shows the theme is already the base
  `Theme()`.
- **Behavior impact:** Changing for `Term.make_dummy`'s removal; `str()` of colorized
  strings renders byte-identically because the width stays 80 and the theme stays the
  base theme.
- **Rejected alternatives:**
  - `make_dummy(width=...)` — rejected because two of three callers already assign
    `ctx.width` afterwards; one user for a knob.
- **Revisit criterion:** A fourth caller needs a different default width.
- **Dissent (if any):** none.
- **Settles delta entry:** S-3
- **Dependent decisions:** D-11.
- **Referenced in plan:** Surface Delta (S-3).

### D-3: Terminal palette leaves Term

- **Question:** Where does the controlling terminal's colour theme live, who asks for it,
  and which channels receive it?
- **Decision:** `Term.terminal_theme` is removed. `yuio.term` keeps `TerminalPalette`,
  `Lightness` and gains one public, uncached query:
  ```python
  def query_terminal_palette(term: InteractiveTerm, /) -> TerminalPalette | None
  ```
  It keeps the device guards (`term.is_tty`, `YUIO_DISABLE_OSC_QUERIES`, Windows VT mode,
  both ends in the foreground, canonical `sys.__stdin__` is a tty) and performs the OSC
  10/11/4 exchange. It does not cache, does not log, may raise, and its docstring says it
  writes escape sequences to the terminal, so a caller asks once. The io state (D-6)
  owns the policy guards and the one cached value:
  ```python
  # _IoState
  @property
  def palette(self) -> TerminalPalette | None:
      # lazy, backed by _palette and _palette_performed (D-6); value assigned, then
      # flag, under _IO_LOCK; the error is logged after the flag is set, so a
      # re-entrant call returns the cached None. Read by the push, so the query
      # runs inside setup() when setup is called and otherwise on the first use
      # of a default destination (operator: "at a predictable time")
      ...

  def _query(self) -> TerminalPalette | None:
      if self.stderr_term.color_support < ColorSupport.ANSI or yuio.term.detect_ci():
          return None
      tty = yuio.term.get_tty(color_support=self.color)
      if tty is None:
          return None
      if not yuio.term._same_device(self.stderr_term.ostream, tty.ostream):
          return None
      return yuio.term.query_terminal_palette(tty)
  ```
  `palette` is the one name for the value; the push in D-10 is its only reader. An
  earlier draft had a per-channel `_palette_for(term)` lookup, which D-10 superseded
  (review F11). The forced prompt channel carries the stderr channel's theme (D-12), so
  its column below follows stderr's. Worked example, on a terminal that answers OSC
  queries:
  | Invocation | Query runs | stderr channel | stdout channel | forced prompt on `/dev/tty` |
  | --- | --- | --- | --- | --- |
  | `prog` | yes | theme | theme | theme |
  | `prog >out` | yes | theme | none (a file) | theme |
  | `prog 2>log` | no | none (a file) | none | none |
  | `MessageChannel.from_stream(open("log", "w"))` | no | as above | as above | as above |
  The third row is a change from today's order-dependent snapshot (C-2), where stdout
  could receive a theme queried moments later.
- **Rationale:** The value describes one device. Stamping it on every `Term` gave file
  channels and foreign ttys a theme that was not theirs (C-2), and building a tty `Term`
  interrogated the controlling terminal even for a different device (C-3). Splitting
  "can this device tell me" (term) from "should I ask" (io) puts each guard with the code
  that owns the fact. The query is public because `TerminalPalette` is a public type and
  this is the one way to obtain one outside a theme; review JD-9 argued for private on
  the grounds that every in-tree reader is a `DefaultTheme` subclass, and the operator
  overrode that: "Agreed, make it public".
- **Evidence:** C-2, C-3, C-14, C-15, C-29; operator decision 2; reviews JD-6, JD-9, R-4,
  OCE-9, OCE-10.
- **Behavior impact:** Changing. `Term.terminal_theme` no longer exists; a channel over a
  tty that is not the controlling terminal gets no terminal palette; a file channel never
  triggers interrogation; with stderr redirected, nothing is queried and a stdout or forced
  prompt on the terminal is not adapted. Operator: "Remove terminal_theme from Term.
  yuio.term keeps TerminalPalette and an uncached query function; yuio.io queries it once
  for the primary destination, only when that destination is the same device as the
  controlling tty."
- **Rejected alternatives:**
  - Keep the field per term and cache only for the controlling terminal
    (`docs/plans/term-object-model.md` Phase 2 reframing) — rejected by the operator.
  - Eager interrogation when the state is built — rejected because
    `MessageChannel.from_stream(open("log"))` would still write OSC queries to the user's
    terminal (C-15 moved, not fixed).
  - A private query function — rejected by the operator; a public type with no public
    producer is the odder shape.
  - Comparing a channel's device against the controlling terminal directly, so a forced
    prompt under `2>log` gets a theme — rejected because the operator's rule queries only
    for the primary destination, and `2>log` already yields no theme today.
- **Revisit criterion:** A second consumer of the terminal palette outside `DefaultTheme`
  appears, or a user asks for the forced prompt to be adapted with stderr redirected.
- **Dissent (if any):** JD-9 (make it private); overridden by the operator.
- **Settles delta entry:** S-4, S-7
- **Dependent decisions:** D-6, D-9.
- **Referenced in plan:** Target State, Surface Delta (S-4, S-7).

### D-4: Colour policy resolution

- **Question:** Who resolves `--color`, `FORCE_COLOR`, `NO_COLOR` and device detection,
  who turns `True` and `False` into a colour level, and how does the result reach a
  `Term`?
- **Decision:** The environment is read in one private resolver, and which streams it
  applies to is decided by the resolver's callers; a stream constructor never reads it:
  ```python
  def _resolve_term_support(color_support: ColorSupport | bool | None, ostream: TextIO, /) -> _TermSupport
  # _TermSupport(color_support: ColorSupport, is_unicode: bool | None); YUIO_FORCE_FULL_TERM_SUPPORT wins first (D-19)
  def get_tty(*, color_support: ColorSupport | bool | None = None) -> InteractiveTerm | None
  def get_term_from_stream(ostream: TextIO, /, *,
                           color_support: ColorSupport | bool = ColorSupport.NONE,
                           is_unicode: bool | None = None) -> Term
  def get_interactive_term_from_streams(ostream: TextIO, istream: TextIO, /, *,
                           color_support: ColorSupport | bool = ColorSupport.NONE,
                           is_unicode: bool | None = None) -> InteractiveTerm
  ```
  For the resolver, `color_support=None` resolves per call, highest priority first: `NO_COLOR` or `FORCE_NO_COLOR` gives `False`; `FORCE_COLOR` gives
  `True`; otherwise the device is asked. Nothing is cached. An explicit value, or the
  value the environment resolved to, is applied by this table, where "detected" is
  `_detect_color_support_from_env()` over TERM and COLORTERM, raised to `ANSI_TRUE` when
  Windows VT processing is enabled:
  | `color_support` | output is a tty | output is not a tty |
  | --- | --- | --- |
  | `None` (device) | detected | `NONE` |
  | `True` | `max(ANSI, detected)` | `max(ANSI, detected)` |
  | `False` | `NONE` | `NONE` |
  | a `ColorSupport` | as given | as given |
  The two stream constructors never call the resolver: `True` is `ANSI`, `False` is
  `NONE`, a level is as given, the default is `NONE`, and `YUIO_FORCE_FULL_TERM_SUPPORT`
  does not reach them; the resolver applies it first, for its two callers (D-19).
  `allow_env_overrides` is
  deleted and nothing replaces it. The resolver is today's function reshaped to take the
  stream and drop its cache; it is the only reader of the four variables and has two
  callers: `get_tty`, for its own device, and `yuio.io`, which builds each of the state's
  terminals as
  ```python
  support = yuio.term._resolve_term_support(flag, ostream)          # ostream: orig_stderr() or orig_stdout()
  yuio.term.get_interactive_term_from_streams(ostream, sys.stdin,
                                              color_support=support.color_support, is_unicode=support.is_unicode)
  ```
  where the flag is what `setup(color=...)` received (a bare `--color` is `True`,
  `--color=ansi-true` is a `ColorSupport`) or `None`, and stores the flag on the state
  (D-36; reviews F20, F61). Both destinations get the same flag, so `--color=ansi-true`
  with stdout redirected still colours the file, and `FORCE_COLOR` with stdout redirected
  still gives the file at least ANSI, as today.
- **Rationale:** Today the policy is a hidden global applied to every term built by
  anyone (C-3, C-4), and the `bool` to level conversion lives in a function that also
  caches the result (JD-4); the reshaped function keeps the conversion and drops the
  cache. The environment variables describe this process's terminals, and which streams
  those are is process policy, so `yuio.io` decides where the resolver applies and
  `yuio.term` only answers what the environment says; an arbitrary stream has no terminal
  the environment could describe. This revises the wording of operator decision 6, "env
  vars resolved by io's setup, once": the operator chose this shape after review, and
  what decision 6 wanted, no argv and no policy inside `get_term_from_stream`, holds.
- **Evidence:** C-3, C-4, C-8, C-9; `yuio/term.py:663-678` for today's conversion
  (`True` becomes `max(ANSI, detected)` and the VT raise applies to `None` and `True`
  only); `yuio/term.py:947-969` for today's precedence; operator: "What if we keep things
  relevant to terminal on Term, even if it's inferred from env, but then we add
  get_stderr/get_stdin (which are similar to get_tty) that know about env, and keep
  get_term_for_stream for file streams that don't depend on env?"
- **Behavior impact:** Changing. A `Term` a user builds over an arbitrary stream is plain
  unless `color_support=` is given; the process terminals still honour the environment
  but see `--color` only as an argument; building a channel over a file no longer reads
  `sys.argv`. Operator: "--color and --interactive only make sense for ctty / default
  streams".
- **Rejected alternatives:**
  - Keep `allow_env_overrides` as an opt-in on `get_term_from_stream` — rejected because
    it would keep a policy global inside `yuio.term`, which decision 6 forbids.
  - Parse the environment variables in `yuio.io` itself — rejected because the VT raise
    and the variable parsing belong with the module that owns devices; io calls the
    resolver and passes only the level on.
  - `get_stderr` and `get_stdout` in `yuio.term`, reading `sys.stderr` and `sys.stdout`
    and resolving the environment — the shape after review round 1; rejected by the
    operator because term would read globals io replaces with its stdio wrappers, with
    nothing to coordinate the two (F2, F61).
  - Unwrapping the stdio wrapper through a named attribute — rejected by the operator as
    "a crutch that reveals a design mistake".
  - `color_support=None` on the stream constructors meaning "read the environment" —
    rejected by the operator as `allow_env_overrides` under a new spelling.
  - Convert `True`/`False` in `yuio.io` — rejected because the Windows VT raise for `True`
    would then be duplicated in two modules.
  - A public accessor for the resolved policy so a user-built channel can reuse it —
    rejected as YAGNI; `MessageChannel.from_stream(color_support=...)` covers the
    documented cookbook case with an explicit value.
- **Revisit criterion:** A user asks for a file channel that follows the app's colour
  policy without spelling the value.
- **Dissent (if any):** none.
- **Settles delta entry:** S-5, S-6, S-8, S-36
- **Dependent decisions:** D-6, D-7, D-8, D-13, D-36.
- **Referenced in plan:** Target State, Surface Delta (S-5, S-6, S-8, S-36).

### D-5: The CI rule moves to where tasks are drawn

- **Question:** Where does "we are in CI, so do not treat this as an interactive
  terminal" live once the tty flags become device facts, and what else read the old
  masked flag?
- **Decision:** The rule is applied in two places, both in `yuio.io`:
  ```python
  def _make_channel(term: Term, display_ostream: TextIO) -> MessageChannelBase:
      if (term.ostream_is_tty and not yuio.term.detect_ci()
              and yuio.term._same_device(term.ostream, display_ostream)):
          return _DisplayChannel(term)
      return MessageChannel(term)
  ```
  and `_Display._should_draw_interactive_tasks` gains `and not yuio.term.detect_ci()`.
  Every other reader of the flags now sees the device fact. The full reader list, from
  JD-1's grep: `MessageChannelBase.make_repr_context` (width measurement), `_wait_for_foreground`,
  `use_widget = term.can_run_widgets` in `ask` and `wait_for_user`, `_readline`'s echo
  handling, `RenderContext`, `Widget.run`, `yuio/scripts/showkey.py`, `yuio/dbg.py`.
  Outside a forced interactive run none of them is reachable in CI, because
  `_detect_prompt_state` returns `IN_CI` before they run. Under `--interactive` in CI on a
  real pty they now behave as on any terminal: the prompt is a widget rather than a plain
  read, input is echoed as on a terminal, a backgrounded process stops for the foreground,
  and the width is measured.
- **Rationale:** C-5 shows the two readers that decide channel kind and task drawing, and
  a third site that already checks CI. The operator placed the rule at task drawing. A
  forced interactive run is the user asserting someone is at the terminal, so treating
  the pty as a terminal there is consistent with the flag's meaning.
- **Evidence:** C-5, C-10; review JD-1.
- **Behavior impact:** Changing, in one corner: `prog --interactive` inside CI on a real
  pty runs widgets, echoes and may stop for the foreground where today it used a plain
  prompt. Channel kinds and task drawing are unchanged. The corner follows from operator
  decision 1 ("the 'not in CI' policy moves to the one place that acts on it (deciding
  whether tasks are drawn)"); it is listed in the plan's Behavior Changes so the operator
  can reverse it with one extra `not detect_ci()` in `_prompt_io` if unwanted.
- **Rejected alternatives:**
  - Keep the mask inside `get_term_from_stream` — rejected because it makes the flag a
    policy result, the confusion C-5 names.
  - Apply CI a third time in `_prompt_io` so a forced prompt in CI stays plain —
    rejected as contrary to the operator's placement; recorded as the one-line reversal.
- **Revisit criterion:** A CI user reports widget output in a forced interactive run.
- **Dissent (if any):** JD-1 flagged the reader tally as incomplete; the tally above is
  the corrected one.
- **Settles delta entry:** S-1, S-15
- **Dependent decisions:** D-6, D-16.
- **Referenced in plan:** Target State, Surface Delta (S-1, S-15), Risks.

### D-6: The io state

- **Question:** What holds the process-wide configuration, the default destinations, the
  channels and the task display, so that neither building a channel nor reading the
  theme builds the display, and so that one place keeps all of them consistent?
- **Decision:** A private dataclass in `yuio.io`, created lazily on first need under
  `_IO_LOCK` and published last; `_STATE` itself is read without the lock, while the
  channel accessors take it once per call (F51). It owns everything the module
  used to keep in globals:
  ```python
  @dataclass
  class _IoState:
      stderr_term: yuio.term.InteractiveTerm      # over orig_stderr() and sys.stdin; level from the resolver with the flag
      stdout_term: yuio.term.InteractiveTerm      # over orig_stdout() and sys.stdin; same
      color: ColorSupport | bool | None           # the flag as given; None = environment
      interactive: bool | None
      theme: yuio.theme.Theme                     # the base theme, not adapted
      stderr_channel: MessageChannelBase          # created once; updated in place by _adapt_themes
      stdout_channel: MessageChannelBase
      bypass_stderr: MessageChannelBase           # tty twin with the bypass flag, or the same object
      bypass_stdout: MessageChannelBase
      display: _Display | None = None              # the task display; built by _display() or setup
      # lazy, each behind its own flag under _IO_LOCK, value assigned before flag
      _palette: TerminalPalette | None = None     # behind the `palette` property (D-3)
      _palette_performed: bool = False
      _prompt_state: _PromptState | None = None   # also under _IO_LOCK (D-18)
      _themes_adapted: bool = False                      # the push in D-10 ran

  _STATE: _IoState | None = None

  def _state() -> _IoState: ...              # the universal accessor; builds with defaults on first need; never adapts (F8)
  def get_term() -> yuio.term.InteractiveTerm: ...   # public: _state().stderr_term (D-34)
  def _configure(*, theme, color, interactive) -> _IoState: ...   # build or reconfigure (D-7)
  def _display() -> _Display: ...                   # under the lock: run the push, THEN build if absent (F49)
  def _stderr_channel() / _stdout_channel() / _bypass_stderr_channel() / _bypass_stdout_channel()
      # the four doors to the channel fields; each runs the push first (F38, F48)
  ```
  Building the state: `get_interactive_term_from_streams` over the unwrapped streams,
  with the level the resolver gives for the flag and each stream (D-4),
  the base theme from `yuio.theme.load()` with today's fallback to `DefaultTheme()` when
  loading raises, four channels through `_make_channel(term, stderr_term.ostream)` and
  its bypass twin. A channel's kind is decided once: a later `setup` re-resolves colour
  over the same streams, and no device fact changes. Building the state must not build
  `_Display`, wrap stdio, open `/dev/tty`, interrogate the terminal, start the refresh
  thread, install a signal handler, or adapt themes; `_state()` builds and returns, and
  only `setup`, the two default-channel accessors and `_display()` run the push (F8). The display is built from `state.stderr_term` and
  `state.stderr_channel.theme` after `state._adapt_themes()`, assigned to `state.display` last.
  `yuio.io.stderr`, `stdout`, `get_theme()`, `MessageChannelBase.make_repr_context`,
  `interactive()`, `SuspendOutput` and `yuio.dbg` read the state. The four channel fields
  are read outside the push only through the four accessors `_stderr_channel()`,
  `_stdout_channel()`, `_bypass_stderr_channel()` and `_bypass_stdout_channel()`, the
  last two backing the `SuspendOutput` properties, each of which runs the push first, so `_prompt_io`,
  `Formatter` and `Handler.emit` cannot reach a channel before it is adapted (review
  F38). A display built re-entrantly during the first push, through a log handler
  reached from the palette query's warning, starts on the base theme and is re-themed
  when that push finishes, because the push ends by reconfiguring the display it finds
  (review F39). The module keeps `_IO_LOCK`, `_STATE`
  and the `_CURRENT_TASK` context variable and no other state.
- **Rationale:** C-15 shows that formatting one message on a log-file channel wraps the
  standard streams. Separating "what the defaults are" from "the task display" is
  decision 7 made concrete. Everything the state holds is built or reconfigured by one
  function, so keeping the display and the channels on it is what guarantees they agree
  (operator: "everything is built in a single function that configures things, maybe it
  makes sense to keep everything in one place"). The load fallback is carried from
  `yuio/io.py:626-629` because a state that raises is never published and every later
  entry retries and raises again (OCE-3).
- **Evidence:** C-10, C-14, C-15, C-21, C-22, C-27; operator decisions 6 and 7 and the
  ownership answers; reviews OCE-3, JD-11. The free-threaded build `3.14t` is already
  first in the tox matrix, so the publish-before-flag idiom the state inherits from
  `yuio.term` is already exercised without the GIL on every CI run.
- **Behavior impact:** Changing for side effects: `MessageChannel(...).info(...)`,
  `get_theme()` and `yuio.io.stderr` no longer wrap `sys.stdout`/`sys.stderr` or open
  the controlling terminal. Operator: "Building a MessageChannel or calling get_theme()
  must not build the output layer or wrap stdio".
- **Rejected alternatives:**
  - Keep `_OUTPUT` as a module global beside the state — rejected by the operator; one
    function builds both, so one object holds both.
  - Keep the module globals `_STDERR_CHANNEL`, `_STDOUT_CHANNEL`, `_PROMPT_STATE` beside
    a smaller state — rejected because tests and `setup()` would then reset two things
    instead of one (C-27).
  - A `width` field on the state — rejected because with `fallback_width` deleted and no
    `setup(width=)` it would hold a constant `None`.
  - Bypass twins on `_Display` — rejected; the display then knows about channels, and the
    twins are channels the state can own like the other two.
- **Revisit criterion:** `setup(width=)` is added, or a second process-wide default
  appears.
- **Dissent (if any):** none.
- **Settles delta entry:** S-11, S-13, S-14, S-38
- **Dependent decisions:** D-7, D-10, D-12, D-16, D-18, D-28, D-40.
- **Referenced in plan:** Target State, Surface Delta (S-11, S-13, S-14, S-38).

### D-7: setup re-applies configuration on every call

- **Question:** What does `setup()` do when Yuio has already been used, in particular
  when `App.run` passes a `--color` value after a message was printed at import time, and
  does `setup()` still build the task display?
- **Decision:**
  ```python
  def setup(
      *,
      theme: yuio.theme.Theme | None = None,
      color: ColorSupport | bool | None | yuio.Missing = yuio.MISSING,
      interactive: bool | None | yuio.Missing = yuio.MISSING,
      wrap_stdio: bool = True,
  ) -> None:
      state = _configure(theme=theme, color=color, interactive=interactive)
      display = _display()                    # built if absent
      if wrap_stdio:
          display.wrap_streams()
      display.ensure_bg_updates()
  ```
  For `color` and `interactive`: `MISSING` keeps the previous value, or autodetects when
  none is known; `None` sets autodetect explicitly; an explicit value sets it. `theme=None`
  keeps the previous theme, as today. `_configure` does the work under `_IO_LOCK`: it builds
  the state if absent; otherwise it re-resolves the two terms' colour over their own
  streams when `color` changed, sets the base theme, resets the `_themes_adapted` flag
  when `theme` or `color` changed, clears the palette memo when `color` changed and the
  prompt-state memo when `interactive` changed, and runs `_adapt_themes()` (D-10), which
  writes each channel's `term` and theme back to back and then, if `state.display`
  exists, calls:
  ```python
  def reconfigure(self, term: InteractiveTerm, theme: Theme) -> None:
      with _IO_LOCK:
          self._clear_tasks()            # 1. under the OLD term: the clear is gated on its capability
          self._term = term              # 2.
          self.theme = theme             # 3.
          self.rc = RenderContext(term, theme)                       # 4.
          self.__dict__.pop("_update_rate_us", None)                 # 5. cached tick rate
          self._update_tasks()           # 6. redraw under the new term
  ```
  with `state.stderr_term` and the stderr theme it pushed, the same pair the channels
  hold. `_configure` does not clear the channels' themes first: the push overwrites them,
  so a held channel reference renders with the previous adapted theme, not the base, for
  the duration of a reconfigure (review F37). `reconfigure` does not touch the suspension counter or the queued lines, the task
  tree, the background thread, the wrap state, or a widget that is currently running
  with its own render context; a `setup` from another thread while a widget draws is
  the same gap `set_theme` has today and is cut for scope (review CA-5). A message
  formatted on another thread during `_configure` reads `term` and `theme` without the
  lock and may pair the new terminal with the previous theme once; `setup` is not
  atomic, as its docstring says today (review F17). `setup()` is eager: it builds the display, wraps stdio
  when asked and starts background updates as today, keeping its role as the usual
  main-thread installer of the `SIGCONT` handler. `App.run` calls `setup` on every run
  with the scanned values.
- **Rationale:** Today the flag wins whenever it is read because argv is static.
  Re-applying keeps that guarantee for apps that print before `run`. The operator chose
  this shape. The state updates its channel objects in place so a reference someone
  kept to `yuio.io.stderr` sees the new terminal and theme, which is what today's
  per-message read of the global theme gave them. The clear-before-swap order matters
  because `_clear_tasks` is gated on `_should_draw_interactive_tasks`, which reads the
  current term; swapping first under `--no-color` would abandon a drawn task block
  (OCE-6). The tick-rate pop is the one side effect of the deleted `set_theme` that the
  prose omitted (OCE-5). The display is supplied its pair by the state rather than
  reading a channel, so the dependency points one way (operator: "If _Display keeps
  holding term and theme, then it shouldn't know about stderr channel").
- **Evidence:** C-10, C-24 (`_Display._term` is never reassigned today; `_bg_update`
  releases the lock only while sleeping, so a reload can interleave only between
  renders); operator answers; reviews OCE-5, OCE-6, OCE-7, JD-5, JD-14, R-9.
- **Behavior impact:** Changing. `setup` gains two knobs and now changes colour after
  first use. Operator, verbatim: "I'd say re-apply: app.run just calls setup and passes
  it inferred settings, and setup always overrides previous configuration if one was
  provided: setup(color=None) -> autodetect; setup(color=<explicit>) -> set color support
  explicitly; setup() -> use previous value; autodetect one if there is no previous value
  known. Same with interactive".
- **Rejected alternatives:**
  - Warn and ignore a late `color=` — rejected by the operator.
  - `None` as "not passed" — rejected because the operator wants `None` to mean
    autodetect, so a sentinel is needed; `yuio.MISSING` is the existing convention.
  - A lazy task display that `setup()` does not build — rejected because it would move
    the `SIGCONT` handler installation to whichever thread prints first and leave stdio
    unwrapped between `setup()` and the first message.
  - New channel objects on every `setup` — rejected because held references would go
    stale.
  - `_Display.reconfigure` reading the stderr channel — rejected by the operator; the state
    supplies both.
- **Revisit criterion:** A caller needs to change `wrap_stdio` after first use.
- **Dissent (if any):** none.
- **Settles delta entry:** S-12, S-15
- **Dependent decisions:** D-8, D-40.
- **Referenced in plan:** Target State, Surface Delta (S-12, S-15), Behavior Changes.

### D-8: argv scanning lives in yuio.app

- **Question:** Who reads `--color` and `--interactive`, and from where?
- **Decision:** The two scan loops, the flag constants, `_COLOR_SETTINGS`,
  `_INTERACTIVE_SETTINGS` and the two `_parse_*_setting` helpers move verbatim from
  `yuio/term.py` to `yuio/app.py` as:
  ```python
  def _prescan(args: list[str]) -> tuple[ColorSupport | bool | None, bool | None]
  ```
  `App.run` scans the `args` it was given (defaulting to `sys.argv[1:]` as today) and
  calls `yuio.io.setup(theme=self.theme, color=color, interactive=interactive, wrap_stdio=True)`.
  `_ColorOption` and `_InteractiveOption` keep validating, providing help and
  completions. No other module reads `sys.argv`.
- **Rationale:** C-9 shows the app's options are decorative and the real scan is
  duplicated inside `yuio.term`, kept in sync by a comment. Scanning `args` rather than
  `sys.argv` also makes `run(args=[...])` honour the flags it was handed.
- **Evidence:** C-9; `yuio/app.py:1246-1262`.
- **Behavior impact:** Changing. A script using `yuio.io` without `yuio.app` no longer
  gets colour from a `--color` on its command line; `run(args=...)` now honours flags in
  `args`. Operator: "[whether setup() without app still scans sys.argv] No".
- **Rejected alternatives:**
  - `setup()` scanning argv when called without arguments — rejected by the operator.
- **Revisit criterion:** A non-app entry point asks for flag handling.
- **Dissent (if any):** none.
- **Settles delta entry:** S-8, S-9
- **Dependent decisions:** none.
- **Referenced in plan:** Target State, Surface Delta (S-8, S-9).

### D-9: Themes adapt through for_term

- **Question:** How does a theme adapt to a terminal without being constructed per
  terminal, how does a subclass keep using `_set_color_if_not_overridden`, and how is a
  subclass kept from mutating the shared base theme?
- **Decision:** `for_term` always returns a plain copy:
  ```python
  class Theme(metaclass=_ThemeMeta):
      def for_term(self, term: yuio.term.Term,
                   palette: yuio.term.TerminalPalette | None, /) -> Self:
          return self.copy()

      def copy(self) -> Self:
          # Own copies of the three tables; the SAME colour cache and colour tree
          # objects as self; same __expected_source.
          ...
  ```
  Sharing the caches is safe without any flag because the tables are equal at copy time
  and every mutator invalidates by replacement, not in place: the three
  `self.__color_cache.clear()` sites in `yuio/theme.py` (lines 1000, 1020, 1195) become
  `self.__color_cache = {}`, and the colour tree is already popped from the mutating
  instance's `__dict__`. A mutation on either side gives that side a fresh cache and
  leaves the other's intact. Measured on the default theme, the three tables hold 275, 75
  and 74 entries and copy in about four microseconds, and D-10 makes that copy happen at
  most twice per `setup`. `_ThemeMeta` wraps a class's own `for_term` the way it wraps `__init__`:
  `__expected_source` is set to that class for the call and restored after, and the
  returned object is stamped with the caller's class so the subclass's own
  `_set_color_if_not_overridden` calls record the subclass. An override never needs a
  rule about `self`: it gets its copy from `super().for_term(...)` and mutates it.
  `DefaultTheme` loses its constructor argument and adapts in `for_term`: returns the
  copy untouched when `palette` is `None`, otherwise the copy with the `term/*`
  colours (gated on `term.supports_colors_true`) and the low-priority colours computed
  as today. `yuio.theme.load() -> Theme` takes no arguments and returns the base theme.
  `setup(theme=)` and `App.theme` take a `Theme` instance. The migrated extension point:
  ```python
  class MyTheme(yuio.theme.DefaultTheme):
      def for_term(self, term, palette, /):
          theme = super().for_term(term, palette)    # always a copy
          if palette is None:
              return theme
          ...
          theme._set_color_if_not_overridden("dark_magenta_bg", ...)
          return theme

  main.theme = MyTheme()
  ```
- **Rationale:** One theme per application, adapted per destination, is what the
  operator asked for. The metaclass already tracks which class set a colour; extending
  the wrapper to `for_term` keeps the override rule identical to `__init__` (C-12). The
  first draft returned `self` by default and asked overrides not to mutate it; the
  operator called that a dangerous API. Copy-on-write of the tables was considered next
  and dropped as too tricky under threads. Sharing only the caches needs none of that
  machinery, because the mutators already invalidate: the operator pointed out that
  switching the invalidation from `clear()` to replacement is the whole change.
- **Evidence:** C-11, C-12, C-13, C-14, C-28; operator: "What if instead of theme
  factory, we add method `Theme.for_term(Term, TerminalPalette | None)`, which returns
  `self` by default?" and later "I'd rather ensure that for_term always makes a cheap
  copy, and ensures that caches are preserved if copy is not mutated afterwards" and
  then "COW is tricky, esp. in multi-threaded environment ... Any way we can simplify
  things?" and "as long as both themes agree on their tables' contents, caches can be
  shared; change to a table fully resets cache"; review JD-7.
- **Behavior impact:** Changing. `DefaultTheme(term)`, `load(term, ctor)`, the callable
  theme argument and `main.theme = Theme` (a class) stop working; rendered colours for
  the same inputs are unchanged (C-11's pinned values, kept as literal hex constants in
  the rewritten tests, R-11).
- **Rejected alternatives:**
  - Keep the constructor callable and call it per channel — rejected by the operator.
  - Accept `type[Theme]` as well as an instance — rejected as a second shape for the same
    thing; changing five examples from `Theme` to `Theme()` is trivial.
  - Skip adaptation when `MessageChannel(theme=...)` is given — rejected because the
    extension point would silently not apply to the channels a user configured.
  - `for_term` returning `self` by default with a "do not mutate" rule for overrides —
    rejected by the operator as a dangerous API.
  - A copy-on-write copy sharing the tables until mutated — rejected by the operator as
    too tricky under threads for the saving it buys.
  - A copy with empty caches — rejected because sharing the caches is free once
    invalidation replaces instead of clears.
  - A private `_copy` — raised by the review as a YAGNI candidate with one caller;
    rejected because `for_term`'s contract is "always a copy", and an override that does
    not call `super()` needs the public method to honour it (review F23). `copy()` also
    carries a colour tree already computed on the source, which sits in the instance
    dictionary as a cached property (review F28).
- **Revisit criterion:** A theme needs an input `for_term` does not carry.
- **Dissent (if any):** none.
- **Settles delta entry:** S-10, S-14, S-27, S-28, S-29, S-30, S-31
- **Dependent decisions:** D-10, D-28.
- **Referenced in plan:** Target State, Surface Delta (S-10, S-14, S-27, S-28, S-29, S-30, S-31).

### D-10: The state adapts once and channels hold a theme or the base

- **Question:** Who calls `for_term`, when, and what theme does a channel use?
- **Decision:** Only the state calls `for_term`, in one push, at most twice per `setup`:
  ```python
  def _adapt_themes(self) -> None:
      with _IO_LOCK:                                    # self-locking: callers call it bare
          if self._themes_adapted:
              return
          self._themes_adapted = True                   # first: a for_term that reaches get_theme() sees the base
          try:
              stderr_theme = self.theme.for_term(self.stderr_term, self.palette)
              same = yuio.term._same_device(self.stdout_term.ostream, self.stderr_term.ostream)
              stdout_theme = stderr_theme if same else self.theme.for_term(self.stdout_term, None)
          except BaseException:
              self._themes_adapted = False              # loud every time, like a raising constructor today
              raise
          for channel in (self.stderr_channel, self.bypass_stderr):
              channel.term = self.stderr_term           # term and theme back to back
              channel._theme = stderr_theme
          for channel in (self.stdout_channel, self.bypass_stdout):
              channel.term = self.stdout_term
              channel._theme = stdout_theme
          if self.display is not None:
              self.display.reconfigure(self.stderr_term, stderr_theme)
  ```
  It runs from the four private accessors: `_stderr_channel()` and `_stdout_channel()`,
  which back `yuio.io.stderr`, `yuio.io.stdout`, `get_theme()`, `Formatter` and
  `Handler.emit`, and `_bypass_stderr_channel()` and `_bypass_stdout_channel()`, which
  back the `SuspendOutput` properties and `_prompt_io`; and from `_display()` and from
  `_configure`; never from `_state()` or a user channel, so a channel over a log file
  triggers no terminal query. It ends by reconfiguring the display it finds, so a
  display built re-entrantly while the push runs is re-themed before the push returns
  (review F39). The lock is inside the function
  so that a second thread arriving during a push waits for the adapted themes instead of
  reading the flag and formatting with the base (review F16). The push is the one writer
  of a default channel's `term` and `_theme`; the state writes those attributes directly
  because both classes live in `yuio/io.py` and `term` is already a documented settable
  attribute (review F24). A channel holds a theme or `None`:
  ```python
  @property
  def theme(self) -> Theme:
      return self._theme if self._theme is not None else _state().theme
  ```
  The state's four channels have one after the push; a user channel has one only if
  given, and an explicit `theme=` is final. A user with a custom terminal adapts a theme
  themselves: `theme=my_theme.for_term(term, yuio.term.query_terminal_palette(term))`.
  `get_theme()` is the stderr channel's theme after the push; during a reconfigure it is
  the previous adapted theme, since nothing clears it before the push overwrites it.
  Every `_print` override
  reads `ctx.term`, never `self.term`, so the term that formatted a message is the term
  it is written to.
- **Rationale:** Adapting per channel needed a memo to survive code that builds a channel
  per message, the memo needed weak keys on three objects, and the question of who owned
  the adapted themes had three answers. Adapting in the one place that builds the
  channels, and pushing the result into them, needs none of that: the default
  destinations are the only ones whose terminal Yuio knows anything about, and a channel
  someone builds over `yuio.io.stderr.term` bypasses the tty channel anyway. The
  same-device check runs once, in the push, not per message. Setting `_themes_adapted` before
  calling user code is the whole re-entrancy story: a `for_term` that calls `get_theme()`
  gets the base theme on the first push and the previous adapted theme on a reconfigure
  (the mistake C-14 records on the old callable). Reading `ctx.term` in `_print` closes C-26.
- **Evidence:** C-22, C-25, C-26; review JD-8; operator: "Maybe user-made channels should
  use state.theme always? ... who owns all of these themes? Right now, they're stored in
  io state and in _Display, and we also have to do this term-equality derivation...
  Looks like something is not right here" and "the only code that supplies theme to two
  message channels is setup, so it guarantees that all three stay in sync".
- **Behavior impact:** Changing in one respect: a channel built with an explicit `theme=`
  is used as given and no longer adapted. Otherwise preserving: the default destinations
  render as today, and a user channel over a file rendered with the base theme's colours
  before too, since a file has none.
- **Rejected alternatives:**
  - A per-channel cache tuple keyed on term and base — rejected because it does nothing
    for a channel built per message.
  - A process-wide memo keyed on `(base, term, terminal palette)` with weak keys — rejected
    by the operator as machinery to decide, per message, something only setup knows.
  - Picking a default channel's theme by term equality per message — rejected by the
    operator; the state pushes instead.
  - Adapting an explicit `theme=` on a user channel — rejected; the user adapts it if they
    want to, with the public query.
- **Revisit criterion:** A user asks for an adapted theme on a custom terminal without
  calling `for_term` themselves.
- **Dissent (if any):** none.
- **Settles delta entry:** S-11, S-13, S-14, S-17, S-19
- **Dependent decisions:** D-28.
- **Referenced in plan:** Target State, Surface Delta (S-11, S-13, S-14, S-17, S-19).

### D-11: Width is per destination and None means no wrapping

- **Question:** What replaces `Theme.fallback_width`, and what does an absent width mean?
- **Decision:** `ReprContext.width: int | None`; `None` disables wrapping. "Unset" is
  spelled `yuio.MISSING` wherever a site needs to tell "not given" from "unlimited",
  which the `Md` and `Rst` overload docstrings already advertise while their
  constructors, `Wrap`, `Hr`, `ReprContext`, `with_settings`, `str`, `repr`, `convert`
  and `MessageChannel` all default to `None` today (`yuio/string.py:2260-4007`,
  `yuio/io.py:3068`), as does `RenderContext.make_repr_context` (`yuio/widget.py:1085`).
  Every default that can inherit becomes `MISSING`, and an explicit `None` means
  unlimited; `ReprContext.__init__` keeps `None` because a bare context has nothing to
  inherit from, and `RenderContext.frame`'s `width` is a drawing-region size and is
  untouched (reviews F13, F36, F46). Rules per site:
  | Site | Rule |
  | --- | --- |
  | `ReprContext.__init__(width)` | default stays `None`; `None if width is None else max(width, 1)` |
  | `with_settings`, `str`, `repr`, `convert` | `MISSING` keeps the current width; `None` sets unlimited; an `int` clamps at 1; `_print`'s private parameter becomes `int \| None \| Missing` |
  | `Md`, `Rst`, `Wrap`, `Hr` own width | `ctx.width if self._width is MISSING else self._width`; the `or` idiom goes, because `MISSING` is false like `None`; the `__rich_repr__` sentinels on `Wrap` and `Hr` become `MISSING` |
  | `ColorizedString.wrap(width)` | accepts `None`; `width = sys.maxsize` at the top |
  | `Wrap`, `Indent` | inner width is `None` when the resolved width (the own-width row for `Wrap`, `ctx.width` for `Indent`) is `None`, else `max(1, resolved - indent)` (review F55) |
  | `Md`, `Rst` | resolve as `Wrap`; pass through `with_settings(width=...)`; `yuio.doc.Formatter.width` becomes `int \| None` and feeds `wrap` at its three reads |
  | `Hr` | `80` when the resolved width is `None` |
  | `_CliFormatter` (`yuio/cli.py:3335`, `3337`) | `None` becomes `80` before the `>= 50` and `min(w, 80)` arithmetic, so piped help wraps as today (argparse's convention; review F22) |
  | `_ShortUsageFormatter` (`yuio/cli.py:3761`) | `with_settings(width=None if ctx.width is None else ctx.width - 2)`, so the hint's own arithmetic survives a future removal of the clamp; today it renders its option help through a nested `_CliFormatter` over the same context (`yuio/cli.py:3762`), whose constructor clamps to 80 anyway, so the whole parse-error message wraps as today (reviews F43, F52; operator: the clamp stays because long help lines on a wide screen are hard to use) |
  | `_LogTaskChannel.make_repr_context` | subtract the tree indent only when width is not `None` |
  | `RenderContext.prepare` | `get_tty_size(term.ostream)`, whose own default is 80 by 24 |
  | `RenderContext.make_repr_context` | `width: int \| None \| Missing = MISSING`; frame width on `MISSING` |
  | `MessageChannelBase.make_repr_context` | `MISSING` measures a tty with `get_tty_size`'s default and gives `None` to a non-tty |
  `MessageChannel(width=...)` follows the last row. `Hr` and `ReprContext.make_dummy`
  keep their own literal 80 because they never measure. The theme JSON field
  `fallback_width` is deleted. There is no `setup(width=)`.
- **Rationale:** A wrap width is a property of the destination, not of a colour theme
  (C-16). The operator called `fallback_width` "a huge YAGNI" and chose unlimited width
  with `Hr` at 80.
- **Evidence:** C-16; the architect verified `yuio/doc.py` reads width only at its three
  `wrap` calls and `md.py`/`rst.py` do no width arithmetic, closing C-16's unverified
  clause.
- **Behavior impact:** Changing. Output to a file or pipe is no longer wrapped at 80 by
  default; a horizontal rule to a file is 80 wide; a terminal channel whose size cannot be
  measured wraps at 80 rather than at the theme's value (TE: the test that pinned 10
  changes to 80); an explicit `width=None` on the public wrappers and `MessageChannel`
  now means unlimited where it meant inherit; piped `--help` is unchanged. Operator: "I'm itching to delete fallback_width and allow unlimited
  width which simply disables wrapping. Hr() will have to fall back to 80".
- **Rejected alternatives:**
  - A large integer sentinel instead of `None` — rejected because `Hr` needs its own
    fallback regardless and the type would keep lying.
  - Unlimited width for piped help — rejected; `--help | less` is common, and one
    unbroken line per paragraph with the wide flag column is worse than today for no
    stated need (review F22).
  - `setup(width=)` — deferred as YAGNI.
- **Revisit criterion:** A user reports that redirected output is unwrapped and asks for
  a process-wide default.
- **Dissent (if any):** none.
- **Settles delta entry:** S-24, S-25, S-26, S-32
- **Dependent decisions:** none.
- **Referenced in plan:** Target State, Surface Delta (S-24, S-25, S-26, S-32), Change Units (Unit 2).

### D-12: Suspension bypass is private to the tty channel

- **Question:** How do prompts and `SuspendOutput` bypass a pause once `ignore_suspended`
  leaves the public channel API?
- **Decision:** `ignore_suspended` is removed from module `raw()`,
  `MessageChannelBase.raw()`, the `_ignore_suspended` attribute, `MessageChannel.__init__`
  and the `_print(msg, ctx)` hook. `_DisplayChannel(term, *, bypass_suspension=False, **kwargs)`
  keeps one private flag and passes it to `_Display.print(..., bypass_suspension=...)`. The state builds two bypass twins beside its
  default channels, and the push in D-10 gives a twin the same theme as its original:
  ```python
  def _bypass_twin(channel):
      if isinstance(channel, _DisplayChannel):
          return _DisplayChannel(channel.term, bypass_suspension=True)
      return channel        # a channel a pause never holds needs no twin
  ```
  The shortcut is safe because the stderr channel is a `_DisplayChannel` exactly when tasks
  can be drawn on it (D-5), so when the twin is plain there is nothing drawn to clear
  (OCE, checked). `SuspendOutput` is a plain context manager:
  ```python
  class SuspendOutput:
      def __init__(self): ...                 # _display().suspend(), last
      stderr: MessageChannelBase              # property -> _bypass_stderr_channel(), which runs the push
      stdout: MessageChannelBase              # property -> _bypass_stdout_channel()
      def resume(self): ...                   # under _IO_LOCK; idempotent
      def __enter__(self) -> Self: ...
      def __exit__(self, *exc): ...           # resume()
  ```
  Prompts, editors and shells get their destination and device from one private record,
  built from the prompt state the caller already decided on (D-31):
  ```python
  class _PromptIo(NamedTuple):
      channel: MessageChannelBase             # bypasses the pause
      term: yuio.term.InteractiveTerm         # the device the answer is read from

  def _prompt_io(prompt_state: _PromptState) -> _PromptIo:
      io_state = _state()
      if prompt_state is _PromptState.FORCED:
          tty = yuio.term.get_tty(color_support=io_state.color)
          if tty is not None:
              channel = _DisplayChannel(tty, bypass_suspension=True,
                                        theme=_stderr_channel().theme)      # runs the push
              return _PromptIo(channel, tty)
      return _PromptIo(_bypass_stderr_channel(), io_state.stderr_term)     # runs the push
  ```
  Both branches reach the channels through an accessor that runs the push, never
  through the state's fields, so a program whose first call is `ask()` renders with the
  adapted theme (reviews F38, F48).
  The forced channel carries the stderr channel's theme because today it renders with
  the adapted global theme, and the palette table in D-3 promises it one (review F10).
  An earlier sketch shadowed the parameter with the io state, which made the forced
  branch unreachable (review F9).
  `_LogTaskChannel` never bypassed (it forwarded a constant `False`) and only drops the
  parameter.
- **Rationale:** Suspension belongs to the display for the task terminal; only the
  tty channel prints through it (C-17). The public knob was documented mostly by
  explaining when it does nothing. The forced-prompt preference for the controlling tty
  is kept because job-control tests depend on it (C-30).
- **Evidence:** C-17, C-18, C-19, C-23, C-30; operator decisions 4 and 5 and the
  `o.stderr` answer; reviews JD-12, OCE-11.
- **Behavior impact:** Changing. `raw(ignore_suspended=...)` and
  `MessageChannel(ignore_suspended=...)` raise `TypeError`; `with SuspendOutput() as o:
  o.info(...)` becomes `o.stderr.info(...)`. Operator: "Should return both stdout/err.
  Maybe `with SuspendInput() as o: o.stderr.info()`?"
- **Rejected alternatives:**
  - A separate handle object returned by `__enter__` — rejected; `SuspendOutput` itself
    carries the two properties.
  - `MessageChannelBase` generic over its term type so the question channel's `term` is
    an `InteractiveTerm` — rejected; it ripples through every annotation in three
    modules for one private path, and pyright strict rejects narrowing the attribute in a
    subclass.
  - Twins built by `_Display` — rejected; the display then knows about channels (D-6).
  - Caching the forced-path channel on the state — rejected (D-32).
- **Revisit criterion:** A public caller needs a bypass channel outside a pause.
- **Dissent (if any):** none.
- **Settles delta entry:** S-17, S-18, S-21, S-22, S-23
- **Dependent decisions:** D-31, D-32.
- **Referenced in plan:** Target State, Surface Delta (S-17, S-18, S-21, S-22, S-23).

### D-13: MessageChannel takes a Term and offers from_stream

- **Question:** What does a `MessageChannel` accept, and how does a user build one over a
  raw stream?
- **Decision:**
  ```python
  class MessageChannel(MessageChannelBase):
      def __init__(self, term: yuio.term.Term, *,
                   theme: yuio.theme.Theme | None = None,
                   multiline: bool | None = None, highlighted: bool | None = None,
                   max_depth: int | None = None,
                   width: int | None | yuio.Missing = yuio.MISSING): ...

      @classmethod
      def from_stream(cls, ostream: TextIO, /, *,
                      color_support: ColorSupport | bool = ColorSupport.NONE,
                      **same keyword arguments as __init__) -> Self:
          return cls(yuio.term.get_term_from_stream(ostream, color_support=color_support), ...)
  ```
  The `TextIO` overload of `__init__` and `_as_term` are deleted.
- **Rationale:** The operator asked for a `Term` constructor with a classmethod as sugar.
  `color_support=` on the classmethod is the one-call replacement for the cookbook's
  "build the Term yourself with `allow_env_overrides=True`" (C-4).
- **Evidence:** C-4, C-15; operator: "Or maybe it should accept Term, with class method
  as sugar over MessageChannel(get_term_for_stream(s), **kwargs)".
- **Behavior impact:** Changing. `MessageChannel(some_stream)` raises `TypeError`;
  `MessageChannel.from_stream(some_stream)` is the replacement.
- **Rejected alternatives:**
  - Keep the `Term | TextIO` union — rejected by the operator.
- **Revisit criterion:** none foreseen.
- **Dissent (if any):** none.
- **Settles delta entry:** S-19, S-20
- **Dependent decisions:** D-34.
- **Referenced in plan:** Surface Delta (S-19, S-20).

### D-14: Log records go through the stderr channel

- **Question:** Which term, theme and width do `Formatter` and `Handler` use, and which
  suspension rule?
- **Decision:** `Formatter.formatMessage` and `formatStack` build their context with
  `_stderr_channel().make_repr_context()`. `Handler.emit` prints through
  `_stderr_channel()`, so a record follows the same term, width, theme and pause rule as
  `yuio.io.stderr`. No `stream` parameter is added (D-23 and Deferred).
- **Rationale:** Decision 9 says logging follows the same rules as channels. Today a
  record always goes through the output layer and is held during a pause even when
  stderr is a file and `yuio.io.stderr` is not held, the inconsistency the `SuspendOutput`
  docstring apologises for (C-20).
- **Evidence:** C-15, C-20; review OCE-1.
- **Behavior impact:** Changing. When stderr is not the task terminal, a `SuspendOutput`
  no longer delays log records; when it is, nothing changes. Operator decision 9:
  "Logging Formatter/Handler follow the same rules for term and width as channels".
- **Rejected alternatives:**
  - `Handler(channel=...)` — deferred as YAGNI; one caller.
- **Revisit criterion:** A second destination for log records is requested.
- **Dissent (if any):** none.
- **Settles delta entry:** S-33
- **Dependent decisions:** D-28.
- **Referenced in plan:** Surface Delta (S-33).

### D-16: dbg reads the state and survives a broken io layer

- **Question:** How does the bug report describe the terminal without building the output
  layer or reading `yuio.term` privates, and how does it stay useful when io is broken?
- **Decision:** `_terminal()` resolves the state once into a local inside one
  `report_exc` group, so a state that cannot be built costs one line; the remaining
  groups read the local and are each guarded too. It reports, per destination, the
  resolved colour level (`stderr_term.color_support`, `stdout_term.color_support`) and the policy
  value the state holds, the interactive setting, whether a terminal palette was found
  (its own guard, because it may do I/O), and the tty handles from
  `yuio.term.get_tty_ostream()` / `get_tty_istream()`. The other collectors do not touch
  `yuio.io` or `yuio.term` and need no change.
- **Rationale:** C-21 shows the report builds the output layer and loses a whole section
  on one exception. The state is cheap by construction (D-6). Reporting the policy value
  alone would print `None` in the common case and lose the level in force (R-5); resolving
  the state once avoids N identical tracebacks when it cannot be built (OCE-8).
- **Evidence:** C-21; `yuio/dbg.py:147-155` for `report_exc`; reviews R-5, OCE-8, JD-13.
- **Behavior impact:** Changing for the report's content: the tty lines show device facts
  in CI, and the colour lines show per-destination levels beside the policy value.
  Operator decision 10: "yuio.dbg follows the moved policy and must stay usable when the
  io layer is broken".
- **Rejected alternatives:**
  - Keep reading `yuio.term` privates — rejected; they no longer exist.
  - Per-group state reads — rejected; N failures for one cause.
- **Revisit criterion:** none.
- **Dissent (if any):** none.
- **Settles delta entry:** S-35
- **Dependent decisions:** none.
- **Referenced in plan:** Surface Delta (S-35).

### D-17: Unit order

- **Question:** In what order do the units land so that each leaves the suite green?
- **Decision:** 1 Suspension (with the `Formatter` half of the logging change), 2
  Width, 3 Term split (with `get_term` and `_prompt_io` over the old output layer), 4
  Policy and the io state (with `from_stream` and the channels' theme field; the palette
  globals and today's interrogation stay so that `DefaultTheme(term)` keeps adapting), 5
  Terminal palette and `for_term` (with the `TerminalPalette` rename, the push taking over
  the terminal assignment and the display reconfigure from `_configure`, and the palette
  globals' removal), 6 Logging, 7 dbg.
  Units 1 and 2 are independent of everything. Width precedes the Term split because
  `ReprContext.make_dummy` is touched by both and needs its literal width before
  `Term.make_dummy` goes. Units 4 and 5 need 3; 5 needs 4; 6 needs 5; 7 needs 5
  because the bug report says whether a palette was found (review F1, F3, F4, F5, F6). The green
  gate for every unit is `poe test`, `poe lint`, the three type checkers and `poe doc`
  (D-33).
- **Rationale:** The operator suggested 5 and 4 first, then 1, then 6+2+3+7 together. The
  architect split the last block in two because the state and the policy move are green
  on their own, and a single unit would put a very large diff across nine modules with no
  green checkpoint. Unit 3 is the one every later unit builds on, so it carries the
  most review (R-1).
- **Evidence:** C-6, C-16; architect's dependency analysis; reviews JD-3, R-1.
- **Behavior impact:** not applicable.
- **Rejected alternatives:**
  - One unit for decisions 6, 2, 3 and 7 — rejected for the reason above.
  - `from_stream` in Unit 3 — rejected because its `color_support` argument arrives with
    Unit 4 (D-34).
- **Revisit criterion:** A unit turns out not to be green on its own.
- **Dissent (if any):** none.
- **Settles delta entry:** —
- **Dependent decisions:** D-34, D-35.
- **Referenced in plan:** Change Units.

### D-28: A failing for_term raises

- **Question:** `for_term` is user code. What happens when it raises, and what happens
  when it calls back into `yuio.io`?
- **Decision:** It raises through. The push in D-10 resets its flag on the way out, so
  the next message to a default destination runs `for_term` again and raises again, and
  the default channels never silently settle on the base theme. Nothing catches it: not
  the channel, not `Handler.emit`, not the display. A `for_term` that calls `get_theme()`
  gets the base theme on the first push, because the push sets `_themes_adapted` before
  calling user code and the default channels have no theme of their own until it
  finishes; on a reconfigure the channels keep the previous adapted theme until the push
  overwrites it, so the re-entrant call sees that (review F37).
- **Rationale:** This is today's policy for user-supplied theme code: `yuio/io.py:623`
  says "A caller-supplied constructor is allowed to raise", and a raising constructor
  raises out of every attempt because nothing is published. A guard that degrades to the
  base theme with one warning would hide the bug in a theme its author never sees fail.
  The exposure through `logging` is unchanged: a raising constructor reaches
  `Handler.emit` today with no `try`/`except` either (C-20). The re-entrancy case costs
  nothing beyond the flag order.
- **Evidence:** C-14, C-20; `yuio/io.py:623`; reviews OCE-1, OCE-2; operator: "are you
  sure we need to swallow errors for for_term at all?"
- **Behavior impact:** Preserving. A raising theme raises, as a raising constructor does
  today.
- **Rejected alternatives:**
  - Catch in the adaptation helper, log once and fall back to the base theme — the plan's
    earlier shape (OCE-1); rejected by the operator as a new policy that hides bugs.
  - `try`/`except` in `Handler.emit` — deferred (D-23).
  - An in-progress marker carrying the thread id — rejected; the flag order gives the
    re-entrant case the base theme, and a concurrent call cannot happen under the lock.
- **Revisit criterion:** A user asks for a theme failure to degrade rather than raise.
- **Dissent (if any):** OCE-1 recommended the guard; overridden by the operator.
- **Settles delta entry:** S-11
- **Dependent decisions:** D-23.
- **Referenced in plan:** Target State, Surface Delta (S-11).

### D-36: The process's terminals belong to the io state

- **Question:** How does a caller get a terminal for stderr, stdout or the controlling
  tty, why not one overloaded `get_term_from_stream`, and who may read the environment?
- **Decision:** Three functions in `yuio.term`, no overloads, and none of them reads
  `sys.stdout` or `sys.stderr`:
  ```python
  def get_tty(*, color_support=None) -> InteractiveTerm | None      # /dev/tty; None if absent or split
  def get_term_from_stream(ostream, /, *, color_support=ColorSupport.NONE, is_unicode=None) -> Term
  def get_interactive_term_from_streams(ostream, istream, /, *,
                                        color_support=ColorSupport.NONE, is_unicode=None) -> InteractiveTerm
  ```
  `get_tty` opens a device of its own and resolves its colour through
  `_resolve_term_support` (D-4). The other two wrap arbitrary streams, take a level or a
  `bool`, read nothing, and the second computes `is_same_device` (D-37). The process's
  stderr and stdout terminals are the io state's: it reads the unwrapped streams, calls
  the resolver with the flag, and builds them with the second function; it is the only
  reader and the only writer of those two globals, so the stdio wrap needs no
  coordination, and `yuio.io.get_term()` is the public way to get the one Yuio prints to
  (D-34). Tests and the widget doctests keep building the dataclass directly, so the
  docs build does not read the environment (review F40). The review raised the second
  function's public name as a YAGNI candidate with no in-tree caller; it stays public
  because the operator asked for it by name ("What about split terminal, do we want to
  check for it in get_interactive_term_from_stream?") and because `is_same_device`
  cannot be filled from outside the package without it (review F23).
- **Rationale:** The environment describes this process's terminals, and which streams
  those are is process policy, so the module that owns policy decides where the
  resolver applies and the module that owns devices only answers what the environment
  says. Review round 1 had put `get_stderr` and `get_stdout` in `yuio.term`, reading
  `sys.stderr` and `sys.stdout`; those are the globals `yuio.io` replaces with its stdio
  wrappers, the two modules had no way to coordinate, and a terminal built after `setup`
  would have written into the task display (F2). The operator rejected unwrapping through
  an attribute as a crutch and a `None`-means-environment argument as
  `allow_env_overrides` respelled, and chose the split above (F61). One overloaded
  function returning two types was the plan's first draft; the operator asked why, and
  there was no reason.
- **Evidence:** C-3, C-4, C-10; `yuio/io.py:803-830`, `5236-5242`; review F2; operator:
  "I'd split, why overload one function?", "yuio.term uses global stderr streams, but
  yuio.io mutates them, and they don't coordinate", and "apply that shape".
- **Behavior impact:** Preserving for the default destinations, which resolve as today
  with the flag as an argument. Changing for `get_term_from_stream` (S-5).
- **Rejected alternatives:**
  - One `get_term_from_stream` with an interactive overload — rejected by the operator.
  - `get_stderr` and `get_stdout` in `yuio.term` over `sys.stderr` and `sys.stdout` —
    rejected by the operator: term would read what io mutates.
  - Unwrapping the stdio wrapper through a named attribute — rejected by the operator as
    a crutch that reveals the design mistake.
  - `color_support=None` on the stream constructors meaning "read the environment" —
    rejected by the operator as `allow_env_overrides` under a new spelling.
  - A public resolver — rejected; both callers are in-tree, and a public one reopens the
    door the split closes (D-4's revisit criterion names the trigger).
  - An input-only object from a `get_stdin` — rejected; there is no input-only type, and
    the pair is what prompts and widgets consume.
  - No public constructor for an arbitrary pair — the plan's first draft; dropped when
    the operator asked where it went, because `is_same_device` needs the private
    comparison.
- **Revisit criterion:** none foreseen.
- **Dissent (if any):** none.
- **Settles delta entry:** S-5, S-36, S-37
- **Dependent decisions:** D-6.
- **Referenced in plan:** Target State, Surface Delta (S-5, S-36, S-37).

### D-37: One device is a stored fact

- **Question:** How does an `InteractiveTerm` know that its two ends are the same terminal,
  so that `can_run_widgets` is not optimistic on a split pair?
- **Decision:** A third independent field, `is_same_device: bool`, the `fstat` comparison of
  the two streams and nothing more. `is_tty` is derived as
  `ostream_is_tty and istream_is_tty and is_same_device`, and `can_run_widgets` from that.
  The process-terminal functions compute it; a hand-built terminal states it; the
  `make_term` fixture sets it once.
- **Rationale:** With stderr on one terminal and stdin on another, both tty flags are
  true but a widget would read keys nobody types and a query would time out. Today the
  prompt path catches this with its own `_same_device` check and `get_tty()` returns
  `None`, but a raw widget driver gating on `can_run_widgets` gets no warning. A stored
  `is_tty` was considered and dropped because it bundles invariants against the other
  two flags; a single fact per field keeps the type honest. Computing it as a property
  would `fstat` per prompt and would break every test whose mock input and output back
  onto different temp files.
- **Evidence:** C-5, C-30; `yuio/io.py:1616` for today's split-device check; operator:
  "Not sure about is_tty field, feels like it carries too much invariants".
- **Behavior impact:** Changing in one corner: `can_run_widgets` is false for a
  terminal pair that are different devices, where today it is true.
- **Rejected alternatives:**
  - A stored `is_tty` — rejected by the operator.
  - A property calling `_same_device` on the fly — rejected for the test and hot-path
    reasons above.
  - Leave the type alone and keep the checks in the prompt path — rejected because widget
    drivers outside the prompt path stay optimistic.
- **Revisit criterion:** none foreseen.
- **Dissent (if any):** none.
- **Settles delta entry:** S-2, S-37
- **Dependent decisions:** D-18.
- **Referenced in plan:** Target State, Surface Delta (S-2, S-37).

### D-40: The wrap state belongs to the display

- **Question:** Where do `_STREAMS_WRAPPED`, `_ORIG_STDOUT` and `_ORIG_STDERR` live once
  the module keeps no state but the lock and the state?
- **Decision:** On `_Display`. A wrapper exists only to route writes into the display,
  wrapping happens when the display is built by `setup` or by `wrap_streams()`, and
  `stop()` restores. `_Display.wrap_streams()` and `restore_streams()` are methods with
  the two original streams as attributes; the five public module functions keep their
  signatures and forward: `wrap_streams()` builds the display if absent and wraps,
  `restore_streams()` and `streams_wrapped()` act on the display when one exists and are
  a no-op or `False` otherwise, `orig_stderr()` and `orig_stdout()` return the display's
  saved stream while wrapped and the current `sys` stream otherwise.
- **Rationale:** The three names were the odd ones out among the module's globals, and
  they describe a property of the display. With them moved, the two conftests reset one
  state instead of eleven names across two modules (C-27).
- **Evidence:** C-10, C-27; `yuio/io.py:803-861`; operator: "which globals are left in
  io? _IoState and _Display?" and agreement to the move.
- **Behavior impact:** Preserving; every public function answers as today.
- **Rejected alternatives:**
  - Wrap state on the state — rejected; the state is cheap by contract and must not
    wrap, and the wrappers cannot exist without the display.
- **Revisit criterion:** none foreseen.
- **Dissent (if any):** none.
- **Settles delta entry:** S-15, S-38, S-39
- **Dependent decisions:** none.
- **Referenced in plan:** Target State, Surface Delta (S-15, S-38, S-39).

### D-42: A channel builds its own rendering context

- **Question:** Do channel message methods still accept a caller-built `ReprContext`, and
  who builds the context a message is rendered with?
- **Decision:** No `ctx=` on any channel message method, on `raw()`, or on the
  module-level `raw()`. `MessageChannelBase.make_repr_context()` builds the context from
  the channel's own terminal, theme and width rule, every message method calls it, and a
  subclass that wants a different context overrides it. The `_make_ctx(ctx)` hook and the
  module-level `_make_repr_context(term=, theme=, ...)` do not exist:
  ```python
  class MessageChannelBase:
      def make_repr_context(self) -> ReprContext:
          term = self.term
          width = (yuio.term.get_tty_size(term.ostream).columns   # default fallback: 80 by 24
                   if term.ostream_is_tty else None)
          return ReprContext(term=term, theme=self.theme, width=width)

  class MessageChannel(MessageChannelBase):
      def make_repr_context(self) -> ReprContext:
          # the same, with multiline, highlighted, max_depth and an explicit width applied

  class _LogTaskChannel(MessageChannelBase):
      def make_repr_context(self) -> ReprContext:
          ctx = super().make_repr_context()
          # narrow ctx.width by the tree indent when it is not None
  ```
- **Rationale:** The parameter is from before channels owned a destination: a context
  built elsewhere was the way to format for one place and print on another. Today the
  only forwarder is the module-level `raw()`, one test passes a foreign context, and one
  test exercises the hook; every other `ctx=` in the package belongs to `colorize` or a
  widget. A channel has its terminal, its theme and its settings, so it can build the
  context itself, and the module function that existed to fill in defaults from the
  display has nothing left to fill in (operator: "This is a leftover from before we had
  tty channels, we can drop this now").
- **Evidence:** `yuio/io.py:1317` (the one forwarder), `2867`, `2931`, `4204-4212`;
  `test/test_io.py:7941`, `8094-8101`; C-15.
- **Behavior impact:** Changing. `channel.info(..., ctx=...)` and `raw(ctx=...)` raise
  `TypeError`; a subclass narrowing its context overrides `make_repr_context`.
- **Rejected alternatives:**
  - Keep `ctx=` for a caller that formats once and prints on several channels — rejected;
    no such caller exists in the tree, and the settings a caller would put in a context
    belong on the channel.
- **Revisit criterion:** A caller needs one rendered message on several destinations
  with settings none of the channels has.
- **Dissent (if any):** none.
- **Settles delta entry:** S-17, S-18, S-24
- **Dependent decisions:** none.
- **Referenced in plan:** Surface Delta (S-17, S-18, S-24).
