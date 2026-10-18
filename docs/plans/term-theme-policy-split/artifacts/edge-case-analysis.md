# Edge Case Analysis: term/theme policy split (colour, interactivity, theme adaptation)

## Scope

Branch `feat/term-theme-policy-split` (repo `/home/taminomara/p/yuio`), diffed against
`main` (51 files, ~9.8k lines). Analysis focused on the file list given by the caller:
`yuio/app.py`, `yuio/cli.py`, `yuio/dbg.py`, `yuio/io.py`, `yuio/parse.py`,
`yuio/string.py`, `yuio/term.py`, `yuio/theme.py`, `yuio/widget.py`.

Read in full: `yuio/term.py`, `yuio/app.py`, `yuio/theme.py`. Read the relevant sections
(via targeted `grep`/offset reads) of: `yuio/io.py` (`_IoState`, `setup`/`_configure`,
`MessageChannelBase`/`MessageChannel`/`_DisplayChannel`, `SuspendOutput`, `_Display`,
`_YuioOutputWrapper`), `yuio/string.py` (`ReprContext`, `_TextWrapper`, `Indent`/`Wrap`/`Hr`),
`yuio/parse.py` (`_CodeRenderer`), `yuio/cli.py` (`_CliFormatter`, flag/abbreviation
resolution), `yuio/dbg.py` (bug-report terminal collector), `yuio/widget.py` (width-related
diff only, since the branch's changes there are typing/doc-only).

Cross-checked every finding against existing tests (`test/test_app.py`, `test/test_io.py`,
`test/test_theme.py`, `test/test_string.py`, `test/test_term.py`) by reading assertions, not
just test names.

Git history: the branch is a stack of 10 commits (`b7513fe`..`7c2a423`) building the
`Term`/`InteractiveTerm` split, the `yuio.io` colour/interactivity/theme state, and the
`_prescan` mechanism. `main` was used as the diff base per the task; no additional
history beyond that was needed.

## Summary

Analyzed the `Term`/`InteractiveTerm` split, the new `yuio.io` colour/interactivity/theme
state machine, the `App`-level `--color`/`--interactive` prescan, and per-destination width
handling (`int | None`) across `string.py`/`parse.py`/`cli.py`. The most consequential
finding is that `App.run()` calls `yuio.io.setup()` before entering its own `try/except`,
so a custom `Theme.for_term()` override that raises — a documented, real extension point,
newly capable of running synchronously during `setup()` in this branch — escapes every one
of `App`'s error handlers and crashes with a raw traceback instead of a controlled exit
code; this path has zero test coverage at the `yuio.app` layer. A second finding shows the
new `_prescan()` matches `--color`/`--interactive` by raw string content anywhere in argv,
with no awareness of the real parser's subcommand-flag-shadowing rule, so a subcommand field
that happens to be named/aliased `--color`/`--interactive` can have its own values silently
reinterpreted as the global colour/interactivity setting. Several other width- and
lifecycle-related mechanisms that looked risky on first read (narrow/zero/negative wrap
widths, `for_term` exceptions inside `yuio.io`, palette-query failures, closed/replaced
streams) turned out to be deliberately and correctly guarded by this branch itself, or
already covered by existing tests; these are recorded in the Dropped section with the
evidence that ruled them out.

| Priority | Count |
|----------|-------|
| Critical | 0     |
| High     | 1     |
| Medium   | 1     |
| Low      | 2     |

Full analysis written to: `/home/taminomara/p/yuio/docs/plans/term-theme-policy-split/artifacts/edge-case-analysis.md`

## Input Source Map

| Input | Origin | Type | Validated? |
|-------|--------|------|------------|
| `NO_COLOR`/`FORCE_NO_COLOR`/`FORCE_COLOR` | Process environment | `str \| None`, presence-only check | Presence-only (matches NO_COLOR spec); unchanged by this branch |
| `TERM`/`COLORTERM` | Process environment | `str` | Lower-cased, matched against known tokens in `_detect_color_support_from_env` |
| `YUIO_FORCE_FULL_TERM_SUPPORT` | Process environment | `str`, truthy-checked via `_env_flag_is_set` | Yes |
| `YUIO_DISABLE_OSC_QUERIES` | Process environment | presence-only | Yes |
| `COLUMNS`/`LINES` | Process environment | `str` parsed with `int(...)`, `except (KeyError, ValueError)` | Yes, falls back to real tty size / `(80,24)` |
| `sys.argv` (`--color`, `--no-color`, `--interactive`, `--no-interactive`, `--`) | CLI invocation | `list[str]` | Exact string match + `.casefold()` lookup in `_prescan`; **not scope-aware of subcommand flag shadowing (EC2)** |
| `App(theme=...)` / `yuio.theme.load()` / `YUIO_THEME_PATH` | App author / env var | `Theme \| None` | `_load_theme` only guards the *load*, not the later `for_term()` adaptation call (EC1) |
| OSC terminal query response (`\x1b]10;...`, `\x1b]11;...`, `\x1b]4;n;...`) | Controlling terminal (`/dev/tty`) | raw escape bytes | Regex-validated; malformed/partial replies make `_query_standard_colors` return `None` |
| `sys.stdout`/`sys.stderr`/`sys.stdin` | Process streams, captured on first `yuio.io` use | `TextIO` | `isatty()`/`fileno()` calls wrapped in broad `except Exception` throughout `term.py` |
| `ReprContext.width` | Computed per destination (`get_tty_size` for a tty, `None` otherwise) or an explicit override | `int \| None` | Clamped to `>= 1` in `ReprContext.__init__`/`with_settings`; **not** clamped when threaded through as the raw `wrap()` argument, but `_TextWrapper`'s `while word and ...` guard (added by this branch) still terminates |

## Findings

**EC1: A theme's `for_term()` override that raises escapes `App.run()`'s entire error-handling contract**
- **Priority:** High
- **Dimension:** Error propagation / State dependency
- **Input:** `App(theme=SomeTheme())` where `SomeTheme.for_term` raises (or has a bug that
  raises, e.g. a `KeyError`/`AttributeError` while deriving colours from the palette)
- **Scenario:** `App.run()` calls `yuio.io.setup(theme=self.theme, color=color,
  interactive=interactive, wrap_stdio=True)` **before** entering its own `try:` block
  (`yuio/app.py:1269-1274`). `setup()` → `_configure()` → (first build) `_build_state()`
  followed immediately by `state._adapt_themes()` (`yuio/io.py:709-729`, `751-790`).
  `_adapt_themes()` calls `self.theme.for_term(self.stderr_term, self._palette())`
  (`yuio/io.py:650`) synchronously. If that call raises, `_adapt_themes()` resets
  `_themes_adapted = False` and re-raises (`yuio/io.py:659-661`) — this propagation is
  correct and tested *at the `yuio.io` layer* (`test/test_io.py:699-715`,
  `test_a_for_term_that_raises_propagates_every_time`). But because the `setup()` call
  sits **outside** `App.run()`'s `try:`, the exception is never caught by any of
  `App.run()`'s handlers (`yuio/app.py:1299-1310`: `ArgumentError`, `AppError`/
  `ParsingError`, `KeyboardInterrupt`, generic `Exception`), never reaches
  `yuio.io.failure_with_tb(...)`, and the `finally: yuio.io.restore_streams()`
  (`yuio/app.py:1311-1312`) never runs either (moot for the very first call since streams
  were never wrapped, but the point stands: none of `App`'s promised behaviour — clean
  message, correct exit code — happens).
- **Code location:** `yuio/app.py:1269-1312` (call site and missing try-scope);
  `yuio/io.py:642-670` (`_IoState._adapt_themes`), `yuio/io.py:830-907` (`setup`)
- **Current handling:** None at the `yuio.app` layer. The `yuio.io` layer intentionally
  lets the exception propagate ("a failing `for_term` propagates by design" per the branch
  context), which is correct in isolation, but nothing upstream of it in `App.run()` is
  aware that `setup()` can now execute arbitrary, raisable, user-supplied code.
- **Expected behavior:** Either `setup()` should be called inside `App.run()`'s `try:`
  (so a broken theme produces `Error: <message>` and `sys.exit(3)` like any other
  unexpected exception), or the docs for `App.theme`/`Theme.for_term` should explicitly
  warn that a raising override crashes the whole process before any of `App`'s error
  handling applies.
- **Risk:** Any third-party theme with a bug in `for_term` (a documented, publicly
  overridable method, with a worked example in `yuio/theme.py`'s own docstring) turns
  every invocation of the CLI — including `--help`, `--version`, and plain argument
  errors that would otherwise be handled gracefully — into a raw, unhandled Python
  traceback with an uncontrolled exit code, instead of Yuio's advertised clean error
  reporting.
- **Test coverage:** `grep -n "theme" test/test_app.py` returns no matches — this
  interaction between `App.run()`'s control flow and a raising `Theme.for_term` is
  completely untested at the integration level. `test/test_io.py`'s coverage of the same
  exception at the `yuio.io` layer does **not** exercise `App.run()`'s call site, so it
  does not fail under a regression that moves `setup()` inside/outside the `try:` block.
- **Note:** this branch is what makes the scenario possible at all: `Theme.for_term`,
  `TerminalPalette`, and the eager per-destination adaptation inside `setup()` are new in
  this branch (previously `setup()` only stored a theme, it never invoked
  user-overridable code synchronously). The call-site structure (`setup()` outside
  `try:`) is unchanged from `main`, but the *risk* it now carries is new, which is why
  this qualifies under calibration rule 1 ("the change actively introduces or worsens the
  issue").

**EC2: `_prescan()` matches `--color`/`--interactive` by raw argv text, oblivious to subcommand flag shadowing**
- **Priority:** Medium
- **Dimension:** Integration boundary / External input messiness
- **Input:** `sys.argv` passed to `App.run()`, when a subcommand defines its own option
  whose flag string is `--color` or `--interactive` (or an alias that collides)
- **Scenario:** `yuio/cli.py:2602-2621` shows that when a subcommand registers a flag that
  collides with an already-known flag (e.g. an inherited root flag), the parser does
  **not** error — it emits a `CliWarning` ("flag ... shadows the same flag from command
  ...") and lets the subcommand's option `_finalize_unused_flag`-replace the root's
  entry for that flag string (`yuio/cli.py:2614-2621`). This is a pre-existing,
  warning-only mechanism. `_prescan()` (`yuio/app.py:1606-1634`), which is new in this
  branch, has no concept of command scoping or shadowing at all: it walks the raw argv
  list and matches `arg == "--color"` / `arg.startswith("--color=")` regardless of which
  command the flag belongs to positionally. So for `myapp paint --color=inherit` where
  `paint` is a subcommand with its own unrelated `color: str` field (a very plausible
  name for a real option), if the subcommand's own value happens to also be a recognized
  token in `_COLOR_SETTINGS` (`"true"`, `"false"`, `"yes"`, `"1"`, `"ansi"`, ... —
  `yuio/app.py:1568-1584`), `_prescan()` silently reinterprets it as the *global*
  ANSI colour-support setting and feeds it into `yuio.io.setup(color=...)`
  (`yuio/app.py:1270-1272`), changing colour output for the whole process in a way
  completely unrelated to what the subcommand's flag means. Nothing tells the app author
  this happened beyond the pre-existing, easy-to-miss `CliWarning` about flag shadowing
  (which does not mention `_prescan` at all).
- **Code location:** `yuio/app.py:1606-1634` (`_prescan`); `yuio/cli.py:2602-2621` (flag
  registration/shadowing, pre-existing but now interacts with the new prescan)
- **Current handling:** None. `_prescan` and the real `CliParser` disagree about what a
  given `--color`/`--interactive` token in argv refers to, and nothing reconciles them.
- **Expected behavior:** At minimum, `_prescan` should stop scanning once it detects a
  flag it does not recognize as belonging to the root command (e.g. stop at the first
  positional/subcommand token, mirroring how the real parser scopes flags), or the
  colliding-flag warning should explicitly call out the prescan interaction so app
  authors understand the runtime consequence, not just a cosmetic shadowing note.
- **Risk:** Silent, hard-to-diagnose divergence between what a CLI flag's help text says
  it does (subcommand-local) and what it actually does (also flips global colour/
  interactivity), specifically for apps that pick a subcommand field name that happens to
  collide with `--color`/`--interactive` — a realistic collision given how generic those
  names are.
- **Test coverage:** `test/test_app.py`'s `test_prescan_color`/`test_prescan_interactive`
  parametrized cases (`test/test_app.py:648-705`) are thorough for the standalone
  `_prescan()` function (repeated flags, `--`, unknown values, `=`-joined forms are all
  covered), but none of them exercise a subcommand with a colliding flag name, so this
  specific interaction is untested. A test that adds a subcommand field named `color`
  and asserts prescan does *not* pick up its value would fail today.
- **Unverified:** could not confirm whether `_finalize_unused_flag` also removes the
  colliding flag string from *earlier* commands in the parse path in every code path
  (e.g. when the shadowing subcommand is deeply nested), because I did not trace the full
  `CliParser` state machine beyond the registration site shown above — the core
  prescan/parser disagreement holds regardless of that detail.

**EC3: A `for_term()` override that omits `return theme` raises a confusing internal `AttributeError` instead of a clear error**
- **Priority:** Low
- **Dimension:** Type coercion / Error propagation
- **Input:** A `Theme` subclass overriding `for_term` (documented extension point, example
  given in `yuio/theme.py:930-937`) that returns `None` or any non-`Theme` value instead
  of the adapted copy (e.g. a typo'd `return` forgotten after an early `if` branch)
- **Scenario:** `_ThemeMeta.__new__` wraps any user-defined `for_term` in
  `_wrapped_for_term` (`yuio/theme.py:757-770`). On success, after the `try/finally`, it
  unconditionally does `result._Theme__expected_source = prev_expected_source`
  (`yuio/theme.py:767`) before returning `result`. If the user's `for_term`
  implementation returns `None` (or a string, dict, etc.) instead of a `Theme` instance,
  this line raises `AttributeError: 'NoneType' object has no attribute
  '_Theme__expected_source'` — a mangled, private-looking attribute name that gives no
  hint about the real mistake (forgetting to return the adapted theme).
- **Code location:** `yuio/theme.py:757-770`
- **Current handling:** None; no type/`None` check on `result` before the attribute
  assignment.
- **Expected behavior:** A clear `TypeError` such as `"for_term must return a Theme
  instance, got None"` would make this class of mistake immediately diagnosable during
  development instead of surfacing as an obscure mangled-name `AttributeError`.
- **Risk:** Low — this only affects theme authors during development (it is not a
  runtime input from an external source), and would typically be caught the first time
  the broken theme is exercised. It is a developer-experience papercut, not a
  production-facing failure mode, but it is directly caused by machinery introduced in
  this branch (`for_term` and its metaclass wrapping did not exist before).
- **Test coverage:** No test in `test/test_theme.py` constructs a `for_term` that returns
  a non-`Theme` value, so this path is untested.

**EC4: `--yuio-bug-report--` builds `yuio.io`'s state with default settings, ignoring any `--color`/`--interactive` passed on the same invocation**
- **Priority:** Low
- **Dimension:** Integration boundary / State dependency
- **Input:** `myapp --color=ansi-true --bug-report` (or any combination of `--color`/
  `--interactive` with `--bug-report`)
- **Scenario:** `App.run()` checks for the internal `--yuio-bug-report--` marker and calls
  `yuio.dbg.print_report(...)` **before** `_prescan`/`yuio.io.setup()` ever run
  (`yuio/app.py:1263-1267`, ahead of `yuio/app.py:1269-1272`). `print_report`'s
  `"Terminal and CLI"` collector (`yuio/dbg.py:285-341`) calls `yuio.io._state()`
  (`yuio/dbg.py:311`), which lazily builds `_IoState` with `color=None,
  interactive=None` (autodetected) — the user's `--color`/`--interactive` flags on that
  same command line are never read at that point, since the flag that actually launches
  `--yuio-bug-report--` is a re-invocation performed by `yuio.cli.BugReportOption`
  (outside the file list) using only that internal marker.
- **Code location:** `yuio/app.py:1263-1267`; `yuio/dbg.py:310-333`
- **Current handling:** None; the report always reflects autodetected settings.
- **Expected behavior:** The bug report's "colour setting"/"interactive" fields should
  reflect what the user actually asked for on the CLI invocation that produced the
  report, or the report should note that these fields are always autodetected
  regardless of flags.
- **Risk:** Purely informational/cosmetic — a bug report attached to an issue could show
  a different colour-support level than what the user actually observed, which could
  confuse triage but causes no functional failure.
- **Test coverage:** `test/test_dbg.py` was extended in this branch (+46 lines per the
  diff stat) but a targeted check found no test combining `--bug-report` with `--color`/
  `--interactive`.
- **Unverified:** could not fully trace `yuio.cli.BugReportOption`'s re-invocation
  mechanics (it lives in `yuio/cli.py` but outside the specific sections read), so I
  cannot rule out that it forwards the original `--color`/`--interactive` flags into the
  `--yuio-bug-report--` re-invocation's argv; if it does, this finding does not apply.
  The code as read in `App.run()` does not consult `_prescan` before the bug-report
  branch either way.

## Coverage Summary

- **Total edge cases discovered:** 4 (High: 1, Medium: 1, Low: 2)
- **Already tested and adequately covered (no new entry needed):** the standalone
  `_prescan()` parsing rules (`--`, repeated flags, `=`-joined forms, unknown values,
  short/long forms) — `test/test_app.py:648-711`; a raising `Theme.for_term` propagating
  from `yuio.io.setup()`/`_configure()`/subsequent message calls —
  `test/test_io.py:699-715`; `for_term` running once per destination and reusing the
  cached palette — `test/test_io.py:557-573`; `_TextWrapper` terminating for width-vs-
  indent mismatches — covered implicitly by the `while word and ...` guard added in this
  branch (see Dropped Edge Cases).
- **Handled in code but only lightly exercised:** `ReprContext.width` clamping to
  `>= 1` for direct callers; `_CodeRenderer`'s `width < 10` bail-out for narrow
  terminals; `query_terminal_palette`'s multiple non-tty/non-foreground/CI guards before
  ever touching the terminal.
- **No handling and no tests (highest risk):** EC1 (theme exception escaping `App.run()`)
  and EC2 (`_prescan`/subcommand-flag-shadowing disagreement) — both are new interactions
  introduced by this branch with zero coverage at the integration layer where they
  actually matter.
- **Dimensions not actively hunted:** 3E concurrency/race-condition edge cases beyond
  what's already documented — `setup()`'s own docstring already warns "this operation is
  not atomic" (`yuio/io.py:890-893`), and the `_IO_LOCK`/`RLock` usage throughout
  `_IoState`, `_Display`, and the background-update thread was spot-checked for
  deadlocks/reentrancy but not exhaustively audited line-by-line, since the change is
  large and the lock discipline looked consistent everywhere it was inspected. 3B
  (SQL/XSS-style external-input messiness) does not apply — this code never touches a
  database or renders untrusted HTML/SQL; the closest analogue (ANSI escape injection
  via user-controlled strings printed through `ColorizedString`) is pre-existing
  behavior unchanged by this branch.

## Dropped Edge Cases

- **`Theme.copy()`/`for_term()` sharing a colour cache with a recursion sentinel, and
  `check()`'s bound-method restore** — Reason for exclusion: explicitly called out by the
  branch context as "deferred by the team" and "pre-existing warts," so raising them here
  would violate the calibration rule against re-raising already-deferred items.
  - **Discriminating power:** not determined — I did not attempt to construct a test for
    either, per the explicit instruction to avoid re-raising deferred items.

- **`_make_terms` reading `sys.stdin` live on every call** — Reason for exclusion: named
  in the branch context as a deferred, pre-existing wart.
  - **Discriminating power:** not determined, for the same reason as above.

- **Infinite loop in `_TextWrapper._append_word_with_breaks` when `continuation_indent`
  is wider than `width`** — Reason for exclusion: traced this in detail (a narrow
  `ctx.width` — e.g. `1`, reachable via `COLUMNS=1` — combined with a message-tag
  decoration such as `"task/log"` at 4 columns wide previously (on `main`) could make the
  old `while self.current_line_width + word_width > self.width:` loop spin forever,
  repeatedly calling `_flush_line()` without ever consuming the (already-empty) `word`).
  This branch's diff to `yuio/string.py` adds `while word and ...` specifically to this
  loop, which terminates the loop as soon as `word` is fully consumed regardless of the
  width comparison — the bug is already fixed in `HEAD`, so it is not a live edge case in
  the code under review.
  - **Discriminating power:** a test asserting `ColorizedString.wrap(1, indent="    ",
    continuation_indent="    ")` on a multi-word string returns in bounded time/produces
    a bounded number of lines would fail on `main` (hangs/OOMs) and pass on `HEAD`. I did
    not find an existing test that pins this exact scenario, but the fix is unambiguous
    from reading the guard and its comment (`yuio/string.py:1984-1988`).

- **`_CliFormatter.__init__` mutating `ctx.width` in place (not via `with_settings`)
  potentially leaking a clamped-to-80 width into later content sharing the same
  `ReprContext`** — Reason for exclusion: traced both call sites
  (`yuio/cli.py:2138-2142` and `yuio/cli.py:3153-3157`); both construct/consume a fresh,
  single-purpose `ReprContext` for CLI help/usage rendering only, with no evidence of any
  caller composing `_HelpFormatter`/`_CliFormatter` output together with unrelated,
  differently-scaled content in one `%`-format or template-string call. No real caller
  found that would observe the leak.
  - **Discriminating power:** none found — I did not identify an existing test that would
    fail under a change reintroducing this mutation, because no code path was found that
    would make the mutation observable.

- **Repeated in-process `App.run()` invocations racing `_STATE`/stream-wrapping** —
  Reason for exclusion: `App.run()`'s own docstring states it "does not return, it exits
  the program instead" (always calls `sys.exit`), so a second, nested `App.run()` call in
  the same process is not a realistic caller pattern in production; the closest realistic
  case (a test harness invoking `app.run()` many times per process while catching
  `SystemExit`) is a test-infrastructure concern already addressed by this branch's
  `conftest.py` changes (232 lines touched), not a production code path in the reviewed
  files.
  - **Discriminating power:** not determined — did not construct a reproduction, since no
    realistic production caller was identified.

- **`sys.stdout is sys.stderr` (literally the same object) causing `wrap_streams()` to
  wrap it twice into two separate `_YuioOutputWrapper` instances** — Reason for
  exclusion: traced `_Display.wrap_streams()`/`restore_streams()`
  (`yuio/io.py:5071-5120`); both wrappers end up delegating writes to the same
  underlying original stream and `restore_streams()` correctly restores the same
  original object to both `sys.stdout` and `sys.stderr`, so the double-wrap is
  redundant but not observably broken.
  - **Discriminating power:** none found — behavior is identical to the single-wrap case
    from any external observer's point of view.

- **`NO_COLOR`/`FORCE_NO_COLOR`/`FORCE_COLOR` being checked by presence rather than value
  in `_resolve_term_support`** (e.g. `FORCE_COLOR=0` still enables colour) — Reason for
  exclusion: confirmed via `git diff main...HEAD -- yuio/term.py` that this exact
  presence-only check is carried over unchanged from `main` (not introduced or worsened
  by this branch), and it matches the published NO_COLOR convention
  ("regardless of its value"), so it fails both calibration gate 1 (not introduced/
  worsened) and is not a critical-severity issue.
  - **Discriminating power:** none found — pre-existing, unchanged behavior.

## YAGNI Findings

Applied the two-pass procedure to the defensive-looking additions encountered while
reading the diff closely. None of them matched the named anti-pattern
("defensive guard at a trusted internal boundary the caller fully controls" with no
real trigger):

- `while word and self.current_line_width + word_width > self.width:` guard added to
  `_TextWrapper._append_word_with_breaks` (`yuio/string.py:1988`) — **Pass 1 (evidence
  test):** passes. A real, reachable trigger exists (narrow `ctx.width` via `COLUMNS=1`
  combined with a wider message-tag decoration such as `"task/log"`'s 4-column indent);
  see the "Infinite loop" item in Dropped Edge Cases for the full trace. Not YAGNI — it
  fixes a genuine, externally-triggerable hang.
- `ReprContext.width` clamping (`None if width is None else max(width, 1)`,
  `yuio/string.py:2302`) and the equivalent clamp in `with_settings`
  (`yuio/string.py:2748-2757`) — **Pass 2 (anti-pattern match):** does not match. This is
  a public constructor parameter (`ReprContext` is documented, public API for
  `__colorized_str__` implementers), not an internal boundary the caller fully controls,
  so defensive clamping here is ordinary public-API input validation, not a "trusted
  internal boundary" guard.
- `_same_setting()`'s `type(a) is type(b)` strict-type comparison in `_configure`
  (`yuio/io.py:745-748`) — **Pass 1:** passes. The accompanying comment documents a real,
  concrete trigger (`True == ColorSupport.ANSI` under `IntEnum`), and the distinction is
  load-bearing for `setup(color=True)` vs. `setup(color=ColorSupport.ANSI)` behaving
  differently as the API contract requires. Not YAGNI.
- `allow_abbrev=False` hardcoded on `_ColorOption`/`_InteractiveOption`
  (`yuio/app.py:1665`) — **Pass 1:** passes. Without it, an app with
  `App(allow_abbrev=True)` would let the real `CliParser` match an abbreviated `--col` to
  `--color` while `_prescan()`'s exact-string matching would not, silently diverging.
  This guard specifically prevents that; removing it would reintroduce a real bug (this
  is essentially the mirror image of EC2, but for abbreviation instead of subcommand
  shadowing, and this one is already closed).
- `_IoState._adapt_themes()`'s `except BaseException: self._themes_adapted = False;
  raise` (`yuio/io.py:659-661`) — **Pass 1:** passes. EC1 demonstrates the real trigger
  (a raising `for_term`) and the reset is necessary so a subsequent `setup()` call can
  retry instead of permanently reporting "already adapted" with stale/no theme.

No YAGNI violations were found in the portions of the diff read closely for this
analysis. This is not an exhaustive audit of all 9.8k changed lines; it covers the
mechanisms most relevant to the stated focus areas (env-var parsing, argv prescan, width
plumbing, `_IoState` lifecycle, theme adaptation, palette querying).
